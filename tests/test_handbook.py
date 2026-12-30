"""Справочник по курсам: статьи, данные для телефона, модуль в «Отдыхе»."""
from __future__ import annotations

import re

import pytest

from stamina import i18n, nav
from stamina.lounge.courses import loader
from stamina.mobile_module import panel, phone
from tests.test_reskin import app, pump  # noqa: F401 — фикстура
from tools import build_handbook


@pytest.fixture(scope="module")
def book():
    return build_handbook.build()


def test_every_course_has_articles_and_terms(book):
    courses = [c for g in book["groups"] for c in g["courses"]]
    assert {c["id"] for c in courses} == set(loader.COURSE_IDS)
    for c in courses:
        assert set(c["title"]) == set(i18n.LANGS)
        assert len(c["extra"]) >= 4 and c["extra"][-1]["title"] == "Шпаргалка" and len(c["terms"]) >= 10, c["id"]
        for a in (*c["lessons"], *c["extra"]):
            assert len(a["text"]) > 250 and a["text"].count("\n```") % 2 == (1 if a["text"].startswith("```") else 0), (c["id"], a["id"])


def test_phone_gets_theory_only(book):
    for c in (c for g in book["groups"] for c in g["courses"]):
        assert not {"exam", "final"} & {a["id"] for a in c["lessons"]}
        for a in (*c["lessons"], *c["extra"]):
            assert not re.search(r"%%|учебн\w* (сеть|сети|база|движ|сервер)|тренажёр", a["text"], re.I), (c["id"], a["id"])


def test_every_exception_still_matches_a_lesson():
    """Урок переписали — правило про упражнения надо обновить, иначе лишнее попадёт на телефон."""
    text = "\n".join(les["theory"] for c in loader.COURSE_IDS for les in loader.lessons(c))
    assert all(old in text for old, _new in build_handbook.SWAPS)
    assert all(h in text for h in build_handbook.PRACTICE_HEADS)


def test_bundle_has_the_same_articles(book):
    """В программе лежит сборка с этими же статьями: правил курс — пересобери модуль."""
    js = next(panel.MODULES["courses"].folder.rglob("index-*.js")).read_text(encoding="utf-8")
    assert book["version"] in js, "tools/build_handbook.py, затем build-modules.sh в My_Lab_Star_GO"


def test_buttons_live_in_courses_only(app, monkeypatch):  # noqa: F811
    from stamina.languages import screen as lang_screen
    app.show_zone("lounge")
    pump(app)
    scr, asked = app.screens["lounge"], []
    monkeypatch.setattr(phone, "open_dialog", lambda _app, i: asked.append(i))
    monkeypatch.setattr(lang_screen, "open_mobile_module", lambda _app, i: asked.append("open " + i))
    for part in nav.LOUNGE_PART_IDS:
        scr.show_part(part)
        pump(app)
        assert bool(scr.handbook_bar.winfo_ismapped()) == (part == "courses")
    scr.module_btns["courses"].invoke()
    scr.module_btns["phone"].invoke()
    assert asked == ["open courses", "courses"] and not app.test_errors
