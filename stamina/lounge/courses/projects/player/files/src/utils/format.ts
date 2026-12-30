import axios from "axios";
import type { ImageSourcePropType } from "react-native";
import { BUNDLED_IMAGES } from "../data/bundledAssets";
import { isWebFile, webFileUrl } from "./webFiles";

export function formatDuration(seconds: number): string {
  if (!Number.isFinite(seconds) || seconds < 0) return "0:00";
  const total = Math.floor(seconds);
  const mins = Math.floor(total / 60);
  const secs = total % 60;
  return `${mins}:${secs.toString().padStart(2, "0")}`;
}

export function formatMillis(millis: number): string {
  return formatDuration(millis / 1000);
}

export function normalizeServerUrl(raw: string): string {
  let cleaned = raw.trim();
  if (!cleaned) return "http://localhost:8080";
  if (!/^https?:\/\//i.test(cleaned)) {
    cleaned = `http://${cleaned}`;
  }
  cleaned = cleaned.replace(/\/+$/, "");
  if (cleaned.toLowerCase().endsWith("/api")) {
    cleaned = cleaned.slice(0, -4);
  }
  return cleaned;
}

export function resolveMediaUrl(
  url: string | null | undefined,
  serverOrigin: string
): string | null {
  if (!url) return null;
  const trimmed = url.trim();
  if (!trimmed) return null;
  if (isWebFile(trimmed)) return webFileUrl(trimmed);
  if (
    /^https?:\/\//i.test(trimmed) ||
    trimmed.startsWith("data:") ||
    trimmed.startsWith("blob:") ||
    trimmed.startsWith("file://") ||
    trimmed.startsWith("content://") ||
    trimmed.startsWith("asset://")
  ) {
    return trimmed;
  }
  const base = normalizeServerUrl(serverOrigin);
  return trimmed.startsWith("/") ? `${base}${trimmed}` : `${base}/${trimmed}`;
}

export function extractApiError(err: unknown, fallback = "Произошла ошибка"): string {
  if (axios.isAxiosError(err)) {
    const data = err.response?.data as { error?: string; message?: string } | undefined;
    if (data?.error) return data.error;
    if (data?.message) return data.message;
    if (err.code === "ERR_NETWORK" || !err.response) {
      return "Не удалось подключиться к серверу. Проверьте адрес сервера и Wi-Fi.";
    }
    return err.message || fallback;
  }
  if (err instanceof Error && err.message) return err.message;
  return fallback;
}

/**
 * Returns the normalized bundled key (e.g. "/skins/cosmos/home.webp") if the URL
 * points to an image shipped inside the APK, otherwise null.
 */
export function bundledImageKey(url: string | null | undefined): string | null {
  if (!url) return null;
  const original = url.trim();
  let path = original;
  if (!path) return null;
  if (path.startsWith("bundled://")) {
    path = "/" + path.slice("bundled://".length).replace(/^\/+/, "");
  } else if (/^https?:\/\//i.test(path)) {
    // Absolute URL: use its path only for local/LAN servers. Remote https images
    // (Jamendo covers etc.) always stay remote.
    if (/^https:\/\//i.test(original) && !/^https:\/\/(localhost|127\.0\.0\.1|192\.168\.|10\.|172\.(1[6-9]|2\d|3[01])\.)/i.test(original)) {
      return null;
    }
    const m = /^https?:\/\/[^/]+(\/[^?#]*)/i.exec(path);
    if (!m) return null;
    path = m[1];
  } else if (/^[a-z][a-z0-9+.-]*:/i.test(path)) {
    return null; // file:, content:, data: ...
  }
  try {
    path = decodeURIComponent(path);
  } catch {
    // keep raw
  }
  path = path.split("?")[0].split("#")[0];
  if (!path.startsWith("/")) path = "/" + path;
  if (BUNDLED_IMAGES[path] !== undefined) return path;
  if (path.startsWith("/media/skins/") && BUNDLED_IMAGES[path.slice("/media".length)] !== undefined) {
    return path.slice("/media".length);
  }
  return null;
}

/**
 * Source for <Image>: bundled asset module, direct URI (file/content/http/https/data)
 * or the Go server origin + relative path.
 */
export function getImageSource(
  url: string | null | undefined,
  serverOrigin: string
): ImageSourcePropType | null {
  if (!url || !url.trim()) return null;
  const key = bundledImageKey(url);
  if (key) return BUNDLED_IMAGES[key];
  const resolved = resolveMediaUrl(url, serverOrigin);
  if (!resolved) return null;
  if (resolved.startsWith("bundled://")) return null;
  return { uri: resolved };
}
