"""Кому открыты миссии набора: разработчику все, остальным — по порядку."""
from __future__ import annotations

from stamina import pilots, storage


def _store(missions: dict):
    s = storage.Store.__new__(storage.Store)
    s.stats = {"missions": missions}
    return s


def test_missions_open_in_order_and_all_at_once_for_the_developer(monkeypatch) -> None:
    first, second, tenth = ({"num": n, "lang": "en"} for n in (1, 2, 10))
    s = _store({"en-01": {"stars": 1}})
    monkeypatch.setattr(pilots, "is_captain", lambda p=None: False)
    assert s.is_unlocked(first) and s.is_unlocked(second) and not s.is_unlocked(tenth)
    monkeypatch.setattr(pilots, "is_captain", lambda p=None: True)
    assert s.is_unlocked(tenth)
