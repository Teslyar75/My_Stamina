/**
 * Чей ключ Jamendo (Client ID) используется. У каждого слушателя может быть свой: он сам
 * регистрируется на сайте Jamendo и принимает их условия, и запросы идут на его лимит.
 * Общий ключ сборки (EXPO_PUBLIC_JAMENDO_CLIENT_ID) — запасной; без него нужен свой.
 */
import AsyncStorage from "@react-native-async-storage/async-storage";
import { create } from "zustand";
import { cleanClientId } from "../utils/text";

const KEY = "lobstars_jamendo_client_id";
export const SHARED_CLIENT_ID = process.env.EXPO_PUBLIC_JAMENDO_CLIENT_ID ?? "";

export type JamendoProblem = "" | "missing" | "limit" | "invalid";

type JamendoAccess = {
  own: string;
  problem: JamendoProblem;
  open: boolean;
  show: (open: boolean) => void;
  save: (id: string) => Promise<void>;
};

export const useJamendoAccess = create<JamendoAccess>((set) => ({
  own: "",
  problem: "",
  open: false,
  show: (open) => set({ open }),
  save: async (id) => {
    set({ own: id, problem: "" });
    if (id) await AsyncStorage.setItem(KEY, id);
    else await AsyncStorage.removeItem(KEY);
  },
}));

let loaded: Promise<void> | null = null;
export async function jamendoClientId(): Promise<string> {
  loaded ??= AsyncStorage.getItem(KEY)
    .then((v) => {
      const own = cleanClientId(v ?? "");
      if (own) useJamendoAccess.setState({ own });
    })
    .catch(() => undefined);
  await loaded;
  return useJamendoAccess.getState().own || SHARED_CLIENT_ID;
}

/** Коды ответа: developer.jamendo.com/v3.0/response-codes */
export function problemOf(code: number): JamendoProblem {
  if (code === 6) return "limit";
  return code === 5 || code === 11 ? "invalid" : "";
}
export const PROBLEM_TEXT: Record<Exclude<JamendoProblem, "">, string> = {
  missing: "Чтобы слушать музыку Jamendo, подключите свой бесплатный доступ.",
  limit: "Лимит запросов к Jamendo исчерпан. Подключите свой доступ, чтобы слушать дальше.",
  invalid: "Jamendo не принимает ключ. Проверьте его или подключите новый.",
};
