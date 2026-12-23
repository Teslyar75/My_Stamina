"""Встраивание Microsoft Edge WebView2 прямо в виджет Tk (Windows).

Star Typing — приложение на Tkinter, своего браузерного виджета у Tk нет.
В `.venv` уже стоит pywebview (он приносит сборки WebView2 и pythonnet), а в
Windows 10/11 есть среда WebView2 Runtime. Здесь элемент
`Microsoft.Web.WebView2.WinForms.WebView2` создаётся без окна WinForms и
переподчиняется (`SetParent`) окну Tk-фрейма: у Tk на Windows каждый виджет —
настоящее окно (класс `TkChild`), поэтому браузер живёт внутри плашки и
двигается/растягивается вместе с ней.

Поток Tk не инициализирует COM, а .NET (coreclr) по умолчанию делает его MTA —
тогда WebView2 падает с `RPC_E_CHANGED_MODE`. Поэтому ДО загрузки pythonnet
поток переводится в STA (`CoInitializeEx(COINIT_APARTMENTTHREADED)`).
Сообщения окна браузера прокачивает сам цикл Tk (`mainloop`): окно WebView2 —
дочернее окно Tk, поэтому отдельный `Application.DoEvents()` не нужен.

События WebView2 (`.NET`-делегаты pythonnet) приходят прямо внутри цикла
сообщений Tk, когда GIL отпущен. Вызывать оттуда Tk (`self.host.after(...)`)
нельзя: на Python 3.14 + Tk 9 это роняет весь процесс (`PyEval_RestoreThread:
... the GIL is released`, abort в ucrtbase.dll). Поэтому делегаты только
кладут событие в `queue.SimpleQueue`, а разбирает его таймер Tk (`_pump`).

Если чего-то нет (не Windows, нет pywebview/pythonnet/Runtime) — `available()`
возвращает причину, а модуль показывает запасной экран.
"""
from __future__ import annotations

import ctypes
import os
import queue
import sys
from pathlib import Path

_state: dict = {"loaded": False, "error": None}


def _sta() -> None:
    if sys.platform != "win32":
        return
    try:
        # COINIT_APARTMENTTHREADED = 2; S_OK / S_FALSE — поток STA, этого достаточно
        ctypes.windll.ole32.CoInitializeEx(None, 2)
    except Exception:  # noqa: BLE001
        pass


def available() -> tuple[bool, str]:
    """(можно ли встроить браузер, причина отказа по-русски)."""
    if sys.platform != "win32":
        return False, "Встроенный браузер модуля поддержан только в Windows."
    try:
        import webview  # noqa: F401
    except Exception:  # noqa: BLE001
        return False, "Не установлен пакет pywebview (он содержит компоненты WebView2)."
    _sta()   # STA нужен ДО загрузки pythonnet
    try:
        import clr  # noqa: F401
    except Exception:  # noqa: BLE001
        return False, "Не установлен пакет pythonnet (нужен для WebView2)."
    return True, ""


def _load() -> None:
    if _state["loaded"]:
        return
    _state["loaded"] = True
    ok, why = available()
    if not ok:
        _state["error"] = why
        return
    try:
        _sta()
        import webview
        lib = Path(webview.__file__).resolve().parent / "lib"
        if str(lib) not in sys.path:
            sys.path.append(str(lib))
        import clr
        clr.AddReference("System.Windows.Forms")
        clr.AddReference("Microsoft.Web.WebView2.Core")
        clr.AddReference("Microsoft.Web.WebView2.WinForms")
        from System.Windows.Forms import Application
        Application.EnableVisualStyles()
        _state["forms"] = Application
    except Exception as exc:  # noqa: BLE001
        _state["error"] = f"Не удалось загрузить WebView2: {exc}"


def _user_data_dir() -> str:
    try:
        from stamina.pilots import ROOT_DIR
        base = Path(ROOT_DIR)
    except Exception:  # noqa: BLE001
        base = Path(os.environ.get("APPDATA") or Path.home()) / "Stamina"
    p = base / "mobile_module_webview"
    try:
        p.mkdir(parents=True, exist_ok=True)
    except OSError:
        pass
    return str(p)


