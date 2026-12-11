"""СТАНДАРТ: набор словами слева, сканер справа — одна раскладка.

Слева карточки выбранного набора (номер по частоте, слово, часть речи,
сложность, «✓ знаю», «в отсек»). Справа — целый ScannerPage. Список
заполняется порциями по мере прокрутки, как карта уроков в грамматике.
"""
from __future__ import annotations

import random
import tkinter as tk

from stamina.hud import HudButton
from stamina.i18n import t as _t
from stamina.theme import AMBER, BG, CYAN, GREEN, LINE_HI, MUTED, PANEL, TEXT, px

from .pages_main import ScannerPage, SetsPage
from .ui import DIFF_COLOR, Flow, L, ScrollFrame, entry
from .vocab import DIFF_RU, POS_FILTER, POS_SHORT, SETS

STATUS_OPTIONS = [("all", _t("ВСЕ")), ("known", _t("ЗНАЮ")), ("unknown", _t("НЕ ЗНАЮ")),
                  ("review", _t("НА ПОВТОРЕНИИ"))]
LEN_OPTIONS = [("all", _t("ВСЕ")), ("short", "1–4"), ("mid", "5–7"), ("long", "8+")]
DIFF_OPTIONS = [("all", _t("ВСЕ")), ("easy", _t("ЛЁГК.")), ("medium", _t("СРЕД.")),
                ("tricky", _t("ТРУД."))]
SORT_OPTIONS = [("random", _t("СЛУЧАЙНО")), ("freq", _t("ЧАСТОТА")), ("alpha", "A→Z"),
                ("difficulty", _t("СЛОЖНОСТЬ"))]


