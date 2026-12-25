"""Общий каркас тренажёров и таблицы Шульте и Горбова. Остальные тренажёры — drills.py."""
from __future__ import annotations

import random
import time
import tkinter as tk

from stamina import theme
from stamina.theme import (AMBER, BG, BG2, CYAN, FAINT, GREEN, LINE, LINE_HI, MUTED, PANEL, RED,
                           TEXT, blend, px)
from stamina.i18n import t as _t

from . import drill_core
from .ui import HudButton, HudPanel, L

CATALOG = [("R-HYP", "Гипердрайв", "Чтение по слову (RSVP), красная буква", True),
           *((d[0], d[4], d[5], True) for d in drill_core.DRILLS)]

RU_ABC = "АБВГДЕЖЗИКЛМНОПРСТУФХЦЧШЩЭЮЯ"
EN_ABC = "ABCDEFGHIJKLMNOPQRSTUVWXYZ"
UK_ABC = "АБВГҐДЕЄЖЗИІЇЙКЛМНОПРСТУФХЦЧШЩЮЯ"
DE_ABC = "ABCDEFGHIJKLMNOPQRSTUVWXYZÄÖÜ"
ALPHABETS = {"ru": RU_ABC, "uk": UK_ABC, "en": EN_ABC, "de": DE_ABC}


def reading_lang(ctx, default: str = "ru") -> str:
    """Язык текущей книги (ru/uk/en/de), иначе — язык интерфейса."""
    try:
        tid = ctx.lib.index.get("active_reading")
        lang = (ctx.lib.meta(tid) or {}).get("lang") if tid else None
    except Exception:  # noqa: BLE001
        lang = None
    if lang not in ALPHABETS:
        from stamina import i18n
        lang = i18n.language() if i18n.language() in ALPHABETS else default
    return lang


def fmt_s(sec: float) -> str:
    m, s = divmod(sec, 60)
    return f"{int(m):02d}:{s:04.1f}"


def schulte_norm(n: int) -> tuple[float, float, float]:
    """Пороги ★★★/★★/★ в секундах для N×N (база 5×5: 35/50/70)."""
    k = (n * n) / 25
    return 35 * k, 50 * k, 70 * k


def stars_for(value: float, thresholds: tuple[float, float, float], lower_is_better=True) -> int:
    a, b, c = thresholds
    if lower_is_better:
        return 3 if value <= a else 2 if value <= b else 1 if value <= c else 0
    return 3 if value >= a else 2 if value >= b else 1 if value >= c else 0


def gorbov_sequence(n: int) -> list[tuple[str, int]]:
    """Порядок для таблицы Горбова: чёрное 1, красное max, чёрное 2, красное max-1…"""
    cells = n * n
    black = (cells + 1) // 2
    red = cells - black
    seq = []
    for i in range(black):
        seq.append(("b", i + 1))
        if i < red:
            seq.append(("r", red - i))
    return seq


class ExerciseBase(tk.Frame):
    code = ""
    title = ""

    def __init__(self, master, ctx, on_exit) -> None:
        super().__init__(master, bg=BG)
        self.ctx = ctx
        self.on_exit = on_exit
        self._job = None
        strip = self.strip = tk.Frame(self, bg=BG)
        strip.pack(fill=tk.X, padx=px(14), pady=(px(4), px(8)))
        tk.Frame(strip, bg=AMBER, width=px(5)).pack(side=tk.LEFT, fill=tk.Y, padx=(0, px(10)))
        box = tk.Frame(strip, bg=BG)
        box.pack(side=tk.LEFT)
        self.h1 = L(box, "", fg=TEXT, size=14, bold=True, bg=BG)
        self.h1.pack(anchor="w")
        self.h2 = L(box, "", fg=MUTED, size=8, bg=BG)
        self.h2.pack(anchor="w")
        HudButton(strip, _t("← ТРЕНАЖЁРЫ  ESC"), self.exit, height=30, font_size=9).pack(side=tk.RIGHT)
        self.body = tk.Frame(self, bg=BG)
        self.body.pack(fill=tk.BOTH, expand=True, padx=px(14), pady=(0, px(10)))

    def exit(self) -> None:
        self.stop()
        self.on_exit()

    def stop(self) -> None:
        if self._job is not None:
            try:
                self.after_cancel(self._job)
            except tk.TclError:
                pass
            self._job = None

    def on_key(self, e) -> None:
        if e.keysym == "Escape":
            self.exit()

    def result_banner(self, parent, text: str, color=None) -> None:
        color = GREEN if color is None else color  # токен скина — в момент вызова, не при импорте
        L(parent, text, fg=color, size=12, bold=True).pack(pady=px(6))


