"""Плавающий «📱 Мобильный модуль» — MyLingoStar Mobile внутри Star Typing.

Устроен как плавающая плашка радио (stamina/radio/minibark.py, altpanel.py):
виджет кладётся через `place()` поверх окна программы, таскается мышью за
шапку и едет вместе с окном на любой монитор. Окно НЕ модальное: нет grab_set,
нет перекрытия на весь экран — основная программа под ним живёт своей жизнью
(слайдшоу, радио, музыка), её можно переключать и управлять звуком.

Отличия от радио: плашку можно растягивать по ширине и высоте за края и углы,
а внутри — встроенный браузер WebView2 (webview_host.py) с адресом
http://127.0.0.1:8000/mobile-module/ (MyLingoStar Mobile, который отдаёт
бэкенд Star Typing Web). Если сервер :8000 не запущен или модуль там не найден,
используется встроенная копия сборки stamina/mobile_module/bundle, которую
отдаёт лёгкий локальный http.server на свободном порту 127.0.0.1.
Положение и размер запоминаются в настройках пилота.

Связь с программой (bridge.py, service.py): модуль входит тем же пилотом, берёт
тему и язык программы, а прогресс ходит в обе стороны через общий сервер :8000.

Так же открываются мобильное радио и проигрыватель «Радиорубки» и читалка «Скорочтения»
(``MODULES``, media_bridge.py). Веб-сервер им не нужен: сборки лежат в папке media/, полку,
каталог и PDF читалке отдаёт reader_api.py.
"""
from __future__ import annotations

import json
import os
import socket
import subprocess
import sys
import threading
import tkinter as tk
import urllib.error
import urllib.request
import webbrowser
from dataclasses import dataclass
from pathlib import Path
from urllib.parse import parse_qs, unquote, urlsplit

from stamina import theme
from stamina.hud import HudButton
from stamina.i18n import t as _t
from stamina.radio import drag
from stamina.theme import blend, px

MODULE_URL = "http://127.0.0.1:8000/mobile-module/"
DEV_URL = "http://127.0.0.1:5173/"          # expo start --port 5173 (MyLingoStar Mobile), запасной источник
HEALTH_URL = "http://127.0.0.1:8000/api/health"
GEOM_KEY = "mobile_module_geom"             # {"fx", "fy", "w", "h"} — доли места и размер в px
DEFAULT_W, DEFAULT_H = 400, 740
MIN_W, MIN_H = 320, 480
EDGE = 6                                    # толщина зоны захвата края

@dataclass(frozen=True)
class Module:
    id: str
    icon: str
    title: str
    geom_key: str
    folder: Path            # встроенная сборка
    prefix: str             # адрес, для которого она собрана


HERE = Path(__file__).resolve().parent
MODULES = {m.id: m for m in (
    Module("languages", "📱", _t("Мобильный модуль"), GEOM_KEY, HERE / "bundle", "/mobile-module"),
    Module("radio", "📻", _t("Мобильное радио"), "radio_module_geom", HERE / "media" / "radio-module", "/radio-module"),
    Module("player", "🎵", _t("Проигрыватель"), "player_module_geom", HERE / "media" / "player-module", "/player-module"),
    Module("reader", "📖", _t("Мобильная читалка"), "reader_module_geom", HERE / "media" / "reader-module", "/reader-module"),
    Module("courses", "📘", _t("Справочник по курсам"), "courses_module_geom", HERE / "media" / "courses-module", "/courses-module"),
)}
# Адрес сборок постоянный: по нему браузер хранит библиотеку проигрывателя и ключ Jamendo.
BUNDLE_PORTS = (18760, 18761, 18762)

_panels: dict[str, "MobileModulePanel"] = {}
_hooked = None
_open: set[str] = set()                     # все, кроме языков: вернуть после смены скина


def _settings(app) -> dict:
    return getattr(getattr(app, "store", None), "settings", None) or {}


# ------------------------------------------------------------------- проверки сети
def _http_status(url: str, timeout: float = 2.5) -> int | None:
    """HTTP-код ответа или None, если соединения нет."""
    try:
        req = urllib.request.Request(url, headers={"User-Agent": "StarTyping-MobileModule"})
        with urllib.request.urlopen(req, timeout=timeout) as resp:
            return int(resp.status)
    except urllib.error.HTTPError as e:
        return int(e.code)
    except Exception:  # noqa: BLE001
        return None


