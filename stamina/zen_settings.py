"""Экран «Настройки тренировки» портала Ctrl+M: программы сверху, ниже настройки в две колонки.

Список, пояснения и значения — stamina/zen_options.py. Рисуется на одном Canvas; клик по
варианту сразу сохраняет его и перерисовывает экран.
"""
from __future__ import annotations

import tkinter as tk

from stamina import zen_options
from stamina.account_view import blend, rrect
from stamina.i18n import t


def _choice(cv, x, y, text, on, p, font, tag, cmd, right, left) -> tuple[float, float]:
    """Вариант ответа; не помещается — с новой строки. Возвращает место для следующего."""
    lh = font.metrics("linespace")
    w = font.measure(text) + 14
    if x + w > right and x > left:
        x, y = left, y + lh + 8
    rrect(cv, x, y, x + w, y + lh + 4, 5, fill=p["main"] if on else p["subalt"], outline="", tags=(tag,))
    i = cv.create_text(x + 7, y + 2, text=text, anchor="nw", fill=p["bg"] if on else p["text"], font=font, tags=(tag,))
    cv.tag_bind(tag, "<Button-1>", lambda _e: (cmd(), "break")[1])
    cv.tag_bind(tag, "<Enter>", lambda _e: (cv.configure(cursor="hand2"),
                                            None if on else cv.itemconfigure(i, fill=p["main"])))
    cv.tag_bind(tag, "<Leave>", lambda _e: (cv.configure(cursor=""),
                                            None if on else cv.itemconfigure(i, fill=p["text"])))
    return x + w + 6, y


def draw(cv: tk.Canvas, opts: dict, p: dict, width: int, *, ui, small, on_change, on_program) -> int:
    """Рисует экран, возвращает его высоту. on_change(key, value), on_program(id)."""
    cv.delete("all")
    cv.create_text(0, 0, text=t("Настройки тренировки"), anchor="nw", fill=p["text"], font=ui)
    cv.create_text(width, 0, text="esc - " + t("назад к тесту"), anchor="ne", fill=p["sub"], font=small)
    soft = blend(p["text"], p["bg"], 0.28)       # пояснения должны читаться, а не угадываться
    lh, sh = ui.metrics("linespace"), small.metrics("linespace")
    now = zen_options.program_of(opts)
    y = lh + 12
    cv.create_text(0, y + 2, text=t("Готовая программа"), anchor="nw", fill=p["sub"], font=small)
    y += sh + 6
    x = 0.0
    for pid, name, _d, _e in zen_options.PROGRAMS:
        x, y = _choice(cv, x, y, t(name), pid == now, p, ui, f"prog_{pid}", lambda i=pid: on_program(i), width, 0)
    y += lh + 10
    about = next((d for i, _n, d, _e in zen_options.PROGRAMS if i == now), "")
    if about:
        i = cv.create_text(0, y, text=t(about), anchor="nw", fill=soft, font=small, width=width)
        y = cv.bbox(i)[3] + 6
    y += 8
    two = width >= 760
    gap = 36
    colw = (width - gap) / 2 if two else width
    ends = [y, y]
    for n, (group, rows) in enumerate(zen_options.GROUPS):
        col = (0 if ends[0] <= ends[1] else 1) if two else 0
        if two and n < 2:
            col = n
        x0, yy = col * (colw + gap), ends[col]
        cv.create_text(x0, yy, text=t(group), anchor="nw", fill=p["main"], font=ui)
        yy += lh + 2
        cv.create_line(x0, yy, x0 + colw, yy, fill=p["subalt"])
        yy += 8
        for key, title, about, choices in rows:
            i = cv.create_text(x0, yy + 2, text=t(title), anchor="nw", fill=p["text"], font=ui, tags=(f"row_{key}",))
            total = sum(ui.measure(t(lab)) + 20 for _v, lab in choices)
            right = x0 + colw
            cx = right - total + 6
            if cx < cv.bbox(i)[2] + 12:          # рядом с названием тесно — варианты ниже
                cx, yy = x0, cv.bbox(i)[3] + 4
            left = cx
            for k, (val, lab) in enumerate(choices):
                cx, yy = _choice(cv, cx, yy, t(lab), opts[key] == val, p, ui, f"opt_{key}_{k}",
                                 lambda key=key, val=val: on_change(key, val), right + 8, left)
            i = cv.create_text(x0, yy + lh + 8, text=t(about), anchor="nw", fill=soft, font=small, width=colw)
            yy = cv.bbox(i)[3] + 12
        ends[col] = yy + 6
        if not two:
            ends = [yy + 6, yy + 6]
    return int(max(ends))
