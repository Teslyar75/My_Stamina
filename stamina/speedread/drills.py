"""Экраны тренажёров скорочтения. Задания и подсчёт — drill_core.py (общий с вебом).

Порядок везде один: карточка «зачем и как» → задание → результат и что делать дальше.
"""
from __future__ import annotations

import time
import tkinter as tk
import tkinter.font as tkfont

from stamina import theme
from stamina.i18n import t as _t
from stamina.theme import AMBER, BG, BG2, CYAN, FAINT, GREEN, MUTED, PANEL, RED, TEXT, blend, px

from . import drill_core as core
from .exercises import ExerciseBase, reading_lang
from .ui import Choice, HudButton, HudPanel, L

VARIANT = "v2"            # счёт изменился: прежние результаты («default») с новыми не сравниваем
START_WPM = 200
ENTER = ("Return", "KP_Enter", "space")
REPEAT = ("r", "R", "Cyrillic_ka", "Cyrillic_KA")


def material(ctx) -> tuple[str, str, int]:
    """(текст текущей книги, язык, место чтения в словах)."""
    try:
        tid = ctx.lib.index.get("active_reading")
        if tid:
            m = ctx.lib.meta(tid) or {}
            text = ctx.lib.reading_text(tid)
            if text:
                return text, m.get("lang") or "", int(m["positions"]["reading"].get("word", 0))
    except Exception:  # noqa: BLE001 — без книги есть запасной текст
        pass
    return "", reading_lang(ctx), 0


