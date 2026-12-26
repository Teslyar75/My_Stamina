"""Предложения из карточек слов для слепой печати («СВОЙ ТЕКСТ» → «ИЗ КАРТОЧЕК СЛОВ»).

Без Tk. Здесь три вещи:
* откуда брать слова — источники отсека языка (sources);
* какие предложения набирать (rows);
* память «предложение → язык и перевод» (remember/lookup): по ней мостик показывает под
  набором перевод из карточки, а подготовка текста не режет чужие слова как склейки.
"""
from __future__ import annotations

import json
from collections import Counter
from typing import Iterable

LANGS = ("en", "de", "fr", "es", "it")
#: встроенные источники; отсеки пилота добавляются как "list:<id>"
SOURCES = ("study", "unknown", "review", "warehouse", "known")
#: слова урока, на котором пилот стоит в «Пути», — с него окно открывается
LESSON = "lesson"
PER_WORD = (1, 2, 3, 5)
TOTALS = (10, 20, 50, 100)
KEEP = 3000                      # столько последних предложений помним

FILE = "cargo_cards.json"
_ENDS = ".!?…"
_CLOSERS = "\"'»”)]"


# -- какие слова ------------------------------------------------------------------
def slugs_of(progress, source: str) -> list[str]:
    """Слова источника в порядке изучения (без проверки, есть ли у них примеры)."""
    words, cards = progress.data.get("words", {}), progress.data.get("cards", {})
    if source.startswith("list:"):
        return list((progress.list_by_id(source[5:]) or {}).get("slugs") or [])
    if source == "unknown":
        return [s for s in words if progress.mark(s) == "unknown"]
    if source == "known":
        return [s for s in words if progress.mark(s) == "known"]
    if source == "review":
        todo = [s for s in cards if not progress.is_known(s) and not progress.is_learned(s)]
        return sorted(todo, key=lambda s: str(cards[s].get("due") or ""))
    if source == "warehouse":
        from . import quality, warehouse
        return [s for s in warehouse.candidate_slugs(progress) if not warehouse.is_away(progress, s)
                and not warehouse.is_done(progress, s) and not quality.is_complete(progress, s)]
    if source == "study":            # всё, что сейчас учится: «Не знаю», проверка систем, снятое со склада
        from . import warehouse
        away = [s for s in warehouse.ensure_stats(progress).get("away") or [] if not warehouse.is_done(progress, s)]
        return list(dict.fromkeys(slugs_of(progress, "unknown") + slugs_of(progress, "review") + away))
    return []


def with_sentences(vocab, slugs: Iterable[str]) -> list[dict]:
    return [w for w in (vocab.get(s) for s in slugs) if w and vocab.sentence_count(w)]


def sources(progress, vocab) -> list[tuple[str, str, int]]:
    """[(id, имя отсека или "", сколько слов с примерами)]; имена встроенных даёт окно."""
    ids = [(s, "") for s in SOURCES] + [(f"list:{l['id']}", str(l.get("name") or "")) for l in progress.lists]
    return [(sid, name, len(with_sentences(vocab, slugs_of(progress, sid)))) for sid, name in ids]


def lesson_words(lesson: dict | None) -> list[dict]:
    """Слова урока «Пути» с примерами: слова, глаголы, фразовые глаголы, словообразование."""
    out, seen = [], set()
    for block in (lesson or {}).get("blocks", ()):
        for it in block["items"]:
            if it["key"] in seen or it["kind"] == "grammar":
                continue
            seen.add(it["key"])
            examples = _verb_examples(it["source_id"]) if it["kind"] == "verb" else it["examples"]
            if examples:
                out.append({"slug": it.get("slug") or it["key"], "word": it["label"], "sentences": examples})
    return out


def _verb_examples(lemma: str) -> list[dict]:
    from . import verbs
    v = verbs.pack_verb(lemma) or {"lemma": lemma}
    found = (verbs.example_for(v, key) or {} for key, *_ in verbs.TENSES)
    return [{"en": x["en"], "ru": x.get("ru") or ""} for x in found if x.get("en")]


