"""Локальный сборщик уроков для десктопа (аналог lessonBuilder.ts мобильного модуля).

Собирает уроки уровня CEFR из:
- словаря (JSON vocab): слова по темам + частотные
- грамматики (JSON): уроки с theory/drills, группировка по модулям
- глаголов: спряжение 12 времен (из frequent_1000.json + irregular.json)
- фразовых глаголов: из phrasal_verbs.json
- словообразования: из word_formation.json

Результат: список уроков с блоками (words, frequency, grammar, verbs, phrasal, formation).
"""
from __future__ import annotations

import json
import re
from collections import defaultdict
from dataclasses import dataclass, field
from pathlib import Path
from typing import Callable

from stamina.languages.core.base import WordEntry


TARGET_LESSON_SIZE = 30
MIN_TOPIC_SIZE = 8
VERBS_PER_LESSON = 6
GRAMMAR_PER_LESSON = 2

DATA_DIR = Path(__file__).resolve().parents[1] / "english" / "data"


@dataclass
class LessonBlock:
    """Блок урока (words, frequency, grammar, verbs, phrasal, formation)."""
    id: str
    kind: str  # words, frequency, grammar, verbs, phrasal, formation
    title: str
    items: list[dict] = field(default_factory=list)


@dataclass
class Lesson:
    """Уровень урока."""
    id: str
    level: str
    index: int
    title: str
    subtitle: str = ""
    blocks: list[LessonBlock] = field(default_factory=list)


@dataclass
class LevelCurriculum:
    """Карта уровня."""
    level: str
    title: str
    lessons: list[Lesson]
    unlocked: bool = True
    hint: str | None = None


BLOCK_TITLES = {
    "words": "Слова темы",
    "frequency": "Частотные слова",
    "grammar": "Грамматика",
    "verbs": "Глаголы (12 времён)",
    "phrasal": "Фразовые глаголы",
    "formation": "Словообразование",
}

BLOCK_ICONS = {
    "words": "📘",
    "frequency": "🔢",
    "grammar": "📐",
    "phrasal": "🔗",
    "formation": "🧩",
    "verbs": "🔀",
}

LEVEL_TITLES = {
    "A1": "A1 · Выживание",
    "A2": "A2 · Быт",
    "B1": "B1 · Порог",
    "B1.1": "B1.1 · Порог",
    "B1.2": "B1.2 · Порог+",
    "B2": "B2 · Свободно",
    "B2.1": "B2.1 · Свободно",
    "B2.2": "B2.2 · Свободно+",
    "C1": "C1 · Продвинутый",
    "C2": "C2 · Мастерство",
}

# ---------------------------------------------------------------------------
# Открытая программа уроков (копия из мобильного openCurriculum.ts)
# ---------------------------------------------------------------------------

OPEN_TOPICS: dict[str, list[str]] = {
    "A1": ["О себе", "Семья", "Дом и вещи", "Еда и напитки", "Город и магазины", "Учёба", "Работа", "Путешествия", "Одежда", "Хобби и досуг"],
    "A2": ["Повседневная жизнь", "Покупки", "Здоровье", "Путешествия и транспорт", "Еда вне дома", "Работа и учёба", "Друзья и общение", "Погода и природа"],
    "B1.1": ["Опыт и путешествия", "Работа и карьера", "Технологии", "Здоровье и спорт", "СМИ и новости", "Образование"],
    "B1.2": ["Общество и люди", "Окружающая среда", "Культура и искусство", "Деньги и покупки", "Планы на будущее", "Общение и отношения"],
    "B2.1": ["Работа и бизнес", "Наука и технологии", "Общество и закон", "Медиа и реклама", "Психология и характер", "Глобальные проблемы"],
    "B2.2": ["Экономика", "Политика и гражданство", "Искусство и литература", "Научные открытия", "Образ жизни", "Язык и общение"],
    "C1": [
        "Академическая лексика",
        "Аргументация и мнение",
        "Общество и изменения",
        "Наука и исследования",
        "Экономика и бизнес",
        "Культура и идентичность",
        "Технологии и будущее",
        "Характер и отношения",
        "Право и политика",
        "Абстрактные понятия",
        "Профессиональное общение",
        "Идиоматика и оттенки смысла",
    ],
    "C2": [
        "Тонкие оттенки значения",
        "Формальный и академический стиль",
        "Литература и риторика",
        "Философия и этика",
        "Глобальные вызовы",
        "Психология и поведение",
        "Редкие и книжные слова",
        "Идиомы и устойчивые выражения",
        "Научный дискурс",
        "Публицистика и критика",
    ],
}

