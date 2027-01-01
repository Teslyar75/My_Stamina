"""Сущность пилота: светящееся ядро и живые нити с огоньками на концах.

Один образ для Лаборатории и тренажёра. Нитей тем больше, чем больше знаний (``growth``); ярче и
подвижнее она от регулярных занятий (``vitality``). Огоньки окрашены по навыкам: языки, чтение, печать.
"""
from __future__ import annotations

import math
import random
import tkinter as tk

from stamina import theme
from stamina.theme import blend

try:
    from PIL import Image, ImageDraw, ImageFilter, ImageTk
except ImportError:                     # без Pillow — ядро овалами
    Image = None

WHITE, CREAM, GOLD = "#FFFFFF", "#FFF3CF", "#FFB347"
LIGHT_GOLD = "#B26A00"                  # на светлом скине белые нити не видны
STEPS = 6                               # точек в нити
MAX_THREADS = 110


def thread_count(growth: float) -> int:
    return max(14, min(MAX_THREADS, round(14 + 12 * max(0.0, growth))))


def _rgb(c: str) -> tuple[int, int, int]:
    return tuple(int(c[i:i + 2], 16) for i in (1, 3, 5))


def _light(c: str) -> bool:
    r, g, b = _rgb(c)
    return 0.3 * r + 0.59 * g + 0.11 * b > 140


def _glow(r: int, light: float, dark_bg: bool) -> "Image.Image":
    """Ядро с ореолом: вытянутый белый сгусток, вокруг тёплый свет."""
    w, h = r * 8, r * 6
    out = Image.new("RGBA", (w, h), (0, 0, 0, 0))
    halo, body, heart = (GOLD, CREAM, WHITE) if dark_bg else (GOLD, GOLD, CREAM)
    for color, kx, ky, soft, power in ((halo, 1.9, 1.25, 0.75, 0.5), (body, 1.35, 0.72, 0.26, 0.95), (heart, 1.05, 0.5, 0.14, 1.0)):
        mask = Image.new("L", (w, h), 0)
        cx, cy = w / 2, h / 2
        ImageDraw.Draw(mask).ellipse((cx - r * kx, cy - r * ky, cx + r * kx, cy + r * ky), fill=round(255 * power * light))
        mask = mask.filter(ImageFilter.GaussianBlur(max(1.0, r * soft)))
        out = Image.alpha_composite(out, Image.merge("RGBA", (*(Image.new("L", (w, h), v) for v in _rgb(color)), mask)))
        if color == halo:               # короткая густая щетина у самого ядра
            draw, rnd = ImageDraw.Draw(out), random.Random(3)
            ink = _rgb(CREAM if dark_bg else LIGHT_GOLD)
            for _ in range(150):
                a, k = rnd.uniform(0, 6.284), rnd.uniform(1.15, 1.75)
                ux, uy = math.cos(a), math.sin(a)
                x, y = cx + ux * r * (0.45 + k), cy + uy * r * (k - 0.1)
                draw.line((cx + ux * r, cy + uy * r * 0.55, x, y), fill=(*ink, round(120 * light)))
                q = max(0.5, r * 0.03)
                draw.ellipse((x - q, y - q, x + q, y + q), fill=(*ink, round(235 * light)))
    return out.rotate(8, resample=Image.BILINEAR)


