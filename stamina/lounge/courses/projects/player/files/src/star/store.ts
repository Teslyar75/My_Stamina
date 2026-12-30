import AsyncStorage from "@react-native-async-storage/async-storage";
import * as SecureStore from "expo-secure-store";
import { Platform } from "react-native";
import { create } from "zustand";
import * as api from "./api";

/** Адрес из сборки; пусто — его вводят в окне аккаунта. */
const BUILT = api.cleanServer(process.env.EXPO_PUBLIC_STAR_TYPING_URL ?? "") ?? "";
const KEY = "star_account_v1";
const TOKEN = "star_account_token";
const SHOWN = "star_account_shown";
const web = Platform.OS === "web";

// Пропуск на телефоне лежит в защищённом хранилище; в браузере такого нет.
const readToken = () => (web ? AsyncStorage.getItem(TOKEN) : SecureStore.getItemAsync(TOKEN));
const writeToken = (t: string) =>
  web ? (t ? AsyncStorage.setItem(TOKEN, t) : AsyncStorage.removeItem(TOKEN))
    : (t ? SecureStore.setItemAsync(TOKEN, t) : SecureStore.deleteItemAsync(TOKEN));

type State = {
  server: string;
  token: string;
  profile: api.Profile | null;
  window: "account" | "share" | "apps" | null;
  init: (standalone: boolean) => Promise<void>;
  show: (window: State["window"]) => void;
  setServer: (raw: string) => boolean;
  enter: (mode: "login" | "reg", form: api.Form) => Promise<void>;
  exit: () => void;
};

export const useAccount = create<State>((set, get) => {
  const save = () => {
    const { server, profile } = get();
    void AsyncStorage.setItem(KEY, JSON.stringify({ server, profile })).catch(() => undefined);
  };
  const forget = () => {
    set({ token: "", profile: null });
    void writeToken("").catch(() => undefined);
    save();
  };
  return {
    server: BUILT, token: "", profile: null, window: null,

    init: async (standalone) => {
      if (!standalone) return;                          // внутри программы пилот уже известен
      const raw = await AsyncStorage.getItem(KEY).catch(() => null);
      const token = (await readToken().catch(() => null)) ?? "";
      let kept: { server?: string; profile?: api.Profile | null } = {};
      try {
        kept = JSON.parse(raw || "{}");
      } catch {
        /* испорченная запись — как первый запуск */
      }
      const server = api.cleanServer(kept.server ?? "") ?? BUILT;
      set({ server, token, profile: token ? (kept.profile ?? null) : null });
      // Окно открывается само один раз и только в сборке с адресом сервера: без него регистрироваться негде.
      if (BUILT && !token && (await AsyncStorage.getItem(SHOWN).catch(() => "1")) === null) {
        void AsyncStorage.setItem(SHOWN, "1").catch(() => undefined);
        set({ window: "account" });
      }
      if (!token || !server) return;
      try {
        const profile = await api.summary(server, token);
        if (get().token !== token) return;
        set({ profile });
        save();
      } catch (e) {
        // Нет связи — остаёмся в аккаунте; пропуск отозван — выходим.
        if (e instanceof api.AccountError && e.code === "login_required" && get().token === token) forget();
      }
    },
    show: (window) => set({ window }),
    setServer: (raw) => {
      const server = api.cleanServer(raw);
      if (!server) return false;
      if (server !== get().server) forget();
      set({ server });
      save();
      return true;
    },
    enter: async (mode, form) => {
      const { server } = get();
      const { token, profile } = await api[mode === "reg" ? "register" : "login"](server, form);
      await writeToken(token);
      set({ token, profile });
      save();
    },
    exit: () => {
      const { server, token } = get();
      if (token) void api.logout(server, token).catch(() => undefined);
      forget();
    },
  };
});