# POS-темы (части речи) — в мобильном это Set, здесь используем set()
POS_TOPICS = {"Существительные", "Прилагательные", "Глаголы", "Наречия", "Служебные и другие"}

POS_RU = {
    "Существительные": "существительные",
    "Прилагательные": "прилагательные",
    "Глаголы": "глаголы",
    "Наречия": "наречия",
    "Служебные и другие": "служебные слова",
}

# Соответствие тем уроков модулям грамматики (адаптировано под немецкие модули)
# Ключевые слова модулей грамматики для сопоставления с темой урока.
TOPIC_GRAMMAR_HINTS: list[dict] = [
    {"topic": re.compile(r"себе|семь|характер|отношени|люди|о себе", re.I), "modules": ["personalpronomen", "sein_praesens", "praesens_weak", "adjectives", "b_adj", "b_comp", "alphabet", "praesens"]},
    {"topic": re.compile(r"дом|вещ|одежд|цвет|покуп|магазин|деньг", re.I), "modules": ["noun_gender_endings", "plural_patterns", "articles_definite", "articles_indefinite", "nominative_accusative", "b_articles", "b_quant", "b_nouns", "there", "nouns", "quantity"]},
    {"topic": re.compile(r"еда|напит", re.I), "modules": ["articles_indefinite", "noun_gender_endings", "b_quant", "b_articles", "quantity", "nouns"]},
    {"topic": re.compile(r"путеше|город|транспорт", re.I), "modules": ["praep_akkusativ", "praep_dativ", "wechselpraepositionen", "zeitangaben", "b_past", "b_prep", "b_future", "past", "prepositions", "future"]},
    {"topic": re.compile(r"работ|карьер|бизнес|эконом|профессион", re.I), "modules": ["perfekt_haben_sein", "partizip_ii", "modalverben", "konjunktiv_ii", "passiv", "b_perfect", "b_modals", "b_ing", "perfect", "modals", "infinitive"]},
    {"topic": re.compile(r"уч[её]б|образов|академ|наук", re.I), "modules": ["satzstellung_v2", "fragesatz", "frageworter", "b_questions", "infinitive", "modals", "questions"]},
    {"topic": re.compile(r"хобби|досуг|спорт|здоров", re.I), "modules": ["praesens_strong", "vokalwechsel", "trennbare_verben", "b_ing", "present", "verbs", "infinitive"]},
    {"topic": re.compile(r"новост|сми|медиа|реклам|публицист", re.I), "modules": ["passiv", "konjunktiv_ii", "indirekt", "b_passive", "b_reported", "passive", "perfect"]},
    {"topic": re.compile(r"прошл|опыт", re.I), "modules": ["perfekt_haben_sein", "partizip_ii", "praeteritum", "b_past", "b_perfect", "past", "perfect"]},
    {"topic": re.compile(r"будущ|план", re.I), "modules": ["futur", "modalverben", "b_future", "b_cond", "future", "modals"]},
    {"topic": re.compile(r"обществ|закон|полит|глобальн|право", re.I), "modules": ["passiv", "konjunktiv_ii", "relativsaetze", "b_passive", "b_cond", "b_relative", "passive", "clauses"]},
    {"topic": re.compile(r"фразов|идиом|выражен", re.I), "modules": ["trennbare_verben", "b_phrasal", "phrasal"]},
]


def pos_topic_title(topic: str, part: int, parts: int) -> str:
    """Название для POS-темы (аналог posTopicTitle из мобильного)."""
    base = f"Лексика: {POS_RU.get(topic, topic.lower())}"
    return f"{base} · часть {part}" if parts > 1 else base


def chunk(lst: list, size: int) -> list[list]:
    """Разбить список на куски заданного размера."""
    return [lst[i:i + size] for i in range(0, len(lst), size)]


