"""Достижения: общий каталог и правила. Файл побайтно одинаков на десктопе и на сервере
(backend/app/achievements.py), поэтому набор и условия везде одни.

Ключ достижения — «cpm_200», а у языковых — «de:known_100»: сто слов по-немецки и сто по-французски
получают отдельно. Полученное не отбирают: сюда передают только то, что ещё не получено.

Откуда берётся решение:
* `Tally` — счётчики по журналу занятий (серии дней, ответы подряд, диктанты). Журнал читают один раз,
  счётчики хранят;
* `check` — готовые факты (скорость, слова, опыт): число или ряд «день, значение», из ряда видна дата.
"""
from __future__ import annotations

from datetime import date
from typing import Any, Iterable

LANGS = ("en", "de", "fr", "es", "it")
LEVELS = ("A1", "A2", "B1", "B2", "C1", "C2")
RANKS = ((100, "Пилот-стажёр"), (300, "Мичман"), (700, "Лейтенант"), (1500, "Капитан-лейтенант"),
         (3000, "Капитан"), (6000, "Коммодор"), (12000, "Адмирал флота"))
GROUPS = ("typing", "reading", "days", "rank", "lang")
#: Меньше знаков — не заход, а проба.
MIN_CHARS = 30
#: Перерыв, после которого возвращение отмечают, дней.
BREAK = 7

#: Название и условие. {0} — `arg`, {1} — `need`.
TEXT = {
    "mission": ("Первая миссия", "пройдена первая миссия печати"),
    "mission_stars": ("Миссии на ★★★", "пять миссий печати на три звезды"),
    "missions_all": ("Все миссии пройдены", "пройдены 20 миссий печати"),
    "book": ("Свой текст {0} %", "набрано {0} % своего текста"),
    "cpm": ("Печать {0} зн/мин", "заход со скоростью от {0} знаков в минуту"),
    "clean": ("Быстро и чисто: {0}", "от {0} знаков в минуту с точностью не ниже 97 %"),
    "acc": ("Точность {0} %", "заход с точностью не ниже {0} %"),
    "typing_days": ("Неделя за клавиатурой", "печать 7 дней подряд"),
    "read": ("Чтение {0} сл/мин", "{0} слов в минуту с пониманием"),
    "schulte": ("Шульте 5×5", "таблица 5×5 быстрее чем за 35 секунд"),
    "days": ("Серия дней: {0}", "занятия без пропусков, дней подряд: {0}"),
    "comeback": ("Снова в строю", "занятие после перерыва в неделю и больше"),
    "rank": ("Звание «{0}»", "набрано {1} XP"),
    "first_step": ("Первый шаг", "первое занятие этим языком"),
    "known": ("Словарный запас: {0}", "слов «знаю» или выучено: {0}"),
    "set_1000": ("Фундамент", "все слова набора top-1000 «знаю» или выучены"),
    "streak": ("Серия языка: {0}", "этот язык без пропусков, дней подряд: {0}"),
    "perfect": ("Без ошибок", "10 верных ответов подряд"),
    "speaker": ("Голос", "50 ответов голосом с оценкой от 85"),
    "reviewer": ("Без долгов", "повторение слов 7 дней подряд"),
    "dictation": ("Чистый диктант", "7 диктантов без единой ошибки"),
    "gender": ("Безошибочный род", "100 верных ответов подряд в «Роде и артикле»"),
    "hard_word": ("Трудное слово побеждено", "три ошибки в слове, потом три верных ответа подряд"),
    "level": ("Уровень {0} пройден", "изучены все уроки «Пути» уровня {0}"),
}


def _rule(rid: str, group: str, metric: str, need: float, text: str = "", arg: Any = None) -> dict:
    return {"id": rid, "group": group, "metric": metric, "need": need, "text": text or metric,
            "arg": need if arg is None else arg}


