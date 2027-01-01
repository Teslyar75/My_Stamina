"""Уроки и капсула: какие слова и обороты пилот уже прошёл в отсеке языка. Только чтение, без Tk."""
from __future__ import annotations

import zlib
from pathlib import Path

from stamina import planet_model as pm, planet_valley as pv

#: Ступень приказа → урок грамматики, где её разбирают: (номер урока, короткое имя). Его советует Орион после ошибок.
LESSONS: dict[str, dict[int, tuple[str, str]]] = {
    "en": {1: ("65", "a / an"), 2: ("108", "to, in, at"), 3: ("35", "Imperative")},
    "de": {1: ("a1-09-nominativ-akkusativ", "Nominativ & Akkusativ"), 2: ("a1-15-praepositionen", "Präpositionen"),
           3: ("a1-14-trennbare-verben", "Trennbare Verben")},
    "fr": {1: ("a1-02-articles", "Articles"), 2: ("a1-08-prepositions", "Prépositions"), 3: ("a1-14-imperative", "Impératif")},
    "es": {1: ("a1-02-articulos", "Artículos"), 2: ("a1-11-preposiciones", "Preposiciones"), 3: ("a1-06-irregulares", "Irregulares")},
    "it": {1: ("a1-01-articoli", "Articoli"), 2: ("a1-06-presente-irregulari", "Verbi irregolari"), 3: ("a1-03-presente-are", "Verbi in -are")},
}
PASS = 80                       # = lesson_path.PASS_SCORE


def _path(folder: Path) -> dict:
    rows = pm._read(folder, "path.json").get("progress")
    return rows if isinstance(rows, dict) else {}


def _passed(rec) -> bool:
    """Карточка «Пути» пройдена: отметка «знаю» или оценка речи от 80 за слово либо пример."""
    if not isinstance(rec, dict):
        return False
    ex = rec.get("examples")
    scores = [rec.get("wordBest")] + [e.get("best") for e in (ex.values() if isinstance(ex, dict) else ()) if isinstance(e, dict)]
    marks = [e.get("manual") for e in (ex.values() if isinstance(ex, dict) else ()) if isinstance(e, dict)]
    return bool(rec.get("known")) or "known" in marks or any(isinstance(x, (int, float)) and x >= PASS for x in scores)


def known_words(folder: Path, lang: str) -> set[str]:
    """Слова капсулы, которые пилот прошёл: «знаю» в отсеке языка или карточка в уроке «Пути»."""
    out, path = {w.lower() for w in pm.known_words(folder, lang)}, _path(folder)
    for thing in pv.THINGS:
        for w in pv.answers(thing, lang):
            low = w.lower()
            slug = low.replace("ß", "ss")
            if slug in out:
                out.add(low)
            # номер карточки у других языков — как в languages/path_data.lessons_of
            key = f"w:{low}" if lang == "en" else f"{lang}:w:{zlib.crc32(f'{slug}-noun'.encode()) & 0x7FFFFFFF}"
            if _passed(path.get(key)):
                out.add(low)
    return out


def passed_levels(folder: Path, lang: str) -> set[int]:
    """Ступени, чей урок грамматики пройден."""
    data, path, out = pm._read(folder, pm._lang_file(lang)).get("grammar"), _path(folder), set()
    data = data if isinstance(data, dict) else {}
    for level, (lid, _name) in LESSONS[lang].items():
        if lang == "en":
            unit = (data.get("units") if isinstance(data.get("units"), dict) else {}).get(lid)
            done, key = isinstance(unit, dict) and bool(unit.get("done")), f"g:murphy:u{int(lid):03d}"
        else:
            unit = data.get(lid)
            done, key = isinstance(unit, dict) and float(unit.get("score") or 0) >= PASS / 100, f"{lang}:g:murphy:{lid}"
        if done or _passed(path.get(key)):
            out.add(level)
    return out


def open_study(app, lang: str, section: str = "path") -> None:
    """Открыть отсек языка на «Пути» или на грамматике."""
    app.show("languages")
    screen = app.screens.get("languages")
    if hasattr(screen, "_select_language"):
        screen._select_language(lang)

    def go(left: int = 100) -> None:
        """Отсек языка грузит словарь в фоне: ждём, пока появятся страницы, не дольше десяти секунд."""
        inner = app.screens.get("english") if getattr(app, "current", "") == "english" else getattr(screen, "lang_screen", None)
        if getattr(app, "current", "") not in ("languages", "english"):
            return                      # пилот уже ушёл в другой отсек
        if getattr(inner, "pages", None):
            inner.open_lesson(section)
        elif left:
            app.after(100, go, left - 1)
    go()
