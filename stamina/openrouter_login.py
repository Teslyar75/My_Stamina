"""Вход в OpenRouter одной кнопкой (OAuth PKCE): ключ API не нужно искать и копировать.

Пилот входит на странице openrouter.ai и нажимает «разрешить»; сервис возвращает браузер
на адрес этого компьютера с одноразовым кодом, корабль меняет код на ключ. Пароля корабль
не видит, ключ сразу уходит в хранилище ОС (``agent_connect.store_key``).
"""
from __future__ import annotations

import base64
import hashlib
import json
import secrets
import threading
import time
import urllib.error
import urllib.request
import webbrowser
from http.server import BaseHTTPRequestHandler, HTTPServer
from urllib.parse import parse_qs, urlencode, urlparse

AUTH_URL = "https://openrouter.ai/auth"
KEYS_URL = "https://openrouter.ai/api/v1/auth/keys"
BASE_URL = "https://openrouter.ai/api/v1"
FREE_MODEL = "openrouter/free"
WAIT = 300.0        # код живёт 10 минут; ждать дольше пяти незачем


def challenge(verifier: str) -> str:
    digest = hashlib.sha256(verifier.encode("ascii")).digest()
    return base64.urlsafe_b64encode(digest).rstrip(b"=").decode("ascii")


def auth_url(callback: str, verifier: str, state: str) -> str:
    return AUTH_URL + "?" + urlencode({
        "callback_url": callback, "code_challenge": challenge(verifier),
        "code_challenge_method": "S256", "key_label": "Star Typing", "state": state})


def exchange(code: str, verifier: str, *, opener=urllib.request.urlopen) -> str:
    """Одноразовый код → ключ. ValueError — сервис ключа не дал."""
    body = json.dumps({"code": code, "code_verifier": verifier, "code_challenge_method": "S256"})
    req = urllib.request.Request(KEYS_URL, data=body.encode("utf-8"), method="POST",
                                 headers={"Content-Type": "application/json",
                                          "User-Agent": "StarTyping"})
    try:
        with opener(req, timeout=30) as resp:
            key = json.loads(resp.read().decode("utf-8", "replace")).get("key")
    except urllib.error.HTTPError as exc:
        raise ValueError(f"HTTP {exc.code}") from None
    except OSError as exc:
        raise ValueError(str(getattr(exc, "reason", exc))) from None
    if not key:
        raise ValueError("no key")
    return str(key)


def login(page: str, *, cancel: threading.Event | None = None, wait: float = WAIT,
          open_url=webbrowser.open, trade=exchange) -> str:
    """Открыть вход в браузере и дождаться ключа (блокирует — звать из потока).

    page — текст, который пилот увидит в браузере после входа. Ошибки — ValueError:
    ``cancelled``, ``timeout``, ``denied`` или причина от сервиса.
    """
    verifier, state = secrets.token_urlsafe(32), secrets.token_urlsafe(16)
    got: dict[str, str] = {}

    class Handler(BaseHTTPRequestHandler):
        def do_GET(self):  # noqa: N802 — имя задаёт http.server
            query = parse_qs(urlparse(self.path).query)
            # чужая страница могла бы подсунуть свой код: принимаем только ответ на наш запрос
            mine = secrets.compare_digest((query.get("state") or [""])[0], state)
            if mine:
                got["code"] = (query.get("code") or [""])[0]
            self.send_response(200 if mine else 404)
            self.send_header("Content-Type", "text/html; charset=utf-8")
            self.end_headers()
            if mine:
                self.wfile.write(f"<!doctype html><meta charset=utf-8><title>Star Typing</title>"
                                 f"<h2>{page}</h2>".encode("utf-8"))

        def log_message(self, *_a):     # код входа не должен попасть в консоль
            pass

    with HTTPServer(("127.0.0.1", 0), Handler) as server:
        server.timeout = 0.5
        open_url(auth_url(f"http://localhost:{server.server_port}/callback", verifier, state))
        deadline = time.monotonic() + wait
        while "code" not in got:
            if cancel is not None and cancel.is_set():
                raise ValueError("cancelled")
            if time.monotonic() > deadline:
                raise ValueError("timeout")
            server.handle_request()
    if not got["code"]:
        raise ValueError("denied")
    return trade(got["code"], verifier)
