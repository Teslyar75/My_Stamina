"""Живые голоса книги: запас фраз, повторы, второй голос, голос Windows без сети — без сети и звука."""
from __future__ import annotations

import time

import pytest

from stamina.voice import edge_engine as ee
from stamina.voice import engine as eng
from stamina.voice.reader_tts import ReaderQueue


class Spare(eng.Engine):
    name = "spare"

    def __init__(self):
        super().__init__()
        self.available = True
        self.said, self.cancelled = [], 0

    def _start(self, sid, text, rate, lang, voice=""):
        self.said.append((sid, text, lang))
        self.events.put(("done", sid, "1"))

    def _cancel(self):
        self.cancelled += 1


class Player:
    played: list = []

    def stop(self):
        pass

    def play(self, path):
        self.played.append(path)
        return True


@pytest.fixture
def make(tmp_path, monkeypatch):
    monkeypatch.setattr(ee.tts_edge, "ready", lambda: True)
    monkeypatch.setattr(ee, "_Mci", Player)
    monkeypatch.setattr(ee, "_Process", Player)
    Player.played = []
    made = []

    def build(fetch):
        e = ee.EdgeEngine(Spare(), tmp_path)
        e.calls = []

        def go(text, voice, rate, path):
            e.calls.append((text, voice))
            fetch(text, voice, len(e.calls))
            path.parent.mkdir(parents=True, exist_ok=True)
            path.write_bytes(b"x" * 500)
        e._fetch = go
        made.append(e)
        return e
    yield build
    for e in made:
        e.close()


def wait(e, kind, sid, timeout=5.0):
    end = time.monotonic() + timeout
    seen = []
    while time.monotonic() < end:
        seen += e.poll()
        if any(k == kind and s == sid for k, s, _x in seen):
            return seen
        time.sleep(0.01)
    raise AssertionError(f"не дождались {kind}: {seen}")


def ok(*_a):
    pass


def refuse(*_a):
    raise RuntimeError("No audio was received")


def test_speaks_and_reuses_the_file(make):
    e = make(ok)
    for _ in range(2):
        sid = e.speak("Вечерело.", lang="ru", voice="ru-RU-SvetlanaNeural")
        wait(e, "done", sid)
    assert e.calls == [("Вечерело.", "ru-RU-SvetlanaNeural")] and len(Player.played) == 2


def test_retry_then_second_voice(make):
    def only_dmitry(_t, voice, _n):
        if "Dmitry" not in voice:
            refuse()
    e = make(only_dmitry)
    wait(e, "done", e.speak("Вечерело.", lang="ru", voice="ru-RU-SvetlanaNeural"))
    assert [v for _t, v in e.calls] == ["ru-RU-SvetlanaNeural", "ru-RU-SvetlanaNeural", "ru-RU-DmitryNeural"]
    assert e.notice and not e.fallback.said


def test_windows_voice_when_nothing_answers(make):
    e = make(refuse)
    sid = e.speak("Вечерело.", lang="ru")
    wait(e, "done", sid)
    assert e.fallback.said == [(sid, "Вечерело.", "ru")]


def test_offline_does_not_knock_again(make):
    def down(*_a):
        raise ConnectionError("no route")
    e = make(down)
    for text in ("Раз.", "Два."):
        wait(e, "done", e.speak(text, lang="ru"))
    assert len(e.calls) == 1 and len(e.fallback.said) == 2


def test_saved_phrase_sounds_offline(make):
    e = make(ok)
    assert e.save_all(["Раз.", "Два."], 0, "ru", "", lambda *_a: None, lambda: False) == 0
    e._offline_until = time.monotonic() + 60
    wait(e, "done", e.speak("Два.", lang="ru"))
    assert not e.fallback.said and len(e.calls) == 2


def test_language_decides_the_voice(make):
    e = make(ok)
    assert e.voice_for("Hello", "en", "ru-RU-DmitryNeural").startswith("en-")
    assert e.voice_for("Привет", "", "") == "ru-RU-DmitryNeural"
    assert e.voice_for("Cześć", "pl", "") == ""
    sid = e.speak("Cześć wszystkim", lang="pl")
    wait(e, "done", sid)
    assert e.fallback.said


def test_stop_silences_the_late_phrase(make):
    e = make(lambda *_a: time.sleep(0.2))
    e.speak("Вечерело.", lang="ru")
    e.stop()
    time.sleep(0.4)
    assert not Player.played and not e.poll()


def test_queue_prepares_next_phrases(make):
    e = make(ok)
    text = "\n\n".join(f"Это предложение номер {i} и оно достаточно длинное." for i in range(10))
    q = ReaderQueue(e, text, lang="ru", duck_radio=False)
    q.play()
    end = time.monotonic() + 5
    while q.state != "idle" and time.monotonic() < end:
        q.poll()
        time.sleep(0.005)
    assert q.state == "idle" and len(Player.played) == 10 and len(e.calls) == 10


def test_cache_keeps_its_limit(make, monkeypatch):
    e = make(ok)
    e.save_all([f"Фраза {i}." for i in range(5)], 0, "ru", "", lambda *_a: None, lambda: False)
    monkeypatch.setattr(ee, "CACHE_LIMIT", 1000)
    e.trim_cache()
    assert len(list(e.folder.glob("*/*.mp3"))) == 2


def test_rate_matches_the_label():
    assert (ee.percent(0), ee.percent(1), ee.percent(-4), ee.percent(6)) == ("+0%", "+15%", "-50%", "+90%")


def test_spec_opens_the_live_voice():
    e, voice = eng.make_engine_for("edge:en-GB-SoniaNeural")
    assert e.name == "edge" and voice == "en-GB-SoniaNeural"
    assert eng.make_engine_for("")[0].name != "edge", "документы без выбора читает голос Windows"


def test_every_voice_knows_its_language():
    for lang, rows in ee.VOICES.items():
        assert rows and all(n.startswith(lang + "-") and g in "mf" for n, _c, g in rows)
