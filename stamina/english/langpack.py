"""Язык отсека «Английский»: одна вёрстка — разные языки.

Экран английского (stamina.english.screen.EnglishScreen) — образец для всех языков
отсека «Иностранные языки». Всё, что зависит от языка, собрано здесь, в LangPack:
словарь, наборы CEFR, частотные наборы, файл прогресса, голос и распознавание речи,
вкладки хаба «Наборы» и грамматика. Страницы берут язык из ctx.lang (см. of()),
а у английского всё остаётся как было.

Формат записей словаря общий: поле предложения "en" значит «текст на изучаемом языке»
(историческое имя из английского отсека), "ru" — перевод.
"""
from __future__ import annotations

from stamina.i18n import t

import copy
import threading
from collections import Counter
from dataclasses import dataclass, field
from pathlib import Path
from typing import Any, Callable

#: Языки с вёрсткой английского (код плагина stamina/languages/plugins/<code>).
PLUGIN_LANGS = ("de", "es", "it", "fr")

#: Названия уровней CEFR. У английского B1/B2 разбиты на два набора (cefr.LEVELS),
#: у остальных языков — целые уровни A1–C2.
LEVEL_NAMES = {
    "A1": t("A1 · ВЫЖИВАНИЕ"),
    "A2": t("A2 · БЫТ"),
    "B1": t("B1 · ПОРОГ"),
    "B2": t("B2 · СВОБОДНО"),
    "C1": t("C1 · ПРОДВИНУТЫЙ"),
    "C2": t("C2 · МАСТЕРСТВО"),
}
#: Фраза проверки голоса на языке отсека (настройки → «Проверить голос»).
VOICE_TEST = {
    "de": "Hallo, Pilot. Alle Systeme sind bereit.",
    "es": "Hola, piloto. Todos los sistemas están listos.",
    "it": "Ciao, pilota. Tutti i sistemi sono pronti.",
    "fr": "Bonjour, pilote. Tous les systèmes sont prêts.",
}
LEVEL_DIFF = {"A1": "easy", "A2": "easy", "B1": "medium", "B2": "medium", "C1": "tricky", "C2": "tricky"}


@dataclass
class LangPack:
    code: str                                   # en / de / es / it / fr
    title: str                                  # «АНГЛИЙСКИЙ», «НЕМЕЦКИЙ»…
    flag: str
    culture: str                                # культура голоса Windows (de-* …); у en пусто
    all_sets: list                              # частотные наборы: (id, лимит, имя, подпись, код)
    hub_tabs: tuple                             # вкладки хаба «Наборы»
    std_hint: str                               # подсказка вкладки «СТАНДАРТ» («» — по кодам наборов)
    cefr: Any                                   # источник наборов CEFR (модуль english.cefr или PluginCefr)
    make_vocab: Callable[[], Any]
    make_progress: Callable[[Any], Any]
    make_asr: Callable[[], Any]
    voice_test: str = "Hello, pilot. All systems are ready."   # фраза кнопки «🔊 ТЕСТ»
    plugin: Any = None                          # LanguagePlugin (нет у en)
    extra: dict = field(default_factory=dict)

    @property
    def is_english(self) -> bool:
        return self.code == "en"

    @property
    def sets(self) -> list:
        """Частотные наборы, в которых есть слова (у языка полоса «сверх 20К» может быть пустой)."""
        bands = getattr(self.cefr, "bands", None)
        if bands is None:
            return self.all_sets
        have = bands()
        return [s for s in self.all_sets if s[0] in have] or self.all_sets

    @property
    def short(self) -> str:
        """Код языка для подписей: EN, DE…"""
        return self.code.upper()


