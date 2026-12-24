"""Аккаунт Star Typing: вход на сервер по нику и паролю или по коду с сайта.

Без аккаунта программа, как и прежде, обменивается с сервером на этом же компьютере и входит
по билету (service.issue_ticket). С аккаунтом обмен идёт с выбранным сервером, где бы он ни был.

`server.json` в папке пилота хранит только адрес, ник и позывной на сервере. Токен входа лежит
в хранилище паролей системы; где его нет (часть Linux), вход действует до закрытия программы.
"""
from __future__ import annotations

import ipaddress
import platform
from pathlib import Path
from urllib.parse import urlsplit

from stamina import agent_connect, pilots, storage
from stamina.mobile_module import service

FILE = "server.json"
_memory: dict[str, str] = {}             # токены на время работы программы


class AddressError(ValueError):
    """Код: empty | bad | http (открытый канал к чужому компьютеру)."""


def clean_url(text: str) -> str:
    """Адрес сервера без пути. `star.example.com` → `https://star.example.com`."""
    text = text.strip().rstrip("/")
    if not text:
        raise AddressError("empty")
    if "://" not in text:
        text = ("http://" if _near(text.split("/")[0]) else "https://") + text
    try:
        p = urlsplit(text)
        host, port = p.hostname or "", p.port
    except ValueError as exc:
        raise AddressError("bad") from exc
    if p.scheme not in ("http", "https") or not host or p.username or any(c.isspace() for c in host):
        raise AddressError("bad")
    netloc = (f"[{host}]" if ":" in host else host) + (f":{port}" if port else "")
    if p.scheme == "http" and not _near(netloc):
        raise AddressError("http")           # пароль ушёл бы открытым текстом
    return f"{p.scheme}://{netloc}"


def _near(netloc: str) -> bool:
    """Этот компьютер или домашняя сеть: там сертификата обычно нет."""
    host = netloc[1:].split("]")[0] if netloc.startswith("[") else netloc.split(":")[0]
    host = host.lower()
    if host == "localhost" or host.endswith((".local", ".lan")):
        return True
    try:
        ip = ipaddress.ip_address(host)
        return ip.is_private or ip.is_loopback
    except ValueError:
        return False


def _ref(folder: Path, url: str) -> str:
    return f"StarTyping/server/{Path(folder).name}/{urlsplit(url).netloc}"


def load(folder: Path) -> dict | None:
    """{"url", "nick", "callsign"} или None, если пилот не входил в аккаунт."""
    d = storage._read_json(Path(folder) / FILE)
    return d if isinstance(d, dict) and all(isinstance(d.get(k), str) and d[k]
                                            for k in ("url", "nick", "callsign")) else None


def token(folder: Path) -> str:
    acc = load(folder)
    if acc is None:
        return ""
    ref = _ref(folder, acc["url"])
    if ref not in _memory:
        _memory[ref] = agent_connect.read_key(ref)
    return _memory[ref]


def sign_in(url: str, nick: str, password: str) -> dict:
    """Ответ сервера: {"token", "sid", "summary"}. Сеть — вызывать в фоне."""
    return service._request("POST", "/api/v1/auth/login",
                            {"nickname": nick, "password": password, **_device()}, timeout=30, base=url)


def sign_in_by_code(url: str, code: str) -> dict:
    return service._request("POST", "/api/v1/auth/link", {"code": code, **_device()}, timeout=30, base=url)


def _device() -> dict:
    return {"client": "desktop", "device": f"{platform.system()} {platform.release()}"[:120]}


def callsign_of(reply: dict) -> str:
    return str(reply["summary"]["pilot"]["callsign"])


def link(folder: Path, url: str, reply: dict) -> bool:
    """Запомнить вход. False — хранилища паролей нет, после перезапуска нужно войти снова."""
    folder = Path(folder)
    old = load(folder)
    row = {"url": url, "nick": str(reply["summary"]["account"]["nickname"]), "callsign": callsign_of(reply)}
    if old is None or (old["url"], old["callsign"]) != (row["url"], row["callsign"]):
        _start_over(folder)
    if old is not None:
        _forget_token(folder, old["url"])
    ref = _ref(folder, url)
    _memory[ref] = reply["token"]
    storage.write_json(folder / FILE, row)
    try:
        agent_connect.store_key("", reply["token"], ref=ref)
        return True
    except Exception:  # noqa: BLE001 — причины у хранилищ разные, а вход уже есть
        return False


def unlink(folder: Path) -> None:
    """Забыть вход. Прогресс на компьютере остаётся; дальше обмен снова с локальным сервером."""
    folder = Path(folder)
    acc = load(folder)
    if acc is None:
        return
    _forget_token(folder, acc["url"])
    (folder / FILE).unlink(missing_ok=True)
    _start_over(folder)


def _forget_token(folder: Path, url: str) -> None:
    ref = _ref(folder, url)
    _memory.pop(ref, None)
    agent_connect.delete_key(ref)


def _start_over(folder: Path) -> None:
    """Другой сервер — другая история обмена: старый снимок принял бы его пробелы за снятые отметки."""
    from stamina import journal

    if (folder / service.BASE_FILE).is_file():
        service.backup_pilot(folder)
        (folder / service.BASE_FILE).unlink()
    state = storage._read_json(folder / journal.STATE) or {}
    if state.pop("history", None):
        storage.write_json(folder / journal.STATE, state)


def sign_out(url: str, tok: str) -> None:
    """Сообщить серверу о выходе; нет сети — токен всё равно уже забыт."""
    try:
        service._request("POST", "/api/v1/auth/logout", {}, tok, timeout=10, base=url)
    except service.SyncError as exc:
        if exc.status not in (0, 401):
            pilots.log_error(f"account: {exc}", "web_sync_error.log")
