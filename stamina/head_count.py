"""Счётчик окна входа: сколько всего пилотов с аккаунтом и сколько сейчас в сети.

Спрашивает сервер, на который входит выбранный пилот (иначе - любой пилот экипажа, иначе -
сервер на этом компьютере). Запрос без токена и имён; ответ - два числа. Нет связи или сервер
старый - None, и строки в окне нет.
"""
from __future__ import annotations

import os
import threading
import time

FRESH = 60.0            # с: пересборка окна при смене скина не спрашивает заново
_seen: dict[str, tuple[float, tuple[int, int] | None]] = {}


def server_for(pid: str | None) -> str:
    from stamina import pilots
    from stamina.mobile_module import account, service
    ids = [p["id"] for p in pilots.pilots()]
    for one in ([pid] if pid in ids else []) + ids:
        acc = account.load(pilots.pilot_dir(one))
        if acc:
            return acc["url"]
    return service.SERVER


def fetch(url: str) -> tuple[int, int] | None:
    """Спросить сервер (в фоне: ждёт до 6 с)."""
    from stamina.mobile_module import service
    try:
        got = service._request("GET", "/api/v1/accounts/count", timeout=6, base=url)
        total, online = int(got["accounts"]), int(got["online"])
        return (total, min(online, total)) if total > 0 and online >= 0 else None
    except (service.SyncError, KeyError, TypeError, ValueError):
        return None


def latest(url: str) -> tuple[int, int] | None:
    """Последний ответ сразу; если устарел - обновить в фоне к следующему вопросу."""
    at, got = _seen.get(url, (-FRESH, None))
    now = time.monotonic()
    if now - at >= FRESH and not os.environ.get("STAR_TYPING_NO_COMM_NET"):
        _seen[url] = (now, got)
        threading.Thread(target=lambda: _seen.__setitem__(url, (time.monotonic(), fetch(url))), daemon=True).start()
    return got
