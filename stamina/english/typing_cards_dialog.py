"""Окно «ПРЕДЛОЖЕНИЯ ИЗ КАРТОЧЕК СЛОВ» для раздела «СВОЙ ТЕКСТ»."""
from __future__ import annotations

import threading
import tkinter as tk

from stamina import monitors, theme
from stamina.adapt import FlowFrame, make_vscroll
from stamina.hud import HudButton, HudPanel
from stamina.i18n import t as _t
from stamina.theme import AMBER, BG, CYAN, GREEN, MUTED, PANEL, TEXT, px

from . import glossing, langpack, typing_cards as tc

TITLES = {
    "study": _t("ИЗУЧАЕМЫЕ"),
    "unknown": _t("Не знаю"),
    "review": _t("ПРОВЕРКА СИСТЕМ"),
    "warehouse": _t("СКЛАД КАРТОЧЕК"),
    "known": _t("Знаю"),
}


class TypingCardsDialog(tk.Toplevel):
    """Язык → откуда слова → сколько предложений → галочки → в поле «СВОЕГО ТЕКСТА»."""

    def __init__(self, master, app, on_text) -> None:
        super().__init__(master)
        self.app, self.on_text = app, on_text
        opts = app.store.settings.setdefault("cargo_cards", {})
        self.opts = opts
        opts.setdefault("lang", "en")
        opts["source"] = tc.LESSON                # каждый раз с текущего урока, а не с прошлого выбора
        opts.setdefault("per_word", 1)
        opts.setdefault("total", 20)
        self.offset = self.count = 0
        self.items: list[dict] = []
        self.vars: list[tk.BooleanVar] = []
        self._place: tuple[str, dict] | None = None      # (уровень, урок) из «Пути»
        self._lesson: list[dict] = []
        self._data = None                         # (прогресс, словарь) выбранного языка
        self._gen = 0
        self.title(_t("ПРЕДЛОЖЕНИЯ ИЗ КАРТОЧЕК СЛОВ"))
        self.configure(bg=BG)
        self.transient(app)
        try:
            self.geometry(monitors.center_geometry(app, px(920), px(680)))
        except tk.TclError:
            pass

        self._label(self, _t("ПРЕДЛОЖЕНИЯ ИЗ КАРТОЧЕК СЛОВ"), CYAN, 13, True).pack(anchor="w", padx=px(12), pady=(px(10), 0))
        self._label(self, _t("Выберите язык и слова, отметьте предложения — они попадут в поле текста. Под набором будет перевод из карточки. "
                             "Нет нужной раскладки — включите «Без умлаутов» в обработке."),
                    MUTED, 9).pack(anchor="w", padx=px(12))
        self.row_lang = FlowFrame(self, bg=BG, padx=4, pady=2)
        self.row_src = FlowFrame(self, bg=BG, padx=4, pady=2)
        self.row_lists = FlowFrame(self, bg=BG, padx=4, pady=2)
        self.row_num = FlowFrame(self, bg=BG, padx=4, pady=2)
        for r in (self.row_lang, self.row_src, self.row_lists, self.row_num):
            r.pack(fill=tk.X, padx=px(12), pady=(px(3), 0))
        self.lang_btns = {}
        for code in tc.LANGS:
            pack = langpack.get(code)
            self.lang_btns[code] = self.row_lang.add(HudButton(
                self.row_lang, pack.title, lambda c=code: self.set_lang(c), height=30, font_size=9))
        self.num_btns = {}
        for key, cap, values in (("per_word", _t("ПРЕДЛОЖЕНИЙ НА СЛОВО"), tc.PER_WORD), ("total", _t("ВСЕГО"), tc.TOTALS)):
            self.row_num.add(self._label(self.row_num, cap, MUTED, 8, True))
            for v in values:
                self.num_btns[key, v] = self.row_num.add(HudButton(
                    self.row_num, str(v), lambda k=key, n=v: self._set_num(k, n), height=26, width=44, font_size=9))

        foot = tk.Frame(self, bg=BG)
        foot.pack(side=tk.BOTTOM, fill=tk.X, padx=px(12), pady=px(10))
        HudButton(foot, _t("ЗАМЕНИТЬ ТЕКСТ"), lambda: self._apply(False), color=GREEN, height=36,
                  font_size=10).pack(side=tk.LEFT)
        HudButton(foot, _t("ДОБАВИТЬ В КОНЕЦ"), lambda: self._apply(True), color=CYAN, height=36,
                  font_size=10).pack(side=tk.LEFT, padx=px(6))
        HudButton(foot, _t("ВЫБРАТЬ ВСЁ"), lambda: self._check(True), color=MUTED, height=36, font_size=9).pack(side=tk.LEFT)
        HudButton(foot, _t("СНЯТЬ ВСЁ"), lambda: self._check(False), color=MUTED, height=36, font_size=9).pack(
            side=tk.LEFT, padx=px(6))
        HudButton(foot, _t("ОТМЕНА"), self.destroy, color=MUTED, height=36, font_size=9).pack(side=tk.RIGHT)

        nav = tk.Frame(self, bg=BG)
        nav.pack(fill=tk.X, padx=px(12), pady=(px(6), 0))
        self.info = self._label(nav, "", AMBER, 9, True)
        self.info.pack(side=tk.LEFT)
        self.btn_next = HudButton(nav, "▶", lambda: self._page(1), height=26, width=40)
        self.btn_next.pack(side=tk.RIGHT)
        self.btn_prev = HudButton(nav, "◀", lambda: self._page(-1), height=26, width=40)
        self.btn_prev.pack(side=tk.RIGHT, padx=px(4))

        panel = HudPanel(self, title=_t("ПРЕДЛОЖЕНИЯ"))
        panel.pack(fill=tk.BOTH, expand=True, padx=px(12), pady=(px(4), 0))
        sb = make_vscroll(panel.body)
        sb.pack(side=tk.RIGHT, fill=tk.Y)
        self.cv = tk.Canvas(panel.body, bg=PANEL, highlightthickness=0, yscrollcommand=sb.set, yscrollincrement=px(20))
        self.cv.pack(side=tk.LEFT, fill=tk.BOTH, expand=True)
        sb.configure(command=self.cv.yview)
        self.inner = tk.Frame(self.cv, bg=PANEL)
        win = self.cv.create_window((0, 0), window=self.inner, anchor="nw")
        self.inner.bind("<Configure>", lambda _e: self.cv.configure(scrollregion=self.cv.bbox("all")))
        self.cv.bind("<Configure>", lambda e: e.width > 1 and self.cv.itemconfigure(win, width=e.width))
        self.bind("<MouseWheel>", lambda e: self.cv.yview_scroll(-3 if e.delta > 0 else 3, "units"))
        self.bind("<Button-4>", lambda _e: self.cv.yview_scroll(-3, "units"))
        self.bind("<Button-5>", lambda _e: self.cv.yview_scroll(3, "units"))
        self.bind("<Escape>", lambda _e: self.destroy())
        try:
            self.grab_set()
        except tk.TclError:
            pass
        self.set_lang(opts["lang"] if opts["lang"] in tc.LANGS else "en")

    @staticmethod
    def _label(parent, text, fg, size, bold=False, **kw) -> tk.Label:
        return tk.Label(parent, text=text, bg=parent.cget("bg"), fg=fg, font=theme.font(size, bold),
                        anchor="w", justify="left", wraplength=px(880), **kw)

    # -- данные --------------------------------------------------------------------
    def set_lang(self, code: str) -> None:
        self.opts["lang"], self.offset, self._data = code, 0, None
        self.opts["source"] = tc.LESSON
        for c, b in self.lang_btns.items():
            b.set_active(c == code)
        self._clear()
        self.info.configure(text=_t("ЗАГРУЗКА СЛОВАРЯ…"))
        self._gen += 1
        gen = self._gen
        from stamina import storage
        from stamina.mobile_module.service import _load
        glossing.attach(self.master.winfo_toplevel())
        scr, prog = _load(self.app, storage.DATA_DIR, code)
        cache = self.app.__dict__.setdefault("_typing_vocab", {})
        vocab = getattr(scr, "vocab", None) or cache.get(code)
        fresh = vocab is None
        if fresh:
            vocab = cache[code] = langpack.get(code).make_vocab()
        done: list = []

        def work() -> None:
            if fresh:
                vocab.load()
            try:
                from stamina.languages.path_data import current_lesson
                place = current_lesson(langpack.get(code), prog)
                done.append((place, tc.lesson_words(place[1]) if place else []))
            except Exception:  # noqa: BLE001 — нет уроков: остаются остальные источники
                from stamina import speedread_hook
                speedread_hook._log(__import__("traceback").format_exc())
                done.append((None, []))
        threading.Thread(target=work, daemon=True, name="typing-cards").start()

        def wait() -> None:
            if gen != self._gen or not self.winfo_exists():
                return
            if not vocab.ready or not done:
                self.after(80, wait)
                return
            self._data = (prog, vocab)
            self._place, self._lesson = done[0]
            self._fill_sources()
            self.reload()
        wait()

    def _fill_sources(self) -> None:
        for r in (self.row_src, self.row_lists):
            for w in r.winfo_children():
                w.destroy()
        self.src_btns = {}
        found = tc.sources(*self._data)
        if self._lesson:
            level, lesson = self._place
            self.src_btns[tc.LESSON] = self.row_src.add(HudButton(
                self.row_src, f"{_t('ТЕКУЩИЙ УРОК')} {level} · {lesson['index']} · {len(self._lesson)}",
                lambda: self.set_source(tc.LESSON), height=28, font_size=9, color=GREEN))
        if self.opts["source"] not in {*self.src_btns, *(sid for sid, _n, _c in found)}:
            self.opts["source"] = "study"
        for sid, name, n in found:
            row = self.row_lists if name else self.row_src
            self.src_btns[sid] = row.add(HudButton(
                row, f"{(name or TITLES[sid])[:24]} · {n}", lambda s=sid: self.set_source(s), height=28, font_size=9,
                color=AMBER if name else CYAN))

    def set_source(self, sid: str) -> None:
        self.opts["source"], self.offset = sid, 0
        self.reload()

    def _set_num(self, key: str, value: int) -> None:
        self.opts[key], self.offset = value, 0
        self.reload()

    def _page(self, step: int) -> None:
        new = self.offset + step * self.opts["total"]
        if 0 <= new < self.count:
            self.offset = new
            self.reload()

    def _clear(self) -> None:
        self.items, self.vars = [], []
        for w in self.inner.winfo_children():
            w.destroy()

    def reload(self) -> None:
        for (key, v), b in self.num_btns.items():
            b.set_active(self.opts[key] == v)
        if self._data is None:
            return
        for sid, b in self.src_btns.items():
            b.set_active(sid == self.opts["source"])
        self._clear()
        self.items, self.count = tc.rows(*self._data, self.opts["source"], per_word=self.opts["per_word"],
                                         limit=self.opts["total"], offset=self.offset, lesson=self._lesson)
        self.btn_prev.set_enabled(self.offset > 0)
        self.btn_next.set_enabled(self.offset + len(self.items) < self.count)
        if not self.items:
            self.info.configure(text=_t("Здесь пока нет слов с предложениями"))
            return
        text = _t("Предложения {0}–{1} из {2}").format(
            self.offset + 1, self.offset + len(self.items), self.count)
        if self.opts["source"] == tc.LESSON:
            text = glossing.tr(self._place[1]["topic"], self.opts["lang"]) + " · " + text
        self.info.configure(text=text)
        for it in self.items:
            row = tk.Frame(self.inner, bg=PANEL)
            row.pack(fill=tk.X, padx=px(4), pady=px(3))
            var = tk.BooleanVar(value=True)
            self.vars.append(var)
            tk.Checkbutton(row, variable=var, bg=PANEL, activebackground=PANEL, selectcolor=BG,
                           fg=GREEN, activeforeground=GREEN, highlightthickness=0, bd=0).pack(side=tk.LEFT, anchor="n")
            self._label(row, it["word"], AMBER, 10, True, width=16).pack(side=tk.LEFT, anchor="n")
            body = tk.Frame(row, bg=PANEL)
            body.pack(side=tk.LEFT, fill=tk.X, expand=True)
            for text, fg, size in ((it["en"], TEXT, 11), (glossing.tr(it["ru"], self.opts["lang"]), MUTED, 9)):
                lab = self._label(body, text, fg, size)
                lab.configure(wraplength=px(640))
                lab.pack(anchor="w")
                lab.bind("<Button-1>", lambda _e, v=var: v.set(not v.get()))
        self.cv.yview_moveto(0)

    def _check(self, on: bool) -> None:
        for v in self.vars:
            v.set(on)

    def selected(self) -> list[dict]:
        return [i for i, v in zip(self.items, self.vars) if v.get()]

    def _apply(self, append: bool) -> None:
        chosen = self.selected()
        if not chosen:
            self.info.configure(text=_t("Отметьте хотя бы одно предложение"))
            return
        tc.remember(self.opts["lang"], chosen)
        self.app.store.save_settings()
        self.destroy()
        self.on_text(tc.join(chosen), append)
