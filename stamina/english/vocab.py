"""Словарь: загрузка data/vocab.json (схема DATA_MODEL §1), индексы, поиск, фильтры.

По умолчанию — ленивый режим: лёгкий индекс в RAM, тяжёлые поля (предложения,
определения…) из чанков по запросу. Исходный vocab.json не удаляется; кэш
собирается автоматически в каталоге данных пилота (см. vocab_lazy.py).
"""
from __future__ import annotations

from stamina.i18n import t

import gzip
import json
import os
import random
import threading

from . import glossing, paths
from . import vocab_lazy as vlazy
from .textutil import lev

SETS = [
    ("top-1000", 1000, "Essential 1000", t("ФУНДАМЕНТ"), "S-1000"),
    ("top-3000", 3000, "Core 3000", t("РАЗГОВОРНЫЙ"), "S-3000"),
    ("top-10000", 10000, "Advanced 10 000", t("СВОБОДНЫЙ"), "S-10K"),
    ("top-20000", 20000, "Master 20 000", t("КАК НОСИТЕЛЬ"), "S-20K"),
    # тематический набор (не по частоте wordfreq) — IT-английский для собеседований
    ("dev-interview", 0, "IT Interview", t("СОБЕСЕДОВАНИЕ"), "S-DEV"),
]
SET_LIMIT = {s[0]: s[1] for s in SETS}
THEMATIC_SETS = {"dev-interview"}  # выборка по полю sets[], а не по rank
POS_NORM = {"adj": "adjective", "adv": "adverb", "prep": "preposition", "conj": "conjunction",
            "pron": "pronoun", "n": "noun", "v": "verb"}
POS_FILTER = [("all", t("ВСЕ")), ("noun", t("СУЩ.")), ("verb", t("ГЛАГ.")), ("adjective", t("ПРИЛ.")),
              ("adverb", t("НАРЕЧ.")), ("pronoun", t("МЕСТ.")), ("preposition", t("ПРЕДЛ.")),
              ("conjunction", t("СОЮЗ")), ("other", t("ДРУГОЕ"))]
POS_SHORT = {"noun": "NOUN", "verb": "VERB", "adjective": "ADJ", "adverb": "ADVERB", "pronoun": "PRONOUN",
             "preposition": "PREP", "conjunction": "CONJ", "interjection": "INTERJ", "determiner": "DET"}
DIFF_RU = {"easy": t("ЛЁГКОЕ"), "medium": t("СРЕДНЕЕ"), "tricky": t("ТРУДНОЕ")}
DIFF_ORDER = {"easy": 0, "medium": 1, "tricky": 2}


def _force_full_load() -> bool:
    return os.environ.get("STAR_TYPING_VOCAB_FULL", "").strip() in ("1", "true", "yes")


def _quiet_tr(tr, slug: str) -> str:
    """Перевод для поиска: только готовое, без запросов в сеть по всему словарю."""
    with glossing.quiet():
        return (tr(slug) or "").lower()


