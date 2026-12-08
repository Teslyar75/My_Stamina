"""Базовые уроки VIM вынесены в модуль данных: тренер и сид видят одно и то же."""

from __future__ import annotations


def test_base_lessons_are_importable_without_tkinter():
    from stamina.lounge.vim_course_base import BASE_LESSONS

    assert len(BASE_LESSONS) == 24
    assert BASE_LESSONS[0]["id"] == "motion_basic"
    assert all(lesson.get("id") and lesson.get("grid") for lesson in BASE_LESSONS)


def test_trainer_and_seed_see_same_lessons():
    from stamina.lounge import vim_trainer
    from stamina.lounge.vim_course import COURSE_LESSONS
    from stamina.lounge.vim_course_base import BASE_LESSONS

    assert vim_trainer.LESSONS == BASE_LESSONS + COURSE_LESSONS
    assert len(vim_trainer.LESSONS) == 55
    assert len({lesson["id"] for lesson in vim_trainer.LESSONS}) == 55
