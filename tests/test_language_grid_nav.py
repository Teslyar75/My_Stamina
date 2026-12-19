"""Сетка языков: стрелки водят по карточкам, Enter открывает — без мыши."""
from __future__ import annotations

import pytest

tk = pytest.importorskip("tkinter")

from stamina.languages.screen import LanguagesScreen


class _Plugin:
    def __init__(self, code):
        self.code = code


@pytest.fixture
def screen():
    root = tk.Tk()
    root.withdraw()
    scr = LanguagesScreen.__new__(LanguagesScreen)
    scr.current_page = "grid"
    scr.lang_cards = [
        {"plugin": _Plugin("de"), "locked": False, "widget": object()},
        {"plugin": _Plugin("en"), "locked": False, "widget": object()},
        {"plugin": _Plugin("es"), "locked": False, "widget": object()},
    ]
    scr._card_index = 0
    opened = []
    scr._select_language = lambda code: opened.append(code)
    scr._opened = opened
    yield scr
    root.destroy()


def _key(ks):
    return type("E", (), {"keysym": ks, "state": 0, "char": ""})()


def test_right_moves_next(screen):
    assert screen._grid_key(_key("Right")) is True
    assert screen._card_index == 1


def test_left_stops_at_first(screen):
    screen._grid_key(_key("Left"))
    assert screen._card_index == 0


def test_end_and_home(screen):
    screen._grid_key(_key("End"))
    assert screen._card_index == 2
    screen._grid_key(_key("Home"))
    assert screen._card_index == 0


def test_enter_opens_selected_language(screen):
    screen._grid_key(_key("Right"))
    screen._grid_key(_key("Return"))
    assert screen._opened == ["en"]


def test_locked_card_does_not_open(screen):
    screen.lang_cards[0]["locked"] = True
    screen._grid_key(_key("Return"))
    assert screen._opened == []


def test_other_keys_ignored(screen):
    assert screen._grid_key(_key("a")) is False
