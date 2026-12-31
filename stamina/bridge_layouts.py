"""Компоновки мостика: у каждого мира свой порядок вещей на рабочем месте.

Приборы одни и те же (скорость, точность, ритм, табло), их показания одинаковы во всех
скинах; меняется, где они стоят и сколько места отдано тексту:

- console — Звездолёт: приборы по бокам клавиатуры;
- left    — Батискаф: приборная колонка слева во всю высоту;
- bench   — Мастерская: два манометра по сторонам строки, клавиатура-машинка шире;
- page    — Скрипторий: большой лист, записи узкой колонкой на полях справа;
- line    — Неон-Сити: показания одной строкой над текстом, клавиатура во всю ширину;
- calm    — Сад дзен: большой текст, показания тихой строкой под клавиатурой;
- desk    — Старая Англия: колонка «Сводки» справа, как в газете.
"""
from __future__ import annotations

import tkinter as tk

from stamina import skinkit, theme
from stamina.hud import HudKeyboard, HudPanel, Readouts, RingGauge, SegmentBar, SpeedGauge, _LazyDraw, _measure_px, fit_text
from stamina.i18n import t
from stamina.theme import blend, px

GAP = 5


class StatLine(_LazyDraw, tk.Canvas):
    """Все показания мостика в одну строку. Поля те же, что у отдельных приборов."""

    def __init__(self, master, quiet: bool) -> None:
        super().__init__(master, bg=theme.BG, highlightthickness=0, bd=0, height=px(30 if quiet else 46))
        self.quiet = quiet
        self.cells: dict[str, tuple[str, str, str]] = {}
        self.bind("<Configure>", lambda _e: self._request_draw())

    def put(self, key: str, title: str, value: str, color: str) -> None:
        if self.cells.get(key) != (title, value, color):
            self.cells[key] = (title, value, color)
            self._request_draw()

    def _draw(self) -> None:
        self.delete("all")
        w, h = self.winfo_width(), self.winfo_height()
        if w < 60 or not self.cells:
            return
        n = len(self.cells)
        cw = w / n
        for i, (title, value, color) in enumerate(self.cells.values()):
            x = i * cw
            if self.quiet:              # «скорость 180» одной фразой, без рамок
                f, fv = theme.font(9), theme.font(10, True)
                text = fit_text(f, title.capitalize(), int(cw - _measure_px(fv, value) - px(14)))
                x0 = x + (cw - _measure_px(f, text) - _measure_px(fv, value) - px(6)) / 2
                a = self.create_text(x0, h / 2, text=text, anchor="w", fill=theme.MUTED, font=f)
                self.create_text(self.bbox(a)[2] + px(6), h / 2, text=value, anchor="w", fill=theme.TEXT, font=fv)
                continue
            if i:
                self.create_line(x, px(8), x, h - px(8), fill=blend(theme.BG, theme.LINE, 0.5))
            f = theme.font(8, True)
            self.create_text(x + px(10), px(10), text=fit_text(f, title, int(cw - px(14))), anchor="w",
                             fill=theme.MUTED, font=f)
            fv = theme.font(16 if i < 2 else 13, True, mono=True)
            self.create_text(x + px(10), h - px(15), text=fit_text(fv, value, int(cw - px(14))), anchor="w",
                             fill=color, font=fv)


class _Speed:
    """Прибор скорости, пишущий в общую строку (контракт SpeedGauge)."""

    def __init__(self, line: StatLine) -> None:
        self.line = line

    def set(self, value: float, *, goal: float | None = None, sub: str = "") -> None:
        text = f"{value:.0f}" + (f" / {goal}" if goal else "")
        ok = goal is not None and value >= goal
        self.line.put("speed", t("СКОРОСТЬ"), text, theme.GREEN if ok else theme.CYAN)

    def animate(self) -> bool:
        return False


class _Accuracy:
    def __init__(self, line: StatLine) -> None:
        self.line = line

    def set(self, value: float | None, sub: str = "") -> None:
        col = theme.MUTED if value is None else theme.GREEN if value >= 96 else theme.AMBER if value >= 90 else theme.RED
        self.line.put("acc", t("ТОЧНОСТЬ"), "—" if value is None else f"{value:.1f}%", col)