# -- наборы CEFR поверх словаря языка -------------------------------------------------
class PluginCefr:
    """Тот же интерфейс, что у модуля stamina.english.cefr, но над общей базой слов языка.

    Данные не копируются и новых баз нет: слова берутся из источника, которым пользуется
    весь отсек языков, — plugin.load_vocab() (учебные vocab_<lv>.json плагина и, если есть,
    общая база Kaikki data/vocab_sources/kaikki/vocab.sqlite). Здесь — только адаптер:
    уровень CEFR языка = набор cefr-a1 … cefr-c2, слово → запись словаря английского отсека.
    """

    MAX_SENTENCES = 5
    MIN_SENTENCES = 1
    BLOCK_SIZE = 50
    UNKNOWN_SOURCE = "unknown"
    UNKNOWN_LICENSE = "unknown"

    def __init__(self, plugin) -> None:
        self.plugin = plugin
        self.code = plugin.code
        self.folder = Path(__file__).resolve().parents[1] / "languages" / "plugins" / plugin.code
        levels = list(plugin.cefr_levels)
        self.LEVELS = [(lv, LEVEL_NAMES.get(lv, lv), LEVEL_DIFF.get(lv, "medium")) for lv in levels]
        self.LEVEL_TITLE = {lv: title for lv, title, _d in self.LEVELS}
        self.LEVEL_DIFF = {lv: diff for lv, _t, diff in self.LEVELS}
        self.SET_ID = {lv: f"cefr-{lv.lower().replace('.', '-')}" for lv in self.LEVEL_TITLE}
        self._source = None
        self._lock = threading.Lock()
        self._entries: dict[str, list] = {}
        self._cache: dict[str, list[dict]] = {}

    # -- источник слов ------------------------------------------------------------------
    def source(self):
        """VocabSource языка (загружается один раз; первый вызов — из фонового потока словаря)."""
        with self._lock:
            if self._source is None:
                self._source = self.plugin.load_vocab()
            return self._source

    def entries(self, level: str) -> list:
        """Слова уровня (WordEntry) в порядке изучения: по частоте, затем по алфавиту."""
        if level not in self.LEVEL_TITLE:
            return []
        hit = self._entries.get(level)
        if hit is None:
            src = self.source()
            words = [src.get_word(slug) for slug in src.get_slugs_by_cefr(level)]
            hit = sorted((w for w in words if w is not None and w.lemma),
                         key=lambda w: (w.frequency_rank or 10 ** 9, w.lemma.casefold()))
            self._entries[level] = hit
        return hit

    def available(self) -> list[str]:
        return [lv for lv in self.LEVEL_TITLE if self.entries(lv)]

    def load(self, level: str) -> dict | None:
        """Описание набора в формате english.cefr.load: имя, источник, слова."""
        words = self.entries(level)
        if not words:
            return None
        names = Counter(w.source for w in words if w.source)
        name = names.most_common(1)[0][0] if names else self.UNKNOWN_SOURCE
        main = {"name": name, "license": _license_of(name)}
        return {"id": self.SET_ID[level], "level": level, "name": self.LEVEL_TITLE[level],
                "source": main, "sources": {}, "words": words}

    def bands(self) -> set[str]:
        """Частотные полосы (goethe-a1 …), у слов которых есть хотя бы один пример."""
        out: set[str] = set()
        for lv in self.available():
            for w in self.prepared_view(lv):
                out.update(s for s in w["sets"][1:])
        return out

    # -- записи словаря ---------------------------------------------------------------
    def record(self, entry, level: str | None = None, order: int = 0, source: dict | None = None) -> dict | None:
        level = level if level in self.LEVEL_TITLE else (entry.cefr_level if entry.cefr_level in self.LEVEL_TITLE
                                                         else self.LEVELS[0][0])
        src = source or {"name": entry.source or self.UNKNOWN_SOURCE, "license": _license_of(entry.source or "")}
        rec = word_record(entry, level=level, set_id=self.SET_ID[level], order=order, source=src,
                          diff=self.LEVEL_DIFF.get(level, "medium"), max_sent=self.MAX_SENTENCES)
        if rec is None or len(rec["sentences"]) < self.MIN_SENTENCES:
            return None                     # без единого примера карточку не показываем (как у en)
        return rec

    def prepared_view(self, level: str) -> list[dict]:
        """Записи уровня из кэша. ТОЛЬКО ЧТЕНИЕ (копия — prepared())."""
        hit = self._cache.get(level)
        if hit is None:
            data = self.load(level) or {}
            out = []
            for idx, entry in enumerate(data.get("words") or []):
                rec = self.record(entry, level, idx, data.get("source"))
                if rec is not None:
                    out.append(rec)
            hit = self._cache[level] = out
        return hit

    def prepared(self, level: str) -> list[dict]:
        return copy.deepcopy(self.prepared_view(level))

    def slugs(self, level: str) -> list[str]:
        return [w["slug"] for w in self.prepared_view(level)]

    def is_warm_level(self, level: str) -> bool:
        return level in self._cache

    def is_warm(self) -> bool:
        return all(self.is_warm_level(lv) for lv in self.available())

    def merge_into(self, vocab, level: str) -> int:
        from . import cefr as en_cefr
        return en_cefr.merge_records(vocab, self.prepared(level), self.MAX_SENTENCES)

    def merge_available(self, vocab) -> list[str]:
        done = []
        for lv in self.available():
            self.merge_into(vocab, lv)
            done.append(lv)
        return done

    def stats(self, level: str) -> tuple[int, int]:
        words = self.entries(level)
        return len(words), sum(len(w.examples or []) for w in words)

    def blocks(self, level: str, size: int | None = None) -> list[list[dict]]:
        size = size or self.BLOCK_SIZE
        ws = self.prepared(level)
        return [ws[i:i + size] for i in range(0, len(ws), size)]


