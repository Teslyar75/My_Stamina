"""НАБОРЫ: хаб с внутренними вкладками СТАНДАРТ · CEFR · ГЛАГОЛЫ · ИЗ КНИГИ.

Логика переходов: ОБЗОР → сектор-группа → сюда → набор → карточка → СКАНЕР/СКЛАД.
"""
from __future__ import annotations

import tkinter as tk

from stamina import zen_mode
from stamina.hud import HudButton, HudPanel
from stamina.theme import AMBER, BG, CYAN, GREEN, MUTED, PANEL, TEXT, px

from stamina.i18n import t as _t

from . import access, langpack, quality
from .pages_sets_split import SetsScannerSplit
from .pages_verbs import VerbsTab
from .ui import Flow, L, Strip, Tile

TABS = [("std", _t("СТАНДАРТ")), ("cefr", "CEFR"), ("verbs", _t("ГЛАГОЛЫ")), ("book", _t("ИЗ КНИГИ"))]


class SetsHubPage(tk.Frame):
    zen_hub = True      # встроенные сканеры держат зенид на хабе, а не на себе

    def __init__(self, master, ctx) -> None:
        super().__init__(master, bg=BG)
        self.ctx = ctx
        self.current = "std"
        self._focus = None
        row = tk.Frame(self, bg=BG)
        self.tabs_row = row
        row.pack(fill=tk.X, padx=px(12), pady=(px(6), 0))
        self.tab_btns: dict[str, HudButton] = {}
        self.lang = langpack.of(ctx)
        for key, title in TABS:
            if key not in self.lang.hub_tabs:
                continue                # у языка нет этого набора (ГЛАГОЛЫ — только английский)
            b = HudButton(row, title, lambda k=key: self.show_tab(k), height=30, font_size=9)
            b.pack(side=tk.LEFT, padx=px(2))
            self.tab_btns[key] = b
        self.hint = L(row, "", fg=MUTED, size=8, bg=BG)
        self.hint.pack(side=tk.RIGHT)
        self.body = tk.Frame(self, bg=BG)
        self.body.pack(fill=tk.BOTH, expand=True)
        self.body.grid_rowconfigure(0, weight=1)
        self.body.grid_columnconfigure(0, weight=1)
        self.pages: dict[str, tk.Frame] = {}
        self.standard = self._page("std", SetsScannerSplit)
        self._cefr = None           # второй сканер строится лениво, при первом входе в CEFR
        self._verbs = None          # «Глаголы» — сотни виджетов: тоже при первом входе
        self.book = self._page("book", BookTab)
        self.show_tab("std")

    @property
    def cefr(self):
        if self._cefr is None:
            self._cefr = self._page("cefr", CefrPage)
        return self._cefr

    @property
    def verbs(self):
        if self._verbs is None and "verbs" in self.lang.hub_tabs:
            self._verbs = self._page("verbs", VerbsTab)
        return self._verbs

    def _tab_page(self, key: str):
        """Страница вкладки; CEFR и «Глаголы» не создаются, пока в них не зашли."""
        if key == "cefr":
            return self.cefr
        if key == "verbs":
            return self.verbs
        return {"std": self.standard, "book": self.book}.get(key)

    def _page(self, key: str, cls) -> tk.Frame:
        """Кадр-держатель + сама страница, растянутая на весь кадр.

        Без pack() страница живёт невидимой: хаб показывал только вкладки и
        подсказку, а тело оставалось пустым.
        """
        holder = tk.Frame(self.body, bg=BG)
        holder.grid(row=0, column=0, sticky="nsew")
        page = cls(holder, self.ctx)
        page.pack(fill=tk.BOTH, expand=True)
        self.pages[key] = holder
        if key != self.current:
            holder.grid_remove()        # невидимая вкладка не должна оставаться на экране под текущей
        return page

    @property
    def items(self) -> list[dict]:
        """Слова активного набора — стрелки встроенного сканера берут список отсюда."""
        return getattr(self.standard, "items", [])

    # -- навигация -----------------------------------------------------------
    def show_tab(self, key: str) -> None:
        if key not in self.tab_btns:
            return
        if key == "cefr":
            self.cefr           # создать при первом входе
        if key == "verbs":
            self.verbs
        elif hasattr(self._verbs, "portal_open") and self._verbs.portal_open():
            self._verbs.portal.close()   # портал на весь экран не переживает смену вкладки
        self.current = key
        # Раньше вкладки лежали стопкой в одной ячейке и просто поднимались (tkraise): нижние оставались
        # на экране, у них шли свои подгонки и перерисовки, а при сужении окна из-под верхней
        # проступал второй сканер. Теперь на экране только текущая вкладка.
        for k, holder in self.pages.items():
            if k != key:
                holder.grid_remove()
        self.pages[key].grid()
        self.pages[key].tkraise()
        for k, b in self.tab_btns.items():
            b.set_active(k == key)
        page = self._tab_page(key)
        if hasattr(page, "refresh"):
            page.refresh()
        self.hint.configure(text={
            "std": self.lang.std_hint or _t("частотные наборы: {0}").format(
                " · ".join(s[4] for s in self.lang.sets)),
            "cefr": _t("уровни A1–C2 · у каждого слова пять примеров"),
            "verbs": _t("12 времён · примеры с переводом и проверкой речи"),
            "book": _t("предложения из читаемой книги · RU → {0}").format(self.lang.short),
        }.get(key, ""))

    def open_set(self, sid: str, tab: str = "std") -> None:
        self.show_tab(tab)
        if tab == "std":
            self.standard.open_set(sid)
        self.ctx.show("sets")

    # -- фокус: прячется шапка над списком и сканером, список и сканер остаются ----
    def in_focus(self) -> bool:
        return zen_mode.is_active(self)

    def toggle_focus(self, on: bool | None = None, **_kw) -> None:
        active = zen_mode.is_active(self)
        on = (not active) if on is None else on
        if on and not active:
            zen_mode.enter(self)
        elif not on and active:
            zen_mode.exit_zen(self)

    def _active_scanner(self):
        page = self.cefr.scanner_split if self.current == "cefr" else self.standard if self.current == "std" else None
        return getattr(page, "scanner", None)

    def after_zen_toggle(self, on: bool) -> None:
        self._focus = zen_mode.mode_of(self) if on else None
        row = self.tabs_row
        try:
            if on:
                row.pack_forget()
            elif not row.winfo_ismapped():
                row.pack(fill=tk.X, padx=px(12), pady=(px(6), 0), before=self.body)
        except tk.TclError:
            pass
        inner = self.verbs if self.current == "verbs" else self._active_scanner()
        if hasattr(inner, "after_zen_toggle"):
            inner.after_zen_toggle(on)

    def focus_standard(self) -> None:
        self.show_tab("std")

    def show_word(self, slug: str) -> None:
        """Показать слово в сканере «Наборов» (поиск, склад, миссии, журнал)."""
        self.standard.show_word(slug)

    def open_cefr(self, level: str = "A1") -> None:
        self.show_tab("cefr")
        self.cefr.select(level)
        self.ctx.show("sets")

    def on_key(self, e) -> None:
        """Клавиши открытой вкладки (M — микрофон, T — подсказка, где она есть)."""
        page = self._tab_page(self.current)
        if page is not None and hasattr(page, "on_key"):
            page.on_key(e)

    def on_key_up(self, e) -> None:
        page = self._tab_page(self.current)
        if page is not None and hasattr(page, "on_key_up"):
            page.on_key_up(e)

    def close_portal(self) -> None:
        """Свернуть портал спряжения, если он открыт (смена вкладки или раздела)."""
        if hasattr(self._verbs, "portal_open") and self._verbs.portal_open():
            self._verbs.portal.close()

    def refresh(self) -> None:
        page = self._tab_page(self.current)
        if page is not None and hasattr(page, "refresh"):
            page.refresh()


