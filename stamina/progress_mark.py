"""Маленький показатель прохождения на карточках-превью: тонкая полоска и «12 / 48 · 25%».

Один на всю программу: тренажёры, уроки, наборы слов, задания. Считает процент без обмана:
0% - только если не начато, 100% - только если пройдено всё.
"""
from __future__ import annotations

import re
import tkinter as tk

from stamina import theme
from stamina.theme import blend, px

HEIGHT = 16


def percent(done: float, total: float) -> int:
    """Целый процент. Начал - уже не 0, осталось хоть одно - ещё не 100."""
    if total <= 0 or done <= 0:
        return 0
    if done >= total:
        return 100
    return min(99, max(1, int(done * 100 / total)))


def caption(done: int, total: int, short: bool = False) -> str:
    pct = f"{percent(done, total)}%"
    return pct if short else f"{done} / {total} · {pct}"


def with_percent(text: str) -> str:
    """«ПРОЙДЕНО: 12 / 48» -> «ПРОЙДЕНО: 12 / 48 · 25%»."""
    m = re.search(r"(\d+)\s*/\s*(\d+)\s*$", text)
    return f"{text} · {percent(int(m[1]), int(m[2]))}%" if m else text


def draw(cv: tk.Canvas, x1: float, y: float, x2: float, done: float, total: float, *, tags=()) -> None:
    """Полоска на чужом холсте: y - её середина."""
    h = max(3, px(4))
    top, bot = y - h / 2, y + h / 2
    cv.create_rectangle(x1, top, x2, bot, fill=blend(theme.TEXT, theme.PANEL, 0.84), outline="", tags=tags)
    pct = percent(done, total)
    if pct:
        end = max(x1 + h, x1 + (x2 - x1) * pct / 100)      # начатое видно сразу, хоть точкой
        cv.create_rectangle(x1, top, end, bot, fill=theme.GREEN if pct == 100 else theme.CYAN, outline="", tags=tags)


class ProgressMark(tk.Canvas):
    """Полоска с подписью. ``set(done, total)``; нет данных (total 0) - пусто."""

    def __init__(self, master, *, short: bool = False, width: int = 140, bg: str | None = None) -> None:
        super().__init__(master, bg=bg or master.cget("bg"), highlightthickness=0, bd=0,
                         width=px(width), height=px(HEIGHT))
        self.done, self.total, self.short = 0, 0, short
        self.bind("<Configure>", lambda _e: self._draw())

    def set(self, done: int, total: int) -> None:
        done, total = max(0, int(done)), max(0, int(total))
        if (done, total) != (self.done, self.total):
            self.done, self.total = min(done, total), total
            self._draw()

    @property
    def text(self) -> str:
        return caption(self.done, self.total, self.short) if self.total else ""

    def _draw(self) -> None:
        self.delete("mark")
        w, h = self.winfo_width(), self.winfo_height()
        if w < px(30) or not self.total:
            return
        t = self.create_text(w - 1, h / 2, text=self.text, anchor="e", fill=theme.MUTED,
                             font=theme.font(8, True), tags="mark")
        draw(self, 0, h / 2, max(px(12), self.bbox(t)[0] - px(8)), self.done, self.total, tags="mark")