class SetsScannerSplit(SetsPage):
    """Список набора слева, сканер выбранного слова справа."""

    CHUNK = 40          # сколько карточек список строит за один заход

    def __init__(self, master, ctx, build_list: bool = True) -> None:
        tk.Frame.__init__(self, master, bg=BG)
        self.ctx = ctx
        self.show_level = False   # метка уровня CEFR в строке слова
        self.f = {"set": ctx.progress.settings["current_set"], "q": "", "status": "all",
                  "len": "all", "pos": "all", "diff": "all", "sort": "random",
                  "seed": random.randint(1, 10 ** 6)}
        self.page = 0
        self.items: list[dict] = []
        self.groups: dict[str, dict] = {}
        self.btn_set: dict[str, HudButton] = {}
        self._rows: dict[str, tk.Frame] = {}
        self._known_btns: dict[str, HudButton] = {}
        self._list_btns: dict[str, HudButton] = {}
        self._slug: str | None = None
        self._built_n = 0
        self.shown = self.CHUNK
        self._fopen = False
        self._chunk_after = None
        self._build_split()
        self._watch_bottom()
        if build_list:    # CEFR строит список сам, один раз
            self.apply()

    # -- каркас ---------------------------------------------------------------
    def _build_split(self) -> None:
        self.grid_rowconfigure(0, weight=1)
        self.grid_columnconfigure(0, weight=0, minsize=px(380))
        self.grid_columnconfigure(1, weight=1)

        left = tk.Frame(self, bg=BG)
        left.grid(row=0, column=0, sticky="nsew", padx=(px(8), px(4)), pady=px(4))
        right = tk.Frame(self, bg=BG)
        right.grid(row=0, column=1, sticky="nsew", padx=(px(4), px(8)), pady=px(4))
        tk.Frame(self, bg=LINE_HI, width=1).grid(row=0, column=0, sticky="nse")

        # наборы (частотные наборы: S-1000, S-3000, S-10K, S-20K, S-DEV)
        self.setrow = tk.Frame(left, bg=BG)
        self.setrow.pack(fill=tk.X)
        set_flow = Flow(self.setrow, gap=2)
        set_flow.pack(fill=tk.X)
        for sid, _lim, _name, _sub, code in SETS:
            bt = HudButton(set_flow, code, lambda s=sid: self.open_set(s), height=26, font_size=8)
            set_flow.add(bt)
            self.btn_set[sid] = bt
        self._set_flow = set_flow

        # поиск + управление списком
        self.srow = tk.Frame(left, bg=BG)
        self.srow.pack(fill=tk.X, pady=(px(4), 0))
        L(self.srow, _t("ПОИСК"), fg=MUTED, size=8, bold=True, bg=BG).pack(side=tk.LEFT)
        self.q = entry(self.srow, width=12, size=10)
        self.q.pack(side=tk.LEFT, fill=tk.X, expand=True, padx=px(6), ipady=px(2))
        self.q.bind("<KeyRelease>", lambda _e: self._set("q", self.q.get()))

        crow = tk.Frame(left, bg=BG)
        crow.pack(fill=tk.X, pady=(px(4), 0))
        self.count = L(crow, "", fg=CYAN, size=8, bold=True, mono=True, bg=BG)
        self.count.pack(side=tk.LEFT)
        HudButton(crow, _t("✕ СБРОС"), self.reset, color=AMBER, height=24, font_size=7).pack(
            side=tk.RIGHT, padx=px(2))
        HudButton(crow, _t("⤨ ПЕРЕМЕШАТЬ"), self.shuffle, height=24, font_size=7).pack(
            side=tk.RIGHT, padx=px(2))
        HudButton(crow, _t("ФИЛЬТРЫ ▾"), self.toggle_filters, height=24, font_size=7).pack(
            side=tk.RIGHT, padx=px(2))

        self.summary = L(left, "", fg=MUTED, size=8, bg=BG)
        self.summary.pack(fill=tk.X, pady=(px(3), 0))

        # фильтры — свёрнуты под кнопкой, чтобы список оставался высоким
        self.filter_box = tk.Frame(left, bg=PANEL)
        self._filter_row(self.filter_box, _t("СТАТУС"), "status", STATUS_OPTIONS)
        self._filter_row(self.filter_box, _t("ДЛИНА"), "len", LEN_OPTIONS)
        self._filter_row(self.filter_box, _t("СЛОЖНОСТЬ"), "diff", DIFF_OPTIONS)
        self._filter_row(self.filter_box, _t("СОРТИРОВКА"), "sort", SORT_OPTIONS)
        self._filter_row(self.filter_box, _t("ЧАСТЬ РЕЧИ"), "pos", POS_FILTER)

        self.sf = ScrollFrame(left, bg=BG)
        self.sf.pack(fill=tk.BOTH, expand=True, pady=(px(4), 0))
        self.sf.autohide = True
        self.sf.inner.configure(bg=BG)

        # сканер справа: настоящий, если контекст это умеет (реальный отсек).
        # Тестовые заглушки хаба без микрофона/озвучки получают простое место —
        # сам хаб от этого не перестаёт работать.
        self.scanner = None
        if all(hasattr(self.ctx, name) for name in ("asr", "say", "list_menu")):
            self.scanner = self._make_scanner(right)
            self.scanner.pack(fill=tk.BOTH, expand=True)
            # синхронизация: когда сканер меняет "знаю", обновляем левый список
            if hasattr(self.scanner, "on_known_change"):
                self.scanner.on_known_change = self._on_scanner_known_change

    def hide_frequency_sets(self) -> None:
        """Скрыть ряд частотных наборов (S-1000...S-DEV) — для режима CEFR."""
        self._set_flow.pack_forget()

    def show_frequency_sets(self) -> None:
        """Показать ряд частотных наборов — для режима СТАНДАРТ."""
        self._set_flow.pack(fill=tk.X)

    def _make_scanner(self, parent):
        """Второй ScannerPage. Тестовые заглушки контекста не знают смысла slow —
        на время сборки пропускаем лишний аргумент, у настоящего экрана он есть."""
        orig = getattr(self.ctx, "audio_button", None)

        def safe(parent_, label, text_fn, **kw):
            try:
                return orig(parent_, label, text_fn, **kw)
            except TypeError:
                kw.pop("slow", None)
                return orig(parent_, label, text_fn, **kw)

        try:
            if orig is not None:
                self.ctx.audio_button = safe
            return ScannerPage(parent, self.ctx)
        finally:
            if orig is not None:
                self.ctx.audio_button = orig

    def _filter_row(self, parent, title: str, key: str, options) -> None:
        row = tk.Frame(parent, bg=PANEL)
        row.pack(fill=tk.X, padx=px(4), pady=px(1))
        L(row, title, fg=MUTED, size=7, bold=True, bg=PANEL).pack(side=tk.LEFT, padx=(px(2), px(4)))
        flow = Flow(row, gap=1)
        flow.pack(side=tk.LEFT, fill=tk.X, expand=True)
        self.groups[key] = {}
        for val, text in options:
            bt = HudButton(flow, text, lambda k=key, v=val: self._set(k, v), height=22, font_size=7)
            flow.add(bt)
            self.groups[key][val] = bt

    def toggle_filters(self) -> None:
        self._fopen = not self._fopen
        if self._fopen:
            self.filter_box.pack(fill=tk.X, pady=(px(3), 0), before=self.sf)
        else:
            self.filter_box.pack_forget()

    # -- данные и список ------------------------------------------------------
    def _page_size(self) -> int:
        return self.CHUNK

    def open_set(self, sid: str) -> None:
        self.f["set"] = sid
        self.ctx.progress.settings["current_set"] = sid
        self.ctx.progress.save()
        self.page = 0
        hub = self.ctx.pages.get("sets")
        if hasattr(hub, "focus_standard"):
            hub.focus_standard()
        self.apply()

    def apply(self, keep_page: bool = False) -> None:
        f = self.f
        self.items = self.ctx.vocab.filtered(f["set"], query=f["q"], status=f["status"],
                                             length=f["len"], pos=f["pos"], diff=f["diff"],
                                             sort=f["sort"], seed=f["seed"], progress=self.ctx.progress)
        for sid, bt in self.btn_set.items():
            bt.set_active(sid == f["set"])
        for key, btns in self.groups.items():
            for val, bt in btns.items():
                bt.set_active(f[key] == val)
        name = next((s for s in SETS if s[0] == f["set"]), SETS[0])
        words = self.ctx.vocab.in_set(f["set"])
        known = self.ctx.progress.known_or_learned([w["slug"] for w in words])
        self.summary.configure(text=_t("СЕКТОР {0} · {1} · знаю {2}/{3}").format(
            name[4], name[2].upper(), known, len(words)))
        self.count.configure(text=_t("НАЙДЕНО: {0}").format(len(self.items)))
        self.render()

    def refresh(self) -> None:
        self.apply(keep_page=True)

    def render(self) -> None:
        for row in self._rows.values():
            row.destroy()
        self._rows.clear()
        self._known_btns.clear()
        self._list_btns.clear()
        self._built_n = 0
        self.shown = min(len(self.items), self.CHUNK)
        self._render_chunk()
        if not self._slug or self._slug not in {w["slug"] for w in self.items}:
            self._slug = self.items[0]["slug"] if self.items else None
        self._paint_selection()
        if self._slug and self.scanner is not None:
            self.scanner.set_word(self._slug)
            self.scanner.refresh()

    def _render_chunk(self) -> None:
        end = min(len(self.items), self.shown)
        for w in self.items[self._built_n:end]:
            self._row(self.sf.inner, w)
        self._built_n = end

    def load_more(self, n: int | None = None) -> None:
        if self._built_n >= len(self.items):
            return
        self.shown = min(len(self.items), self.shown + (n or self.CHUNK))
        self._render_chunk()

    def _watch_bottom(self) -> None:
        """Докрутили список до низа — достроить следующую порцию карточек."""
        try:
            if not self.winfo_exists():
                return
            if self.shown < len(self.items) and self.sf.canvas.yview()[1] >= 0.995:
                self.load_more()
        except tk.TclError:
            return
        self._chunk_after = self.after(300, self._watch_bottom)

    def _row(self, parent, w: dict) -> None:
        slug = w["slug"]
        row = tk.Frame(parent, bg=PANEL, highlightthickness=2,
                       highlightbackground=LINE_HI, cursor="hand2")
        row.pack(fill=tk.X, padx=px(2), pady=px(2))
        self._rows[slug] = row

        head = tk.Frame(row, bg=PANEL)
        head.pack(fill=tk.X, padx=px(8), pady=(px(5), 0))
        num = L(head, f"#{w['rank']}", fg=MUTED, size=7, mono=True, bg=PANEL)
        num.pack(side=tk.LEFT)
        word = L(head, w["word"], fg=TEXT, size=12, bold=True, bg=PANEL)
        word.pack(side=tk.LEFT, padx=px(8))
        diff = w.get("difficulty", "medium")
        L(head, DIFF_RU.get(diff, diff), fg=DIFF_COLOR.get(diff, CYAN), size=7, bold=True,
          bg=PANEL).pack(side=tk.RIGHT)
        L(head, POS_SHORT.get(w["pos"], (w["pos"] or "?").upper()), fg=MUTED, size=7,
          bold=True, bg=PANEL).pack(side=tk.RIGHT, padx=px(4))
        if self.show_level and w.get("level"):
            L(head, str(w["level"]), fg=GREEN, size=7, bold=True, bg=PANEL).pack(side=tk.RIGHT, padx=px(4))

        btns = tk.Frame(row, bg=PANEL)
        btns.pack(fill=tk.X, padx=px(8), pady=(px(3), px(5)))
        kb = HudButton(btns, _t("○ НЕ ЗНАЮ"), lambda s=slug: self._toggle_known(s),
                       height=20, font_size=7, width=72, color=MUTED)
        kb.pack(side=tk.LEFT)
        lb = HudButton(btns, _t("⊞ В ОТСЕК"), lambda s=slug, b=kb: self._open_lists(s, b),
                       height=20, font_size=7, width=76, color=AMBER)
        lb.pack(side=tk.LEFT, padx=px(4))
        self._known_btns[slug] = kb
        self._list_btns[slug] = lb

        for widget in (row, head, num, word):
            widget.bind("<Button-1>", lambda _e, s=slug: self._select(s))
        self._refresh_card(slug)

    def _refresh_card(self, slug: str) -> None:
        p = self.ctx.progress
        known = p.is_known(slug) or p.is_learned(slug)
        kb = self._known_btns.get(slug)
        if kb is not None:
            kb.set_text(_t("✓ ЗНАЮ") if known else _t("○ НЕ ЗНАЮ"))
            kb.set_active(known)
            kb.set_color(GREEN if known else MUTED)
        lb = self._list_btns.get(slug)
        if lb is not None:
            inl = p.lists_of(slug)
            lb.set_text(_t("⊞ {0}").format(len(inl)) if inl else _t("⊞ В ОТСЕК"))

    def _toggle_known(self, slug: str) -> None:
        p = self.ctx.progress
        p.set_known(slug, not p.is_known(slug))
        # слово сразу уходит из списка, если стало "знаю"
        if p.is_known(slug):
            self.items = [w for w in self.items if w["slug"] != slug]
            self.count.configure(text=_t("НАЙДЕНО: {0}").format(len(self.items)))
            # если текущее выбранное слово ушло — переключить сканер на следующее
            if self._slug == slug:
                self._slug = self.items[0]["slug"] if self.items else None
            self.render()
        else:
            self._refresh_card(slug)
            self.apply(keep_page=True)
        self.ctx.changed()

    def _on_scanner_known_change(self, slug: str) -> None:
        """Вызывается из ScannerPage когда меняется статус 'знаю'."""
        p = self.ctx.progress
        if p.is_known(slug):
            self.items = [w for w in self.items if w["slug"] != slug]
            self.count.configure(text=_t("НАЙДЕНО: {0}").format(len(self.items)))
            if self._slug == slug:
                self._slug = self.items[0]["slug"] if self.items else None
            self.render()
        else:
            self._refresh_card(slug)
            self.apply(keep_page=True)

    def _open_lists(self, slug: str, widget) -> None:
        def after():
            p = self.ctx.progress
            inl = p.lists_of(slug)
            if inl:
                # слово добавлено в отсек — убрать из списка
                self.items = [w for w in self.items if w["slug"] != slug]
                self.count.configure(text=_t("НАЙДЕНО: {0}").format(len(self.items)))
                if self._slug == slug:
                    self._slug = self.items[0]["slug"] if self.items else None
                self.render()
            else:
                self._refresh_card(slug)
        self.ctx.list_menu(widget, slug, None, after)

    def _select(self, slug: str) -> None:
        self._slug = slug
        self._paint_selection()
        if self.scanner is not None:
            self.scanner.set_word(slug)
            self.scanner.refresh()

    def _paint_selection(self) -> None:
        for slug, row in self._rows.items():
            try:
                row.configure(highlightbackground=AMBER if slug == self._slug else LINE_HI)
            except tk.TclError:
                return

    # -- клавиши --------------------------------------------------------------
    def on_key(self, e) -> None:
        if e.keysym in ("End", "Next", "Page_Down"):
            self.load_more()
            return
        if self.scanner is not None and hasattr(self.scanner, "on_key"):
            return self.scanner.on_key(e)

    def on_key_up(self, e) -> None:
        if self.scanner is not None and hasattr(self.scanner, "on_key_up"):
            return self.scanner.on_key_up(e)
