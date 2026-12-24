"""Тренажёры языка на десктопе: слова берёт из «Пути», задания и проверку — из drills.py (общий с вебом).

Прогресс лежит в том же path.json пилота, поэтому обмен с сайтом и вебом уже работает.
"""
from __future__ import annotations

from stamina import journal

from . import drills, path_data


class DrillCourse:
    def __init__(self, course) -> None:
        self.course = course
        self.lang = course.pack.code
        self.names = drills.names(self.lang)
        self.levels = course.levels
        self._cards: dict[tuple, list[dict]] = {}

    def words(self, level: str, lesson: int = 0) -> list[dict]:
        return drills.words_of(path_data.lessons_of(self.course.pack, level), lesson)

    def cards(self, level: str, name: str, lesson: int = 0) -> list[dict]:
        """Все задания уровня или одного урока."""
        key = (level, name, lesson)
        if key not in self._cards:
            if len(self._cards) > 8:
                self._cards.clear()
            self._cards[key] = drills.pick(self.lang, level, name, self.words(level, lesson))
        return self._cards[key]

    def _recs(self) -> dict[str, dict]:
        self.course.store.reload()
        return self.course.store.progress

    def session(self, level: str, name: str, lesson: int = 0) -> list[dict]:
        return drills.session(self.cards(level, name, lesson), self._recs(), name)

    def stats(self, level: str, name: str, lesson: int = 0) -> dict:
        return drills.stats(self.cards(level, name, lesson), self._recs())

    def _save(self, name: str, card: dict, score: int) -> None:
        store = self.course.store
        store.put(card["key"], drills.record(self._recs().get(card["key"]), name, score))
        journal.add(store.path.parent, name, lang=self.lang, ref=card["key"], ok=score >= drills.PASS, score=score)

    def check(self, level: str, card: dict, mode: str, typed) -> dict:
        """Ответ диктанта: typed — строка (целиком) или список слов (пропуски). Слова с ошибками — в «Проверку»."""
        got = drills.check(card["text"], typed) if mode == "full" else drills.check_gaps(card, typed)
        got["missed"] = drills.missed_slugs(card, got["words"], self.words(level))
        self._save(drills.DICTATION, card, got["score"])
        for slug in got["missed"]:
            self.course.progress.grade(slug, 1)
        return got

    def answer(self, card: dict, option: str) -> dict:
        got = drills.answer(self.lang, card, option)
        self._save(drills.GENDER, card, 100 if got["ok"] else 0)
        return got
