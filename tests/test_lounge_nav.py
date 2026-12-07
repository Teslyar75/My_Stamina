"""Лобби: стрелки водят по карточкам игр, Enter запускает — без мыши."""
from __future__ import annotations

import pytest

tk = pytest.importorskip("tkinter")

from stamina.lounge.screen import GAMES, LoungeScreen


class _App:
    def __init__(self):
        self.opened = []
        self.status = []

    def open_help(self):
        pass

    def set_status(self, *a, **_kw):
        self.status.append(a)

    def show(self, name):
        self.opened.append(name)


@pytest.fixture
def screen():
    root = tk.Tk()
    root.withdraw()
    # берём только логику выбора: виджеты подменяем заглушками
    scr = LoungeScreen.__new__(LoungeScreen)
    scr.app = _App()
    scr.game = None
    scr.cards = [{"id": g["id"]} for g in GAMES]
    scr._card_widgets = [object() for _ in GAMES]
    scr._lobby_index = 0
    scr._focused = []

    scr._lobby_focus = lambda i: scr._focused.append(i) or setattr(scr, "_lobby_index", i)
    launched = []
    scr.launch = lambda gid: launched.append(gid)
    scr._launched = launched
    yield scr
    root.destroy()


def _key(ks):
    return type("E", (), {"keysym": ks, "state": 0, "char": ""})()


def test_right_moves_next(screen):
    assert screen._lobby_key(_key("Right")) is True
    assert screen._lobby_index == 1


def test_left_stops_at_first(screen):
    screen._lobby_key(_key("Left"))
    assert screen._lobby_index == 0


def test_down_moves_one_row(screen):
    screen._lobby_key(_key("Down"))
    assert screen._lobby_index == 3, "сетка в три колонки"


def test_up_stops_at_top(screen):
    screen._lobby_key(_key("Up"))
    assert screen._lobby_index == 0


def test_end_and_home(screen):
    screen._lobby_key(_key("End"))
    assert screen._lobby_index == len(GAMES) - 1
    screen._lobby_key(_key("Home"))
    assert screen._lobby_index == 0


def test_enter_launches_selected(screen):
    screen._lobby_key(_key("Down"))
    screen._lobby_key(_key("Return"))
    assert screen._launched == [GAMES[3]["id"]]


def test_unknown_key_is_ignored(screen):
    assert screen._lobby_key(_key("a")) is False
