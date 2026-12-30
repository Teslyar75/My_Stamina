"""HUD-виджеты пульта: кнопки, панели, приборы, иллюминатор, клавиатура.

Всё нарисовано на обычном ``tkinter.Canvas`` — без сторонних библиотек,
поэтому работает быстро даже на слабом ноутбуке.
"""

from __future__ import annotations

from stamina.i18n import t as _t

import math
import random
import time
import tkinter as tk
import tkinter.font as tkfont
from typing import Callable

from stamina import layouts, skinkit, theme
from stamina.theme import (
    AMBER, AMBER_DIM, BG, BG2, CYAN, CYAN_DEEP, CYAN_DIM, FAINT, GREEN, LINE,
    LINE_HI, MUTED, PANEL, RED, RED_DIM, TEXT, blend, chamfer, px,
)


def _bg_of(widget: tk.Misc) -> str:
    try:
        return widget.cget("bg")
    except tk.TclError:
        return BG


# ---------------------------------------------------------------------------
# Кнопка
# ---------------------------------------------------------------------------

_FIT_CACHE: dict[tuple, str] = {}
_MEASURE_CACHE: dict[tuple, int] = {}
# tkfont.Font(...) creates a new named Tcl font on every call (~1-2 ms each, 500+
# times at startup); one Font object per spec is reused instead.
_FONT_OBJS: dict[str, "tkfont.Font"] = {}


def _font_obj(font_spec):
    key = str(font_spec)
    f = _FONT_OBJS.get(key)
    if f is None:
        f = tkfont.Font(font=font_spec)
        if len(_FONT_OBJS) > 200:
            _FONT_OBJS.clear()
        _FONT_OBJS[key] = f
    return f


def _measure_px(font_spec, text: str) -> int:
    """Ширина текста в пикселях, с кешем: measure() — вызов Tcl, а кнопок на борту сотни."""
    key = (str(font_spec), text)
    cached = _MEASURE_CACHE.get(key)
    if cached is not None:
        return cached
    try:
        value = _font_obj(font_spec).measure(text)
    except (tk.TclError, RuntimeError):
        _FONT_OBJS.clear()      # font of a destroyed root: rebuild once
        try:
            value = _font_obj(font_spec).measure(text)
        except (tk.TclError, RuntimeError):
            return 0
    if len(_MEASURE_CACHE) > 1200:
        _MEASURE_CACHE.clear()
    _MEASURE_CACHE[key] = value
    return value



def fit_text(font_spec, text: str, max_px: int) -> str:
    """Обрезать текст с «…», чтобы он не вылезал за рамку кнопки или панели.

    Canvas не обрезает текст: если он шире рамки, он рисуется поверх соседей —
    отсюда «наезжающие» надписи в шапке.

    Результат запоминается: measure() — это вызов Tcl, а в шапке fit_text
    вызывается на каждую перерисовку кнопок, и без кеша это заметно тормозит.
    """
    key = (str(font_spec), text, int(max_px))
    cached = _FIT_CACHE.get(key)
    if cached is not None:
        return cached
    result = _fit_text_uncached(font_spec, text, max_px)
    if len(_FIT_CACHE) > 600:
        _FIT_CACHE.clear()
    _FIT_CACHE[key] = result
    return result


def _fit_text_uncached(font_spec, text: str, max_px: int) -> str:
    try:
        f = _font_obj(font_spec)
        f.measure("")
    except (tk.TclError, RuntimeError):
        _FONT_OBJS.clear()
        try:
            f = _font_obj(font_spec)
        except (tk.TclError, RuntimeError):
            return text
    if max_px <= 0:
        return ""
    try:
        if f.measure(text) <= max_px:
            return text
    except tk.TclError:
        return text
    ell = "…"
    out = text
    while out and f.measure(out + ell) > max_px:
        out = out[:-1]
    return (out.rstrip() + ell) if out else ""


class _LazyDraw:
    """Копить перерисовки: раскладка шлёт <Configure> пачками, рисовать — один раз.

    Каждая отрисовка канваса — это delete, полигоны и measure текста через Tcl.
    На каждое событие их делать нельзя: при входе через логин событий в разы
    больше, и окно замирает на секунды.
    """

    _draw_job = None

    def _request_draw(self) -> None:
        if self._draw_job is not None:
            return
        try:
            self._draw_job = self.after_idle(self._flush_draw)
        except tk.TclError:
            self._draw_job = None
            self._draw()

    def _flush_draw(self) -> None:
        self._draw_job = None
        # родителя могли уничтожить раньше (destroy() потомка Tk тогда не вызывает):
        # отложенная перерисовка мёртвого виджета — тихо пропустить
        try:
            if not self.winfo_exists():
                return
            self._draw()
        except tk.TclError:
            pass

    def destroy(self) -> None:
        if self._draw_job is not None:
            try:
                self.after_cancel(self._draw_job)
            except tk.TclError:
                pass
            self._draw_job = None
        super().destroy()