GENERAL = (
    _rule("mission_first", "typing", "missions", 1, "mission"),
    _rule("missions_3star", "typing", "missions_3star", 5, "mission_stars"),
    _rule("missions_20", "typing", "missions", 20, "missions_all"),
    *(_rule(f"book_{n}", "typing", "book", n) for n in (25, 50, 100)),
    *(_rule(f"cpm_{n}", "typing", "cpm", n) for n in (200, 300)),
    *(_rule(f"clean_{n}", "typing", "clean", n) for n in (200, 300)),
    _rule("acc_98", "typing", "acc", 98),
    _rule("typing_7", "typing", "typing_days", 7),
    _rule("read_500", "reading", "read", 500),
    _rule("schulte_35", "reading", "schulte", 35),
    *(_rule(f"days_{n}", "days", "days", n) for n in (7, 30)),
    _rule("comeback", "days", "comeback", 1),
    *(_rule(f"rank_{xp}", "rank", "xp", xp, "rank", name) for xp, name in RANKS),
)
#: Номера прежних знаков английского и других языков те же: полученное переносится само.
LANGUAGE = (
    _rule("first_step", "lang", "answers", 1, "first_step"),
    *(_rule(f"known_{n}", "lang", "known", n) for n in (10, 100, 500, 1000)),
    _rule("set_1000", "lang", "set_1000", 1),
    *(_rule(f"streak_{n}", "lang", "streak", n) for n in (3, 7, 30)),
    _rule("perfect_session", "lang", "perfect", 10),
    _rule("speaker", "lang", "speaker", 50),
    _rule("reviewer", "lang", "reviewer", 7),
    _rule("dictation_7", "lang", "dictation", 7),
    _rule("gender_100", "lang", "gender", 100),
    _rule("hard_word", "lang", "hard_word", 1),
    *(_rule(f"level_{x.lower()}", "lang", f"level_{x}", 1, "level", x) for x in LEVELS),
)
_BY_ID = {r["id"]: r for r in GENERAL}
_BY_LANG_ID = {r["id"]: r for r in LANGUAGE}


def _fits(rule: dict, lang: str) -> bool:
    return not (rule["metric"] == "gender" and lang == "en")        # в английском рода нет


def rule_of(key: str) -> dict | None:
    """Правило по ключу; None — такого достижения нет."""
    lang, _, rid = key.rpartition(":")
    if not lang:
        return _BY_ID.get(rid)
    rule = _BY_LANG_ID.get(rid)
    return rule if rule and lang in LANGS and _fits(rule, lang) else None


def rules(langs: Iterable[str]) -> Iterable[tuple[str, str, dict]]:
    """(ключ, язык, правило) — общие, затем по каждому языку."""
    for r in GENERAL:
        yield r["id"], "", r
    for lang in LANGS:
        if lang in langs:
            for r in LANGUAGE:
                if _fits(r, lang):
                    yield f"{lang}:{r['id']}", lang, r


def meets(rule: dict, value: float) -> bool:
    return 0 < value < rule["need"] if rule["metric"] == "schulte" else value >= rule["need"]


def _number(x: Any) -> int:
    try:
        return date.fromisoformat(str(x)).toordinal()
    except ValueError:
        return 0


def check(facts: dict[str, Any], have: Iterable[str], langs: Iterable[str]) -> dict[str, dict]:
    """Что получено по фактам и ещё не записано: {ключ: {"day", "value"}}. Пустой день — дата неизвестна.

    Факт — число или ряд [(день, значение)]. Факт языка лежит под именем «de:known».
    """
    out, have = {}, set(have)
    for key, lang, rule in rules(langs):
        fact = facts.get(f"{lang}:{rule['metric']}" if lang else rule["metric"])
        if key in have or fact is None:
            continue
        rows = fact if isinstance(fact, (list, tuple)) else [("", fact)]
        good = [(str(d or ""), v) for d, v in rows if v is not None and meets(rule, v)]
        if good:
            day, value = min(good, key=lambda x: x[0])
            out[key] = {"day": day, "value": round(value)}
    return out


def counted(days: Iterable[str]) -> list[tuple[str, int]]:
    """Ряд «день — сколько уже набралось» по дням отдельных вещей; пустой день — раньше всех."""
    return [(d, n) for n, d in enumerate(sorted(str(x or "")[:10] for x in days), 1)]


