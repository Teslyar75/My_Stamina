"""Лаборатория: стрелки вращают вид, R — сброс, M — ещё связи, Enter — раскрыть звезду."""
from __future__ import annotations

import pytest

tk = pytest.importorskip("tkinter")

from stamina.laboratory import LabScreen


@pytest.fixture
def lab():
    root = tk.Tk()
    root.withdraw()
    scr = LabScreen.__new__(LabScreen)
    scr.yaw = 0.0
    scr.pitch = 0.0
    scr.zoom = 1.0
    scr.selected_id = "star-1"
    scr.calls = []
    scr._redraw = lambda: scr.calls.append("redraw")
    scr.reset_view = lambda: scr.calls.append("reset")
    scr.show_more_neighbors = lambda: scr.calls.append("more")
    scr.select_star = lambda node: scr.calls.append(("select", node))
    yield scr
    root.destroy()


def _key(ks):
    return type("E", (), {"keysym": ks, "state": 0, "char": ""})()


def test_arrows_rotate(lab):
    lab.on_key(_key("Right"))
    assert lab.yaw > 0
    lab.on_key(_key("Up"))
    assert lab.pitch < 0
    assert "redraw" in lab.calls


def test_zoom(lab):
    lab.on_key(_key("plus"))
    assert lab.zoom > 1.0
    lab.on_key(_key("minus"))
    assert abs(lab.zoom - 1.0) < 1e-6


def test_reset_and_more(lab):
    lab.on_key(_key("r"))
    lab.on_key(_key("m"))
    assert lab.calls == ["reset", "more"]


def test_enter_opens_selected_star(lab):
    lab.on_key(_key("Return"))
    assert ("select", "star-1") in lab.calls


def test_other_key_ignored(lab):
    lab.on_key(_key("z"))
    assert lab.calls == []
