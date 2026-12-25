"""Материал и прогресс «Пути» на десктопе. Состав уроков считает lesson_path.py (общий с вебом).

Прогресс — path.json в папке пилота: {"v": 1, "progress": {ключ карточки: запись}}. Ключи те же, что
у «Мобильного модуля», только английское слово записано именем (w:case): номера из базы сайта
подставляет сервер при обмене (backend/app/api_path.py).
"""
from __future__ import annotations

import json
import zlib
from functools import lru_cache
from pathlib import Path

from stamina import journal
from stamina.english import access, conjugation, langpack, verbs
from . import lesson_path as lp

FILE = "path.json"


# ------------------------------------------------------------------- прогресс
class Store:
    """Один на папку пилота: страница и обмен с сайтом видят одни и те же данные."""

    _all: dict[str, "Store"] = {}

    def __init__(self, folder: Path) -> None:
        self.path = Path(folder) / FILE
        self.progress: dict[str, dict] = {}
        self._stamp = None
        self.reload()

    @classmethod
    def of(cls, folder: Path) -> "Store":
        hit = cls._all.setdefault(str(Path(folder)), None) or cls(folder)
        cls._all[str(Path(folder))] = hit
        hit.reload()
        return hit

    def _file_stamp(self):
        try:
            st = self.path.stat()
            return st.st_mtime_ns, st.st_size
        except OSError:
            return None

    def reload(self) -> None:
        stamp = self._file_stamp()
        if stamp == self._stamp:
            return
        self._stamp = stamp
        try:
            data = json.loads(self.path.read_text(encoding="utf-8"))
            rows = data.get("progress") if isinstance(data, dict) else None
        except (OSError, ValueError):
            rows = None
        if isinstance(rows, dict):
            self.progress = {str(k): v for k, v in rows.items() if isinstance(v, dict)}

    def save(self) -> None:
        self.path.parent.mkdir(parents=True, exist_ok=True)
        tmp = self.path.with_suffix(".json.tmp")
        tmp.write_text(json.dumps({"v": 1, "progress": self.progress}, ensure_ascii=False), encoding="utf-8")
        tmp.replace(self.path)
        self._stamp = self._file_stamp()

    def put(self, key: str, rec: dict) -> None:
        self.progress[key] = rec
        self.save()


# ------------------------------------------------------------------- материал
_built: dict[tuple[str, str], list[dict]] = {}


@lru_cache(maxsize=1)
def _english_grammar() -> list[dict]:
    from stamina.english.grammar import advanced, lessons
    rows = []
    for u in lessons.units():
        n = int(u["n"])
        try:
            summary = lessons.load_lesson(n).get("summary") or ""
        except (OSError, ValueError):
            summary = ""
        rows.append({**u, "id": f"u{n:03d}", "n": n, "source": "murphy", "summary": summary})
    return rows + [{**u, "id": str(u.get("id") or u["n"]), "source": "advanced"} for u in advanced.units()]


def _english_words(level: str) -> list[dict]:
    """Все слова набора, и без примеров тоже: иначе уроки разошлись бы с сайтом и модулем
    (backend/app/english_packs.py, cefr_words)."""
    from stamina.english import cefr
    out = []
    for raw in cefr.entries(level):
        word = str(raw.get("word") or "").strip()
        if word:
            sents = [{"en": x["en"], "ru": x.get("ru") or ""} for x in raw.get("sentences") or [] if x.get("en")]
            out.append(lp.word_item("en", {
                **raw, "word": word, "slug": str(raw.get("slug") or word.lower()),
                "freq_rank": int(raw.get("rank") or 0), "sentences": sents[:5]}))
    return out


def _plugin_grammar(plugin) -> list[dict]:
    try:
        rows = plugin.get_grammar_engine().lessons(None)
    except Exception:  # noqa: BLE001 — у языка нет курса грамматики: уроки остаются со словами
        return []
    return [{"id": x.get("id", ""), "n": int(x.get("order") or i), "level": x.get("level", ""),
             "module": x.get("subtitle") or ", ".join(x.get("topics") or []), "title": x.get("title", ""),
             "summary": x.get("subtitle", "")} for i, x in enumerate(rows, 1)]


def lessons_of(pack, level: str) -> list[dict]:
    hit = _built.get((pack.code, level))
    if hit is not None:
        return hit
    if pack.is_english:
        from stamina.english.pages_phrasal import DATA_PATH as PHRASAL
        from stamina.english.word_formation import WordFormationDB
        phrasal = json.loads(Path(PHRASAL).read_text(encoding="utf-8")).get("verbs") or []
        out = lp.build_level("en", level, _english_words(level), _english_grammar(),
                             verbs.all_pack_verbs(), phrasal, WordFormationDB().all_entries())
    else:
        words = [lp.word_item(pack.code, w, zlib.crc32(w["slug"].encode("utf-8")) & 0x7FFFFFFF)
                 for w in pack.cefr.prepared_view(level) if w.get("sentences")]
        out = lp.build_level(pack.code, level, words, _plugin_grammar(pack.plugin))
    if out:
        _built[(pack.code, level)] = out
    return out


