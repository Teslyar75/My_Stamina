"""Название трека из потока (ICY-метаданные) — для мобильного радио: приёмник спрашивает mpv сам."""
from __future__ import annotations

import re
import urllib.request

_TITLE = re.compile(rb"StreamTitle='(.*?)';", re.S)
_EMPTY = re.compile(r"[\s\-–—:|.]*")


def title_of(block: bytes) -> str:
    m = _TITLE.search(block)
    if not m:
        return ""
    try:
        text = m.group(1).decode("utf-8")
    except UnicodeDecodeError:
        text = m.group(1).decode("latin-1")
    return "" if _EMPTY.fullmatch(text) else text.strip()


def _exact(resp, n: int) -> bytes:
    out = b""
    while len(out) < n:
        chunk = resp.read(min(16384, n - len(out)))
        if not chunk:
            break
        out += chunk
    return out


def stream_title(url: str, timeout: float = 6.0) -> str:
    """Что играет сейчас; пусто — станция названия не передаёт или недоступна."""
    if not url.startswith(("http://", "https://")):
        return ""
    req = urllib.request.Request(url, headers={"Icy-MetaData": "1", "User-Agent": "StarTyping"})
    try:
        with urllib.request.urlopen(req, timeout=timeout) as resp:
            step = int(resp.headers.get("icy-metaint") or 0)
            if not 0 < step <= 262_144:
                return ""
            for _ in range(2):                       # первый блок нередко пустой
                _exact(resp, step)
                size = _exact(resp, 1)
                title = title_of(_exact(resp, size[0] * 16)) if size else ""
                if title:
                    return title
    except (OSError, ValueError):
        pass
    except Exception:  # noqa: BLE001 — http.client: старые серверы отвечают «ICY 200 OK»
        pass
    return ""
