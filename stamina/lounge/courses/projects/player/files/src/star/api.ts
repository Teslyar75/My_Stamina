/** Аккаунт Star Typing: те же адреса и правила, что у сайта (backend/app/api_accounts.py). */
export type Info = { public: boolean };
export type Profile = { nickname: string; rank: string; xp: number };
export type Entered = { token: string; profile: Profile };

export class AccountError extends Error {
  readonly code: string;
  readonly wait: number;
  constructor(code: string, wait = 0) {
    super(code);
    this.code = code;
    this.wait = wait;
  }
}

/** Адрес, введённый руками: «192.168.0.104:8000», «star.example.com». Не адрес — null. */
export function cleanServer(raw: string): string | null {
  const text = raw.trim();
  if (!text || /\s/.test(text)) return null;
  if (/:\/\//.test(text) && !/^https?:\/\//i.test(text)) return null;
  const local = /^(localhost|\d+\.\d+\.\d+\.\d+|\[)/i.test(text);
  try {
    const url = new URL(/^https?:\/\//i.test(text) ? text : (local ? "http://" : "https://") + text);
    return /^https?:$/.test(url.protocol) && url.hostname ? `${url.protocol}//${url.host}` : null;
  } catch {
    return null;
  }
}

/** Страница по https не может обращаться к http: браузер не пустит. */
export const blockedByBrowser = (server: string, page: string): boolean =>
  page === "https:" && server.startsWith("http:") && !/^http:\/\/(localhost|127\.0\.0\.1)(:|$)/.test(server);

export async function call<T>(server: string, path: string, body?: unknown, token = "", method?: string): Promise<T> {
  const abort = new AbortController();
  const timer = setTimeout(() => abort.abort(), 15_000);
  try {
    const r = await fetch(server + path, {
      method: method ?? (body === undefined ? "GET" : "POST"),
      credentials: "omit",
      signal: abort.signal,
      headers: { ...(body === undefined ? {} : { "Content-Type": "application/json" }), ...(token ? { Authorization: `Bearer ${token}` } : {}) },
      ...(body === undefined ? {} : { body: JSON.stringify(body) }),
    });
    const data = await r.json().catch(() => null);
    if (r.ok) {
      if (data === null) throw new AccountError("old");
      return data as T;
    }
    const d = data?.detail;
    if (r.status === 404) throw new AccountError("old");
    if (r.status === 429 && typeof d?.code !== "string") throw new AccountError("too_many");
    if (r.status === 401 && typeof d?.code !== "string") throw new AccountError("login_required");
    throw new AccountError(typeof d?.code === "string" ? d.code : "net", Number(d?.retry_after) || 0);
  } catch (e) {
    throw e instanceof AccountError ? e : new AccountError("net");
  } finally {
    clearTimeout(timer);
  }
}

type Summary = { account?: { nickname?: string }; pilot?: { callsign?: string }; summary?: { rank_name?: string; xp?: number } };
export const toProfile = (s: Summary | undefined, nick = ""): Profile => ({
  nickname: s?.account?.nickname || s?.pilot?.callsign || nick,
  rank: s?.summary?.rank_name || "",
  xp: Number(s?.summary?.xp) || 0,
});

export async function serverInfo(server: string): Promise<Info> {
  const r = await call<{ public?: unknown; password_min?: unknown }>(server, "/api/v1/auth/info");
  if (typeof r.password_min !== "number") throw new AccountError("old");
  return { public: !!r.public };
}

export const summary = async (server: string, token: string): Promise<Profile> =>
  toProfile(await call<Summary>(server, "/api/v1/me/summary", undefined, token));

export type Form = { nickname: string; password: string; consent?: string; pin?: string | null; device?: string };

export async function register(server: string, f: Form): Promise<Entered> {
  const nickname = f.nickname.trim();
  try {
    const r = await call<{ token: string; summary: Summary }>(server, "/api/v1/auth/register", {
      nickname, password: f.password, consent: f.consent ?? "", pin: f.pin ?? "", client: "mobile", device: f.device ?? "",
    });
    return { token: r.token, profile: toProfile(r.summary, nickname) };
  } catch (e) {
    // Позывной уже есть, но без аккаунта: сервер на GO отвечает bad_pin и тогда, когда код ещё не спрашивали.
    if (e instanceof AccountError && e.code === "bad_pin" && !f.pin) throw new AccountError("pin_needed");
    throw e;
  }
}

export async function login(server: string, f: Form): Promise<Entered> {
  const nickname = f.nickname.trim();
  try {
    const r = await call<{ token: string; summary: Summary }>(server, "/api/v1/auth/login", {
      nickname, password: f.password, client: "mobile", device: f.device ?? "",
    });
    return { token: r.token, profile: toProfile(r.summary, nickname) };
  } catch (e) {
    if (!(e instanceof AccountError) || e.code !== "bad_credentials") throw e;
    // Пилот без аккаунта входит здесь же — позывным и кодом доступа, как на сайте.
    try {
      const p = await call<{ token: string; callsign: string; xp?: number }>(server, "/api/pilots/login", { callsign: nickname, pin: f.password });
      return { token: p.token, profile: { nickname: p.callsign, rank: "", xp: Number(p.xp) || 0 } };
    } catch (e2) {
      throw e2 instanceof AccountError && (e2.code === "pin_locked" || e2.code === "too_many") ? e2 : e;
    }
  }
}

export const logout = (server: string, token: string) => call(server, "/api/v1/auth/logout", {}, token);
