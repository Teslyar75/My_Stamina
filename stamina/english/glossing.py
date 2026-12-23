"""Перевод слов и предложений карточек — на языке интерфейса.

В словарях у предложений есть только русский перевод, у слов — русский и местами английский.
Здесь он превращается в перевод на язык интерфейса: пачками через тот же Google, что и UPLINK,
с кэшем навсегда (cache/glosses.json). Пока перевод не пришёл или нет сети, показывается
исходный; когда пришёл — подпись на экране меняется сама (attach).
"""
from __future__ import annotations

import json
import os
import re
import threading
import time
from collections import OrderedDict

from stamina import i18n

BATCH_ITEMS, BATCH_CHARS = 40, 1500
KEEP_PENDING = 160               # помним последние запросы: поиск по всему словарю сеть не займёт
PAUSE, PAUSE_MAX = 0.45, 60.0    # отказ Google — пауза растёт: 2, 4, 8 … 60 с
_CYR = re.compile(r"[А-Яа-яЁё]")

_lock = threading.Condition()
_cache: dict[str, str] | None = None
_pending: "OrderedDict[tuple[str, str, str], None]" = OrderedDict()
_ready: list[tuple[str, str]] = []       # (что было на экране, перевод)
_thread: threading.Thread | None = None
_attached = False
_muted = 0


def online_allowed() -> bool:
    return not os.environ.get("STAR_TYPING_NO_GLOSS_NET")


def _path():
    from stamina.translator import _cache_path
    return _cache_path().with_name("glosses.json")


def _store() -> dict[str, str]:
    global _cache
    if _cache is None:
        try:
            data = json.loads(_path().read_text(encoding="utf-8"))
            _cache = {k: v for k, v in data.items() if isinstance(v, str) and v}
        except (OSError, ValueError, AttributeError):
            _cache = {}
    return _cache


def _key(src: str, dst: str, text: str) -> str:
    return f"{src}|{dst}|{text}"


def source_lang(text: str) -> str:
    return "ru" if _CYR.search(text) else "en"


def cached(text: str, dst: str) -> str:
    """Готовый перевод исходной подписи на dst или "" (сеть не трогаем)."""
    text = " ".join((text or "").split())
    if not text or source_lang(text) == dst:
        return text
    return _store().get(_key(source_lang(text), dst, text), "")


def tr(text: str | None, study: str = "en", src: str = "") -> str:
    """Подпись из словаря → на языке интерфейса; пока перевода нет — она сама."""
    text = (text or "").strip()
    dst = i18n.language()
    if not text or dst == study:          # учит язык интерфейса: переводить не на что
        return text
    line = " ".join(text.split())
    src = src or source_lang(line)
    if src == dst:
        return text
    hit = _store().get(_key(src, dst, line))
    if hit:
        return hit
    if _attached and not _muted and online_allowed():
        with _lock:
            job = (src, dst, line)
            _pending.pop(job, None)
            _pending[job] = None
            while len(_pending) > KEEP_PENDING:
                _pending.popitem(last=False)
            _lock.notify()
        _start()
    return text


def word(rec: dict | None, study: str = "en") -> str:
    """Перевод слова; если в словаре его нет вовсе — переводим само слово."""
    if not rec:
        return ""
    if rec.get("ru"):
        return tr(rec["ru"], study)
    text = str(rec.get("word") or "").strip()
    found = tr(text, study, src=study)
    return "" if found == text else found


class Sentence(dict):
    """Пример из карточки: «ru» читается на языке интерфейса, даже если перевод пришёл позже."""

    study = "en"

    def __getitem__(self, key):
        v = dict.__getitem__(self, key)
        return tr(v, self.study) if key == "ru" and v else v

    def get(self, key, default=None):
        return self[key] if key in self else default


def sentences(items: list[dict], study: str = "en") -> list[dict]:
    dst = i18n.language()
    if dst in ("ru", study):              # переводы предложений в словарях русские
        return items
    out = []
    for s in items:
        s = Sentence(s)
        s.study = study
        out.append(s)
    return out


class quiet:
    """Перебор всего словаря (поиск, фильтр): смотрим только готовое."""

    def __enter__(self):
        global _muted
        _muted += 1

    def __exit__(self, *_exc):
        global _muted
        _muted -= 1