def _spoken_verbs(data: dict) -> set[str]:
    return {k.split(":", 1)[0] for k, v in (data.get("verb_scores") or {}).items() if lp.num(v) >= lp.PASS_SCORE}


# ------------------------------------------------------------ вкладка «Глаголы»
@lru_cache(maxsize=1)
def _verb_rows() -> list[dict]:
    return lp.verb_rows(verbs.all_pack_verbs())


class VerbDeck:
    """Все глаголы паков с разделами «Знаю» / «Не знаю». Прогресс времён — тот же, что в «Пути»."""

    def __init__(self, progress) -> None:
        self.progress = progress
        self.store = Store.of(Path(progress.path).parent)

    def rec(self, lemma: str) -> dict | None:
        return self.store.progress.get(f"v:{lemma}")

    def view(self, **filters) -> dict:
        """filters: view, kind, status, level, q — см. lesson_path.verb_deck."""
        self.store.reload()
        spoken = _spoken_verbs(self.progress.data)
        now = lp.now_ms()

        def info(it: dict) -> dict:
            lemma = it["source_id"]
            return lp.item_status(it, self.rec(lemma), lemma in spoken, self.progress.verb_mark(lemma), now)

        return lp.verb_deck(_verb_rows(), info, lambda it: self.progress.verb_mark(it["source_id"]),
                            lambda it: self.progress.verb_returned_at(it["source_id"]), **filters)

    def item(self, lemma: str) -> dict:
        """Карточка глагола со статусом (info) и статусами 12 времён (steps)."""
        it, rec = lp.verb_item(verbs.pack_verb(lemma) or {"lemma": lemma}), self.rec(lemma)
        it["info"] = lp.item_status(it, rec, lemma in _spoken_verbs(self.progress.data), self.progress.verb_mark(lemma))
        it["steps"] = [lp.example_status(rec, i) for i in range(lp.TENSES)]
        return it

    def sort(self, lemma: str, mark: str) -> None:
        self.store.put(f"v:{lemma}", lp.sort_verb(self.rec(lemma), mark))
        self.progress.set_verb_mark(lemma, mark)

    def record(self, lemma: str, step: int, *, score: int | None = None, mark: str = "") -> None:
        """Время глагола (−1 — сам глагол): оценка речи или отметка known / review."""
        rec = self.rec(lemma)
        if score is None:
            rec = lp.set_manual(rec, step, mark)
        elif step < 0:
            rec = lp.record_word(rec, score)
        else:
            rec = lp.set_manual(lp.record_example(rec, step, score), step, "")   # свежая оценка важнее отметки
        self.store.put(f"v:{lemma}", rec)
        if score is not None:
            journal.add(self.store.path.parent, "verbs", lang="en", ref=f"v:{lemma}:{step}" if step >= 0 else f"v:{lemma}",
                        ok=score >= lp.PASS_SCORE, score=score)


