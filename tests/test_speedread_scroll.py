"""Скорочтение: страницы со лентой прокручиваются клавишами."""
from __future__ import annotations

import pytest

tk = pytest.importorskip("tkinter")

from stamina.speedread.screen import _scroll_keys


class _Canvas:
    def __init__(self):
        self.calls = []

    def yview_scroll(self, n, unit):
        self.calls.append(("scroll", n, unit))

    def yview_moveto(self, v):
        self.calls.append(("moveto", v))


@pytest.fixture
def page():
    root = tk.Tk()
    root.withdraw()
    canvas = _Canvas()
    pg = type("P", (), {"sf": type("SF", (), {"canvas": canvas})()})()
    pg.canvas = canvas
    yield pg
    root.destroy()


def _key(ks):
    return type("E", (), {"keysym": ks, "state": 0, "char": ""})()


def test_page_down(page):
    assert _scroll_keys(page, _key("Next")) is True
    assert page.canvas.calls == [("scroll", 1, "pages")]


def test_page_up(page):
    assert _scroll_keys(page, _key("Prior")) is True
    assert page.canvas.calls == [("scroll", -1, "pages")]


def test_home_end(page):
    _scroll_keys(page, _key("Home"))
    _scroll_keys(page, _key("End"))
    assert page.canvas.calls == [("moveto", 0.0), ("moveto", 1.0)]


def test_other_key_ignored(page):
    assert _scroll_keys(page, _key("a")) is False
    assert page.canvas.calls == []


def test_no_scroll_frame_is_safe():
    """Страница без ленты не падает."""
    assert _scroll_keys(object(), _key("Next")) is False
