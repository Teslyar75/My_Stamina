"""Список вкладки ГЛАГОЛЫ: все глаголы карточками, как слова в «Наборах».

Разделы «Основной список / Знаю / Не знаю», поиск, фильтры, итог. Показывается окно списка порциями:
вниз — прокруткой, к самому концу (там возвращённые глаголы) — кнопкой «В КОНЕЦ».
Данные и порядок — stamina/languages/path_data.VerbDeck.
"""
from __future__ import annotations

import tkinter as tk

from stamina.hud import HudButton
from stamina.i18n import t as _t
from stamina.languages import lesson_path as lp
from stamina.languages.path_page import STATUS
from stamina.theme import AMBER, BG, CYAN, GREEN, LINE, LINE_HI, MUTED, PANEL, TEXT, px

from . import glossing
from .sort_views import SortTabs
from .ui import Flow, L, ScrollFrame, entry

LEVELS = ("A1", "A2", "B1", "B2", "C1", "C2")


class VerbList(tk.Frame):
    CHUNK = 30          # столько карточек в одной порции
    STEP = 6            # столько строим за один заход цикла событий: окно не замирает

    def __init__(self, master, ctx, deck, on_pick, on_sort) -> None:
        super().__init__(master, bg=BG, width=px(280), highlightthickness=1, highlightbackground=LINE)
        self.pack_propagate(False)
        self.ctx, self.deck, self.on_pick, self.on_sort = ctx, deck, on_pick, on_sort
        self.f = {"view": "main", "kind": "", "status": "", "level": "", "q": ""}
        self.items: list[dict] = []
        self.counts = dict.fromkeys(lp.VERB_VIEWS, 0)
        self.slug = ""
        self.tiles: dict[str, tk.Frame] = {}
        self.first = self.last = 0          # показаны карточки items[first:last]
        self._gen = 0
        self._stale = True                  # карточки строятся, только когда список виден
        self._goto: float | None = None
        self._build()
        self.apply()
        self.bind("<Map>", lambda _e: self._stale and self._rebuild())
        self._watch()

    # -- каркас ---------------------------------------------------------------
    def _build(self) -> None:
        self.sort_tabs = SortTabs(self, lambda v: self.set("view", v))
        self.sort_tabs.pack(fill=tk.X, padx=px(6), pady=(px(6), 0))
        self.sort_tabs.hint.pack_forget()       # кнопки на карточках говорят то же самое
        row = tk.Frame(self, bg=BG)
        row.pack(fill=tk.X, padx=px(6), pady=(px(4), 0))
        L(row, _t("ПОИСК"), fg=MUTED, size=8, bold=True, bg=BG).pack(side=tk.LEFT)
        self.q = entry(row, width=12, size=10)
        self.q.pack(side=tk.LEFT, fill=tk.X, expand=True, padx=(px(6), 0), ipady=px(2))
        self.q.bind("<KeyRelease>", lambda _e: self.set("q", self.q.get().strip()))
        self.chips: dict[tuple[str, str], HudButton] = {}
        row = tk.Frame(self, bg=BG)
        row.pack(fill=tk.X, padx=px(6), pady=(px(4), 0))
        self.btn_filters = HudButton(row, _t("ФИЛЬТРЫ ▾"), self.toggle_filters, height=22, font_size=7)
        self.btn_filters.pack(side=tk.LEFT)
        HudButton(row, _t("⤓ В КОНЕЦ"), self.to_end, height=22, font_size=7).pack(side=tk.RIGHT)
        HudButton(row, "⤒", self.to_start, height=22, font_size=9, width=28).pack(side=tk.RIGHT, padx=px(3))
        self.filters = tk.Frame(self, bg=PANEL)
        for key, options in (("kind", [("", ""), ("irregular", ""), ("regular", "")]),
                             ("status", [("", _t("ВСЕ")), *((k, v[1]) for k, v in STATUS.items())]),
                             ("level", [("", _t("ВСЕ")), *((x, x) for x in LEVELS)])):
            self._chip_row(self.filters, key, options).pack(fill=tk.X, padx=px(4), pady=px(2))
        self.total = L(self, "", fg=MUTED, size=8, bg=BG, wraplength=px(262), justify="left")
        self.total.pack(fill=tk.X, padx=px(6), pady=(px(3), 0))
        self.bar = tk.Frame(self, bg=LINE, height=px(3))
        self.bar.pack(fill=tk.X, padx=px(6), pady=px(3))
        self.bar_on = tk.Frame(self.bar, bg=GREEN)
        self.sf = ScrollFrame(self, bg=BG)
        self.sf.autohide = True
        self.sf.inner.configure(bg=BG)
        self.sf.pack(fill=tk.BOTH, expand=True, padx=px(4), pady=(0, px(4)))
        self.above = HudButton(self.sf.inner, _t("▲ ПОКАЗАТЬ ВЫШЕ"), self.show_above, height=24, font_size=7)
        self.empty = L(self.sf.inner, _t("Здесь пока пусто"), fg=MUTED, size=9, bg=BG)

    def _chip_row(self, parent, key: str, options) -> Flow:
        flow = Flow(parent, gap=2)
        for val, text in options:
            b = HudButton(flow, text or "0", lambda v=val: self.set(key, v), height=22, font_size=7)
            flow.add(b)
            self.chips[key, val] = b
        return flow

    def toggle_filters(self) -> None:
        if self.filters.winfo_manager():
            self.filters.pack_forget()
        else:
            self.filters.pack(fill=tk.X, padx=px(6), pady=(px(3), 0), before=self.total)
        self._paint_top()

    # -- данные ---------------------------------------------------------------
    def set(self, key: str, value: str) -> None:
        if self.f[key] != value:
            self.f[key] = value
            self.apply()

    def apply(self, keep: bool = False) -> None:
        """Перечитать раздел. keep — остаться на том же месте списка."""
        data = self.deck.view(**self.f)
        same = [x["key"] for x in data["items"]] == [x["key"] for x in self.items]
        self.items, self.counts, self.kinds, self.info = data["items"], data["counts"], data["kinds"], data["info"]
        self._paint_top()
        if same and self.tiles:
            return
        size = max(self.CHUNK, self.last - self.first) if keep else self.CHUNK
        self.first = min(self.first, max(0, len(self.items) - size)) if keep else 0
        self.last = min(len(self.items), self.first + size)
        self._rebuild(self.sf.canvas.yview()[0] if keep else 0.0)

    def _paint_top(self) -> None:
        self.sort_tabs.paint(self.f["view"], self.counts)
        for val, name in (("", _t("Все глаголы")), ("irregular", _t("Неправильные")), ("regular", _t("Правильные"))):
            n = self.kinds.get(val)
            self.chips["kind", val].set_text(name if n is None else f"{name} · {n}")
        for (key, val), b in self.chips.items():
            b.set_active(self.f[key] == val)
        # свёрнутый фильтр не должен теряться: кнопка светится, пока он сужает список
        self.btn_filters.set_active(bool(self.filters.winfo_manager() or any(self.f[k] for k in ("kind", "status", "level"))))
        done, total = self.info["done"], self.info["total"]
        self.total.configure(text=_t("Всего {0} · показано {1} · изучено {2} · {3}%").format(
            total, len(self.items), done, int(self.info["pct"])))
        self.bar_on.place(x=0, y=0, relheight=1, relwidth=done / total if total else 0)

    # -- карточки ---------------------------------------------------------------
    def _rebuild(self, goto: float = 0.0) -> None:
        self._gen += 1
        for w in self.tiles.values():
            w.destroy()
        self.tiles.clear()
        self.above.pack_forget()
        self.empty.pack_forget()
        self._stale = not self.winfo_ismapped()
        if self._stale:
            return
        self._goto = goto
        if not self.items:
            self.empty.pack(pady=px(12))
        self._sync_above()
        self._fill(self._gen)

    def _fill(self, gen: int) -> None:
        """Достроить карточки до last — малыми порциями."""
        if gen != self._gen or not self.winfo_exists():
            return
        todo = [it for it in self.items[self.first:self.last] if it["source_id"] not in self.tiles]
        for it in todo[:self.STEP]:
            self._tile(it).pack(fill=tk.X, padx=px(2), pady=px(3))
        if len(todo) > self.STEP:
            self.after(1, self._fill, gen)
        elif self._goto is not None:
            goto, self._goto = self._goto, None
            self.sf.inner.update_idletasks()
            self.sf.canvas.configure(scrollregion=self.sf.canvas.bbox("all"))
            self.sf.canvas.yview_moveto(goto)

    def _sync_above(self) -> None:
        if not self.first:
            self.above.pack_forget()
        elif not self.above.winfo_manager():
            first = self.sf.inner.pack_slaves()
            self.above.pack(padx=px(2), pady=px(3), **({"before": first[0]} if first else {}))

    def show_above(self) -> None:
        old, self.first = self.first, max(0, self.first - self.CHUNK)
        anchor = self.tiles.get(self.items[old]["source_id"])
        for it in self.items[self.first:old]:
            self._tile(it).pack(fill=tk.X, padx=px(2), pady=px(3), **({"before": anchor} if anchor else {}))
        self._sync_above()
        self.sf.inner.update_idletasks()
        if anchor:                      # та же карточка остаётся на том же месте экрана
            self.sf.canvas.configure(scrollregion=self.sf.canvas.bbox("all"))
            self.sf.canvas.yview_moveto(anchor.winfo_y() / max(1, self.sf.inner.winfo_reqheight()))

    def to_end(self) -> None:
        self.last = len(self.items)
        self.first = max(0, self.last - self.CHUNK)
        self._rebuild(1.0)

    def to_start(self) -> None:
        self.first, self.last = 0, min(len(self.items), self.CHUNK)
        self._rebuild(0.0)

    def load_more(self) -> None:
        if self.last < len(self.items):
            self.last = min(len(self.items), self.last + self.CHUNK)
            self._fill(self._gen)

    def _watch(self) -> None:
        """Докрутили до низа — следующая порция."""
        try:
            if self.winfo_ismapped() and self._goto is None:
                y0, y1 = self.sf.canvas.yview()
                if y0 > 0 and y1 >= 0.995:
                    self.load_more()
        except tk.TclError:
            return
        self.after(300, self._watch)

    def _tile(self, it: dict) -> tk.Frame:
        """Карточка как у слов: место по частоте, ⟳ перевод, глагол, формы, теги, разделы."""
        slug = it["source_id"]
        tile = tk.Frame(self.sf.inner, bg=PANEL, highlightthickness=2, cursor="hand2",
                        highlightbackground=AMBER if slug == self.slug else LINE_HI)
        self.tiles[slug] = tile
        body = tk.Frame(tile, bg=PANEL, height=px(92))
        body.pack(fill=tk.X)
        body.pack_propagate(False)
        num = L(body, f"#{it['rank']}" if it["rank"] else "", fg=MUTED, size=7, mono=True, bg=PANEL)
        num.place(x=px(6), y=px(4))
        flip = L(body, "⟳", fg=CYAN, size=11, bg=PANEL, cursor="hand2")
        flip.place(relx=1.0, x=-px(6), y=px(2), anchor="ne")
        center = tk.Frame(body, bg=PANEL)
        center.place(relx=0.5, rely=0.55, anchor="center")
        word = L(center, it["label"], fg=TEXT, size=14, bold=True, bg=PANEL, wraplength=px(220), justify="center")
        word.pack()
        forms = L(center, " – ".join((it["label"], it["v2"] or "—", it["v3"] or "—")), fg=MUTED, size=8, mono=True,
                  bg=PANEL, wraplength=px(250), justify="center")
        forms.pack()
        tags = tk.Frame(center, bg=PANEL)
        tags.pack(pady=(px(3), 0))
        irregular = it["irregular"]
        for text, col in ((_t("неправильный") if irregular else _t("правильный"), AMBER if irregular else GREEN),
                          (it["level"], CYAN)):
            if text:
                box = tk.Frame(tags, bg=PANEL, highlightthickness=1, highlightbackground=col)
                box.pack(side=tk.LEFT, padx=px(2))
                L(box, text.upper(), fg=col, size=7, bold=True, bg=PANEL).pack(padx=px(4))

        def turn(_e) -> str:
            tile.flipped = not getattr(tile, "flipped", False)
            word.configure(text=glossing.tr(it["ru"]) or "—" if tile.flipped else it["label"])
            return "break"
        flip.bind("<Button-1>", turn)
        tk.Frame(tile, bg=LINE, height=1).pack(fill=tk.X)
        foot = tk.Frame(tile, bg=PANEL)
        foot.pack(fill=tk.X)
        if self.f["view"] == "main":
            acts = [(_t("✓ ЗНАЮ"), "known", GREEN, 78), (_t("✕ НЕ ЗНАЮ"), "unknown", AMBER, 88)]
        else:
            acts = [(_t("↩ В ОСНОВНОЙ"), "", CYAN, 124)]
        for text, mark, col, width in acts:
            HudButton(foot, text, lambda m=mark: self.on_sort(slug, m), height=20, font_size=7, width=width,
                      color=col).pack(side=tk.LEFT, padx=(px(2), 0))
        vocab, menu = getattr(self.ctx, "vocab", None), getattr(self.ctx, "list_menu", None)
        if menu is not None and vocab is not None and vocab.get(slug):
            lb = HudButton(foot, _t("⊞ В ОТСЕК"), lambda: menu(lb, slug, None, None), height=20, font_size=7,
                           width=78, color=AMBER)
            lb.pack(side=tk.LEFT, padx=(px(2), 0))
        stack = [body, center, tags]
        while stack:
            w = stack.pop()
            stack += w.winfo_children()
            if w is not flip:
                w.bind("<Button-1>", lambda _e: self.on_pick(slug))
        return tile

    # -- выбор и перекладывание ---------------------------------------------------
    def select(self, slug: str) -> None:
        for s, color in ((self.slug, LINE_HI), (slug, AMBER)):
            if s in self.tiles:
                self.tiles[s].configure(highlightbackground=color)
        self.slug = slug

    def neighbour(self, slug: str, delta: int = 1) -> str:
        """Соседний глагол раздела (по кругу)."""
        slugs = [x["source_id"] for x in self.items]
        if not slugs:
            return slug
        return slugs[(slugs.index(slug) + delta) % len(slugs)] if slug in slugs else slugs[0]

    def moved(self, slug: str, mark: str) -> None:
        """Глагол сменил раздел: убрать одну карточку, место прокрутки не меняется."""
        i = next((n for n, x in enumerate(self.items) if x["source_id"] == slug), -1)
        if i < 0 or (mark or "main") == self.f["view"]:
            self.apply(keep=True)
            return
        tile = self.tiles.pop(slug, None)
        if tile is not None:
            tile.destroy()
        self.first -= i < self.first
        self.last = min(len(self.items) - 1, self.last)
        del self.items[i]
        data = self.deck.view(**self.f)
        self.items, self.counts, self.info = data["items"], data["counts"], data["info"]
        self._paint_top()
        if self.items:
            self._fill(self._gen)
        else:
            self._rebuild()
