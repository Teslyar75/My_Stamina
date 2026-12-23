"""Автосмена агента: основной не на связи — отвечает запасной."""
import pytest

from stamina import agent_connect as ac
from stamina import orion, orion_link


@pytest.fixture()
def crew(tmp_path, monkeypatch):
    monkeypatch.setattr(orion, "_root", lambda: tmp_path)
    monkeypatch.setattr(orion, "available", lambda: (False, ""))
    orion_link.clear_cache()
    for rid in ("main", "second", "third"):
        orion.upsert({"id": rid, "name": rid.upper(), "kind": "openai_compat", "model": "m",
                      "base_url": f"http://localhost/{rid}"})
    orion.set_active("main")
    down, asked = {"main": "network"}, []

    def fake(rec, prompt, **_kw):
        asked.append((rec["id"], prompt))
        err = down.get(rec["id"])
        return orion.Result(error=err) if err else orion.Result(reply="я " + rec["id"], session="ses_x")
    monkeypatch.setattr(ac, "run_openai_compat", fake)
    return down, asked


def ask(**kw):
    return orion.run_profile(orion.get("main"), "вопрос", profile="p", character="", **kw)


def test_next_on_board_answers_and_main_returns(crew):
    down, asked = crew
    res = ask()
    assert (res.reply, res.agent_id, res.agent_name, res.fallback_from) == ("я second", "second", "SECOND", "network")
    assert res.session == ""                       # сессия основного не подменяется
    assert orion.active()["id"] == "main"          # выбор пилота не тронут
    down.clear()
    res = ask()
    assert res.reply == "я main" and not res.agent_name


def test_chosen_spare_goes_first_and_disabled_is_skipped(crew):
    assert orion.set_spare("main", "third")
    assert ask().agent_id == "third"
    orion.set_spare("main", "")
    orion.upsert({**orion.get("second"), "enabled": False})
    assert ask().agent_id == "third"


def test_all_down_keeps_main_error(crew):
    down, _ = crew
    down.update(second="auth", third="rate")
    res = ask()
    assert res.error == "network" and res.tried == ["SECOND", "THIRD"]


def test_switch_off_and_second_pass(crew):
    assert ask(auto=False).error == "network"
    orion.set_auto_switch(False)
    assert not orion.auto_switch() and ask().error == "network"
    orion.set_spare("main", "third")               # назначенный пилотом работает всегда
    assert ask().agent_id == "third"


def test_stop_does_not_call_spares(crew):
    down, asked = crew
    down["main"] = "stopped"
    assert ask().error == "stopped" and [a for a, _ in asked] == ["main"]


def test_spare_knows_the_talk(crew):
    _, asked = crew
    orion.remember("main", "pilot", "меня зовут Сова")
    orion.remember("main", "orion", "принято")
    orion.remember("main", "pilot", "вопрос")
    ask()
    prompt = dict(asked)["second"]
    talk = prompt[prompt.index("[ПОСЛЕДНИЕ"):]
    assert "меня зовут Сова" in talk and talk.count("вопрос") == 1
    asked.clear()
    ask(talk=False)
    assert "Сова" not in dict(asked)["second"]


def test_known_dead_main_is_not_waited_for(crew, monkeypatch):
    down, asked = crew
    down.clear()
    rec = orion.get("main")
    bad = orion_link.Health(False, "timeout", "down")
    orion_link._cache_put(orion_link._cache_key(rec), bad)
    monkeypatch.setattr(orion_link, "probe", lambda *_a, **_k: bad)
    assert ask().agent_id == "second" and [a for a, _ in asked] == ["second"]
    monkeypatch.setattr(orion_link, "probe", lambda *_a, **_k: orion_link.Health(True, "", "ok"))
    assert ask().reply == "я main"                 # связь вернулась — отвечает основной


def test_agent_without_key_or_bridge_is_not_a_spare(crew):
    orion.upsert({**orion.get("second"), "base_url": "https://api.example.com/v1"})   # ключа нет
    orion.upsert({**orion.get("third"), "kind": "github_bridge"})
    assert orion.spares(orion.get("main")) == []


def test_remember_marks_who_answered(crew):
    orion.remember("main", "orion", "ответ", by="SECOND")
    assert orion.history("main")["messages"][-1]["by"] == "SECOND"
