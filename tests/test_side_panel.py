"""«◧ ПАНЕЛЬ»: приборы мостика и список документов убираются, основная часть занимает их место."""
from __future__ import annotations

import os
import tkinter as tk
from types import SimpleNamespace
from unittest import mock

import pytest

from stamina import pilots, skinkit
from stamina.bridge import Bridge
from tests.test_bridge_zen import make_app


@pytest.fixture
def root():
    try:
        r = tk.Tk()
    except tk.TclError:
        pytest.skip("нет дисплея")
    r.geometry("1300x760+0+0")
    yield r
    r.destroy()


@pytest.mark.parametrize("kind", ["console", "left", "bench", "page", "desk", "line", "calm"])
def test_bridge(root, monkeypatch, kind):
    real = skinkit.get
    monkeypatch.setattr(skinkit, "get", lambda key, *a: kind if key == "bridge" else real(key, *a))
    app = make_app()
    app.store.save_settings = lambda: None
    br = Bridge(root, app)
    br.pack(fill=tk.BOTH, expand=True)
    root.update()
    if kind in ("line", "calm"):
        assert not br.side and not br.btn_side.winfo_manager()
        return
    before = br.center.winfo_width()
    br.toggle_side()
    root.update()
    assert app.store.settings["bridge_side"] is False
    assert not any(w.winfo_ismapped() for w in br.side)
    assert br.center.winfo_width() > before and br.center.winfo_width() > root.winfo_width() - 40
    assert br.viewport.winfo_width() > root.winfo_width() - 40
    br.toggle_side()
    root.update()
    assert all(w.winfo_ismapped() for w in br.side) and abs(br.center.winfo_width() - before) <= 2


def test_documents(root, tmp_path):
    from stamina.docs_screen import DocsScreen
    with mock.patch.dict(os.environ):
        os.environ.pop("STAMINA_PILOT_DIR", None)
        pilots.reset_root(tmp_path)
        store = SimpleNamespace(settings={}, save_settings=lambda: None)
        scr = DocsScreen(root, mock.Mock(store=store))
        scr.pack(fill=tk.BOTH, expand=True)
        scr.new_doc()
        root.update()
        before = scr.right_panel.winfo_width()
        scr.toggle_side()
        root.update()
        assert store.settings["docs_side"] is False and not scr.left_panel.winfo_ismapped()
        assert scr.right_panel.winfo_width() > before + 100
        scr.toggle_help(True)                       # справка живёт в левой панели
        root.update()
        assert scr.left_panel.winfo_ismapped()
        scr.toggle_help(False)
        root.update()
        assert not scr.left_panel.winfo_ismapped()
        scr.toggle_focus(True)
        scr.toggle_focus(False)
        root.update()
        assert not scr.left_panel.winfo_ismapped()  # выход из фокуса не возвращает спрятанное
        scr.toggle_side()
        root.update()
        assert scr.left_panel.winfo_ismapped() and abs(scr.right_panel.winfo_width() - before) <= 2
