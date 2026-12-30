"""Разговор с мобильным радио, проигрывателем, читалкой и справочником (протокол v1).

Модуль сообщает: ready, playing, favs. Программа отвечает: context (тема, язык, позывной,
«Мои волны») и pause. Звук играет только в одном месте. Читалка просит найти в книге лишнее
(trim, trim-skip) — отвечаем trim-plan. Всё — в потоке Tk.
"""
from __future__ import annotations

import json

from stamina.mobile_module.bridge import PROTOCOL, SKINS, parse
from stamina.radio import store
from stamina.radio.engine import get_engine

TICK_MS = 1500                  # волны и скин меняют разные экраны: сверяем, а не ловим каждого
FIELDS = ("uuid", "name", "url", "favicon", "country", "countrycode", "language", "tags", "codec")


def station(raw) -> dict | None:
    """Станция из модуля в виде radio.json; негодная — None."""
    if not isinstance(raw, dict) or not str(raw.get("url") or "").startswith(("http://", "https://")):
        return None
    out = {k: str(raw.get(k) or "")[:2000] for k in FIELDS}
    try:
        out["bitrate"] = int(raw.get("bitrate") or 0)
    except (TypeError, ValueError):
        out["bitrate"] = 0
    return out


class MediaBridge:
    def __init__(self, panel) -> None:
        self.panel = panel
        self.app = panel.app
        self.module = panel.mod.id
        self.eng = get_engine()
        self.url = ""
        self._ready = False
        self._was_playing = False
        self._sent = ""
        self._job = None
        self._search = None              # (номер просьбы, поиск лишнего)

    # -- жизнь окна
    def opened(self, url: str) -> None:
        self.url = url
        self._ready = False
        self._was_playing = self.eng.playing
        self.eng.bind_ui(self.app)
        self.eng.subscribe(self._on_engine)
        self._tick()

    def closed(self) -> None:
        self.eng.unsubscribe(self._on_engine)
        if self._job is not None:
            self.panel.after_cancel(self._job)
            self._job = None
        self.url = ""
        self._ready = False

    def _tick(self) -> None:
        if self._job is not None:
            self.panel.after_cancel(self._job)
        self._job = self.panel.after(TICK_MS, self._tick)
        self.push()

    # -- сообщения
    def send(self, **msg) -> None:
        if self.panel.browser is not None:
            self.panel.browser.post_json(json.dumps(
                {**msg, "source": "star-typing-host", "v": PROTOCOL}, ensure_ascii=False))

    def context(self) -> dict:
        from stamina import i18n
        skin = self.app.store.settings.get("skin", "spaceship")
        out = {"skin": skin if skin in SKINS else "spaceship", "uiLang": i18n.language(),
               "callsign": str((getattr(self.app, "pilot", None) or {}).get("callsign") or "")}
        if self.module == "radio":
            out["favs"] = [s for s in map(station, self.eng.data.get("favorites") or []) if s]
        return out

    def push(self) -> None:
        """Отправить тему, язык, позывной и «Мои волны», если что-то изменилось."""
        if not self._ready:
            return
        data = self.context()
        key = json.dumps(data, sort_keys=True)
        if key != self._sent:
            self._sent = key
            self.send(type="context", **data)

    def on_message(self, source: str, text: str) -> None:
        msg = parse(self.url, source, text, f"star-{self.module}-module") if self.url else None
        if msg is None:
            return
        kind = msg["type"]
        if kind == "ready":
            self._ready, self._sent = True, ""
            self.push()
        elif kind == "playing":
            if self.eng.playing:
                self.eng.stop()
            self._was_playing = False
            from stamina.mobile_module import panel as panels
            for other in ("radio", "player", "reader"):     # читалка читает вслух
                p = panels.current_panel(other)
                if p is not None and p is not self.panel:
                    p.bridge.send(type="pause")
        elif kind == "trim" and self.module == "reader" and isinstance(msg.get("text"), str):
            self._trim(msg.get("id"), msg["text"], str(msg.get("title") or ""))
        elif kind == "trim-skip" and self._search and self._search[0] == msg.get("id"):
            self._search[1].skip()
        elif kind == "favs" and self.module == "radio" and isinstance(msg.get("favs"), list):
            self.eng.data["favorites"] = [s for s in map(station, msg["favs"]) if s][:80]
            store.save(self.eng.data)
            self._sent = json.dumps(self.context(), sort_keys=True)     # модуль это уже знает
            self.eng._notify()

    def _trim(self, num, text: str, title: str) -> None:
        from stamina import book_trim_dialog

        def done(plan: dict) -> None:
            self._search = None
            if self.url and self.panel.winfo_exists():
                self.send(type="trim-plan", id=num, items=plan["items"], by=plan["by"], agent="")
        if self._search:
            self._search[1].skip()
        self._search = (num, book_trim_dialog.Search(self.app, text, title, done))

    def _on_engine(self) -> None:
        if not self.panel.winfo_exists():            # окно снесла смена скина
            self.eng.unsubscribe(self._on_engine)
            return
        playing = self.eng.playing
        if playing and not self._was_playing:
            self.send(type="pause")
        self._was_playing = playing
        self.push()
