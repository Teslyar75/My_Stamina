"""Продвинутая грамматика английского: 100 юнитов C1 и C2 по темам Advanced Grammar in Use.

Это отдельная книга, а не продолжение нумерации Мёрфи: уроки лежат в
``lessons/advanced/advNNN.json`` и имеют строковые идентификаторы ``adv001``…
``adv100``. Уровни C1 и C2 — по пятьдесят уроков; навигация «назад/дальше» не
переходит через границу уровней. Индекс читается один раз, уроки — по одному
и кэшируются. Проверка ответов полностью повторяет мёрфиевскую
(см. ``grammar.lessons``), чтобы поведение упражнений совпадало в обеих книгах.

Формулировки правила, примеры и упражнения написаны заново; книга Хьюингса
указана как источник тем, а не как объект дословного копирования.
"""
from __future__ import annotations

import json
import re
from functools import lru_cache
from pathlib import Path
from typing import Any

from stamina.english.grammar import lessons as murphy

DIR = Path(__file__).parent / "advanced"
INDEX_PATH = DIR / "index.json"
LEVELS = ("c1", "c2")
_ID = re.compile(r"^adv\d{3}$")


def unit_id(value: Any) -> str:
    """Привести аргумент к идентификатору вида advNNN."""
    s = str(value).strip().lower()
    if not _ID.fullmatch(s):
        raise ValueError("неверный идентификатор урока: {!r}".format(value))
    return s


def lesson_path(value: Any) -> Path:
    return DIR / "{}.json".format(unit_id(value))


@lru_cache(maxsize=1)
def load_index() -> dict[str, Any]:
    """Индекс книги: модули и список юнитов. Читается один раз за запуск."""
    with open(INDEX_PATH, "r", encoding="utf-8") as f:
        return json.load(f)


def index_loaded() -> bool:
    return load_index.cache_info().currsize > 0


@lru_cache(maxsize=1)
def _lesson_filenames() -> frozenset[str]:
    try:
        return frozenset(p.name for p in DIR.iterdir() if p.suffix.lower() == ".json")
    except OSError:
        return frozenset()


def modules() -> list[dict]:
    return list(load_index().get("modules") or [])


def units() -> list[dict]:
    return list(load_index().get("units") or [])


def unit_info(value: Any) -> dict | None:
    uid = unit_id(value)
    return next((u for u in units() if str(u.get("n")) == uid), None)


def units_of_module(module_id: str) -> list[dict]:
    return [u for u in units() if u.get("module") == module_id]


def by_level(level: str) -> list[dict]:
    level = (level or "").lower()
    return [u for u in units() if (u.get("level") or "").lower() == level]


def books() -> list[dict]:
    return list(load_index().get("books") or [])


def book_of(value: Any) -> dict:
    info = unit_info(value) or {}
    bid = info.get("book") or "advanced"
    return next((b for b in books() if b.get("id") == bid), {"id": bid, "units": 0, "levels": []})


def of_book(book_id: str) -> list[dict]:
    return [u for u in units() if (u.get("book") or "advanced") == book_id]


def unit_number(value: Any) -> int:
    """Порядковый номер урока внутри своего уровня (1..50 для C1 и C2).

    Ключ `advNNN` остаётся стабильным — по нему хранится прогресс. На экране
    показываем счёт внутри уровня: после adv010 идёт урок 11, а не 21.
    """
    info = unit_info(value) or {}
    level = str(info.get("level") or "").lower()
    if level:
        ids = [str(u["n"]) for u in units()
               if str(u.get("level") or "").lower() == level]
        uid = unit_id(value)
        if uid in ids:
            return ids.index(uid) + 1
    return int(info.get("unit") or 0)


def lesson_exists(value: Any) -> bool:
    return lesson_path(value).name in _lesson_filenames()


@lru_cache(maxsize=32)
def load_lesson(value: Any) -> dict[str, Any]:
    uid = unit_id(value)
    with open(DIR / "{}.json".format(uid), "r", encoding="utf-8") as f:
        data = json.load(f)
    data["n"] = uid
    return data


def neighbours(value: Any) -> tuple[str | None, str | None]:
    """Соседние уроки того же уровня: C1 и C2 не смешиваются в навигации."""
    info = unit_info(value)
    if info is None:
        return None, None
    level = str(info.get("level") or "").lower()
    ids = [str(u["n"]) for u in units()
           if str(u.get("level") or "").lower() == level]
    try:
        i = ids.index(unit_id(value))
    except ValueError:
        return None, None
    return (ids[i - 1] if i > 0 else None, ids[i + 1] if i + 1 < len(ids) else None)


def first_unit() -> str | None:
    u = units()
    return str(u[0]["n"]) if u else None


def total() -> int:
    return len(units())


def available() -> int:
    names = _lesson_filenames()
    return sum(1 for u in units() if "{}.json".format(u["n"]) in names)


# Те же правила сравнения ответов, что и в красно-синей книге.
normalize = murphy.normalize
answer_ok = murphy.answer_ok
lesson_answers = murphy.lesson_answers