def _license_of(text: str) -> str:
    for lic in ("CC BY-SA 4.0", "CC BY 2.0 FR", "CC BY 4.0", "CC0", "PD"):
        if lic in text:
            return lic
    return "unknown"


_POS = {"det": "determiner", "pron": "pronoun", "prep": "preposition", "conj": "conjunction",
        "adj": "adjective", "adv": "adverb", "n": "noun", "v": "verb", "intj": "interjection",
        "num": "numeral", "part": "particle"}


def word_record(entry, *, level: str, set_id: str, order: int, source: dict, diff: str,
                max_sent: int = 5) -> dict | None:
    """Слово общей базы языка (WordEntry) → запись словаря в формате Vocab английского отсека."""
    lemma = (entry.lemma or "").strip()
    if not lemma:
        return None
    sents: list[dict] = []
    seen: set[str] = set()
    for ex in entry.examples or []:
        text = (ex.text or "").strip()
        if not text or text.lower() in seen:
            continue
        seen.add(text.lower())
        sents.append({"en": text, "ru": (ex.translation or "").strip(),
                      "source": ex.source or "unknown", "license": _license_of(ex.source or "")})
        if len(sents) >= max_sent:
            break
    # перевод: русский, иначе английский глосс — как показывал прежний экран (sqlite_vocab.glosses)
    trs = entry.translations or {}
    # (интерфейс английский — сначала английский); на другие языки переводит glossing
    from stamina import i18n
    tr, gloss_lang = [], ""
    for code in ("en", "ru") if i18n.language() == "en" else ("ru", "en"):
        tr = [x for x in (trs.get(code) or []) if x]
        if tr:
            gloss_lang = code
            break
    pos = (entry.pos or "noun").lower()
    pos = _POS.get(pos, pos)
    morph = entry.morphology
    german = getattr(morph, "german", None) if morph else None
    band = entry.frequency_band or ""
    return {
        "word": lemma,
        "slug": entry.slug or lemma.lower(),
        "pos": pos,
        "pos_all": [pos],
        "ru": "; ".join(str(x) for x in tr[:3]),
        "gloss_lang": gloss_lang,
        "ipa": entry.ipa or "",
        "respelling": entry.respelling or "",
        "definition": "",
        "senses": [],
        "sentences": sents,
        "sets": [set_id] + ([band] if band else []),
        "level": level,
        "cefr_level": level,
        "cefr_order": order,
        "difficulty": diff,
        "source": source,
        "license": source.get("license", "unknown"),
        "rank": 0,
        "freq_rank": int(entry.frequency_rank or 0),
        "gender": (getattr(morph, "gender", None) or "") if morph else "",
        "article": (getattr(german, "article_sg", "") or "") if german else "",
        "topic": "",
        "topic_en": "",
        "gaps": [] if len(sents) >= max_sent else ["sentences"],
    }