class HudButton(_LazyDraw, tk.Canvas):
    """Плоская неоновая кнопка со срезанными углами."""

    def __init__(self, master: tk.Misc, text: str, command: Callable[[], None] | None = None,
                 *, color: str | None = None, width: int | None = None, height: int = 34,
                 font_size: int = 10, bold: bool = True, active: bool = False) -> None:
        color = color or theme.CYAN   # не значение по умолчанию: оно «замерзает» на цвете первого скина
        self._font = theme.font(font_size, bold)
        self._base = (font_size, bold, width, height)
        self._text = text
        self.align = "center"       # "w" — подпись у левого края (меню столбцом)
        self._auto_width = width is None      # ширину задали мы — значит, и растим её сами
        w = px(width) if width else _measure_px(self._font, text) + px(30)
        super().__init__(master, width=w, height=px(height), bg=_bg_of(master),
                         highlightthickness=0, bd=0, cursor="hand2", takefocus=1)
        self.command = command
        self._focus = False
        self.color = color
        self._hover = False
        self._pressed = False
        self._active = active
        self._enabled = True
        self._draw_job = None
        self.bind("<Configure>", lambda _e: self._request_draw())
        self.bind("<Enter>", lambda _e: self._set_hover(True))
        self.bind("<Leave>", lambda _e: self._set_hover(False))
        self.bind("<ButtonPress-1>", self._on_press)
        self.bind("<ButtonRelease-1>", self._on_release)
        self.bind("<FocusIn>", lambda _e: self._set_focus(True))
        self.bind("<FocusOut>", lambda _e: self._set_focus(False))
        from stamina import keynav
        keynav.attach(self)

    def rescale(self, k: float) -> None:
        """Rescale button (focus mode)."""
        fs, bold, wraw, hraw = self._base
        self._font = theme.font(max(6, round(fs * k)), bold)
        w = px(round(wraw * k)) if wraw else _measure_px(self._font, self._text) + px(round(30 * k))
        if wraw:   # узкая кнопка-иконка не должна обрезать подпись (H2, </>) до пустой рамки
            w = max(w, _measure_px(self._font, self._text) + px(16))
        try:
            self.configure(width=w, height=px(round(hraw * k)))
        except tk.TclError:
            return
        self._last_draw = None
        self._request_draw()

    def _set_focus(self, value: bool) -> None:
        self._focus = value
        self._request_draw()

    def invoke(self) -> None:
        if self._enabled and self.command:
            self.command()

    def _set_hover(self, value: bool) -> None:
        self._hover = value
        if not value:
            self._pressed = False
        self._request_draw()

    def _on_press(self, _e) -> None:
        if self._enabled:
            self._pressed = True
            self._request_draw()

    def _on_release(self, e) -> None:
        was = self._pressed
        self._pressed = False
        self._request_draw()
        inside = 0 <= e.x <= self.winfo_width() and 0 <= e.y <= self.winfo_height()
        if was and inside and self._enabled and self.command:
            self.command()

    def set_text(self, text: str) -> None:
        self._text = text
        # Кнопка, которой ширину не задавали, обязана вырасти под новый текст:
        # иначе «НА БОРТУ: ДА» превращается в огрызок «ОРТ».
        if getattr(self, "_auto_width", False):
            try:
                self.configure(width=_measure_px(self._font, text) + px(30))
            except tk.TclError:
                pass
        self._request_draw()

    def set_active(self, value: bool) -> None:
        self._active = value
        self._request_draw()

    def set_enabled(self, value: bool) -> None:
        self._enabled = value
        self.configure(cursor="hand2" if value else "arrow")
        self._request_draw()

    def set_color(self, color: str) -> None:
        self.color = color
        self._request_draw()

    def _draw(self) -> None:
        w, h = self.winfo_width(), self.winfo_height()
        # Повторная перерисовка тем же составом не нужна: Configure приходит в шапку
        # сотнями раз, а каждый _draw — это delete + polygon + measure текста.
        state = (w, h, self._text, self._enabled, self._pressed, self._active,
                 self._hover, self._focus, self.color, getattr(self, "glass", False), self.align)
        if state == getattr(self, "_last_draw", None) and self.find_all():
            return
        self.delete("all")
        if w < 4 or h < 4:
            self._last_draw = None
            return
        c = min(px(8), h // 3)
        col = self.color
        base = "" if getattr(self, "glass", False) else PANEL   # «Живой космос»: кнопка-стекло
        if skinkit.get("button") != "bevel":
            fg = skinkit.button(self, w, h, col, enabled=self._enabled, pressed=self._pressed,
                                active=self._active, hover=self._hover, base=base,
                                roomy=w > _measure_px(self._font, self._text) + px(24))
            self._draw_caption(w, h, fg)
            self._last_draw = state
            return
        if not self._enabled:
            fill, outline, fg = base, FAINT, FAINT
        elif self._pressed:
            fill, outline, fg = blend(col, BG, 0.55), col, "#FFFFFF"
        elif self._active:
            fill, outline, fg = blend(col, BG, 0.78), col, col
        elif self._hover:
            fill, outline, fg = blend(col, BG, 0.88), col, TEXT
        else:
            fill, outline, fg = base, blend(col, BG, 0.5), blend(col, TEXT, 0.45)
        self.create_polygon(chamfer(1, 1, w - 2, h - 2, c), fill=fill, outline=outline,
                            width=2 if self._active else 1)
        if self._enabled and (self._active or self._hover):
            self.create_line(1 + c, 1, 1 + c + px(14), 1, fill=col, width=3)
        self._draw_caption(w, h, fg)
        self._last_draw = state

    def _draw_caption(self, w: int, h: int, fg: str) -> None:
        if self.align == "w":
            self.create_text(px(16), h / 2, text=fit_text(self._font, self._text, w - px(24)), anchor="w",
                             fill=fg, font=self._font)
        else:
            # значок не режем: у кнопки-иконки поля уже, чем у подписи
            text = self._text if len(self._text) <= 2 else fit_text(self._font, self._text, w - px(14))
            self.create_text(w / 2, h / 2, text=text, fill=fg, font=self._font)
        if self._focus:   # фокус клавиатуры: янтарные «скобки прицела» по углам
            k = min(px(10), h // 2)
            for (x0, y0, dx, dy) in ((2, 2, 1, 1), (w - 3, 2, -1, 1), (2, h - 3, 1, -1), (w - 3, h - 3, -1, -1)):
                self.create_line(x0, y0 + dy * k, x0, y0, x0 + dx * k, y0, fill=AMBER, width=2)


# ---------------------------------------------------------------------------
# Горизонтальная лента (шапка навигации)
# ---------------------------------------------------------------------------

class HScrollStrip(tk.Frame):
    """Лента кнопок: если не влезают — прокрутка колёсиком, пока курсор над лентой.
    У края, за которым есть ещё кнопки, стоит стрелка: видно, что ленту можно крутить."""

    vertical = False

    def __init__(self, master: tk.Misc, *, height: int = 44, bg: str | None = None) -> None:
        bg = bg if bg is not None else _bg_of(master)
        super().__init__(master, bg=bg)
        self._bg = bg
        self._syncing = False   # защита от шторма событий: Configure → _sync → Configure
        self._win_h = 0         # высота окна: меняем только при реальном изменении
        self._region = None     # последняя область прокрутки: меняем только при изменении
        self.canvas = tk.Canvas(self, bg=bg, highlightthickness=0, bd=0, height=px(height))
        self.canvas.living_skip = True  # не красить Living Space — иначе дрожь при скролле шапки
        self.inner = tk.Frame(self.canvas, bg=bg)
        self._win = self.canvas.create_window((0, 0), window=self.inner, anchor="nw")
        self.canvas.pack(fill=tk.BOTH, expand=True)
        self.inner.bind("<Configure>", self._sync)
        self.canvas.bind("<Configure>", self._on_canvas)
        self._more = []
        for sign, mark in ((-1, "▴" if self.vertical else "‹"), (1, "▾" if self.vertical else "›")):
            edge = tk.Label(self, text=mark, bg=bg, fg=theme.AMBER, font=theme.font(12, True), cursor="hand2",
                            padx=px(3), pady=0, bd=0)
            edge.bind("<Button-1>", lambda _e, n=sign: self._step(3 * n))
            self._more.append(edge)
        for w in (self, self.canvas, self.inner, *self._more):
            self._wire_wheel(w)

    def _view(self) -> tuple[float, float]:
        return self.canvas.yview() if self.vertical else self.canvas.xview()

    def _move_to(self, part: float) -> None:
        (self.canvas.yview_moveto if self.vertical else self.canvas.xview_moveto)(part)
        self._mark_edges()

    def _mark_edges(self) -> None:
        """Стрелки у краёв. place() размеров ленты не меняет — шторма Configure не будет."""
        first, last = self._view()
        for edge, on, end in zip(self._more, (first > 0.001, last < 0.999), (0, 1)):
            if not on:
                edge.place_forget()
            elif not edge.winfo_manager():
                if self.vertical:
                    edge.place(relx=0, relwidth=1, rely=end, anchor="sw" if end else "nw")
                else:
                    edge.place(relx=end, rely=0, relheight=1, anchor="ne" if end else "nw")
                edge.lift()

    def see(self, widget: tk.Misc) -> None:
        """Прокрутить ленту так, чтобы кнопка была видна целиком (открытый отсек)."""
        try:
            total = self.inner.winfo_height() if self.vertical else self.inner.winfo_width()
            room = self.canvas.winfo_height() if self.vertical else self.canvas.winfo_width()
            if total <= room or room <= 1:
                return
            at = widget.winfo_y() if self.vertical else widget.winfo_x()
            size = widget.winfo_height() if self.vertical else widget.winfo_width()
            first, pad = self._view()[0] * total, px(18)
            if at - pad < first:
                self._move_to(max(0, at - pad) / total)
            elif at + size + pad > first + room:
                self._move_to((at + size + pad - room) / total)
        except tk.TclError:
            pass

    def _on_canvas(self, e: tk.Event) -> None:
        # Высоту окна задаём ТОЛЬКО при изменении: иначе itemconfigure порождает
        # новый Configure → снова itemconfigure → бесконечная перерисовка шапки.
        try:
            h = max(1, int(e.height))
            if h != self._win_h:
                self._win_h = h
                self.canvas.itemconfigure(self._win, height=h)
        except tk.TclError:
            pass
        self._sync()

    def _sync(self, _e=None) -> None:
        # Полосу прокрутки обновляем по содержимому.
        # update_idletasks() НЕ зовём: он прокачивает очередь событий Tk, а вместе
        # с ней Configure → _sync → снова Configure: шторм событий, CPU 100 %,
        # окно перестаёт отвечать (и система не переключает раскладку).
        if self._syncing:
            return
        self._syncing = True
        try:
            bbox = self.canvas.bbox("all")
            if bbox:
                region = (bbox[0], bbox[1], bbox[2], bbox[3])
                # Меняем область только при реальном изменении: configure(scrollregion)
                # сам вызывает Configure — без проверки шапка зацикливается.
                if region != self._region:
                    self._region = region
                    self.canvas.configure(scrollregion=region)
                if self.vertical:
                    fits = bbox[3] - bbox[1] <= max(self.canvas.winfo_height(), 1)
                else:
                    fits = bbox[2] - bbox[0] <= max(self.canvas.winfo_width(), 1)
                if fits:
                    self._move_to(0)
                else:
                    self._mark_edges()
        except tk.TclError:
            pass
        finally:
            self._syncing = False

    def wire(self, widget: tk.Misc) -> None:
        """Подключить колёсико к кнопке (и её потомкам)."""
        self._wire_wheel(widget)
        try:
            for ch in widget.winfo_children():
                self.wire(ch)
        except tk.TclError:
            pass

    def _wire_wheel(self, widget: tk.Misc) -> None:
        widget.bind("<MouseWheel>", self._on_wheel, add="+")
        widget.bind("<Button-4>", lambda _e: self._step(-3), add="+")
        widget.bind("<Button-5>", lambda _e: self._step(3), add="+")

    def _on_wheel(self, e: tk.Event):
        delta = int(getattr(e, "delta", 0) or 0)
        if delta == 0:
            return "break"
        # Windows: ±120 на щелчок; на тачпадах бывает меньше
        steps = -1 if delta > 0 else 1
        if abs(delta) >= 120:
            steps = int(-delta / 120)
        self._step(steps)
        return "break"

    def _step(self, n: int):
        try:
            first, last = self._view()
            if last - first < 1:             # всё на виду — крутить нечего
                (self.canvas.yview_scroll if self.vertical else self.canvas.xview_scroll)(int(n), "units")
                self._mark_edges()
        except tk.TclError:
            pass
        return "break"


class VScrollStrip(HScrollStrip):
    """Такая же лента столбцом: ширину берёт у кнопок, по высоте прокручивается."""

    vertical = True

    def __init__(self, master: tk.Misc, *, bg: str | None = None) -> None:
        super().__init__(master, bg=bg)
        self.canvas.configure(width=1)
        self.inner.bind("<Configure>", self._on_inner, add="+")

    def _on_inner(self, e: tk.Event) -> None:
        if int(self.canvas.cget("width")) != e.width:
            self.canvas.configure(width=e.width)

    def _on_canvas(self, _e: tk.Event) -> None:
        self._sync()


# ---------------------------------------------------------------------------
# Панель-контейнер
# ---------------------------------------------------------------------------

class HudPanel(_LazyDraw, tk.Canvas):
    """Рамка со срезанными углами; содержимое кладите в ``.body``."""

    def __init__(self, master: tk.Misc, title: str = "", *, accent: str | None = None,
                 pad: int = 10) -> None:
        accent = accent or theme.CYAN
        super().__init__(master, bg=_bg_of(master), highlightthickness=0, bd=0)
        self.title = title
        self.accent = accent
        # холст, а не Frame: в «Живом космосе» под содержимым панели видно стекло
        self.body = tk.Canvas(self, bg=PANEL, highlightthickness=0, bd=0)
        top = px(26) if title else px(pad)
        self.body.pack(fill=tk.BOTH, expand=True, padx=px(pad), pady=(top, px(pad)))
        self._pad = pad
        self._hk = 1.0
        self._draw_job = None
        self.bind("<Configure>", lambda _e: self._request_draw())

    def _draw(self) -> None:
        self.delete("frame")
        w, h = self.winfo_width(), self.winfo_height()
        if w < 10 or h < 10:
            return
        c = px(12)
        glass = getattr(self, "glass", False)   # «Живой космос»: панель-стекло
        if skinkit.get("panel") != "bevel":
            hk = getattr(self, "_hk", 1.0)
            skinkit.panel(self, w, h, self.accent, self.title, glass, theme.font(round(9 * hk), True),
                          px(round(13 * hk)))
            self.tag_lower("frame")
            return
        self.create_polygon(chamfer(1, 1, w - 2, h - 2, c), fill="" if glass else PANEL, outline=LINE_HI,
                            tags="frame")
        if glass:
            from stamina.living_space import edge_glow
            edge_glow(self, chamfer(2, 2, w - 3, h - 3, c))
        a = self.accent
        self.create_line(1, 1 + c, 1, 1 + c + px(22), fill=a, width=2, tags="frame")
        self.create_line(1 + c, 1, 1 + c + px(40), 1, fill=a, width=2, tags="frame")
        self.create_line(w - 2, h - 2 - c, w - 2, h - 2 - c - px(22), fill=a, width=2, tags="frame")
        self.create_line(w - 2 - c, h - 2, w - 2 - c - px(40), h - 2, fill=a, width=2, tags="frame")
        if self.title:
            hk = getattr(self, "_hk", 1.0)
            self.create_text(px(16), px(round(13 * hk)), text=self.title, anchor="w",
                             fill=blend(a, TEXT, 0.25), font=theme.font(round(9 * hk), True), tags="frame")
        self.tag_lower("frame")


# ---------------------------------------------------------------------------
# Спидометр
# ---------------------------------------------------------------------------

def _panel_rescale(self, k: float) -> None:
    """Focus mode: scale the panel header (title font and header height)."""
    self._hk = k
    if self.title:
        self.body.pack_configure(pady=(px(round(26 * k)), px(self._pad)))
    self._request_draw()


HudPanel.rescale = _panel_rescale


class SpeedGauge(tk.Canvas):
    START, SWEEP = 215.0, 250.0

    def __init__(self, master: tk.Misc, *, title: str = _t("СКОРОСТЬ"),
                 unit: str = _t("ЗН/МИН"), vmax: int = 400) -> None:
        super().__init__(master, bg=_bg_of(master), highlightthickness=0, bd=0,
                         width=px(210), height=px(200))
        self.title, self.unit, self.vmax = title, unit, vmax
        self.target = 0.0
        self.shown = 0.0
        self.goal: float | None = None
        self.sub = ""
        self.bind("<Configure>", lambda _e: self._draw_all())

    def set(self, value: float, *, goal: float | None = None, sub: str = "") -> None:
        self.target = max(0.0, value)
        self.goal = goal
        self.sub = sub
        new_max = 400 if max(self.target, goal or 0) < 380 else 600
        if new_max != self.vmax:
            self.vmax = new_max
            self._draw_all()
        else:
            self._draw_dyn()

    def animate(self) -> bool:
        diff = self.target - self.shown
        if abs(diff) < 0.4:
            if self.shown != self.target:
                self.shown = self.target
                self._draw_dyn()
            return False
        self.shown += diff * 0.22
        self._draw_dyn()
        return True

    def _geom(self):
        w, h = self.winfo_width(), self.winfo_height()
        top = px(18)                     # строка подписи над циферблатом: раньше они накладывались
        r = max(10, min(w / 2 - px(6), (h - top) / 2 - px(2)))
        return w / 2, top + (h - top) / 2, r

    def _angle(self, v: float) -> float:
        return self.START - self.SWEEP * max(0.0, min(1.0, v / self.vmax))

    def _draw_all(self) -> None:
        self.delete("all")
        if skinkit.get("gauge") in ("depth", "figure", "meter"):
            self._draw_dyn()
            return
        cx, cy, r = self._geom()
        if r < 20:
            return
        look = skinkit.dial_face() or {}
        ink = look.get("ink")
        self.create_oval(cx - r, cy - r, cx + r, cy + r, fill=look.get("face", BG2),
                         outline=look.get("rim", LINE), width=px(3) if look else 1)
        self.create_oval(cx - r * 0.93, cy - r * 0.93, cx + r * 0.93, cy + r * 0.93,
                         outline=blend(ink, look["face"], 0.6) if look else blend(LINE, BG, 0.4))
        tr = r * 0.80
        self.create_arc(cx - tr, cy - tr, cx + tr, cy + tr, start=self.START - self.SWEEP,
                        extent=self.SWEEP, style=tk.ARC, outline=look.get("track", CYAN_DEEP), width=px(9))
        step = 20
        for v in range(0, self.vmax + 1, step):
            a = math.radians(self._angle(v))
            major = v % 100 == 0
            r1 = r * (0.86 if major else 0.89)
            r2 = r * 0.95
            self.create_line(cx + r1 * math.cos(a), cy - r1 * math.sin(a),
                             cx + r2 * math.cos(a), cy - r2 * math.sin(a),
                             fill=ink or (MUTED if major else FAINT), width=2 if major else 1)
            if major and (r > px(58) or v in (100, 200, 300, 500)):
                rl = r * 0.64
                self.create_text(cx + rl * math.cos(a), cy - rl * math.sin(a), text=str(v),
                                 fill=ink or MUTED, font=theme.font(8 if r > px(58) else 6))
        self.create_text(px(4), px(1), text=self.title, anchor="nw",
                         fill=blend(CYAN, TEXT, 0.3), font=theme.font(9, True))
        self._draw_dyn()

    def _draw_dyn(self) -> None:
        if skinkit.get("gauge") in ("depth", "figure", "meter"):
            self.delete("all")
            w, h = self.winfo_width(), self.winfo_height()
            if w > 40 and h > 30:
                skinkit.speed(self, w, h, value=self.shown, vmax=self.vmax, goal=self.goal, unit=self.unit,
                              title=self.title, sub=self.sub)
            return
        self.delete("dyn")
        cx, cy, r = self._geom()
        if r < 20:
            return
        look = skinkit.dial_face() or {}
        hand = look.get("hand", AMBER)
        face = look.get("face", BG)
        tr = r * 0.80
        frac = max(0.0, min(1.0, self.shown / self.vmax))
        reached = self.goal is not None and self.shown >= self.goal
        col = GREEN if reached else CYAN
        if frac > 0.002:
            self.create_arc(cx - tr, cy - tr, cx + tr, cy + tr, start=self.START,
                            extent=-self.SWEEP * frac, style=tk.ARC,
                            outline=blend(col, BG, 0.55), width=px(13), tags="dyn")
            self.create_arc(cx - tr, cy - tr, cx + tr, cy + tr, start=self.START,
                            extent=-self.SWEEP * frac, style=tk.ARC,
                            outline=col, width=px(5), tags="dyn")
        if self.goal:
            a = math.radians(self._angle(self.goal))
            self.create_line(cx + r * 0.70 * math.cos(a), cy - r * 0.70 * math.sin(a),
                             cx + r * 0.97 * math.cos(a), cy - r * 0.97 * math.sin(a),
                             fill=AMBER, width=3, tags="dyn")
        a = math.radians(self._angle(self.shown))
        nl = r * 0.74
        self.create_line(cx, cy, cx + nl * math.cos(a), cy - nl * math.sin(a),
                         fill=blend(hand, face, 0.5), width=px(6), tags="dyn")
        self.create_line(cx, cy, cx + nl * math.cos(a), cy - nl * math.sin(a),
                         fill=hand, width=px(2), tags="dyn")
        hub = px(7)
        self.create_oval(cx - hub, cy - hub, cx + hub, cy + hub, fill=look.get("rim", AMBER_DIM),
                         outline=hand, tags="dyn")
        self.create_text(cx, cy + r * 0.40, text=f"{int(round(self.shown))}",
                         fill=look.get("ink", TEXT), font=theme.font(22 if r > px(70) else 14, True, mono=True), tags="dyn")
        if r > px(58):                # на малом циферблате единицы наезжали на число
            self._draw_unit(cx, cy, r, look)
        self._draw_sub()

    def _draw_unit(self, cx: float, cy: float, r: float, look: dict) -> None:
        self.create_text(cx, cy + r * 0.70, text=self.unit, fill=look.get("ink", MUTED),
                         font=theme.font(8, True), tags="dyn")

    def _draw_sub(self) -> None:
        if self.sub:
            room = self.winfo_width() - px(16) - _measure_px(theme.font(9, True), self.title)
            self.create_text(self.winfo_width() - px(4), px(2), text=fit_text(theme.font(8), self.sub, room),
                             anchor="ne", fill=MUTED, font=theme.font(8), tags="dyn")


# ---------------------------------------------------------------------------
# Кольцевой индикатор
# ---------------------------------------------------------------------------

class RingGauge(_LazyDraw, tk.Canvas):
    def __init__(self, master: tk.Misc, *, title: str = _t("ТОЧНОСТЬ")) -> None:
        super().__init__(master, bg=_bg_of(master), highlightthickness=0, bd=0,
                         width=px(200), height=px(170))
        self.title = title
        self.track: str | None = None   # alt: цвет дорожки кольца (по умолчанию CYAN_DEEP)
        self.value: float | None = None
        self.sub = ""
        self._draw_job = None
        self.bind("<Configure>", lambda _e: self._request_draw())

    def set(self, value: float | None, sub: str = "") -> None:
        if value == self.value and sub == self.sub:
            return
        self.value, self.sub = value, sub
        self._request_draw()

    def _draw(self) -> None:
        self.delete("all")
        w, h = self.winfo_width(), self.winfo_height()
        if skinkit.get("gauge") in ("depth", "figure", "meter"):
            if w > 40 and h > 30:
                skinkit.accuracy(self, w, h, value=self.value, title=self.title, sub=self.sub)
            return
        top = px(16)
        r = min(w / 2 - px(12), (h - top) / 2 / 1.12 - px(1))
        if r < px(36):
            if w > 40 and h > 30:
                skinkit.accuracy(self, w, h, value=self.value, title=self.title, sub=self.sub, small=True)
            return
        cx, cy = w / 2, top + (h - top) / 2
        look = skinkit.dial_face() or {}
        if look:
            self.create_oval(cx - r * 1.1, cy - r * 1.1, cx + r * 1.1, cy + r * 1.1, fill=look["face"],
                             outline=look["rim"], width=px(3))
        self.create_text(px(4), px(1), text=self.title, anchor="nw",
                         fill=blend(CYAN, TEXT, 0.3), font=theme.font(9, True))
        # деления по кругу
        for i in range(40):
            a = math.radians(90 - i * 9)
            r1, r2 = r * 1.04, r * (1.12 if i % 5 == 0 else 1.08)
            self.create_line(cx + r1 * math.cos(a), cy - r1 * math.sin(a),
                             cx + r2 * math.cos(a), cy - r2 * math.sin(a), fill=look.get("rim", FAINT))
        tr = r * 0.9
        self.create_oval(cx - tr, cy - tr, cx + tr, cy + tr, outline=look.get("track") or self.track or CYAN_DEEP, width=px(9))
        v = self.value
        if v is None:
            col, label = MUTED, "—"
        else:
            col = GREEN if v >= 96 else (AMBER if v >= 90 else RED)
            label = f"{v:.1f}%"
            frac = max(0.0, min(1.0, v / 100))
            if frac > 0:
                self.create_arc(cx - tr, cy - tr, cx + tr, cy + tr, start=90,
                                extent=-359.9 * frac, style=tk.ARC,
                                outline=blend(col, BG, 0.55), width=px(13))
                self.create_arc(cx - tr, cy - tr, cx + tr, cy + tr, start=90,
                                extent=-359.9 * frac, style=tk.ARC, outline=col, width=px(5))
        self.create_text(cx, cy - px(4), text=label, fill=look.get("ink") or (TEXT if v is not None else MUTED),
                         font=theme.font(17 if r > px(56) else 12, True, mono=True))
        if self.sub and r <= px(60):     # в малое кольцо подпись не помещается — над ним
            self.create_text(w - px(4), px(2), text=self.sub, anchor="ne", fill=MUTED, font=theme.font(8))
        elif self.sub:
            self.create_text(cx, cy + r * 0.42, text=self.sub, fill=look.get("ink", MUTED), font=theme.font(8, True))


# ---------------------------------------------------------------------------
# Сегментная шкала и цифровые табло
# ---------------------------------------------------------------------------

class SegmentBar(_LazyDraw, tk.Canvas):
    def __init__(self, master: tk.Misc, title: str, *, segments: int = 16,
                 color: str | None = None, height: int = 44) -> None:
        color = color or theme.CYAN
        super().__init__(master, bg=_bg_of(master), highlightthickness=0, bd=0,
                         height=px(height), width=px(200))
        self.title, self.segments, self.color = title, segments, color
        self.value: float | None = None
        self.text = "—"
        self._draw_job = None
        self.bind("<Configure>", lambda _e: self._request_draw())

    def set(self, value: float | None, text: str) -> None:
        if value == self.value and text == self.text:
            return
        self.value, self.text = value, text
        self._request_draw()

    def _draw(self) -> None:
        self.delete("all")
        w, h = self.winfo_width(), self.winfo_height()
        if w < 20:
            return
        self.create_text(px(4), px(2), text=self.title, anchor="nw",
                         fill=blend(CYAN, TEXT, 0.3), font=theme.font(9, True))
        self.create_text(w - px(4), px(2), text=self.text, anchor="ne", fill=TEXT,
                         font=theme.font(10, True, mono=True))
        y1, y2 = h * 0.52, h - px(4)
        gap = px(3)
        sw = (w - px(8) - gap * (self.segments - 1)) / self.segments
        filled = 0 if self.value is None else round(self.value * self.segments)
        for i in range(self.segments):
            x1 = px(4) + i * (sw + gap)
            if i < filled:
                t = i / max(1, self.segments - 1)
                col = blend(RED, AMBER, t * 2) if t < 0.5 else blend(AMBER, GREEN, (t - 0.5) * 2)
                if self.color != "auto":
                    col = self.color
                self.create_rectangle(x1, y1, x1 + sw, y2, fill=col, outline=col)
            else:
                self.create_rectangle(x1, y1, x1 + sw, y2, fill=BG2, outline=LINE)


class Readouts(_LazyDraw, tk.Canvas):
    """Колонка цифровых табло: (подпись, значение, цвет)."""

    def __init__(self, master: tk.Misc, rows: int = 4) -> None:
        super().__init__(master, bg=_bg_of(master), highlightthickness=0, bd=0,
                         width=px(200), height=px(rows * 24))
        self.rows: list[tuple[str, str, str]] = []
        self.stack = False          # alt: подпись над значением, если в строку не влезает
        self._draw_job = None
        self.bind("<Configure>", lambda _e: self._request_draw())

    def set(self, rows: list[tuple[str, str, str]]) -> None:
        if rows == self.rows:
            return
        self.rows = rows
        self._request_draw()

    def _draw(self) -> None:
        self.delete("all")
        w, h = self.winfo_width(), self.winfo_height()
        if not self.rows or w < 20:
            return
        rh = h / len(self.rows)
        dense = rh < px(34)         # в одну строку: подпись слева, число справа
        for i, (title, value, color) in enumerate(self.rows):
            if dense:
                y = (i + 0.5) * rh
                vf = theme.font(12, True, mono=True)
                self.create_line(px(4), (i + 1) * rh - 1, w - px(4), (i + 1) * rh - 1, fill=blend(LINE, PANEL, 0.6))
                self.create_text(w - px(4), y, text=value, anchor="e", fill=color, font=vf)
                room = w - px(14) - _measure_px(vf, value)
                self.create_text(px(4), y, text=fit_text(theme.font(8, True), title, room), anchor="w", fill=MUTED,
                                 font=theme.font(8, True))
                continue
            y = i * rh
            self.create_line(px(4), y + rh - px(3), w - px(4), y + rh - px(3), fill=LINE)
            self.create_rectangle(px(4), y + rh * 0.30, px(7), y + rh * 0.78,
                                  fill=color, outline=color)
            if not self.stack:
                vf = theme.font(15, True, mono=True)
                room = w - px(23) - _measure_px(vf, value)      # подпись не заходит на число
                self.create_text(px(13), y + rh * 0.30, text=fit_text(theme.font(8, True), title, room),
                                 anchor="nw", fill=MUTED, font=theme.font(8, True))
                self.create_text(w - px(4), y + rh * 0.55, text=value, anchor="e", fill=color, font=vf)
                continue
            v = self.create_text(w - px(4), y + rh - px(5), text=value, anchor="se", fill=color,
                                 font=theme.font(15, True, mono=True))
            t = self.create_text(px(13), y + px(2), text=title, anchor="nw", fill=MUTED,
                                 font=theme.font(8, True))
            vb, tb = self.bbox(v), self.bbox(t)
            if tb and vb and tb[3] > vb[1] and tb[2] > vb[0] - px(4):
                # не влезла и над значением - значение ниже, подпись целиком сверху
                self.coords(t, px(13), y + px(1))
            need = (self.bbox(t) or (0, 0, 0, 0))[2] + px(6)
            if need > w and need > int(self.cget("width")):
                self.configure(width=need)      # alt: колонка шире - подпись целиком
            text = title
            while text and self.bbox(t) and self.bbox(t)[2] > w - px(2):
                text = text[:-1]
                self.itemconfigure(t, text=text.rstrip() + "…")


# ---------------------------------------------------------------------------
# Иллюминатор — строка набора на фоне звёзд
# ---------------------------------------------------------------------------

class Viewport(tk.Canvas):
    STAR_COUNT = 70

    def __init__(self, master: tk.Misc, font_size: int = 26) -> None:
        super().__init__(master, bg=BG2, highlightthickness=0, bd=0, height=px(140))
        self.living_sharp = True    # «Живой космос»: здесь сцена резкая (окно иллюминатора)
        self._rng = random.Random(7)
        self.set_font_size(font_size)
        self.text = ""
        self.index = 0
        self.mode = "idle"          # idle | ready | run | pause | done
        self.message = ""
        self.sub_message = ""
        self.status = ""
        self.status_color = MUTED
        self.finger: tuple[str, str] | None = None
        self._err_until = 0.0
        self._err_text = ""
        self._err_shown = False
        self._stars: list[list] = []
        self.blink = "on"           # мигание целевой буквы: off | on | fast
        self._blink_phase = True
        self.sight = True           # рамка-прицел; False — только подчёркивание буквы
        self.bind("<Configure>", lambda _e: self._rebuild())

    def set_font_size(self, size: int) -> None:
        self.set_style({"_size": size})

    def set_style(self, st: dict) -> None:
        """Шрифты, размеры и цвета строки набора («Мостик → Настройки»)."""
        from stamina import typing_style as ts
        base = st.get("_size") or ts.size_for(st, "font")

        def sz(key: str) -> int:
            return ts.size_for(st, key) if st.get(key) else base

        def mk(face_id: str, size_pt: int, bold: bool = False) -> tuple:
            fam = ts.family_for(face_id, theme.HUD_FAMILY, theme.MONO_FAMILY)
            scaled = max(6, int(round(size_pt * theme.UI)))
            return (fam, scaled, "bold") if bold else (fam, scaled)

        face_id = ts.face(st.get("typing_face", "mono"))
        self._font = mk(face_id, base)
        self._font_typed = mk(face_id, sz("typed_font"))
        self._font_ahead = mk(face_id, sz("ahead_font"))
        self._font_b = mk(face_id, sz("cursor_font"), True)
        self.sight = bool(st.get("sight", True))
        self.col_typed = ts.color(st, "typed_color", CYAN_DIM)
        self.col_ahead = ts.color(st, "ahead_color", TEXT)
        # на светлых скинах белая буква в прицеле не читалась
        self.col_cursor = ts.color(st, "cursor_color", skinkit.readable(blend(AMBER, BG, 0.85)))
        f = tkfont.Font(font=self._font_b)
        self._cw = max(f.measure("m"), 1)
        self._lh = max(f.metrics("linespace"), tkfont.Font(font=self._font_typed).metrics("linespace"),
                       tkfont.Font(font=self._font_ahead).metrics("linespace"))
        self._cw_typed = max(tkfont.Font(font=self._font_typed).measure("m"), 1)
        if self.winfo_width() > 10:
            self.redraw()

    def set_state(self, *, text: str | None = None, index: int | None = None,
                  mode: str | None = None, message: str | None = None,
                  sub_message: str | None = None, status: str | None = None,
                  status_color: str | None = None, finger=None) -> None:
        if text is not None:
            self.text = text
        if index is not None:
            self.index = index
        if mode is not None:
            self.mode = mode
        if message is not None:
            self.message = message
        if sub_message is not None:
            self.sub_message = sub_message
        if status is not None:
            self.status = status
        if status_color is not None:
            self.status_color = status_color
        if finger is not None:
            self.finger = finger or None
        self.redraw()

    def flash_error(self, pressed: str, expected: str, hint: str = "") -> None:
        self._err_until = time.monotonic() + 0.22
        exp = _t("пробел") if expected == " " else expected
        prs = _t("пробел") if pressed == " " else pressed
        self._err_text = _t("▲ НАЖАТО «{0}» — НУЖНО «{1}»").format(prs, exp) + (f"  ·  {hint}" if hint else "")
        self._err_text_until = time.monotonic() + 1.1
        self._err_shown = True
        self.redraw()

    # -- звёзды --------------------------------------------------------
    def _rebuild(self) -> None:
        self.delete("all")
        w, h = self.winfo_width(), self.winfo_height()
        if w < 20 or h < 20:
            return
        self._stars = []
        if getattr(self, "living", False) or not skinkit.get("stars"):   # фон рисует «Живой космос»
            self.redraw()
            return
        bands = 8
        for i in range(bands):
            t = abs(i - (bands - 1) / 2) / (bands / 2)
            col = blend(blend(BG2, CYAN, 0.035), BG, t * 0.9)
            self.create_rectangle(0, h * i / bands, w, h * (i + 1) / bands + 1,
                                  fill=col, outline="", tags="bg")
        for y in range(0, h, px(4)):
            self.create_line(0, y, w, y, fill=blend(BG2, CYAN, 0.025), tags="bg")
        self._stars = []
        layer_cols = {1: FAINT, 2: MUTED, 3: blend(TEXT, CYAN, 0.3)}
        for _ in range(self.STAR_COUNT):
            layer = self._rng.choice((1, 1, 1, 2, 2, 3))
            x, y = self._rng.uniform(0, w), self._rng.uniform(px(6), h - px(6))
            item = self.create_line(x, y, x + 1, y, fill=layer_cols[layer],
                                    width=2 if layer == 3 else 1, tags="star")
            self._stars.append([x, y, layer, item])
        self.redraw()

    BLINK_PERIOD = {"on": 1.0, "fast": 0.35}

    def set_blink(self, mode: str) -> None:
        self.blink = mode if mode in ("off", "on", "fast") else "on"
        self._blink_phase = True
        self.redraw()

    def _blink_tick(self, now: float) -> None:
        period = self.BLINK_PERIOD.get(self.blink)
        if not period or self.mode not in ("ready", "run"):
            phase = True
        else:
            phase = (now % period) < period * 0.6
        if phase != self._blink_phase:
            self._blink_phase = phase
            self.redraw()

    def tick(self, warp: float, animate: bool) -> None:
        """Сдвинуть звёзды. warp — множитель скорости (зависит от темпа печати)."""
        now = time.monotonic()
        self._blink_tick(now)
        if self._err_shown and now > getattr(self, "_err_text_until", 0):
            self._err_shown = False
            self.redraw()
        elif self._err_until and now > self._err_until:
            self._err_until = 0.0
            self.redraw()
        if not animate or not self._stars:
            return
        w = self.winfo_width()
        base = px(0.35)
        for star in self._stars:
            x, y, layer, item = star
            dx = base * layer * warp
            x -= dx
            if x < -px(20):
                x = w + self._rng.uniform(0, px(30))
                y = self._rng.uniform(px(6), self.winfo_height() - px(6))
            star[0], star[1] = x, y
            tail = max(1.0, dx * (2.5 if warp > 1.6 else 1.0))
            self.coords(item, x, y, x + tail, y)

    def set_stars_visible(self, visible: bool) -> None:
        self.itemconfigure("star", state=tk.NORMAL if visible else tk.HIDDEN)

    # -- текст ---------------------------------------------------------
    def redraw(self) -> None:
        self.delete("txt")
        w, h = self.winfo_width(), self.winfo_height()
        if w < 20 or h < 20:
            return
        cw, lh = self._cw, self._lh
        cx, cy = w / 2, h / 2 + px(4)
        T = ("txt",)
        # фото скина под строкой набора мешает читать: текст лежит на ровном листе.
        # У звёздного неба (stars) фон тёмный и пустой - там остаётся окно в космос.
        if getattr(self, "living", False) and not skinkit.get("stars"):
            self.create_rectangle(0, 0, w, h, fill=BG2, outline="", tags=T)
        # рамка-иллюминатор
        c = px(14)
        if skinkit.get("channel") == "bevel":
            self.create_polygon(chamfer(1, 1, w - 2, h - 2, c), fill="", outline=LINE_HI, tags=T)
            self.create_line(1 + c, 1, 1 + c + px(60), 1, fill=CYAN, width=2, tags=T)
            self.create_line(w - 2 - c, h - 2, w - 2 - c - px(60), h - 2, fill=CYAN, width=2, tags=T)
        else:
            skinkit.channel(self, w, h, T)
        if skinkit.get("channel") != "none" and w > px(560):
            self.create_text(px(22), px(13), text=_t("◉ НАВИГАЦИОННЫЙ КАНАЛ"), anchor="w",
                             fill=MUTED, font=theme.font(8, True), tags=T)
        if self.status:
            self.create_text(w - px(18), px(12), text=self.status, anchor="e",
                             fill=self.status_color, font=theme.font(9, True), tags=T)

        show_text = self.mode in ("ready", "run", "pause") and self.text
        if not show_text:
            self.create_text(cx, cy - px(8), text=self.message, fill=TEXT,
                             font=theme.font(15, True), tags=T)
            if self.sub_message:
                self.create_text(cx, cy + px(22), text=self.sub_message, fill=MUTED,
                                 font=theme.font(10), tags=T)
            return

        n_side = max(2, int((w / 2 - px(24)) / max(1, min(cw, getattr(self, "_cw_typed", cw)))))
        i = self.index
        typed = self.text[max(0, i - n_side):i]
        cur = self.text[i] if i < len(self.text) else ""
        rest = self.text[i + 1:i + 1 + n_side]
        left_edge = cx - cw / 2
        right_edge = cx + cw / 2
        f_typed = getattr(self, "_font_typed", self._font)
        f_ahead = getattr(self, "_font_ahead", self._font)
        c_typed = getattr(self, "col_typed", CYAN_DIM)
        c_ahead = getattr(self, "col_ahead", TEXT)
        light = theme.is_light()
        if light and c_typed == CYAN_DIM:     # набранное отступает, взгляд остаётся на нужной букве
            c_typed = blend(CYAN, BG2, 0.4)
        recent, older = typed[-10:], typed[:-10]
        if recent:
            self.create_text(left_edge - px(4), cy, text=recent, anchor="e", fill=c_typed,
                             font=f_typed, tags=T)
        if older:
            rw = tkfont.Font(font=f_typed).measure(recent)
            self.create_text(left_edge - px(4) - rw, cy, text=older, anchor="e",
                             fill=blend(c_typed, BG2, 0.3 if light else 0.5), font=f_typed, tags=T)
        near, far = rest[:14], rest[14:]
        if near:
            self.create_text(right_edge + px(4), cy, text=near, anchor="w", fill=c_ahead,
                             font=f_ahead, tags=T)
        if far:
            nw = tkfont.Font(font=f_ahead).measure(near)
            self.create_text(right_edge + px(4) + nw, cy, text=far, anchor="w",
                             fill=blend(c_ahead, BG, 0.45), font=f_ahead, tags=T)
        # прицел на текущем символе (или только подчёркивание, если прицел выключен)
        err = time.monotonic() < self._err_until
        col = RED if err else AMBER
        top, bot = cy - lh / 2 - px(5), cy + lh / 2 + px(5)
        # светлый скин: нужная буква - светлая на сплошной плашке, её видно боковым зрением
        spot = col if light else (RED_DIM if err else blend(AMBER, BG, 0.85))
        if getattr(self, "sight", True):
            self.create_rectangle(left_edge - px(3), top, right_edge + px(3), bot,
                                  fill=spot,
                                  outline=blend(col, BG, 0.4), width=px(5), tags=T)
            self.create_rectangle(left_edge - px(3), top, right_edge + px(3), bot,
                                  outline=col, width=1, tags=T)
            tri = px(6)
            self.create_polygon(cx - tri, top - px(9), cx + tri, top - px(9), cx, top - px(2),
                                fill=col, outline="", tags=T)
            self.create_polygon(cx - tri, bot + px(9), cx + tri, bot + px(9), cx, bot + px(2),
                                fill=col, outline="", tags=T)
        elif cur != " ":
            self.create_rectangle(left_edge - px(3), top, right_edge + px(3), bot - px(4),
                                  fill=spot, outline="", tags=T)
            self.create_line(left_edge, bot - px(4), right_edge, bot - px(4), fill=col,
                             width=px(3), tags=T)
        c_cur = getattr(self, "col_cursor", "#FFFFFF")
        if light:
            c_cur = skinkit.readable(spot)
        c_line = c_cur if light and getattr(self, "sight", True) else col     # пробел на плашке
        if cur == " ":
            self.create_line(left_edge + px(3), cy + lh * 0.30, right_edge - px(3), cy + lh * 0.30,
                             fill=c_line if (self._blink_phase or err) else blend(c_line, spot if light else BG, 0.5),
                             width=px(3), tags=T)
        elif cur:
            dim = not self._blink_phase and not err
            self.create_text(cx, cy, text=cur,
                             fill=c_cur if light else RED if err else blend(c_cur, BG, 0.35) if dim else c_cur,
                             font=self._font_b, tags=T)
        if self.finger and self.mode != "pause":
            name, color = self.finger
            self.create_text(px(18), h - px(13), text=f"▸ {name}", anchor="w", fill=skinkit.legible(color, BG2),
                             font=theme.font(9, True), tags=T)
        if self._err_shown:
            self.create_text(cx, px(12), text=self._err_text, fill=RED,
                             font=theme.font(9, True), tags=T)
        elif self.mode == "ready":
            # внизу по центру: вверху подпись канала и статус, на узком окне они накладывались
            f = theme.font(9, True)
            self.create_text(w - px(22), h - px(13), anchor="e", fill=AMBER, font=f, tags=T,
                             text=fit_text(f, _t("НАЧНИТЕ ПЕЧАТАТЬ — ТАЙМЕР СТАРТУЕТ С ПЕРВОЙ КЛАВИШИ"), int(w - px(210))))
        if self.mode == "pause":
            band = h * 0.62
            self.create_rectangle(px(4), cy - band / 2, w - px(4), cy + band / 2,
                                  fill=blend(BG, AMBER, 0.07), outline=AMBER_DIM, tags=T)
            self.create_text(cx, cy - px(10), text=_t("❚❚  ПАУЗА"), fill=AMBER,
                             font=theme.font(18, True), tags=T)
            self.create_text(cx, cy + px(18),
                             text=self.sub_message or _t("Esc или Пробел — продолжить полёт"),
                             fill=TEXT, font=theme.font(10), tags=T)


# ---------------------------------------------------------------------------
# Клавиатура
# ---------------------------------------------------------------------------

class HudKeyboard(tk.Canvas):
    def __init__(self, master: tk.Misc) -> None:
        super().__init__(master, bg=_bg_of(master), highlightthickness=0, bd=0,
                         width=px(640), height=px(230))
        self.lang = "en"
        self.zones = True
        self.heat: dict[str, float] | None = None
        self.highlighted: str | None = None
        self._flash: dict[str, float] = {}
        self._geom: dict[str, tuple] = {}
        self.bind("<Configure>", lambda _e: self.redraw())

    def set_lang(self, lang: str) -> None:
        if lang != self.lang:
            self.lang = lang
            self.redraw()

    def set_zones(self, value: bool) -> None:
        self.zones = value
        self.redraw()

    def set_heat(self, heat: dict[str, float] | None) -> None:
        self.heat = heat
        self.redraw()

    def highlight(self, kid: str | None) -> None:
        if kid == self.highlighted:
            return
        old, self.highlighted = self.highlighted, kid
        for k in (old, kid):
            if k:
                self._draw_key(k)

    def flash(self, kid: str | None) -> None:
        if kid and kid in self._geom:
            self._flash[kid] = time.monotonic() + 0.2
            self._draw_key(kid)

    def tick(self) -> None:
        if not self._flash:
            return
        now = time.monotonic()
        for k in [k for k, t in self._flash.items() if t < now]:
            del self._flash[k]
            self._draw_key(k)

    def _key_heat(self, kid: str) -> float | None:
        if self.heat is None:
            return None
        en, ru = layouts.KEY_LABELS[kid]
        rates = [self.heat.get(ch) for ch in (en.lower(), ru.lower(), layouts.label(kid, "de")[0].lower(),
                                         layouts.label(kid, "uk")[0].lower()) if ch]
        rates = [r for r in rates if r is not None]
        if kid == "space":
            rates = [self.heat.get(" ")] if self.heat.get(" ") is not None else []
        return max(rates) if rates else None

    def redraw(self) -> None:
        self.delete("all")
        self._geom = {}
        w, h = self.winfo_width(), self.winfo_height()
        if w < 50 or h < 30:
            return
        pad = px(4)
        u = min((w - 2 * pad) / layouts.ROW_UNITS, (h - 2 * pad) / 5)
        total_w = u * layouts.ROW_UNITS
        x0 = (w - total_w) / 2
        y0 = (h - u * 5) / 2
        gap = max(2, u * 0.08)
        self._u = u
        for r, row in enumerate(layouts.ROWS):
            x = x0
            for kid, _en, _ru, units, finger in row:
                kw = units * u
                self._geom[kid] = (x + gap / 2, y0 + r * u + gap / 2,
                                   x + kw - gap / 2, y0 + (r + 1) * u - gap / 2, finger)
                x += kw
        for kid in self._geom:
            self._draw_key(kid)

    def _draw_key(self, kid: str) -> None:
        if kid not in self._geom:
            return
        self.delete(f"k_{kid}")
        x1, y1, x2, y2, finger = self._geom[kid]
        tag = ("key", f"k_{kid}")
        zone = layouts.FINGER_COLORS[finger]
        is_mod = finger == layouts.MOD
        heat = self._key_heat(kid)
        hl = kid == self.highlighted
        flashing = kid in self._flash
        main, second = layouts.label(kid, self.lang)
        fg = TEXT
        if flashing:
            fill, outline, fg = RED_DIM, RED, RED
        elif hl:
            fill, outline, fg = blend(AMBER, BG, 0.1), AMBER, BG
        elif self.heat is not None:
            if heat is None:
                fill, outline = PANEL, LINE
                fg = FAINT if is_mod else MUTED
            else:
                fill = theme.heat_fill(heat)
                outline = blend(fill, TEXT, 0.3)
        elif self.zones and not is_mod:
            fill, outline = blend(PANEL, zone, 0.13), blend(zone, BG, 0.35)
        else:
            fill, outline = PANEL, LINE_HI if not is_mod else LINE
            if is_mod:
                fg = MUTED
        if hl and not flashing:
            g = px(4)
            skinkit.key_shape(self, x1, y1, x2, y2, grow=g, fill="", outline=blend(AMBER, BG, 0.55), width=px(3), tags=tag)
        skinkit.key_shape(self, x1, y1, x2, y2, fill=fill, outline=outline, width=2 if (hl or flashing) else 1, tags=tag)
        kh = y2 - y1
        size = max(7, int(kh / theme.S * 0.30)) if len(main) <= 2 else max(6, int(kh / theme.S * 0.20))
        if main:
            self.create_text((x1 + x2) / 2 - (kh * 0.08 if second != main else 0),
                             (y1 + y2) / 2 - (kh * 0.06 if second != main else 0),
                             text=main, fill=fg, font=theme.font(size, True), tags=tag)
        if second and second != main and len(second) <= 2:
            self.create_text(x2 - kh * 0.14, y2 - kh * 0.16, text=second,
                             fill=BG if hl else blend(AMBER, TEXT, 0.15),
                             font=theme.font(max(7, int(size * 0.62)), True), tags=tag)
        if kid in layouts.HOME_BUMPS:
            cx = (x1 + x2) / 2
            self.create_line(cx - kh * 0.14, y2 - kh * 0.13, cx + kh * 0.14, y2 - kh * 0.13,
                             fill=fg, width=2, tags=tag)
        # проценты на клавишах убраны (как в веб-версии): цвет говорит сам — зелёный → янтарь → красный


# ---------------------------------------------------------------------------
# График истории
# ---------------------------------------------------------------------------

class LineChart(tk.Canvas):
    def __init__(self, master: tk.Misc) -> None:
        super().__init__(master, bg=_bg_of(master), highlightthickness=0, bd=0,
                         height=px(200), width=px(500))
        self.runs: list[dict] = []
        self.bind("<Configure>", lambda _e: self.redraw())

    def set_runs(self, runs: list[dict]) -> None:
        self.runs = runs[-30:]
        self.redraw()

    def redraw(self) -> None:
        self.delete("all")
        w, h = self.winfo_width(), self.winfo_height()
        if w < 60 or h < 60:
            return
        l, r, t, b = px(44), px(44), px(14), px(22)
        pw, ph = w - l - r, h - t - b
        for i in range(5):
            y = t + ph * i / 4
            self.create_line(l, y, l + pw, y, fill=LINE, dash=(2, 4))
        self.create_rectangle(l, t, l + pw, t + ph, outline=LINE_HI)
        if len(self.runs) < 1:
            self.create_text(w / 2, h / 2, text=_t("Пока нет записей о полётах — пройдите первую миссию"),
                             fill=MUTED, font=theme.font(11))
            return
        cpms = [x.get("cpm", 0) for x in self.runs]
        accs = [x.get("acc", 0) for x in self.runs]
        vmax = max(100, int(math.ceil(max(cpms) / 50.0)) * 50)
        amin = min(80, int(min(accs) // 5 * 5))
        for i in range(5):
            y = t + ph * i / 4
            self.create_text(l - px(6), y, text=str(int(vmax * (4 - i) / 4)), anchor="e",
                             fill=CYAN_DIM, font=theme.font(8))
            self.create_text(l + pw + px(6), y, text=f"{amin + (100 - amin) * (4 - i) / 4:.0f}%",
                             anchor="w", fill=AMBER_DIM, font=theme.font(8))
        n = len(self.runs)

        def xy(i, v, lo, hi):
            x = l + (pw * i / (n - 1) if n > 1 else pw / 2)
            y = t + ph * (1 - (v - lo) / max(1e-6, hi - lo))
            return x, y

        for series, lo, hi, col in ((accs, amin, 100, AMBER), (cpms, 0, vmax, CYAN)):
            pts = [xy(i, v, lo, hi) for i, v in enumerate(series)]
            if len(pts) > 1:
                flat = [c for p in pts for c in p]
                self.create_line(*flat, fill=blend(col, BG, 0.6), width=px(5))
                self.create_line(*flat, fill=col, width=2)
            for x, y in pts:
                self.create_oval(x - 3, y - 3, x + 3, y + 3, fill=col, outline=col)
        x, y = xy(n - 1, cpms[-1], 0, vmax)
        self.create_text(x - px(6), y - px(10), text=f"{cpms[-1]:.0f}", anchor="e",
                         fill=CYAN, font=theme.font(9, True))
        self.create_text(l, h - px(10), text=_t("● скорость, зн/мин"), anchor="w", fill=CYAN,
                         font=theme.font(8, True))
        self.create_text(l + pw, h - px(10), text=_t("точность, % ●"), anchor="e", fill=AMBER,
                         font=theme.font(8, True))


# ---------------------------------------------------------------------------
# Переводчик UPLINK
# ---------------------------------------------------------------------------

class TranslatorPanel(tk.Canvas):
    """Панель UPLINK с внутренним окном слова под прицелом.

    Схема сверху вниз:
    1. заголовок + статус;
    2. исходное предложение (приглушённо);
    3. **внутреннее окно** чуть выше середины — набираемое слово и его перевод;
    4. **под ним** — строка перевода всего предложения (крупный шрифт).
    """

    def __init__(self, master: tk.Misc) -> None:
        # Выше прежнего UPLINK: место под окно слова и под крупный перевод предложения.
        super().__init__(master, bg=_bg_of(master), highlightthickness=0, bd=0, height=px(158))
        self.direction = "EN → RU"
        self.source = ""
        self.translation = ""
        self.word = ""            # слово под прицелом (оригинал)
        self.word_tr = ""         # его перевод
        self.word_cursor = -1     # индекс буквы внутри слова (−1 = нет подсветки)
        self.status = ""
        self.status_color = MUTED
        self._f_tr = theme.font(18)             # перевод всего предложения — крупно
        self._f_src = theme.font(8)
        self._f_word = theme.font(22, True)     # оригинал слова слева (EN)
        self.col_on = RED                        # текущая буква слова в окошке прицела
        self._f_word_tr = theme.font(26, True)  # перевод слова справа
        self.bind("<Configure>", lambda _e: self.redraw())

    def set_style(self, st: dict) -> None:
        """Окошко прицела: размер/шрифт слова и цвет текущей буквы («Мостик → Настройки»)."""
        from stamina import typing_style as ts
        fam = ts.family_for(st.get("sight_box_face", "mono"), theme.HUD_FAMILY, theme.MONO_FAMILY)
        self._f_word = (fam, max(6, int(round(ts.box_size(st) * theme.UI))), "bold")
        self.col_on = ts.color(st, "sight_on_color", RED)
        self.redraw()

    def set(self, *, direction: str | None = None, source: str | None = None,
            translation: str | None = None, word: str | None = None,
            word_tr: str | None = None, word_cursor: int | None = None,
            status: str | None = None, status_color: str | None = None) -> None:
        changed = False
        for name, val in (("direction", direction), ("source", source),
                          ("translation", translation), ("word", word),
                          ("word_tr", word_tr), ("word_cursor", word_cursor),
                          ("status", status), ("status_color", status_color)):
            if val is not None and getattr(self, name) != val:
                setattr(self, name, val)
                changed = True
        if changed:
            self.redraw()

    @staticmethod
    def _fit(text: str, font: tuple, width: float, lines: int) -> str:
        f = tkfont.Font(font=font)
        avg = max(1, f.measure(_t("абвгдеёжзиклмнопрстabcdefghij")) / 29)
        limit = int(width / avg * lines * 0.97)
        return text if len(text) <= limit else text[: max(0, limit - 1)].rstrip() + "…"

    def redraw(self) -> None:
        self.delete("all")
        w, h = self.winfo_width(), self.winfo_height()
        if w < 60:
            return
        c = px(10)
        self.create_polygon(chamfer(1, 1, w - 2, h - 2, c), fill="" if getattr(self, "glass", False) else PANEL,
                            outline=LINE_HI)
        self.create_line(1, 1 + c, 1, h - 2, fill=AMBER, width=3)

        # 1) Заголовок + статус
        self.create_text(px(14), px(10), text=_t("UPLINK // ПЕРЕВОДЧИК   {0}").format(self.direction),
                         anchor="w", fill=AMBER, font=theme.font(8, True))
        if self.status:
            self.create_text(w - px(14), px(12), text=self.status, anchor="e",
                             fill=self.status_color, font=theme.font(8, True))

        margin = px(14)
        full_w = w - margin * 2
        center_x = w / 2  # ось прицела иллюминатора — по центру панели

        # 2) Исходное предложение — узкая полоска под заголовком (окошко слова выше)
        src = self._fit(self.source, self._f_src, full_w * 0.72, 1)
        self.create_text(margin, px(24), text=src or "—", anchor="w",
                         fill=MUTED, font=self._f_src)

        # 3) Внутреннее окошко под прицелом: слово и перевод целиком, без обрезки
        word_src = (self.word or "—").strip() or "—"
        word_dst = (self.word_tr or "…").strip() or "…"
        f_word = tkfont.Font(font=self._f_word)
        f_arrow = tkfont.Font(font=theme.font(14, True))
        f_wtr = tkfont.Font(font=self._f_word_tr)
        pad = px(16)
        gap = px(10)
        arrow_w = f_arrow.measure("→")
        need_w = (pad + f_word.measure(word_src) + gap + arrow_w + gap
                  + f_wtr.measure(word_dst) + pad)
        # Расширяем до нужной ширины (почти на всю панель, если слово длинное)
        box_w = min(full_w, max(px(200), need_w))
        box_h = px(56)
        box_x0 = center_x - box_w / 2
        box_x1 = center_x + box_w / 2
        box_top = px(32)   # ниже строки предложения, чтобы не накрывать её
        box_bot = box_top + box_h

        # Если даже на полной ширине не влезает — чуть уменьшаем шрифт перевода слова
        word_tr_font = self._f_word_tr
        show_dst = word_dst
        if need_w > full_w:
            for size in (24, 22, 20, 18, 16):
                trial = theme.font(size, True)
                ft = tkfont.Font(font=trial)
                trial_need = (pad + f_word.measure(word_src) + gap + arrow_w + gap
                              + ft.measure(word_dst) + pad)
                if trial_need <= full_w:
                    word_tr_font = trial
                    f_wtr = ft
                    box_w = full_w
                    box_x0 = margin
                    box_x1 = margin + full_w
                    break
            else:
                word_tr_font = theme.font(16, True)
                f_wtr = tkfont.Font(font=word_tr_font)
                box_w = full_w
                box_x0 = margin
                box_x1 = margin + full_w
                avail = box_w - pad * 2 - f_word.measure(word_src) - gap * 2 - arrow_w
                show_dst = self._fit(word_dst, word_tr_font, max(avail, px(40)), 1)

        self.create_rectangle(
            box_x0, box_top, box_x1, box_bot,
            fill=blend(PANEL, AMBER, 0.10), outline=AMBER, width=2,
        )
        tick = px(6)
        self.create_line(center_x, box_top - tick, center_x, box_top, fill=AMBER, width=2)
        self.create_line(center_x, box_bot, center_x, box_bot + tick, fill=AMBER, width=2)

        mid_y = (box_top + box_bot) / 2
        # Раскладка: слово (по буквам, текущая — красная) | → | перевод
        left_x = box_x0 + pad
        right_x = box_x1 - pad
        x = left_x
        cursor = self.word_cursor
        light = theme.is_light()
        for i, ch in enumerate(word_src):
            color = self.col_on if i == cursor else CYAN
            if light and i == cursor:         # на светлом цвета букв сливаются - буква на плашке
                self.create_rectangle(x - 1, box_top + px(6), x + f_word.measure(ch) + 1, box_bot - px(6),
                                      fill=self.col_on, outline="")
                color = skinkit.readable(self.col_on)
            # уже набранные буквы слова — чуть приглушённые
            if 0 <= cursor and i < cursor:
                color = blend(CYAN, PANEL, 0.45)
            self.create_text(x, mid_y, text=ch, anchor="w",
                             fill=color, font=self._f_word)
            x += f_word.measure(ch)
        self.create_text((x + right_x - f_wtr.measure(show_dst)) / 2, mid_y, text="→", anchor="center",
                         fill=AMBER, font=theme.font(14, True))
        self.create_text(right_x, mid_y, text=show_dst, anchor="e",
                         fill=TEXT, font=word_tr_font)

        # 4) Под окошком — крупный перевод всего предложения
        sent_y = box_bot + px(8)
        sent = self._fit(self.translation, self._f_tr, full_w, 2)
        self.create_text(margin, sent_y, text=sent or "—", anchor="nw",
                         fill=TEXT, font=self._f_tr, width=full_w)
