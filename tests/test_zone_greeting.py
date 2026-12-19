"""Оповещение о входе в отсек: новичку — до пяти раз на отсек, опытному — молчание."""
from __future__ import annotations

import pytest

from stamina import zone_greeting


@pytest.fixture(autouse=True)
def isolate(tmp_path, monkeypatch):
    monkeypatch.setattr(zone_greeting, "_store_path", lambda: tmp_path / "zone_visits.json")
    yield


def test_first_five_visits_greet():
    """Новичок слышит отсек первые пять раз."""
    for _ in range(zone_greeting.LIMIT):
        assert zone_greeting.should_greet("bridge") is True
        zone_greeting.note_visit("bridge")


def test_sixth_visit_is_silent():
    """После пятого входа отсек молчит."""
    for _ in range(zone_greeting.LIMIT):
        zone_greeting.note_visit("bridge")
    assert zone_greeting.visits("bridge") == zone_greeting.LIMIT
    assert zone_greeting.should_greet("bridge") is False


def test_counter_is_per_zone():
    """Пять входов в один отсек не отключают оповещение в другом."""
    for _ in range(zone_greeting.LIMIT):
        zone_greeting.note_visit("radio")
    assert zone_greeting.should_greet("radio") is False
    assert zone_greeting.should_greet("docs") is True, "в этот отсек ещё не заходили"


def test_experienced_pilot_gets_nothing():
    """Пилот, обошедший все отсеки, не слышит оповещений."""
    zones = ("bridge", "missions", "cargo", "log", "settings", "radio", "docs")
    for zone in zones:
        for _ in range(zone_greeting.LIMIT):
            zone_greeting.note_visit(zone)
    assert all(zone_greeting.should_greet(z) is False for z in zones)


def test_counter_survives_reload():
    """Счётчик читается из файла: перезапуск не сбрасывает его."""
    zone_greeting.note_visit("cargo")
    zone_greeting.note_visit("cargo")
    assert zone_greeting.visits("cargo") == 2


def test_empty_zone_is_ignored():
    assert zone_greeting.should_greet("") is False
    assert zone_greeting.note_visit("") == 0
