import assert from "node:assert/strict";
import test from "node:test";
import { AccountError, blockedByBrowser, cleanServer, login, register, serverInfo } from "../src/star/api.ts";
import { TEXTS } from "../src/star/texts.ts";

type Reply = [status: number, body: unknown];
function server(replies: Record<string, Reply>) {
  const seen: { path: string; body: Record<string, unknown> }[] = [];
  globalThis.fetch = (async (url: string, init: { body?: string }) => {
    const path = new URL(url).pathname;
    seen.push({ path, body: JSON.parse(init.body ?? "{}") });
    const [status, body] = replies[path] ?? [404, { detail: "Not Found" }];
    return new Response(JSON.stringify(body), { status });
  }) as typeof fetch;
  return seen;
}
const code = (c: string) => (e: unknown) => e instanceof AccountError && e.code === c;
const S = "http://10.0.0.5:8000";
const ME = { token: "t", summary: { account: { nickname: "Нова" }, summary: { rank_name: "Кадет", xp: 5 } } };

test("адрес сервера", () => {
  assert.equal(cleanServer(" 192.168.0.104:8000 "), "http://192.168.0.104:8000");
  assert.equal(cleanServer("star.example.com/app"), "https://star.example.com");
  for (const bad of ["", "два слова", "ftp://x", "javascript://x"]) assert.equal(cleanServer(bad), null);
  assert.equal(blockedByBrowser(S, "https:"), true);
  assert.equal(blockedByBrowser("https://a.b", "https:"), false);
  assert.equal(blockedByBrowser(S, ""), false);
});
test("регистрация: аккаунт, занятый позывной и чужой сервер", async () => {
  const seen = server({ "/api/v1/auth/register": [200, ME] });
  assert.deepEqual(await register(S, { nickname: " Нова ", password: "12345678", consent: "self" }), { token: "t", profile: { nickname: "Нова", rank: "Кадет", xp: 5 } });
  assert.equal(seen[0].body.nickname, "Нова");
  assert.equal(seen[0].body.client, "mobile");
  server({ "/api/v1/auth/register": [401, { detail: { code: "bad_pin" } }] });
  await assert.rejects(register(S, { nickname: "Нова", password: "12345678" }), code("pin_needed"));
  await assert.rejects(register(S, { nickname: "Нова", password: "12345678", pin: "1" }), code("bad_pin"));
  server({});
  await assert.rejects(serverInfo(S), code("old"));
});
test("вход: пилот без аккаунта входит кодом доступа", async () => {
  server({ "/api/v1/auth/login": [401, { detail: { code: "bad_credentials" } }], "/api/pilots/login": [200, { token: "p", callsign: "Старый", xp: 9 }] });
  assert.deepEqual(await login(S, { nickname: "старый", password: "1234" }), { token: "p", profile: { nickname: "Старый", rank: "", xp: 9 } });
  server({ "/api/v1/auth/login": [401, { detail: { code: "bad_credentials" } }], "/api/pilots/login": [401, { detail: "bad pin" }] });
  await assert.rejects(login(S, { nickname: "старый", password: "0" }), code("bad_credentials"));
});
test("тексты есть на семи языках", () => {
  assert.equal(Object.keys(TEXTS).length, 7);
  for (const [lang, t] of Object.entries(TEXTS)) for (const k of Object.keys(TEXTS.ru)) assert.ok(t[k as keyof typeof t], `${lang}.${k}`);
});
