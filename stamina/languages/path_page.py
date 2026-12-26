"""Вкладка «ПУТЬ»: уроки A1–C2. Слева ☰ уровни и уроки, справа урок — наборы, карточки, микрофон.

Те же уроки и тот же прогресс, что в «Мобильном модуле» и в вебе (frontend/src/languages/PathPage.tsx).
Данные — path_data.py, состав и статусы — lesson_path.py. Одинаково для английского и остальных языков.
"""
from __future__ import annotations

import tkinter as tk

from stamina import pilot_achievements, zen_mode
from stamina.english import glossing
from stamina.english.check import SpeechCheck
from stamina.english.speech_std import is_mic_key, passed
from stamina.english.ui import Flow, L, ScrollFrame
from stamina.hud import HudButton
from stamina.i18n import t as _t
from stamina.theme import AMBER, BG, BG2, CYAN, LINE, MUTED, PANEL, TEXT, px

from . import drills
from . import lesson_path as lp
from .path_data import PathCourse, course

STATUS = {lp.NOT_STARTED: ("#8A94A6", _t("Не начато")), lp.IN_PROGRESS: ("#2F80ED", _t("В процессе")),
          lp.MASTERED: ("#27AE60", _t("Изучено")), lp.NEEDS_REVIEW: ("#F2A516", _t("Повторить"))}
KIND = {"words": _t("Слова темы"), "frequency": _t("Частотные слова урока"), "grammar": _t("Грамматика"),
        "verbs": _t("Глаголы (12 времён)"), "phrasal": _t("Фразовые глаголы"), "formation": _t("Словообразование")}
MODE = {"affirmative": _t("Утверждение"), "negative": _t("Отрицание"), "question": _t("Вопрос")}
COLS = lp.MINI_BLOCK
MIC_W = 215                                 # микрофон — колонкой справа: по высоте место дороже


def wrap(label: tk.Label) -> tk.Label:
    """Длинный текст переносится по своей ширине, а не уходит за край (класть с fill=X)."""
    label.configure(justify="left", anchor="w", wraplength=px(150))
    was = [0]

    def fit(e) -> None:
        # Высота меняется от самого переноса — второй раз не считаем. И если ширина убавилась на
        # те самые несколько точек, что мы сняли под поля, это ответ на наш же перенос: иначе
        # в рамке «по содержимому» подпись ужималась по 4 точки за проход, десятки раз подряд.
        if e.width != was[0] and not 0 < was[0] - e.width <= px(8):
            was[0] = e.width
            label.configure(wraplength=max(px(60), e.width - px(4)))
    label.bind("<Configure>", fit, add="+")
    return label