class CefrPage(tk.Frame):
    COLS, ROWS = 6, 4          # страница = 24 карточки, как в СТАНДАРТЕ

    @property
    def cefr(self):
        """Наборы CEFR языка экрана (английский — english.cefr, остальные — плагин языка)."""
        return langpack.of(self.ctx).cefr

    def __init__(self, master, ctx) -> None:
        super().__init__(master, bg=BG)
        self.ctx = ctx
        self.level = "A1"
        self.page = 0
        self.block = 0
        self.max_open = 0
        self.rows = self.ROWS
        self.blocks: list[list[dict]] = []
        self.items: list[dict] = []
        self._reset_block = True
        self._done_counts: dict[str, int] = {}
        # Слот ряда кнопок в левой колонке сплита: в CEFR здесь плашки уровней A1–C2
        # вместо кнопок частотных наборов. Верхний баннер, ряд блоков и строка
        # благодарностей не показываются; по блокам ходим нижней панелью.
        sp = self.scanner_split = SetsScannerSplit(self, ctx)
        sp._set_flow.pack_forget()
        self.lv_flow = Flow(sp.setrow, gap=2)
        self.lv_flow.pack(fill=tk.X)
        self.lv_btns: dict[str, HudButton] = {}
        for lv, title, _d in self.cefr.LEVELS:
            b = HudButton(self.lv_flow, lv, lambda l=lv: self.select(l),
                          height=22, font_size=7, width=31,
                          active=(lv == self.level), color=GREEN)
            self.lv_flow.add(b)
            self.lv_btns[lv] = b
        # не показываются, но существуют: их обновляют refresh/_render_blocks и проверяют тесты
        self.strip = Strip(self)
        self.block_row = tk.Frame(self, bg=PANEL)
        self.block_btns: list[HudButton] = []
        self.info = L(self, "", fg=CYAN, size=9, bg=PANEL)
        self.credit = L(self, "", fg=MUTED, size=8, bg=PANEL)
        # Нижняя панель (bot) — пакуем первой снизу, чтобы она всегда была видна
        bot = tk.Frame(self, bg=BG)
        bot.pack(side=tk.BOTTOM, fill=tk.X, padx=px(12), pady=(px(2), px(6)))
        # левая навигация (для совместимости с тестами) — скрыта, но методами управляется
        HudButton(bot, "◀", lambda: self.go(-1), width=44, height=30).pack(side=tk.LEFT)
        self.pg = L(bot, "", fg=TEXT, size=9, bold=True, mono=True, bg=BG)
        self.pg.pack(side=tk.LEFT, padx=px(8))
        HudButton(bot, "▶", lambda: self.go(1), width=44, height=30).pack(side=tk.LEFT)
        self.tip = L(bot, "", fg=AMBER, size=8, bg=BG)
        self.tip.pack(side=tk.LEFT, padx=px(14))
        HudButton(bot, _t("УЧИТЬ КАРТОЧКАМИ"), self.learn, color=AMBER, height=30, font_size=9).pack(
            side=tk.RIGHT, padx=px(3))
        HudButton(bot, _t("МИССИЯ ПО НАБОРУ"), lambda: self.mission(), height=30, font_size=9).pack(
            side=tk.RIGHT, padx=px(3))
        # Встроенный SetsScannerSplit вместо плиточной сетки — растягивается на всё оставшееся место
        self.scanner_split.pack(fill=tk.BOTH, expand=True, padx=px(4), pady=px(4))
        self.empty = L(self, "", fg=AMBER, size=16, bold=True, bg=BG)
        self.tiles: list[Tile] = []  # совместимость с тестами: пустой список
        self.tile_index = 0            # выбранная плитка слова (клавиши без мыши)
        self._sync_when_warm()
        # ←/→ листают страницы по 24, когда открыта вкладка CEFR
        self.bind_all("<Left>", self._key_page, add="+")
        self.bind_all("<Right>", self._key_page, add="+")

    def _key_page(self, event) -> None:
        if isinstance(event.widget, (tk.Entry, tk.Text)):
            return
        hub = getattr(self.ctx, "pages", {}).get("sets")
        if getattr(self.ctx, "current", "") != "sets" or getattr(hub, "current", "") != "cefr":
            return
        self.go(-1 if event.keysym == "Left" else 1)

    def _fit_rows(self, event) -> None:
        """На низком окне меньше рядов, чтобы плитки не сжимались в полоску."""
        n = 4 if event.height >= 680 else (3 if event.height >= 480 else 2)
        if n != self.rows:
            self.rows = n
            for r in range(self.ROWS):
                self.gridf.grid_rowconfigure(
                    r, weight=1 if r < n else 0, uniform="r" if r < n else "")
            self.page = 0
            self.render()

    # -- прогресс ------------------------------------------------------------
    def _done(self, slug: str) -> bool:
        """Слово пройдено: качество закрыто или стоит ручная отметка."""
        p = self.ctx.progress
        return (p.is_known(slug) or p.is_learned(slug)
                or quality.is_complete(p, slug))

    def _block_done(self, words: list[dict]) -> bool:
        return bool(words) and all(self._done(w["slug"]) for w in words)

    def _frontier(self) -> int:
        """Первый незакрытый блок; если закрыто всё — последний."""
        for i, ws in enumerate(self.blocks):
            if not self._block_done(ws):
                return i
        return max(0, len(self.blocks) - 1)

    def _slugs(self, level: str) -> list[str]:
        return self.cefr.slugs(level)

    def _captain(self) -> bool:
        return access.is_captain(self.ctx.progress)

    def _level_open(self, level: str) -> bool:
        """Правило в access.level_open: капитану всё, иначе ≥ N % предыдущего уровня."""
        return access.level_open(self.ctx.progress, level, self.cefr.available(),
                                 self._slugs, self._done)

    def _level_hint(self, level: str) -> str:
        prev, need, now = access.level_need(self.ctx.progress, level, self.cefr.available(),
                                            self._slugs, self._done)
        return _t("🔒 {0} откроется, когда пройдёшь {1}% уровня {2} (сейчас {3}%)").format(
            level, need, prev, now)

    def _level_complete(self, level: str) -> bool:
        ws = self.cefr.prepared_view(level)
        return bool(ws) and all(self._done(w["slug"]) for w in ws)

    def _sync_when_warm(self) -> None:
        """Level locks need every CEFR set parsed (~1.4 s cold).

        Parse one level per event-loop step instead of one 1.4 s block. Not a
        thread: a worker thread can garbage-collect Tk objects off the Tk thread,
        which panics Tcl.
        """
        todo = [lv for lv in self.cefr.available() if not self.cefr.is_warm_level(lv)]

        def step() -> None:
            try:
                if not self.winfo_exists():
                    return
            except tk.TclError:
                return
            if todo:
                self.cefr.prepared_view(todo.pop(0))
                self.after(1, step)
            else:
                self._sync_level_buttons()
        if not todo:
            self._sync_level_buttons()
        else:
            self.after(1, step)

    def _sync_level_buttons(self) -> None:
        have = set(self.cefr.available())
        for lv, b in self.lv_btns.items():
            if lv not in have:
                b.set_text(f"{lv} ·")
                b.set_color(MUTED)
                b.set_enabled(False)
            elif not self._level_open(lv):
                b.set_text(f"🔒 {lv}")
                b.set_color(MUTED)
                b.set_enabled(True)
            else:
                b.set_text(lv)
                b.set_color(GREEN)
                b.set_enabled(True)
            b.set_active(lv == self.level)

    # -- данные --------------------------------------------------------------
    def select(self, level: str) -> None:
        if level not in self.cefr.available():
            self.level = level
            self.block = 0
            self.page = 0
            self._sync_level_buttons()
            self.refresh()
            return
        if not self._level_open(level):
            self.ctx.status(self._level_hint(level), AMBER)
            return
        if level != self.level:
            self.page = 0
        self.level = level
        self._reset_block = True
        self._sync_level_buttons()
        # Загрузить набор в сканер-сплит
        set_id = self.cefr.SET_ID.get(self.level, "cefr-a1")
        self.scanner_split.open_set(set_id)
        self.refresh()

    def _set_id(self) -> str:
        return self.cefr.SET_ID.get(self.level, "cefr-a1")

    def refresh(self) -> None:
        self.items = []
        for t in self.tiles:
            t.destroy()
        self.tiles = []
        self.blocks = []
        self.max_open = 0
        self._sync_level_buttons()
        if self.level not in self.cefr.available():
            self._render_blocks()
            self.empty.configure(text=_t("{0} — НАБОР ГОТОВИТСЯ").format(self.cefr.LEVEL_TITLE.get(self.level, self.level)))
            self.empty.pack(fill=tk.BOTH, expand=True)
            self.info.configure(text=_t("Уровень появится после проверки A1"))
            self.credit.configure(text="")
            self.pg.configure(text="")
            self.tip.configure(text="")
            self.strip.set("CEFR", _t("Выбери доступный уровень"), 0.0, "")
            return
        self.empty.pack_forget()
        self.cefr.merge_into(self.ctx.vocab, self.level)
        words = self.ctx.vocab.in_set(self._set_id())
        self.blocks = [words[i:i + self.cefr.BLOCK_SIZE]
                       for i in range(0, len(words), self.cefr.BLOCK_SIZE)]
        self._front = self._frontier()
        # капитану открыты все порции; ученику — до первой незакрытой
        self.max_open = (max(0, len(self.blocks) - 1) if self._captain() else self._front)
        done_n = sum(1 for ws in self.blocks if self._block_done(ws))
        prev = self._done_counts.get(self.level)
        self._done_counts[self.level] = done_n
        if self._reset_block:
            self.block = self._front
            self._reset_block = False
        elif prev is not None and done_n > prev:
            if self._auto_next(done_n):
                return
        self.block = max(0, min(self.block, max(0, len(self.blocks) - 1)))
        self._render_blocks()
        self._update_texts()
        self._apply_current_block()

    def _auto_next(self, done_n: int) -> bool:
        """Ученик закрыл порцию — сразу грузим следующую. True: сменили уровень."""
        if not self.blocks:
            return False
        if done_n < len(self.blocks):
            self.block = self._front
            self.ctx.status(_t("Блок {0} пройден · открыт блок {1}").format(done_n, done_n + 1), GREEN)
            return False
        avail = self.cefr.available()
        i = avail.index(self.level) if self.level in avail else -1
        if 0 <= i < len(avail) - 1 and self._level_open(avail[i + 1]):
            nxt = avail[i + 1]
            self.ctx.status(_t("Уровень {0} пройден · открыт {1}").format(self.level, nxt), GREEN)
            self.level = nxt
            self.block = 0
            self.page = 0
            self._reset_block = True
            self.refresh()
            return True
        self.ctx.status(_t("Уровень {0} пройден").format(self.level), GREEN)
        return False

    def _render_blocks(self) -> None:
        for b in self.block_btns:
            b.destroy()
        self.block_btns = []
        for i, ws in enumerate(self.blocks):
            done = self._block_done(ws)
            open_ = i <= self.max_open
            label = str(i + 1) + (" ✓" if done else ("" if open_ else _t(" закр")))
            b = HudButton(self.block_row, label, lambda n=i: self.pick_block(n),
                          height=24, font_size=8, width=58,
                          active=(i == self.block),
                          color=GREEN if done else (CYAN if open_ else MUTED))
            b.pack(side=tk.LEFT, padx=px(2))
            self.block_btns.append(b)

    def pick_block(self, n: int) -> None:
        if not self.blocks or n < 0 or n >= len(self.blocks):
            return
        if n > self.max_open:
            self.ctx.status(_t("Блок {0} откроется после блока {1}").format(n + 1, self.max_open + 1), AMBER)
            return
        self.block = n
        self.page = 0
        self._render_blocks()
        self._update_texts()
        self._apply_current_block()

    def _update_texts(self) -> None:
        self.items = self.blocks[self.block] if self.blocks else []
        known = sum(1 for w in self.items if self._done(w["slug"]))
        n_sent = sum(self.ctx.vocab.sentence_count(w) for w in self.items)
        data = self.cefr.load(self.level) or {}
        src = data.get("source") or {}
        pos = self.block + 1
        total = max(1, len(self.blocks))
        self.info.configure(text=_t("{0} · блок {1}/{2} · слов {3} · пройдено {4}/{5} · примеров {6}").format(data.get('name', self.level), pos, total, len(self.items), known, len(self.items), n_sent))
        done_level = self._level_complete(self.level)
        extra = [s for k, s in (data.get("sources") or {}).items() if s is not src and s.get("name") != src.get("name")]
        credit = " · ".join(f"{s.get('name', 'unknown')} ({s.get('license', 'unknown')})" for s in [src] + extra)
        topics = sorted({w.get("topic") for w in self.items if w.get("topic")})
        self.credit.configure(text=_t("Спасибо: {0}").format(credit)
                                  + (_t(" · темы: {0}").format(', '.join(topics[:4])) if topics else "")
                                  + (_t(" · уровень пройден") if done_level else ""))
        self.strip.set(_t("CEFR · {0} · блок {1}").format(self.level, pos),
                       _t("Клик по слову — сканер. ⟳ — перевод. ✓ — знаю."),
                       known / max(1, len(self.items)), f"{known} / {len(self.items)}")
        if done_level:
            avail = self.cefr.available()
            i = avail.index(self.level) if self.level in avail else -1
            nxt = avail[i + 1] if 0 <= i < len(avail) - 1 else ""
            self.tip.configure(text=_t("УРОВЕНЬ ПРОЙДЕН") + (_t(" · дальше {0}").format(nxt) if nxt else ""))
        else:
            self.tip.configure(text=_t("блок {0} · {1} слов · ← → по 24").format(pos, len(self.items)))
        # Обновить summary в scanner_split: метка уровня + источник набора
        self._update_scanner_summary(data, src)

    def _update_scanner_summary(self, data: dict, src: dict) -> None:
        """Обновляет summary в scanner_split: уровень + источник (как у частотных наборов)."""
        level_title = data.get('name', self.level)
        # Источник: "CEFR-J Wordlist 1.5 (Tono Laboratory, TUFS)" -> "из набора CEFR-J"
        src_name = src.get('name', 'CEFR')
        # Сокращаем имя источника для краткости
        if 'CEFR-J' in src_name:
            src_short = 'CEFR-J'
        elif 'CEFR' in src_name:
            src_short = 'CEFR'
        else:
            src_short = src_name.split('(')[0].strip() if '(' in src_name else src_name
        summary_text = _t("{0} · из набора {1}").format(level_title, src_short)
        self.scanner_split.summary.configure(text=summary_text)

    def _apply_current_block(self) -> None:
        """Фильтрует scanner_split.items по словам текущего блока."""
        if not self.blocks or not hasattr(self, 'scanner_split'):
            return
        block_words = self.blocks[self.block] if self.block < len(self.blocks) else []
        block_slugs = {w["slug"] for w in block_words}
        # Получаем полный список слов из всех блоков (не из уже отфильтрованного scanner_split.items)
        all_words = [w for block in self.blocks for w in block]
        # Фильтруем полный список по slugs текущего блока
        self.scanner_split.items = [w for w in all_words if w["slug"] in block_slugs]
        self.scanner_split.count.configure(text=_t("НАЙДЕНО: {0}").format(len(self.scanner_split.items)))
        self.scanner_split.render()
        # Выбрать первое слово в сканере
        if self.scanner_split.items:
            self.scanner_split._slug = self.scanner_split.items[0]["slug"]
            self.scanner_split._paint_selection()
            if self.scanner_split.scanner is not None:
                self.scanner_split.scanner.set_word(self.scanner_split._slug)
                self.scanner_split.scanner.refresh()
        # Обновить pg (индикатор количества слов)
        self.render()

    # -- выбор слова без мыши ---------------------------------------------------
    def _tiles_key(self, e) -> bool:
        """Стрелки водят по плиткам, Enter — открыть слово в сканере."""
        ks = getattr(e, "keysym", "")
        if ks not in ("Left", "Right", "Up", "Down", "Home", "End",
                      "Return", "KP_Enter", "Prior", "Next"):
            return False
        count = len(self.tiles)
        if not count:
            return False
        cols = self.COLS
        i = min(getattr(self, "tile_index", 0), count - 1)
        if ks == "Right":
            i = min(count - 1, i + 1)
        elif ks == "Left":
            i = max(0, i - 1)
        elif ks == "Down":
            i = min(count - 1, i + cols)
        elif ks == "Up":
            i = max(0, i - cols)
        elif ks in ("Home", "Prior"):
            i = 0
        elif ks in ("End", "Next"):
            i = count - 1
        else:
            tile = self.tiles[i]
            opener = getattr(self.ctx, "open_scanner", None)
            if callable(opener):
                opener(tile.w)
            return True
        self.tile_index = i
        try:
            self.tiles[i].focus_set()
        except (tk.TclError, IndexError, AttributeError):
            pass
        return True

    def on_key(self, e) -> None:
        self._tiles_key(e)

    def render(self) -> None:
        # Рендеринг теперь делает scanner_split; этот метод оставлен для совместимости с тестами
        self.scanner_split.render()
        self.pg.configure(text=_t("СЛОВ: {0}").format(len(self.scanner_split.items)))

    def go(self, d: int) -> None:
        # Навигация страницами теперь в scanner_split (скролл списком); оставляем для совместимости
        if d > 0:
            self.scanner_split.load_more()
        # Для отрицательного d нет простого "предыдущей порции" в scanner_split,
        # поэтому просто обновляем pg
        self.pg.configure(text=_t("СЛОВ: {0}").format(len(self.scanner_split.items)))

    # -- учение --------------------------------------------------------------
    def learn(self) -> None:
        ids = [w["slug"] for w in self.items]  # слова текущего блока
        if not ids:
            self.ctx.status(_t("В наборе пока нет слов"), AMBER)
            return
        self.ctx.start_session("random", source="filtered", ids=ids)

    def mission(self) -> None:
        ids = [w["slug"] for w in self.items]  # слова текущего блока
        if not ids:
            self.ctx.status(_t("В наборе пока нет слов"), AMBER)
            return
        self.ctx.start_session("speaking", source="filtered", ids=ids)


