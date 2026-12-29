"""Разговор с «Мобильным модулем» (протокол v1, docs/mobile-module/INTEGRATION.md).

Модуль сообщает: ready, pilot, skin, ui-lang, progress. Программа отвечает:
context (тема и языки), ticket (вход тем же пилотом), refresh. Всё — в потоке Tk.
"""
from __future__ import annotations

import json
import tkinter as tk
from tkinter import messagebox
from urllib.parse import urlsplit

from stamina.i18n import t as _t

PROTOCOL = 1
SKINS = ("spaceship", "bathyscaphe", "steampunk", "scriptorium", "neon_city", "zen_garden", "old_england")
STATE_TEXT = {"run": _t("⇅ обмен…"), "ok": _t("✓ прогресс общий"), "off": _t("прогресс только здесь")}
PERIOD_MS = 5 * 60 * 1000                 # пока окно открыто


def parse(origin: str, source: str, text: str, sender: str = "mylingo-module") -> dict | None:
    """Сообщение модуля или None. Чужие страницы (и чужой адрес) не слушаем."""
    a, b = urlsplit(origin), urlsplit(source)
    if (a.scheme, a.netloc) != (b.scheme, b.netloc) or not (b.hostname == "127.0.0.1" or b.scheme == "https"):
        return None
    try:
        msg = json.loads(text)
    except ValueError:
        return None
    if not isinstance(msg, dict) or msg.get("source") != sender or msg.get("v") != PROTOCOL:
        return None
    return msg if isinstance(msg.get("type"), str) else None


class Bridge:
    def __init__(self, panel) -> None:
        self.panel = panel
        self.app = panel.app
        self.url = ""
        self.sync = None
        self._ticket_sent = False
        self._tick_job = None
        self._declined: set[tuple[str, str]] = set()

    # -- жизнь окна
    def opened(self, url: str) -> None:
        from stamina.mobile_module import service
        self.url = url
        self._ticket_sent = False
        if not url.startswith(service.SyncService.server() + "/"):
            self._state("off")                # встроенная копия без сервера: обмениваться не с кем
            return
        if self.sync is None:
            self.sync = service.SyncService(self.app, self._state)
        self.sync.request()
        self._tick()

    def closed(self) -> None:
        if self._tick_job is not None:
            self.panel.after_cancel(self._tick_job)
            self._tick_job = None
        if self.sync is not None:
            self.sync.request()               # забрать сделанное в модуле
        self.url = ""

    def _tick(self) -> None:
        if self._tick_job is not None:
            self.panel.after_cancel(self._tick_job)
        self._tick_job = self.panel.after(PERIOD_MS, self._on_tick)

    def _on_tick(self) -> None:
        self._tick_job = None
        if self.sync is not None and self.url:
            self.sync.request()
            self._tick()

    def _state(self, state: str) -> None:
        try:
            self.panel.sync_label.configure(text=STATE_TEXT.get(state, ""))
        except (tk.TclError, AttributeError):
            pass

    # -- сообщения
    def send(self, **msg) -> None:
        if self.panel.browser is not None:
            self.panel.browser.post_json(json.dumps(
                {**msg, "source": "star-typing-host", "v": PROTOCOL}, ensure_ascii=False))

    def _context(self) -> dict:
        from stamina import i18n
        skin = self.app.store.settings.get("skin", "spaceship")
        return {"skin": skin if skin in SKINS else "spaceship", "uiLang": i18n.language()}

    def on_message(self, source: str, text: str) -> None:
        msg = parse(self.url, source, text) if self.url else None
        if msg is None:
            return
        kind = msg["type"]
        if kind == "ready":
            self.send(type="context", **self._context())
            self._ticket()
        elif kind == "pilot":
            self._pilot(msg)
        elif kind in ("progress", "path") and self.sync is not None:
            self.sync.request(2500)
        elif kind == "skin" and msg.get("skin") in SKINS:
            self._offer("skin", msg["skin"])
        elif kind == "ui-lang":
            from stamina import i18n
            if msg.get("uiLang") in i18n.LANGS:
                self._offer("lang", msg["uiLang"])

    def _ticket(self) -> None:
        """Один вход за открытие: если пилот сам вышел в модуле, обратно не втягиваем."""
        if self._ticket_sent or self.sync is None:
            return
        self._ticket_sent = True
        self.sync.module_ticket(lambda msg: self.send(**msg))

    def _pilot(self, msg: dict) -> None:
        pilot = getattr(self.app, "pilot", None) or {}
        same = str(msg.get("callsign") or "").casefold() == str(pilot.get("callsign") or "").casefold()
        if same and self.sync is not None:
            self.sync.request(300)

    # -- тема и язык всей программы (язык — с перезапуском, поэтому только с согласия)
    def _offer(self, what: str, value: str) -> None:
        cur = self._context()["skin" if what == "skin" else "uiLang"]
        if value == cur or (what, value) in self._declined:
            return
        # Диалог крутит свой цикл событий — не открываем его изнутри разбора очереди браузера.
        self.app.after(50, lambda: self._ask(what, value))

    def _ask(self, what: str, value: str) -> None:
        text = _t("Применить эту тему ко всей программе?") \
            if what == "skin" else \
            _t("Применить этот язык ко всей программе? Она перезапустится, прогресс сохранится.")
        if not messagebox.askyesno(_t("Мобильный модуль"), text, parent=self.app):
            self._declined.add((what, value))
            return
        if what == "skin":
            self.app.store.settings["skin"] = value
            self.app.restyle()            # на лету, без перезапуска и повторного входа
            return
        from stamina import i18n
        try:
            i18n.save_language(value)
        except OSError as exc:
            messagebox.showerror(_t("Язык интерфейса"), str(exc), parent=self.app)
            return
        from stamina.app import relaunch
        self.app._save_all()
        if relaunch():
            self.app.destroy()
