"""Вкладка «ТРЕНАЖЁРЫ» отсека языка: диктант, повтор за диктором, род, звуки, смысл фразы. Веб — frontend/src/languages/DrillsPage.tsx.

Задания и проверка — drills.py (общий с вебом), слова и прогресс — drills_data.py.
"""
from __future__ import annotations

import random
import tkinter as tk

from stamina import theme, tts_edge, zen_mode
from stamina.english import glossing
from stamina.english.mic import MicPanel
from stamina.english.ui import Flow, L, ScrollFrame, entry
from stamina.hud import HudButton
from stamina.i18n import t as _t
from stamina.progress_mark import ProgressMark
from stamina.theme import AMBER, BG, CYAN, GREEN, LINE, MUTED, PANEL, RED, TEXT, px

from . import drills
from .drills_data import DrillCourse
from .path_data import course
from .path_page import wrap

TITLE = {drills.DICTATION: _t("Диктант"), drills.GENDER: _t("Род и артикль"), drills.SOUNDS: _t("Звуки"),
         drills.MEANING: _t("Смысл фразы"), drills.SHADOW: _t("Повтор за диктором")}
ABOUT = {drills.DICTATION: _t("Слушайте предложение и пишите его целиком или только пропущенные слова. Ошибки видны "
                              "по буквам, слова с ошибками попадут в «Проверку систем»."),
         drills.GENDER: _t("Выберите артикль к слову. Есть подсказка по окончанию. Слово с ошибкой вернётся в конец "
                           "списка; два верных ответа — и оно усвоено."),
         drills.SOUNDS: _t("Послушайте слово и выберите, какое из двух похожих прозвучало. Дикторы меняются. "
                           "Набор один для всех уровней."),
         drills.MEANING: _t("Два предложения отличаются одной мелочью, а значат разное. Выберите верный смысл, "
                            "опираясь на форму."),
         drills.SHADOW: _t("Послушайте предложение и сразу повторите вслух. Речь оценивает ваше устройство, "
                           "зачёт — от 80%.")}
GENDER_NAME = {"m": _t("мужской род"), "f": _t("женский род"), "n": _t("средний род")}
SHORT = {"m": _t("м. р."), "f": _t("ж. р."), "n": _t("ср. р.")}


def option_label(lang: str, option: str, article: str) -> str:
    """Артикль, а где он одинаков у двух родов (l’) — ещё и род."""
    same = sum(a == article for _o, a in drills.OPTIONS[lang]) > 1
    return f"{article} · {SHORT[option[-1]]}" if same or lang == "es" else article