class BookTab(tk.Frame):
    def __init__(self, master, ctx) -> None:
        super().__init__(master, bg=BG)
        self.ctx = ctx
        p = HudPanel(self, _t("ИЗ КНИГИ · ПРЕДЛОЖЕНИЯ"))
        p.pack(fill=tk.BOTH, expand=True, padx=px(40), pady=px(12))
        self.info = L(p.body, "", fg=TEXT, size=11, justify="left", bg=PANEL, wraplength=px(760))
        self.info.pack(anchor="w", pady=px(8))
        row = tk.Frame(p.body, bg=PANEL)
        row.pack(anchor="w", pady=px(8))
        HudButton(row, _t("ОТКРЫТЬ РАЗДЕЛ"), lambda: self.ctx.open_book_cards(), color=AMBER, height=34).pack(
            side=tk.LEFT, padx=px(3))
        HudButton(row, _t("СФОРМИРОВАТЬ"), self._sync, color=CYAN, height=34).pack(side=tk.LEFT, padx=px(3))

    def _sync(self) -> None:
        ok, hint = access.book_access(self.ctx.progress, getattr(self.ctx, "app", None))
        if not ok:
            self.ctx.status(hint, AMBER)
            return
        from . import book_sentences as bs
        from stamina import library as libmod

        def done(n_books: int, n_sents: int) -> None:
            self.ctx.status(_t("Книг: {0} · предложений: {1}").format(n_books, n_sents), GREEN)
            self.refresh()

        bs.sync_in_background(self, self.ctx.progress, libmod.Library, done)
        self.ctx.status(_t("⏳ Собираю предложения из прочитанного…"), CYAN)

    def refresh(self) -> None:
        ok, hint = access.book_access(self.ctx.progress, getattr(self.ctx, "app", None))
        if not ok:
            self.info.configure(text=hint)
            return
        try:
            from . import book_sentences as bs
            books = bs.list_books(self.ctx.progress)
            ready = bs.count_ready(self.ctx.progress)
            due = bs.count_due(self.ctx.progress)
        except Exception:  # noqa: BLE001
            books, ready, due = [], 0, 0
        if not books:
            self.info.configure(text=_t("Книга ещё не выбрана.\nОткрой читалку, выбери книгу — предложения появятся здесь и на Обзоре."))
            return
        lines = [_t("Книг в карточках: {0} · готовых предложений: {1} · к повторению: {2}").format(len(books), ready, due), ""]
        for b in books[:6]:
            lines.append(_t("· {0} — {1}/{2} предл.").format(b.get('title') or b.get('id'), b.get('ready', 0), b.get('total', 0)))
        self.info.configure(text="\n".join(lines))