# -- сеть ---------------------------------------------------------------------------
def fetch(lines: list[str], src: str, dst: str) -> list[str]:
    """Пачка строк одним запросом; если строки разъехались — по одной."""
    from stamina.translator import _google
    got = [x.strip() for x in _google("\n".join(lines), src, dst).split("\n")]
    if len(got) == len(lines) and all(got):
        return got
    if len(lines) == 1:
        return [" ".join(got)]
    return [" ".join(_google(x, src, dst).split()) for x in lines]


def _start() -> None:
    global _thread
    if _thread is None or not _thread.is_alive():
        _thread = threading.Thread(target=_work, name="glosses", daemon=True)
        _thread.start()


def _take() -> tuple[str, str, list[str]]:
    """Свежие запросы первыми: их пилот видит сейчас."""
    src, dst, _ = next(reversed(_pending))
    lines, size = [], 0
    for job in reversed(list(_pending)):
        if job[:2] != (src, dst):
            continue
        if lines and (len(lines) >= BATCH_ITEMS or size + len(job[2]) > BATCH_CHARS):
            break
        lines.append(job[2])
        size += len(job[2])
    return src, dst, lines


def _work() -> None:
    dirty, fails = 0.0, 0
    while True:
        with _lock:
            while not _pending:
                if not _lock.wait(2.0) and dirty:
                    break
            job = _take() if _pending else None
        if job is None or (dirty and time.monotonic() - dirty > 20):
            _save()
            dirty = 0.0
            if job is None:
                continue
        src, dst, lines = job
        try:
            got = fetch(lines, src, dst)
            fails = 0
        except Exception:  # noqa: BLE001 — нет сети или лимит: остаётся исходный перевод
            fails += 1
            time.sleep(min(PAUSE_MAX, 2.0 ** min(fails, 6)))
            continue
        with _lock:
            for line, text in zip(lines, got):
                _store()[_key(src, dst, line)] = text
                _pending.pop((src, dst, line), None)
                _ready.append((line, text))
        dirty = dirty or time.monotonic()
        time.sleep(PAUSE)


def _save() -> None:
    from stamina.storage import write_json
    with _lock:
        data = dict(_store())
    try:
        write_json(_path(), data)
    except OSError:
        pass


# -- экран --------------------------------------------------------------------------
def attach(root) -> None:
    """Следить за готовыми переводами и менять подписи во всех окнах программы."""
    global _attached
    if getattr(root, "_glossing", False):
        return
    root._glossing = _attached = True

    def poll() -> None:
        with _lock:
            done, _ready[:] = list(_ready), []
        if done:
            try:
                replace(root, done)
            except Exception:  # noqa: BLE001 — экран перестраивается: новый и так возьмёт из кэша
                pass
        root.after(300, poll)
    root.after(300, poll)


def replace(widget, pairs: list[tuple[str, str]]) -> None:
    import tkinter as tk

    exact = dict(pairs)
    # составные подписи («слово — перевод»): только целые слова и не короче трёх букв
    parts = [(old, re.compile(rf"(?<!\w){re.escape(old)}(?!\w)"), new) for old, new in pairs if len(old) > 2]

    def new_text(text: str) -> str | None:
        if text in exact:
            return exact[text]
        for old, rx, new in parts:
            if old in text and _CYR.search(old):
                return rx.sub(lambda _m, n=new: n, text)
        return None

    def walk(w) -> None:
        if isinstance(w, tk.Label):
            fresh = new_text(str(w.cget("text")))
            if fresh is not None:
                w.configure(text=fresh)
        elif isinstance(w, tk.Entry):
            if w.get() in exact and w.focus_get() is not w:
                fresh = exact[w.get()]
                w.delete(0, "end")
                w.insert(0, fresh)
        elif isinstance(w, tk.Canvas):
            for item in w.find_all():
                if w.type(item) == "text":
                    fresh = new_text(w.itemcget(item, "text"))
                    if fresh is not None:
                        w.itemconfigure(item, text=fresh)
            if isinstance(getattr(w, "text", None), str):   # HudButton рисует подпись сам
                fresh = new_text(w.text)
                if fresh is not None:
                    w.text = fresh
        for child in w.winfo_children():
            walk(child)
    walk(widget)
