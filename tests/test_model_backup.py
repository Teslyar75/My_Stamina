"""Модель не ответила — отвечает другая модель того же сервиса, затем запасной агент."""
import sys
import time

import pytest

from stamina import agent_connect as ac
from stamina import model_backup as mb
from stamina import orion

GEMINI = "https://generativelanguage.googleapis.com/v1beta/openai"


@pytest.fixture(autouse=True)
def clean(monkeypatch):
    monkeypatch.setattr(mb, "_tired", {})
    monkeypatch.setattr(mb, "_opencode_free", lambda: ["opencode/a-free", "opencode/b-free", "opencode/c-free"])


def rec(model="opencode/a-free", **kw):
    return {"id": "x", "kind": "opencode", "model": model, **kw}


def runner(bad, asked):
    def ask(r, patient):
        asked.append(r["model"])
        err = bad.get(r["model"])
        return orion.Result(error=err) if err else orion.Result(reply="ok")
    return ask


def test_next_model_answers_and_is_named():
    asked, seen = [], []
    res = mb.run(rec(), runner({"opencode/a-free": "timeout"}, asked), on_event=lambda k, v: seen.append((k, v)))
    assert res.reply == "ok" and res.model == "opencode/b-free" and seen == [("model", "opencode/b-free")]
    asked.clear()                       # молчавшую модель первой уже не спрашиваем
    mb.run(rec(), runner({}, asked))
    assert asked == ["opencode/b-free"]


def test_service_limit_stops_after_two():
    asked = []
    res = mb.run(rec(), runner({f"opencode/{x}-free": "rate" for x in "abc"}, asked))
    assert res.error == "rate" and len(asked) == 2
    asked.clear()                       # лимит мог пройти — на следующий вопрос начинаем сначала
    assert mb.run(rec(), runner({}, asked)).reply == "ok" and asked == ["opencode/a-free"]


def test_paid_model_is_never_swapped():
    assert mb.others(rec("anthropic/claude-x")) == [] and mb.others(rec("")) == []
    assert mb.others({"kind": "openai_compat", "base_url": GEMINI, "model": "gemini-4-carbon"}) == []
    assert mb.others({"kind": "openai_compat", "base_url": "https://api.openai.com/v1", "model": "m"}) == []


def test_no_second_try_after_tools_or_bad_key():
    asked = []

    def worked(r, patient):
        asked.append(1)
        return orion.Result(error="timeout", tools=["edit"])
    assert mb.run(rec(), worked).error == "timeout" and len(asked) == 1
    asked.clear()
    assert mb.run(rec(), runner({"opencode/a-free": "auth"}, asked)).error == "auth" and len(asked) == 1


def test_openrouter_free_router_is_asked_again():
    calls = []

    def ask(r, patient):
        calls.append(r["model"])
        return orion.Result(error="http") if len(calls) == 1 else orion.Result(reply="ok")
    record = {"kind": "openai_compat", "base_url": "https://openrouter.ai/api/v1", "model": "openrouter/free"}
    assert mb.run(record, ask).reply == "ok" and calls == ["openrouter/free"] * 2


def test_chain_model_then_spare_agent(monkeypatch):
    """Полный путь run_profile: модели Gemini → запасной агент."""
    orion.upsert({"id": "main", "name": "Main", "kind": "openai_compat", "base_url": GEMINI,
                  "model": "gemini-3.8-flash", "fallback": "two"})
    orion.upsert({"id": "two", "name": "Two", "kind": "openai_compat", "base_url": "http://localhost/v1", "model": "m"})
    asked, bad = [], {"gemini-3.8-flash", "gemini-3.5-flash-lite"}

    def fake(r, prompt, **kw):
        asked.append(r["model"])
        return orion.Result(error="http") if r["model"] in bad else orion.Result(reply="я " + r["model"])
    monkeypatch.setattr(ac, "run_openai_compat", fake)
    ask = lambda: orion.run_profile(orion.get("main"), "вопрос", profile="p", character="", auto=False)  # noqa: E731
    res = ask()
    assert res.model == "gemini-3.1-flash-lite" and not res.agent_name
    bad.add("gemini-3.1-flash-lite")
    mb._tired.clear()
    asked.clear()
    res = ask()
    assert res.agent_name == "Two" and asked == ["gemini-3.8-flash", "gemini-3.5-flash-lite",
                                                 "gemini-3.1-flash-lite", "m"]


def test_silent_opencode_model_is_dropped(tmp_path, monkeypatch):
    script = tmp_path / "oc.py"
    script.write_text("import time\ntime.sleep(60)\n", "utf-8")
    monkeypatch.setattr(orion, "find_cli", lambda: sys.executable)
    monkeypatch.setattr(orion, "build_command", lambda *a, **k: [sys.executable, str(script)])
    started = time.time()
    res = orion._run_opencode(rec(_patience=1), "привет", profile="orion-chat", timeout=40, character="")
    assert res.error == "timeout" and time.time() - started < 20


def test_freellmapi_port_is_found(monkeypatch):
    import urllib.error

    def opener(req, timeout=0):
        if ":31415/" in req.full_url:
            raise urllib.error.URLError("refused")
        raise urllib.error.HTTPError(req.full_url, 401, "key", {}, None)
    monkeypatch.setattr(ac, "_opener", lambda: opener)
    assert ac.freellmapi_url() == "http://localhost:3001/v1"