class _Rhythm:
    def __init__(self, line: StatLine) -> None:
        self.line = line

    def set(self, value: float | None, text: str) -> None:
        self.line.put("rhythm", t("РИТМ"), text, theme.TEXT)


class _Rows:
    def __init__(self, line: StatLine) -> None:
        self.line = line

    def set(self, rows) -> None:
        for i, (title, value, color) in enumerate(rows):
            self.line.put(f"row{i}", title, value, color)


def _grid(br, cols: dict[int, tuple[int, int]], rows: dict[int, int], text_min: int = 146) -> None:
    for c, (weight, minsize) in cols.items():
        br.grid_columnconfigure(c, weight=weight, minsize=px(minsize))
    for r, weight in rows.items():
        # строка набора не ниже своих подписей, даже когда высоту просит клавиатура
        br.grid_rowconfigure(r, weight=weight, minsize=px(text_min) if r in (1, 2) and weight else 0)


def _instruments(br, speed_box, acc_box) -> None:
    """Четыре прибора в двух панелях. Табло снизу и первым: ему место гарантировано."""
    br.rhythm = SegmentBar(speed_box, t("РИТМ ПЕЧАТИ"), color="auto")
    br.rhythm.pack(side=tk.BOTTOM, fill=tk.X, pady=(px(4), 0))
    br.speed = SpeedGauge(speed_box)
    br.speed.pack(fill=tk.BOTH, expand=True)
    br.readouts = Readouts(acc_box, rows=4)
    br.readouts.pack(side=tk.BOTTOM, fill=tk.X)
    br.ring = RingGauge(acc_box)
    br.ring.pack(fill=tk.BOTH, expand=True)
    for g in (br.speed, br.ring):       # просят немного — растягиваются сами
        g.configure(height=px(62))


