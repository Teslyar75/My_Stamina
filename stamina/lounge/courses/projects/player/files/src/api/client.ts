import axios, { type AxiosError, type InternalAxiosRequestConfig } from "axios";
import * as SecureStore from "expo-secure-store";
import type { TokenPair } from "../types/api";
import { normalizeServerUrl } from "../utils/format";

const ACCESS_TOKEN_KEY = "lobstars_access_token";
const REFRESH_TOKEN_KEY = "lobstars_refresh_token";
const SERVER_URL_KEY = "lobstars_server_url";

const DEFAULT_SERVER_URL = normalizeServerUrl(
  process.env.EXPO_PUBLIC_API_URL || "http://localhost:8080"
);

function isLoopbackOrigin(origin: string): boolean {
  return /^https?:\/\/(localhost|127\.0\.0\.1|\[::1\])(:\d+)?$/i.test(origin);
}

let currentServerOrigin = DEFAULT_SERVER_URL;
let cachedAccessToken: string | null = null;
let cachedRefreshToken: string | null = null;
let onAuthExpiredCallback: (() => void) | null = null;

export function setOnAuthExpired(cb: () => void) {
  onAuthExpiredCallback = cb;
}

export function getServerOrigin(): string {
  return currentServerOrigin;
}

export function getApiBaseUrl(): string {
  return `${currentServerOrigin}/api`;
}

export async function initClientStorage(): Promise<{
  serverOrigin: string;
  accessToken: string | null;
  refreshToken: string | null;
}> {
  const [savedUrl, savedAccess, savedRefresh] = await Promise.all([
    SecureStore.getItemAsync(SERVER_URL_KEY),
    SecureStore.getItemAsync(ACCESS_TOKEN_KEY),
    SecureStore.getItemAsync(REFRESH_TOKEN_KEY),
  ]);

  const savedOrigin = savedUrl ? normalizeServerUrl(savedUrl) : "";
  const envOrigin = process.env.EXPO_PUBLIC_API_URL
    ? normalizeServerUrl(process.env.EXPO_PUBLIC_API_URL)
    : "";
  // Fresh install / first Expo Go open: if nothing was saved, or the saved
  // address is just the localhost default (which on a phone means the phone
  // itself), use the LAN address baked in at build/start time.
  if (!savedOrigin || (isLoopbackOrigin(savedOrigin) && envOrigin && !isLoopbackOrigin(envOrigin))) {
    currentServerOrigin = DEFAULT_SERVER_URL;
  } else {
    currentServerOrigin = savedOrigin;
  }
  cachedAccessToken = savedAccess;
  cachedRefreshToken = savedRefresh;
  apiClient.defaults.baseURL = getApiBaseUrl();

  return {
    serverOrigin: currentServerOrigin,
    accessToken: cachedAccessToken,
    refreshToken: cachedRefreshToken,
  };
}

export async function saveServerOrigin(rawUrl: string): Promise<string> {
  const normalized = normalizeServerUrl(rawUrl);
  currentServerOrigin = normalized;
  apiClient.defaults.baseURL = getApiBaseUrl();
  await SecureStore.setItemAsync(SERVER_URL_KEY, normalized);
  return normalized;
}

export async function saveTokens(tokens: TokenPair): Promise<void> {
  cachedAccessToken = tokens.access_token;
  cachedRefreshToken = tokens.refresh_token;
  await Promise.all([
    SecureStore.setItemAsync(ACCESS_TOKEN_KEY, tokens.access_token),
    SecureStore.setItemAsync(REFRESH_TOKEN_KEY, tokens.refresh_token),
  ]);
}

export async function clearTokens(): Promise<void> {
  cachedAccessToken = null;
  cachedRefreshToken = null;
  await Promise.all([
    SecureStore.deleteItemAsync(ACCESS_TOKEN_KEY),
    SecureStore.deleteItemAsync(REFRESH_TOKEN_KEY),
  ]);
}

export function getAccessTokenSync(): string | null {
  return cachedAccessToken;
}

export const apiClient = axios.create({
  baseURL: getApiBaseUrl(),
  timeout: 20000,
  headers: {
    Accept: "application/json",
  },
});

apiClient.interceptors.request.use((config: InternalAxiosRequestConfig) => {
  config.baseURL = getApiBaseUrl();
  if (cachedAccessToken) {
    config.headers.Authorization = `Bearer ${cachedAccessToken}`;
  }
  return config;
});

type RetryConfig = InternalAxiosRequestConfig & { _retry?: boolean };

let isRefreshing = false;
let pendingQueue: Array<{
  resolve: (token: string) => void;
  reject: (err: unknown) => void;
}> = [];

function flushQueue(err: unknown, token: string | null) {
  pendingQueue.forEach((item) => {
    if (err || !token) {
      item.reject(err);
    } else {
      item.resolve(token);
    }
  });
  pendingQueue = [];
}

apiClient.interceptors.response.use(
  (response) => response,
  async (error: AxiosError) => {
    const original = error.config as RetryConfig | undefined;
    if (!original || error.response?.status !== 401 || original._retry) {
      return Promise.reject(error);
    }

    const url = original.url || "";
    if (url.includes("/auth/login") || url.includes("/auth/register") || url.includes("/auth/refresh")) {
      return Promise.reject(error);
    }

    if (!cachedRefreshToken) {
      await clearTokens();
      onAuthExpiredCallback?.();
      return Promise.reject(error);
    }

    if (isRefreshing) {
      return new Promise((resolve, reject) => {
        pendingQueue.push({
          resolve: (newToken: string) => {
            original.headers.Authorization = `Bearer ${newToken}`;
            resolve(apiClient(original));
          },
          reject,
        });
      });
    }

    original._retry = true;
    isRefreshing = true;

    try {
      const { data } = await axios.post<TokenPair>(
        `${getApiBaseUrl()}/auth/refresh`,
        { refresh_token: cachedRefreshToken },
        { timeout: 15000 }
      );
      await saveTokens(data);
      flushQueue(null, data.access_token);
      original.headers.Authorization = `Bearer ${data.access_token}`;
      return apiClient(original);
    } catch (refreshErr) {
      flushQueue(refreshErr, null);
      await clearTokens();
      onAuthExpiredCallback?.();
      return Promise.reject(refreshErr);
    } finally {
      isRefreshing = false;
    }
  }
);
