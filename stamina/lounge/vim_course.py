"""Структура полного курса VIM без tkinter.

COURSE_MODULES — 11 модулей из docs/vim_course_outline.md с сквозными
номерами уроков (1-based). COURSE_LESSONS — все уроки курса кроме
базовых 24 (LESSONS_A + LESSONS_B). module_of(lesson_number) возвращает
словарь модуля для сквозного номера урока или None.
"""
from __future__ import annotations

from stamina.i18n import t as _t

from .vim_course_a import LESSONS_A
from .vim_course_b import LESSONS_B
from .vim_course_c import LESSONS_C

COURSE_MODULES = [
    {"id": "survival", "title": _t("Модуль 1: Выживание"), "first": 1, "last": 6},
    {"id": "editing", "title": _t("Модуль 2: Базовое редактирование"), "first": 7, "last": 12},
    {"id": "motion_confident", "title": _t("Модуль 3: Уверенное движение"), "first": 13, "last": 18},
    {"id": "master_tools", "title": _t("Модуль 4: Инструменты мастера"), "first": 19, "last": 24},
    {"id": "fast_motion", "title": _t("Модуль 5: Быстрое движение"), "first": 25, "last": 30},
    {"id": "edit_language", "title": _t("Модуль 6: Редактирование как язык"), "first": 31, "last": 38},
    {"id": "visual_modes", "title": _t("Модуль 7: Визуальные режимы"), "first": 39, "last": 42},
    {"id": "search_replace", "title": _t("Модуль 8: Поиск и замена"), "first": 43, "last": 47},
    {"id": "automation", "title": _t("Модуль 9: Автоматизация"), "first": 48, "last": 51},
    {"id": "practice_exam", "title": _t("Модуль 10: Практикум и экзамен"), "first": 52, "last": 55},
    {"id": "daily", "title": _t("Модуль 11: Каждый день"), "first": 56, "last": 60},
]

COURSE_LESSONS = LESSONS_A + LESSONS_B + LESSONS_C


def module_of(lesson_number: int) -> dict | None:
    """Модуль, содержащий урок с данным сквозным номером (1-based).

    Возвращает None для уроков вне модулей (например, Экзамен).
    """
    for module in COURSE_MODULES:
        if module["first"] <= lesson_number <= module["last"]:
            return module
    return None