def _port_open(port: int) -> bool:
    try:
        with socket.create_connection(("127.0.0.1", port), timeout=0.8):
            return True
    except OSError:
        return False


def probe() -> tuple[str, str]:
    """('ok', url) — модуль доступен; иначе ('down' | 'missing', пояснение)."""
    from stamina.mobile_module import service
    server = service.SyncService.server()
    if server != service.SERVER:                # пилот вошёл в аккаунт: модуль — с того же сервера
        url = server + "/mobile-module/"
        if _http_status(url, 8) == 200:
            return "ok", url
        # Сервер недоступен: копия из программы работает и без него, но без обмена.
        return _bundle_fallback() or ("missing", _t("Сервер {0} не отвечает.").format(server))
    st = _http_status(MODULE_URL)
    if st is not None and 200 <= st < 400:
        return "ok", MODULE_URL
    if st is None and not _port_open(8000):
        dev = _http_status(DEV_URL, 1.5)
        if dev is not None and 200 <= dev < 400:
            return "ok", DEV_URL
        bundled = _bundle_fallback()
        if bundled:
            return bundled
        return "down", _t("Локальный сервер http://127.0.0.1:8000 не запущен.")
    if st == 404:
        dev = _http_status(DEV_URL, 1.5)
        if dev is not None and 200 <= dev < 400:
            return "ok", DEV_URL
        bundled = _bundle_fallback()
        if bundled:
            return bundled
        return "missing", _t("Сервер работает, но мобильный модуль по адресу {0} пока не найден.").format(MODULE_URL)
    bundled = _bundle_fallback()
    if bundled:
        return bundled
    return "missing", _t("Сервер ответил кодом {0} на {1}.").format(st, MODULE_URL)


BUNDLE_DIR = MODULES["languages"].folder   # встроенная копия веб-сборки MyLingoStar Mobile
BUNDLE_PREFIX = "/mobile-module"
_bundle_lock = threading.Lock()
_bundle_server: dict = {"url": None}


def bundle_available() -> bool:
    return (BUNDLE_DIR / "index.html").is_file()


def _bundle_handler_class():
    import functools
    from http.server import SimpleHTTPRequestHandler

    from stamina.mobile_module import reader_api

    class _BundleHandler(SimpleHTTPRequestHandler):
        """Отдаёт встроенные сборки по адресам /mobile-module/..., /radio-module/..., /player-module/..."""

        extensions_map = {
            **SimpleHTTPRequestHandler.extensions_map,
            ".js": "text/javascript",
            ".mjs": "text/javascript",
            ".json": "application/json",
            ".wasm": "application/wasm",
            ".ico": "image/x-icon",
            ".svg": "image/svg+xml",
            ".ttf": "font/ttf",
            ".woff": "font/woff",
            ".woff2": "font/woff2",
        }

        def translate_path(self, path: str) -> str:
            rel = unquote(urlsplit(path).path)
            mod = next((m for m in MODULES.values() if rel == m.prefix or rel.startswith(m.prefix + "/")), None)
            if mod is None:
                return str(BUNDLE_DIR / "__not_found__")
            parts = [x for x in rel[len(mod.prefix):].split("/") if x and x not in (".", "..")]
            target = mod.folder.joinpath(*parts)
            if target.is_dir() and (target / "index.html").is_file():
                target = target / "index.html"
            return str(target)

        def do_GET(self) -> None:  # noqa: N802
            url = urlsplit(self.path)
            if reader_api.owns(url.path):
                self._json(*reader_api.handle("GET", self.path, self.headers))
                return
            if url.path != "/api/radio/nowplaying":
                super().do_GET()
                return
            # Название трека: как у веб-сервера, чтобы модулю было всё равно, где он открыт.
            from stamina.radio.icy import stream_title
            title = stream_title((parse_qs(url.query).get("url") or [""])[0])
            self._json(200, {"title": title or None, "ok": bool(title)})

        def do_POST(self) -> None:  # noqa: N802
            size = int(self.headers.get("Content-Length") or 0)
            if not reader_api.owns(urlsplit(self.path).path) or not 0 < size <= reader_api.MAX_BODY:
                self.close_connection = True
                self._json(413 if size > reader_api.MAX_BODY else 404, {"detail": "not accepted"})
                return
            self._json(*reader_api.handle("POST", self.path, self.headers, self.rfile.read(size)))

        def _json(self, status: int, data) -> None:
            body = json.dumps(data, ensure_ascii=False).encode()
            self.send_response(status)
            self.send_header("Content-Type", "application/json")
            self.send_header("Content-Length", str(len(body)))
            self.end_headers()
            self.wfile.write(body)

        def log_message(self, format: str, *args) -> None:  # noqa: A002
            pass

    return functools.partial(_BundleHandler, directory=str(BUNDLE_DIR))