class Drill(ExerciseBase):
    """Общий ход тренажёра; наследники показывают само задание."""

    def __init__(self, master, ctx, on_exit, code: str) -> None:
        super().__init__(master, ctx, on_exit)
        self.code = code
        self.info = next(d for d in core.DRILLS if d[0] == code)
        self.h1.configure(text=_t(self.info[4]).upper())
        self.h2.configure(text=_t(self.info[5]))
        self.stage = tk.Frame(self.body, bg=BG)
        self.stage.pack(fill=tk.BOTH, expand=True)
        self.task: dict = {}
        self.phase = "intro"
        self.intro()

    # -- каркас ------------------------------------------------------------------
    def clear(self) -> tk.Frame:
        self.stop()
        for w in self.stage.winfo_children():
            w.destroy()
        return self.stage

    def _card(self, title: str, accent=None) -> tk.Frame:
        """Панель по центру сцены шириной до 760 точек."""
        box = tk.Frame(self.clear(), bg=BG)
        box.pack(expand=True)
        p = HudPanel(box, title, accent=accent or CYAN)
        p.pack()
        tk.Frame(p.body, bg=PANEL, width=px(700), height=1).pack()
        return p.body

    def intro(self) -> None:
        self.phase = "intro"
        b = self._card(_t(self.info[4]), AMBER)
        for cap, text in ((_t("ЗАЧЕМ"), self.info[6]), (_t("КАК"), self.info[7])):
            L(b, cap, fg=AMBER, size=9, bold=True).pack(anchor="w", pady=(px(8), 0))
            L(b, _t(text), fg=TEXT, size=13, wraplength=px(690), justify="left").pack(anchor="w")
        L(b, _t("Текст берётся из книги, которую вы читаете, рядом с вашим местом. Нет книги — из запасного рассказа."),
          fg=MUTED, size=9, wraplength=px(690), justify="left").pack(anchor="w", pady=(px(12), px(8)))
        HudButton(b, _t("▶ НАЧАТЬ  ENTER"), self.start, color=GREEN, height=44, font_size=12, width=240).pack(pady=(px(4), px(8)))
        self.app_focus()

    def _head(self) -> None:
        if not self.strip.winfo_manager():
            self.strip.pack(fill=tk.X, padx=px(14), pady=(px(4), px(8)), before=self.body)

    def app_focus(self) -> None:
        try:
            self.winfo_toplevel().focus_set()
        except tk.TclError:
            pass

    def wpm(self) -> float:
        return float(self.ctx.sstore.settings.get("drill_wpm") or START_WPM)

    def start(self) -> None:
        self.clear()
        text, lang, place = material(self.ctx)
        self.task = core.make(self.code, text, lang, wpm=self.wpm(), place=place)
        self.phase = "run"
        self.run()

    def run(self) -> None:
        raise NotImplementedError

    def done(self, stats: dict) -> None:
        """Подсчёт, запись и карточка результата."""
        res = core.finish(self.code, stats)
        st = self.ctx.sstore
        before = ((st.data["exercises"].get(self.code) or {}).get(VARIANT) or {}).get("best")
        if res.get("wpm"):
            st.settings["drill_wpm"] = res["wpm"]
        if res.get("pace"):
            st.settings["drill_pace"] = res["pace"]
        xp, record = st.add_exercise(self.code, VARIANT, res["result"], res["stars"], lower_is_better=res["lower"])
        self.ctx.changed()
        self.phase = "result"
        n = res["stars"]
        b = self._card(_t("РЕЗУЛЬТАТ"), GREEN)
        L(b, "★" * n + "☆" * (3 - n), fg=AMBER, size=26, bold=True).pack()
        if record:
            L(b, _t("★ НОВЫЙ РЕКОРД! ").strip(), fg=GREEN, size=11, bold=True).pack()
        grid = tk.Frame(b, bg=PANEL)
        grid.pack(pady=px(10))
        for i, (cap, value) in enumerate(res["lines"]):
            L(grid, _t(cap), fg=MUTED, size=11).grid(row=i, column=0, sticky="e", padx=(0, px(14)), pady=px(2))
            L(grid, value, fg=CYAN, size=15, bold=True, mono=True).grid(row=i, column=1, sticky="w")
        if before is not None and not record:
            L(b, _t("Ваш рекорд: {0}").format(f"{before:g}"), fg=MUTED, size=9).pack()
        L(b, _t(res["advice"]), fg=TEXT, size=12, wraplength=px(660), justify="center").pack(pady=px(8))
        row = tk.Frame(b, bg=PANEL)
        row.pack(pady=(px(4), px(8)))
        HudButton(row, _t("⟲ ЕЩЁ РАЗ  ENTER"), self.start, color=GREEN, height=40, width=200).pack(side=tk.LEFT, padx=px(4))
        HudButton(row, _t("К ТРЕНАЖЁРАМ  ESC"), self.exit, height=40, width=200).pack(side=tk.LEFT, padx=px(4))
        L(b, f"+{xp} XP", fg=AMBER, size=9, bold=True).pack()
        self.app_focus()

    def on_key(self, e) -> None:
        ks = e.keysym
        if ks == "Escape":
            self.exit()
        elif self.phase in ("intro", "result"):
            if ks in ENTER or ks in REPEAT:
                self.start()
        elif self.phase == "run":
            self.run_key(e)

    def run_key(self, e) -> None:
        pass