# ---------------------------------------------------------------------------
class SchulteEx(ExerciseBase):
    """Таблица Шульте (классика) и Горбова (gorbov=True)."""

    def __init__(self, master, ctx, on_exit, gorbov: bool = False) -> None:
        super().__init__(master, ctx, on_exit)
        self.gorbov = gorbov
        self.code = "E-GRB" if gorbov else "E-SHL"
        st = ctx.sstore.settings
        self.n = int(st.get("grb_n" if gorbov else "shl_n", 5))
        self.symbols = st.get("shl_sym", "num")
        self.fade = True
        self.body.grid_columnconfigure(1, weight=1)
        self.body.grid_rowconfigure(0, weight=1)
        left = tk.Frame(self.body, bg=BG, width=px(250))
        left.grid(row=0, column=0, sticky="ns")
        left.grid_propagate(False)
        tp = HudPanel(left, _t("НАЙДИ"), accent=AMBER)
        tp.pack(fill=tk.X)
        tp.configure(height=px(190))
        tp.pack_propagate(False)
        self.lbl_target = L(tp.body, "", fg=AMBER, size=40, bold=True, mono=True)
        self.lbl_target.pack()
        self.lbl_next = L(tp.body, "", fg=MUTED, size=8, bold=True)
        self.lbl_next.pack()
        self.lbl_found = L(tp.body, "", fg=AMBER, size=9, bold=True, mono=True)
        self.lbl_found.pack(pady=(px(8), 0))
        mp = HudPanel(left, _t("РЕЖИМ"))
        mp.pack(fill=tk.BOTH, expand=True, pady=(px(10), 0))
        L(mp.body, _t("РАЗМЕР"), fg=MUTED, size=8, bold=True).pack(anchor="w")
        r = tk.Frame(mp.body, bg=PANEL)
        r.pack(anchor="w", pady=px(3))
        self.size_btns = {}
        for n in ((5, 7) if gorbov else (3, 4, 5, 6, 7)):
            b = HudButton(r, f"{n}×{n}", lambda n=n: self.set_size(n), height=26, font_size=8, width=42)
            b.pack(side=tk.LEFT, padx=1)
            self.size_btns[n] = b
        if not gorbov:
            L(mp.body, _t("СИМВОЛЫ"), fg=MUTED, size=8, bold=True).pack(anchor="w", pady=(px(8), 0))
            r = tk.Frame(mp.body, bg=PANEL)
            r.pack(anchor="w", pady=px(3))
            self.sym_btns = {}
            for key, cap in (("num", "1–N"), ("ru", _t("А–Я")), ("uk", _t("А–Ї")), ("en", "A–Z"), ("de", "A–Ü")):
                b = HudButton(r, cap, lambda k=key: self.set_symbols(k), height=26, font_size=8, width=46)
                b.pack(side=tk.LEFT, padx=1)
                self.sym_btns[key] = b
        how = next(d[7] for d in drill_core.DRILLS if d[0] == self.code)
        L(mp.body, _t(how), fg=MUTED, size=9, justify="left", wraplength=px(215)).pack(anchor="w", pady=(px(10), 0))
        self.board = tk.Canvas(self.body, bg=BG2, highlightthickness=0, bd=0)
        self.board.grid(row=0, column=1, sticky="nsew", padx=px(12))
        self.board.bind("<Configure>", lambda _e: self.draw())
        self.board.bind("<Button-1>", self.click)
        right = tk.Frame(self.body, bg=BG, width=px(250))
        right.grid(row=0, column=2, sticky="ns")
        right.grid_propagate(False)
        tm = HudPanel(right, _t("ТАЙМЕР"))
        tm.pack(fill=tk.X)
        tm.configure(height=px(130))
        tm.pack_propagate(False)
        self.lbl_timer = L(tm.body, "00:00.0", fg=CYAN, size=28, bold=True, mono=True)
        self.lbl_timer.pack()
        self.lbl_rec = L(tm.body, "", fg=GREEN, size=8, bold=True)
        self.lbl_rec.pack()
        te = HudPanel(right, _t("ТЕЛЕМЕТРИЯ"), accent=LINE_HI)
        te.pack(fill=tk.BOTH, expand=True, pady=(px(10), 0))
        self.lbl_tele = L(te.body, "", fg=TEXT, size=10, mono=True, justify="left", anchor="nw")
        self.lbl_tele.pack(fill=tk.BOTH, expand=True)
        acts = tk.Frame(right, bg=BG)
        acts.pack(fill=tk.X, pady=(px(8), 0))
        HudButton(acts, _t("⟲ ЗАНОВО  R"), self.new_game, color=AMBER, height=36).pack(fill=tk.X)
        self.new_game()

    # -- игра ---------------------------------------------------------------
    def set_size(self, n: int) -> None:
        self.n = n
        self.ctx.sstore.settings["grb_n" if self.gorbov else "shl_n"] = n
        self.ctx.sstore.save()
        self.new_game()

    def set_symbols(self, key: str) -> None:
        self.symbols = key
        self.ctx.sstore.settings["shl_sym"] = key
        self.ctx.sstore.save()
        self.new_game()

    def _labels(self) -> list[tuple[str, str]]:
        """(подпись, цвет) в порядке поиска."""
        cells = self.n * self.n
        if self.gorbov:
            return [(str(v), RED if c == "r" else TEXT) for c, v in gorbov_sequence(self.n)]
        if self.symbols == "num":
            return [(str(i + 1), TEXT) for i in range(cells)]
        abc = ALPHABETS.get(self.symbols, EN_ABC)
        if cells > len(abc):
            return [(str(i + 1), TEXT) for i in range(cells)]
        return [(abc[i], TEXT) for i in range(cells)]

    def new_game(self) -> None:
        self.stop()
        self.order = self._labels()
        self.cells = list(range(len(self.order)))
        random.shuffle(self.cells)        # cells[pos] = номер в порядке поиска
        self.found = 0
        self.errors = 0
        self.t0 = None
        self.done = False
        self.flash = None
        variant = f"{self.n}x{self.n}" + ("" if self.gorbov or self.symbols == "num" else f"-{self.symbols}")
        self.variant = variant
        best = (self.ctx.sstore.data["exercises"].get(self.code, {}).get(variant) or {}).get("best")
        self.lbl_rec.configure(text=_t("РЕКОРД {0}×{1}: {2}").format(self.n, self.n, fmt_s(best)) if best else _t("РЕКОРДА ЕЩЁ НЕТ"))
        self.h1.configure(text=_t("ТРЕНАЖЁР {0} · {1} {2}×{3}").format(self.code, _t("ТАБЛИЦА ГОРБОВА") if self.gorbov else _t("ТАБЛИЦА ШУЛЬТЕ"), self.n, self.n))
        self.h2.configure(text=_t("← тренажёры обзора · таймер стартует с первого щелчка · взгляд — в центр"))
        for n, b in self.size_btns.items():
            b.set_active(n == self.n)
        if not self.gorbov:
            for k, b in self.sym_btns.items():
                b.set_active(k == self.symbols)
        self._update()
        self.draw()

    def _geom(self):
        c = self.board
        w, h = c.winfo_width(), c.winfo_height()
        size = min(w, h) - px(30)
        cell = size / self.n
        x0, y0 = (w - size) / 2, (h - size) / 2
        return x0, y0, cell

    def draw(self) -> None:
        c = self.board
        c.delete("all")
        if c.winfo_width() < 50:
            return
        x0, y0, cell = self._geom()
        fs = max(10, int(cell / theme.S * 0.36))
        for pos, k in enumerate(self.cells):
            r, col = divmod(pos, self.n)
            x, y = x0 + col * cell, y0 + r * cell
            label, color = self.order[k]
            done = k < self.found
            bg = PANEL
            if self.flash and self.flash[0] == pos:
                bg = blend(self.flash[1], BG, 0.6)
            outline = LINE if done else LINE_HI
            c.create_rectangle(x + 2, y + 2, x + cell - 2, y + cell - 2, fill=bg, outline=outline)
            fg = FAINT if (done and self.fade) else color
            c.create_text(x + cell / 2, y + cell / 2, text=label, fill=fg, font=theme.font(fs, True, mono=True))
        cx, cy = x0 + cell * self.n / 2, y0 + cell * self.n / 2
        rr = px(5)
        c.create_oval(cx - rr, cy - rr, cx + rr, cy + rr, fill=RED, outline=blend(RED, BG, 0.3))

    def click(self, e) -> None:
        if self.done:
            return
        x0, y0, cell = self._geom()
        col, row = int((e.x - x0) // cell), int((e.y - y0) // cell)
        if not (0 <= col < self.n and 0 <= row < self.n):
            return
        pos = row * self.n + col
        if self.t0 is None:
            self.t0 = time.perf_counter()
            self._tick()
        if self.cells[pos] == self.found:
            self.found += 1
            self.flash = (pos, GREEN)
            if self.found >= len(self.order):
                self.finish()
        elif self.cells[pos] > self.found or self.cells[pos] < self.found:
            if self.cells[pos] >= self.found:
                self.errors += 1
                self.flash = (pos, RED)
        self._update()
        self.draw()

    def elapsed(self) -> float:
        if self.t0 is None:
            return 0.0
        end = self.t_end if self.done else time.perf_counter()
        return end - self.t0 + self.errors * 2

    def _tick(self) -> None:
        self._job = None
        if self.done or self.t0 is None:
            return
        self.lbl_timer.configure(text=fmt_s(self.elapsed()))
        self._job = self.after(100, self._tick)

    def _update(self) -> None:
        total = len(self.order)
        if self.found < total:
            label, color = self.order[self.found]
            self.lbl_target.configure(text=label, fg=RED if color == RED else AMBER)
            nxt = self.order[self.found + 1][0] if self.found + 1 < total else "—"
            self.lbl_next.configure(text=_t("СЛЕДУЮЩЕЕ: {0}").format(nxt))
        else:
            self.lbl_target.configure(text="✓", fg=GREEN)
            self.lbl_next.configure(text=_t("ТАБЛИЦА ПРОЙДЕНА"))
        self.lbl_found.configure(text=_t("НАЙДЕНО {0} / {1}").format(self.found, total))
        el = self.elapsed()
        tempo = el / self.found if self.found else 0
        a, b, c = schulte_norm(self.n) if not self.gorbov else tuple(v * 1.7 for v in schulte_norm(self.n))
        self.lbl_tele.configure(text=_t("ОШИБКИ        {0}\nТЕМП, С/ЗНАК  {1:4.2f}\nНОРМА ★★★   ≤ {2:.0f} С\nНОРМА ★★    ≤ {3:.0f} С\nНОРМА ★     ≤ {4:.0f} С").format(self.errors, tempo, a, b, c))

    def finish(self) -> None:
        self.done = True
        self.t_end = time.perf_counter()
        self.stop()
        el = round(self.elapsed(), 1)
        self.lbl_timer.configure(text=fmt_s(el))
        norm = schulte_norm(self.n) if not self.gorbov else tuple(v * 1.7 for v in schulte_norm(self.n))
        stars = stars_for(el, norm)
        xp, record = self.ctx.sstore.add_exercise(self.code, self.variant, el, stars,
                                                  extra={"errors": self.errors})
        self.ctx.changed()
        self.lbl_rec.configure(text=(_t("★ НОВЫЙ РЕКОРД! ") if record else "") + f"{'★' * stars}{'☆' * (3 - stars)}"
                               f"  +{xp} XP", fg=AMBER)

    def on_key(self, e) -> None:
        if e.keysym in ("r", "R", "Cyrillic_ka", "Cyrillic_KA"):
            self.new_game()
        else:
            super().on_key(e)


def best_text(code: str, rec: dict | None) -> str:
    """Лучший результат понятными словами: «212 сл/мин», «3 слова за 300 мс»…"""
    if not rec:
        return _t("не начат")
    variant, r = rec
    b = r.get("best")
    if b is None:
        return "—"
    if code in ("E-SHL", "E-GRB"):
        return _t("{0} · {1:.1f} с").format(variant.split('-')[0].replace('x', '×'), b)
    if code == "E-TAC":
        n = max(1, -(-int(b) // 1000))
        return _t("{0} сл · {1} мс").format(n, n * 1000 - int(b))
    unit = {"E-PYR": _t("{0} знаков"), "E-SKM": "{0}%", "E-FND": _t("{0} с на слово"),
            "E-LEX": _t("{0} в минуту"), "E-GAP": _t("{0} в минуту"), "E-EYE": _t("{0} в минуту")}
    return unit.get(code, _t("{0} сл/мин")).format(f"{b:g}")