def start_bundle_server() -> str | None:
    """Запустить (один раз) локальный http.server со встроенной сборкой; вернуть её URL или None."""
    if not bundle_available():
        return None
    with _bundle_lock:
        url = _bundle_server["url"]
        if url and _http_status(url, 1.5) == 200:
            return url
        try:
            from http.server import ThreadingHTTPServer
            srv = None
            for port in (*BUNDLE_PORTS, 0):          # заняты все — любой свободный
                # allow_reuse_address в Windows пустил бы на занятый порт вторую программу
                if port and _port_open(port):
                    continue
                try:
                    srv = ThreadingHTTPServer(("127.0.0.1", port), _bundle_handler_class())
                    break
                except OSError:
                    continue
            if srv is None:
                return None
            srv.daemon_threads = True
            threading.Thread(target=srv.serve_forever, name="mobile-module-bundle", daemon=True).start()
            url = f"http://127.0.0.1:{srv.server_address[1]}{BUNDLE_PREFIX}/"
            _bundle_server["url"] = url
            return url
        except Exception:  # noqa: BLE001
            return None


def media_url(mod: Module) -> str | None:
    """Адрес встроенного радио или проигрывателя; None — сборки нет."""
    if not (mod.folder / "index.html").is_file():
        return None
    base = start_bundle_server()
    return base[: -len(BUNDLE_PREFIX) - 1] + mod.prefix + "/" if base else None


def _bundle_fallback() -> tuple[str, str] | None:
    url = start_bundle_server()
    return ("ok", url) if url else None


def _web_repo() -> Path | None:
    env = os.environ.get("STAR_TYPING_WEB_DIR")
    cands = [Path(env)] if env else []
    cands += [Path(r"D:\Star Typing Web"), Path(__file__).resolve().parents[2].parent / "Star Typing Web"]
    for c in cands:
        try:
            if (c / "backend" / "app").is_dir():
                return c
        except OSError:
            pass
    return None


def start_backend() -> tuple[bool, str]:
    """Запустить uvicorn бэкенда Star Typing Web на 127.0.0.1:8000 (без окна консоли)."""
    if _port_open(8000):
        return True, ""
    repo = _web_repo()
    if repo is None:
        return False, _t("Не найдена папка «Star Typing Web» с бэкендом.")
    backend = repo / "backend"
    py = backend / ".venv" / "Scripts" / "python.exe"
    if not py.is_file():
        py = Path(sys.executable)
    flags = getattr(subprocess, "CREATE_NO_WINDOW", 0) if sys.platform == "win32" else 0
    env = dict(os.environ)
    env.setdefault("STAMINA_REPO_ROOT", str(Path(__file__).resolve().parents[2]))
    from stamina import pilots
    env.setdefault("DESKTOP_DATA_DIR", str(pilots.ROOT_DIR))   # вход без повторного PIN
    try:
        subprocess.Popen(
            [str(py), "-m", "uvicorn", "app.main:app", "--host", "127.0.0.1", "--port", "8000"],
            cwd=str(backend), env=env, stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL,
            stdin=subprocess.DEVNULL, creationflags=flags,
        )
        return True, ""
    except OSError as e:
        return False, str(e)


