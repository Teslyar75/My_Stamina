# -*- coding: utf-8 -*-
"""Тесты свайп-сортировки (вправо=Знаю / влево=Не знаю) во вкладке ГЛАГОЛЫ."""
from __future__ import annotations

import tkinter as tk
from types import SimpleNamespace

import pytest

from stamina.english import verbs
from stamina.english.pages_verbs import VERB_SWIPE_THRESHOLD, VerbsTab
from stamina.english.progress import Progress


class _DummyCtx:
    def __init__(self, progress: Progress) -> None:
        self.progress = progress

    def audio_button(self, parent, text, text_fn, **kw):
        return tk.Button(parent, text=text)


def _make_tab(tmp_path):
    try:
        root = tk.Tk()
        root.withdraw()
    except tk.TclError:
        pytest.skip("Tk display unavailable")
    prog = Progress(path=tmp_path / "progress.json")
    prog.data["verb_scores"] = {f"{verbs.entries()[0]['slug']}:0": 92}
    prog.save()
    tab = VerbsTab(root, _DummyCtx(prog))
    root.update_idletasks()
    return root, prog, tab


def _ev(x_root: int, y_root: int = 100):
    return SimpleNamespace(x_root=x_root, y_root=y_root)


def test_swipe_right_marks_known_advances_and_preserves_scores(tmp_path):
    root, prog, tab = _make_tab(tmp_path)
    try:
        ents = verbs.entries()
        first_slug, second_slug = ents[0]["slug"], ents[1]["slug"]
        assert tab.slug == first_slug
        assert tab._best(0) == 92

        # Short drag (< 72px) must not mark or advance
        tab._on_swipe_start(_ev(100))
        tab._on_swipe_move(_ev(140))
        tab._on_swipe_end(_ev(140))
        assert tab.slug == first_slug
        assert tab.verb_mark(first_slug) == ""

        # Swipe right (> 72px) -> known + advance to second verb
        tab._on_swipe_start(_ev(100))
        tab._on_swipe_move(_ev(100 + VERB_SWIPE_THRESHOLD + 25))
        tab._on_swipe_end(_ev(100 + VERB_SWIPE_THRESHOLD + 25))

        assert prog.data["verb_marks"][first_slug] == "known"
        assert tab.verb_mark(first_slug) == "known"
        assert tab.slug == second_slug
        # 12-tenses score is preserved
        assert prog.data["verb_scores"][f"{first_slug}:0"] == 92
    finally:
        root.destroy()


def test_swipe_left_marks_unknown_and_advances(tmp_path):
    root, prog, tab = _make_tab(tmp_path)
    try:
        ents = verbs.entries()
        first_slug, second_slug = ents[0]["slug"], ents[1]["slug"]

        tab._on_swipe_start(_ev(250))
        tab._on_swipe_move(_ev(250 - VERB_SWIPE_THRESHOLD - 25))
        tab._on_swipe_end(_ev(250 - VERB_SWIPE_THRESHOLD - 25))

        assert prog.data["verb_marks"][first_slug] == "unknown"
        assert tab.verb_mark(first_slug) == "unknown"
        assert tab.slug == second_slug
    finally:
        root.destroy()


def test_toggle_mark_buttons_and_persistence(tmp_path):
    root, prog, tab = _make_tab(tmp_path)
    try:
        slug = tab.slug
        tab.toggle_mark("known")
        assert tab.verb_mark(slug) == "known"
        assert prog.data["verb_marks"][slug] == "known"

        # Clicking again clears the mark
        tab.toggle_mark("known")
        assert tab.verb_mark(slug) == ""
        assert slug not in prog.data["verb_marks"]

        tab.toggle_mark("unknown")
        assert tab.verb_mark(slug) == "unknown"
        assert prog.data["verb_marks"][slug] == "unknown"
        assert tab._best(0) == 92
    finally:
        root.destroy()
