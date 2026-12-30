"""Живой голос бортового ИИ: выбор голоса, фразы по очереди, запасной голос компьютера."""
from __future__ import annotations

import time

import pytest

from stamina.voice import agent_voice, live, tts
from stamina.voice import edge_engine as ee
from stamina.voice_call import wav_seconds


@pytest.fixture
def ship(tmp_path, monkeypatch):
    monkeypatch.delenv("STAR_TYPING_SILENT", raising=False)
    monkeypatch.delenv("STAMINA_SILENT", raising=False)
    monkeypatch.setattr(ee.tts_edge, "ready", lambda: True)
    eng = ee.EdgeEngine(folder=tmp_path)
    eng.bad = False
    played, local = [], []

    def fetch(text, voice, rate, path):
        if eng.bad:
            raise ConnectionError("no route")
        path.parent.mkdir(parents=True, exist_ok=True)
        path.write_bytes(f"{voice}|{text}".encode().ljust(6000))

    class Player:
        def play(self, path):
            played.append(path.read_bytes().decode(errors="ignore").strip().split("|"))
            time.sleep(0.02)
            return True

        def stop(self):
            pass
    eng._fetch = fetch
    monkeypatch.setattr(live, "_engine", eng)
    monkeypatch.setattr(ee, "make_player", Player)
    monkeypatch.setattr(tts, "_speak_local", lambda text, **kw: local.append((text, kw.get("voice", ""))) or True)
    eng.played, eng.local = played, local
    yield eng
    live.stop()
    eng.close()


def settle():
    end = time.monotonic() + 5
    while live.speaking() and time.monotonic() < end:
        time.sleep(0.01)


LONG = "Маршрут проложен, пилот, всё готово. Впереди спокойный сектор без помех."


def test_ship_speaks_live_phrase_by_phrase(ship):
    assert tts.speak(LONG, role="dev") and tts.speaking()
    settle()
    assert [v for v, _t in ship.played] == ["ru-RU-DmitryNeural"] * 2 and not ship.local


def test_no_internet_computer_voice_says_everything(ship):
    ship.bad = True
    tts.speak(LONG)
    settle()
    assert ship.local == [(LONG, "")] and not ship.played


def test_computer_voice_by_choice(ship):
    for voice in (live.COMPUTER, "Microsoft Pavel"):
        tts.speak("Проверка связи.", voice=voice)
    assert [v for _t, v in ship.local] == [live.COMPUTER, "Microsoft Pavel"] and not ship.played


def test_guide_keeps_its_offline_voice(ship):
    tts.speak("Это мостик.", role="guide")
    assert ship.local and not ship.played


def test_new_phrase_cuts_the_old_one(ship):
    tts.speak(LONG)
    tts.speak("Стоп.")
    settle()
    assert ship.played[-1][1] == "Стоп." and len(ship.played) <= 2


def test_agents_sound_different(ship):
    assert agent_voice.voice_for({"id": "orion"}, "ru") == ""
    assert agent_voice.voice_for({"id": "grok"}, "ru") == "ru-RU-SvetlanaNeural"
    assert agent_voice.voice_for({"id": "grok"}, "ru", {"tts_voice": "ru-RU-SvetlanaNeural"}) == "ru-RU-DmitryNeural"
    assert live.COMPUTER in agent_voice.choices() and "en-GB-SoniaNeural" in agent_voice.choices()


def test_filler_is_ready_before_it_is_needed(ship):
    path = tts.render("Секунду, пилот.", role="dev")
    assert path == tts.cache_path("Секунду, пилот.", role="dev") and wav_seconds(path) == 1.0
    ship.bad = True
    assert tts.play_cached("Секунду, пилот.", role="dev")
    settle()
    assert ship.played and not ship.local