# ------------------------------------------------------------------------ плашка
class MobileModulePanel(tk.Frame):
    def __init__(self, app, module: str = "languages") -> None:
        self.mod = MODULES[module]
        self.app = app
        self.top = app.winfo_toplevel()
        bg = blend(theme.BG, theme.CYAN, 0.06)
        super().__init__(self.top, bg=bg, highlightthickness=1, highlightbackground=blend(theme.BG, theme.CYAN, 0.55))
        self.bg = bg
        self.browser = None
        self.collapsed = False
        self.current_url: str | None = None
        self._state = "idle"
        self._probe_token = 0
        self._wait_job = None
        self._rs = None
        if module == "languages":
            from stamina.mobile_module.bridge import Bridge
            self.bridge = Bridge(self)
        else:
            from stamina.mobile_module.media_bridge import MediaBridge
            self.bridge = MediaBridge(self)

        g = _settings(app).get(self.mod.geom_key) or {}
        self.w = max(MIN_W, int(g.get("w") or px(DEFAULT_W)))
        self.h = max(MIN_H, int(g.get("h") or px(DEFAULT_H)))
        try:
            self.pos = (drag.clamp01(g["fx"]), drag.clamp01(g["fy"])) if "fx" in g and "fy" in g else None
        except (TypeError, ValueError):
            self.pos = None

        e = px(EDGE)
        # --- шапка
        self.head = tk.Frame(self, bg=blend(theme.BG, theme.CYAN, 0.14), height=px(32))
        self.head.place(x=1, y=1, relwidth=1.0, width=-2, height=px(32))
        self.title = tk.Label(self.head, text=f"⠿ {self.mod.icon} {self.mod.title}", bg=self.head["bg"],
                              fg=blend(theme.CYAN, theme.TEXT, 0.25), font=theme.font(9, True), anchor="w")
        self.title.pack(side=tk.LEFT, fill=tk.BOTH, expand=True, padx=(px(6), 0))
        self.btn_close = HudButton(self.head, "✕", self.close, height=24, width=28, font_size=9, color=theme.RED)
        self.btn_close.pack(side=tk.RIGHT, padx=(px(2), px(4)), pady=px(3))
        self.btn_fold = HudButton(self.head, "—", self.toggle_collapse, height=24, width=28, font_size=9,
                                  color=theme.MUTED)
        self.btn_fold.pack(side=tk.RIGHT, padx=px(2), pady=px(3))
        self.btn_reload = HudButton(self.head, "⟳", self.reload, height=24, width=28, font_size=10, color=theme.CYAN)
        self.btn_reload.pack(side=tk.RIGHT, padx=px(2), pady=px(3))

        self.btn_phone = HudButton(self.head, "📲", self._to_phone, height=24, width=32, font_size=9, color=theme.AMBER)
        self.btn_phone.pack(side=tk.RIGHT, padx=px(2), pady=px(3))

        self.sync_label = tk.Label(self.head, text="", bg=self.head["bg"], fg=theme.MUTED, font=theme.font(8))
        self.sync_label.pack(side=tk.RIGHT, padx=px(4))

        # --- тело: браузер или запасной экран
        self.body = tk.Frame(self, bg=theme.BG)
        self.fallback = tk.Frame(self.body, bg=theme.BG)
        self.fb_title = tk.Label(self.fallback, text="", bg=theme.BG, fg=theme.AMBER, font=theme.font(11, True),
                                 wraplength=px(300), justify="center")
        self.fb_title.pack(pady=(px(30), px(8)), padx=px(14))
        self.fb_text = tk.Label(self.fallback, text="", bg=theme.BG, fg=theme.TEXT, font=theme.font(9),
                                wraplength=px(310), justify="center")
        self.fb_text.pack(padx=px(14), pady=(0, px(12)))
        self.fb_btns = tk.Frame(self.fallback, bg=theme.BG)
        self.fb_btns.pack()
        self.btn_retry = HudButton(self.fb_btns, _t("⟳ Повторить"), self.reload, height=30, color=theme.CYAN)
        self.btn_start = HudButton(self.fb_btns, _t("▶ Запустить сервер"), self._start_server, height=30,
                                   color=theme.GREEN)
        self.btn_browser = HudButton(self.fb_btns, _t("Открыть в браузере"), self._open_external, height=30,
                                     color=theme.MUTED)

        # --- ручки изменения размера: 4 края + 4 угла (поверх, по периметру)
        self._grips = []
        spec = {
            "n": dict(x=e, y=0, relwidth=1.0, width=-2 * e, height=3),
            "s": dict(x=e, rely=1.0, y=-e, relwidth=1.0, width=-2 * e, height=e),
            "w": dict(x=0, y=px(34), width=e, relheight=1.0, height=-(px(34) + e)),
            "e": dict(relx=1.0, x=-e, y=px(34), width=e, relheight=1.0, height=-(px(34) + e)),
            "nw": dict(x=0, y=0, width=e + 4, height=e + 2),
            "ne": dict(relx=1.0, x=-(e + 4), y=0, width=e + 4, height=e + 2),
            "sw": dict(x=0, rely=1.0, y=-(e + 6), width=e + 6, height=e + 6),
            "se": dict(relx=1.0, x=-(e + 6), rely=1.0, y=-(e + 6), width=e + 6, height=e + 6),
        }
        cursors = {"n": "sb_v_double_arrow", "s": "sb_v_double_arrow", "w": "sb_h_double_arrow",
                   "e": "sb_h_double_arrow", "nw": "size_nw_se", "se": "size_nw_se",
                   "ne": "size_ne_sw", "sw": "size_ne_sw"}
        for side, kw in spec.items():
            grip = tk.Frame(self, bg=bg, cursor=cursors[side])
            if side == "se":
                grip.configure(bg=blend(bg, theme.CYAN, 0.45))
            grip.place(**kw)
            grip.bind("<ButtonPress-1>", lambda ev, s=side: self._rs_press(ev, s))
            grip.bind("<B1-Motion>", self._rs_motion)
            grip.bind("<ButtonRelease-1>", self._rs_release)
            self._grips.append(grip)
        self._corner = self._grips[-1]

        self.drag = drag.Dragger(self, self.top, [self.head, self.title], self.pos, self._pos_changed)
        self.top.bind("<Configure>", self._on_top_configure, add="+")
        self._layout_body()

    # ---------------------------------------------------------------- показ
    def show(self) -> None:
        if self.collapsed:
            self.toggle_collapse()
        self._place()
        self.lift()
        for gp in self._grips:
            gp.lift()
        if self._state in ("idle", "fallback"):
            self.reload()

    def _geometry(self) -> tuple[int, int, int, int]:
        cw, ch = max(1, self.top.winfo_width()), max(1, self.top.winfo_height())
        w = min(self.w, cw)
        self._clamped_w = self.w > cw
        self._clamped_h = (not self.collapsed) and self.h > ch
        h = px(36) if self.collapsed else min(self.h, ch)
        if self.pos is None:
            shift = px(430) if self.mod.id == "player" else px(24)   # радио и проигрыватель — рядом
            x, y = max(0, cw - w - shift), max(0, (ch - h) // 3)
            if self.mod.id != "languages":        # не закрываем кнопку соседнего модуля в шапке отсека
                y = px(130)
                h = h if self.collapsed else max(min(MIN_H, ch), min(h, ch - y - px(28)))
        else:
            x, y = drag.from_frac(self.pos, w, h, cw, ch)
        x = max(0, min(x, cw - w))
        y = max(0, min(y, ch - h))
        return x, y, w, h

    def _place(self) -> None:
        x, y, w, h = self._geometry()
        self.place(in_=self.top, x=x, y=y, width=w, height=h, anchor="nw")
        self.lift()
        for gp in self._grips:
            gp.lift()

    def _layout_body(self) -> None:
        e = px(EDGE)
        if self.collapsed:
            self.body.place_forget()
        else:
            self.body.place(x=e, y=px(34), relwidth=1.0, width=-(2 * e), relheight=1.0, height=-(px(34) + e))

    def _on_top_configure(self, ev) -> None:
        if ev.widget is self.top and self.winfo_ismapped():
            self._place()

    def _pos_changed(self, pos) -> None:
        self.pos = pos
        self._place()
        self._save()

    def _save(self) -> None:
        try:
            st = self.app.store.settings
            fx, fy = self.pos if self.pos is not None else (None, None)
            data = {"w": int(self.w), "h": int(self.h)}
            if fx is not None:
                data.update(fx=round(float(fx), 4), fy=round(float(fy), 4))
            st[self.mod.geom_key] = data
            self.app.store.save_settings()
        except Exception:  # noqa: BLE001
            pass

    # ------------------------------------------------------ изменение размера
    def _rs_press(self, ev, side: str) -> None:
        if self.collapsed and "n" in side or self.collapsed and side == "s":
            return
        x, y, w, h = self._geometry()
        self._rs = (side, ev.x_root, ev.y_root, x, y, w, h if not self.collapsed else self.h)

    def _rs_motion(self, ev) -> None:
        if not self._rs:
            return
        side, sx, sy, x0, y0, w0, h0 = self._rs
        dx, dy = ev.x_root - sx, ev.y_root - sy
        cw, ch = self.top.winfo_width(), self.top.winfo_height()
        x, y, w, h = x0, y0, w0, h0
        if "e" in side:
            w = w0 + dx
        if "s" in side:
            h = h0 + dy
        if "w" in side:
            w = w0 - dx
        if side == "n" or side in ("nw", "ne"):
            h = h0 - dy
        w = max(min(MIN_W, cw), min(w, cw))
        h = max(min(MIN_H, ch), min(h, ch))
        if "w" in side:
            x = x0 + (w0 - w)
        if side == "n" or side in ("nw", "ne"):
            y = y0 + (h0 - h)
        x = max(0, min(x, cw - w))
        y = max(0, min(y, ch - h))
        # запоминаем желаемый размер: если окно программы временно меньше, плашка
        # ужимается только на показ, а при увеличении окна возвращает свой размер
        if not getattr(self, "_clamped_w", False):
            self.w = int(w)
        if not getattr(self, "_clamped_h", False):
            self.h = int(h)
        self.pos = drag.to_frac(int(x), int(y), int(w), int(h), cw, ch)
        self.place_configure(x=int(x), y=int(y), width=int(w), height=int(h))
        if self.browser is not None:
            self.browser.fit()

    def _rs_release(self, _ev) -> None:
        if self._rs:
            self._rs = None
            self._save()

    # --------------------------------------------------------- свернуть/закрыть
    def toggle_collapse(self) -> None:
        self.collapsed = not self.collapsed
        self.btn_fold.set_text("▢" if self.collapsed else "—")
        for gp in self._grips:
            if self.collapsed:
                gp.place_forget()
        if not self.collapsed:
            self._restore_grips()
        self._layout_body()
        if self.browser is not None:
            self.browser.set_visible(not self.collapsed)
        self._place()

    def _restore_grips(self) -> None:
        e = px(EDGE)
        spec = {
            "n": dict(x=e, y=0, relwidth=1.0, width=-2 * e, height=3),
            "s": dict(x=e, rely=1.0, y=-e, relwidth=1.0, width=-2 * e, height=e),
            "w": dict(x=0, y=px(34), width=e, relheight=1.0, height=-(px(34) + e)),
            "e": dict(relx=1.0, x=-e, y=px(34), width=e, relheight=1.0, height=-(px(34) + e)),
            "nw": dict(x=0, y=0, width=e + 4, height=e + 2),
            "ne": dict(relx=1.0, x=-(e + 4), y=0, width=e + 4, height=e + 2),
            "sw": dict(x=0, rely=1.0, y=-(e + 6), width=e + 6, height=e + 6),
            "se": dict(relx=1.0, x=-(e + 6), rely=1.0, y=-(e + 6), width=e + 6, height=e + 6),
        }
        for gp, kw in zip(self._grips, spec.values()):
            gp.place(**kw)
            gp.lift()

    def close(self) -> None:
        _open.discard(self.mod.id)
        self._save()
        self.bridge.closed()
        if self._wait_job:
            try:
                self.after_cancel(self._wait_job)
            except tk.TclError:
                pass
            self._wait_job = None
        if self.browser is not None:
            self.browser.close()
            self.browser = None
        self._state = "idle"
        self.place_forget()

    # ------------------------------------------------------------- содержимое
    def _to_phone(self) -> None:
        from stamina.mobile_module import phone
        phone.open_dialog(self.app, self.mod.id)

    def reload(self) -> None:
        self._probe_token += 1
        token = self._probe_token
        if self.mod.id != "languages":
            url = media_url(self.mod)
            if url:
                self._open_module(url)
            else:
                self._show_fallback(_t("Модуль не загрузился"), _t("В программе нет файлов модуля. Обновите программу."))
            return
        self._show_fallback(_t("Загрузка…"), _t("Проверяю мобильный модуль на локальном сервере…"), retry=False)

        box: dict = {}

        def work():
            try:
                box["res"] = probe()
            except Exception as exc:  # noqa: BLE001
                box["res"] = ("missing", str(exc))

        threading.Thread(target=work, daemon=True).start()

        def poll():
            if token != self._probe_token or not self.winfo_exists():
                return
            if "res" not in box:
                self.after(150, poll)
                return
            self._after_probe(*box["res"])

        self.after(150, poll)

    def _after_probe(self, kind: str, info: str) -> None:
        if kind == "ok":
            self._open_module(info)
        elif kind == "down":
            self._show_fallback(_t("Мобильный модуль недоступен"),
                                info + "\n\n" + _t("Нажмите «Запустить сервер» или запустите Star Typing Web, "
                                                     "затем «Повторить»."), start=True)
        else:
            self._show_fallback(_t("Мобильный модуль недоступен"),
                                info + "\n\n" + _t("Когда модуль будет опубликован на сервере, нажмите «Повторить»."))

    def _open_module(self, url: str) -> None:
        from stamina.mobile_module.webview_host import EmbeddedBrowser
        self.current_url = url                 # нужен и кнопке «Открыть в браузере», если окно не встроится
        self.fallback.place_forget()
        if self.browser is None:
            self.browser = EmbeddedBrowser(self.body, on_ready=self._on_browser_ready,
                                           on_navigated=self._on_navigated,
                                           on_message=self.bridge.on_message, background=theme.BG)
        if self.browser.error:
            err = self.browser.error
            self.browser.close()
            self.browser = None
            self._show_fallback(_t("Не удалось открыть встроенный браузер"),
                                err + "\n\n" + _t("Модуль можно открыть в обычном браузере."), browser=True)
            return
        self._state = "web"
        self.bridge.opened(url)
        self.browser.load(url)
        self.browser.set_visible(not self.collapsed)

    def _on_browser_ready(self, ok: bool) -> None:
        if not ok and self.browser is not None:
            self._show_fallback(_t("Не удалось открыть встроенный браузер"),
                                self.browser.error or "", browser=True)

    def _on_navigated(self, ok: bool, status: int, url: str) -> None:
        if self._state != "web" or not url.startswith("http"):
            return
        if not ok or status >= 400:
            self._show_fallback(_t("Мобильный модуль не загрузился"),
                                _t("Страница {0} ответила ошибкой ({1}).").format(url, status or "нет соединения"))

    def _show_fallback(self, title: str, text: str, *, retry: bool = True, start: bool = False,
                       browser: bool = False) -> None:
        self._state = "fallback"
        if self.browser is not None:
            self.browser.set_visible(False)
        for b in (self.btn_retry, self.btn_start, self.btn_browser):
            b.pack_forget()
        if retry:
            self.btn_retry.pack(pady=px(3))
        if start:
            self.btn_start.pack(pady=px(3))
        if browser or not retry:
            pass
        if browser:
            self.btn_browser.pack(pady=px(3))
        self.fb_title.configure(text=title)
        self.fb_text.configure(text=text)
        self.fallback.place(x=0, y=0, relwidth=1.0, relheight=1.0)
        self.fallback.lift()

    def _start_server(self) -> None:
        ok, err = start_backend()
        if not ok:
            self._show_fallback(_t("Сервер не запустился"), err, start=True)
            return
        self._show_fallback(_t("Запускаю сервер…"), _t("Подождите несколько секунд."), retry=False)
        self._wait_server(0)

    def _wait_server(self, n: int) -> None:
        self._wait_job = None
        if _port_open(8000) or n >= 30:
            self.reload()
            return
        self._wait_job = self.after(1000, lambda: self._wait_server(n + 1))

    def _open_external(self) -> None:
        webbrowser.open(self.current_url or MODULE_URL)


def _embeds() -> bool:
    """Окно модуля держится на WebView2, а он есть только в Windows."""
    return sys.platform == "win32"


def _open_in_browser(module: str) -> bool:
    """Linux: радио, проигрыватель, читалка и справочник открываются в обычном браузере. Связи с программой там нет."""
    url = media_url(MODULES[module])
    if not url or not webbrowser.open(url):
        return False
    if module in ("radio", "player"):          # звук играет в одном месте
        from stamina.radio.engine import get_engine
        if get_engine().playing:
            get_engine().stop()
    return True


def open_module(app, module: str = "languages") -> MobileModulePanel | None:
    """Открыть (или поднять) плавающее окно модуля; None — модуль открыт в обычном браузере."""
    if module != "languages" and not _embeds() and _open_in_browser(module):
        return None
    panel = current_panel(module)
    if panel is None:
        panel = _panels[module] = MobileModulePanel(app, module)
    if module != "languages":
        global _hooked
        if _hooked is not app and hasattr(app, "on_rebuild"):
            _hooked = app                  # поле окна пересборка стёрла бы, а подписка живёт дальше
            app.on_rebuild(lambda: _reopen(app))
        _open.add(module)
    panel.show()
    return panel


def _reopen(app) -> None:
    """Смена скина собирает окно программы заново: открытые модули возвращаются на место."""
    for module in sorted(_open):
        if current_panel(module) is None:
            app.after(300, lambda m=module: open_module(app, m))


def current_panel(module: str = "languages"):
    panel = _panels.get(module)
    return panel if panel is not None and panel.winfo_exists() else None
