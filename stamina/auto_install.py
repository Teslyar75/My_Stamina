"""Недостающие программы для звука (mpv, espeak-ng) ставятся сами в тот момент, когда понадобились.

Пилот нажал станцию или «ГОЛОС» — программа ставит всё недостающее для звука разом (на Linux систему
спрашивает о пароле окно pkexec, один раз) и продолжает то, что было нажато. Сама установка — deps.install_all.
Сообщения для строки статуса идут через очередь: Tk из фонового потока не трогаем.
"""
from __future__ import annotations

import os
import queue
import threading
from typing import Callable

from stamina import deps
from stamina.i18n import t

KEYS = ("tts", "mpv")          # что ставим вместе, чтобы пароль спросили один раз

_lock = threading.Lock()
_running = False
_tried: set[str] = set()
_waiting: dict[str, Callable[[bool], None]] = {}
_messages: queue.Queue = queue.Queue()      # (текст, тон: "busy" | "ok" | "bad")


def running() -> bool:
    return _running


def _missing() -> list[dict]:
    return [it for it in deps.missing(deps.check()) if it["key"] in KEYS]


def start(key: str, then: Callable[[bool], None], *, again: bool = False) -> bool:
    """Поставить недостающее в фоне; then(получилось) придёт из фонового потока.

    → False: поставить нельзя (нет прав, менеджера) или уже пробовали. again=True — пилот просит ещё раз.
    """
    global _running
    if os.environ.get("STAR_TYPING_NO_AUTO_INSTALL"):
        return False
    with _lock:
        if not _running:
            if (key in _tried and not again) or not deps.can_install(key):
                return False
            _running = True
            _tried.add(key)
            threading.Thread(target=_work, daemon=True, name="auto-install").start()
        old = _waiting.get(key)
        _waiting[key] = then           # нажали другое — продолжим с последнего нажатого
    if old is not None:
        old(False)
    return True


def _work() -> None:
    global _running
    ready: set[str] = set()
    try:
        items = _missing()
        names = ", ".join(it["name"] for it in items)
        _messages.put(((t("Ставлю недостающее: {0}. Система спросит пароль…") if deps.asks_password()
                        else t("Ставлю недостающее: {0}…")).format(names), "busy"))
        deps.install_all(items, log=lambda _line: None)
        left = {it["key"]: it for it in _missing()}
        ready = set(KEYS) - set(left)
        if left:
            _messages.put((t("Не удалось поставить: {0}. Команда для терминала: {1}").format(
                ", ".join(it["name"] for it in left.values()), " && ".join(it["how"] for it in left.values())), "bad"))
        else:
            _messages.put((t("Установлено: {0}").format(names), "ok"))
    except Exception as exc:  # noqa: BLE001 — установка не должна ронять пульт
        _messages.put((str(exc), "bad"))
    finally:
        with _lock:
            _running = False
            waiting = dict(_waiting)
            _waiting.clear()
        for key, then in waiting.items():
            try:
                then(key in ready)
            except Exception:  # noqa: BLE001
                pass


def bind(root, show: Callable[[str, str], None]) -> None:
    """Показывать сообщения установки: show(текст, тон) — из главного потока."""
    def drain() -> None:
        try:
            while True:
                show(*_messages.get_nowait())
        except queue.Empty:
            pass
        root.after(400, drain)
    root.after(400, drain)
