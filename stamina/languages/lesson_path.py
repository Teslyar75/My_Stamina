"""«Путь» A1–C2: уровень → урок → набор → карточка. Состав уроков, статусы и слияние прогресса.

Схема та же, что в MyLingoStar Mobile (src/curriculum/lessonBuilder.ts и progress.ts). Файл —
общий: My_Stamina `stamina/languages/lesson_path.py` и Star Typing Web `backend/app/lesson_path.py`
совпадают байт в байт, поэтому номера уроков и проценты везде одинаковые. Только чистые функции:
слова, грамматику, глаголы и прогресс подаёт вызывающая сторона.

Ключи карточек: w:<слово>, p:<связка>, f:<пара>, g:<книга>:<урок>, v:<глагол>; у других языков
впереди код языка («de:w:…»).
"""
from __future__ import annotations

import re
import time
from typing import Any, Iterable

LEVELS = ("A1", "A2", "B1.1", "B1.2", "B2.1", "B2.2", "C1", "C2")
KINDS = ("words", "frequency", "grammar", "verbs", "phrasal", "formation")
LESSON_SIZE, MIN_TOPIC, VERBS_PER_LESSON, MINI_BLOCK = 30, 8, 6, 6
PASS_SCORE, REVIEW_AFTER_DAYS, TENSES = 80, 7, 12
NOT_STARTED, IN_PROGRESS, MASTERED, NEEDS_REVIEW = "not_started", "in_progress", "mastered", "needs_review"

#: темы для слов, у которых темы в данных нет (открытые программы British Council / English Profile)
OPEN_TOPICS = {
    "A1": ["О себе", "Семья", "Дом и вещи", "Еда и напитки", "Город и магазины", "Учёба", "Работа",
           "Путешествия", "Одежда", "Хобби и досуг"],
    "A2": ["Повседневная жизнь", "Покупки", "Здоровье", "Путешествия и транспорт", "Еда вне дома",
           "Работа и учёба", "Друзья и общение", "Погода и природа"],
    "B1.1": ["Опыт и путешествия", "Работа и карьера", "Технологии", "Здоровье и спорт", "СМИ и новости",
             "Образование"],
    "B1.2": ["Общество и люди", "Окружающая среда", "Культура и искусство", "Деньги и покупки",
             "Планы на будущее", "Общение и отношения"],
    "B2.1": ["Работа и бизнес", "Наука и технологии", "Общество и закон", "Медиа и реклама",
             "Психология и характер", "Глобальные проблемы"],
    "B2.2": ["Экономика", "Политика и гражданство", "Искусство и литература", "Научные открытия",
             "Образ жизни", "Язык и общение"],
    "C1": ["Академическая лексика", "Аргументация и мнение", "Общество и изменения", "Наука и исследования",
           "Экономика и бизнес", "Культура и идентичность", "Технологии и будущее", "Характер и отношения",
           "Право и политика", "Абстрактные понятия", "Профессиональное общение", "Идиоматика и оттенки смысла"],
    "C2": ["Тонкие оттенки значения", "Формальный и академический стиль", "Литература и риторика",
           "Философия и этика", "Глобальные вызовы", "Психология и поведение", "Редкие и книжные слова",
           "Идиомы и устойчивые выражения", "Научный дискурс", "Публицистика и критика"],
}
#: «темы», которые на деле части речи
POS_TOPICS = {"Существительные": "существительные", "Прилагательные": "прилагательные", "Глаголы": "глаголы",
              "Наречия": "наречия", "Служебные и другие": "служебные слова"}
MISC = "Разные темы"
_HINTS = [(re.compile(rx, re.I), set(mods.split())) for rx, mods in (
    (r"себе|семь|характер|отношени|люди", "present pronouns b-pronouns adjectives b-adj b-comp"),
    (r"дом|вещ|одежд|цвет|покуп|магазин|деньг", "there nouns quantity b-articles b-quant b-nouns"),
    (r"еда|напит", "quantity nouns b-quant b-articles"),
    (r"путеше|город|транспорт", "past prepositions future b-past b-prep b-future"),
    (r"работ|карьер|бизнес|эконом|профессион", "perfect modals infinitive b-perfect b-modals b-ing"),
    (r"уч[её]б|образов|академ|наук", "modals questions b-questions infinitive"),
    (r"хобби|досуг|спорт|здоров", "present verbs infinitive b-ing"),
    (r"новост|сми|медиа|реклам|публицист", "passive perfect b-passive b-reported"),
    (r"прошл|опыт", "past perfect b-past b-perfect"),
    (r"будущ|план", "future modals b-future b-cond"),
    (r"обществ|закон|полит|глобальн|право", "passive clauses b-passive b-cond b-relative"),
    (r"фразов|идиом|выражен", "phrasal b-phrasal"),
)]


