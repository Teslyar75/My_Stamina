import AsyncStorage from "@react-native-async-storage/async-storage";
import * as SecureStore from "expo-secure-store";
import { Platform } from "react-native";
import type { UserInfo } from "../types/api";

export type AppMode = "standalone" | "server";

const MODE_KEY = "lobstars_app_mode";
const STANDALONE_SESSION_KEY = "lobstars_standalone_session";

/**
 * Default mode: the installed APK is built with EXPO_PUBLIC_DEFAULT_MODE=standalone,
 * so a fresh install offers / restores the offline "Автономный режим (без ПК)".
 */
export const DEFAULT_APP_MODE: AppMode =
  (process.env.EXPO_PUBLIC_DEFAULT_MODE || "").toLowerCase() === "server" ? "server" : "standalone";

let currentMode: AppMode = DEFAULT_APP_MODE;
let standaloneSession = false;
const listeners = new Set<(mode: AppMode) => void>();

export const LOCAL_ADMIN_USER: UserInfo = {
  id: "local-admin",
  profile_id: "local-admin",
  email: "",
  username: "Слушатель",
  avatar_url: null,
  bio: "Автономный режим (без ПК)",
  active_skin_id: null,
  is_admin: true,
  created_at: "2026-01-01T00:00:00Z",
};

export function getAppMode(): AppMode {
  return currentMode;
}

export function isStandalone(): boolean {
  return currentMode === "standalone";
}

export function hasStandaloneSession(): boolean {
  return standaloneSession;
}

export function onAppModeChange(cb: (mode: AppMode) => void): () => void {
  listeners.add(cb);
  return () => listeners.delete(cb);
}

export async function initAppMode(): Promise<AppMode> {
  try {
    const saved = await AsyncStorage.getItem(MODE_KEY);
    if (saved === "standalone" || saved === "server") {
      currentMode = saved;
    } else {
      currentMode = DEFAULT_APP_MODE;
    }
  } catch {
    currentMode = DEFAULT_APP_MODE;
  }
  try {
    // Первый запуск — сразу к музыке; экран входа появится, только если выйти самому.
    standaloneSession = Platform.OS === "web" || (await SecureStore.getItemAsync(STANDALONE_SESSION_KEY)) !== "0";
  } catch {
    standaloneSession = false;
  }
  return currentMode;
}

export async function setAppMode(mode: AppMode): Promise<void> {
  const changed = mode !== currentMode;
  currentMode = mode;
  try {
    await AsyncStorage.setItem(MODE_KEY, mode);
  } catch {
    // ignore persistence errors
  }
  if (changed) listeners.forEach((cb) => cb(mode));
}

export async function setStandaloneSession(active: boolean): Promise<void> {
  standaloneSession = active;
  try {
    if (active) await SecureStore.setItemAsync(STANDALONE_SESSION_KEY, "1");
    else await SecureStore.setItemAsync(STANDALONE_SESSION_KEY, "0");
  } catch {
    // ignore
  }
}
