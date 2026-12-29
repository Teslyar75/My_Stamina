"""«Убрать лишнее»: бортовой ИИ находит в книге то, что не относится к тексту автора, пилот решает.

Поиск — ``book_trim`` (в фоне), здесь — вопрос агенту и окно с галочками. Полная книга не меняется.
"""
from __future__ import annotations

import threading
import time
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


WAIT_S = 120              # дольше агента не ждём: показываем найденное по признакам


def asker():
    """Вопрос заселённому агенту; None — агента нет, тогда ищем по признакам."""
    from stamina import orion
    ok, _exe = orion.available()
    if not ok:
        return None
    rec = orion.active()

    def ask(prompt: str) -> str:
        res = orion.run_profile(rec, prompt, profile="orion-recon", talk=False, timeout=WAIT_S * 0.7)
        return "" if res.error else res.reply or ""
    return ask


class Search:
    """Поиск в фоне; ``done(plan)`` — один раз, в потоке Tk. ``skip()`` — не ждать агента."""

    def __init__(self, app, text: str, title: str, done) -> None:
        self.app, self.text, self.title, self.done = app, text, title, done
        self.box: list = []
        self.until = time.monotonic() + WAIT_S
        threading.Thread(target=self._work, daemon=True, name="book-trim").start()
        app.after(120, self._look)

    def _work(self) -> None:
        try:
            self.box.append(book_trim.plan(self.text, asker(), self.title))
        except Exception:  # noqa: BLE001 — сбой агента не должен оставить кнопку серой
            self.until = 0

    def skip(self) -> None:
        self.until = 0

    def _look(self) -> None:
        if self.box:
            self.done(self.box[0])
        elif time.monotonic() >= self.until:
            self.done(book_trim.plan(self.text, None, self.title))
        else:
            self.app.after(120, self._look)


class TrimWindow(tk.Toplevel):
    """Находки с галочками: что это, сколько слов и как начинается."""

    def __init__(self, app, plan: dict, on_apply, *, shelf: bool = True) -> None:
        super().__init__(app)
        self.on_apply = on_apply
        self.shelf = shelf                           # книга с полки: полная остаётся там же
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
        tk.Label(head, text=_t("Нашёл Орион") if by_ai else _t("Без ИИ: найдено по признакам"),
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
        text = _t("Будет убрано слов: {0}. Полная книга останется на полке.") if self.shelf else _t("Будет убрано слов: {0}.")
        self.total.configure(text=text.format(words))

    def _apply(self) -> None:
        chosen = self.ranges()
        self.destroy()
        if chosen:
            self.on_apply(chosen)
