"""Модель не ответила — отвечает другая модель того же сервиса (до запасного агента).

Порядок: выбранная модель → до ``MAX_TRIES`` других моделей сервиса → запасной агент
(``orion.ask_spares``). Платную модель на другую молча не меняем: запасные модели есть только
у бесплатных. Если агент уже взялся за инструменты, повтора нет — иначе работа
сделалась бы дважды. Два лимита подряд означают лимит сервиса: дальше не стучимся.
"""
from __future__ import annotations

import threading
import time

MAX_TRIES = 3
#: Сколько ждать молчащую модель, если есть кем её заменить (секунд).
PATIENCE = 90.0
#: Не ответившую модель столько секунд не спрашиваем первой.
REST_SEC = 600.0
RETRY = frozenset({"rate", "timeout", "provider", "http", "bad_reply", "spawn", "cli_model"})

#: Адрес сервиса → бесплатные модели на замену.
BY_URL = {
    "https://openrouter.ai/api/v1": ("openrouter/free",),      # каждый раз выбирает другую модель сам
    "https://generativelanguage.googleapis.com/v1beta/openai": (
        "gemini-3.8-flash", "gemini-3.5-flash-lite", "gemini-3.1-flash-lite"),
    "https://api.groq.com/openai/v1": (
        "openai/gpt-oss-20b", "openai/gpt-oss-120b", "llama-3.3-70b-versatile"),
}
_FREE_ROUTER = "openrouter/free"
_tired: dict[tuple[str, str], float] = {}
_models: tuple[float, list[str]] = (0.0, [])
_lock = threading.Lock()


def _opencode_free() -> list[str]:
    """Бесплатные модели OpenCode; список программы помним час."""
    global _models
    from stamina import agent_cli
    with _lock:
        if not _models[1] or time.monotonic() - _models[0] > 3600:
            _models = (time.monotonic(), [m for m in agent_cli.opencode_models() if agent_cli.is_free(m)])
        return list(_models[1])


def others(record: dict) -> list[str]:
    """Чем заменить модель агента. Пусто — заменять нечем или модель выбрана платная."""
    kind, model = str(record.get("kind") or "opencode"), str(record.get("model") or "")
    if kind == "opencode":
        from stamina import agent_cli
        if not agent_cli.is_free(model):
            return []
        rows = _opencode_free()
    elif kind == "openai_compat":
        url = str(record.get("base_url") or "").rstrip("/")
        if url.startswith(("http://localhost:", "http://127.0.0.1:")) and "freellmapi" in str(
                record.get("name") or "").lower() + str(record.get("id") or ""):
            rows = ["auto"]
        else:
            rows = list(BY_URL.get(url, ()))
        if model != "auto" and rows and model not in rows and not model.endswith(":free"):
            return []
        if model == _FREE_ROUTER:
            return [_FREE_ROUTER]
    elif kind == "cli":
        rows = [""] if model else []        # пустая — обычная модель подписки
    else:
        rows = []
    return [m for m in rows if m != model][:MAX_TRIES]


def _service(record: dict) -> str:
    return "{0}|{1}|{2}".format(record.get("kind") or "opencode", record.get("base_url") or "",
                                record.get("cli") or "")


def run(record: dict, ask, *, on_event=None):
    """Спросить через ask(record, patient) → Result, меняя модель при сбое.

    patient=False — ждать молчащую модель недолго. У ответа другой модели заполнено
    ``Result.model``; если не ответил никто, возвращается сбой выбранной модели.
    """
    spare = others(record)
    if not spare:
        return ask(record, True)
    service, now = _service(record), time.monotonic()
    first = str(record.get("model") or "")
    line = [first, *spare]
    fresh = [m for m in line if m == _FREE_ROUTER or _tired.get((service, m), 0.0) <= now]
    failed, limits = None, 0
    for model in fresh or line[:1]:
        if failed is not None and on_event:
            on_event("model", model)
        res = ask({**record, "model": model}, False)
        if not res.error:
            _tired.pop((service, model), None)
            res.model = model if model != first else ""
            return res
        failed = failed or res
        if res.error not in RETRY or res.tools:
            return res if res.tools else failed
        _tired[(service, model)] = time.monotonic() + REST_SEC
        limits = limits + 1 if res.error == "rate" else 0
        if limits >= 2:
            break
    if limits:          # лимит сервиса проходит сам: не запрещаем модели на следующий вопрос
        for model in line:
            _tired.pop((service, model), None)
    return failed
