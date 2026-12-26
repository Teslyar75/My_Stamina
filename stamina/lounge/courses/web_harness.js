/* Запуск учебного HTML, CSS и JavaScript: вывод, ошибки, проверка.
 *
 * Один и тот же файл работает в двух местах: на десктопе — в Edge/Chrome без окна
 * (web_run.py), в вебе — в изолированной рамке (iframe sandbox) на странице курса.
 * Документ, в котором он выполняется, одноразовый и целиком отдан ученику.
 *
 * В проверках (%%check) доступны: assert(условие, текст), $, $$ и набор T.
 */
(() => {
  "use strict";
  const LIMIT = 20000;
  const FILE = "course-code.js";
  const native = { setTimeout: window.setTimeout.bind(window), clearTimeout: window.clearTimeout.bind(window),
    setInterval: window.setInterval.bind(window), clearInterval: window.clearInterval.bind(window) };
  const pause = (ms) => new Promise((done) => native.setTimeout(done, ms));

  // -- вид значений в выводе, как в консоли -----------------------------------
  function show(v, depth = 0, seen = []) {
    if (typeof v === "string") return depth ? JSON.stringify(v) : v;
    if (typeof v === "bigint") return `${v}n`;
    if (typeof v === "symbol") return v.toString();
    if (typeof v === "function") return /^class\b/.test(String(v)) ? `[class ${v.name}]` : `[Function: ${v.name || "(anonymous)"}]`;
    if (v === null || typeof v !== "object") return Object.is(v, -0) ? "-0" : String(v);
    if (v instanceof Error) return `${v.name}: ${v.message}`;
    if (v instanceof Element) return `<${v.localName}${v.id ? "#" + v.id : ""}${[...v.classList].map((c) => "." + c).join("")}>`;
    if (v instanceof Date) return isNaN(v) ? "Invalid Date" : v.toISOString();
    if (v instanceof RegExp) return String(v);
    if (v instanceof Promise) return "Promise {}";
    if (seen.includes(v)) return "[Circular]";
    if (depth > 4) return Array.isArray(v) ? "[Array]" : "[Object]";
    const next = [...seen, v];
    const sub = (x) => show(x, depth + 1, next);
    if (Array.isArray(v) || v instanceof NodeList || v instanceof HTMLCollection) {
      return `[${Array.from(v).slice(0, 200).map(sub).join(", ")}]`;
    }
    if (v instanceof Map) return `Map(${v.size}) {${[...v].map(([k, x]) => `${sub(k)} => ${sub(x)}`).join(", ")}}`;
    if (v instanceof Set) return `Set(${v.size}) {${[...v].map(sub).join(", ")}}`;
    const kind = Object.getPrototypeOf(v)?.constructor?.name;
    const body = Object.keys(v).slice(0, 200)
      .map((k) => `${/^[\p{L}_$][\p{L}\d_$]*$/u.test(k) ? k : JSON.stringify(k)}: ${sub(v[k])}`).join(", ");
    return `${kind && kind !== "Object" ? kind + " " : ""}{${body}}`;
  }

  // -- учебное окружение: таймеры на учёте, сеть и хранилище — свои --------------
  const live = new Set();
  window.setTimeout = (fn, ms, ...args) => {
    const id = native.setTimeout(() => { live.delete(id); fn(...args); }, ms);
    live.add(id);
    return id;
  };
  window.setInterval = (fn, ms, ...args) => {
    const id = native.setInterval(fn, ms, ...args);
    live.add(id);
    return id;
  };
  window.clearTimeout = window.clearInterval = (id) => {
    live.delete(id);
    native.clearTimeout(id);
  };

  const API = {
    "/api/ships": [{ id: 1, name: "Orion", fuel: 80 }, { id: 2, name: "Vega", fuel: 15 }, { id: 3, name: "Lyra", fuel: 50 }],
    "/api/crew": [{ id: 1, name: "Ада", ship: 1 }, { id: 2, name: "Чен", ship: 1 }, { id: 3, name: "Боб", ship: 2 }],
  };
  const requests = [];
  window.fetch = async (url, options = {}) => {
    const path = String(url);
    const method = (options.method || "GET").toUpperCase();
    requests.push({ url: path, method, body: options.body, headers: options.headers });
    await pause(20);
    options.signal?.throwIfAborted();
    const json = (data, status) => new Response(JSON.stringify(data), { status, headers: { "Content-Type": "application/json" } });
    if (path === "/api/down") throw new TypeError("Failed to fetch");
    const [, base, id] = /^(\/api\/\w+)(?:\/(\d+))?$/.exec(path) || [];
    const rows = API[base];
    if (!rows) return json({ error: "не найдено" }, 404);
    if (method === "POST") return json({ id: rows.length + 1, ...JSON.parse(options.body || "{}") }, 201);
    if (!id) return json(rows, 200);
    const row = rows.find((r) => r.id === Number(id));
    return row ? json(row, 200) : json({ error: "не найдено" }, 404);
  };

  const box = new Map();
  Object.defineProperty(window, "localStorage", { configurable: true, value: {
    getItem: (k) => (box.has(String(k)) ? box.get(String(k)) : null),
    setItem: (k, v) => void box.set(String(k), String(v)),
    removeItem: (k) => void box.delete(String(k)),
    clear: () => box.clear(),
    key: (n) => [...box.keys()][n] ?? null,
    get length() { return box.size; },
  } });

  let prevented = null;                       // отменил ли ученик отправку формы
  window.addEventListener("submit", (e) => { prevented = e.defaultPrevented; e.preventDefault(); });
  window.addEventListener("click", (e) => {   // ссылка не должна увести с учебной страницы
    const a = e.target instanceof Element && e.target.closest("a[href]");
    if (a && !a.getAttribute("href").startsWith("#")) e.preventDefault();
  });

  // -- страница ---------------------------------------------------------------
  const style = document.createElement("style");
  let page = null;                            // разобранный HTML ученика

  function render(job) {
    for (const id of live) native.clearTimeout(id);
    live.clear();
    box.clear();
    requests.length = 0;
    document.documentElement.removeAttribute("style");
    for (const a of [...document.body.attributes]) document.body.removeAttribute(a.name);
    const fresh = document.body.cloneNode(false);      // вместе со старыми обработчиками
    document.body.replaceWith(fresh);
    page = new DOMParser().parseFromString(job.lang === "html" ? job.code : job.page || "", "text/html");
    for (const a of page.body.attributes) fresh.setAttribute(a.name, a.value);
    fresh.innerHTML = page.body.innerHTML;
    style.textContent = [...page.querySelectorAll("head style")].map((s) => s.textContent).join("\n")
      + "\n" + (job.lang === "css" ? job.code : "");
    document.head.append(style);
  }

  // -- выполнение кода ученика -------------------------------------------------
  function where(error, code) {
    const line = Number(new RegExp(FILE.replace(".", "\\.") + ":(\\d+)").exec(error?.stack || "")?.[1]) - 1;
    const row = code.split("\n")[line - 1];
    const text = error instanceof Error ? `${error.name}: ${error.message}` : `Ошибка: ${show(error, 1)}`;
    return row === undefined ? text : `Строка ${line}: ${row.trim()}\n${text}`;
  }

  // -- защита от вечных циклов: рамка в вебе делит поток со страницей курса ----------
  let ticks = 0, since = 0, fresh = true;
  let endless = false;
  window.__tick = () => {
    if (fresh) {                                       // новый кусок работы: счёт заново
      fresh = false;
      ticks = 0;
      since = performance.now();
      native.setTimeout(() => { fresh = true; }, 0);
    }
    ticks += 1;
    if (ticks > 1e8 || (ticks % 1024 === 0 && performance.now() - since > 3000)) {
      endless = true;
      throw Object.assign(new Error("проверь, меняется ли условие цикла"), { name: "Похоже на бесконечный цикл" });
    }
    return true;
  };

  /** Вставить счётчик в условия while и for(;;), не задевая строки, комментарии и шаблоны. */
  function guard(code) {
    let out = "", i = 0, last = "";                    // last — последнее значащее слово или знак
    const loops = [];                                  // открытые скобки: {depth, semi} у for
    let depth = 0;
    const braces = [];                                 // для ${ } внутри шаблонов
    const copy = (n) => { out += code.slice(i, i + n); i += n; };
    const template = () => {                           // до ` или до ${
      while (i < code.length) {
        if (code[i] === "\\") copy(2);
        else if (code[i] === "`") return copy(1);
        else if (code.startsWith("${", i)) { copy(2); braces.push("tpl"); return undefined; }
        else copy(1);
      }
      return undefined;
    };
    while (i < code.length) {
      const c = code[i], rest = code.slice(i, i + 2);
      let m;
      if (rest === "//") { copy((code.indexOf("\n", i) + 1 || code.length + 1) - 1 - i); continue; }
      if (rest === "/*") { copy((code.indexOf("*/", i + 2) + 2 || code.length + 2) - i); continue; }
      if (/\s/.test(c)) { copy(1); continue; }
      if (c === '"' || c === "'") {
        m = /^(["'])(?:\\[\s\S]|(?!\1)[^\\\n])*\1?/.exec(code.slice(i));
        copy(m[0].length); last = "str"; continue;
      }
      if (c === "`") { copy(1); template(); last = "str"; continue; }
      if (c === "/" && (!last || /^(?:[(,=:[!&|?{};+\-*%~^<>]|return|typeof|case|in|of|do|else|void|delete|throw|new|await|yield)$/.test(last))) {
        m = /^\/(?:\\.|\[(?:\\.|[^\]\\\n])*\]|[^/\\\n[])+\/\w*/.exec(code.slice(i));
        if (m) { copy(m[0].length); last = "str"; continue; }
      }
      m = /^[\p{L}\p{N}_$#]+/u.exec(code.slice(i, i + 80));
      if (m) {
        const loop = (m[0] === "while" || m[0] === "for") && last !== "." && /^\s*\(/.exec(code.slice(i + m[0].length));
        copy(m[0].length);
        last = m[0];
        if (loop) {
          copy(loop[0].length);
          depth += 1;
          if (m[0] === "while") out += "__tick(),";
          else loops.push(depth);
          last = "(";
        }
        continue;
      }
      if ("([{".includes(c)) { depth += 1; if (c === "{") braces.push("{"); }
      if (")]}".includes(c)) { if (loops.at(-1) === depth) loops.pop(); depth -= 1; }
      copy(1);
      last = c;
      if (c === "}" && braces.pop() === "tpl") { depth += 1; template(); last = "str"; }
      if (c === ";" && loops.at(-1) === depth) {       // первая ; в for: дальше условие
        loops.pop();
        out += /^\s*;/.test(code.slice(i)) ? "__tick()" : "__tick(),";
      }
    }
    return out;
  }

  /** Код ученика и проверка — в одной функции: проверка видит его имена. */
  function compile(code, check) {
    const safe = build(guard(code), code, check);
    return safe.failed ? build(code, code, check) : safe;       // ошибку показываем по исходному тексту
  }

  function build(text, code, check) {
    let failed = null;
    const onError = (e) => {
      const row = code.split("\n")[e.lineno - 2];
      failed = `${row === undefined ? "" : `Строка ${e.lineno - 1}: ${row.trim()}\n`}${e.message.replace(/^Uncaught /, "").replace(/Failed to execute .*?: (?=\S)/, "")}`;
      e.preventDefault();
    };
    window.addEventListener("error", onError);
    const script = document.createElement("script");
    script.textContent = `window.__course = async function (console, alert) { "use strict"; {\n${text}\n;return async (assert, $, $$, T) => {\n${check}\n}}}\n//# sourceURL=${FILE}`;
    delete window.__course;
    document.head.append(script);
    script.remove();
    window.removeEventListener("error", onError);
    return { main: window.__course, failed };
  }

  async function execute(code, check = "") {
    const lines = [];
    const run = { output: "", error: "", verify: null };
    const log = (...args) => { if (lines.length < 2000) lines.push(args.map((a) => show(a)).join(" ")); };
    const console = { ...window.console, log, info: log, debug: log, warn: log, error: log, assert() {}, clear() { lines.length = 0; },
      table: (rows) => Array.from(rows).forEach((r) => log(r)) };
    const { main, failed } = compile(code, check);
    if (failed || !main) return { ...run, error: failed || "Код не удалось прочитать." };
    const late = (e) => { run.error ||= where(e.reason ?? e.error, code); e.preventDefault(); };
    window.addEventListener("unhandledrejection", late);
    window.addEventListener("error", late);
    try {
      const pending = Symbol("ещё идёт");
      const result = await Promise.race([main(console, (text) => log("alert: " + text)), pause(4000).then(() => pending)]);
      if (result === pending) run.error = "Код ждёт промис, который не завершается.";
      else run.verify = result;
      for (let n = 0; live.size && n < 150; n += 1) await pause(20);   // дать сработать таймерам
      await pause(5);
    } catch (error) {
      run.error = where(error, code);
    }
    run.output = lines.join("\n").slice(0, LIMIT);
    run.stop = () => {
      window.removeEventListener("unhandledrejection", late);
      window.removeEventListener("error", late);
    };
    return run;
  }

  // -- помощники проверок -------------------------------------------------------
  class Wrong extends Error {}
  const assert = (ok, text) => { if (!ok) throw new Wrong(text || "Результат не совпал с ожидаемым."); };
  const $ = (sel, root = document) => root.querySelector(sel);
  const $$ = (sel, root = document) => [...root.querySelectorAll(sel)];

  function equal(a, b) {
    if (Object.is(a, b)) return true;
    if (typeof a !== "object" || typeof b !== "object" || !a || !b) return false;
    if (Array.isArray(a) !== Array.isArray(b)) return false;
    if (a instanceof Map || a instanceof Set) return a.constructor === b.constructor && equal([...a], [...b]);
    if (a instanceof Date) return b instanceof Date && +a === +b;
    const ka = Object.keys(a), kb = Object.keys(b);
    return ka.length === kb.length && ka.every((k) => Object.hasOwn(b, k) && equal(a[k], b[k]));
  }

  const px = (n, unit) => Number(n) * (unit === "px" ? 1 : 16);

  /** Подходит ли условие @media под заданные ширину и настройки. */
  function matches(text, { width = 1024, dark = false, reduced = false } = {}) {
    return text.toLowerCase().split(",").some((query) => !/\bprint\b/.test(query) && [...query.matchAll(/\(([^()]+)\)/g)].every(([, c]) => {
      let m = /^(min|max)-width:\s*([\d.]+)(px|r?em)$/.exec(c.trim());
      if (m) return m[1] === "min" ? width >= px(m[2], m[3]) : width <= px(m[2], m[3]);
      if (/^prefers-color-scheme:\s*dark$/.test(c.trim())) return dark;
      if (/^prefers-color-scheme:\s*light$/.test(c.trim())) return !dark;
      if (/^prefers-reduced-motion/.test(c.trim())) return /no-preference/.test(c) ? !reduced : reduced;
      const cmp = { "<": (a, b) => a < b, "<=": (a, b) => a <= b, ">": (a, b) => a > b, ">=": (a, b) => a >= b };
      m = /^(?:([\d.]+)(px|r?em)\s*(<=?|>=?)\s*)?width(?:\s*(<=?|>=?)\s*([\d.]+)(px|r?em))?$/.exec(c.trim());
      return Boolean(m) && (!m[1] || cmp[m[3]](px(m[1], m[2]), width)) && (!m[4] || cmp[m[4]](width, px(m[5], m[6])));
    }));
  }

  const allRules = (list = style.sheet.cssRules) => [...list].flatMap((r) => [r, ...(r.cssRules ? allRules(r.cssRules) : [])]);

  function makeTools(job, run) {
    const conditions = new Map();
    return {
      code: job.code,
      output: run.output,
      doc: page,                                     // HTML ученика целиком, вместе с head
      requests,
      wait: pause,
      equal,
      show: (v) => show(v, 1),
      same: (got, want, text) => assert(equal(got, want), `${text ? text + ". " : ""}Ожидается ${show(want, 1)}, получено ${show(got, 1)}`),
      css: (el, prop, pseudo) => getComputedStyle(typeof el === "string" ? $(el) : el, pseudo).getPropertyValue(prop),
      box: (el) => (typeof el === "string" ? $(el) : el).getBoundingClientRect(),
      rules: allRules,
      /** Правило с таким селектором: для :hover и других состояний, которые нельзя включить из кода. */
      rule: (sel) => allRules().filter((r) => r.selectorText)
        .find((r) => r.selectorText.split(",").some((s) => s.trim().replace(/\s+/g, " ") === sel)),
      /** Показать страницу как на экране такой ширины: включает и выключает блоки @media. */
      screen(options) {
        for (const r of allRules()) {
          if (!(r instanceof CSSMediaRule)) continue;
          if (!conditions.has(r)) conditions.set(r, r.media.mediaText);
          r.media.mediaText = matches(conditions.get(r), options) ? "all" : "not all";
        }
        document.documentElement.style.width = `${options.width ?? 1024}px`;
      },
      click: (el) => (typeof el === "string" ? $(el) : el).click(),
      type(el, value) {
        const input = typeof el === "string" ? $(el) : el;
        input.value = value;
        input.dispatchEvent(new Event("input", { bubbles: true }));
        input.dispatchEvent(new Event("change", { bubbles: true }));
      },
      key: (el, key) => (typeof el === "string" ? $(el) : el)
        .dispatchEvent(new KeyboardEvent("keydown", { key, bubbles: true, cancelable: true })),
      submit(el) {
        prevented = null;
        const form = typeof el === "string" ? $(el) : el;
        form.dispatchEvent(new Event("submit", { bubbles: true, cancelable: true }));
        return prevented;
      },
      async throws(fn, kind = Error) {
        try { await fn(); } catch (e) { return e instanceof kind; }
        return false;
      },
    };
  }

  const norm = (text) => text.trim().split("\n").map((l) => l.trimEnd()).join("\n");

  /** {lang, code, page, check, solution, mode} → {output, error, ok, message, image}. */
  window.runWebJob = async (job) => {
    const res = { output: "", error: "", ok: false, message: "", image: "" };
    const checking = job.mode === "check";
    render(job);
    const js = job.lang === "js";
    endless = false;
    const run = js ? await execute(job.code, checking ? job.check : "") : { output: "", error: "", stop() {} };
    res.output = run.output;
    res.error = run.error;
    if (endless) res.endless = true;
    if (!checking || run.error) return res;
    try {
      if (job.check) {
        const verify = js ? run.verify : await compile("", job.check).main(window.console, () => {});
        await verify(assert, $, $$, makeTools(job, run));
        if (run.error) throw new Wrong(run.error);
        res.ok = true;
      } else {
        run.stop();
        render(job);
        const want = await execute(job.solution);
        want.stop?.();
        res.ok = !want.error && norm(want.output) === norm(run.output);
        if (!res.ok) res.message = `Вывод отличается. Ожидается:\n${norm(want.output).slice(0, 1500)}${want.error}`;
      }
    } catch (e) {
      res.message = e instanceof Wrong ? e.message : `Проверка не нашла нужного: ${e?.name}: ${e?.message}`;
    }
    run.stop?.();
    if (endless) res.endless = true;
    if (!js) render(job);                             // вернуть вид после проверок ширины
    return res;
  };
})();