def base_level(level: str) -> str:
    return level.split(".")[0].upper()


def prefix(lang: str) -> str:
    return "" if lang == "en" else lang + ":"


def freq_tag(rank: int | None) -> str:
    for top in (1000, 3000, 10000, 20000):
        if rank and 0 < rank <= top:
            return f"top-{top}"
    return ""


# ------------------------------------------------------------------ карточки
def _examples(rows: Iterable[dict] | None) -> list[dict]:
    out = []
    for r in rows or ():
        en = str((r or {}).get("en") or "").strip()
        if en:
            out.append({"en": en, "ru": str(r.get("ru") or "").strip()})
    return out


def word_item(lang: str, w: dict, key_id: Any = None) -> dict:
    """Слово уровня. У английского статус считается по слову, у остальных — по примерам (как в модуле)."""
    slug = str(w.get("slug") or w.get("word") or "")
    ex = _examples(w.get("sentences"))
    rank = int(w.get("freq_rank") or 0)
    return {"key": f"{prefix(lang)}w:{key_id or slug}", "kind": "word", "slug": slug,
            "label": str(w.get("word") or slug), "ipa": w.get("ipa") or "", "ru": w.get("ru") or "",
            "pos": w.get("pos") or "", "topic": (w.get("topic") or "").strip(), "rank": rank,
            "tag": freq_tag(rank) if lang == "en" else "", "examples": ex, "n": 0 if lang == "en" else len(ex)}


def grammar_item(lang: str, g: dict) -> dict:
    src = "advanced" if g.get("source") == "advanced" else "murphy"
    n = g.get("n")
    if isinstance(n, int):
        num = f"U{n}" if lang == "en" else f"{g.get('level') or ''} #{n}".strip()
    else:
        num = str(n or "").upper()
    return {"key": f"{prefix(lang)}g:{src}:{g['id']}", "kind": "grammar", "source": src, "source_id": str(g["id"]),
            "label": str(g.get("title") or ""), "num": num, "detail": g.get("summary") or g.get("en") or "",
            "level": g.get("level") or "", "module": g.get("module") or "", "examples": [], "n": 0}


def phrasal_items(verbs: Iterable[dict], base: str) -> list[dict]:
    out = []
    for v in verbs:
        for e in v.get("entries") or ():
            level = str(e.get("level") or "").upper()
            if level == base or (not level and base == "B1"):
                ex = _examples(e.get("examples"))
                out.append({"key": f"p:{e['id']}", "kind": "phrasal", "source_id": str(e["id"]),
                            "label": str(e.get("phrase") or ""), "ru": e.get("meaning_ru") or "",
                            "level": e.get("level") or "", "examples": ex, "n": len(ex)})
    return out


def formation_items(entries: Iterable[dict], base: str) -> list[dict]:
    out = []
    for e in entries:
        if str(e.get("level") or "").upper() != base:
            continue
        a, b = str(e.get("base") or ""), str(e.get("derived") or "")
        eid = str(e.get("id") or f"{e.get('category', 'wf')}__{a}__{b}")
        ex = _examples([{"en": e.get("example_en"), "ru": e.get("example_ru")}])
        out.append({"key": f"f:{eid}", "kind": "formation", "source_id": eid,
                    "label": f"{a} → {b}" if a and b else b or a or eid, "say": b or a, "ru": e.get("meaning_ru") or "",
                    "affix": e.get("affix") or "", "detail": e.get("rule") or "", "ipa": e.get("ipa") or "",
                    "level": e.get("level") or "", "examples": ex, "n": len(ex)})
    return out


def is_irregular(lemma: str, v2: str, v3: str) -> bool:
    """По формам V2/V3: в паке пометка «неправильный» стоит почти у всех."""
    lemma = lemma.strip().lower()
    ok = {lemma + "ed"}
    if lemma.endswith("e"):
        ok.add(lemma + "d")
    if lemma.endswith("y"):
        ok.add(lemma[:-1] + "ied")
    if len(lemma) > 2:
        ok.add(lemma + lemma[-1] + "ed")
    if lemma.endswith("c"):
        ok.add(lemma + "ked")
    forms = [p.strip().lower() for v in (v2, v3) for p in str(v or "").split("/") if p.strip()]
    return any(f not in ok for f in forms)


