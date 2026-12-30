/**
 * Связь с программой, в которую встроен модуль: iframe Star Typing Web (postMessage)
 * или WebView2 Star Typing Desktop (chrome.webview). Отдельно на телефоне ничего не делает.
 * Тот же протокол v1, что у «Мобильного модуля» языков:
 *   модуль → программа  {source: "star-player-module", v: 1, type: ready | playing}
 *   программа → модуль  {source: "star-typing-host", v: 1, type: context | pause}
 */
import { Platform } from "react-native";

const MODULE = "star-player-module";
const HOST = "star-typing-host";

export type HostMessage = { type: string } & Record<string, unknown>;
type Port = {
  postMessage: (data: unknown) => void;
  addEventListener: (type: "message", cb: (ev: { data: unknown }) => void) => void;
  removeEventListener: (type: "message", cb: (ev: { data: unknown }) => void) => void;
};

const webview = (): Port | null =>
  Platform.OS === "web" ? ((globalThis as { chrome?: { webview?: Port } }).chrome?.webview ?? null) : null;

function parent(): Window | null {
  if (Platform.OS !== "web" || typeof window === "undefined") return null;
  try {
    // Чужая страница: обращение к location бросит исключение.
    return window.parent !== window && window.parent.location.origin === window.location.origin ? window.parent : null;
  } catch {
    return null;
  }
}

export const isEmbedded = (): boolean => webview() !== null || parent() !== null;

export function postToHost(type: string, payload: Record<string, unknown> = {}): void {
  const message = { ...payload, source: MODULE, v: 1, type };
  const port = webview();
  if (port) port.postMessage(message);
  else parent()?.postMessage(message, window.location.origin);
}

export function onHostMessage(cb: (message: HostMessage) => void): () => void {
  const take = (data: unknown) => {
    const m = data as Record<string, unknown> | null;
    if (m && typeof m === "object" && m.source === HOST && m.v === 1 && typeof m.type === "string") cb(m as HostMessage);
  };
  const port = webview();
  if (port) {
    const listen = (ev: { data: unknown }) => take(ev.data);
    port.addEventListener("message", listen);
    return () => port.removeEventListener("message", listen);
  }
  const top = parent();
  if (!top) return () => undefined;
  const listen = (ev: MessageEvent) => {
    if (ev.source === top && ev.origin === window.location.origin) take(ev.data);
  };
  window.addEventListener("message", listen);
  return () => window.removeEventListener("message", listen);
}
