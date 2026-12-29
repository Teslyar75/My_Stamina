"""Вкладки отсека языка собраны в четыре группы; ни одна страница не потерялась."""
from __future__ import annotations

import os
import sys
from pathlib import Path

import pytest

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))

from tests.test_langs_new_ui import _app, _pump  # noqa: E402

from stamina.english.screen import GROUPS, SUBPAGES, group_of  # noqa: E402


def test_every_page_has_its_place():
    pages = [p for _g, _title, ps in GROUPS for p in ps]
    assert len(pages) == len(set(pages))
    assert set(pages) | {"settings"} == {n for n, _t in SUBPAGES}


@pytest.fixture
def scr():
    old = os.environ.get("APPDATA")
    app = _app()
    try:
        app.geometry("1280x800")
        app.show("english")
        s = app.screens["english"]
        for _ in range(900):
            if s._built:
                break
            _pump(app, 0.1)
        assert s._built
        _pump(app, 0.3)
        yield app, s
    finally:
        app.destroy()
        os.environ.pop("APPDATA", None) if old is None else os.environ.__setitem__("APPDATA", old)


def _seen(s):
    return {n for n, b in s.nav.items() if b.winfo_ismapped()}


def test_group_shows_its_pages_and_remembers_the_last(scr):
    app, s = scr
    assert _seen(s) == {"overview", "lessons", "practice", "review", "settings"}
    s.show_group("words")
    _pump(app, 0.3)
    assert s.current == "sets" and _seen(s) == {"sets", "warehouse", "lists", "book", "settings"}
    s.show("lists")
    s.show_group("log")
    _pump(app, 0.3)
    assert s.current == "log" and _seen(s) == {"settings"}
    s.show_group("words")
    assert s.current == "lists"
    s.show("settings")
    _pump(app, 0.3)
    assert s.current == "settings" and _seen(s) == {"settings"}
    s.show("word_formation")            # переход из другого места открывает нужную группу
    _pump(app, 0.3)
    assert group_of(s.current) == "grammar" and _seen(s) == {"grammar", "phrasal", "word_formation", "settings"}


def test_nothing_goes_past_the_edge(scr):
    app, s = scr
    for size in ("1280x800", "1000x700"):
        app.geometry(size)
        for g in ("today", "words", "grammar"):
            s.show_group(g)
            _pump(app, 0.4)
            shown = [b for b in (*s.groups.values(), *s.nav.values()) if b.winfo_ismapped() and b.master is s._tabs]
            assert max(b.winfo_x() + b.winfo_width() for b in shown) <= s._tabs.winfo_width(), (size, g)


def test_languages_opens_without_mode_screen(scr):
    app, _s = scr
    app.show("languages")
    _pump(app, 0.5)
    ls = app.screens["languages"]
    assert ls.current_page == "grid" and ls.snapshot_place().sub == "grid"
    texts = []

    def walk(w):
        for c in w.winfo_children():
            texts.append(getattr(c, "_text", ""))
            walk(c)
    walk(ls)
    assert sum("МОБИЛЬНЫЙ" in str(x) for x in texts) == 1
    ls._select_language("de")
    app.show("bridge")
    _pump(app, 0.3)
    app.show("languages")
    _pump(app, 0.3)
    assert ls.lang_screen is not None, "возвращение в отсек оставляет открытый язык"


def test_mobile_module_button_is_visible_inside_a_language(scr, monkeypatch):
    from stamina.mobile_module import panel
    app, s = scr
    opened = []
    monkeypatch.setattr(panel, "open_module", lambda app, _module: opened.append(app))
    for size in ("1280x800", "1000x700"):
        app.geometry(size)
        _pump(app, 0.4)
        b = s.mobile_btn
        assert b.winfo_ismapped()
        assert b.winfo_rootx() >= s.winfo_rootx() and b.winfo_rootx() + b.winfo_width() <= s.winfo_rootx() + s.winfo_width()
    s._open_mobile()
    assert opened == [app]