class EntityView:
    """Рисует сущность на чужом холсте. После ``delete("all")`` нужен ``forget()``."""

    def __init__(self, canvas: tk.Canvas, tag: str = "entity") -> None:
        self.cv, self.tag = canvas, tag
        self.items: list[int] = []
        self._core: int | None = None
        self._threads: list[dict] = []
        self._key = None
        self._photos: dict[tuple, object] = {}

    def forget(self) -> None:
        self.items, self._core, self._threads, self._key = [], None, [], None

    def _build(self, growth: float, counts: dict | None, bg: str, chapters: int = 0) -> None:
        for it in self.items:
            self.cv.delete(it)
        self.forget()
        rnd = random.Random(7)          # одна и та же сущность при каждом открытии
        shares = [(theme.CYAN, (counts or {}).get("en", 0)), (theme.AMBER, (counts or {}).get("read", 0)),
                  (theme.GREEN, (counts or {}).get("type", 0))]
        weights = [math.sqrt(max(0, n)) for _c, n in shares]
        n = thread_count(growth)
        for i in range(n):
            tint = rnd.choices(shares, weights)[0][0] if any(weights) else GOLD
            line = self.cv.create_line(0, 0, 0, 0, smooth=True, tags=self.tag, state="disabled")
            tip = self.cv.create_oval(0, 0, 0, 0, outline="", tags=self.tag, state="disabled")
            self._threads.append({"a": 2 * math.pi * (i + rnd.random() * 0.8) / n, "len": 0.7 + 2.6 * rnd.random() ** 2.2,
                                  "ph": rnd.uniform(0, 6.3), "w": rnd.uniform(0.5, 1.3), "curl": rnd.uniform(-0.45, 0.45),
                                  "tip": rnd.uniform(0.75, 1.5), "tint": tint, "line": line, "dot": tip})
            self.items += [line, tip]
        for i in range(chapters):       # законченная глава истории — длинная золотая нить
            line = self.cv.create_line(0, 0, 0, 0, smooth=True, width=2, tags=self.tag, state="disabled")
            tip = self.cv.create_oval(0, 0, 0, 0, outline="", tags=self.tag, state="disabled")
            self._threads.append({"a": .5 + 2.4 * i, "len": 3.5, "ph": 1.3 * i, "w": .7, "curl": .3 * (-1) ** i, "tip": 2.6, "tint": GOLD, "gold": True, "line": line, "dot": tip})
            self.items += [line, tip]
        if Image is not None:
            self._core = self.cv.create_image(0, 0, tags=self.tag, state="disabled")
        else:
            self._core = self.cv.create_oval(0, 0, 0, 0, outline="", fill=CREAM, tags=self.tag, state="disabled")
        self.items.append(self._core)
        self._key = (n, tuple(weights), bg, chapters)

    def _photo(self, r: float, light: float, dark_bg: bool):
        size = max(4, round(math.exp(round(math.log(max(4.0, r)) * 12) / 12)))      # шаг 8 %: зум не печёт сотни картинок
        key = (size, round(light * 8), dark_bg)
        if key not in self._photos:
            if len(self._photos) > 24:
                self._photos.pop(next(iter(self._photos)))
            self._photos[key] = ImageTk.PhotoImage(_glow(size, key[1] / 8, dark_bg), master=self.cv)
        return self._photos[key]

    def place(self, x: float, y: float, r: float, t: float, entity: dict, counts: dict | None = None,
              bg: str | None = None) -> None:
        """r — радиус ядра; t — секунды; entity — ``lab_data.entity_state``."""
        bg = bg or theme.PANEL
        growth, vit = float(entity.get("growth") or 0), float(entity.get("vitality") or 0)
        weights = tuple(math.sqrt(max(0, (counts or {}).get(k, 0))) for k in ("en", "read", "type"))
        chapters = int(entity.get("chapters") or 0)
        if self._key != (thread_count(growth), weights, bg, chapters):
            self._build(growth, counts, bg, chapters)
        dark = not _light(bg)
        ink = CREAM if dark else LIGHT_GOLD
        t = t * (0.5 + 1.1 * vit)
        light = min(1.0, 0.5 + 0.5 * vit + 0.06 * math.sin(t * 1.3))
        reach = r * (0.7 + 0.45 * vit)
        cv = self.cv
        for th in self._threads:
            a = th["a"] + 0.08 * math.sin(t * 0.4 + th["ph"])
            ux, uy = math.cos(a), math.sin(a)
            rx, ry = x + ux * r * 1.05, y + uy * r * 0.55
            size = th["len"] * reach
            pts = []
            for k in range(STEPS):
                s = k / (STEPS - 1)
                side = size * (th["curl"] * s * s + 0.17 * s * math.sin(t * th["w"] * 1.6 + th["ph"] + 2.8 * s))
                pts += (rx + ux * size * s - uy * side, ry + uy * size * s + ux * side)
            far = min(1.0, th["len"] / 3.3)
            cv.coords(th["line"], *pts)
            cv.itemconfigure(th["line"], fill=blend(bg, GOLD if th.get("gold") else ink, light * (0.9 if th.get("gold") else 0.72 - 0.3 * far)))
            blink = 0.75 + 0.25 * math.sin(t * 2.1 + th["ph"])
            d = max(1.0, r * 0.07 * th["tip"])
            cv.coords(th["dot"], pts[-2] - d, pts[-1] - d, pts[-2] + d, pts[-1] + d)
            cv.itemconfigure(th["dot"], fill=blend(bg, blend(WHITE if dark else ink, th["tint"], 0.3), min(1.0, light * blink * 1.25)))
        if Image is not None:
            cv.itemconfigure(self._core, image=self._photo(r, light, dark))
            cv.coords(self._core, x, y)
        else:
            cv.coords(self._core, x - r * 1.3, y - r * 0.7, x + r * 1.3, y + r * 0.7)
        cv.tag_raise(self.tag)