class Vocab:
    lang = "en"          # изучаемый язык словаря

    def __init__(self) -> None:
        self.words: list[dict] = []
        self.by_slug: dict[str, dict] = {}
        self.ready = False
        self.error = ""
        self.source = ""
        self.lazy = False
        self._chunk_store: vlazy.ChunkStore | None = None
        self._lock = threading.Lock()

    # -- загрузка в фоне, чтобы не задерживать запуск Star Typing ------------
    def load_async(self, on_done=None) -> None:
        def work():
            self.load()
            if on_done:
                on_done()
        threading.Thread(target=work, daemon=True).start()

    def load(self) -> None:
        path = paths.vocab_file()
        try:
            if _force_full_load() or path == paths.SAMPLE_PATH:
                words, src = self._read_full_sources(path)
                self._install(words, src, lazy=False)
                return

            dev_path = paths.DATA_DIR / "vocab_dev.json"
            extras = [dev_path] if dev_path.exists() else []
            stamp = vlazy.source_stamp(path, extras)
            root = vlazy.cache_root()
            if vlazy.cache_valid(root, stamp):
                light = vlazy.load_index(root)
                store = vlazy.ChunkStore(root)
                words = [vlazy.LazyWord(dict(r), store) for r in light]
                # нормализация pos уже в кэше; на всякий случай для старых кэшей
                for r in words:
                    self._normalize_rec(r)
                src = f"{path} [lazy-index {root.name}]"
                if extras:
                    src += f" + {dev_path.name}"
                self._install(words, src, lazy=True, store=store)
                return

            # Первый раз (или устарел кэш): полный разбор → кэш → в RAM только индекс.
            words_full, src = self._read_full_sources(path)
            try:
                vlazy.build_cache(words_full, stamp, root)
                store = vlazy.ChunkStore(root)
                words = [vlazy.LazyWord(vlazy.light_record(w), store) for w in words_full]
                src = f"{src} [lazy-built {root.name}]"
                self._install(words, src, lazy=True, store=store)
            except Exception:
                # кэш не собрался — работаем как раньше, на полном списке
                self._install(words_full, src, lazy=False)
        except Exception as exc:  # noqa: BLE001
            self.error = f"{type(exc).__name__}: {exc}"
            self.ready = True

    def _install(self, words: list[dict], src: str, *, lazy: bool,
                 store: vlazy.ChunkStore | None = None) -> None:
        words = list(words)
        words.sort(key=lambda w: w["rank"])
        with self._lock:
            self.words = words
            self.by_slug = {w["slug"]: w for w in words}
            self.source = src
            self.lazy = lazy
            self._chunk_store = store
            self.ready = True

    def _read_full_sources(self, path) -> tuple[list[dict], str]:
        if path.suffix == ".gz":
            with gzip.open(path, "rt", encoding="utf-8") as f:
                raw = json.load(f)
        else:
            raw = json.loads(path.read_text(encoding="utf-8"))
        if isinstance(raw, dict):
            raw = raw.get("words", [])
        words = []
        for r in raw:
            if not r.get("word") or not r.get("rank"):
                continue
            self._normalize_rec(r)
            words.append(r)
        # тематический словарь IT / собеседования (отдельный файл)
        dev_path = paths.DATA_DIR / "vocab_dev.json"
        src = str(path)
        if dev_path.exists():
            try:
                dev = json.loads(dev_path.read_text(encoding="utf-8"))
                extra = dev.get("words", dev) if isinstance(dev, dict) else dev
                n_add = 0
                for r in extra:
                    if not r.get("word") or not r.get("rank"):
                        continue
                    self._normalize_rec(r)
                    r.setdefault("sets", ["dev-interview"])
                    if "dev-interview" not in r["sets"]:
                        r["sets"].append("dev-interview")
                    words.append(r)
                    n_add += 1
                if n_add:
                    src = f"{path} + {dev_path.name} ({n_add})"
            except Exception:
                pass
        return words, src

    @staticmethod
    def _normalize_rec(r: dict) -> None:
        r["pos"] = POS_NORM.get((r.get("pos") or "").lower(), (r.get("pos") or "").lower())
        r["pos_all"] = [POS_NORM.get(p, p) for p in (r.get("pos_all") or [r["pos"]]) if p]
        r["slug"] = r.get("slug") or r["word"].lower()
        r["difficulty"] = (r.get("difficulty") or "medium").lower()
        if "sets" in r and not isinstance(r["sets"], list):
            r["sets"] = list(r["sets"]) if r["sets"] else []

    # -- выборки -------------------------------------------------------------
    def in_set(self, set_id: str) -> list[dict]:
        # тематические наборы (dev-interview) — по полю sets[], без фильтра по rank
        if set_id in THEMATIC_SETS:
            return [w for w in self.words if set_id in (w.get("sets") or []) or w.get("level") == set_id]
        # тематические и уровневые наборы — по метке sets[], а не по rank
        if set_id not in SET_LIMIT:
            out = [w for w in self.words if set_id in (w.get("sets") or [])]
            if set_id.startswith("cefr-"):
                out.sort(key=lambda w: (w.get("cefr_order", 9999), w["word"].lower()))
            return out
        lim = SET_LIMIT[set_id]
        out = []
        for w in self.words:
            # тематические IT-слова (rank > 20k) не попадают в частотные наборы
            if w["rank"] > 20000:
                continue
            if w["rank"] > lim:
                break
            out.append(w)
        return out

    # -- добавление слов из наборов CEFR/глаголов (после load) -----------------
    def next_rank(self) -> int:
        """Синтетический ранг для слов вне частотного списка (в частотные наборы не входят)."""
        return 30000 + len(self.words)

    def add_record(self, r: dict) -> bool:
        """Добавить слово в словарь (или влить в существующее). Возвращает True, если новое."""
        if not r.get("word"):
            return False
        r.setdefault("rank", self.next_rank())
        self._normalize_rec(r)
        r.setdefault("sentences", [])
        r.setdefault("sets", [])
        with self._lock:
            cur = self.by_slug.get(r["slug"])
            if cur is not None:
                sets = cur.setdefault("sets", [])
                for s in r.get("sets") or []:
                    if s not in sets:
                        sets.append(s)
                return False
            # новые записи (CEFR и т.п.) уже полные — без ленивой подгрузки
            if not isinstance(r, vlazy.LazyWord):
                r = vlazy.LazyWord(r, None) if self.lazy else r
            self.words.append(r)
            self.by_slug[r["slug"]] = r
        return True

    def get(self, slug: str) -> dict | None:
        return self.by_slug.get(slug)

    def search(self, q: str, extra=None, limit: int = 8) -> list[dict]:
        """Точное → по началу (по частоте) → похожие (Левенштейн ≤ 2). extra(slug) → «мой перевод»."""
        q = q.strip().lower()
        if not q:
            return []
        exact, prefix, ru, fuzzy = [], [], [], []
        for w in self.words:
            lw = w["word"].lower()
            if lw == q:
                exact.append(w)
            elif lw.startswith(q):
                if len(prefix) < limit:
                    prefix.append(w)
            elif extra and q in _quiet_tr(extra, w["slug"]):
                ru.append(w)
        res = exact + prefix + ru
        if len(res) < limit and len(q) >= 4:
            for w in self.words:
                lw = w["word"].lower()
                if abs(len(lw) - len(q)) <= 2 and w not in res:
                    d = lev(lw, q)
                    if d <= 2:
                        fuzzy.append((d, w["rank"], w))
            fuzzy.sort(key=lambda x: (x[0], x[1]))
            res += [x[2] for x in fuzzy]
        return res[:limit]

    def filtered(self, set_id: str, *, query="", status="all", length="all", pos="all", diff="all",
                 sort="random", seed=1, progress=None) -> list[dict]:
        q = query.strip().lower()
        out = []
        for w in self.in_set(set_id):
            if q and q not in w["word"].lower() and not (progress and q in _quiet_tr(progress.tr, w["slug"])):
                continue
            if progress and status != "all":
                known = progress.is_known(w["slug"])
                if status == "known" and not known:
                    continue
                if status == "unknown" and known:
                    continue
                if status == "review" and (known or not progress.has_card(w["slug"])):
                    continue
            n = len(w["word"])
            if length == "short" and n > 4 or length == "mid" and not 5 <= n <= 7 or length == "long" and n < 8:
                continue
            if pos != "all":
                ps = set(w.get("pos_all") or [w["pos"]])
                if pos == "other":
                    if ps & {p for p, _ in POS_FILTER[1:-1]}:
                        continue
                elif pos not in ps:
                    continue
            if diff != "all" and w["difficulty"] != diff:
                continue
            out.append(w)
        if sort == "random":
            random.Random(seed).shuffle(out)
        elif sort == "alpha":
            out.sort(key=lambda w: w["word"].lower())
        elif sort == "difficulty":
            out.sort(key=lambda w: (DIFF_ORDER.get(w["difficulty"], 1), w["rank"]))
        return out

    def sentence_count(self, w: dict) -> int:
        """Число предложений без обязательной подгрузки чанка (если есть n_sentences)."""
        if isinstance(w, vlazy.LazyWord):
            n = dict.get(w, "n_sentences")
        else:
            n = w.get("n_sentences")
        if n is not None:
            return int(n)
        return len(self.sentences(w))

    def sentences(self, w: dict) -> list[dict]:
        if isinstance(w, vlazy.LazyWord):
            w.hydrate()
        s = [x for x in (w.get("sentences") or []) if x.get("en")]
        if not s and w.get("example"):
            s = [{"en": w["example"], "ru": w.get("example_ru"), "context": None, "context_ru": None}]
        return glossing.sentences(s, self.lang)
