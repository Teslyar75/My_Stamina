"""Набор форм скина: чем мир отличается, кроме цвета.

В JSON скина раздел ``kit`` называет стиль каждой детали:

- ``corner``  — углы карточек и плиток (``theme.chamfer``): cut | round | square | scallop
- ``button``  — bevel | pill | plate | ribbon | bracket | plain | label
- ``panel``   — bevel | porthole | plate | page | bracket | soft | column
- ``key``     — bevel | round | typewriter | ink | wire | soft | enamel
- ``gauge``   — dial | depth | manometer | figure | meter | clock
- ``channel`` — рамка строки набора: bevel | porthole | platen | ruled | bracket | none | tape
- ``bridge``  — компоновка мостика (stamina/bridge_layouts.py): console | left | bench | page | line | calm | desk
- ``nav``     — где меню отсеков в классическом виде: top | left | bottom
- ``dash``    — чёрточки «Опытного пилота»: line | bubble | rivet | quill | bar | pebble | rule
- ``stars``   — летят ли звёзды в строке набора

Здесь только рисунок: логика, подписи и горячие клавиши у всех скинов общие.
"""
from __future__ import annotations

from stamina import theme
from stamina.theme import blend, px

DEFAULT = {"corner": "cut", "button": "bevel", "panel": "bevel", "key": "bevel", "gauge": "dial",
           "channel": "bevel", "bridge": "console", "nav": "top", "dash": "line", "stars": True}


def get(name: str):
    """Стиль детали у текущего скина; не задан — как у «Звездолёта»."""
    kit = theme._current.get("kit") or {}  # noqa: SLF001 — current() копирует словарь, а это путь отрисовки
    return kit.get(name, DEFAULT[name])


def readable(bg: str) -> str:
    """Самый контрастный цвет текста на заливке."""
    from stamina.alt_ui import contrast
    return max((theme.TEXT, theme.BG, "#FFFFFF", "#111111"), key=lambda c: contrast(c, bg))


def legible(color: str, bg: str, need: float = 4.0) -> str:
    """Цвет пальца или метки, подтянутый к цвету текста, пока не станет читаться на фоне."""
    from stamina.alt_ui import contrast
    for k in range(10):
        c = blend(color, theme.TEXT, k / 10)
        if contrast(c, bg) >= need:
            return c
    return theme.TEXT


def on_surface(color: str, bg: str, need: float) -> str:
    """Цвет, читаемый на чужой подложке: тянем к самому контрастному, пока не хватит."""
    from stamina.alt_ui import contrast
    if contrast(color, bg) >= need:
        return color
    best = readable(bg)
    for k in range(1, 10):
        c = blend(color, best, k / 10)
        if contrast(c, bg) >= need:
            return c
    return best


def rounded(x1: float, y1: float, x2: float, y2: float, r: float) -> list[float]:
    return theme.corner_points(x1, y1, x2, y2, r, "round")


# --------------------------------------------------------------------------- кнопка

