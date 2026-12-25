# -*- coding: utf-8 -*-
"""Вкладка «Уроки»: разбивка та же, что в «Мобильном модуле» (LearnMenu)."""
from __future__ import annotations

import tkinter as tk

import pytest


def test_lessons_english_has_mobile_order_and_path():
    from stamina.english.pages_lessons import sections_for, visible_lessons

    rows = visible_lessons(sections_for("en"))
    assert [r["id"] for r in rows] == [
        "search", "warehouse", "books", "grammar", "verbs",
        "phrasal", "word_formation", "cefr", "frequency", "path",
    ]
    assert [r["icon"] for r in rows] == ["🔍", "🗄️", "📖", "✍️", "🔧", "🔗", "🧩", "🎓", "🔤", "📍"]
    assert [r["title"] for r in rows] == [
        "Найти слово", "Склад слов", "Книги", "Грамматика", "Склонение глаголов",
        "Фразовые глаголы", "Словообразование", "Наборы слов A1 — C2", "Другие наборы слов", "Путь",
    ]
    assert rows[0]["hint"].startswith("Карточка слова")
    assert rows[5]["hint"].startswith("20 базовых глаголов")


@pytest.mark.parametrize("code", ["de", "es", "fr", "it"])
def test_lessons_plugin_filters_and_uses_plugin_hints(code):
    from stamina.english.pages_lessons import sections_for, visible_lessons

    rows = visible_lessons(sections_for(code), plugin=True)
    assert [r["id"] for r in rows] == ["search", "grammar", "cefr", "frequency", "path"]
    hints = {r["id"]: r["hint"] for r in rows}
    assert "плагина" in hints["cefr"]
    assert "плагина" in hints["frequency"]


def test_lessons_filters_edge_cases():
    from stamina.english.pages_lessons import visible_lessons

    assert len(visible_lessons(None)) == 10
    assert [r["id"] for r in visible_lessons(["words"])] == ["search", "path"]
    assert [r["id"] for r in visible_lessons(["verbs"])] == ["verbs", "phrasal", "word_formation"]
    assert visible_lessons([]) == []


def test_lessons_help_entry_registered():
    from stamina import page_help

    assert "english.lessons" in page_help.PAGES


def test_open_lesson_routes_to_standard_tabs():
    from stamina.english.screen import EnglishScreen

    calls: list[tuple] = []

    class FakeHub:
        def show_tab(self, tab):
            calls.append(("tab", tab))

    class FakeScreen:
        open_lesson = EnglishScreen.open_lesson

        def __init__(self):
            self.pages = {"sets": FakeHub()}

        def show(self, name):
            calls.append(("show", name))

        def open_scanner(self, *args):
            calls.append(("scanner", args))

    scr = FakeScreen()
    expected = {
        "search": ("scanner", ()),
        "warehouse": ("show", "warehouse"),
        "books": ("show", "book"),
        "grammar": ("show", "grammar"),
        "phrasal": ("show", "phrasal"),
        "word_formation": ("show", "word_formation"),
        "path": ("show", "path"),
    }
    for target, want in expected.items():
        calls.clear()
        scr.open_lesson(target)
        assert calls == [want], target
    for target, tab in (("verbs", "verbs"), ("cefr", "cefr"), ("frequency", "std")):
        calls.clear()
        scr.open_lesson(target)
        assert calls == [("show", "sets"), ("tab", tab)], target


def test_lessons_page_builds_cards_and_activates():
    from stamina.english.pages_lessons import LessonsPage

    try:
        root = tk.Tk()
    except tk.TclError:
        pytest.skip("нет дисплея")
    try:
        root.withdraw()

        class Ctx:
            lang = None

            def __init__(self):
                self.opened: list[str] = []

            def open_lesson(self, target: str) -> None:
                self.opened.append(target)

        ctx = Ctx()
        page = LessonsPage(root, ctx)
        root.update_idletasks()
        assert page.card_ids() == [
            "search", "warehouse", "books", "grammar", "verbs",
            "phrasal", "word_formation", "cefr", "frequency", "path",
        ]
        page.activate("grammar")
        assert ctx.opened == ["grammar"]
    finally:
        root.destroy()
