"""Плашки «Основной список / Знаю / Не знаю» со счётчиками — одни на «Наборы» и «Глаголы»."""
from __future__ import annotations

import tkinter as tk

from stamina.i18n import t as _t
from stamina.theme import AMBER, BG, CYAN, GREEN, LINE, MUTED, PANEL, TEXT, px

from .ui import L

VIEWS = [("main", _t("Основной список"), CYAN), ("known", _t("Знаю"), GREEN), ("unknown", _t("Не знаю"), AMBER)]


class SortTabs(tk.Frame):
    def __init__(self, master, on_view) -> None:
        super().__init__(master, bg=BG)
        row = tk.Frame(self, bg=BG)
        row.pack(fill=tk.X, pady=(0, px(2)))
        self.boxes: dict[str, tuple] = {}
        for i, (key, title, color) in enumerate(VIEWS):
            row.grid_columnconfigure(i, weight=1)      # ширина по подписи: «Основной список» длиннее
            box = tk.Frame(row, bg=PANEL, highlightthickness=1, highlightbackground=LINE, cursor="hand2")
            box.grid(row=0, column=i, sticky="nsew", padx=px(1))
            name = L(box, title, fg=MUTED, size=7, bold=True, bg=PANEL)
            name.pack(pady=(px(3), 0))
            num = L(box, "0", fg=TEXT, size=12, bold=True, mono=True, bg=PANEL)
            num.pack(pady=(0, px(2)))
            for wdg in (box, name, num):
                wdg.bind("<Button-1>", lambda _e, k=key: on_view(k))
            self.boxes[key] = (box, name, num, color)
        self.hint = L(self, "", fg=MUTED, size=7, bg=BG, wraplength=px(262), justify="left")
        self.hint.pack(fill=tk.X)

    def paint(self, view: str, counts: dict[str, int]) -> None:
        for key, (box, name, num, color) in self.boxes.items():
            on = key == view
            box.configure(highlightbackground=color if on else LINE)
            name.configure(fg=color if on else MUTED)
            num.configure(text=str(counts[key]), fg=color if on else TEXT)
        self.hint.configure(
            text=_t("«✓» — в «Знаю», «✕» — в «Не знаю»") if view == "main"
            else _t("«↩ В ОСНОВНОЙ» вернёт слово в конец основного списка"))