# ---------------------------------------------------------------------------
# split_into_lessons — полная копия логики из мобильного lessonBuilder.ts
# ---------------------------------------------------------------------------

@dataclass
class Draft:
    title: str
    subtitle: str = ""
    words: list = field(default_factory=list)


def split_into_lessons(level: str, words: list) -> list[Draft]:
    """Разбить слова уровня на черновики уроков по темам (аналог splitIntoLessons)."""
    drafts: list[Draft] = []
    themed: dict[str, list] = defaultdict(list)
    rest: list = []
    pos_groups: dict[str, list] = defaultdict(list)

    for w in words:
        topic = (getattr(w, "topic_id", "") or "").strip()
        if not topic:
            rest.append(w)
        elif topic in POS_TOPICS:
            pos_groups[topic].append(w)
        else:
            themed[topic].append(w)

    # Маленькие темы объединяем в «Разное».
    misc: list = []
    topics_sorted = sorted(themed.items(), key=lambda x: -len(x[1]))
    for topic, word_list in topics_sorted:
        if len(word_list) < MIN_TOPIC_SIZE:
            misc.extend(word_list)
            continue
        # Используем размер TARGET_LESSON_SIZE, но если список почти влезает — не разбиваем
        size = TARGET_LESSON_SIZE if len(word_list) > TARGET_LESSON_SIZE + 5 else len(word_list)
        parts = chunk(word_list, size)
        for i, part in enumerate(parts):
            title = f"{topic} · часть {i + 1}" if len(parts) > 1 else topic
            drafts.append(Draft(title=title, subtitle=f"Тема: {topic}", words=part))

    if misc:
        misc_parts = chunk(misc, TARGET_LESSON_SIZE)
        for i, part in enumerate(misc_parts):
            title = f"Разные темы · часть {i + 1}" if len(misc_parts) > 1 else "Разные темы"
            drafts.append(Draft(title=title, words=part))

    for topic, word_list in pos_groups.items():
        parts = chunk(word_list, TARGET_LESSON_SIZE)
        for i, part in enumerate(parts):
            drafts.append(Draft(title=pos_topic_title(topic, i + 1, len(parts)), words=part))

    # Слова без темы (C1–C2): уроки по ~30 слов с названиями открытой программы.
    if rest:
        names = OPEN_TOPICS.get(level) or OPEN_TOPICS.get(f"{level}.1") or OPEN_TOPICS.get("B1") or ["Тематический урок"]
        count = max(1, (len(rest) + TARGET_LESSON_SIZE - 1) // TARGET_LESSON_SIZE)
        size = (len(rest) + count - 1) // count
        rest_parts = chunk(rest, size)
        for i, part in enumerate(rest_parts):
            name = names[i % len(names)]
            round_num = i // len(names)
            title = f"{name} · {round_num + 1}" if round_num else name
            drafts.append(Draft(title=title, subtitle="Тематический урок", words=part))

    return drafts


# ---------------------------------------------------------------------------
# Грамматика: загрузка и выбор
# ---------------------------------------------------------------------------

def load_grammar_lessons(plugin) -> list[dict]:
    """Загрузить все грамматические уроки плагина из JSON."""
    engine = plugin.get_grammar_engine()
    all_lessons = []
    for level_info in engine.levels():
        cefr = level_info["code"]
        summaries = engine.lesson_summaries(cefr)
        for summary in summaries:
            lesson = engine.lesson(summary["id"])
            if lesson:
                lesson["_cefr"] = cefr
                all_lessons.append(lesson)
    return all_lessons


def grammar_pool(level: str, rows: list[dict]) -> list[dict]:
    """Фильтр грамматических уроков по уровню (аналог grammarPool из мобильного)."""
    # Базовый уровень: A1, A2, B1, B2, C1, C2
    base_map = {
        "A1": "A1", "A2": "A2",
        "B1": "B1", "B1.1": "B1", "B1.2": "B1",
        "B2": "B2", "B2.1": "B2", "B2.2": "B2",
        "C1": "C1", "C2": "C2",
    }
    base = base_map.get(level, level)
    half = 0
    if level.endswith(".2"):
        half = 2
    elif level.endswith(".1"):
        half = 1

    pool = [g for g in rows if (g.get("_cefr", "") or "").upper().startswith(base)]
    if half and len(pool) > 2:
        mid = (len(pool) + 1) // 2
        pool = pool[:mid] if half == 1 else pool[mid:]
    return pool


def pick_grammar(draft: Draft, pool: list[dict], cursor: int, n: int = GRAMMAR_PER_LESSON) -> tuple[list[dict], int]:
    """Выбрать n грамматических уроков для данного урока (аналог pickGrammar из мобильного)."""
    if not pool:
        return [], cursor

    # Ищем подсказку по теме
    hint = None
    for h in TOPIC_GRAMMAR_HINTS:
        if h["topic"].search(draft.title):
            hint = h
            break

    picked: list[dict] = []
    if hint:
        for g in pool:
            if len(picked) >= n:
                break
            if g.get("topics", []) and any(m in g.get("topics", []) for m in hint["modules"]):
                picked.append(g)

    # Добираем из курсора
    c = cursor
    while len(picked) < n and c < cursor + len(pool):
        g = pool[c % len(pool)]
        if g not in picked:
            picked.append(g)
        c += 1

    return picked[:n], c


# ---------------------------------------------------------------------------
# Глаголы, фразовые глаголы, словообразование — загрузка из локальных JSON
# ---------------------------------------------------------------------------

def load_verbs_pool(level: str) -> list[dict]:
    """Загрузить глаголы для уровня (frequent_1000 + irregular, отфильтрованные по CEFR)."""
    verbs = []

    # frequent_1000.json
    freq_path = DATA_DIR / "verbs" / "frequent_1000.json"
    if freq_path.exists():
        with open(freq_path, encoding="utf-8") as f:
            data = json.load(f)
            for v in data.get("verbs", []):
                v_level = (v.get("cefr") or "").upper()
                if v_level == level or (level in ("B1.1", "B1.2") and v_level == "B1") or (level in ("B2.1", "B2.2") and v_level == "B2"):
                    verbs.append(v)

    # irregular.json
    irr_path = DATA_DIR / "verbs" / "irregular.json"
    if irr_path.exists():
        with open(irr_path, encoding="utf-8") as f:
            data = json.load(f)
            for v in data.get("verbs", []):
                v_level = (v.get("cefr") or "").upper()
                if v_level == level or (level in ("B1.1", "B1.2") and v_level == "B1") or (level in ("B2.1", "B2.2") and v_level == "B2"):
                    verbs.append(v)

    # Сортируем по частотности (rank)
    verbs.sort(key=lambda v: v.get("rank", 10**9))
    return verbs


def verb_to_item(v: dict) -> dict:
    """Конвертировать глагол в формат элемента урока (12 времен)."""
    return {
        "key": f"v:{v.get('lemma', '')}",
        "kind": "verb",
        "lemma": v.get("lemma", ""),
        "translation": v.get("ru", [""])[0] if v.get("ru") else "",
        "v2": v.get("v2", ""),
        "v3": v.get("v3", ""),
        "s": v.get("s", ""),
        "ing": v.get("ing", ""),
        "irregular": v.get("irregular", False),
        "cefr": v.get("cefr", ""),
        "level": v.get("cefr", ""),
        "rank": v.get("rank", 0),
    }


def verbs_for_lesson(pool: list[dict], total_lessons: int, lesson_index: int) -> list[dict]:
    """Распределить глаголы по урокам (аналог verbsForLesson из мобильного)."""
    if not total_lessons or not pool:
        return []
    if len(pool) >= total_lessons * 5:
        size = min(8, (len(pool) + total_lessons - 1) // total_lessons)
        start = (lesson_index * len(pool)) // total_lessons
        end = min(len(pool), max(start + size, ((lesson_index + 1) * len(pool)) // total_lessons))
        return pool[start:min(end, start + 8)]
    size = min(len(pool), VERBS_PER_LESSON)
    start = (lesson_index * len(pool)) // total_lessons
    out = []
    for k in range(size):
        out.append(pool[(start + k) % len(pool)])
    return out


def load_phrasal_pool(level: str) -> list[dict]:
    """Загрузить фразовые глаголы для уровня из phrasal_verbs.json."""
    path = DATA_DIR / "phrasal_verbs.json"
    if not path.exists():
        return []

    with open(path, encoding="utf-8") as f:
        data = json.load(f)

    base = level.replace(".1", "").replace(".2", "")
    items = []
    for verb_entry in data.get("verbs", []):
        base_verb = verb_entry.get("verb", "")
        verb_ru = verb_entry.get("ru", "")
        for entry in verb_entry.get("entries", []):
            entry_level = (entry.get("level") or "").upper()
            if entry_level == base or (base == "B1" and not entry.get("level")):
                items.append({
                    "key": f"p:{entry.get('id', '')}",
                    "kind": "phrasal",
                    "sourceId": entry.get("id", ""),
                    "label": entry.get("phrase", ""),
                    "translation": entry.get("meaning_ru", ""),
                    "detail": f"{base_verb} — {verb_ru}",
                    "level": entry_level,
                    "examples": [{"en": ex.get("en", ""), "ru": ex.get("ru", "")} for ex in entry.get("examples", [])],
                })
    return items


def load_formation_pool(level: str) -> list[dict]:
    """Загрузить словообразование для уровня из word_formation.json."""
    path = DATA_DIR / "word_formation.json"
    if not path.exists():
        return []

    with open(path, encoding="utf-8") as f:
        data = json.load(f)

    base = level.replace(".1", "").replace(".2", "")
    items = []
    for entry in data.get("entries", []):
        entry_level = (entry.get("level") or "").upper()
        if entry_level == base:
            items.append({
                "key": f"f:{entry.get('id', '')}",
                "kind": "formation",
                "sourceId": entry.get("id", ""),
                "label": f"{entry.get('base', '')} → {entry.get('derived', '')}" if entry.get("base") and entry.get("derived") else entry.get("derived", entry.get("id", "")),
                "translation": entry.get("meaning_ru", ""),
                "detail": " · ".join(filter(None, [entry.get("affix", ""), entry.get("rule", "")])),
                "ipa": entry.get("ipa", ""),
                "level": entry_level,
                "examples": [{"en": entry.get("example_en", ""), "ru": entry.get("example_ru", "")}] if entry.get("example_en") else [],
            })
    return items


def distribute(items: list, total_lessons: int, lesson_index: int) -> list:
    """Распределить элементы по урокам по модулю (аналог distribute из мобильного)."""
    if not total_lessons:
        return []
    return [items[k] for k in range(lesson_index, len(items), total_lessons)]


# ---------------------------------------------------------------------------
# Конвертеры WordEntry -> элемент урока
# ---------------------------------------------------------------------------

def word_to_item(word: WordEntry, lang: str = "ru") -> dict:
    """Конвертировать WordEntry в формат элемента урока."""
    translations = getattr(word, "translations", {}) or {}
    ru_values = [v for v in (translations.get("ru") or []) if v]
    en_values = [v for v in (translations.get("en") or []) if v]

    return {
        "key": f"w:{word.slug}",
        "kind": "word",
        "wordId": getattr(word, "id", None),
        "slug": word.slug,
        "label": word.lemma,
        "ipa": getattr(word, "ipa", ""),
        "translation": ", ".join(ru_values[:3]) if ru_values else (", ".join(en_values[:3]) if en_values else ""),
        "pos": word.pos,
        "topic": getattr(word, "topic_id", ""),
        "level": word.cefr_level,
        "rank": word.frequency_rank,
        "freqTag": word.frequency_band,
        "examples": [
            {"en": ex.text, "ru": ex.translation}
            for ex in getattr(word, "examples", [])
            if ex.text
        ],
    }


def grammar_to_item(lesson: dict, lang: str = "ru") -> dict:
    """Конвертировать грамматический урок в формат элемента."""
    return {
        "key": f"g:{lesson.get('id', '')}",
        "kind": "grammar",
        "sourceId": lesson.get("id"),
        "label": f"{lesson.get('order', '')}. {lesson.get('title', '')}",
        "detail": lesson.get("subtitle", ""),
        "level": lesson.get("_cefr", ""),
        "topic": lesson.get("topics", [None])[0],
        "drillCount": len(lesson.get("drills", [])),
        "minutes": lesson.get("minutes", 10),
    }


# ---------------------------------------------------------------------------
# Основная сборка карты уровня
# ---------------------------------------------------------------------------

def build_level_curriculum(
    plugin,
    vocab_source,
    level: str,
    verbs_pool: list[dict] | None = None,
    phrasal_pool: list[dict] | None = None,
    formation_pool: list[dict] | None = None,
) -> LevelCurriculum:
    """Построить карту уровня (аналог buildLevel из мобильного)."""
    # 1. Загрузить слова уровня из vocab
    word_slugs = vocab_source.get_slugs_by_cefr(level)
    words = [vocab_source.get_word(slug) for slug in word_slugs]
    words = [w for w in words if w is not None]

    # 2. Разбить на уроки по темам (точная копия мобильной логики)
    drafts = split_into_lessons(level, words)

    # 3. Загрузить грамматику и отфильтровать по уровню
    grammar_lessons = load_grammar_lessons(plugin)
    pool = grammar_pool(level, grammar_lessons)

    # 4. Выбрать грамматику для каждого урока
    cursor = 0
    grammar_per_lesson = []
    for draft in drafts:
        picked, cursor = pick_grammar(draft, pool, cursor)
        grammar_per_lesson.append(picked)

    # 5. Глаголы для уровня
    if verbs_pool is None:
        verbs_pool = load_verbs_pool(level)

    # 6. Фразовые глаголы
    if phrasal_pool is None:
        phrasal_pool = load_phrasal_pool(level)

    # 7. Словообразование
    if formation_pool is None:
        formation_pool = load_formation_pool(level)

    # 8. Собрать уроки
    n = len(drafts)
    lessons: list[Lesson] = []

    for i, draft in enumerate(drafts):
        lesson_id = f"{level}-L{i + 1}"
        freq_words = sorted(draft.words, key=lambda w: w.frequency_rank or 10**9)

        blocks: list[LessonBlock] = [
            LessonBlock(
                id=f"{lesson_id}:words",
                kind="words",
                title=BLOCK_TITLES["words"],
                items=[word_to_item(w) for w in draft.words],
            ),
            LessonBlock(
                id=f"{lesson_id}:frequency",
                kind="frequency",
                title=BLOCK_TITLES["frequency"],
                items=[word_to_item(w) for w in freq_words],
            ),
            LessonBlock(
                id=f"{lesson_id}:grammar",
                kind="grammar",
                title=BLOCK_TITLES["grammar"],
                items=[grammar_to_item(g) for g in grammar_per_lesson[i]],
            ),
            LessonBlock(
                id=f"{lesson_id}:verbs",
                kind="verbs",
                title=BLOCK_TITLES["verbs"],
                items=[verb_to_item(v) for v in verbs_for_lesson(verbs_pool, n, i)],
            ),
            LessonBlock(
                id=f"{lesson_id}:phrasal",
                kind="phrasal",
                title=BLOCK_TITLES["phrasal"],
                items=distribute(phrasal_pool, n, i),
            ),
            LessonBlock(
                id=f"{lesson_id}:formation",
                kind="formation",
                title=BLOCK_TITLES["formation"],
                items=distribute(formation_pool, n, i),
            ),
        ]

        lessons.append(Lesson(
            id=lesson_id,
            level=level,
            index=i + 1,
            title=draft.title,
            subtitle=draft.subtitle,
            blocks=blocks,
        ))

    return LevelCurriculum(
        level=level,
        title=LEVEL_TITLES.get(level, level),
        lessons=lessons,
    )


def get_level_curriculum(
    plugin,
    vocab_source,
    level: str,
    verbs_loader: Callable[[], list[dict]] | None = None,
    phrasal_loader: Callable[[], list[dict]] | None = None,
    formation_loader: Callable[[], list[dict]] | None = None,
) -> LevelCurriculum:
    """Получить карту уровня (с загрузкой данных)."""
    verbs_pool = verbs_loader() if verbs_loader else None
    phrasal_pool = phrasal_loader() if phrasal_loader else None
    formation_pool = formation_loader() if formation_loader else None

    return build_level_curriculum(
        plugin, vocab_source, level,
        verbs_pool, phrasal_pool, formation_pool
    )