def build(br) -> None:
    """Расставить строку задания, текст, приборы и клавиатуру. Создаёт ``br.center`` и приборы."""
    kind = skinkit.get("bridge")
    e, m = px(10), px(GAP)
    engine, fingers, telemetry = t("ДВИГАТЕЛЬ"), t("НАВИГАЦИЯ ПАЛЬЦЕВ"), t("ТЕЛЕМЕТРИЯ")
    br.center = center = HudPanel(br, fingers, accent=theme.AMBER)
    br.keyboard = HudKeyboard(center.body)
    br.keyboard.configure(height=px(130))      # минимум; свободное место она забирает сама
    br.side, br.side_cols = [], {}             # что прячет кнопка «◧ ПАНЕЛЬ»: виджеты и ширина их колонок

    def head(cols: int) -> None:
        br.strip.grid(row=0, column=0, columnspan=cols, sticky="ew", padx=e, pady=(px(6), 0))

    if kind in ("line", "calm"):
        quiet = kind == "calm"
        br.statline = line = StatLine(br, quiet)
        br.speed, br.ring, br.rhythm, br.readouts = _Speed(line), _Accuracy(line), _Rhythm(line), _Rows(line)
        _grid(br, {0: (1, 0)}, {2: 1, 4: 4})
        head(1)
        line.grid(row=5 if quiet else 1, column=0, sticky="ew", padx=e, pady=(0, px(6)) if quiet else (px(4), 0))
        br.viewport.grid(row=2, column=0, sticky="nsew", padx=e, pady=px(6))
        br.uplink.grid(row=3, column=0, sticky="ew", padx=e, pady=(0, px(6)))
        center.grid(row=4, column=0, sticky="nsew", padx=px(60) if quiet else e, pady=(0, px(6)))
        br.panels = [center]
        return

    left, right = HudPanel(br, engine), HudPanel(br, telemetry)
    br.panels = [left, center, right]
    if kind in ("left", "page", "desk"):
        side, main = (0, 1) if kind == "left" else (1, 0)
        tall = kind == "page"
        _grid(br, {side: (0, 180 if tall else 214), main: (1, 0)}, {1: 1 if tall else 0, 3: 2 if tall else 1}, 176)
        head(2)
        br.viewport.grid(row=1, column=main, sticky="nsew", padx=(m, e) if side == 0 else (e, m), pady=px(6))
        br.uplink.grid(row=2, column=main, sticky="ew", padx=(m, e) if side == 0 else (e, m), pady=(0, px(6)))
        center.grid(row=3, column=main, sticky="nsew", padx=(m, e) if side == 0 else (e, m), pady=(0, px(8)))
        rail = tk.Frame(br, bg=theme.BG)
        rail.grid(row=1, column=side, rowspan=3, sticky="nsew", padx=(e, m) if side == 0 else (m, e), pady=(px(6), px(8)))
        rail.lower()
        rail.grid_columnconfigure(0, weight=1)
        rail.grid_rowconfigure((0, 1), weight=1, uniform="gauge")
        left.grid(in_=rail, row=0, column=0, sticky="nsew", pady=(0, m))
        right.grid(in_=rail, row=1, column=0, sticky="nsew", pady=(m, 0))
        br.side, br.side_cols = [rail], {side: 180 if tall else 214}
        _instruments(br, left.body, right.body)
        return
    if kind == "bench":
        _grid(br, {0: (0, 190), 1: (1, 0), 2: (0, 190)}, {1: 1, 3: 4}, 164)
        head(3)
        left.grid(row=1, column=0, sticky="nsew", padx=(e, m), pady=px(6))
        br.viewport.grid(row=1, column=1, sticky="nsew", padx=m, pady=px(6))
        dial = HudPanel(br, telemetry)
        dial.grid(row=1, column=2, sticky="nsew", padx=(m, e), pady=px(6))
        br.uplink.grid(row=2, column=0, columnspan=3, sticky="ew", padx=e, pady=(0, px(6)))
        center.grid(row=3, column=0, columnspan=2, sticky="nsew", padx=(e, m), pady=(0, px(8)))
        right.title = t("ЗАПИСИ МАСТЕРА")
        right.grid(row=3, column=2, sticky="nsew", padx=(m, e), pady=(0, px(8)))
        br.speed = SpeedGauge(left.body)
        br.speed.pack(fill=tk.BOTH, expand=True)
        br.ring = RingGauge(dial.body)
        br.ring.pack(fill=tk.BOTH, expand=True)
        for g in (br.speed, br.ring):
            g.configure(width=px(160), height=px(110))
        br.rhythm = SegmentBar(right.body, t("РИТМ ПЕЧАТИ"), color="auto")
        br.rhythm.pack(side=tk.BOTTOM, fill=tk.X, pady=(px(4), 0))
        br.readouts = Readouts(right.body, rows=4)
        br.readouts.pack(fill=tk.BOTH, expand=True)
        br.panels.append(dial)
        br.side, br.side_cols = [left, dial, right], {0: 190, 2: 190}
        return
    _grid(br, {0: (0, 220), 1: (1, 0), 2: (0, 220)}, {3: 1})
    head(3)
    br.viewport.grid(row=1, column=0, columnspan=3, sticky="ew", padx=e, pady=px(6))
    br.uplink.grid(row=2, column=0, columnspan=3, sticky="ew", padx=e, pady=(0, px(6)))
    left.grid(row=3, column=0, sticky="nsew", padx=(e, m), pady=(0, px(8)))
    center.grid(row=3, column=1, sticky="nsew", padx=m, pady=(0, px(8)))
    right.grid(row=3, column=2, sticky="nsew", padx=(m, e), pady=(0, px(8)))
    br.side, br.side_cols = [left, right], {0: 220, 2: 220}
    _instruments(br, left.body, right.body)


def show_side(br, on: bool) -> None:
    """Показать или спрятать приборы по бокам: текст и клавиатура занимают их место."""
    stacked = getattr(br, "_alt_stacked", False)      # узкое окно: колонка одна, ширину не держим
    for w in br.side:
        w.grid() if on else w.grid_remove()
    for col, width in br.side_cols.items():
        if not stacked:
            br.grid_columnconfigure(col, minsize=px(width) if on else 0)
