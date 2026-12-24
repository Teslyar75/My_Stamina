"""Вкладка «Тренажёры»: заход из урока «Пути», клавиши, возврат ошибки в конец списка."""
from __future__ import annotations

from types import SimpleNamespace

from tests.test_lang_nav_groups import _pump, scr  # noqa: F401 — готовый отсек английского

from stamina.languages import drills


def test_dictation_from_a_lesson_to_the_end(scr):  # noqa: F811
    app, s = scr
    s.open_drill(drills.DICTATION, "A1", 1)
    _pump(app, 0.3)
    page = s.pages["drills"]
    assert s.current == "drills" and page.lesson == 1 and page.name == drills.DICTATION
    page.queue = page.queue[:2]
    enter = SimpleNamespace(keysym="Return", char="")
    assert page.on_key(enter) is None, "до ответа Enter ничего не листает"
    page.fields[0].insert(0, page.card["text"])
    page.check()
    assert page.answered and page.on_key(enter) == "break" and page.at == 1
    page.check()
    assert page.results[-1][1] is False
    page.on_key(enter)
    assert page.at == 2 and not page.answered
    assert s.handle_back() and page.name == "" and s.current == "drills"
