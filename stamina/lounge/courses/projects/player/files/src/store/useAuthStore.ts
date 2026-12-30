import { Platform } from "react-native";
import { create } from "zustand";
import {
  clearTokens,
  getServerOrigin,
  initClientStorage,
  saveServerOrigin,
  saveTokens,
  setOnAuthExpired,
} from "../api/client";
import { authApi } from "../api/endpoints";
import {
  getAppMode,
  hasStandaloneSession,
  initAppMode,
  LOCAL_ADMIN_USER,
  setAppMode,
  setStandaloneSession,
  type AppMode,
} from "../api/standalone";
import type { UserInfo } from "../types/api";
import { extractApiError } from "../utils/format";

interface AuthState {
  user: UserInfo | null;
  isGuest: boolean;
  isInitialized: boolean;
  isLoading: boolean;
  serverOrigin: string;
  error: string | null;
  /** "standalone" = всё хранится на телефоне, музыка из Jamendo; "server" = домашний Go-сервер на ПК. */
  appMode: AppMode;

  bootstrap: () => Promise<void>;
  setServerOrigin: (url: string) => Promise<string>;
  login: (email: string, password: string) => Promise<void>;
  register: (email: string, password: string, username: string) => Promise<void>;
  enterGuestMode: () => void;
  logout: () => Promise<void>;
  clearError: () => void;
  /** Позывной пилота Star Typing, в который встроен модуль. */
  setPilotName: (name: string) => void;
  /** Sign in locally as the admin without any network call to the PC. */
  enterStandaloneMode: () => Promise<void>;
  /** Switch between "Автономный (без ПК)" and "Домашний сервер (ПК)". */
  switchMode: (mode: AppMode) => Promise<void>;
}

export const useAuthStore = create<AuthState>((set) => {
  setOnAuthExpired(() => {
    set({ user: null, isGuest: false });
  });

  return {
    user: null,
    isGuest: false,
    isInitialized: false,
    isLoading: false,
    serverOrigin: getServerOrigin(),
    error: null,
    appMode: getAppMode(),

    bootstrap: async () => {
      set({ isLoading: true, error: null });
      // Модуль в Star Typing и веб-версия для телефона: без сервера и без экрана входа.
      if (Platform.OS === "web") {
        await setAppMode("standalone");
        await setStandaloneSession(true);
        set({ user: { ...LOCAL_ADMIN_USER }, isGuest: false, appMode: "standalone", isInitialized: true, isLoading: false });
        return;
      }
      try {
        const { serverOrigin, accessToken } = await initClientStorage();
        const mode = await initAppMode();
        set({ serverOrigin, appMode: mode });
        if (mode === "standalone") {
          if (hasStandaloneSession()) {
            set({ user: { ...LOCAL_ADMIN_USER }, isGuest: false, isInitialized: true, isLoading: false });
          } else {
            set({ user: null, isInitialized: true, isLoading: false });
          }
          return;
        }
        if (accessToken) {
          try {
            const me = await authApi.me();
            set({ user: me, isGuest: false, isInitialized: true, isLoading: false });
            return;
          } catch {
            await clearTokens();
          }
        }
        set({ user: null, isInitialized: true, isLoading: false });
      } catch {
        set({ user: null, isInitialized: true, isLoading: false });
      }
    },

    setServerOrigin: async (url: string) => {
      const normalized = await saveServerOrigin(url);
      set({ serverOrigin: normalized, error: null });
      return normalized;
    },

    login: async (email: string, password: string) => {
      set({ isLoading: true, error: null });
      if (getAppMode() !== "server") {
        await setAppMode("server");
        set({ appMode: "server" });
      }
      try {
        const res = await authApi.login({ email: email.trim(), password });
        await saveTokens(res.tokens);
        set({ user: res.user, isGuest: false, isLoading: false, error: null });
      } catch (err) {
        const msg = extractApiError(err, "Не удалось войти");
        set({ isLoading: false, error: msg });
        throw new Error(msg);
      }
    },

    register: async (email: string, password: string, username: string) => {
      set({ isLoading: true, error: null });
      if (getAppMode() !== "server") {
        await setAppMode("server");
        set({ appMode: "server" });
      }
      try {
        const res = await authApi.register({
          email: email.trim(),
          password,
          username: username.trim() || undefined,
        });
        await saveTokens(res.tokens);
        set({ user: res.user, isGuest: false, isLoading: false, error: null });
      } catch (err) {
        const msg = extractApiError(err, "Не удалось зарегистрироваться");
        set({ isLoading: false, error: msg });
        throw new Error(msg);
      }
    },

    enterGuestMode: () => {
      set({ isGuest: true, user: null, error: null });
    },

    enterStandaloneMode: async () => {
      await setAppMode("standalone");
      await setStandaloneSession(true);
      set({ user: { ...LOCAL_ADMIN_USER }, isGuest: false, appMode: "standalone", error: null, isLoading: false });
    },

    switchMode: async (mode: AppMode) => {
      if (mode === "standalone") {
        await setAppMode("standalone");
        await setStandaloneSession(true);
        set({ user: { ...LOCAL_ADMIN_USER }, isGuest: false, appMode: "standalone", error: null });
        return;
      }
      await setAppMode("server");
      await setStandaloneSession(false);
      let user: UserInfo | null = null;
      try {
        user = await authApi.me();
      } catch {
        user = null;
      }
      set({ user, isGuest: false, appMode: "server", error: null });
    },

    logout: async () => {
      if (getAppMode() === "standalone") {
        await setStandaloneSession(false);
        set({ user: null, isGuest: false, error: null });
        return;
      }
      try {
        await authApi.logout();
      } catch {
        // ignore network errors on logout
      }
      await clearTokens();
      set({ user: null, isGuest: false, error: null });
    },

    clearError: () => set({ error: null }),

    setPilotName: (name) =>
      set((s) => (s.user ? { user: { ...s.user, username: name || LOCAL_ADMIN_USER.username } } : {})),
  };
});
