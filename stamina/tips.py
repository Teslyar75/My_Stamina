"""Подпись у значка: название и горячая клавиша рядом с кнопкой, пока над ней курсор.

Подпись — обычная метка поверх окна (не отдельное окно): не забирает фокус у набора, не
мелькает в панели задач и едет вместе с программой.
"""
from __future__ import annotations

import tkinter as tk
from typing import Callable

from stamina import theme
from stamina.theme import blend, px

DELAY_MS = 220


def attach(widget: tk.Misc, text: Callable[[], str], side: str = "below") -> None:
    """``text()`` спрашиваем в момент показа; пустая строка — подпись не нужна (меню развёрнуто).

    ``side`` — below (значки в ряд) или right (значки столбцом)."""
    state: dict = {"job": None, "tip": None}

    def hide(_e=None) -> None:
        if state["job"] is not None:
            widget.after_cancel(state["job"])
        tip, state["job"], state["tip"] = state["tip"], None, None
        if tip is not None and tip.winfo_exists():
            tip.destroy()

    def show() -> None:
        state["job"] = None
        caption = text()
        if caption:
            state["tip"] = _label(widget, caption, side)

    def enter(_e) -> None:
        hide()
        state["job"] = widget.after(DELAY_MS, show)

    widget.bind("<Enter>", enter, add="+")
    for seq in ("<Leave>", "<ButtonPress>", "<Destroy>"):
        widget.bind(seq, hide, add="+")


def _label(widget: tk.Misc, caption: str, side: str) -> tk.Label:
    top = widget.winfo_toplevel()
    tip = tk.Label(top, text=caption, bg=theme.PANEL_HI, fg=theme.TEXT, font=theme.font(10, True),
                   padx=px(10), pady=px(5), highlightthickness=1,
                   highlightbackground=blend(theme.CYAN, theme.PANEL, 0.25))
    tip.living_skip = True
    x, y = widget.winfo_rootx() - top.winfo_rootx(), widget.winfo_rooty() - top.winfo_rooty()
    w, h = widget.winfo_width(), widget.winfo_height()
    tw, th = tip.winfo_reqwidth(), tip.winfo_reqheight()
    gap = px(6)
    if side == "right":
        tx, ty = x + w + gap, y + (h - th) // 2
    else:
        tx, ty = x + (w - tw) // 2, y + h + gap
        if ty + th > top.winfo_height():         # меню внизу окна — подпись над ним
            ty = y - th - gap
    tx = max(px(4), min(tx, top.winfo_width() - tw - px(4)))
    ty = max(px(2), min(ty, top.winfo_height() - th - px(2)))
    tip.place(x=tx, y=ty)
    tip.lift()
    return tip


def zone_caption(title: str, zone: str, zones: list[str]) -> str:
    """«СКОРОЧТЕНИЕ · Ctrl+3»."""
    from stamina import nav
    key = {name: k for k, name in nav.zone_hotkeys(zones)}.get(zone)
    return f"{title} · Ctrl+{key}" if key is not None else title