class DrillsPage(tk.Frame):
    def __init__(self, master, ctx) -> None:
        super().__init__(master, bg=BG)
        self.ctx = ctx
        self.lang = ctx.lang.code
        self.data = DrillCourse(course(ctx))
        self.level = ""
        self.lesson = 0                      # 0 — весь уровень
        self.name = ""                       # открытый тренажёр; пусто — список
        self.mode = "full"
        self.queue: list[dict] = []
        self.at = 0
        self.results: list[tuple[str, bool]] = []
        self.answered = False
        self._focus = None
        self._build()

    def _build(self) -> None:
        top = tk.Frame(self, bg=BG)
        top.pack(fill=tk.X, padx=px(12), pady=(px(6), 0))
        self.title_lbl = L(top, _t("ТРЕНАЖЁРЫ"), fg=AMBER, size=14, bold=True)
        self.title_lbl.pack(side=tk.LEFT)
        self.btn_focus = HudButton(top, "⛶", self.toggle_focus, height=22, font_size=11, color=AMBER, width=28)
        self.btn_focus.pack(side=tk.LEFT, padx=px(6))
        self.count_lbl = L(top, "", fg=MUTED, size=10)
        self.count_lbl.pack(side=tk.LEFT, padx=px(6))
        self.btn_exit = HudButton(top, _t("← К ТРЕНАЖЁРАМ"), self.home, height=24, font_size=8)
        self.levels = Flow(self)
        self.level_buttons: dict[str, HudButton] = {}
        for code in self.data.levels:
            b = HudButton(self.levels, code, lambda c=code: self.set_level(c), height=24, font_size=8, width=48)
            self.levels.add(b)
            self.level_buttons[code] = b
        self.lesson_btn = HudButton(self.levels, "", lambda: self.set_level(self.level), height=24, font_size=8,
                                    color=AMBER)
        self.levels.add(self.lesson_btn)
        self.scroll = ScrollFrame(self, bg=BG)
        self.scroll.autohide = True
        self.scroll.pack(fill=tk.BOTH, expand=True, padx=px(12), pady=px(6))

    # -- выбор ---------------------------------------------------------------------
    def refresh(self) -> None:
        if not self.level:
            saved = self.ctx.progress.data.get("drill_level")
            self.level = saved if saved in self.data.levels else (self.data.levels or [""])[0]
        if not self.name:
            self.home()

    def set_level(self, level: str, lesson: int = 0) -> None:
        self.level, self.lesson = level, lesson
        if self.ctx.progress.data.get("drill_level") != level:
            self.ctx.progress.data["drill_level"] = level
            self.ctx.progress.save()
        self.home()

    def open_lesson(self, name: str, level: str, lesson: int) -> None:
        """Из урока «Пути»: сразу тренажёр со словами этого урока."""
        self.set_level(level, lesson)
        self.start(name)

    def _clear(self) -> tk.Frame:
        if getattr(self, "mic", None) is not None:       # ушли с задания — микрофон не слушает
            self.ctx.asr.stop()
            self.mic = None
        for w in self.scroll.inner.winfo_children():
            w.destroy()
        self.scroll.canvas.yview_moveto(0)
        box = tk.Frame(self.scroll.inner, bg=BG)
        box.pack(fill=tk.X)
        return box

    def home(self) -> None:
        self.name = ""
        self.btn_exit.pack_forget()
        self.title_lbl.configure(text=_t("ТРЕНАЖЁРЫ"))
        self.count_lbl.configure(text="")
        self.levels.pack(fill=tk.X, padx=px(12), pady=(px(6), 0), before=self.scroll)
        for code, b in self.level_buttons.items():
            b.set_active(code == self.level)
        self.lesson_btn._flow_shown = bool(self.lesson)
        self.lesson_btn.set_text(_t("Урок {0}").format(self.lesson) + "  ✕")
        self.levels._later()
        box = self._clear()
        need = self.data.course.locked(self.level) if self.level else None
        if need is not None:
            wrap(L(box, _t("🔒 {0} откроется, когда пройдёшь {2}% уровня {1} (сейчас {3}%)").format(self.level, *need),
                   fg=AMBER, size=11)).pack(fill=tk.X, pady=px(20))
            return
        wide = self.winfo_width() > px(760)
        for i, name in enumerate(drills.names(self.lang, self.lesson)):
            row, col = divmod(i, 2) if wide else (i, 0)
            self._trainer(box, name).grid(row=row, column=col, sticky="nsew", padx=(px(8) if col else 0, 0),
                                          pady=(0, px(8)))
            box.grid_columnconfigure(col, weight=1, uniform="drill")

    def _trainer(self, box: tk.Frame, name: str) -> tk.Frame:
        s = self.data.stats(self.level, name, self.lesson)
        card = tk.Frame(box, bg=PANEL, highlightthickness=1, highlightbackground=LINE)
        L(card, TITLE[name], fg=CYAN, size=14, bold=True).pack(anchor="w", padx=px(12), pady=(px(8), 0))
        wrap(L(card, ABOUT[name], fg=TEXT, size=10)).pack(fill=tk.X, padx=px(12), pady=px(2))
        wrap(L(card, _t("Заданий: {0} · начато: {1} · усвоено: {2} · на повтор: {3}").format(
            s["total"], s["started"], s["known"], s["again"])
               if s["total"] else _t("Здесь пока пусто"), fg=MUTED, size=9)).pack(fill=tk.X, padx=px(12))
        if s["total"]:
            mark = ProgressMark(card)
            mark.set(s["known"], s["total"])
            mark.pack(fill=tk.X, padx=px(12), pady=(px(4), 0))
        row = Flow(card, gap=6)
        row.pack(fill=tk.X, padx=px(12), pady=px(8))
        modes = (("full", _t("▶ ПРЕДЛОЖЕНИЕ ЦЕЛИКОМ")), ("gaps", _t("▶ ТОЛЬКО ПРОПУСКИ"))) \
            if name == drills.DICTATION else (("", _t("▶ НАЧАТЬ")),)
        for mode, text in modes:
            b = HudButton(row, text, lambda m=mode: self.start(name, m), height=30, font_size=9, color=AMBER)
            b.set_enabled(bool(s["total"]))
            row.add(b)
        return card

    # -- заход ---------------------------------------------------------------------
    def start(self, name: str, mode: str = "") -> None:
        if self.data.course.locked(self.level) is not None:
            return
        queue = self.data.session(self.level, name, self.lesson)
        if not queue:
            return
        self.name, self.mode, self.queue = name, mode or self.mode, queue
        self.at, self.results = 0, []
        self.levels.pack_forget()
        self.btn_exit.pack(side=tk.RIGHT)
        self.title_lbl.configure(text=TITLE[name].upper())
        self._draw()

    @property
    def card(self) -> dict:
        return self.queue[self.at]

    def _draw(self) -> None:
        box = self._clear()
        self.answered = False
        where = _t("Урок {0}").format(self.lesson) if self.lesson else self.level
        self.count_lbl.configure(text=f"{where} · {self.at + 1} / {len(self.queue)}")
        self.panel = tk.Frame(box, bg=PANEL, highlightthickness=1, highlightbackground=LINE)
        self.panel.pack(fill=tk.X)
        {drills.DICTATION: self._dictation, drills.GENDER: self._gender, drills.SHADOW: self._shadow}.get(
            self.name, self._choice)()

    def next(self) -> None:
        if not self.answered:
            return
        self.at += 1
        if self.at < len(self.queue):
            self._draw()
        else:
            self._finish()

    def _verdict(self, ok: bool, text: str) -> None:
        self.results.append((self.card["key"], ok))
        self.ctx.sfx("click" if ok else "error")
        self.answered = True
        self.focus_set()                     # Enter дальше ловит страница, а не поле ввода
        row = tk.Frame(self.panel, bg=PANEL)  # «Дальше» — сразу под ответом: пояснения ниже могут уйти за край
        row.pack(fill=tk.X, padx=px(12), pady=px(4))
        HudButton(row, _t("ДАЛЬШЕ ›  Enter"), self.next, height=30, font_size=9, color=AMBER).pack(side=tk.RIGHT)
        wrap(L(row, text, fg=GREEN if ok else RED, size=13, bold=True)).pack(side=tk.LEFT, fill=tk.X, expand=True)

    def _pad(self) -> None:
        tk.Frame(self.panel, bg=PANEL, height=px(8)).pack()

    def _finish(self) -> None:
        box = self._clear()
        good = sum(ok for _k, ok in self.results)
        self.count_lbl.configure(text="")
        self.answered = False
        panel = tk.Frame(box, bg=PANEL, highlightthickness=1, highlightbackground=LINE)
        panel.pack(fill=tk.X)
        L(panel, _t("Верно {0} из {1}").format(good, len(self.results)), fg=CYAN, size=18, bold=True).pack(
            anchor="w", padx=px(12), pady=(px(10), px(2)))
        s = self.data.stats(self.level, self.name, self.lesson)
        wrap(L(panel, _t("Заданий: {0} · начато: {1} · усвоено: {2} · на повтор: {3}").format(
            s["total"], s["started"], s["known"], s["again"]),
               fg=MUTED)).pack(fill=tk.X, padx=px(12))
        row = Flow(panel, gap=6)
        row.pack(fill=tk.X, padx=px(12), pady=px(10))
        name, mode = self.name, self.mode
        row.add(HudButton(row, _t("▶ ЕЩЁ"), lambda: self.start(name, mode), height=30, font_size=9, color=AMBER))
        row.add(HudButton(row, _t("← К ТРЕНАЖЁРАМ"), self.home, height=30, font_size=9))

    # -- диктант -------------------------------------------------------------------
    def _dictation(self) -> None:
        text = self.card["text"]
        row = Flow(self.panel, gap=6)
        row.pack(fill=tk.X, padx=px(12), pady=(px(10), px(4)))
        self.btn_say = self.ctx.audio_button(row, _t("🔊 ПРОСЛУШАТЬ"), lambda: text, height=32, font_size=10, color=AMBER)
        row.add(self.btn_say)
        row.add(self.ctx.audio_button(row, _t("🐢 МЕДЛЕННО"), lambda: text, slow=True, height=32, font_size=9))
        self.fields: list[tk.Entry] = []
        if self.mode == "gaps":
            line = Flow(self.panel, gap=5)
            line.pack(fill=tk.X, padx=px(12), pady=px(4))
            at = 0
            for x, y in drills.gaps(self.card):
                self._given(line, text[at:x])
                e = entry(line, width=max(4, y - x + 1), size=14)
                line.add(e)
                self.fields.append(e)
                at = y
            self._given(line, text[at:])
        else:
            e = entry(self.panel, width=20, size=14)
            e.pack(fill=tk.X, padx=px(12), pady=px(4), ipady=px(5))
            self.fields.append(e)
        for i, e in enumerate(self.fields):
            e.bind("<Return>", lambda _e, k=i: self._enter(k))
            e.bind("<FocusIn>", lambda _e, w=e: setattr(self, "_field", w), add="+")
        self._field = self.fields[0]
        self.tools = Flow(self.panel, gap=4)
        self.tools.pack(fill=tk.X, padx=px(12), pady=(px(2), px(10)))
        self.tools.add(HudButton(self.tools, _t("ПРОВЕРИТЬ  Enter"), self.check, height=30, font_size=9, color=AMBER))
        for ch in drills.LETTERS.get(self.lang, ""):
            self.tools.add(HudButton(self.tools, ch, lambda c=ch: self._type(c), height=30, font_size=11, width=32))
        self.fields[0].focus_set()
        self.ctx.say(text, btn=self.btn_say)

    @staticmethod
    def _given(line: Flow, text: str) -> None:
        for word in text.split():
            line.add(L(line, word, size=14, bg=PANEL))

    def _type(self, ch: str) -> None:
        self._field.insert(tk.INSERT, ch)
        self._field.focus_set()

    def _enter(self, i: int) -> str:
        if i + 1 < len(self.fields):
            self.fields[i + 1].focus_set()
        else:
            self.check()
        return "break"

    def check(self) -> None:
        if self.answered:
            return
        typed = [e.get() for e in self.fields]
        got = self.data.check(self.level, self.card, self.mode, typed[0] if self.mode == "full" else typed)
        for e in self.fields:
            e.configure(state="disabled", disabledforeground=TEXT)
        self.tools.pack_forget()
        self._verdict(got["ok"], _t("Без ошибок") if got["score"] == 100 else _t("Точность {0}%").format(got["score"]))
        self._marks(got["marks"])
        ru = glossing.tr(self.card["ru"], self.lang)
        if ru:
            wrap(L(self.panel, ru, fg=MUTED, size=11)).pack(fill=tk.X, padx=px(12), pady=px(2))
        if got["words"]:
            wrap(L(self.panel, _t("Слова с ошибками: {0}").format(", ".join(got["words"])), fg=AMBER, size=10)).pack(
                fill=tk.X, padx=px(12))
        if got["missed"]:
            wrap(L(self.panel, _t("Добавлено в «Проверку систем»: {0}").format(len(got["missed"])), fg=MUTED,
                   size=9)).pack(fill=tk.X, padx=px(12))
        self._pad()

    def _marks(self, marks: list[list[str]]) -> None:
        """Предложение по буквам: верно — обычным, неверно — жёлтым, пропущено — красным, лишнее — зачёркнуто."""
        box = tk.Text(self.panel, height=1, wrap="word", bg=PANEL, fg=TEXT, relief="flat", bd=0, highlightthickness=0,
                      font=theme.font(16), cursor="arrow", takefocus=0)
        for name, kw in (("wrong", {"foreground": AMBER, "underline": True}), ("miss", {"foreground": RED,
                         "underline": True}), ("extra", {"foreground": MUTED, "overstrike": True}),
                         ("given", {"foreground": MUTED}), ("ok", {})):
            box.tag_configure(name, **kw)
        for text, state in marks:
            box.insert("end", text, state)
        box.configure(state="disabled")

        def fit(_e=None) -> None:
            n = box.count("1.0", "end-1c", "displaylines") or 0
            n = n[0] if isinstance(n, tuple) else n
            if int(box.cget("height")) != n + 1:
                box.configure(height=n + 1)
        box.bind("<Configure>", lambda _e: box.after_idle(fit))
        box.pack(fill=tk.X, padx=px(12), pady=px(2))
        wrap(L(self.panel, _t("Жёлтым — не та буква, красным — пропущена, зачёркнуто — лишняя."), fg=MUTED,
               size=8)).pack(fill=tk.X, padx=px(12))

    # -- род и артикль -------------------------------------------------------------
    def _gender(self) -> None:
        card = self.card
        head = Flow(self.panel, gap=8)
        head.pack(fill=tk.X, padx=px(12), pady=(px(10), 0))
        head.add(L(head, card["word"], fg=CYAN, size=26, bold=True, bg=PANEL))
        head.add(self.ctx.audio_button(head, "🔊", lambda: card["word"], height=28, font_size=10, width=40))
        if card["ru"]:
            wrap(L(self.panel, glossing.tr(card["ru"], self.lang), size=12)).pack(fill=tk.X, padx=px(12))
        elif card["example"]["ru"]:          # перевода слова нет — его поясняет пример
            wrap(L(self.panel, "« " + glossing.tr(card["example"]["ru"], self.lang) + " »", fg=MUTED, size=11)).pack(
                fill=tk.X, padx=px(12))
        row = Flow(self.panel, gap=6)
        row.pack(fill=tk.X, padx=px(12), pady=px(10))
        self.options: dict[str, HudButton] = {}
        for i, (option, article) in enumerate(drills.OPTIONS[self.lang], 1):
            b = HudButton(row, f"{option_label(self.lang, option, article)}   {i}", lambda o=option: self.choose(o),
                          height=44, font_size=14, width=150)
            row.add(b)
            self.options[option] = b
        self.hint_lbl = wrap(L(self.panel, "", fg=AMBER, size=10))
        self.rule = drills.hint(self.lang, card["word"])
        self.btn_hint = HudButton(self.panel, _t("💡 ПОДСКАЗКА"), self.show_hint, height=26, font_size=8)
        if self.rule:
            self.btn_hint.pack(anchor="w", padx=px(12), pady=(0, px(10)))
        self.focus_set()

    def _rule_text(self) -> str:
        return _t("Слова на -{0}: обычно {1}").format(self.rule["end"], self.rule["article"])

    def show_hint(self) -> None:
        if self.rule and not self.answered:
            self.btn_hint.pack_forget()
            self.hint_lbl.configure(text=self._rule_text())
            self.hint_lbl.pack(fill=tk.X, padx=px(12), pady=(0, px(10)))

    def choose(self, option: str) -> None:
        if self.answered:
            return
        card = self.card
        got = self.data.answer(card, option)
        self.btn_hint.pack_forget()
        self.hint_lbl.pack_forget()
        for o, b in self.options.items():
            mine = o in (option, got["option"])
            b.set_color((GREEN if o == got["option"] else RED) if mine else MUTED)
            b.set_active(mine)
        self._verdict(got["ok"], f"{got['full']} — {GENDER_NAME[got['gender']]}")
        notes = []
        if got["hint"]:
            notes.append(self._rule_text() + (". " + _t("Это слово — исключение") if got["exception"] else ""))
        if got["el"]:
            notes.append(_t("Род женский, но в единственном числе говорят el: слово начинается с ударного а"))
        if card["example"]["en"]:
            notes.append(card["example"]["en"])
        for text in notes:
            wrap(L(self.panel, text, fg=MUTED, size=10)).pack(fill=tk.X, padx=px(12))
        if not got["ok"]:
            self.queue.append(card)          # как «Не знаю»: в конец списка
        self._pad()
        self.ctx.say(got["full"])

    # -- звуки и смысл фразы ---------------------------------------------------------
    def _choice(self) -> None:
        card, by_ear = self.card, self.name == drills.SOUNDS
        head = Flow(self.panel, gap=8)
        head.pack(fill=tk.X, padx=px(12), pady=(px(10), 0))
        self.voice = random.choice(tts_edge.CAST.get(self.lang, ("",))) if by_ear else ""
        self.btn_say = HudButton(head, _t("🔊 ПРОСЛУШАТЬ") + ("   ␣" if by_ear else ""), self.replay, height=32,
                                 font_size=10, color=AMBER)
        if by_ear:
            head.add(self.btn_say)
            head.add(L(head, card["title"], fg=MUTED, size=12))
        else:
            wrap(L(self.panel, card["text"], fg=CYAN, size=20, bold=True)).pack(
                fill=tk.X, padx=px(12), pady=(px(10), 0), before=head)
            head.add(self.btn_say)
            wrap(L(self.panel, _t("Что это значит?"), fg=MUTED, size=10)).pack(fill=tk.X, padx=px(12), pady=(px(6), 0))
        self.options = {}
        row = Flow(self.panel, gap=6) if by_ear else tk.Frame(self.panel, bg=PANEL)
        row.pack(fill=tk.X, padx=px(12), pady=px(10))
        for i, text in enumerate(card["options"]):
            if by_ear:
                b = HudButton(row, f"{text}   {i + 1}", lambda n=i: self.pick(n), height=48, font_size=16, width=190)
                row.add(b)
            else:                            # толкование длинное: кнопка с номером, рядом переносимый текст
                line = tk.Frame(row, bg=PANEL)
                line.pack(fill=tk.X, pady=px(3))
                b = HudButton(line, str(i + 1), lambda n=i: self.pick(n), height=36, font_size=13, width=48)
                b.pack(side=tk.LEFT)
                lbl = wrap(L(line, glossing.tr(text, self.lang), size=13, cursor="hand2"))
                lbl.bind("<Button-1>", lambda _e, n=i: self.pick(n))
                lbl.pack(side=tk.LEFT, fill=tk.X, expand=True, padx=px(8))
            self.options[str(i)] = b
        self.focus_set()
        if by_ear:
            self.replay()

    def replay(self) -> None:
        self.ctx.say(self.card["text"], btn=self.btn_say, voice=self.voice)

    def pick(self, n: int) -> None:
        if self.answered:
            return
        card = self.card
        got = self.data.choose(self.name, card, n)
        for o, b in self.options.items():
            mine = o in (str(n), str(got["right"]))
            b.set_color((GREEN if o == str(got["right"]) else RED) if mine else MUTED)
            b.set_active(mine)
        if self.name == drills.SOUNDS:
            right = card["options"][got["right"]]
            self._verdict(got["ok"], f"{right} — {glossing.tr(card['means'][got['right']], self.lang)}")
            row = Flow(self.panel, gap=6)            # сравнить оба слова одним голосом
            row.pack(fill=tk.X, padx=px(12))
            for word, ru in zip(card["options"], card["means"]):
                row.add(HudButton(row, f"🔊 {word}", lambda w=word: self.ctx.say(w, voice=self.voice), height=30,
                                  font_size=10))
                row.add(L(row, glossing.tr(ru, self.lang), fg=MUTED, size=10))
        else:
            self._verdict(got["ok"], glossing.tr(got["why"], self.lang))   # верный вариант уже зелёный — тут правило
            mate = f"{got['mate']['text']} — {glossing.tr(got['mate']['ru'], self.lang)}"
            wrap(L(self.panel, _t("Сравните: {0}").format(mate), fg=MUTED, size=11)).pack(
                fill=tk.X, padx=px(12), pady=px(2))
            self.ctx.say(card["text"])
        if not got["ok"]:
            self.queue.append(card)
        self._pad()

    # -- повтор за диктором ----------------------------------------------------------
    def _shadow(self) -> None:
        text = self.card["text"]
        wrap(L(self.panel, text, fg=CYAN, size=18, bold=True)).pack(fill=tk.X, padx=px(12), pady=(px(10), 0))
        ru = glossing.tr(self.card["ru"], self.lang)
        if ru:
            wrap(L(self.panel, ru, fg=MUTED, size=11)).pack(fill=tk.X, padx=px(12))
        row = Flow(self.panel, gap=6)
        row.pack(fill=tk.X, padx=px(12), pady=px(6))
        self.voice = ""
        self.btn_say = HudButton(row, _t("🔊 ПРОСЛУШАТЬ") + "   ␣", self.replay, height=32, font_size=10, color=AMBER)
        row.add(self.btn_say)
        row.add(self.ctx.audio_button(row, _t("🐢 МЕДЛЕННО"), lambda: text, slow=True, height=32, font_size=9))
        self.mic = MicPanel(self.panel, self.ctx, self.spoken, bg=PANEL)
        self.mic.pack(padx=px(12), pady=(0, px(10)))
        self.focus_set()
        self.replay()

    def spoken(self, variants, own: int | None) -> None:
        """Ничего не услышали — попытка не считается, можно сказать ещё раз."""
        if self.answered or self.name != drills.SHADOW or not (variants or own is not None):
            return
        got = self.data.spoken(self.card, list(variants or []), own)
        self.mic.pack_forget()
        self._verdict(got["ok"], _t("Точность {0}%").format(got["score"]))
        if got["heard"]:
            wrap(L(self.panel, _t("Распознано: «{0}»").format(got["heard"]), size=11)).pack(fill=tk.X, padx=px(12))
        if got["words"]:
            wrap(L(self.panel, _t("Прозвучало иначе: {0}").format(", ".join(got["words"])), fg=AMBER, size=10)).pack(
                fill=tk.X, padx=px(12))
        self._pad()

    # -- клавиши и фокус -------------------------------------------------------------
    def handle_back(self) -> bool:
        if not self.name:
            return False
        self.home()
        return True

    def on_key(self, event) -> str | None:
        if not self.name:
            return None
        if event.keysym in ("Return", "KP_Enter") and self.answered:
            self.next()
            return "break"
        if self.name == drills.GENDER and not self.answered and event.char.isdigit():
            options = drills.OPTIONS[self.lang]
            if 1 <= int(event.char) <= len(options):
                self.choose(options[int(event.char) - 1][0])
                return "break"
        if self.name in (drills.SOUNDS, drills.MEANING) and not self.answered and event.char in ("1", "2"):
            self.pick(int(event.char) - 1)
            return "break"
        if self.name in (drills.SOUNDS, drills.SHADOW) and not self.answered and event.keysym == "space":
            self.replay()
            return "break"
        if self.name == drills.SHADOW and not self.answered and event.keysym.lower() in ("m", "cyrillic_softsign"):
            self.mic.toggle()
            return "break"
        return None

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