# -- словарь языка ------------------------------------------------------------------
def plugin_vocab_class():
    from .vocab import Vocab

    class PluginVocab(Vocab):
        """Словарь языка для экрана — вид на общую базу слов языка (см. PluginCefr.source()).

        Все уровни CEFR; частотные наборы — по метке полосы (goethe-a1 …). Поиск сканера,
        если в базе есть слово вне учебных уровней (общая база Kaikki), добирает его оттуда."""

        def __init__(self, cefr: PluginCefr, lang: str = "") -> None:
            super().__init__()
            self.cefr = cefr
            self.lang = lang

        def load(self) -> None:
            try:
                words: dict[str, dict] = {}
                for lv in self.cefr.available():
                    for rec in self.cefr.prepared(lv):
                        cur = words.get(rec["slug"])
                        if cur is None:
                            words[rec["slug"]] = rec
                        else:                       # слово в двух уровнях — одна карточка
                            for s in rec["sets"]:
                                if s not in cur["sets"]:
                                    cur["sets"].append(s)
                recs = list(words.values())
                # rank — частотный ранг (порядок частотных наборов); слова без ранга — в конец
                recs.sort(key=lambda r: (r["freq_rank"] or 10 ** 9, r["cefr_level"], r["cefr_order"]))
                for i, r in enumerate(recs, 1):
                    r["rank"] = i
                    self._normalize_rec(r)
                self._install(recs, f"{self.cefr.folder} [{', '.join(self.cefr.available())}]", lazy=False)
            except Exception as exc:  # noqa: BLE001
                self.error = f"{type(exc).__name__}: {exc}"
                self.ready = True

        def search(self, q: str, extra=None, limit: int = 8) -> list[dict]:
            res = super().search(q, extra=extra, limit=limit)
            if len(res) >= limit or len((q or "").strip()) < 2:
                return res
            have = {w["slug"] for w in res}
            try:
                found = self.cefr.source().search(q.strip())
            except Exception:  # noqa: BLE001 — база недоступна: остаются свои результаты
                return res
            for entry in found:
                if len(res) >= limit:
                    break
                if entry.slug in have:
                    continue
                cur = self.get(entry.slug)
                if cur is None:
                    rec = self.cefr.record(entry)
                    if rec is None:
                        continue
                    rec["rank"] = self.next_rank()
                    self.add_record(rec)
                    cur = self.get(entry.slug)
                if cur is not None:
                    res.append(cur)
                    have.add(entry.slug)
            return res

    return PluginVocab


# -- прогресс языка -----------------------------------------------------------------
def plugin_progress_class():
    from stamina.languages.core.progress import LanguageProgress
    from .progress import Progress

    class LangProgress(Progress):
        """Прогресс языка в том же файле, что вёл прежний экран: <папка пилота>/lang_<code>.json.

        Формат файла общий с английским; карточки прежнего формата (ease_factor/due_date)
        переводятся в формат SM-2 английского при загрузке, грамматика — уроки по id.
        """

        def __init__(self, path: Path, lang_code: str, sets: list, app=None) -> None:
            self.lang_code = lang_code
            self._sets = [s[0] for s in sets]
            super().__init__(path=path, app=app)

        def _load(self) -> dict:
            d = super()._load()
            d["lang_code"] = self.lang_code
            for slug, c in list(d["cards"].items()):
                if isinstance(c, dict) and "due" not in c:
                    d["cards"][slug] = _card_from_old(slug, c)
            cs = d["settings"].get("current_set")
            if self._sets and cs not in self._sets and not str(cs).startswith("cefr-"):
                d["settings"]["current_set"] = self._sets[0]
            return d

        # грамматика языка — уроки по id (как вёл прежний экран; см. languages.grammar_page)
        record_grammar = LanguageProgress.record_grammar
        grammar_done = LanguageProgress.grammar_done
        grammar_summary = LanguageProgress.grammar_summary
        grammar_done_count = LanguageProgress.grammar_done_count
        grammar_last_lesson = LanguageProgress.grammar_last_lesson

    return LangProgress