# ---------------------------------------------------------------------------
class ReadDrill(Drill):
    """Отрывок на время (замер, тройной разгон, указка, беглый просмотр) и вопросы по нему."""

    def run(self) -> None:
        self.secs: list[float] = []
        self.strip.pack_forget()             # пока читаем, место нужнее тексту
        self.pace = 0.0
        if self.task["pace"]:
            self.pace = float(self.ctx.sstore.settings.get("drill_pace") or self.task["pace"])
        self._read()

    def _read(self) -> None:
        root = self.clear()
        self.phase = "run"
        self.reading, self._fitted = True, None
        n, total = len(self.secs) + 1, self.task["passes"]
        top = tk.Frame(root, bg=BG)
        top.pack(fill=tk.X)
        cap = _t("Проход {0} из {1}").format(n, total) if total > 1 else ""
        L(top, cap, fg=AMBER, size=11, bold=True, bg=BG).pack(side=tk.LEFT)
        self.lbl = L(top, "", fg=CYAN, size=13, bold=True, mono=True, bg=BG)
        self.lbl.pack(side=tk.RIGHT)
        bottom = tk.Frame(root, bg=BG)
        bottom.pack(side=tk.BOTTOM, pady=(px(8), 0))
        if self.pace:
            HudButton(bottom, "−", lambda: self._tempo(-10), height=38, width=44).pack(side=tk.LEFT)
        HudButton(top, "✕  ESC", self.exit, height=26, font_size=8).pack(side=tk.RIGHT, padx=(px(10), 0))
        HudButton(bottom, _t("ПРОЧИТАНО  ENTER"), self._read_done, color=GREEN, height=38, width=240).pack(
            side=tk.LEFT, padx=px(6))
        if self.pace:
            HudButton(bottom, "+", lambda: self._tempo(10), height=38, width=44).pack(side=tk.LEFT)
        wrap = tk.Frame(root, bg=BG2)
        wrap.pack(fill=tk.BOTH, expand=True, pady=(px(6), 0))
        self.text = tk.Text(wrap, bg=BG2, fg=TEXT, wrap="word", relief="flat", highlightthickness=0, bd=0,
                            cursor="arrow", takefocus=0, spacing2=px(3), padx=px(10), pady=px(10))
        self.text.pack(fill=tk.BOTH, expand=True)
        self.text.insert("1.0", self.task["text"])
        self.text.tag_configure("on", background=blend(AMBER, BG, 0.65), foreground=TEXT)
        self.text.tag_configure("past", foreground=blend(TEXT, BG, 0.35))
        self.text.configure(state=tk.DISABLED)
        self.text.bind("<Configure>", self._fit)
        self.t0 = time.perf_counter()
        self.at = 0.0
        self.t_last = self.t0
        self._spans()
        self._tick()
        self.app_focus()

    def _fit(self, e) -> None:
        """Строка не длиннее 75 знаков, шрифт такой, чтобы отрывок поместился без прокрутки."""
        if (e.width, e.height) == getattr(self, "_fitted", None) or e.width < 100:
            return
        self._fitted = (e.width, e.height)
        for size, cols in ((17, 75), (16, 75), (15, 75), (14, 75), (13, 80), (12, 85), (12, 100), (11, 100), (10, 110)):
            f = tkfont.Font(font=theme.font(size))
            width = min(e.width - px(20), f.measure("абвгдеnopqrs ") / 13 * cols)
            self.text.configure(font=theme.font(size), padx=max(px(10), int((e.width - width) / 2)))
            need = self.text.count("1.0", "end", "update", "ypixels")
            if (need[0] if isinstance(need, tuple) else need or 0) <= e.height - px(20):
                break

    def _spans(self) -> None:
        """Группы по 2–3 слова для указки: [(начало, конец, доля слов)]."""
        self.groups, pos, words = [], 0, self.task["text"].split(" ")
        buf: list[str] = []
        for i, w in enumerate(words):
            buf.append(w)
            full = len(buf) == 3 or sum(map(len, buf)) >= 14 or w[-1:] in ".!?…,;:"
            if full or i == len(words) - 1:
                size = len(" ".join(buf))
                self.groups.append((pos, pos + size, len(buf)))
                pos += size + 1
                buf = []

    def _tempo(self, d: float) -> None:
        self.pace = max(80, min(900, self.pace + d))

    def _tick(self) -> None:
        self._job = None
        now = time.perf_counter()
        el = now - self.t0
        if self.pace:
            self.at += (now - self.t_last) * self.pace / 60       # сколько слов уже показано
            self.t_last = now
            seen = 0
            for a, b, n in self.groups:
                if seen + n > self.at:
                    self.text.tag_remove("on", "1.0", tk.END)
                    self.text.tag_add("on", f"1.0+{a}c", f"1.0+{b}c")
                    self.text.tag_add("past", "1.0", f"1.0+{a}c")
                    self.text.see(f"1.0+{b}c")
                    break
                seen += n
            else:
                self._read_done()
                return
            self.lbl.configure(text=_t("{0} сл/мин").format(f"{self.pace:.0f}"))
        elif self.task["limit"]:
            left = self.task["limit"] - el
            if left <= 0:
                self._read_done()
                return
            self.lbl.configure(text=_t("осталось {0} с").format(f"{left:.0f}"), fg=RED if left < 5 else CYAN)
        else:
            self.lbl.configure(text=f"{int(el) // 60}:{int(el) % 60:02d}")
        self._job = self.after(50, self._tick)

    def _read_done(self) -> None:
        if not self.reading:
            return
        el = time.perf_counter() - self.t0
        if el < 1.0:                     # тот же Enter, которым начали
            return
        self.reading = False
        self.secs.append(el)
        if len(self.secs) < self.task["passes"]:
            speeds = [round(self.task["words"] / s * 60) for s in self.secs]
            self.phase = "pause"
            b = self._card(_t("Проход {0} из {1}").format(len(self.secs), self.task["passes"]), AMBER)
            L(b, _t("{0} сл/мин").format(" → ".join(map(str, speeds))), fg=CYAN, size=22, bold=True, mono=True).pack(pady=px(8))
            L(b, _t("Тот же отрывок ещё раз. Теперь быстрее: слова уже знакомы."), fg=TEXT, size=12).pack()
            HudButton(b, _t("▶ ДАЛЬШЕ  ENTER"), self._read, color=GREEN, height=42, width=220).pack(pady=px(10))
            self.app_focus()
            return
        self.qi = self.right = 0
        self._ask()

    # -- вопросы -------------------------------------------------------------------
    def _ask(self) -> None:
        self.phase = "quiz"
        self._head()
        quiz = self.task["quiz"]
        if self.qi >= len(quiz):
            self.done({"words": self.task["words"], "secs": self.secs, "right": self.right, "total": len(quiz),
                       "pace": self.pace})
            return
        q = quiz[self.qi]
        b = self._card(_t("Вопрос {0} из {1}").format(self.qi + 1, len(quiz)))
        L(b, _t(q["q"]), fg=AMBER, size=12, bold=True).pack(anchor="w", pady=(px(4), px(6)))
        if q["text"]:
            L(b, q["text"], fg=TEXT, size=14, wraplength=px(690), justify="left").pack(anchor="w", pady=(0, px(10)))
        self.choices = [Choice(b, i + 1, _t(o) if q["tr"] else o, lambda i=i: self._answer(i), wrap=600)
                        for i, o in enumerate(q["options"])]
        for c in self.choices:
            c.pack(fill=tk.X, pady=px(3))
        self.app_focus()

    def _answer(self, i: int) -> None:
        q = self.task["quiz"][self.qi]
        if self.phase != "quiz" or i >= len(q["options"]):
            return
        self.phase = "mark"
        self.right += i == q["answer"]
        for k, c in enumerate(self.choices):
            c.mark("ok" if k == q["answer"] else "bad" if k == i else "dim")
        self.qi += 1
        self._job = self.after(700 if i == q["answer"] else 1500, self._ask)

    def on_key(self, e) -> None:
        ks = e.keysym
        if self.phase == "quiz":
            if ks in "123456789":
                self._answer(int(ks) - 1)
                return
        elif self.phase == "pause" and ks in ENTER:
            self._read()
            return
        elif self.phase == "run":
            if ks in ENTER:
                self._read_done()
                return
            if self.pace and ks in ("Up", "Down"):
                self._tempo(10 if ks == "Up" else -10)
                return
        super().on_key(e)


