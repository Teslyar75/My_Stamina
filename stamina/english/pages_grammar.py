"""Вкладка «Грамматика» английского: две книги в одном каркасе.

Вкладка «Мерфи A1–B2» — красная и синяя книги (``uNNN.json``), вкладка
«Advanced Grammar in Use» — уровни C1 и C2 (``advNNN.json``, отдельный каталог).
Слева список уроков текущего уровня, справа урок: цель, правило, примеры,
частые ошибки и упражнения с проверкой. Общий ``GrammarSpread`` не знает о
книгах: эта страница только подключает нужный каталог и источники.
"""
from __future__ import annotations

import re

from stamina.english.grammar import advanced as ag
from stamina.english.grammar import lessons as gl
from stamina.grammar_ui.model import SourceTab
from stamina.grammar_ui.spread import GrammarSpread
from stamina.i18n import t as _t

from . import glossing


class EnglishGrammarCatalog:
    """Фасад двух каталогов: индекс целиком, уроки по одному, LRU в модулях."""

    show_source_tabs = True
    levels = list(gl.LEVELS)

    def __init__(self, ctx) -> None:
        self.ctx = ctx
        self._source = "murphy"
        self.levels = list(gl.LEVELS)

    @property
    def _lib(self):
        return ag if self._source == "advanced" else gl

    def paint_title_flag(self, slot) -> None:
        from stamina.grammar_ui.flags import paint_title_flag
        paint_title_flag(slot, "gb")

    def sources(self):
        return [
            SourceTab("murphy", _t("Мерфи A1–B2")),
            SourceTab("advanced", _t("Advanced Grammar in Use · по темам М. Хьюингса")),
        ]

    def select_source(self, source_id: str) -> None:
        if source_id not in ("murphy", "advanced") or source_id == self._source:
            return
        self._source = source_id
        self.levels = list(ag.LEVELS if source_id == "advanced" else gl.LEVELS)

    def current_source_id(self) -> str:
        return self._source

    def load_index(self) -> None:
        self._lib.load_index()

    def index_loaded(self) -> bool:
        return self._lib.index_loaded()

    def header_subtitle(self, level: str) -> str:
        units = self._lib.by_level(level)
        book = self._lib.book_of(units[0]["n"]) if units else {}
        title = book.get("title") or "Essential Grammar in Use"
        if self._source == "advanced":
            # В одной книге два уровня: показываем число уроков текущего, а не всей книги.
            count = len(units)
        else:
            count = int(book.get("units") or 0)
        return "{} · {}".format(title, count) if count else title

    def progress_text(self) -> str:
        done = sum(1 for u in self._lib.units()
                   if self.ctx.progress.grammar_done(u["n"]))
        return "{}: {} / {}".format(_t("ПРОЙДЕНО"), done, self._lib.total())

    def list_plan(self, level: str) -> list[tuple[str, object]]:
        plan: list[tuple[str, object]] = []
        for module in self._lib.modules():
            units = [
                u for u in self._lib.units_of_module(module["id"])
                if str(u.get("level", "")).lower() == level
            ]
            if not units:
                continue
            plan.append(("mod", module))
            for unit in units:
                uid = unit.get("id") or unit["n"]
                plan.append(("unit", {
                    "id": uid,
                    "number": "{:02d}".format(int(unit.get("unit") or uid)),
                    "title": unit.get("title", ""),
                    "level": level,
                    "module_id": module["id"],
                }))
        return plan

    def first_unit(self, level: str):
        first = self._lib.by_level(level)
        return first[0]["n"] if first else None

    def level_of(self, unit_id) -> str:
        info = self._lib.unit_info(unit_id) or {}
        return str(info.get("level") or "").lower()

    def load_lesson(self, unit_id) -> dict:
        lesson = self._lib.load_lesson(unit_id)
        vocabulary = self._extract_vocabulary(lesson)
        lesson["vocabulary"] = vocabulary
        return lesson

    def _extract_vocabulary(self, lesson: dict) -> list[dict]:
        """Слова из примеров, заданий и ловушек, если они есть в словаре."""
        vocab = getattr(self.ctx, "vocab", None)
        if not vocab or not getattr(vocab, "ready", False):
            return []

        seen = set()
        vocab_items = []

        def add_word(form: str):
            form = (form or "").strip().lower()
            if not form or form in seen:
                return
            seen.add(form)
            word = vocab.get(form)
            if word:
                translation = glossing.word(word, getattr(vocab, "lang", "en"))
                ipa = word.get("ipa", "")
                respelling = word.get("respelling", "")
                if translation:
                    pronunciation = ipa if ipa else (respelling if respelling else "—")
                    vocab_items.append({
                        "lemma": word.get("word", form),
                        "translation": translation,
                        "pronunciation": pronunciation,
                    })

        for ex in lesson.get("examples") or []:
            en_text = ex.get("en", "")
            for token in re.findall(r"[a-zA-Z']+", en_text):
                add_word(token)

        for ex in lesson.get("exercises") or []:
            q = ex.get("q", "")
            for token in re.findall(r"[a-zA-Z']+", q):
                add_word(token)
            for opt in ex.get("options") or []:
                for token in re.findall(r"[a-zA-Z']+", opt):
                    add_word(token)
            a = ex.get("a", [])
            if isinstance(a, list):
                for ans in a:
                    for token in re.findall(r"[a-zA-Z']+", str(ans)):
                        add_word(token)
            elif a:
                for token in re.findall(r"[a-zA-Z']+", str(a)):
                    add_word(token)

        for trap in lesson.get("traps") or []:
            good = trap.get("good", "")
            for token in re.findall(r"[a-zA-Z']+", good):
                add_word(token)

        return vocab_items

    def neighbours(self, unit_id):
        return self._lib.neighbours(unit_id)

    def hint_for_unit(self, unit_id) -> str:
        if self._source == "advanced":
            # Счёт внутри уровня: adv011 — урок 1 из 50 уровня C2, а не 11 из 100.
            units = self._lib.by_level(self.level_of(unit_id))
            position = next((i for i, u in enumerate(units, 1)
                             if str(u["n"]) == str(unit_id)), 0)
            if position:
                return _t("Урок {0} из {1}").format(position, len(units))
        return _t("Урок {0} из {1}").format(
            self._lib.unit_number(unit_id),
            int(self._lib.book_of(unit_id).get("units") or self._lib.total()))

    def unit_number(self, unit_id) -> int:
        try:
            return int(self._lib.unit_number(unit_id))
        except Exception:  # noqa: BLE001
            return int(unit_id)

    def is_done(self, unit_id) -> bool:
        return bool(self.ctx.progress.grammar_done(unit_id))

    def mark_complete(self, unit_id, ok: int, total: int) -> bool:
        return bool(self.ctx.progress.grammar_mark(unit_id, ok, total))

    def lesson_answers(self, ex: dict) -> list[str]:
        return list(self._lib.lesson_answers(ex))

    def gap_ok(self, value: str, ex: dict) -> bool:
        norm = self._lib.normalize
        return any(norm(value) == norm(v) for v in self._lib.lesson_answers(ex))

    def choice_index(self, ex: dict) -> int:
        return int(ex.get("a", 0) or 0)


class GrammarPage(GrammarSpread):
    """Страница грамматики английского: оболочка сразу, данные — порциями."""

    def __init__(self, master, ctx) -> None:
        super().__init__(master, EnglishGrammarCatalog(ctx), ctx)