def _card_from_old(slug: str, c: dict) -> dict:
    from . import sm2
    card = sm2.new_card(slug)
    card["ef"] = float(c.get("ease_factor", 2.5) or 2.5)
    card["interval"] = int(c.get("interval", 0) or 0)
    card["reps"] = int(c.get("repetitions", 0) or 0)
    card["due"] = c.get("due_date") or card["due"]
    card["last"] = c.get("last_review")
    card["created"] = c.get("last_review") or c.get("due_date") or card["created"]
    return card


# -- сборка паков ---------------------------------------------------------------------
_PACKS: dict[str, LangPack] = {}


def english() -> LangPack:
    pack = _PACKS.get("en")
    if pack is None:
        from . import cefr
        from .asr import ASR
        from .progress import Progress
        from .vocab import SETS, Vocab
        pack = LangPack(
            code="en", title=t("АНГЛИЙСКИЙ"), flag="🇬🇧", culture="", all_sets=list(SETS),
            hub_tabs=("std", "cefr", "verbs", "book"),
            std_hint=t("частотные наборы: 1000 · 3000 · 10 000 · 20 000"),
            cefr=cefr, make_vocab=Vocab, make_progress=lambda app: Progress(app=app), make_asr=ASR)
        _PACKS["en"] = pack
    return pack


def get(code: str | None) -> LangPack:
    """Пак языка по коду; неизвестный код — английский (так ведут себя старые контексты)."""
    code = (code or "en").lower()
    if code == "en":
        return english()
    pack = _PACKS.get(code)
    if pack is not None:
        return pack
    from stamina.languages.core import get_registry
    reg = get_registry()
    plugin = reg.get(code)
    if plugin is None:
        reg.discover()
        plugin = reg.get(code)
    if plugin is None:
        raise KeyError(code)
    pack = _plugin_pack(plugin)
    _PACKS[code] = pack
    return pack


def _plugin_pack(plugin) -> LangPack:
    from stamina.languages import speech
    code = plugin.code
    cefr = PluginCefr(plugin)
    sets = [(fs.id, fs.size, fs.name_en, fs.name_target, fs.short_code) for fs in plugin.freq_sets]
    vocab_cls = plugin_vocab_class()
    progress_cls = plugin_progress_class()

    def make_progress(app):
        from stamina import pilots
        return progress_cls(pilots.active_dir() / f"lang_{code}.json", code, sets, app=app)

    def make_asr():
        speech.ensure_model(code)
        return speech.asr_for(code)

    return LangPack(
        code=code, title=str(plugin.name_target).upper(), flag=plugin.flag_emoji,
        culture=speech.culture_for(code), all_sets=sets,
        hub_tabs=("std", "cefr", "book"),           # ГЛАГОЛЫ — пак времён английского, у языка его нет
        std_hint="",
        cefr=cefr, make_vocab=lambda: vocab_cls(cefr, code), make_progress=make_progress,
        make_asr=make_asr, plugin=plugin, voice_test=VOICE_TEST.get(code, ""))


#: «скажи по-…» и название языка в подсказках карточек
SAY_IN = {"en": t("по-английски"), "de": t("по-немецки"), "es": t("по-испански"),
          "it": t("по-итальянски"), "fr": t("по-французски")}
NAME = {"en": t("английский"), "de": t("немецкий"), "es": t("испанский"),
        "it": t("итальянский"), "fr": t("французский")}


def phrase(ctx, en_key: str, generic_key: str, *extra) -> str:
    """Подпись карточки с языком отсека.

    У английского — прежняя фраза (en_key, её переводы уже есть). У остальных — общая фраза
    generic_key: {0} — «по-немецки», {1} — «немецкий», {2} — код (DE), дальше — extra.
    """
    lang = of(ctx)
    if lang.is_english:
        return t(en_key).format(*extra) if extra else t(en_key)
    return t(generic_key).format(SAY_IN.get(lang.code, lang.short), NAME.get(lang.code, lang.short),
                                 lang.short, *extra)


def of(ctx) -> LangPack:
    """Язык экрана/контекста страницы; у старых контекстов без lang — английский."""
    pack = getattr(ctx, "lang", None)
    return pack if isinstance(pack, LangPack) else english()


def for_progress(progress) -> LangPack:
    return get(getattr(progress, "lang_code", "en"))
