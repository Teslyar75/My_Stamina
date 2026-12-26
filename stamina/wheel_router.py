"""Колесо мыши везде: прокручивается та область, над которой курсор.

Один глобальный обработчик (``bind_all``) ищет ближайшего прокручиваемого предка
виджета под курсором: Canvas с прокруткой, Text, Listbox, Treeview. Если область
уже упёрлась в край в эту сторону — колесо уходит выше (вложенные списки внутри
прокручиваемой страницы). Виджеты со своей привязкой колеса (масштаб картинки,
горизонтальные ленты кнопок, чат) обрабатывают его сами — роутер их не трогает.
Text/Listbox/Treeview прокручиваются своими классовыми привязками Tk, роутер
лишь передаёт колесо дальше, когда им прокручивать нечего.
"""
from __future__ import annotations

import tkinter as tk

_INSTALLED: set[str] = set()
SELF_SCROLL = ("Text", "Listbox", "Treeview")
WHEEL = ("<MouseWheel>", "<Button-4>", "<Button-5>")
PRECISE = "<TouchpadScroll>"
NOTCH = 120
_rest = 0                       # недокрученная часть щелчка


def _top(widget: tk.Misc) -> tk.Misc:
    return widget.winfo_toplevel()


def installed(widget=None) -> bool:
    """Включён ли роутер (для этого окна — если передан виджет)."""
    if widget is None:
        return bool(_INSTALLED)
    try:
        # Маркер на самом toplevel: путь "." повторяется у нового Tk() после
        # destroy(), а модульный _INSTALLED от этого не очищается.
        return bool(getattr(_top(widget), "_wheel_router_bound", False))
    except tk.TclError:
        return False


def install(root: tk.Misc) -> None:
    """Поставить глобальный обработчик колеса. Повторно на том же окне — нет-оп.

    После destroy() + нового ``tk.Tk()`` путь окна снова ".", поэтому
    смотрим маркер на виджете, а не только множество путей.
    """
    top = _top(root)
    if getattr(top, "_wheel_router_bound", False):
        return
    for seq in WHEEL:
        top.bind_all(seq, route, add="+")
    try:
        top.bind_all(PRECISE, precise, add="+")
    except tk.TclError:
        pass                      # Tk 8.6: такого события нет, всё приходит как <MouseWheel>
    top._wheel_router_bound = True
    _INSTALLED.add(str(top))


def direction(e) -> int:
    """Направление колеса: −1 вверх, 1 вниз, 0 — не колесо.

    X11 нумерует колесо по-разному: Tk 8.6 отдаёт <Button-4>/<Button-5> как
    num 4/5, а Tk 9 (с ним и Windows-сборки Tk 9) — как num 8/9. Раньше здесь
    были только 4/5, и на Tk 9 колесо на кнопках не работало вовсе —
    ни в ScrollFrame, ни в роутере, ни в лаборатории. keysym надёжнее num:
    Tk отдаёт для колеса "??", поэтому смотрим тип события.
    """
    num = getattr(e, "num", 0)
    if num in (4, 8):
        return -1
    if num in (5, 9):
        return 1
    delta = int(getattr(e, "delta", 0) or 0)
    return -1 if delta > 0 else (1 if delta < 0 else 0)


def _own_wheel(w) -> bool:
    """У виджета своя привязка колеса — он сам решает, что делать."""
    try:
        return any(w.bind(seq) for seq in WHEEL)
    except tk.TclError:
        return False


def _can_scroll(w, d: int) -> bool:
    try:
        if not getattr(w, "_is_command_scroller", False):
            cls = w.winfo_class()
            if cls not in ("Canvas",) + SELF_SCROLL:
                return False
            if cls == "Canvas" and not str(w.cget("yscrollcommand")):
                return False
        top, bot = (float(v) for v in w.yview())
    except (tk.TclError, ValueError, TypeError):
        return False
    if top <= 0.0 and bot >= 1.0:
        return False
    return top > 0.0 if d < 0 else bot < 1.0


