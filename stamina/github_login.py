"""Вход через GitHub кодом устройства: права разработчика получает соавтор My_Stamina.

Человек вводит короткий код на github.com. Токен нужен на один запрос («кто это?») и не
сохраняется. Соавтор ли человек, GitHub отвечает и без токена, поэтому проверка раз в сутки
(`stamina.roles`) идёт сама. На сайте то же делает `app/github_rights.py`.
"""
from __future__ import annotations

import json
import os
import urllib.error
import urllib.parse
import urllib.request

#: Client ID приложения «Star Typing» в GitHub. Это не секрет: его видит каждый, кто входит.
CLIENT_ID = "Ov23liYTo28G7TRW4otX"
PAGE = "https://github.com/login/device"


class GithubError(Exception):
    """code: off | down | expired | denied."""


def client_id() -> str:
    return os.environ.get("STAR_TYPING_GITHUB_CLIENT_ID", "") or CLIENT_ID


def _call(url: str, data: dict | None = None, token: str = "") -> dict:
    headers = {"Accept": "application/json", "User-Agent": "StarTyping"}
    if token:
        headers["Authorization"] = "Bearer " + token
    body = urllib.parse.urlencode(data).encode() if data else None
    try:
        with urllib.request.urlopen(urllib.request.Request(url, data=body, headers=headers), timeout=10) as r:
            out = json.loads(r.read().decode("utf-8"))
    except (OSError, ValueError) as exc:
        raise GithubError("down") from exc
    if not isinstance(out, dict):
        raise GithubError("down")
    return out


def start() -> dict:
    """{code, secret, interval}: код показать человеку, остальное — для `poll`."""
    if not client_id():
        raise GithubError("off")
    d = _call("https://github.com/login/device/code", {"client_id": client_id()})
    try:
        return {"code": d["user_code"], "secret": d["device_code"], "interval": int(d.get("interval") or 5)}
    except KeyError as exc:
        raise GithubError("down") from exc


def poll(secret: str) -> tuple[str, int]:
    """(логин, 0) — человек подтвердил; ("", пауза) — ещё нет."""
    d = _call("https://github.com/login/oauth/access_token", {
        "client_id": client_id(), "device_code": secret,
        "grant_type": "urn:ietf:params:oauth:grant-type:device_code"})
    if d.get("error") in ("authorization_pending", "slow_down"):
        return "", int(d.get("interval") or 5)
    if not d.get("access_token"):
        raise GithubError("denied" if d.get("error") == "access_denied" else "expired")
    login = str(_call("https://api.github.com/user", token=d["access_token"]).get("login") or "")
    if not login:
        raise GithubError("down")
    return login, 0
