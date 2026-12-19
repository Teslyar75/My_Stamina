"""Эфир: лента сообщений прокручивается клавишами."""
from __future__ import annotations

import pytest

tk = pytest.importorskip("tkinter")

from stamina.comm_screen import CommScreen


class _Text:
    def __init__(self):
        self.calls = []

    def yview_moveto(self, v):
        self.calls.append(("moveto", v))

    def yview_scroll(self, n, unit):
        self.calls.append(("scroll", n, unit))


@pytest.fixture
def screen():
    root = tk.Tk()
    root.withdraw()
    scr = CommScreen.__new__(CommScreen)
    scr.text = _Text()
    scr.entry = None
    yield scr
    root.destroy()


def _key(ks, widget=None):
    return type("E", (), {"keysym": ks, "state": 0, "char": "", "widget": widget})()


def test_page_down_scrolls(screen):
    screen.on_key(_key("Next"))
    assert screen.text.calls == [("scroll", 1, "units")]


def test_home_goes_top(screen):
    screen.on_key(_key("Home"))
    assert screen.text.calls == [("moveto", 0.0)]


def test_end_goes_bottom(screen):
    screen.on_key(_key("End"))
    assert screen.text.calls == [("moveto", 1.0)]


def test_other_keys_ignored(screen):
    screen.on_key(_key("a"))
    assert screen.text.calls == []