class _CommandScroller:
    """Прокси для ползунка, прицепленного через `command=cv.yview`.

    Tkinter регистрирует его как безымянную Tcl-команду и не оставляет
    Python-ссылки на виджет, поэтому крутим через саму команду.
    """

    _is_command_scroller = True

    def __init__(self, top: tk.Misc, command: str) -> None:
        self.top, self.command = top, command

    def winfo_class(self) -> str:
        return "CommandScroller"

    def yview(self):
        return tuple(float(v) for v in self.top.tk.call(self.command))

    def yview_scroll(self, n: int, what: str) -> None:
        self.top.tk.call(self.command, "scroll", n, what)


def _via_scrollbar(w, d: int):
    """Колесо над ползунком крутит тот виджет, к которому он прицеплен."""
    try:
        cls = w.winfo_class()
    except tk.TclError:
        return None
    if cls in ("Scrollbar", "TScrollbar"):
        command = str(w.cget("command") or "").strip()
        top = w.winfo_toplevel()
        view = None
        if command.startswith("."):
            try:
                view = top.nametowidget(command.split()[0])
            except (tk.TclError, KeyError):
                view = None
        if view is None and command:
            view = _CommandScroller(top, command)
            try:
                top, bot = view.yview()
            except tk.TclError:
                view = None
            else:
                if top <= 0.0 and bot >= 1.0:
                    view = None
                elif not (top > 0.0 if d < 0 else bot < 1.0):
                    view = None
        if view is not None and _can_scroll(view, d):
            return view
    # Свои тонкие полосы (SlimBar в alt_ui) хранят владельца в .view.
    view = getattr(w, "view", None)
    canvas = getattr(view, "canvas", None)
    if canvas is not None and _can_scroll(canvas, d):
        return canvas
    return None


def target(w, d: int):
    """Ближайший предок (или сам виджет), который может прокрутиться в сторону d."""
    direct = _via_scrollbar(w, d)
    if direct is not None:
        return direct
    x = w
    while x is not None:
        if _can_scroll(x, d):
            return x
        x = getattr(x, "master", None)
    return None


def route(e):
    d = direction(e)
    w = e.widget
    if not d or not isinstance(w, tk.Misc):
        return None
    if _own_wheel(w):
        return None
    t = target(w, d)
    if t is None:
        return None
    if t is w and t.winfo_class() in SELF_SCROLL:
        return None            # Tk уже прокрутил его классовой привязкой
    try:
        if t.winfo_class() == "Canvas":
            inc = str(t.cget("yscrollincrement"))
            t.yview_scroll(d * (2 if inc not in ("", "0") else 3), "units")
        else:
            t.yview_scroll(d * 3, "units")
    except tk.TclError:
        pass
    return None


def precise(e):
    """Tk 9 шлёт <TouchpadScroll> вместо <MouseWheel>, если сдвиг не равен одному щелчку: тачпад,
    плавное колесо и обычное колесо, когда его крутят быстро. Переводим в щелчки <MouseWheel>:
    дальше работают все прежние привязки."""
    global _rest
    w = e.widget
    if not isinstance(w, tk.Misc):
        return None
    try:
        if w.bind_class(w.winfo_class(), PRECISE):
            return None           # Text, Listbox и другие прокручивают себя сами
        dy = int(w.tk.call("tk::PreciseScrollDeltas", e.delta)[1])
    except (tk.TclError, TypeError, ValueError, IndexError):
        return None
    if _rest * dy < 0:
        _rest = 0                 # повернули обратно
    _rest += dy
    steps = min(10, abs(_rest) // NOTCH)
    sign = 1 if _rest > 0 else -1
    _rest -= sign * (abs(_rest) // NOTCH) * NOTCH
    for _ in range(steps):
        try:
            w.event_generate("<MouseWheel>", delta=sign * NOTCH)
        except tk.TclError:
            break
    return None


def bind_scroll(widget, scroll=None, *, units: int = 3, add: str = ""):
    """Своя прокрутка колесом на всех платформах: MouseWheel (Windows/macOS/Tk 9)
    и Button-4/5 (X11 на Tk 8.6). scroll(d) получает направление ±1;
    по умолчанию — widget.yview_scroll(d * units, "units"). Событие не уходит дальше."""
    if scroll is None:
        def scroll(d, w=widget):
            w.yview_scroll(d * units, "units")

    def handler(e):
        d = direction(e)
        if d:
            try:
                scroll(d)
            except tk.TclError:
                pass
        return "break"

    for seq in WHEEL:
        widget.bind(seq, handler, add=add)
    return handler