def verb_item(v: dict) -> dict:
    lemma = str(v.get("lemma") or "").strip().lower()
    v2, v3 = str(v.get("v2") or ""), str(v.get("v3") or "")
    return {"key": f"v:{lemma}", "kind": "verb", "source_id": lemma, "label": lemma, "ipa": v.get("ipa") or "",
            "ru": v.get("ru") or "", "level": v.get("cefr") or "", "v2": v2, "v3": v3,
            "irregular": is_irregular(lemma, v2, v3), "rank": int(v.get("rank") or 0), "examples": [], "n": 0}


_CEFR = {"A1": 0, "A2": 1, "B1": 2, "B2": 3, "C1": 4, "C2": 5}


def verbs_for_level(verbs: Iterable[dict], level: str) -> list[dict]:
    """Все глаголы по CEFR и частотности, нарезанные на восемь уровней поровну."""
    rows = sorted(verbs, key=lambda v: (_CEFR.get(str(v.get("cefr") or "").upper(), 3),
                                        int(v.get("rank") or 0) or 10 ** 9, str(v.get("lemma") or "")))
    i = LEVELS.index(level) if level in LEVELS else 0
    n = len(LEVELS)
    return rows[len(rows) * i // n:len(rows) * (i + 1) // n]


# --------------------------------------------------------------------- уроки
def _chunk(items: list, size: int) -> list[list]:
    return [items[i:i + size] for i in range(0, len(items), size)]


def split_lessons(level: str, words: list[dict]) -> list[dict]:
    """Слова уровня → черновики уроков {topic, part, style, words}. style: part — «часть N», num — просто N."""
    themed: dict[str, list] = {}
    pos: dict[str, list] = {}
    rest: list[dict] = []
    for w in words:
        t = w["topic"]
        (rest if not t else (pos if t in POS_TOPICS else themed).setdefault(t, [])).append(w)
    out: list[dict] = []

    def add(topic: str, parts: list[list]) -> None:
        for i, p in enumerate(parts):
            out.append({"topic": topic, "part": i + 1 if len(parts) > 1 else 0, "style": "part", "words": p})

    misc: list[dict] = []
    for topic, items in sorted(themed.items(), key=lambda kv: -len(kv[1])):
        if len(items) < MIN_TOPIC:
            misc += items
        else:
            add(topic, _chunk(items, len(items) if len(items) < LESSON_SIZE + 5 else LESSON_SIZE))
    add(MISC, _chunk(misc, LESSON_SIZE))
    for topic, items in pos.items():
        add(f"Лексика: {POS_TOPICS[topic]}", _chunk(items, LESSON_SIZE))
    if rest:
        names = OPEN_TOPICS.get(level) or OPEN_TOPICS.get(level + ".1") or ["Тематический урок"]
        count = max(1, -(-len(rest) // LESSON_SIZE))
        for i, p in enumerate(_chunk(rest, -(-len(rest) // count))):
            turn = i // len(names)
            out.append({"topic": names[i % len(names)], "part": turn + 1 if turn else 0, "style": "num", "words": p})
    return out


def lesson_title(lesson: dict) -> str:
    part = lesson["part"]
    return lesson["topic"] + (f" · {'часть ' if lesson['style'] == 'part' else ''}{part}" if part else "")


def _grammar_pool(level: str, rows: Iterable[dict]) -> list[dict]:
    pool = [g for g in rows if str(g.get("level") or "").upper().startswith(base_level(level))]
    if level[-2:] in (".1", ".2") and len(pool) > 2:
        mid = -(-len(pool) // 2)
        pool = pool[:mid] if level.endswith(".1") else pool[mid:]
    return pool


def _pick_grammar(title: str, pool: list[dict], cursor: int, n: int = 2) -> tuple[list[dict], int]:
    if not pool:
        return [], cursor
    picked: list[dict] = []
    mods = next((m for rx, m in _HINTS if rx.search(title)), ())
    for g in pool:
        if len(picked) < n and g.get("module") in mods:
            picked.append(g)
    c = cursor
    while len(picked) < n and c < cursor + len(pool):
        g = pool[c % len(pool)]
        if not any(g is p for p in picked):
            picked.append(g)
        c += 1
    return picked, c


def _verbs_for_lesson(pool: list[dict], n: int, i: int) -> list[dict]:
    if not n or not pool:
        return []
    total, start = len(pool), i * len(pool) // n
    if total >= n * 5:
        size = min(8, -(-total // n))
        end = min(total, max(start + size, (i + 1) * total // n))
        return pool[start:min(end, start + 8)]
    return [pool[(start + k) % total] for k in range(min(total, VERBS_PER_LESSON))]


def build_level(lang: str, level: str, words: list[dict], grammar: Iterable[dict] = (), verbs: Iterable[dict] = (),
                phrasal: Iterable[dict] = (), formation: Iterable[dict] = ()) -> list[dict]:
    """Уроки уровня. words — готовые word_item(); остальное — записи общих баз."""
    drafts = split_lessons(level, words)
    pool, cursor, n = _grammar_pool(level, grammar), 0, len(drafts)
    verb_pool = [verb_item(v) for v in verbs_for_level(verbs, level)]
    phr, frm = phrasal_items(phrasal, base_level(level)), formation_items(formation, base_level(level))
    lessons = []
    for i, d in enumerate(drafts):
        picked, cursor = _pick_grammar(lesson_title(d), pool, cursor)
        blocks = {
            "words": d["words"],
            "frequency": sorted(d["words"], key=lambda w: w["rank"] or 10 ** 9),
            "grammar": [grammar_item(lang, g) for g in picked],
            "verbs": _verbs_for_lesson(verb_pool, n, i),
            "phrasal": phr[i::n],
            "formation": frm[i::n],
        }
        lessons.append({"id": f"{prefix(lang)}{level}-L{i + 1}", "index": i + 1, "topic": d["topic"],
                        "part": d["part"], "style": d["style"],
                        "blocks": [{"kind": k, "items": v} for k, v in blocks.items() if v]})
    return lessons


# ------------------------------------------------------------------- статусы
def now_ms() -> int:
    return int(time.time() * 1000)


def num(value: Any) -> float:
    if isinstance(value, bool) or not isinstance(value, (int, float)):
        return 0
    return value if value == value and abs(value) < 1e15 else 0


def _info(status: str, pct: float = 0, done: int = 0, total: int = 1) -> dict:
    return {"status": status, "pct": pct, "done": done, "total": total}


def example_status(rec: dict | None, index: int, now: int | None = None) -> dict:
    p = ((rec or {}).get("examples") or {}).get(str(index))
    if not isinstance(p, dict):
        return _info(NOT_STARTED)
    best, last = num(p.get("best")), num(p.get("last"))
    if p.get("manual") == "known":
        return _info(MASTERED, 100, 1)
    if p.get("manual") == "review":
        return _info(NEEDS_REVIEW, best)
    if not num(p.get("attempts")):
        return _info(NOT_STARTED)
    if best >= PASS_SCORE:
        stale = last < PASS_SCORE and (now or now_ms()) - num(p.get("at")) > REVIEW_AFTER_DAYS * 86_400_000
        return _info(NEEDS_REVIEW, best) if stale else _info(MASTERED, 100, 1)
    return _info(NEEDS_REVIEW, best)


def aggregate(children: list[dict]) -> dict:
    total = len(children)
    if not total:
        return _info(NOT_STARTED, 0, 0, 0)
    done = sum(c["status"] == MASTERED for c in children)
    pct = int(sum(100 if c["status"] == MASTERED else c["pct"] for c in children) / total + 0.5)
    if any(c["status"] == NEEDS_REVIEW for c in children):
        status = NEEDS_REVIEW
    elif done == total:
        status = MASTERED
    else:
        status = IN_PROGRESS if any(c["status"] != NOT_STARTED for c in children) else NOT_STARTED
    return _info(status, 100 if status == MASTERED else pct, done, total)


def item_status(item: dict, rec: dict | None, known: bool = False, verb_mark: str = "", now: int | None = None) -> dict:
    """rec — прогресс карточки в «Пути»; known — «знаю» из остальных разделов программы."""
    p = rec or {}
    word, has_word = num(p.get("wordBest")), "wordBest" in p
    n = item["n"]
    if n:
        agg = aggregate([example_status(p, i, now) for i in range(n)])
        if agg["status"] != NOT_STARTED:
            return agg
        if p.get("sortUnknown"):
            return _info(NEEDS_REVIEW, 0, 0, n)
        if has_word:
            return _info(IN_PROGRESS, 50, 0, n) if word >= PASS_SCORE else _info(NEEDS_REVIEW, word, 0, n)
        return _info(IN_PROGRESS, 50, 0, n) if p.get("known") or known else agg
    if has_word:
        return _info(MASTERED, 100, 1) if word >= PASS_SCORE else _info(NEEDS_REVIEW, word)
    ex = {k: v for k, v in (p.get("examples") or {}).items() if isinstance(v, dict)}
    if item["kind"] == "verb":
        slots = max([TENSES] + [int(k) + 1 for k in ex if str(k).isdigit()])
        agg = aggregate([example_status(p, i, now) for i in range(slots)]) if ex else _info(NOT_STARTED)
        if agg["status"] != NOT_STARTED:
            return agg
        if p.get("known"):
            return _info(MASTERED, 100, slots, slots)
        if p.get("sortUnknown") or verb_mark == "unknown":
            return _info(NEEDS_REVIEW, 0, 0, slots)
        return _info(IN_PROGRESS, 50, 0, slots) if verb_mark == "known" or known else _info(NOT_STARTED, 0, 0, slots)
    if ex:
        return aggregate([_info(MASTERED, 100, 1) if num(e.get("best")) >= PASS_SCORE
                          else _info(NEEDS_REVIEW, num(e.get("best"))) for e in ex.values()])
    if p.get("known"):
        return _info(MASTERED, 100, 1)
    if p.get("sortUnknown"):
        return _info(NEEDS_REVIEW)
    return _info(IN_PROGRESS, 50) if known else _info(NOT_STARTED)


def next_of(infos: list[dict]) -> int:
    """Куда ведёт «Продолжить путь»: сначала повторить, потом начатое, потом новое. −1 — всё пройдено."""
    for want in (NEEDS_REVIEW, IN_PROGRESS, NOT_STARTED):
        for i, info in enumerate(infos):
            if info["status"] == want:
                return i
    return -1


# ------------------------------------------------------------------ прогресс
def record_example(rec: dict | None, index: int, score: int, now: int | None = None) -> dict:
    rec, now = dict(rec or {}), now or now_ms()
    ex = dict(rec.get("examples") or {})
    old = ex.get(str(index)) or {}
    ex[str(index)] = {"best": max(num(old.get("best")), score), "last": score,
                      "attempts": int(num(old.get("attempts"))) + 1, "at": now}
    return {**rec, "examples": ex, "at": now}


def record_word(rec: dict | None, score: int, now: int | None = None) -> dict:
    rec = {"examples": {}, **(rec or {})}
    return {**rec, "wordBest": max(num(rec.get("wordBest")), score), "at": now or now_ms()}


def set_known(rec: dict | None, known: bool, now: int | None = None) -> dict:
    return {"examples": {}, **(rec or {}), "known": bool(known), "at": now or now_ms()}


def set_manual(rec: dict | None, index: int, mark: str, now: int | None = None) -> dict:
    """Время глагола: «Знаю» (known), «Повторить» (review)."""
    rec, now = dict(rec or {}), now or now_ms()
    ex = dict(rec.get("examples") or {})
    row = {"best": 0, "last": 0, "attempts": 0, **(ex.get(str(index)) or {}), "at": now}
    row.pop("manual", None)
    if mark:
        row["manual"] = mark
    ex[str(index)] = row
    return {**rec, "examples": ex, "at": now}


def sort_verb(rec: dict | None, mark: str, now: int | None = None) -> dict:
    """Глагол переложили в «Знаю» / «Не знаю» / основной список: «Не знаю» ставит на повтор все времена."""
    now = now or now_ms()
    out = {**set_known(rec, mark == "known", now), "sortUnknown": mark == "unknown"}
    for i in range(TENSES if mark != "known" else 0):
        if mark or "manual" in ((out["examples"] or {}).get(str(i)) or {}):
            out = set_manual(out, i, "review" if mark else "", now)
    return out


def _merge_example(a: dict | None, b: dict) -> dict:
    a = a if isinstance(a, dict) else {}
    out = dict(b if not a or num(b.get("at")) > num(a.get("at")) else a)
    for key in ("best", "attempts"):
        out[key] = max(num(a.get(key)), num(b.get(key)))
    out["last"], out["at"] = num(out.get("last")), num(out.get("at"))
    return out


def merge_item(mine: dict | None, theirs: dict | None) -> dict:
    """Одна карточка с двух сторон: новее — побеждает, лучшие оценки не уменьшаются."""
    mine = mine if isinstance(mine, dict) else {}
    theirs = theirs if isinstance(theirs, dict) else {}
    newer = theirs if not mine or num(theirs.get("at")) > num(mine.get("at")) else mine
    examples = dict(mine["examples"]) if isinstance(mine.get("examples"), dict) else {}
    for idx, ex in (theirs["examples"] if isinstance(theirs.get("examples"), dict) else {}).items():
        if isinstance(ex, dict) and str(idx).isdigit():
            examples[str(idx)] = _merge_example(examples.get(str(idx)), ex)
    out: dict[str, Any] = {"examples": examples}
    for key in ("known", "sortUnknown"):
        if isinstance(newer.get(key), bool):
            out[key] = newer[key]
    if "wordBest" in mine or "wordBest" in theirs:
        out["wordBest"] = max(num(mine.get("wordBest")), num(theirs.get("wordBest")))
    at = max(num(mine.get("at")), num(theirs.get("at")))
    if at:
        out["at"] = at
    return out


# ------------------------------------------------- готовые ответы для экранов
class View:
    """Уроки уровня вместе с прогрессом: одинаковые данные для веба и десктопа.

    rec(item) → запись прогресса, known(item) → bool, mark(item) → отметка глагола.
    """

    def __init__(self, lessons: list[dict], rec, known, mark) -> None:
        self.lessons, self._rec, self._known, self._mark = lessons, rec, known, mark
        self._now = now_ms()
        self._hit: dict[str, dict] = {}

    def item(self, it: dict) -> dict:
        hit = self._hit.get(it["key"])
        if hit is None:
            mark = self._mark(it) if it["kind"] == "verb" else ""
            hit = self._hit[it["key"]] = item_status(it, self._rec(it), self._known(it), mark, self._now)
        return hit

    def block(self, b: dict) -> dict:
        return aggregate([self.item(x) for x in b["items"]])

    def lesson(self, lesson: dict) -> dict:
        return aggregate([self.block(b) for b in lesson["blocks"]])

    def level(self) -> dict:
        """{info, next, lessons:[{id,index,topic,part,style,counts,info}]}."""
        rows = [{**{k: x[k] for k in ("id", "index", "topic", "part", "style")},
                 "counts": [[b["kind"], len(b["items"])] for b in x["blocks"]], "info": self.lesson(x)}
                for x in self.lessons]
        infos = [r["info"] for r in rows]
        return {"info": aggregate(infos), "next": next_of(infos), "lessons": rows}

    def find(self, lesson_id: str) -> dict | None:
        return next((x for x in self.lessons if x["id"] == lesson_id), None)


# --------------------------------------------------------- вкладка «Глаголы»
VERB_VIEWS = ("main", "known", "unknown")


def verb_rows(verbs: Iterable[dict]) -> list[dict]:
    """Все глаголы паков карточками, от частых к редким."""
    return sorted(map(verb_item, verbs), key=lambda it: (it["rank"] or 10 ** 9, it["label"]))


def _verb_match(it: dict, q: str) -> int:
    """0 — глагол или его форма начинается с запроса, 1 — запрос внутри или в переводе, 2 — не подходит."""
    forms = [x.strip().lower() for v in (it["label"], it["v2"], it["v3"]) for x in v.split("/")]
    if any(f.startswith(q) for f in forms):
        return 0
    return 1 if q in it["ru"].lower() or any(q in f for f in forms) else 2


def verb_deck(rows: list[dict], info, mark, back, view: str = "main", kind: str = "", status: str = "",
              level: str = "", q: str = "") -> dict:
    """Раздел вкладки «Глаголы» в порядке показа, счётчики разделов и общий итог.

    info(item) → статус, mark(item) → "" | known | unknown, back(item) → когда вернули в основной список.
    Возвращённые глаголы стоят в конце основного списка, в порядке возврата.
    """
    q = q.strip().lower()
    counts, kinds = dict.fromkeys(VERB_VIEWS, 0), {"irregular": 0, "regular": 0}
    infos, picked = [], []
    for it in rows:
        st, place, form = info(it), mark(it) or "main", "irregular" if it["irregular"] else "regular"
        infos.append(st)
        counts[place] += 1
        kinds[form] += 1
        if (place != view or (kind and kind != form) or (status and status != st["status"])
                or not it["level"].upper().startswith(level)):
            continue
        hit = _verb_match(it, q) if q else 0
        if hit < 2:
            picked.append((hit, back(it) if view == "main" else 0, len(picked), it))
    return {"items": [x[3] for x in sorted(picked, key=lambda x: x[:3])], "counts": counts, "kinds": kinds,
            "info": aggregate(infos)}
