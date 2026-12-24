"""Экран «ДОСТИЖЕНИЯ» и такая же сетка в журнале языка. Данные — stamina/pilot_achievements.py."""
from __future__ import annotations

import tkinter as tk
from pathlib import Path

from stamina import achievements, pilot_achievements, pilots
from stamina.english.ui import L, ScrollFrame
from stamina.hud import HudButton, HudPanel
from stamina.i18n import t as _t
from stamina.theme import AMBER, BG, CYAN, GREEN, LINE, MUTED, PANEL, PANEL_HI, TEXT, px

CARD_W = 250                        # не уже: иначе условие переносится по слову
GROUPS = {"typing": _t("ПЕЧАТЬ"), "reading": _t("ЧТЕНИЕ"), "days": _t("ПОСТОЯНСТВО"), "rank": _t("ЗВАНИЯ")}
LANGS = {"en": _t("Английский"), "de": _t("Немецкий"), "fr": _t("Французский"), "es": _t("Испанский"),
         "it": _t("Итальянский")}


def grid(master, items: list[dict], width: int) -> tk.Frame:
    """Карточки: полученное — с датой, остальное — с тем, сколько уже есть."""
    g = tk.Frame(master, bg=PANEL)
    g.pack(fill=tk.X)
    cols = max(1, min(5, width // px(CARD_W)))
    wrap = max(px(120), width // cols - px(28))
    for c in range(cols):
        g.grid_columnconfigure(c, weight=1, uniform="a")
    for i, x in enumerate(items):
        on = x["earned"]
        title, desc = pilot_achievements.name_of(x)
        bg = PANEL_HI if on else PANEL
        f = tk.Frame(g, bg=bg, highlightthickness=1, highlightbackground=AMBER if on else LINE)
        f.grid(row=i // cols, column=i % cols, sticky="nsew", padx=px(3), pady=px(3))
        L(f, ("★ " if on else "☆ ") + title, fg=AMBER if on else TEXT, size=10, bold=True, bg=bg, anchor="w",
          justify="left", wraplength=wrap).pack(fill=tk.X, padx=px(8), pady=(px(4), 0))
        L(f, desc, fg=MUTED, size=8, bg=bg, anchor="w", justify="left", wraplength=wrap).pack(
            fill=tk.X, padx=px(8))
        L(f, state_of(x), fg=GREEN if on else CYAN, size=8, bg=bg, anchor="w").pack(
            fill=tk.X, padx=px(8), pady=(0, px(4)))
    return g


def state_of(x: dict) -> str:
    if x["earned"]:
        return _t("получено {0}").format(".".join(reversed(x["day"].split("-")))) if x["day"] else _t("получено раньше")
    if not x["value"] or x["need"] <= 1 or x["metric"] == "schulte":
        return ""
    return _t("{0} из {1}").format(min(x["value"], x["need"]), x["need"])


class AchievementsScreen(tk.Frame):
    def __init__(self, master, app) -> None:
        super().__init__(master, bg=BG)
        self.app = app
        self._drawn: tuple | None = None
        top = tk.Frame(self, bg=BG)
        top.pack(fill=tk.X, padx=px(14), pady=(px(10), px(4)))
        L(top, _t("ДОСТИЖЕНИЯ"), size=16, bold=True, bg=BG).pack(side=tk.LEFT)
        self.count = L(top, "", fg=AMBER, size=11, bold=True, bg=BG)
        self.count.pack(side=tk.LEFT, padx=px(12))
        HudButton(top, _t("← НАЗАД  ESC"), self.back, height=34).pack(side=tk.RIGHT)
        HudButton(top, _t("★ ДОСКА ПОЧЁТА"), lambda: app.show("honor"), color=AMBER, height=34).pack(
            side=tk.RIGHT, padx=px(8))
        self.note = L(self, "", fg=MUTED, size=9, bg=BG, anchor="w")
        self.note.pack(fill=tk.X, padx=px(14))
        self.sf = ScrollFrame(self, bg=BG)
        self.sf.pack(fill=tk.BOTH, expand=True, padx=px(10), pady=(px(4), px(10)))
        self.sf.canvas.bind("<Configure>", lambda _e: self.after_idle(self.draw), add="+")

    def back(self) -> None:
        self.app.show("log")

    def on_key(self, e) -> None:
        if e.keysym == "Escape":
            self.back()

    def refresh(self) -> None:
        self._drawn = None
        self.draw()

    def draw(self) -> None:
        width = self.sf.canvas.winfo_width() - px(28)
        if width < px(CARD_W) or not self.winfo_exists():
            return
        cols = width // px(CARD_W)
        if self._drawn is not None and self._drawn[0] == cols:
            return
        folder = Path(pilots.active_dir())
        items = pilot_achievements.view(folder)
        self._drawn = (cols,)
        for w in self.sf.inner.winfo_children():
            w.destroy()
        self.count.configure(text=_t("{0} из {1}").format(sum(x["earned"] for x in items), len(items)))
        self.note.configure(text=_t("Полученное не отбирается. Без сети достижение видно сразу, а на сервер уходит, "
                                    "когда появится связь."))
        for g, title in GROUPS.items():
            self._section(title, [x for x in items if x["group"] == g], width)
        for lang in achievements.LANGS:
            self._section(LANGS[lang].upper(), [x for x in items if x["lang"] == lang], width)

    def _section(self, title: str, items: list[dict], width: int) -> None:
        if not items:
            return
        done = sum(x["earned"] for x in items)
        p = HudPanel(self.sf.inner, f"{title} · {done} / {len(items)}", accent=AMBER if done else None)
        p.pack(fill=tk.X, padx=px(4), pady=px(4))
        grid(p.body, items, width)