class EmbeddedBrowser:
    """WebView2 внутри `host` (Tk-виджет). Колбэки зовутся в потоке Tk."""

    def __init__(self, host, *, on_ready=None, on_navigated=None, on_message=None,
                 background: str = "#03060C") -> None:
        self.host = host
        self.on_ready = on_ready
        self.on_navigated = on_navigated
        self.on_message = on_message   # (адрес страницы, JSON-строка)
        self.background = background
        self.wv = None
        self.hwnd = 0
        self.core_ready = False
        self.error: str | None = None
        self._pending_url: str | None = None
        self._pump_job = None
        self._events: queue.SimpleQueue = queue.SimpleQueue()   # события .NET -> таймер Tk
        self._refs: list = []          # держим делегаты .NET, чтобы их не собрал GC
        _load()
        if _state["error"]:
            self.error = _state["error"]
            return
        try:
            self._create()
        except Exception as exc:  # noqa: BLE001
            self.error = f"Не удалось создать окно браузера: {exc}"

    # ------------------------------------------------------------------ create
    def _create(self) -> None:
        from Microsoft.Web.WebView2.WinForms import WebView2, CoreWebView2CreationProperties
        from System.Drawing import Color

        wv = WebView2()
        props = CoreWebView2CreationProperties()
        props.UserDataFolder = _user_data_dir()
        wv.CreationProperties = props
        bg = self.background.lstrip("#")
        wv.DefaultBackgroundColor = Color.FromArgb(255, int(bg[0:2], 16), int(bg[2:4], 16), int(bg[4:6], 16))

        # Делегаты .NET НЕ трогают Tk (см. шапку модуля): только кладут событие в очередь.
        def ready(_s, e):
            try:
                ok, err = bool(e.IsSuccess), str(e.InitializationException or "")
            except Exception:  # noqa: BLE001
                ok, err = False, ""
            self._events.put(("ready", ok, err))

        def nav_done(s, e):
            try:
                url = s.Source.ToString()
                status = int(e.HttpStatusCode)
                ok = bool(e.IsSuccess)
            except Exception:  # noqa: BLE001
                url, status, ok = "", 0, False
            self._events.put(("nav", ok, status, url))

        wv.CoreWebView2InitializationCompleted += ready
        wv.NavigationCompleted += nav_done
        self._refs += [ready, nav_done]
        wv.CreateControl()
        wv.EnsureCoreWebView2Async(None)
        hwnd = int(wv.Handle.ToInt64())
        u = ctypes.windll.user32
        u.SetParent(hwnd, int(self.host.winfo_id()))
        GWL_STYLE = -16
        style = u.GetWindowLongW(hwnd, GWL_STYLE)
        u.SetWindowLongW(hwnd, GWL_STYLE, (style | 0x40000000) & ~0x80000000)   # WS_CHILD, не WS_POPUP
        self.wv, self.hwnd = wv, hwnd
        wv.Visible = True
        self.host.bind("<Configure>", lambda _e: self.fit(), add="+")
        self.host.bind("<Destroy>", self._on_destroy, add="+")
        self.fit()
        self._schedule_pump()

    def _on_core_ready(self, ok: bool, err: str) -> None:
        if self.wv is None:
            return
        if not ok:
            self.error = "Среда Microsoft Edge WebView2 не запустилась. " + (err or "")
            if self.on_ready:
                self.on_ready(False)
            return
        self.core_ready = True
        try:
            core = self.wv.CoreWebView2
            core.Settings.AreDefaultContextMenusEnabled = True
            core.Settings.IsStatusBarEnabled = False

            def perm(_s, args):
                # микрофон (проверка произношения) и буфер обмена — разрешаем без вопросов
                try:
                    kind = str(args.PermissionKind)
                    if kind in ("Microphone", "ClipboardRead"):
                        from Microsoft.Web.WebView2.Core import CoreWebView2PermissionState
                        args.State = CoreWebView2PermissionState.Allow
                except Exception:  # noqa: BLE001
                    pass

            def new_window(_s, args):
                # ссылки target=_blank (каталоги, «Купить у издателя») — во внешнем браузере
                try:
                    args.Handled = True
                    import webbrowser
                    webbrowser.open(str(args.Uri))
                except Exception:  # noqa: BLE001
                    pass

            def message(_s, args):
                # как и остальные делегаты: Tk не трогаем, только очередь
                try:
                    self._events.put(("msg", str(args.Source), str(args.WebMessageAsJson)))
                except Exception:  # noqa: BLE001
                    pass

            core.WebMessageReceived += message
            self._refs.append(message)
            core.PermissionRequested += perm
            core.NewWindowRequested += new_window
            self._refs += [perm, new_window]
        except Exception:  # noqa: BLE001
            pass
        if self._pending_url:
            url, self._pending_url = self._pending_url, None
            self.load(url)
        if self.on_ready:
            self.on_ready(True)

    # ------------------------------------------------------------------- pump
    def _schedule_pump(self) -> None:
        if self._pump_job is None and self.wv is not None:
            self._pump_job = self.host.after(20, self._pump)

    def _pump(self) -> None:
        self._pump_job = None
        if self.wv is None:
            return
        self._drain_events()
        self._schedule_pump()

    def _drain_events(self) -> None:
        """Разобрать события WebView2 в обычном контексте Tk (таймер after)."""
        while self.wv is not None:
            try:
                ev = self._events.get_nowait()
            except queue.Empty:
                break
            try:
                if ev[0] == "ready":
                    self._on_core_ready(ev[1], ev[2])
                elif ev[0] == "nav" and self.on_navigated:
                    self.on_navigated(ev[1], ev[2], ev[3])
                elif ev[0] == "msg" and self.on_message:
                    self.on_message(ev[1], ev[2])
            except Exception:  # noqa: BLE001
                pass

    # ---------------------------------------------------------------- actions
    def fit(self) -> None:
        if not self.hwnd:
            return
        try:
            w, h = max(1, self.host.winfo_width()), max(1, self.host.winfo_height())
            ctypes.windll.user32.MoveWindow(self.hwnd, 0, 0, w, h, True)
        except Exception:  # noqa: BLE001
            pass

    def load(self, url: str) -> None:
        if self.wv is None:
            return
        if not self.core_ready:
            self._pending_url = url
            return
        try:
            self.wv.CoreWebView2.Navigate(url)
        except Exception:  # noqa: BLE001
            pass

    def reload(self) -> None:
        if self.wv is None or not self.core_ready:
            return
        try:
            self.wv.CoreWebView2.Reload()
        except Exception:  # noqa: BLE001
            pass

    def post_json(self, text: str) -> None:
        """Сообщение странице: window.chrome.webview, событие «message»."""
        if self.wv is None or not self.core_ready:
            return
        try:
            self.wv.CoreWebView2.PostWebMessageAsJson(text)
        except Exception:  # noqa: BLE001
            pass

    def set_visible(self, visible: bool) -> None:
        if self.hwnd:
            ctypes.windll.user32.ShowWindow(self.hwnd, 5 if visible else 0)   # SW_SHOW / SW_HIDE

    def close(self) -> None:
        if self._pump_job is not None:
            try:
                self.host.after_cancel(self._pump_job)
            except Exception:  # noqa: BLE001
                pass
            self._pump_job = None
        while True:
            try:
                self._events.get_nowait()
            except queue.Empty:
                break
        wv, self.wv, self.hwnd = self.wv, None, 0
        if wv is not None:
            try:
                wv.Dispose()
            except Exception:  # noqa: BLE001
                pass

    def _on_destroy(self, e) -> None:
        if e.widget is self.host:
            self.close()
