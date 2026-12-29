"""«Как это работает» в Орионе: пять коротких страниц для пилота, на семи языках.

Тексты — ``assets/orion_guide.json``; в вебе лежит такой же файл со своими шагами
(``frontend/src/orion/orionGuide.json``). Меняете смысл здесь — поправьте и там.
"""
from __future__ import annotations

import json
import tkinter as tk
from pathlib import Path

from stamina import i18n, theme
from stamina.hud import HudButton
from stamina.i18n import t as _t
from stamina.pilot_screens import Modal
from stamina.theme import CYAN, GREEN, PANEL, TEXT, px

FILE = Path(__file__).resolve().parent / "assets" / "orion_guide.json"


def pages(lang: str = "") -> list[dict]:
    data = json.loads(FILE.read_text(encoding="utf-8"))
    return data.get(lang or i18n.language()) or data["en"]


class OrionGuide(Modal):
    """result — "board", если пилот прямо отсюда решил заселить агента."""

    def __init__(self, master) -> None:
        super().__init__(master, _t("КАК ЭТО РАБОТАЕТ"), CYAN)
        self.pages, self.at = pages(), 0
        row = tk.Frame(self.body, bg=PANEL)
        row.pack(fill=tk.BOTH, expand=True)
        menu = tk.Frame(row, bg=PANEL)
        menu.pack(side=tk.LEFT, fill=tk.Y, padx=(0, px(16)))
        self.tabs = []
        for i, page in enumerate(self.pages):
            b = HudButton(menu, f"{i + 1} · {page['title']}", lambda i=i: self.show(i), height=38, font_size=10,
                          width=270)
            b.align = "w"
            b.pack(fill=tk.X, pady=(0, px(6)))
            self.tabs.append(b)
        # высота одна на все страницы: окно не прыгает при листании
        self.text = tk.Label(row, text="", fg=TEXT, bg=PANEL, anchor="nw", justify="left",
                             wraplength=px(540), font=theme.font(11))
        self.text.pack(side=tk.LEFT, fill=tk.BOTH, expand=True)
        tall = 0
        for page in self.pages:
            self.text.configure(text=page["text"])
            tall = max(tall, self.text.winfo_reqheight())
        row.configure(width=px(840), height=max(tall, px(260)) + px(8))
        row.pack_propagate(False)
        foot = tk.Frame(self.body, bg=PANEL)
        foot.pack(fill=tk.X, pady=(px(12), 0))
        HudButton(foot, _t("🤖 ЗАСЕЛИТЬ ИИ-АГЕНТА"), self.board, color=GREEN, height=38,
                  font_size=10).pack(side=tk.LEFT)
        HudButton(foot, _t("ЗАКРЫТЬ"), self.cancel, height=38, font_size=10).pack(side=tk.RIGHT)
        self.bind("<Down>", lambda _e: self.show(self.at + 1))
        self.bind("<Up>", lambda _e: self.show(self.at - 1))
        self.show(0)

    def show(self, i: int) -> None:
        self.at = i % len(self.pages)
        self.text.configure(text=self.pages[self.at]["text"])
        for n, b in enumerate(self.tabs):
            b.set_active(n == self.at)

    def board(self) -> None:
        self.result = "board"
        self.destroy()
