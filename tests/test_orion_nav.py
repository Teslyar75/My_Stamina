"""Орион: лента, экипаж и архив листаются с клавиатуры, пульт набора не задет."""
from __future__ import annotations

import pytest

tk = pytest.importorskip("tkinter")

from stamina.orion_screen import OrionScreen


class _Text:
    def __init__(self):
        self.calls = []

    def yview_moveto(self, v):
        self.calls.append(("moveto", v))

    def yview_scroll(self, n, unit):
        self.calls.append(("scroll", n, unit))


class _Entry:
    def __init__(self, calls):
        self.calls = calls

    def focus_set(self):
        self.calls.append("focus")

    def selection_range(self, a, b):
        self.calls.append(("select", a, b))


@pytest.fixture
def scr():
    root = tk.Tk()
    root.withdraw()
    s = OrionScreen.__new__(OrionScreen)
    s.text = _Text()
    s.entry = None
    s.current_tab = "chat"
    s._archive_rows = []
    s._archive_detail_idx = -1
    s._crew_order = ["orion", "helper"]
    s._draft_id = "orion"
    s.hints = []
    s._hint = lambda text, color=None: s.hints.append(text)
    s.edited = []

    def _edit(aid):
        s._draft_id = aid
        s.edited.append(("card", aid))

    s._edit_agent = _edit
    s._refresh_crew = lambda: None
    s._edit_agent_full = lambda aid: s.edited.append(("full", aid))
    s.opened = []

    def _open(i):
        s._archive_detail_idx = i
        s.opened.append(i)

    s._archive_open = _open
    s._archive_back = lambda: s.opened.append("back")
    s.arch_calls = []
    s.arch_entry = _Entry(s.arch_calls)
    yield s
    root.destroy()


def _key(ks, state=0, widget=None):
    return type("E", (), {"keysym": ks, "state": state, "char": "", "widget": widget})()


def test_ctrl_arrows_scroll_feed(scr):
    scr.on_key(_key("Up", 0x4))
    scr.on_key(_key("Down", 0x4))
    scr.on_key(_key("Next", 0x4))
    scr.on_key(_key("Home", 0x4))
    assert scr.text.calls == [("scroll", -3, "units"), ("scroll", 3, "units"),
                              ("scroll", 1, "pages"), ("moveto", 0.0)]


def test_plain_arrows_stay_with_text(scr):
    scr.on_key(_key("Up"))
    assert scr.text.calls == []


def test_composer_keys_pass_through(scr):
    class _Box:
        def __str__(self):
            return ".box"

    class _Inner:
        def __str__(self):
            return ".box.text"

    box = _Box()
    inner = _Inner()
    scr.entry = box
    scr.on_key(_key("Up", 0x4, inner))
    assert scr.text.calls == []


def test_crew_walks_and_opens(scr):
    scr.current_tab = "agents"
    scr.on_key(_key("Down", 0x4))
    assert scr._draft_id == "helper"
    scr.on_key(_key("Return", 0x4))
    assert scr.edited == [("card", "helper"), ("full", "helper")]
    assert scr.hints[-1] == "Пассажир: helper"


def test_crew_clamps_at_first(scr):
    scr.current_tab = "agents"
    scr.on_key(_key("Up", 0x4))
    assert scr._draft_id == "orion"


def test_archive_walk_and_escape(scr):
    scr.current_tab = "archive"
    scr._archive_rows = [{"m": 1}, {"m": 2}, {"m": 3}]
    scr.on_key(_key("Down", 0x4))
    scr.on_key(_key("Down", 0x4))
    scr.on_key(_key("Next", 0x4))
    scr.on_key(_key("Escape"))
    assert scr.opened == [0, 1, 2, "back"]


def test_archive_empty_is_harmless(scr):
    scr.current_tab = "archive"
    scr.on_key(_key("Down", 0x4))
    assert scr.hints and scr.opened == []


def test_archive_ctrl_f_and_enter(scr):
    scr.current_tab = "archive"
    scr._archive_rows = [{"m": 1}]
    scr.on_key(_key("f", 0x4))
    scr.on_key(_key("Return"))
    assert scr.arch_calls == ["focus", ("select", 0, "end")]
    assert scr.opened == [0]