class PathPage(tk.Frame):
    def __init__(self, master, ctx) -> None:
        super().__init__(master, bg=BG)
        self.ctx = ctx
        self.lang = ctx.lang.code
        self.course: PathCourse = course(ctx)
        self.level = ""
        self.lesson_no = 0
        self.kind = "words"
        self.only: str | None = None
        self.item: dict | None = None
        self.step = -1                       # что проверяет микрофон: −1 — слово, иначе номер шага
        self.menu_open = True
        self.menu_auto = False               # меню убрано само: в узком окне карточке не хватало места
        self._focus = None
        self._view: lp.View | None = None
        self._level_data: dict = {}
        self.rows: dict[int, tk.Frame] = {}
        self._build()

    # -- место, где остановились -------------------------------------------------
    def _place(self) -> dict:
        data = self.ctx.progress.data
        if not isinstance(data.get("path_place"), dict):
            data["path_place"] = {}
        return data["path_place"]

    def _save_place(self) -> None:
        place = self._place()
        if (place.get("level"), place.get("n")) != (self.level, self.lesson_no):
            place.update(level=self.level, n=self.lesson_no)
            self.ctx.progress.save()

    # -- каркас ------------------------------------------------------------------
    def _build(self) -> None:
        top = tk.Frame(self, bg=BG)
        top.pack(fill=tk.X, padx=px(12), pady=(px(6), 0))
        self.btn_menu = HudButton(top, _t("☰ УРОКИ"), self.toggle_menu, height=24, font_size=8, active=True)
        self.btn_menu.pack(side=tk.LEFT)
        L(top, _t("ПУТЬ A1–C2"), fg=AMBER, size=14, bold=True).pack(side=tk.LEFT, padx=(px(10), 0))
        self.btn_focus = HudButton(top, "⛶", self.toggle_focus, height=22, font_size=11, color=AMBER, width=28)
        self.btn_focus.pack(side=tk.LEFT, padx=px(6))
        self.btn_next = HudButton(top, _t("▶ ПРОДОЛЖИТЬ ПУТЬ"), self.carry_on, height=26, font_size=9, color=AMBER)
        self.btn_next.pack(side=tk.RIGHT)

        body = tk.Frame(self, bg=BG)
        body.pack(fill=tk.BOTH, expand=True, padx=px(12), pady=px(6))
        self.left = tk.Frame(body, bg=PANEL, width=px(225), highlightthickness=1, highlightbackground=LINE)
        self.left.pack_propagate(False)
        self.level_buttons: dict[str, HudButton] = {}
        lv = tk.Frame(self.left, bg=PANEL)
        lv.pack(fill=tk.X, padx=px(4), pady=px(4))
        for i, code in enumerate(self.course.levels):
            b = HudButton(lv, code, lambda c=code: self.open_level(c), height=24, font_size=8, width=48)
            b.grid(row=i // 4, column=i % 4, padx=px(1), pady=px(1), sticky="ew")
            lv.grid_columnconfigure(i % 4, weight=1)
            self.level_buttons[code] = b
        self.level_lbl = wrap(L(self.left, "", fg=MUTED, size=8, bg=PANEL))
        self.level_lbl.pack(fill=tk.X, padx=px(8))
        self.list = ScrollFrame(self.left, bg=PANEL)
        self.list.pack(fill=tk.BOTH, expand=True)

        self.right = tk.Frame(body, bg=BG)
        self.right.pack(side=tk.RIGHT, fill=tk.BOTH, expand=True)
        self.left.pack(side=tk.LEFT, fill=tk.Y, padx=(0, px(8)), before=self.right)
        self.head = Flow(self.right, gap=8)
        self.head.pack(fill=tk.X)
        self.title_lbl = L(self.head, "", fg=CYAN, size=13, bold=True)
        self.lesson_lbl = L(self.head, "", fg=MUTED, size=9)
        self.head.add(self.title_lbl)
        self.head.add(self.lesson_lbl)
        self.blocks = Flow(self.right)
        self.blocks.pack(fill=tk.X, pady=px(4))
        self.tools = Flow(self.right)
        self.tools.pack(fill=tk.X, pady=(0, px(4)))
        self.mic_box = tk.Frame(self.right, bg=PANEL, highlightthickness=1, highlightbackground=LINE)
        self.say_lbl = wrap(L(self.mic_box, "", fg=TEXT, size=10, bg=PANEL))
        self.say_lbl.pack(fill=tk.X, padx=px(8), pady=(px(4), 0))
        self.check = SpeechCheck(self.mic_box, self.ctx, self.on_speech, bg=PANEL, compact=True)
        self.check.pack(fill=tk.X, padx=px(6), pady=(0, px(4)))
        self.check.as_column(self.mic_box, MIC_W)
        self.scroll = ScrollFrame(self.right, bg=BG)
        self.scroll.autohide = self.list.autohide = True
        self.scroll.pack(side=tk.LEFT, fill=tk.BOTH, expand=True)

    # -- данные ------------------------------------------------------------------
    def refresh(self) -> None:
        """Вход на вкладку и новые данные с сайта: показать то же место со свежим прогрессом."""
        if not self.level:
            place = self._place()
            level = place.get("level") if place.get("level") in self.course.levels else ""
            self.open_level(level or (self.course.levels or [""])[0], int(place.get("n") or 0) if level else 0)
            return
        self._load()
        self._draw_list()
        self._draw_lesson()

    def _load(self) -> None:
        self._view = self.course.view(self.level)
        self._level_data = self._view.level()
        info = self._level_data["info"]
        if info["total"] and info["done"] == info["total"]:
            pilot_achievements.grant(self.course.store.path.parent, f"{self.course.pack.code}:level_{self.level.lower()}")
        self.level_lbl.configure(text=_t("Прогресс уровня: {0}% · уроков изучено {1}/{2}").format(
            int(info["pct"]), info["done"], info["total"]))

    @property
    def lesson(self) -> dict | None:
        lessons = self._view.lessons if self._view else []
        return lessons[self.lesson_no - 1] if 1 <= self.lesson_no <= len(lessons) else None

    @property
    def block(self) -> dict | None:
        return next((b for b in (self.lesson or {}).get("blocks", ()) if b["kind"] == self.kind), None)

    def title_of(self, lesson: dict) -> str:
        part = lesson["part"]
        tail = (" · " + (_t("часть {0}").format(part) if lesson["style"] == "part" else str(part))) if part else ""
        return glossing.tr(lesson["topic"], self.lang) + tail

    # -- переходы ----------------------------------------------------------------
    def open_level(self, level: str, n: int = 0) -> None:
        if not level:
            return
        self.level, self.item, self.kind, self.only = level, None, "words", None
        for code, b in self.level_buttons.items():
            b.set_active(code == level)
        need = self.course.locked(level)
        if need is not None:
            self._view, self._level_data, self.lesson_no = None, {}, 0
            self.level_lbl.configure(text="")
            self._draw_list()
            self._draw_lesson(_t("🔒 {0} откроется, когда пройдёшь {2}% уровня {1} (сейчас {3}%)").format(level, *need))
            return
        self._load()
        count = len(self._view.lessons)
        self.lesson_no = n if 1 <= n <= count else max(0, self._level_data["next"]) + 1
        self._save_place()
        self._draw_list()
        self._draw_lesson()

    def open_lesson(self, n: int) -> None:
        old, self.lesson_no = self.lesson_no, n
        self.item, self.kind, self.only = None, "words", None
        self._save_place()
        for k in (old, n):
            self._paint_row(k)
        self._draw_lesson()

    def open_block(self, kind: str) -> None:
        self.kind, self.item, self.only = kind, None, None
        self._draw_lesson()

    def open_item(self, it: dict | None) -> None:
        self.item = it
        self.step = 0 if it is not None and it["kind"] in ("verb", "grammar") else -1
        self.check.reset()
        self.check.clear()
        self._draw_lesson()

    def move(self, delta: int) -> None:
        items = self.block["items"] if self.block else []
        i = next((k for k, x in enumerate(items) if self.item and x["key"] == self.item["key"]), -1) + delta
        if 0 <= i < len(items):
            self.open_item(items[i])

    def carry_on(self) -> None:
        """Следующая карточка урока, а если урок пройден — следующий урок уровня."""
        if self._view is None or self.lesson is None:
            return
        infos = [self._view.block(b) for b in self.lesson["blocks"]]
        i = lp.next_of(infos)
        if i >= 0:
            b = self.lesson["blocks"][i]
            self.kind, self.only = b["kind"], None
            self.open_item(b["items"][max(0, lp.next_of([self._view.item(x) for x in b["items"]]))])
        elif self._level_data["next"] >= 0:
            self.open_lesson(self._level_data["next"] + 1)

    def handle_back(self) -> bool:
        if self.item is None:
            return False
        self.open_item(None)
        return True

    # -- левая колонка -------------------------------------------------------------
    def toggle_menu(self) -> None:
        self.menu_auto = False
        self.menu_open = not self.menu_open
        if self.menu_open:
            self.left.pack(side=tk.LEFT, fill=tk.Y, padx=(0, px(8)), before=self.right)
        else:
            self.left.pack_forget()
        self.btn_menu.set_active(self.menu_open)

    def _draw_list(self) -> None:
        rows = self._level_data.get("lessons") or []
        if len(rows) != len(self.rows):
            for w in self.list.inner.winfo_children():
                w.destroy()
            self.rows = {}
            for x in rows:
                self.rows[x["index"]] = self._make_row(x["index"])
            self.list.canvas.yview_moveto(0)
        for x in rows:
            row, info = self.rows[x["index"]], x["info"]
            row.dot.configure(fg=STATUS[info["status"]][0])
            row.name.configure(text=f"{x['index']}  {self.title_of(x)}")
            row.pct.configure(text=f"{int(info['pct'])}%")
            self._paint_row(x["index"])

    def _make_row(self, n: int) -> tk.Frame:
        row = tk.Frame(self.list.inner, bg=PANEL, highlightthickness=1, highlightbackground=PANEL, cursor="hand2")
        row.pack(fill=tk.X, padx=px(4))
        row.dot = L(row, "●", size=9, bg=PANEL)
        row.dot.pack(side=tk.LEFT, padx=px(3))
        row.pct = L(row, "", fg=MUTED, size=8, bg=PANEL)
        row.pct.pack(side=tk.RIGHT, padx=px(3))
        row.name = wrap(L(row, "", size=9, bg=PANEL))
        row.name.pack(side=tk.LEFT, fill=tk.X, expand=True, pady=px(3))
        for w in (row, row.dot, row.pct, row.name):
            w.bind("<Button-1>", lambda _e: self.open_lesson(n))
        return row

    def _paint_row(self, n: int) -> None:
        row = self.rows.get(n)
        if row is None:
            return
        on = n == self.lesson_no
        row.configure(highlightbackground=CYAN if on else PANEL)
        for w in (row, row.dot, row.pct, row.name):
            w.configure(bg=BG2 if on else PANEL)

    # -- урок ----------------------------------------------------------------------
    def _clear(self, flow: Flow) -> None:
        for w in flow.items:
            w.destroy()
        flow.items = []
        flow.configure(height=1)

    def _draw_lesson(self, note: str = "") -> None:
        for flow in (self.blocks, self.tools):
            self._clear(flow)
        for w in self.scroll.inner.winfo_children():
            w.destroy()
        self.scroll.canvas.yview_moveto(0)
        self.mic_box.pack_forget()
        lesson = self.lesson
        self.btn_next.set_enabled(lesson is not None)
        if lesson is None:
            self.title_lbl.configure(text="")
            self.lesson_lbl.configure(text="")
            wrap(L(self.scroll.inner, note, fg=AMBER, size=11)).pack(fill=tk.X, pady=px(20))
            return
        info = self._view.lesson(lesson)
        self.title_lbl.configure(text=_t("Урок {0}").format(lesson["index"]) + " · " + self.title_of(lesson))
        self.lesson_lbl._flow_shown = self.item is None
        self.lesson_lbl.configure(text=_t("Прогресс урока: {0}% · наборов изучено {1}/{2}").format(
            int(info["pct"]), info["done"], info["total"]))
        if self.item is None and self.menu_auto:
            self.toggle_menu()
        if self.item is not None:           # на карточке важна высота: к наборам ведёт «← К НАБОРУ»
            self._draw_card()
            return
        for b in lesson["blocks"]:
            status = self._view.block(b)["status"]
            btn = HudButton(self.blocks, f"{KIND[b['kind']]} · {len(b['items'])}",
                            lambda k=b["kind"]: self.open_block(k), height=26, font_size=8,
                            color=CYAN if status == lp.NOT_STARTED else STATUS[status][0], active=b["kind"] == self.kind)
            self.blocks.add(btn)
        self._draw_drills(lesson)
        self._draw_set()

    def _draw_drills(self, lesson: dict) -> None:
        """Тренажёры со словами этого урока. В процент урока не входят: он общий с «Мобильным модулем»."""
        from .drills_page import TITLE
        self.blocks.add(L(self.blocks, _t("Тренажёры урока:"), fg=MUTED, size=9))
        words = drills.words_of([lesson])
        for name in drills.names(self.lang, self.lesson_no):
            b = HudButton(self.blocks, TITLE[name], lambda n=name: self.ctx.open_drill(n, self.level, self.lesson_no),
                          height=26, font_size=8, color=AMBER)
            b.set_enabled(bool(drills.pick(self.lang, self.level, name, words)))
            self.blocks.add(b)

    def _draw_set(self) -> None:
        block = self.block
        if block is None:
            return
        infos = [(x, self._view.item(x)) for x in block["items"]]
        self.tools.add(HudButton(self.tools, _t("Все · {0}").format(len(infos)), lambda: self._filter(None),
                                 height=22, font_size=8, active=self.only is None))
        for code, (color, name) in STATUS.items():
            n = sum(i["status"] == code for _x, i in infos)
            self.tools.add(HudButton(self.tools, f"{name} · {n}", lambda c=code: self._filter(c), height=22,
                                     font_size=8, color=color, active=self.only == code))
        shown = [(x, i) for x, i in infos if self.only in (None, i["status"])]
        grid = tk.Frame(self.scroll.inner, bg=BG)
        grid.pack(fill=tk.X)
        cols = COLS if self.right.winfo_width() > px(900) else COLS // 2
        for c in range(cols):
            grid.grid_columnconfigure(c, weight=1, uniform="tile")
        for k, (x, i) in enumerate(shown):
            row = k // COLS * (1 + COLS // cols) + 1 + k % COLS // cols
            if k % COLS == 0 and len(shown) > COLS:
                L(grid, _t("Блок {0}").format(k // COLS + 1), fg=MUTED, size=8).grid(
                    row=k // COLS * (1 + COLS // cols), column=0, sticky="w", pady=(px(4), 0))
            self._tile(grid, x, i).grid(row=row, column=k % COLS % cols, sticky="nsew", padx=px(2), pady=px(2))
        if not shown:
            L(grid, _t("Здесь пока пусто"), fg=MUTED).grid(row=0, column=0, sticky="w")

    def _filter(self, code: str | None) -> None:
        self.only = None if code == self.only else code
        self._draw_lesson()

    def _tile(self, master, x: dict, info: dict) -> tk.Frame:
        color = STATUS[info["status"]][0]
        tile = tk.Frame(master, bg=PANEL, highlightthickness=1, highlightbackground=LINE, cursor="hand2")
        tk.Frame(tile, bg=color, width=px(4)).pack(side=tk.LEFT, fill=tk.Y)
        box = tk.Frame(tile, bg=PANEL)
        box.pack(side=tk.LEFT, fill=tk.BOTH, expand=True, padx=px(6), pady=px(4))
        name = glossing.tr(x["label"], self.lang) if x["kind"] == "grammar" else x["label"]
        if x.get("num"):
            name = f"{x['num']} · {name}"
        parts = [wrap(L(box, name, fg=CYAN, size=11, bold=True, bg=PANEL)),
                 wrap(L(box, glossing.tr(x.get("ru") or x.get("detail"), self.lang), fg=MUTED, size=9, bg=PANEL)),
                 L(box, f"{int(info['pct'])}%", fg=color, size=8, bg=PANEL, anchor="w")]
        for w in parts:
            w.pack(fill=tk.X, anchor="w")
        for w in (tile, box, *parts):
            w.bind("<Button-1>", lambda _e: self.open_item(x))
        return tile

    # -- карточка --------------------------------------------------------------------
    def _draw_card(self) -> None:
        it, card = self.item, self.course.card(self.item)
        self.card = card
        items = self.block["items"]
        at = next((k for k, x in enumerate(items) if x["key"] == it["key"]), 0)
        for text, cmd, on in ((_t("← К НАБОРУ"), lambda: self.open_item(None), True),
                              (_t("‹ НАЗАД"), lambda: self.move(-1), at > 0),
                              (_t("СЛЕДУЮЩАЯ КАРТОЧКА ›"), lambda: self.move(1), at < len(items) - 1)):
            b = HudButton(self.tools, text, cmd, height=24, font_size=8)
            b.set_enabled(on)
            self.tools.add(b)
        self.tools.add(L(self.tools, f"{at + 1} / {len(items)}", fg=MUTED, size=9))
        info = self._view.item(it)
        box = tk.Frame(self.scroll.inner, bg=PANEL, highlightthickness=1, highlightbackground=LINE)
        box.pack(fill=tk.X)
        grammar = it["kind"] == "grammar"
        wrap(L(box, glossing.tr(it["label"], self.lang) if grammar else it["label"], fg=CYAN,
                size=13 if grammar else 18, bold=True, bg=PANEL)).pack(fill=tk.X, padx=px(10), pady=(px(4), 0))
        head = Flow(box, gap=6)
        head.pack(fill=tk.X, padx=px(10), pady=px(2))
        if not grammar:
            head.add(self.ctx.audio_button(head, "🔊", lambda: card["say"], height=24, font_size=9, width=36))
        know = HudButton(head, _t("✓ ЗНАЮ"), lambda: self._mark("known"), height=24, font_size=8, color=AMBER)
        know.set_enabled(info["status"] != lp.MASTERED)
        head.add(know)
        head.add(HudButton(head, _t("↻ ПОВТОРИТЬ"), lambda: self._mark("review"), height=24, font_size=8))
        color, name = STATUS[info["status"]]
        head.add(L(head, f"{name} · {int(info['pct'])}%", fg=color, size=9, bg=PANEL))
        tag = " · ".join(x for x in (it.get("ipa"), it.get("num"), it.get("affix"), it.get("tag")) if x)
        if tag:
            head.add(L(head, tag, fg=MUTED, size=10, bg=PANEL))

        def line(text: str, fg=TEXT, size=10, **kw) -> None:
            if text:
                wrap(L(box, text, fg=fg, size=size, bg=PANEL, **kw)).pack(fill=tk.X, padx=px(10), pady=px(1))
        line(glossing.tr(it.get("ru"), self.lang), size=11)
        if card["forms"]:
            line(" · ".join(card["forms"]) + (f"   ({_t('неправильный')})" if it.get("irregular") else ""), fg=AMBER)
        line(glossing.tr(it.get("detail"), self.lang), fg=MUTED)
        for x in card["theory"]:
            line(glossing.tr(x.get("h"), self.lang), bold=True)
            line(glossing.tr(x.get("p"), self.lang))
            line(x.get("formula") or "", fg=AMBER)
        if card["steps"]:
            what = _t("12 времён") if it["kind"] == "verb" else _t("Примеры использования")
            line(f"{what} · {len(card['steps'])}   {_t('зачёт — от 80%')}", fg=MUTED, size=9)
        self.step_rows = [self._step_row(i, s) for i, s in enumerate(card["steps"])]
        if card["steps"] or not grammar:
            self._dock_mic()
            self._aim(self.step if self.step < len(card["steps"]) else -1)

    def _dock_mic(self) -> None:
        """Микрофон — колонкой справа от карточки: по высоте окна место дороже всего."""
        self.update_idletasks()
        if self.menu_open and self.right.winfo_width() < px(MIC_W * 2) and self.winfo_width() > 1:
            self.toggle_menu()
            self.menu_auto = True
        self.mic_box.pack(side=tk.RIGHT, fill=tk.Y, padx=(px(6), 0), before=self.scroll)

    def _step_row(self, i: int, s: dict) -> tk.Frame:
        color = STATUS[s["info"]["status"]][0]
        row = tk.Frame(self.scroll.inner, bg=PANEL, highlightthickness=1, highlightbackground=LINE, cursor="hand2")
        row.pack(fill=tk.X, pady=(px(3), 0))
        tk.Frame(row, bg=color, width=px(4)).pack(side=tk.LEFT, fill=tk.Y)
        side = tk.Frame(row, bg=PANEL)
        side.pack(side=tk.RIGHT, padx=px(6), anchor="n", pady=px(4))
        L(side, f"{int(s['info']['pct'])}%", fg=color, size=8).pack(side=tk.LEFT, padx=px(4))
        HudButton(side, "🎤", lambda: self._speak_step(i), height=24, font_size=9, width=36).pack(side=tk.LEFT)
        self.ctx.audio_button(side, "🔊", lambda: s["en"], height=24, font_size=9, width=36).pack(side=tk.LEFT, padx=px(2))
        if self.item["kind"] == "verb":
            for text, mark in (("✓", "known"), ("↻", "review")):
                HudButton(side, text, lambda m=mark: self._mark(m, i), height=24, font_size=9,
                          width=30).pack(side=tk.LEFT, padx=px(1))
        box = tk.Frame(row, bg=PANEL)
        box.pack(side=tk.LEFT, fill=tk.X, expand=True, padx=px(8), pady=px(4))
        texts = [(s["en"], TEXT, 11), (glossing.tr(s["ru"], self.lang), MUTED, 9)]
        if s.get("tense"):
            texts.insert(0, (f"{s['tense']} — {s['tense_ru']}", CYAN, 9))
            texts += [(f"{MODE[m]}: {text}", TEXT, 9) for m, text in s["forms"]]
        labels = [wrap(L(box, text, fg=fg, size=size, bg=PANEL)) for text, fg, size in texts if text]
        row.extra = labels[-3:] if s.get("tense") else []   # формы видны только у выбранного времени
        for w in labels:
            w.pack(fill=tk.X)
        for w in (row, box, *labels):
            w.bind("<Button-1>", lambda _e: self._aim(i))
        return row

    def _aim(self, step: int) -> None:
        """Выбрать, что проверяет микрофон: пример, время глагола или само слово."""
        self.step = step
        for i, row in enumerate(self.step_rows):
            row.configure(highlightbackground=CYAN if i == step else LINE)
            for w in row.extra:
                w.pack(fill=tk.X) if i == step else w.pack_forget()
        self.say_lbl.configure(text=_t("Произнесите: {0}").format(self.target()))

    def target(self) -> str:
        return self.card["steps"][self.step]["en"] if self.step >= 0 else self.card["say"]

    def _speak_step(self, i: int) -> None:
        self._aim(i)
        self.check.toggle()

    def _mark(self, mark: str, step: int | None = None) -> None:
        self.course.record(self.item, step=step, mark=mark)
        self._after_record()

    def _after_record(self) -> None:
        top = self.scroll.canvas.yview()[0]
        self._load()
        self._draw_list()
        self._draw_lesson()
        self.update_idletasks()
        self.scroll.canvas.yview_moveto(top)

    # -- речь ------------------------------------------------------------------------
    def on_speech(self, alts, self_score) -> None:
        if self.item is None:
            return
        word = self.item["label"] if self.step >= 0 and self.item["kind"] == "word" else ""
        out = self.check.evaluate(self.target(), alts, self_score, word)
        if out is None:
            return
        score = int(out[0])
        self.course.record(self.item, step=self.step if self.step >= 0 else None, score=score)
        try:
            self.ctx.sfx("click" if passed(score) else "error")
        except Exception:  # noqa: BLE001 — звук не обязателен
            pass
        self._after_record()

    def on_key(self, event) -> str | None:
        if self.item is not None and is_mic_key(event):
            self.check.toggle()
            return "break"
        return None

    # -- «Фокус» ⛶ -------------------------------------------------------------------
    def in_focus(self) -> bool:
        return zen_mode.is_active(self)

    def toggle_focus(self, on: bool | None = None, **_kw) -> None:
        active = zen_mode.is_active(self)
        on = (not active) if on is None else on
        if on and not active:
            zen_mode.enter(self)
        elif not on and active:
            zen_mode.exit_zen(self)

    def after_zen_toggle(self, on: bool) -> None:
        self._focus = zen_mode.mode_of(self) if on else None
        self.btn_focus.set_active(on)
