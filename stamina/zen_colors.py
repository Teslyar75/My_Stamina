"""Свои цвета портала Ctrl+M: фон, шрифт и активный выбор поверх выбранной палитры.

Пилот берёт готовую тему или задаёт три цвета сам, остальные (ещё не набранный текст, подложки, ошибки) считаются
от них, чтобы экран оставался читаемым и на светлом фоне. Лежат в settings["zen_colors"],
пустого ключа нет — цвет палитры. Веб считает так же: frontend/src/zen/zenColors.ts, список
образцов он берёт из zenOptions.json (python -m stamina.zen_options). Без Tk.
"""
from __future__ import annotations

import re

ROLES = (
    ("bg", "Фон", "Цвет всего экрана."),
    ("text", "Шрифт", "Набранный текст и надписи. Ещё не набранное — тот же цвет, но бледнее."),
    ("main", "Активный выбор", "Выбранный режим, каретка, счётчик и итоги."),
)
SWATCHES = {
    "bg": ("#323437", "#000000", "#0d1b2a", "#1f1b2e", "#12291f", "#f4f1e8", "#ffffff", "#dce6ee"),
    "text": ("#d1d0c5", "#ffffff", "#a9c7ee", "#a8e6b4", "#ffd9a0", "#2c2e31", "#17365a", "#5a3a22"),
    "main": ("#e2b714", "#ff7a45", "#e0559b", "#9d7bff", "#3d9bff", "#1fb5a5", "#4fae3a", "#d03a3a"),
}
# (имя, фон, шрифт, активный выбор); подобраны так, что всё читается
THEMES = (
    ("Полночь", "#0d1b2a", "#a9c7ee", "#3d9bff"),
    ("Космос", "#000000", "#e8e6f5", "#9d7bff"),
    ("Графит", "#1b1c1e", "#d6d6d6", "#8fd14f"),
    ("Слива", "#241c33", "#e6d9f2", "#e0559b"),
    ("Лес", "#12291f", "#c5e8cd", "#4fc06a"),
    ("Закат", "#2b1a1e", "#ffd9a0", "#ff7a45"),
    ("Бумага", "#f4f1e8", "#2c2e31", "#c23b2e"),
    ("Снег", "#ffffff", "#2c2e31", "#2f7fe0"),
    ("Море", "#dce6ee", "#17365a", "#0b7d73"),
    ("Песок", "#efe0c4", "#4a2f1b", "#b5410f"),
)
WEAK = {"text": "Шрифт почти не виден на этом фоне.", "main": "Активный выбор почти не виден на этом фоне."}


def normalize(raw) -> dict[str, str]:
    raw = raw if isinstance(raw, dict) else {}
    return {k: raw[k].lower() for k, _n, _a in ROLES
            if isinstance(raw.get(k), str) and re.fullmatch(r"#[0-9a-fA-F]{6}", raw[k])}


def theme_of(colors) -> str:
    """Имя включённой темы; пусто — цвета палитры или свои."""
    own = normalize(colors)
    return next((n for n, *c in THEMES if own == dict(zip(("bg", "text", "main"), c))), "")


def _rgb(c: str) -> tuple[int, int, int]:
    return int(c[1:3], 16), int(c[3:5], 16), int(c[5:7], 16)


def mix(a: str, b: str, k: float) -> str:
    """a с долей k цвета b."""
    return "#" + "".join(f"{int(x + (y - x) * k + 0.5):02x}" for x, y in zip(_rgb(a), _rgb(b)))


def contrast(a: str, b: str) -> float:
    """Контраст по WCAG: 1 — не отличить, 21 — чёрное на белом."""
    def lum(c: str) -> float:
        v = [x / 255 for x in _rgb(c)]
        r, g, b_ = [x / 12.92 if x <= 0.04045 else ((x + 0.055) / 1.055) ** 2.4 for x in v]
        return 0.2126 * r + 0.7152 * g + 0.0722 * b_
    hi, lo = sorted((lum(a), lum(b)), reverse=True)
    return (hi + 0.05) / (lo + 0.05)


def paint(pal: dict[str, str], colors) -> dict[str, str]:
    """Палитра со своими цветами; без них — как была."""
    own = normalize(colors)
    if not own:
        return dict(pal)
    out = {**pal, **own}
    bg = out["bg"]
    if "bg" in own or "text" in own:
        out["sub"], out["subalt"] = mix(bg, out["text"], 0.42), mix(bg, out["text"], 0.08)
    out["caret"] = out["main"]
    if contrast(out["error"], bg) < 2.5:
        out["error"] = max((mix(out["error"], c, 0.75) for c in ("#000000", "#ffffff")), key=lambda c: contrast(c, bg))
    out["extra"] = mix(out["error"], bg, 0.45)
    return out


def weak(pal: dict[str, str]) -> str:
    """Что на этом фоне не разглядеть; пусто — всё видно."""
    if contrast(pal["text"], pal["bg"]) < 3:
        return WEAK["text"]
    return WEAK["main"] if contrast(pal["main"], pal["bg"]) < 2 else ""
