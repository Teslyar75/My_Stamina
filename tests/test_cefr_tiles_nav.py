"""Плитки CEFR в английском: стрелки водят по словам, Enter открывает сканер."""
from __future__ import annotations

import pytest

pytest.importorskip("tkinter")

from stamina.english.pages_setshub import CefrPage


@pytest.fixture
def page():
    # Окно не нужно: _tiles_key двигает индекс и глотает отсутствие focus_set.
    # На Windows параллельный Tk() иногда не читает init.tcl («No error»).
    pg = CefrPage.__new__(CefrPage)
    pg.COLS = 6
    pg.tiles = [type("T", (), {"w": {"slug": f"w{i}"}})() for i in range(12)]
    pg.tile_index = 0
    opened = []
    pg.ctx = type("Ctx", (), {"open_scanner": lambda _s, w: opened.append(w["slug"])})()
    pg._opened = opened
    yield pg


def _key(ks):
    return type("E", (), {"keysym": ks, "state": 0, "char": ""})()


def test_right_moves(page):
    page._tiles_key(_key("Right"))
    assert page.tile_index == 1


def test_down_moves_row(page):
    page._tiles_key(_key("Down"))
    assert page.tile_index == page.COLS


def test_up_stops(page):
    page._tiles_key(_key("Up"))
    assert page.tile_index == 0


def test_end_home(page):
    page._tiles_key(_key("End"))
    assert page.tile_index == 11
    page._tiles_key(_key("Home"))
    assert page.tile_index == 0


def test_enter_opens_scanner(page):
    page._tiles_key(_key("Right"))
    page._tiles_key(_key("Return"))
    assert page._opened == ["w1"]


def test_other_key_ignored(page):
    assert page._tiles_key(_key("a")) is False
