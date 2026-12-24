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


def test_sounds_meaning_and_shadowing(scr):  # noqa: F811
    app, s = scr
    said = []
    s.say = lambda text, slow=False, btn=None, voice="": said.append((text, voice))
    s.show("drills")
    page = s.pages["drills"]
    page.set_level("A1")
    space = SimpleNamespace(keysym="space", char=" ")

    page.start(drills.SOUNDS)
    _pump(app, 0.1)
    assert said[-1][0] == page.card["text"] and said[-1][1].startswith("en-"), "слово звучит сразу, диктор — из набора"
    page.on_key(space)
    assert said[-1] == said[-2]
    n, card = len(page.queue), page.card
    page.on_key(SimpleNamespace(keysym="1", char=str(2 - card["right"])))
    assert page.answered and page.queue[-1] is card and len(page.queue) == n + 1

    page.start(drills.MEANING)
    page.on_key(SimpleNamespace(keysym="1", char=str(page.card["right"] + 1)))
    assert page.results == [(page.card["key"], True)]

    page.start(drills.SHADOW)
    page.spoken([], None)
    assert not page.answered, "тишина попыткой не считается"
    page.spoken([page.card["text"].lower()], None)
    assert page.results[-1][1] is True
    page.next()
    page.spoken(None, 40)
    assert page.results[-1][1] is False
    page.home()