# ---------------------------------------------------------------------------
class TrialDrill(Drill):
    """Короткие вопросы подряд: вспышка, пирамида, слово или нет, слово по смыслу, прыжки по строке."""

    def run(self) -> None:
        self.i = self.right = 0
        self.ladder = None
        if self.task["kind"] == "ladder":
            best = ((self.ctx.sstore.data["exercises"].get(self.code) or {}).get(VARIANT) or {}).get("best")
            scores = [lv["score"] for lv in self.task["levels"]]
            start = max(0, scores.index(best) - 2) if best in scores else 0
            self.ladder = core.Ladder(len(scores), start)
            self.used = [0] * len(scores)
            self.total = self.task["rounds"]
        else:
            self.total = len(self.task["items"])
        root = self.stage
        top = tk.Frame(root, bg=BG)
        top.pack(fill=tk.X)
        self.lbl = L(top, "", fg=MUTED, size=11, bold=True, bg=BG)
        self.lbl.pack(side=tk.LEFT)
        self.mark = L(top, "", fg=GREEN, size=11, bold=True, bg=BG)
        self.mark.pack(side=tk.RIGHT)
        self.opts = tk.Frame(root, bg=BG)
        self.opts.pack(side=tk.BOTTOM, pady=(px(8), 0))
        self.cv = tk.Canvas(root, bg=BG2, highlightthickness=0)
        self.cv.pack(fill=tk.BOTH, expand=True, pady=(px(6), 0))
        self.cv.bind("<Configure>", lambda _e: self._paint())
        self.shown = False
        self.t0 = time.perf_counter()
        self._next()

    def _next(self) -> None:
        self._job = None
        if self.i >= self.total:
            if self.ladder:
                self.done({"level": self.ladder.best})
            else:
                self.done({"right": self.right, "total": self.total, "secs": self.spent})
            return
        if self.ladder:
            lv = self.ladder.level
            items = self.task["levels"][lv]["items"]
            self.item = items[self.used[lv] % len(items)]
            self.used[lv] += 1
            self.size = self.task["levels"][lv]["size"]
        else:
            self.item = self.task["items"][self.i]
        self.i += 1
        self.lbl.configure(text=f"{self.i} / {self.total}")
        for w in self.opts.winfo_children():
            w.destroy()
        if self.ladder:                     # крестик → вспышка → маска → варианты
            self.state, self.can = "cross", False
            self._paint()
            self._job = self.after(700, self._flash)
        else:
            if self.i == 1:
                self.spent = 0.0
            self.state, self.can = "show", True
            self.t_item = time.perf_counter()
            self._paint()
            self._buttons()

    def _flash(self) -> None:
        self.state = "show"
        self._paint()
        self._job = self.after(self.task["levels"][self.ladder.level]["ms"], self._hide)

    def _hide(self) -> None:
        self._job = None
        self.state, self.can = "mask", True
        self._paint()
        self._buttons()

    def _buttons(self) -> None:
        own = self.item.get("options")
        if own:
            for k, o in enumerate(own):
                HudButton(self.opts, f"{k + 1}   {o}", lambda k=k: self._answer(k), height=42, font_size=13,
                          color=CYAN).grid(row=k // 2, column=k % 2, padx=px(5), pady=px(4), sticky="ew")
        else:
            for k, (arrow, o) in enumerate(zip("←→", self.task["options"])):
                HudButton(self.opts, f"{arrow}  {_t(o)}" if k == 0 else f"{_t(o)}  {arrow}", lambda k=k: self._answer(k),
                          height=44, width=240, font_size=12, color=(GREEN, AMBER)[k]).pack(side=tk.LEFT, padx=px(6))

    def _paint(self) -> None:
        c = self.cv
        c.delete("all")
        w, h = c.winfo_width(), c.winfo_height()
        if w < 50 or not hasattr(self, "item"):
            return
        cx, cy = w / 2, h / 2
        r = px(7)
        sides, show = self.task["layout"] == "sides", self.state == "show"
        if self.state == "cross" or (sides and self.ladder):
            c.create_line(cx - r, cy, cx + r, cy, fill=RED, width=2)
            c.create_line(cx, cy - r, cx, cy + r, fill=RED, width=2)
        if self.state == "cross":
            return
        if sides:
            f = theme.font(20, True, mono=True)
            if self.ladder:
                half = min(self.size * tkfont.Font(font=f).measure("0") / 2, w / 2 - px(10))
            else:
                half = w / 2 - px(40)
            left, right = (self.item["left"], self.item["right"]) if show else ("##", "##")
            fill = TEXT if show else FAINT
            c.create_text(cx - half, cy, text=left, anchor="w", fill=fill, font=f)
            c.create_text(cx + half, cy, text=right, anchor="e", fill=fill, font=f)
        elif show:
            size = 20 if self.code == "E-GAP" else 28
            c.create_text(cx, cy, text=self.item["text"], fill=TEXT, font=theme.font(size, True), width=w - px(60),
                          justify="center")
        else:
            c.create_text(cx, cy, text="#" * len(self.item["text"]), fill=FAINT, font=theme.font(28, True))

    def _answer(self, k: int) -> None:
        n = len(self.item.get("options") or self.task["options"])
        if not self.can or k >= n:
            return
        self.can = False
        ok = k == self.item["answer"]
        self.right += ok
        if self.ladder:
            self.ladder.answer(ok)
        else:
            self.spent += time.perf_counter() - self.t_item       # показ верного ответа во время не входит
        good = self.item["options"][self.item["answer"]] if self.item.get("options") else _t(self.task["options"][self.item["answer"]])
        self.mark.configure(text="✓" if ok else "✕ " + _t("верно: {0}").format(good), fg=GREEN if ok else RED)
        self._job = self.after(150 if ok else 900, self._next)

    def run_key(self, e) -> None:
        ks = e.keysym
        if ks in ("Left", "Right") and not self.item.get("options"):
            self._answer(0 if ks == "Left" else 1)
        elif len(ks) == 1 and ks in "1234":
            self._answer(int(ks) - 1)


# ---------------------------------------------------------------------------
class FindDrill(Drill):
    """Поиск слов: слово показано сверху, найти его в отрывке книги."""

    def run(self) -> None:
        root = self.stage
        self.k = self.errors = 0
        top = tk.Frame(root, bg=BG)
        top.pack(fill=tk.X)
        L(top, _t("НАЙДИ"), fg=MUTED, size=11, bold=True, bg=BG).pack(side=tk.LEFT)
        self.goal = L(top, "", fg=AMBER, size=22, bold=True, bg=BG)
        self.goal.pack(side=tk.LEFT, padx=px(14))
        self.lbl = L(top, "", fg=CYAN, size=12, bold=True, mono=True, bg=BG)
        self.lbl.pack(side=tk.RIGHT)
        self.text = tk.Text(root, bg=BG2, fg=TEXT, wrap="word", relief="flat", highlightthickness=0, bd=0,
                            cursor="hand2", takefocus=0, spacing2=px(6), padx=px(20), pady=px(14), font=theme.font(15))
        self.text.pack(fill=tk.BOTH, expand=True, pady=(px(6), 0))
        self.text.tag_configure("ok", foreground=GREEN, background=blend(GREEN, BG, 0.8))
        self.text.tag_configure("bad", foreground=RED)
        for i, tok in enumerate(self.task["tokens"]):
            self.text.insert(tk.END, tok, (f"w{i}",))
            self.text.insert(tk.END, " ")
        self.text.configure(state=tk.DISABLED)
        self.text.bind("<Button-1>", self._click)
        self.t0 = time.perf_counter()
        self._goal()
        self._tick()

    def _goal(self) -> None:
        self.goal.configure(text=self.task["targets"][self.k])

    def _tick(self) -> None:
        el = time.perf_counter() - self.t0 + self.errors * 2
        self.lbl.configure(text=f"{self.k} / {len(self.task['targets'])}   {el:5.1f}")
        self._job = self.after(100, self._tick)

    def _click(self, e) -> str:
        tag = next((x for x in self.text.tag_names(f"@{e.x},{e.y}") if x[0] == "w" and x[1:].isdigit()), None)
        if tag is not None and self.phase == "run":
            self.pick(int(tag[1:]))
        return "break"

    def pick(self, i: int) -> None:
        a, b = self.text.tag_ranges(f"w{i}")
        if self.task["cores"][i] != self.task["targets"][self.k]:
            self.errors += 1
            self.text.tag_add("bad", a, b)
            self.after(300, lambda: self.text.winfo_exists() and self.text.tag_remove("bad", "1.0", tk.END))
            return
        self.text.tag_add("ok", a, b)
        self.k += 1
        if self.k == len(self.task["targets"]):
            self.done({"found": self.k, "errors": self.errors, "secs": time.perf_counter() - self.t0})
        else:
            self._goal()


VIEWS = {"read": ReadDrill, "ladder": TrialDrill, "trial": TrialDrill, "find": FindDrill}


def make_view(master, ctx, on_exit, code: str) -> Drill:
    return VIEWS[core.KIND[code]](master, ctx, on_exit, code)