def button(cv, w: int, h: int, col: str, *, enabled: bool, pressed: bool, active: bool, hover: bool,
           base: str, roomy: bool = True) -> str:
    """Нарисовать кнопку, вернуть цвет надписи. ``base`` — заливка в покое ("" — стекло)."""
    st = get("button")
    lit = active or pressed
    solid = blend(col, theme.BG, 0.12 if active else 0.3)
    if not enabled:
        fg = theme.FAINT
    elif lit and st in ("ribbon", "bracket", "label"):
        fg = readable(solid)
    elif active or hover:
        fg = theme.TEXT if hover and not active else blend(col, theme.TEXT, 0.35)
    else:
        fg = blend(col, theme.TEXT, 0.55)
    line = theme.FAINT if not enabled else col if (lit or hover) else blend(col, theme.BG, 0.5)
    tint = blend(theme.PANEL, col, 0.24 if lit else 0.12)
    fill = tint if enabled and (lit or hover) else base
    # Кнопка может стоять не на панели скина: панели читалки тёмные при любом скине, и чернила
    # «Скриптория» на них пропадали. Подпись и черту сверяем с тем, на чём они нарисованы.
    if enabled and st in ("ribbon", "bracket") and not lit:
        under = tint if hover else cv.cget("bg")
        fg, line = on_surface(fg, under, 4.5), on_surface(line, under, 1.6)

    if st == "pill":            # батискаф: капсула, у включённой — кольцо люка
        r = (h - 3) / 2
        cv.create_polygon(rounded(1, 1, w - 2, h - 2, r), fill=fill, outline=line, width=2 if active else 1)
        if active:
            cv.create_polygon(rounded(4, 4, w - 5, h - 5, r - 3), fill="", outline=blend(col, theme.PANEL, 0.45))
    elif st == "plate":         # мастерская: латунная табличка на винтах, нажатая утоплена
        cv.create_rectangle(1, 1, w - 2, h - 2, fill=fill, outline=line, width=2 if active else 1)
        cv.create_line(2, h - 3, w - 2, h - 3, fill=blend(theme.BG, line, 0.35), width=1 if lit else 3)
        r = max(1, px(1.4))
        for x in (px(5), w - px(6)) if roomy else ():
            cv.create_oval(x - r, h / 2 - r, x + r, h / 2 + r, fill=line, outline="")
    elif st == "ribbon":        # скрипторий: строка оглавления, выбранная — закладка с вырезом
        if lit and enabled:
            n = h * 0.28
            cv.create_polygon(1, 2, w - 2, 2, w - 2 - n, h / 2, w - 2, h - 2, 1, h - 2, fill=solid, outline="")
        else:
            if hover and enabled:
                cv.create_rectangle(1, 2, w - 2, h - 2, fill=tint, outline="")
            cv.create_line(px(6), h - 3, w - px(6), h - 3, fill=line)
    elif st == "bracket":       # неон: скобки терминала, включённая залита целиком
        if lit and enabled:
            cv.create_rectangle(1, 2, w - 2, h - 2, fill=solid, outline="")
        else:
            if hover and enabled:
                cv.create_rectangle(2, 2, w - 2, h - 2, fill=tint, outline="")
            k = min(px(7), h // 3)
            for x, d in ((1, k), (w - 2, -k)):
                cv.create_line(x + d, 2, x, 2, x, h - 3, x + d, h - 3, fill=line, width=1)
    elif st == "plain":         # сад: только слово на мягкой плашке, без рамки
        soft = blend(theme.BG, col, 0.24 if lit else 0.14 if hover else 0.07)
        cv.create_polygon(rounded(1, 1, w - 2, h - 2, px(7)), fill=soft if enabled else "", outline="")
        if active:
            cv.create_oval(w / 2 - px(2), h - px(6), w / 2 + px(2), h - px(2), fill=col, outline="")
    elif st == "label":         # редакция: двойная линейка, выбранная — сургуч
        cv.create_rectangle(1, 1, w - 2, h - 2, fill=solid if lit and enabled else fill, outline=line)
        cv.create_rectangle(4, 4, w - 5, h - 5, fill="", outline=blend(line, theme.PANEL, 0.55))
    return fg


# --------------------------------------------------------------------------- панель

def panel(cv, w: int, h: int, accent: str, title: str, glass: bool, title_font, title_y: float) -> None:
    """Рамка и заголовок панели (все элементы — с тегом ``frame``)."""
    st = get("panel")
    fill = "" if glass else theme.PANEL
    T = {"tags": "frame"}
    line = theme.LINE_HI
    fg = blend(accent, theme.TEXT, 0.25)
    cx = w / 2
    if st == "porthole":
        cv.create_polygon(rounded(1, 1, w - 2, h - 2, px(18)), fill=fill, outline=blend(line, theme.PANEL, 0.35),
                          width=2, **T)
        r = max(2, px(2))
        for x in (px(12), w - px(12)):
            for y in (px(12), h - px(12)):
                cv.create_oval(x - r, y - r, x + r, y + r, fill=blend(theme.PANEL, theme.AMBER, 0.6), outline="", **T)
        if title:
            cv.create_text(px(24), title_y, text=title, anchor="w", fill=fg, font=title_font, **T)
    elif st == "plate":
        cv.create_rectangle(1, 1, w - 2, h - 2, fill=fill, outline=line, width=2, **T)
        cv.create_rectangle(5, 5, w - 6, h - 6, fill="", outline=blend(line, theme.PANEL, 0.65), **T)
        r = max(2, px(2.4))
        for x in (px(9), w - px(9)):
            for y in (px(9), h - px(9)):
                cv.create_oval(x - r, y - r, x + r, y + r, fill=line, outline=theme.BG, **T)
                cv.create_line(x - r + 1, y + r - 1, x + r - 1, y - r + 1, fill=theme.BG, **T)
        if title:
            t = cv.create_text(cx, title_y, text=title, fill=theme.BG, font=title_font, **T)
            x0, y0, x1, y1 = cv.bbox(t)
            plate = cv.create_rectangle(x0 - px(10), y0 - 1, x1 + px(10), y1 + 1, fill=theme.CYAN, outline=theme.BG, **T)
            cv.itemconfigure(t, fill=readable(theme.CYAN))
            cv.tag_raise(t, plate)
    elif st == "page":
        cv.create_rectangle(1, 1, w - 2, h - 2, fill=fill, outline=blend(line, theme.PANEL, 0.3), **T)
        cv.create_line(px(8), 4, px(8), h - 5, fill=blend(theme.AMBER, theme.PANEL, 0.55), **T)     # поле листа
        if title:
            t = cv.create_text(cx, title_y, text=title, fill=theme.AMBER, font=title_font, **T)
            x0, _y0, x1, _y1 = cv.bbox(t)
            for a, b in ((px(16), x0 - px(12)), (x1 + px(12), w - px(16))):
                if b > a:
                    cv.create_line(a, title_y, b, title_y, fill=blend(line, theme.PANEL, 0.5), **T)
    elif st == "bracket":
        if fill:
            cv.create_rectangle(1, 1, w - 2, h - 2, fill=fill, outline="", **T)
        k = px(16)
        for x, dx in ((1, k), (w - 2, -k)):
            for y, dy in ((1, k), (h - 2, -k)):
                cv.create_line(x + dx, y, x, y, x, y + dy, fill=accent, width=2, **T)
        if title:
            cv.create_text(px(14), title_y, text="// " + title, anchor="w", fill=accent, font=title_font, **T)
    elif st == "soft":
        cv.create_polygon(rounded(1, 1, w - 2, h - 2, px(12)), fill=fill, outline="", **T)
        if title:
            cv.create_text(px(14), title_y, text=title, anchor="w", fill=theme.MUTED, font=title_font, **T)
    elif st == "column":
        if fill:
            cv.create_rectangle(0, 0, w, h, fill=fill, outline="", **T)
        cv.create_line(0, 2, w, 2, fill=accent, width=3, **T)
        if title:
            cv.create_text(cx, title_y, text=title, fill=fg, font=title_font, **T)
            cv.create_line(px(10), title_y + px(11), w - px(10), title_y + px(11), fill=blend(accent, theme.PANEL, 0.5), **T)
        cv.create_line(0, h - 2, w, h - 2, fill=blend(accent, theme.PANEL, 0.5), **T)


# --------------------------------------------------------------------------- клавиша

def key_shape(cv, x1, y1, x2, y2, *, grow: float = 0, **kw) -> None:
    st = get("key")
    x1, y1, x2, y2 = x1 - grow, y1 - grow, x2 + grow, y2 + grow
    h = y2 - y1
    if st == "typewriter":      # круглые клавиши пишущей машинки в латунном ободе
        cv.create_polygon(rounded(x1, y1, x2, y2, h / 2), **kw)
        if not grow and kw.get("outline"):
            cv.create_polygon(rounded(x1 + 3, y1 + 3, x2 - 3, y2 - 3, h / 2 - 3), fill="",
                              outline=blend(kw["outline"], theme.BG, 0.45), tags=kw.get("tags"))
    elif st == "round":
        cv.create_polygon(rounded(x1, y1, x2, y2, h * 0.32), **kw)
    elif st == "soft":
        cv.create_polygon(rounded(x1, y1, x2, y2, h * 0.22),
                          **{**kw, "outline": kw["outline"] if kw.get("width", 1) > 1 else ""})
    elif st == "enamel":
        cv.create_polygon(rounded(x1, y1, x2, y2, h * 0.14), **kw)
        if not grow:
            cv.create_line(x1 + h * 0.16, y1 + 3, x2 - h * 0.16, y1 + 3, fill=blend(kw["fill"] or theme.PANEL, "#FFFFFF", 0.25),
                           tags=kw.get("tags"))
    elif st == "ink":           # буквица в строке: заливка без рамки и черта пером
        cv.create_rectangle(x1, y1, x2, y2, **{**kw, "outline": kw["outline"] if grow else ""})
        if not grow:
            cv.create_line(x1, y2, x2, y2, fill=kw["outline"], width=2, tags=kw.get("tags"))
    elif st == "wire":
        cv.create_rectangle(x1, y1, x2, y2, **kw)
    else:
        cv.create_polygon(theme.corner_points(x1, y1, x2, y2, h * 0.18, "cut"), **kw)


# --------------------------------------------------------------------------- строка набора

def channel(cv, w: int, h: int, tags) -> None:
    """Рамка строки набора."""
    st = get("channel")
    T = {"tags": tags}
    line = theme.LINE_HI
    if st == "porthole":
        cv.create_polygon(rounded(1, 1, w - 2, h - 2, px(26)), fill="", outline=line, width=2, **T)
        cv.create_polygon(rounded(6, 6, w - 7, h - 7, px(22)), fill="", outline=blend(line, theme.BG, 0.65), **T)
    elif st == "platen":        # валик пишущей машинки: ручки по краям, лист между ними
        k = px(12)
        cv.create_rectangle(k, 2, w - k, h - 3, fill="", outline=line, **T)
        for x0, x1 in ((1, k), (w - k, w - 2)):
            cv.create_rectangle(x0, h * 0.3, x1, h * 0.7, fill=blend(theme.PANEL, line, 0.5), outline=line, **T)
            for i in range(1, 6):
                y = h * (0.3 + 0.4 * i / 6)
                cv.create_line(x0, y, x1, y, fill=theme.BG, **T)
    elif st == "ruled":         # разлинованный лист рукописи
        step = px(34)
        y = h / 2 + px(26)
        while y < h - px(6):
            cv.create_line(px(16), y, w - px(16), y, fill=blend(line, theme.BG2, 0.72), **T)
            y += step
        y = h / 2 + px(26) - step
        while y > px(22):
            cv.create_line(px(16), y, w - px(16), y, fill=blend(line, theme.BG2, 0.72), **T)
            y -= step
        cv.create_line(px(12), 2, px(12), h - 2, fill=blend(theme.AMBER, theme.BG2, 0.45), **T)
    elif st == "bracket":
        k = px(22)
        for x, dx in ((1, k), (w - 2, -k)):
            for y, dy in ((1, k), (h - 2, -k)):
                cv.create_line(x + dx, y, x, y, x, y + dy, fill=theme.CYAN, width=2, **T)
    elif st == "tape":          # телеграфная лента с перфорацией
        for y in (1, h - 2):
            cv.create_line(0, y, w, y, fill=line, width=2, **T)
        r = max(1, px(1.6))
        for x in range(px(10), w, px(18)):
            for y in (px(4), h - px(4)):
                cv.create_oval(x - r, y - r, x + r, y + r, fill=blend(line, theme.BG2, 0.45), outline="", **T)


# --------------------------------------------------------------------------- приборы

def speed(cv, w: int, h: int, *, value: float, vmax: float, goal, unit: str, title: str, sub: str) -> bool:
    """Скорость не циферблатом. False — у скина циферблат, рисует сам прибор."""
    st = get("gauge")
    if st not in ("depth", "figure", "meter"):
        return False
    frac = max(0.0, min(1.0, value / vmax))
    reached = goal is not None and value >= goal
    col = theme.GREEN if reached else theme.CYAN
    num = f"{int(round(value))}"
    _caption(cv, w, title, sub)
    top = px(24)
    if st == "depth":           # глубиномер: чем быстрее, тем глубже
        x, y0, y1 = w * 0.30, top + px(8), h - px(10)
        if y1 - y0 < px(30):
            return _figure(cv, w, h, num, unit, col, frac, goal, vmax)
        cv.create_line(x, y0, x, y1, fill=theme.LINE_HI, width=2)
        step = 50 if y1 - y0 > px(110) else 100
        for v in range(0, int(vmax) + 1, step):
            y = y0 + (y1 - y0) * v / vmax
            big = v % 100 == 0
            cv.create_line(x - (px(9) if big else px(5)), y, x, y, fill=theme.MUTED)
            if big:
                cv.create_text(x - px(13), y, text=str(v), anchor="e", fill=theme.MUTED, font=theme.font(8))
        if goal:
            y = y0 + (y1 - y0) * min(1, goal / vmax)
            cv.create_line(x, y, x + px(16), y, fill=theme.AMBER, width=3)
        y = y0 + (y1 - y0) * frac
        cv.create_line(x, y0, x, y, fill=col, width=px(4))
        r = px(7)
        cv.create_polygon(rounded(x - r, y - r * 0.6, x + r * 1.8, y + r * 0.6, r * 0.6), fill=theme.AMBER, outline="")
        tx = x + (w - x) / 2 + px(6)
        cv.create_text(tx, (y0 + y1) / 2 - px(4), text=num, fill=theme.TEXT, font=theme.font(24, True, mono=True))
        cv.create_text(tx, (y0 + y1) / 2 + px(20), text=unit, fill=theme.MUTED, font=theme.font(8, True))
        return True
    if st == "figure":
        return _figure(cv, w, h, num, unit, col, frac, goal, vmax)
    return _blocks(cv, w, h, num, unit, col, frac, goal / vmax if goal else None)


def accuracy(cv, w: int, h: int, *, value, title: str, sub: str, small: bool = False) -> bool:
    """Точность не кольцом. ``small`` — кольцу не хватило места: число и шкала вместо него."""
    st = "depth" if small else get("gauge")
    if st not in ("depth", "figure", "meter"):
        return False
    label = "—" if value is None else f"{value:.1f}%"
    col = theme.MUTED if value is None else theme.GREEN if value >= 96 else theme.AMBER if value >= 90 else theme.RED
    frac = max(0.0, min(1.0, (value or 0) / 100))
    _caption(cv, w, title, sub)
    if h < px(56):              # одна строка: число вместо подписи справа
        f = theme.font(12, True, mono=True)
        cv.delete("all")
        _caption(cv, w, title, "")
        cv.create_text(w - px(4), px(11), text=label, anchor="e", fill=theme.TEXT if value is not None else theme.MUTED, font=f)
        cv.create_rectangle(px(4), px(24), w - px(4), px(29), fill=blend(theme.PANEL, theme.TEXT, 0.15), outline="")
        cv.create_rectangle(px(4), px(24), px(4) + (w - px(8)) * frac, px(29), fill=col, outline="")
        return True
    if st == "depth":           # запас воздуха
        x0, x1, y = px(8), w - px(8), h * 0.72
        y = min(h - px(9), max(y, px(58)))
        cv.create_text(w / 2, (px(20) + y - px(8)) / 2, text=label, fill=theme.TEXT if value is not None else theme.MUTED,
                       font=theme.font(15, True, mono=True))
        r = px(6)
        cv.create_polygon(rounded(x0, y - r, x1, y + r, r), fill=theme.BG2, outline=theme.LINE_HI)
        if frac > 0.04:
            cv.create_polygon(rounded(x0 + 2, y - r + 2, x0 + (x1 - x0) * frac - 2, y + r - 2, r - 2), fill=col, outline="")
        return True
    if st == "figure":
        return _figure(cv, w, h, label, "", col, frac, None, 100)
    return _blocks(cv, w, h, label, "", col, frac, None)


def _caption(cv, w: int, title: str, sub: str) -> None:
    from stamina.hud import fit_text
    f = theme.font(9, True)
    t = cv.create_text(px(4), px(4), text=title, anchor="nw", fill=blend(theme.CYAN, theme.TEXT, 0.3), font=f)
    if sub:
        used = cv.bbox(t)[2] + px(8)
        fs = theme.font(8)
        cv.create_text(w - px(4), px(5), text=fit_text(fs, sub, int(w - used - px(4))), anchor="ne",
                       fill=theme.MUTED, font=fs)


def _figure(cv, w, h, num, unit, col, frac, goal, vmax) -> bool:
    """Рукописная запись на полях: крупное число и тонкая черта под ним."""
    y = h * 0.52
    size = 26 if h > px(96) else 18
    t = cv.create_text(w / 2, y, text=num, fill=theme.TEXT, font=theme.font(size, True))
    x0, x1, yl = w * 0.16, w * 0.84, cv.bbox(t)[3] + px(3)
    cv.create_line(x0, yl, x1, yl, fill=blend(theme.LINE, theme.PANEL, 0.55))
    if frac > 0:
        cv.create_line(x0, yl, x0 + (x1 - x0) * frac, yl, fill=col, width=px(2))
    if goal:
        gx = x0 + (x1 - x0) * min(1, goal / vmax)
        cv.create_line(gx, yl - px(4), gx, yl + px(4), fill=theme.AMBER, width=2)
    if unit:
        cv.create_text(w / 2, yl + px(9), text=unit, fill=theme.MUTED, font=theme.font(8, True))
    return True


def _blocks(cv, w, h, num, unit, col, frac, goal) -> bool:
    cv.create_text(px(6), h * 0.5, text=num, anchor="w", fill=col, font=theme.font(24, True, mono=True))
    if unit:
        cv.create_text(w - px(6), h * 0.5, text=unit, anchor="e", fill=theme.MUTED, font=theme.font(8, True))
    n, gap = 24, px(2)
    x0, y0, y1 = px(6), h * 0.72, h * 0.72 + px(9)
    bw = (w - 2 * x0 - gap * (n - 1)) / n
    for i in range(n):
        x = x0 + i * (bw + gap)
        on = (i + 0.5) / n <= frac
        cv.create_rectangle(x, y0, x + bw, y1, fill=col if on else blend(theme.PANEL, theme.CYAN, 0.12), outline="")
    if goal:
        gx = x0 + (w - 2 * x0) * min(1, goal)
        cv.create_line(gx, y0 - px(4), gx, y1 + px(4), fill=theme.AMBER, width=2)
    return True


def dial_face() -> dict | None:
    """Циферблат с собственным лицом: манометр мастерской, часы редакции. None — приборная шкала."""
    st = get("gauge")
    if st == "manometer":
        return {"face": blend(theme.TEXT, theme.PANEL, 0.12), "ink": "#2b1a0e", "rim": theme.CYAN, "hand": "#8c1f14",
                "track": blend(theme.TEXT, theme.PANEL, 0.35)}
    if st == "clock":
        return {"face": "#efe7d4", "ink": "#1d1d1b", "rim": theme.CYAN, "hand": "#1d1d1b", "track": "#d8cdb2"}
    return None