class Tally:
    """Счётчики по журналу занятий. `data` — обычный словарь, его хранит вызывающий."""

    SETS = {"days": ("days", (7, 30), "days_{0}"), "typing": ("typing_days", (7,), "typing_{0}"),
            "lang": ("streak", (3, 7, 30), "streak_{0}"), "review": ("reviewer", (7,), "reviewer")}

    def __init__(self, data: dict | None = None) -> None:
        self.data = data if isinstance(data, dict) else {}
        for k in ("sets", "runs", "best", "hard", "clean"):
            if not isinstance(self.data.get(k), dict):
                self.data[k] = {}

    @property
    def langs(self) -> set[str]:
        return {name[5:] for name in self.data["sets"] if name.startswith("lang:")}

    def feed(self, row: dict, have: Iterable[str] = ()) -> dict[str, dict]:
        """Одно занятие журнала → полученное этим занятием. `have` — уже записанное."""
        self._have, self._new, self._day = have, {}, str(row.get("day") or "")[:10]
        n = _number(self._day)
        lang, section, ok = str(row.get("lang") or ""), str(row.get("section") or ""), row.get("ok")
        if not n:
            return {}
        self._add_day("days", "", "days", n)
        if section == "typing":
            self._add_day("typing", "", "typing", n)
            return self._new                         # язык раскладки — не занятие языком
        if lang not in LANGS:
            return self._new
        self._add_day(f"lang:{lang}", lang, "lang", n)
        self._got(lang, "first_step", 1)
        if section == "review":
            self._add_day(f"review:{lang}", lang, "review", n)
        score, ref = row.get("score"), str(row.get("ref") or "")
        if section == "speaking" and (score or 0) >= 85:
            self._count(lang, "speaker", "speaker", 50)
        if section == "dictation" and score == 100 and f"{lang}:dictation_7" not in have:
            refs = self.data["clean"].setdefault(lang, [])
            if ref not in refs:
                refs.append(ref)
                self._reach(lang, "dictation", "dictation_7", len(refs), 7)
        if ok is None:
            return self._new
        self._row(lang, "perfect", "perfect_session", ok, 10)
        if section == "gender":
            self._row(lang, "gender", "gender_100", ok, 100)
        if ref:
            self._hard(lang, ref, ok)
        return self._new

    # ------------------------------------------------------------------ внутреннее
    def _got(self, lang: str, rid: str, value: int) -> None:
        key = f"{lang}:{rid}" if lang else rid
        if key not in self._have and key not in self._new and rule_of(key):
            self._new[key] = {"day": self._day, "value": value}

    def _reach(self, lang: str, metric: str, rid: str, value: int, need: int) -> None:
        name = f"{lang}:{metric}" if lang else metric
        self.data["best"][name] = max(value, int(self.data["best"].get(name) or 0))
        if value >= need:
            self._got(lang, rid, value)

    def _count(self, lang: str, metric: str, rid: str, need: int) -> None:
        self._reach(lang, metric, rid, int(self.data["best"].get(f"{lang}:{metric}") or 0) + 1, need)

    def _row(self, lang: str, metric: str, rid: str, ok: bool, need: int) -> None:
        name = f"{lang}:{metric}"
        self.data["runs"][name] = n = int(self.data["runs"].get(name) or 0) + 1 if ok else 0
        self._reach(lang, metric, rid, n, need)

    def _hard(self, lang: str, ref: str, ok: bool) -> None:
        words = self.data["hard"]
        if f"{lang}:hard_word" in self._have:
            words.pop(lang, None)                    # уже получено — список слов больше не нужен
            return
        box = words.setdefault(lang, {})
        wrong, good = box.get(ref) or (0, 0)
        if ok:
            if wrong:
                box[ref] = [wrong, good + 1]
                if wrong >= 3 and good + 1 >= 3:
                    self._got(lang, "hard_word", 1)
        else:
            box[ref] = [wrong + 1, 0]

    def _add_day(self, name: str, lang: str, kind: str, n: int) -> None:
        metric, needs, rid = self.SETS[kind]
        days = self.data["sets"].setdefault(name, [])          # пары [первый день, последний] без пропусков
        before = max((b for a, b in days if b < n), default=0)
        if any(a <= n <= b for a, b in days):
            return
        if kind == "days" and before and n - before > BREAK:
            self._got("", "comeback", n - before)
        left = next((p for p in days if p[1] == n - 1), None)
        right = next((p for p in days if p[0] == n + 1), None)
        span = [left[0] if left else n, right[1] if right else n]
        days[:] = sorted([p for p in days if p is not left and p is not right] + [span])
        size = span[1] - span[0] + 1
        for need in needs:
            self._reach(lang, metric, rid.format(need), size, need)


def view(got: dict[str, dict], values: dict[str, Any], langs: Iterable[str]) -> list[dict]:
    """Список для экрана: полученное — с датой, остальное — с тем, сколько уже есть."""
    out = []
    langs = set(langs) | {k.split(":")[0] for k in got if ":" in k}
    for key, lang, rule in rules(langs):
        mine = got.get(key)
        fact = values.get(f"{lang}:{rule['metric']}" if lang else rule["metric"])
        if isinstance(fact, (list, tuple)):
            pick = min if rule["metric"] == "schulte" else max
            fact = pick((v for _d, v in fact if v is not None), default=None)
        out.append({"key": key, "id": rule["id"], "lang": lang, "group": rule["group"], "text": rule["text"],
                    "metric": rule["metric"], "arg": rule["arg"], "need": rule["need"], "earned": mine is not None,
                    "day": (mine or {}).get("day") or "", "source": (mine or {}).get("source") or "",
                    "value": (mine or {}).get("value") if mine else None if fact is None else round(fact)})
    return out