# ---------------------------------------------------------------------- «Путь»
class PathCourse:
    """Уроки одного языка вместе с прогрессом пилота."""

    def __init__(self, pack, progress) -> None:
        self.pack, self.progress = pack, progress
        self.store = Store.of(Path(progress.path).parent)
        self.levels = list(pack.cefr.available())

    # -- доступ -----------------------------------------------------------------
    def locked(self, level: str) -> tuple[str, int, int] | None:
        """None — открыт; иначе (какой уровень пройти, сколько %, сколько сейчас). Как в «Наборах»."""
        if not self.pack.is_english:
            return None
        args = (self.progress, level, self.levels, self.pack.cefr.slugs,
                lambda s: access._word_done(self.progress, s))
        return None if access.level_open(*args) else access.level_need(*args)

    # -- статусы ----------------------------------------------------------------
    def view(self, level: str) -> lp.View:
        self.store.reload()
        data = self.progress.data
        known = {"phrasal": set(data.get("phrasal_known") or ()), "formation": set(data.get("wf_known") or ()),
                 "verb": _spoken_verbs(data)}
        marks = data.get("verb_marks") or {}

        def is_known(it: dict) -> bool:
            if it["kind"] == "word":
                return self.progress.is_known(it["slug"])
            if it["kind"] == "grammar":
                sid = it["source_id"]
                if self.pack.is_english and it["source"] == "murphy":
                    sid = int(sid[1:])
                return bool(self.progress.grammar_done(sid))
            return it["source_id"] in known[it["kind"]]

        return lp.View(lessons_of(self.pack, level), lambda it: self.store.progress.get(it["key"]), is_known,
                       lambda it: marks.get(it["source_id"], ""))

    def record(self, it: dict, *, step: int | None = None, score: int | None = None, mark: str = "") -> None:
        """Оценка речи (score) или отметка (mark: known | review) карточки или её шага."""
        rec = self.store.progress.get(it["key"])
        if score is not None:
            rec = lp.record_word(rec, score) if step is None else lp.record_example(rec, step, score)
        elif step is not None:
            rec = lp.set_manual(rec, step, mark)
        else:
            rec = lp.set_known(rec, mark == "known")
        self.store.put(it["key"], rec)
        if score is not None:
            journal.add(self.store.path.parent, "path", lang=self.pack.code, ref=it["key"], ok=score >= lp.PASS_SCORE,
                        score=score)
        if it["kind"] == "verb":
            self._share_verb(it["source_id"], step, score, mark)

    def _share_verb(self, lemma: str, step: int | None, score: int | None, mark: str) -> None:
        """Те же оценки и отметки видны на вкладке «Глаголы»."""
        data = self.progress.data
        if score is not None and step is not None and step < len(conjugation.TENSE_KEYS):
            best = data.setdefault("verb_scores", {})
            key = f"{lemma}:{conjugation.TENSE_KEYS[step]}"
            best[key] = max(int(best.get(key) or 0), int(score))
        elif mark and step is None:
            self.progress.set_verb_mark(lemma, "known" if mark == "known" else "unknown")
            return
        else:
            return
        self.progress.save()

    # -- карточка ---------------------------------------------------------------
    def card(self, it: dict) -> dict:
        """{steps: [{en, ru, info, tense?, forms?}], theory: [{h, p, formula}], forms: [...]}."""
        out: dict = {"steps": [], "theory": [], "forms": [], "say": it.get("say") or it["label"]}
        if it["kind"] == "verb":
            v = verbs.pack_verb(it["source_id"]) or {"lemma": it["source_id"]}
            v2, v3 = it["v2"] or None, it["v3"] or None
            tables = {m: conjugation.table(it["source_id"], mode=m, v2=v2, v3=v3) for m in conjugation.MODES}
            for key, en, ru, _hint in verbs.TENSES:
                ex = verbs.example_for(v, key) or {}
                forms = [(m, " · ".join(dict.fromkeys((tables[m].get(key) or {}).values()))) for m in tables]
                out["steps"].append({"tense": en, "tense_ru": ru, "forms": forms, "ru": ex.get("ru") or "",
                                     "en": ex.get("en") or forms[0][1].split(" · ")[0]})
            out["forms"] = [x for x in (it["label"], it["v2"], it["v3"], v.get("ing")) if x]
        elif it["kind"] == "grammar":
            data = self._lesson(it)
            out["steps"] = [{"en": x["en"], "ru": x.get("ru") or ""} for x in data.get("examples") or [] if x.get("en")]
            out["theory"] = [{k: x.get(k) or "" for k in ("h", "p", "formula")} for x in data.get("theory") or []
                             if isinstance(x, dict) and (x.get("p") or x.get("formula"))][:4]
        else:
            out["steps"] = [dict(x) for x in it["examples"]]
        rec = self.store.progress.get(it["key"])
        for i, step in enumerate(out["steps"]):
            step["info"] = lp.example_status(rec, i)
        return out

    def _lesson(self, it: dict) -> dict:
        from stamina.english.grammar import advanced, lessons
        try:
            if not self.pack.is_english:
                return self._plugin_lesson(it["source_id"])
            if it["source"] == "murphy":
                return lessons.load_lesson(int(it["source_id"][1:]))
            return advanced.load_lesson(it["source_id"])
        except (OSError, ValueError):
            return {}

    def _plugin_lesson(self, lesson_id: str) -> dict:
        """Урок языка в той же форме, что у английского (блоки text / rule / example)."""
        blocks = (self.pack.plugin.get_grammar_engine().lesson(lesson_id) or {}).get("theory") or []
        return {"theory": [{"h": b.get("title") if b.get("kind") == "rule" else "", "p": b.get("text")}
                           for b in blocks if b.get("kind") in ("text", "rule")],
                "examples": [{"en": b.get("de") or b.get("text") or "", "ru": b.get("ru") or b.get("translation") or ""}
                             for b in blocks if b.get("kind") == "example"]}


def current_lesson(pack, progress) -> tuple[str, dict] | None:
    """(уровень, урок), на котором пилот стоит в «Пути»; ещё не заходил — первый непройденный."""
    c = PathCourse(pack, progress)
    if not c.levels:
        return None
    place = progress.data.get("path_place")
    place = place if isinstance(place, dict) else {}
    level, n = place.get("level"), int(lp.num(place.get("n")))
    if level not in c.levels or c.locked(level) is not None:
        level, n = c.levels[0], 0
    lessons = lessons_of(pack, level)
    if not lessons:
        return None
    if not 1 <= n <= len(lessons):
        n = max(0, c.view(level).level()["next"]) + 1
    return level, lessons[n - 1]


def course(ctx) -> PathCourse:
    return PathCourse(langpack.of(ctx), ctx.progress)
