"""Наборы английского: стрелки водят по плиткам, PgUp/PgDn листают страницы."""
from __future__ import annotations

import pytest

tk = pytest.importorskip("tkinter")

from stamina.english.pages_main import SetsPage


@pytest.fixture
def page():
    root = tk.Tk()
    root.withdraw()
    pg = SetsPage.__new__(SetsPage)
    pg.COLS, pg.ROWS = 6, 4
    pg.tiles = [type("T", (), {"w": {"slug": f"s{i}"}})() for i in range(10)]
    pg.tile_index = 0
    pg.page = 0
    pg._alt = lambda: False
    pages = []
    pg.go = lambda d: pages.append(d)
    pg._pages = pages
    opened = []
    pg.ctx = type("Ctx", (), {"open_scanner": lambda _s, w: opened.append(w["slug"])})()
    pg._opened = opened
    yield pg
    root.destroy()


def _key(ks):
    return type("E", (), {"keysym": ks, "state": 0, "char": ""})()


def test_right_moves_between_tiles_not_pages(page):
    page.on_key(_key("Right"))
    assert page.tile_index == 1
    assert page._pages == [], "стрелка больше не листает страницы"


def test_down_moves_row(page):
    page.on_key(_key("Down"))
    assert page.tile_index == 6


def test_page_keys_still_turn_pages(page):
    page.on_key(_key("Next"))
    page.on_key(_key("Prior"))
    assert page._pages == [1, -1]


def test_enter_opens_scanner(page):
    page.on_key(_key("Right"))
    page.on_key(_key("Return"))
    assert page._opened == ["s1"]


def test_end_goes_to_last_tile(page):
    page.on_key(_key("End"))
    assert page.tile_index == 9