def sort_words(words: list[dict], source: str) -> list[dict]:
    """«Знаю», «Не знаю» и склад — по частоте; проверка и отсеки — в своём порядке."""
    if source in ("unknown", "known", "warehouse"):
        return sorted(words, key=lambda w: (w.get("rank") or 10 ** 9, w["word"].lower()))
    return words


def rows(progress, vocab, source: str, *, per_word: int = 1, limit: int = 20, offset: int = 0,
         lesson: list[dict] = ()) -> tuple[list[dict], int]:
    """Предложения источника: ([{slug, word, en, ru}], всего). Повторы одного предложения убраны.

    source="lesson" — слова текущего урока, их даёт lesson_words()."""
    if source == LESSON:
        pairs = [(w, w["sentences"]) for w in lesson]
    else:
        words = sort_words(with_sentences(vocab, slugs_of(progress, source)), source)
        pairs = [(w, vocab.sentences(w)) for w in words]
    out, seen = [], set()
    for w, sentences in pairs:
        taken = 0
        for s in sentences:
            en = clean(s.get("en") or "")
            if not en:
                continue
            taken += 1
            if en not in seen:
                seen.add(en)
                out.append({"slug": w["slug"], "word": w["word"], "en": en,
                            "ru": (dict.get(s, "ru") or "").strip()})
            if taken >= per_word:
                break
    return out[offset:offset + limit], len(out)


# -- текст ------------------------------------------------------------------------
def clean(sentence: str) -> str:
    """Предложение одной строкой и с точкой на конце — чтобы перевод не съехал на соседнее."""
    s = " ".join(sentence.split())
    if s and s.rstrip(_CLOSERS)[-1:] not in tuple(_ENDS):
        s += "."
    return s


def join(items: Iterable[dict]) -> str:
    return "\n".join(i["en"] for i in items)


# -- память переводов -------------------------------------------------------------
def _path():
    from stamina import storage
    return storage.DATA_DIR / FILE


def load() -> dict[str, list[str]]:
    """{предложение: [язык, перевод из словаря]} — на нужный язык его переводит glossing."""
    try:
        d = json.loads(_path().read_text(encoding="utf-8"))
    except (OSError, ValueError):
        return {}
    items = d.get("items") if isinstance(d, dict) else None
    return {k: v for k, v in (items or {}).items() if isinstance(v, list) and len(v) == 2}


def remember(lang: str, items: Iterable[dict]) -> None:
    known = load()
    for i in items:
        known.pop(i["en"], None)
        known[i["en"]] = [lang, i.get("ru") or ""]
    from stamina.storage import write_json
    write_json(_path(), {"version": 1, "items": dict(list(known.items())[-KEEP:])})


def lookup(text: str) -> tuple[str, dict[str, str]]:
    """(язык, {предложение: перевод}) для текста из карточек; ("", {}) — обычный текст.

    Текст считается взятым из карточек, если такова хотя бы половина его строк: пилот мог
    дописать своё или часть строк убрать."""
    lines = [" ".join(l.split()) for l in (text or "")[:400_000].split("\n")]
    lines = [l for l in lines if l]
    if not lines or len(lines) > 5000:
        return "", {}
    known = load()
    found = {l: known[l] for l in lines if l in known}
    if not found or sum(1 for l in lines if l in found) * 2 < len(lines):
        return "", {}
    lang = Counter(v[0] for v in found.values()).most_common(1)[0][0]
    return lang, {l: v[1] for l, v in found.items()}


def is_cards(text: str) -> bool:
    """Текст — практика по карточкам: его место на мостике не запоминается.

    Считаем и по знакам: книга одной длинной строкой, к которой дописали десяток
    предложений из карточек, остаётся книгой, и её прогресс терять нельзя."""
    known = lookup(text)[1]
    if not known:
        return False
    lines = [" ".join(l.split()) for l in text.split("\n")]
    return sum(len(l) for l in lines if l in known) * 2 >= sum(map(len, lines))


def keep_glue(text: str, glue: bool) -> bool:
    """Склейки ищутся по русскому и английскому словарю — чужие слова он режет
    («acabo» → «a cabo»), поэтому у немецких, французских… карточек поиск выключен."""
    return glue and lookup(text)[0] in ("", "en")
