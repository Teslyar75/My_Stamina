"""«Убрать лишнее»: бортовой ИИ находит в книге то, что не относится к тексту автора, пилот решает.

Поиск — ``book_trim`` (в фоне), здесь — вопрос агенту и окно с галочками. Полная книга не меняется.
"""
from __future__ import annotations

import threading
import tkinter as tk

from stamina import book_trim, monitors, theme
from stamina.adapt import make_vscroll
from stamina.hud import HudButton, HudPanel
from stamina.i18n import t as _t
from stamina.theme import AMBER, BG, CYAN, GREEN, MUTED, PANEL, TEXT, px

KIND_NAMES = {
    "title": _t("Титульный лист"), "publisher": _t("Выходные данные"), "contents": _t("Оглавление"),
    "preface": _t("Предисловие"), "about": _t("Об авторе"), "notes": _t("Примечания"),
    "after": _t("Послесловие и приложения"), "refs": _t("Библиография и указатели"), "ads": _t("Реклама"),
    "pages": _t("Номера страниц и сноски"), "other": _t("Другое"),
}


def asker():
    """Вопрос заселённому агенту; None — агента нет, тогда ищем по признакам."""
    from stamina import book_check, orion
    ok, _exe = orion.available()
    if not ok:
        return None
    rec = orion.active()
    return lambda prompt: book_check.ask_agent(rec, prompt)


def find(app, text: str, title: str, done) -> threading.Thread:
    """Искать в фоне; ``done(plan)`` — в потоке Tk."""
    box: list = []

    def work() -> None:
        try:
            box.append(book_trim.plan(text, asker(), title))
        except Exception:  # noqa: BLE001 — сбой агента не должен оставить кнопку серой
            box.append(book_trim.plan(text, None, title))

    def look() -> None:
        if box:
            done(box[0])
        elif thread.is_alive():
            app.after(120, look)
        else:
            done({"items": [], "by": "rules", "blocks": 0, "words": 0})

    thread = threading.Thread(target=work, daemon=True, name="book-trim")
    thread.start()
    app.after(120, look)
    return thread


class TrimWindow(tk.Toplevel):
    """Находки с галочками: что это, сколько слов и как начинается."""

    def __init__(self, app, plan: dict, on_apply) -> None:
        super().__init__(app)
        self.on_apply = on_apply
        self.items = plan["items"]
        self.vars: list[tk.BooleanVar] = []
        self.title(_t("УБРАТЬ ЛИШНЕЕ"))
        self.configure(bg=BG)
        self.transient(app)
        try:
            self.geometry(monitors.center_geometry(app, px(780), px(560)))
        except tk.TclError:
            pass
        head = tk.Frame(self, bg=BG)
        head.pack(fill=tk.X, padx=px(12), pady=(px(10), 0))
        tk.Label(head, text=_t("УБРАТЬ ЛИШНЕЕ"), bg=BG, fg=CYAN, font=theme.font(12, True)).pack(side=tk.LEFT)
        by_ai = plan["by"] == "ai"
        tk.Label(head, text=_t("Нашёл Орион") if by_ai else _t("Орион недоступен: найдено по признакам"),
                 bg=BG, fg=GREEN if by_ai else AMBER, font=theme.font(9)).pack(side=tk.RIGHT)

        foot = tk.Frame(self, bg=BG)
        foot.pack(side=tk.BOTTOM, fill=tk.X, padx=px(12), pady=px(10))
        HudButton(foot, _t("УБРАТЬ ВЫБРАННОЕ"), self._apply, color=GREEN, height=36, font_size=10).pack(side=tk.LEFT)
        for title, on, color in ((_t("ВЫБРАТЬ ВСЁ"), True, CYAN), (_t("СНЯТЬ ВСЁ"), False, MUTED)):
            HudButton(foot, title, lambda v=on: self._all(v), color=color, height=36, font_size=9).pack(
                side=tk.LEFT, padx=(px(6), 0))
        HudButton(foot, _t("ОТМЕНА"), self.destroy, color=MUTED, height=36, font_size=9).pack(side=tk.RIGHT)
        self.total = tk.Label(self, text="", bg=BG, fg=MUTED, font=theme.font(9), anchor="w")
        self.total.pack(side=tk.BOTTOM, fill=tk.X, padx=px(14), pady=(px(6), 0))

        panel = HudPanel(self, title=_t("НЕ ОТНОСИТСЯ К ТЕКСТУ АВТОРА"))
        panel.pack(fill=tk.BOTH, expand=True, padx=px(12), pady=(px(6), 0))
        body = tk.Frame(panel.body, bg=PANEL)
        body.pack(fill=tk.BOTH, expand=True)
        sb = make_vscroll(body)
        sb.pack(side=tk.RIGHT, fill=tk.Y)
        cv = tk.Canvas(body, bg=PANEL, highlightthickness=0, yscrollcommand=sb.set)
        cv.pack(side=tk.LEFT, fill=tk.BOTH, expand=True)
        sb.configure(command=cv.yview)
        inner = tk.Frame(cv, bg=PANEL)
        win = cv.create_window((0, 0), window=inner, anchor="nw")
        inner.bind("<Configure>", lambda _e: cv.configure(scrollregion=cv.bbox("all")))
        previews: list[tk.Label] = []

        def fit(e) -> None:
            cv.itemconfigure(win, width=e.width)
            for lbl in previews:
                lbl.configure(wraplength=max(px(200), e.width - px(60)))
        cv.bind("<Configure>", fit)
        for x in self.items:
            row = tk.Frame(inner, bg=PANEL)
            row.pack(fill=tk.X, padx=px(4), pady=px(4))
            var = tk.BooleanVar(value=x["sure"])
            var.trace_add("write", lambda *_a: self._sum())
            self.vars.append(var)
            tk.Checkbutton(row, variable=var, text="  " + _t("{0} · {1} сл.").format(
                KIND_NAMES.get(x["kind"], x["kind"]), x["words"]), bg=PANEL, fg=TEXT, activebackground=PANEL,
                activeforeground=TEXT, selectcolor=BG, highlightthickness=0, bd=0, font=theme.font(11, True),
                anchor="w").pack(fill=tk.X)
            lbl = tk.Label(row, text=x["preview"], bg=PANEL, fg=MUTED, font=theme.font(9), justify="left", anchor="w")
            lbl.pack(fill=tk.X, padx=(px(30), 0))
            previews.append(lbl)
        self._sum()
        self.bind("<Escape>", lambda _e: self.destroy())
        try:
            self.grab_set()
        except tk.TclError:
            pass

    def _all(self, on: bool) -> None:
        for v in self.vars:
            v.set(on)

    def ranges(self) -> list[list[int]]:
        return [r for x, v in zip(self.items, self.vars) if v.get() for r in x["ranges"]]

    def _sum(self) -> None:
        words = sum(x["words"] for x, v in zip(self.items, self.vars) if v.get())
        self.total.configure(text=_t("Будет убрано слов: {0}. Полная книга останется на полке.").format(words))

    def _apply(self) -> None:
        chosen = self.ranges()
        self.destroy()
        if chosen:
            self.on_apply(chosen)
