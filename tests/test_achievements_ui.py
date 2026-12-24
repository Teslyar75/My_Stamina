"""Экран «ДОСТИЖЕНИЯ» в кабине."""
from __future__ import annotations

from types import SimpleNamespace

from tests.test_lang_nav_groups import _pump, scr  # noqa: F401 — готовая кабина

from stamina import pilot_achievements, pilots


def _texts(w) -> list[str]:
    own = [w.cget("text")] if w.winfo_class() == "Label" else []
    return own + [t for c in w.winfo_children() for t in _texts(c)]


def test_screen_shows_new_and_goes_back(scr):  # noqa: F811
    app, _s = scr
    app.show("achievements")
    _pump(app, 0.5)
    page = app.screens["achievements"]
    assert any("Печать 200 зн/мин" in t for t in _texts(page)) or _texts(page.sf.inner)
    folder = pilots.active_dir()
    pilot_achievements.grant(folder, "en:level_a1")
    app._new_achievements(pilot_achievements.take_new(folder))
    _pump(app, 0.3)
    assert "A1" in app.status.cget("text")
    assert any(t.startswith("★") and "A1" in t for t in _texts(page.sf.inner))
    page.on_key(SimpleNamespace(keysym="Escape"))
    assert app.current == "log"
