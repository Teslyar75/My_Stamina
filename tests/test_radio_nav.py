"""Радиорубка: ↑ ↓ водят по станциям, Enter включает; ← → остаются избранному."""
from __future__ import annotations

import pytest

tk = pytest.importorskip("tkinter")

from stamina.radio.screen import RadioScreen


class _Eng:
    def __init__(self):
        self.played = []
        self.fav = []

    def play_station(self, st):
        self.played.append(st.get("name"))
        return True

    def next_favorite(self):
        self.fav.append(1)

    def prev_favorite(self):
        self.fav.append(-1)

    def toggle(self):
        pass

    def set_volume(self, v):
        pass


@pytest.fixture
def screen():
    root = tk.Tk()
    root.withdraw()
    scr = RadioScreen.__new__(RadioScreen)
    scr.eng = _Eng()
    scr._list_cols = 2
    scr._card_index = 0
    scr._cards = {
        f"u{i}": {"st": {"name": f"Станция {i}"}, "card": object()}
        for i in range(6)
    }
    yield scr
    root.destroy()


def _key(ks):
    return type("E", (), {"keysym": ks, "state": 0, "char": ""})()


def test_down_moves_by_row(screen):
    screen.on_key(_key("Down"))
    assert screen._card_index == 2


def test_up_stops_at_top(screen):
    screen.on_key(_key("Up"))
    assert screen._card_index == 0


def test_end_and_home(screen):
    screen.on_key(_key("End"))
    assert screen._card_index == 5
    screen.on_key(_key("Home"))
    assert screen._card_index == 0


def test_enter_plays_selected(screen):
    screen.on_key(_key("Down"))
    screen.on_key(_key("Return"))
    assert screen.eng.played == ["Станция 2"]


def test_left_right_still_favorites(screen):
    screen.on_key(_key("Right"))
    screen.on_key(_key("Left"))
    assert screen.eng.fav == [1, -1]
