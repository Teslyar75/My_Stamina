"""Альтернативный вид интерфейса — «Пульт-кабина» (ALT UI).

Классический вид (шапка со всеми зонами и кнопками) не меняется и остаётся
по умолчанию. Альтернативный вид включается в «НАСТРОЙКИ → СКИНЫ → Вид
интерфейса» (ключ ``ui_layout`` = ``"alt"`` в settings.json пилота) и
перестраивает только РАМУ корабля:

* шапка — логотип, крупное имя текущего отсека, ОРИОН, «?», ПРИБОРЫ, звание, часы;
* слева — док отсеков (вертикальная панель зон, сворачивается до значков);
* «ПРИБОРЫ» (F8) — выдвижная полка: звук, экран, слайды, мини-приёмник;
* подменю Мостика — в строке пути, только когда пилот в Мостике;
* антураж — орнаментальные полосы и приборы, нарисованные кодом по профилю скина.

Раскладка отделена от темы: профиль (``starship`` / ``steampunk`` / ``generic``)
даёт значки, подписи и рисунок орнамента, а цвета берутся только токенами
текущего скина (``theme.*`` + ``blend``). Новый скин получает свой профиль
полем ``"alt_ui": {"profile": "..."}`` в ``stamina/themes/<id>.json``;
без него — ``generic``. Все атрибуты, которые кабина ждёт от шапки
(``btn_sound``, ``btn_screen``, ``btn_slides``, ``btn_orion``, ``btn_help``,
``rank_label``, ``clock``, ``nav_buttons``, ``nav_strip``, ``subnav``,
``subnav_buttons``, ``_mini_row``, ``crumbs``, ``crumb_path``), создаются и здесь —
поэтому ни одна функция и горячая клавиша не теряется.

Правила из docs/HANG_100_CPU_2026-10-20.md соблюдены: рисунки перерисовываются
только при реальной смене размера, без ``update_idletasks()`` и без анимаций.
"""

from __future__ import annotations

import math
import random
import sys
import os
import tkinter as tk

from stamina import monitors
from pathlib import Path

from stamina import nav, theme
from stamina.hud import HudButton, fit_text
from stamina.i18n import t as tr_
from stamina.theme import blend, chamfer, px

LAYOUTS = ("classic", "alt", "experienced")
DEFAULT_LAYOUT = "classic"

# Профили антуража. Подписи — ключи i18n (переводятся при сборке).
PROFILES: dict[str, dict] = {
    "starship": {
        "glyphs": {"bridge": "◈", "english": "Ⓐ", "languages": "🌐", "speedread": "»", "lounge": "◐",
                   "radio": "≋", "comm": "✉", "docs": "✎", "orion": "✦", "lab": "✧", "terraformer": "⌬", "shop": "⊞", "settings": "⚙"},
        "subtitle": tr_("БОРТОВОЙ КОМПЬЮТЕР · ОТСЕКИ КОРАБЛЯ"),
        "rail": tr_("ОТСЕКИ"),
        "drawer": tr_("ПРИБОРЫ"),
        "gauge": tr_("РАДАР"),
    },
    "steampunk": {
        "glyphs": {"bridge": "⚙", "english": "Æ", "languages": "🌐", "speedread": "§", "lounge": "☕",
                   "radio": "☊", "comm": "✉", "docs": "✒", "orion": "☉", "lab": "✧", "terraformer": "⌬", "shop": "⊞", "settings": "⚒"},
        "subtitle": tr_("МАСТЕРСКАЯ ИЗОБРЕТАТЕЛЯ · СМОТРОВЫЕ СТЁКЛА"),
        "rail": tr_("РЫЧАГИ"),
        "drawer": tr_("МАНОМЕТРЫ"),
        "gauge": tr_("ДАВЛЕНИЕ"),
    },
    "bathyscaphe": {
        "glyphs": {"bridge": "⚓", "english": "Ⓐ", "languages": "🌐", "speedread": "»", "lounge": "◐",
                   "radio": "◉", "comm": "✉", "docs": "✎", "orion": "✦", "lab": "✧", "terraformer": "⌬", "shop": "⊞", "settings": "⚙"},
        "subtitle": tr_("ПУЛЬТ ПИЛОТА"),
        "rail": tr_("ОТСЕКИ"),
        "drawer": tr_("ПРИБОРЫ"),
        "gauge": "",
    },
    "neon_city": {
        "glyphs": {"bridge": "◢", "english": "Ⓐ", "languages": "🌐", "speedread": "⚡", "lounge": "☾",
                   "radio": "≋", "comm": "✉", "docs": "✎", "orion": "✦", "lab": "✧", "terraformer": "⌬", "shop": "⊞", "settings": "⚙"},
        "subtitle": tr_("ПУЛЬТ ПИЛОТА"),
        "rail": tr_("ОТСЕКИ"),
        "drawer": tr_("ПРИБОРЫ"),
        "gauge": "",
    },
    "old_england": {
        "glyphs": {"bridge": "♔", "english": "Æ", "languages": "🌐", "speedread": "§", "lounge": "☕",
                   "radio": "☎", "comm": "✉", "docs": "✒", "orion": "✠", "lab": "✧", "terraformer": "⌬", "shop": "⊞", "settings": "⚒"},
        "subtitle": tr_("ПУЛЬТ ПИЛОТА"),
        "rail": tr_("ОТСЕКИ"),
        "drawer": tr_("ПРИБОРЫ"),
        "gauge": "",
    },
    "scriptorium": {
        "glyphs": {"bridge": "✠", "english": "Ⓐ", "languages": "🌐", "speedread": "¶", "lounge": "❦",
                   "radio": "♪", "comm": "✒", "docs": "✍", "orion": "☩", "lab": "✧", "terraformer": "⌬", "shop": "⊞", "settings": "⚙"},
        "subtitle": tr_("ПУЛЬТ ПИЛОТА"),
        "rail": tr_("ОТСЕКИ"),
        "drawer": tr_("ПРИБОРЫ"),
        "gauge": "",
    },
    "zen_garden": {
        "glyphs": {"bridge": "◯", "english": "Ⓐ", "languages": "🌐", "speedread": "»", "lounge": "☯",
                   "radio": "≋", "comm": "✉", "docs": "✎", "orion": "✿", "lab": "✧", "terraformer": "⌬", "shop": "⊞", "settings": "⚙"},
        "subtitle": tr_("ПУЛЬТ ПИЛОТА"),
        "rail": tr_("ОТСЕКИ"),
        "drawer": tr_("ПРИБОРЫ"),
        "gauge": "",
    },
    "generic": {
        "glyphs": {"bridge": "▣", "english": "A", "languages": "🌐", "speedread": "»", "lounge": "◐",
                   "radio": "≋", "comm": "✉", "docs": "✎", "orion": "✦", "lab": "✧", "terraformer": "⌬", "shop": "⊞", "settings": "⚙"},
        "subtitle": tr_("ПУЛЬТ ПИЛОТА"),
        "rail": tr_("ОТСЕКИ"),
        "drawer": tr_("ПРИБОРЫ"),
        "gauge": "",
    },
}

SKIN_PROFILE = {"spaceship": "starship", "steampunk": "steampunk", "bathyscaphe": "bathyscaphe", "neon_city": "neon_city", "old_england": "old_england", "scriptorium": "scriptorium", "zen_garden": "zen_garden"}

RAIL_WIDE, RAIL_NARROW = 178, 50


def base_layout(settings: dict | None) -> str:
    """Вид под оболочкой: classic | alt. Всё незнакомое — классический."""
    return "alt" if (settings or {}).get("ui_layout") == "alt" else DEFAULT_LAYOUT


def shell_on(settings: dict | None) -> bool:
    """Надета ли оболочка «Опытный пилот». До 12.2026 она была третьим видом
    (``ui_layout = "experienced"``) — такие профили читаем как «классика + оболочка»."""
    st = settings or {}
    return bool(st.get("pilot_shell")) or st.get("ui_layout") == "experienced"


def set_base(settings: dict, key: str) -> None:
    """Выбрать вид; оболочка остаётся как была."""
    settings["pilot_shell"] = shell_on(settings)
    settings["ui_layout"] = key if key == "alt" else DEFAULT_LAYOUT


def set_shell(settings: dict, on: bool) -> None:
    """Надеть или снять оболочку; скин и вид под ней не меняются."""
    settings["ui_layout"] = base_layout(settings)
    settings["pilot_shell"] = bool(on)


def layout_of(settings: dict | None) -> str:
    """Какую раму собирать: оболочка пилота ложится поверх любого вида."""
    return "experienced" if shell_on(settings) else base_layout(settings)


def is_alt_like(settings: dict | None) -> bool:
    """Виды с прокруткой содержимого (пульт-кабина, оболочка пилота)."""
    return layout_of(settings) in ("alt", "experienced")


def profile_id(skin_id: str | None = None, data: dict | None = None) -> str:
    """Профиль антуража скина: поле alt_ui.profile в JSON скина, иначе по id, иначе generic."""
    if data is None and skin_id is None:
        try:
            data = theme.current()
        except Exception:  # noqa: BLE001
            data = {}
    p = ((data or {}).get("alt_ui") or {}).get("profile")
    if p in PROFILES:
        return p
    sid = skin_id or (data or {}).get("id") or theme.theme_id()
    return SKIN_PROFILE.get(sid, "generic")


def glyph(profile: str, zone: str) -> str:
    return PROFILES.get(profile, PROFILES["generic"])["glyphs"].get(zone, "•")


def _lum(c: str) -> float:
    c = c.lstrip("#")
    v = [int(c[i:i + 2], 16) / 255 for i in (0, 2, 4)]
    v = [x / 12.92 if x <= 0.03928 else ((x + 0.055) / 1.055) ** 2.4 for x in v]
    return 0.2126 * v[0] + 0.7152 * v[1] + 0.0722 * v[2]


def contrast(a: str, b: str) -> float:
    la, lb = sorted((_lum(a), _lum(b)), reverse=True)
    return (la + 0.05) / (lb + 0.05)


class OverviewButton(HudButton):
    """«ОБЗОР ▾» - своя мягкая заливка акцентом скина (не как текст заголовка),
    срезанные углы как у остальных кнопок скина, тонкая рамка; текст ≥ 4.5:1 к заливке."""

    def colors(self) -> tuple[str, str, str]:
        k = 0.46 if self._pressed else 0.36 if (self._hover or self._focus) else 0.26
        fill = blend(theme.PANEL, self.color, k)
        outline = blend(self.color, theme.PANEL, 0.35)
        fg = max((theme.TEXT, "#FFFFFF", theme.BG), key=lambda c: contrast(c, fill))
        return fill, outline, fg

    def _draw(self) -> None:
        w, h = self.winfo_width(), self.winfo_height()
        state = (w, h, self._text, self._pressed, self._hover, self._focus, self.color, "ov")
        if state == getattr(self, "_last_draw", None) and self.find_all():
            return
        self.delete("all")
        if w < 4 or h < 4:
            self._last_draw = None
            return
        fill, outline, fg = self.colors()
        c = min(px(8), h // 3)          # тот же срез углов, что у кнопок шапки (ОРИОН, СЛАЙДЫ)
        self.create_polygon(chamfer(1, 1, w - 2, h - 2, c), fill=fill, outline=outline, width=1)
        if self._hover or self._focus:
            self.create_line(1 + c, 1, 1 + c + px(14), 1, fill=self.color, width=3)
        self.create_text(w / 2, h / 2, text=fit_text(self._font, self._text, w - px(14)), fill=fg, font=self._font)
        self._last_draw = state


# ---------------------------------------------------------------------------
# Кнопка дока отсеков
# ---------------------------------------------------------------------------

class AltNavButton(HudButton):
    """Кнопка зоны в доке. Тот же контракт, что у HudButton; другой рисунок.

    starship — приборный отсек: тёмная плита со срезом, индикатор-светодиод слева;
    steampunk — латунная табличка с заклёпками и бумажным ярлыком;
    generic — обычная кнопка скина.
    """

    def __init__(self, master, text: str, command=None, *, profile: str = "generic",
                 glyph_char: str = "•", **kw) -> None:
        self.profile = profile
        self.glyph = glyph_char
        self.title = text
        self.narrow = False
        super().__init__(master, f"{glyph_char}  {text}", command, **kw)

    def set_narrow(self, narrow: bool) -> None:
        self.narrow = narrow
        self.set_text(self.glyph if narrow else f"{self.glyph}  {self.title}")

    def _draw(self) -> None:  # noqa: C901 — три рисунка в одном месте нагляднее
        if self.profile == "generic":
            return super()._draw()
        w, h = self.winfo_width(), self.winfo_height()
        state = (w, h, self._text, self._enabled, self._pressed, self._active,
                 self._hover, self._focus, self.color, self.profile)
        if state == getattr(self, "_last_draw", None) and self.find_all():
            return
        self.delete("all")
        if w < 4 or h < 4:
            self._last_draw = None
            return
        col = self.color
        lit = self._active or self._hover or self._pressed
        nav_fn = getattr(self, f"_nav_{self.profile}", None)   # свой рисунок скина (батискаф, неон…)
        if nav_fn is not None:
            fg, x0 = nav_fn(w, h, col, lit)
        elif self.profile == "starship":
            c = min(px(10), h // 3)
            fill = blend(theme.PANEL, col, 0.22 if self._active else 0.10 if self._hover else 0.0)
            self.create_polygon(chamfer(1, 1, w - 2, h - 2, c), fill=fill,
                                outline=col if lit else theme.LINE, width=2 if self._active else 1)
            # светодиод отсека: зелёный — вы здесь, циан — в ожидании, тусклый — спит
            r = px(4)
            cx, cy = px(12), h / 2
            led = theme.GREEN if self._active else col if self._hover else blend(col, theme.BG, 0.6)
            self.create_oval(cx - r, cy - r, cx + r, cy + r, fill=led, outline="")
            if self._active:
                self.create_oval(cx - r * 2, cy - r * 2, cx + r * 2, cy + r * 2, outline=blend(led, theme.BG, 0.5))
                self.create_line(w - px(6), px(6), w - px(6), h - px(6), fill=col, width=3)
            fg = theme.TEXT if lit else blend(col, theme.TEXT, 0.45)
            x0 = px(24)
        else:  # steampunk
            brass = blend(theme.PANEL, theme.AMBER, 0.42 if self._active else 0.26 if self._hover else 0.16)
            self.create_rectangle(1, 1, w - 2, h - 2, fill=brass, outline=theme.LINE_HI if lit else theme.LINE,
                                  width=2)
            rr = max(2, px(2))
            for (x, y) in ((px(5), px(5)), (w - px(6), px(5)), (px(5), h - px(6)), (w - px(6), h - px(6))):
                self.create_oval(x - rr, y - rr, x + rr, y + rr, fill=theme.LINE_HI, outline=theme.BG)
            if not self.narrow and w > px(80):   # бумажный ярлык под надпись
                self.create_rectangle(px(28), px(6), w - px(12), h - px(6),
                                      fill=blend(brass, theme.TEXT, 0.10), outline=blend(brass, theme.BG, 0.4))
            # «рычаг»: вверх — отсек открыт
            lx = px(16)
            self.create_line(lx, h - px(8), lx + (0 if self._active else px(5)), px(8),
                             fill=theme.TEXT if self._active else theme.MUTED, width=3)
            self.create_oval(lx - px(3), h - px(11), lx + px(3), h - px(5), fill=theme.LINE_HI, outline="")
            fg = theme.TEXT
            x0 = px(30)
        if self.narrow:
            self.create_text(w / 2 + (px(4) if self.profile == "starship" else px(6)), h / 2,
                             text=self.glyph, fill=fg, font=self._font)
        else:
            self.create_text(x0 + px(4), h / 2, anchor="w",
                             text=fit_text(self._font, self._text, w - x0 - px(14)), fill=fg, font=self._font)
        if self._focus:
            k = min(px(8), h // 2)
            for (x, y, dx, dy) in ((2, 2, 1, 1), (w - 3, 2, -1, 1), (2, h - 3, 1, -1), (w - 3, h - 3, -1, -1)):
                self.create_line(x, y + dy * k, x, y, x + dx * k, y, fill=theme.AMBER, width=2)
        self._last_draw = state


    def _nav_bathyscaphe(self, w, h, col, lit):
        """Батискаф: скруглённая панель с заклёпками и иллюминатором отсека слева."""
        fill = blend(theme.PANEL, col, 0.24 if self._active else 0.12 if self._hover else 0.0)
        brass = blend(theme.PANEL, theme.AMBER, 0.55)
        rrect(self, 1, 1, w - 2, h - 2, px(9), fill=fill, outline=col if lit else theme.CYAN_DIM,
              width=2 if self._active else 1)
        rr = max(1, px(1))
        for (x, y) in ((px(6), px(5)), (w - px(7), px(5)), (px(6), h - px(6)), (w - px(7), h - px(6))):
            self.create_oval(x - rr, y - rr, x + rr, y + rr, fill=brass, outline="")
        r, cx, cy = px(8), px(16), h / 2
        self.create_oval(cx - r, cy - r, cx + r, cy + r, fill=blend(theme.BG, col, 0.5 if self._active else 0.15),
                         outline=brass, width=2)
        if self._active:
            self.create_arc(cx - r * 0.6, cy - r * 0.6, cx + r * 0.6, cy + r * 0.6, start=100, extent=70,
                            style="arc", outline=theme.TEXT)
        return (theme.TEXT if lit else blend(col, theme.TEXT, 0.5)), px(28)

    def _nav_neon_city(self, w, h, col, lit):
        """Неон-Сити: тёмная плашка со срезами, контур — светящаяся трубка; активная горит маджентой."""
        c = min(px(10), h // 3)
        pts = chamfer(px(3), px(3), w - px(4), h - px(4), c)
        tube = theme.LINE if self._active else theme.CYAN if lit else blend(theme.BG, theme.CYAN, 0.45)
        self.create_polygon(pts, fill=blend(theme.BG, tube, 0.12 if self._active else 0.04), outline="")
        for k, wd in ((0.25, px(5)), (0.55, px(3)), (1.0, 1)):
            if k < 1.0 and not (self._active or lit):
                continue
            self.create_polygon(pts, fill="", outline=blend(theme.BG, tube, k), width=wd)
        cx, cy = px(14), h / 2
        self.create_line(cx, cy - px(7), cx, cy + px(7), fill=theme.AMBER if self._active else tube, width=2)
        return (theme.TEXT if lit else blend(theme.CYAN, theme.TEXT, 0.4)), px(24)

    def _nav_old_england(self, w, h, col, lit):
        """Старая Англия: плашка цвета бутылочного сукна с золотой гравировкой;
        активная — гвардейский красный с золотым кантом и короной-ромбом."""
        gold, red, navy = "#c9a24a", "#b3202c", "#1f2c66"
        fill = red if self._active else blend(theme.BG, navy, 0.55 if lit else 0.35)
        self.create_rectangle(px(3), px(3), w - px(4), h - px(4), fill=fill,
                              outline=gold if (self._active or lit) else blend(theme.BG, gold, 0.5))
        self.create_rectangle(px(5), px(5), w - px(6), h - px(6), fill="", outline=blend(fill, gold, 0.4))
        cx, cy, r = px(14), h / 2, px(5)
        self.create_polygon(cx, cy - r, cx + r, cy, cx, cy + r, cx - r, cy, fill=gold, outline="")
        return ("white" if self._active else gold if lit else blend(theme.TEXT, gold, 0.4)), px(24)

    def _nav_scriptorium(self, w, h, col, lit):
        """Скрипторий: строка рукописи — пергаментная плашка, охристая рубрика-буквица слева;
        активная — с золотой рамкой."""
        parch, ink, red, gold = "#d9c69a", "#3a2a1a", "#875240", "#b89b62"
        fill = blend(theme.BG, parch, 0.28 if self._active else 0.16 if lit else 0.08)
        self.create_rectangle(px(3), px(3), w - px(4), h - px(4), fill=fill,
                              outline=gold if self._active else blend(theme.BG, ink if not lit else gold, 0.6))
        s = min(h - px(10), px(18))
        self.create_rectangle(px(6), h / 2 - s / 2, px(6) + s, h / 2 + s / 2,
                              fill=red if (self._active or lit) else blend(theme.BG, red, 0.5), outline=gold)
        return (theme.TEXT if lit else blend(theme.TEXT, parch, 0.3)), px(10) + s

    def _nav_zen_garden(self, w, h, col, lit):
        """Сад дзен: скруглённая плашка рисовой бумаги; слева круг-энсо, активная — с глиняной печатью."""
        paper = blend(theme.BG, "#e8e0cc", 0.25 if self._active else 0.14 if lit else 0.07)
        rrect(self, px(3), px(3), w - px(4), h - px(4), px(8), fill=paper,
              outline=blend(theme.BG, "#1c1c1a" if not lit else theme.TEXT, 0.5))
        r = min(px(7), h / 3)
        cx, cy = px(14), h / 2
        if self._active:
            self.create_rectangle(cx - r, cy - r, cx + r, cy + r, fill="#94664c", outline="")
        else:
            self.create_arc(cx - r, cy - r, cx + r, cy + r, start=100, extent=310, style="arc",
                            outline=theme.TEXT if lit else blend(theme.BG, theme.TEXT, 0.5), width=2)
        return (theme.TEXT if lit else blend(theme.BG, theme.TEXT, 0.7)), px(26)

# ---------------------------------------------------------------------------
# Орнамент и приборы (рисуются кодом — без чужих картинок)
# ---------------------------------------------------------------------------

class OrnamentBand(tk.Canvas):
    """Полоса антуража. Перерисовка — только при смене размера (без шторма событий)."""

    def __init__(self, master, profile: str, kind: str = "top", height: int = 12) -> None:
        super().__init__(master, bg=theme.BG, highlightthickness=0, height=px(height))
        self.living_skip = True
        self.profile = profile
        self.kind = kind
        self._size = None
        self.bind("<Configure>", self._on_size)

    def _on_size(self, e) -> None:
        size = (int(e.width), int(e.height))
        if size == self._size:
            return
        self._size = size
        self.redraw(*size)

    def redraw(self, w: int, h: int) -> None:
        self.delete("all")
        getattr(self, f"_draw_{self.profile}", self._draw_generic)(w, h)

    def _draw_generic(self, w: int, h: int) -> None:
        y = h // 2
        self.create_line(0, y, w, y, fill=theme.LINE)
        self.create_line(0, y, px(220), y, fill=theme.CYAN, width=2)
        self.create_line(w - px(140), y, w, y, fill=theme.AMBER, width=2)

    def _draw_starship(self, w: int, h: int) -> None:
        rnd = random.Random(7 if self.kind == "top" else 11)   # звёзды стоят на месте
        for _ in range(max(10, w // 14)):
            x, y = rnd.randrange(0, max(1, w)), rnd.randrange(0, max(1, h))
            b = rnd.random()
            col = theme.TEXT if b > 0.93 else theme.CYAN_DIM if b > 0.6 else theme.FAINT
            self.create_rectangle(x, y, x + 1, y + 1, fill=col, outline="")
        if self.kind == "top":
            # обшивка: сегменты корпуса со срезанными углами и бортовые огни
            seg = px(120)
            y0, y1 = h - px(5), h - 1
            for i, x in enumerate(range(px(6), w - px(6), seg)):
                self.create_polygon(chamfer(x, y0, min(x + seg - px(8), w - px(6)), y1, px(3)),
                                    fill=theme.PANEL, outline=theme.LINE)
                if i % 3 == 1:
                    self.create_rectangle(x + seg // 2, y0 + 1, x + seg // 2 + px(6), y1 - 1,
                                          fill=theme.AMBER if i % 2 else theme.GREEN, outline="")
        else:
            y = px(3)
            self.create_line(0, y, w, y, fill=theme.LINE)
            self.create_line(0, y, px(300), y, fill=theme.CYAN, width=2)
            for i in range(0, w, px(24)):   # шкала прицела
                self.create_line(i, y, i, y + (px(5) if (i // px(24)) % 5 == 0 else px(2)), fill=theme.CYAN_DIM)
            self.create_line(w - px(180), y, w, y, fill=theme.AMBER, width=2)

    def _draw_steampunk(self, w: int, h: int) -> None:
        brass = blend(theme.PANEL, theme.AMBER, 0.30)
        if self.kind == "top":
            self.create_rectangle(0, 0, w, h, fill=brass, outline="")
            self.create_line(0, 1, w, 1, fill=theme.LINE_HI)
            self.create_line(0, h - 1, w, h - 1, fill=theme.BG)
            r = max(2, px(2))
            for x in range(px(10), w, px(26)):   # ряд заклёпок
                self.create_oval(x - r, h / 2 - r, x + r, h / 2 + r, fill=theme.LINE_HI, outline=theme.BG)
        else:
            # паропровод с вентилями
            y = h / 2
            self.create_line(0, y, w, y, fill=theme.CYAN_DIM, width=max(3, px(5)))
            self.create_line(0, y - px(2), w, y - px(2), fill=theme.LINE_HI)
            for x in range(px(140), w, px(260)):
                rr = px(5)
                self.create_rectangle(x - px(3), y - rr - px(1), x + px(3), y + rr + px(1), fill=brass, outline=theme.BG)
                self.create_oval(x - rr, y - rr, x + rr, y + rr, outline=theme.RED, width=2)


    def _draw_bathyscaphe(self, w: int, h: int) -> None:
        """Батискаф: сверху клёпаный борт с пузырьками, снизу трубопровод балласта."""
        hull = blend(theme.BG, theme.PANEL, 0.8)
        brass = blend(theme.PANEL, theme.AMBER, 0.5)
        rnd = random.Random(5 if self.kind == "top" else 9)
        if self.kind == "top":
            self.create_rectangle(0, 0, w, h, fill=hull, outline="")
            self.create_line(0, h - 1, w, h - 1, fill=brass, width=2)
            r = max(2, px(2))
            for x in range(px(12), w, px(30)):
                self.create_oval(x - r, h / 2 - r, x + r, h / 2 + r, fill=brass, outline=theme.BG)
            for _ in range(max(6, w // 60)):   # пузырьки
                x, y, b = rnd.randrange(0, max(1, w)), rnd.randrange(1, max(2, h - 2)), rnd.choice((1, 2, 2, 3))
                self.create_oval(x - b, y - b, x + b, y + b, outline=blend(theme.CYAN, hull, 0.4))
        else:
            y = h / 2
            self.create_line(0, y, w, y, fill=blend(theme.BG, theme.CYAN, 0.35), width=max(3, px(5)))
            self.create_line(0, y - px(2), w, y - px(2), fill=theme.CYAN)
            for x in range(px(120), w, px(240)):   # вентили-штурвалы
                rr = px(5)
                self.create_oval(x - rr, y - rr, x + rr, y + rr, outline=brass, width=2)
                self.create_line(x - rr, y, x + rr, y, fill=brass)
                self.create_line(x, y - rr, x, y + rr, fill=brass)

    def _draw_neon_city(self, w: int, h: int) -> None:
        """Неон-Сити: сверху силуэт ночных крыш с огнями окон, снизу двойная неоновая трубка."""
        rnd = random.Random(13 if self.kind == "top" else 17)
        if self.kind == "top":
            x = 0
            while x < w:
                bw, bh = rnd.randint(px(18), px(60)), rnd.randint(max(2, h // 3), max(3, h - 2))
                self.create_rectangle(x, h - bh, x + bw, h, fill=blend(theme.BG, theme.PANEL, 0.9), outline="")
                for _ in range(rnd.randint(0, 3)):
                    wx = x + rnd.randint(2, max(3, bw - 4))
                    wy = h - rnd.randint(2, max(3, bh - 1))
                    self.create_rectangle(wx, wy, wx + 2, wy + 1, fill=rnd.choice((theme.CYAN, theme.LINE, theme.AMBER)),
                                          outline="")
                x += bw + rnd.randint(0, px(4))
            glow_line(self, (0, h - 1, w, h - 1), theme.LINE, 1)
        else:
            glow_line(self, (0, h * 0.35, w, h * 0.35), theme.LINE, 2)
            glow_line(self, (0, h * 0.8, w, h * 0.8), theme.CYAN, 1)

    def _draw_old_england(self, w: int, h: int) -> None:
        """Старая Англия: полковая лента (синий-красный-синий) с золотой каймой и розетками."""
        gold, red, navy = "#c9a24a", "#b3202c", "#1f2c66"
        t = h / 3
        self.create_rectangle(0, 0, w, h, fill=navy, outline="")
        self.create_rectangle(0, t, w, h - t, fill=red, outline="")
        self.create_line(0, 1, w, 1, fill=gold)
        self.create_line(0, h - 1, w, h - 1, fill=gold)
        for x in range(px(40), w, px(160)):
            self.create_oval(x - t, h / 2 - t, x + t, h / 2 + t, fill=gold, outline=navy)

    def _draw_scriptorium(self, w: int, h: int) -> None:
        """Скрипторий: виноградная лоза — волнистый стебель с листьями и золотыми ягодами."""
        ink, red, gold, leaf = "#3a2a1a", "#875240", "#b89b62", "#7a8560"
        self.create_rectangle(0, 0, w, h, fill=blend(theme.BG, "#d9c69a", 0.12), outline="")
        pts = []
        for x in range(0, w + px(8), px(8)):
            pts += [x, h / 2 + math.sin(x / px(22)) * h * 0.25]
        if len(pts) >= 4:
            self.create_line(pts, fill=blend(ink, gold, 0.4), width=2, smooth=True)
        for i, x in enumerate(range(px(20), w, px(44))):
            y = h / 2 + math.sin(x / px(22)) * h * 0.25
            if i % 3 == 2:
                self.create_oval(x - 2, y - 2, x + 2, y + 2, fill=gold, outline=red)
            else:
                d = -1 if i % 2 else 1
                self.create_oval(x - 3, y + d * 2, x + 4, y + d * 6, fill=leaf, outline="")

    def _draw_zen_garden(self, w: int, h: int) -> None:
        """Сад дзен: граблями расчёсанный песок — волнистые параллельные линии, камень и энсо."""
        sand = blend(theme.BG, "#d8cfb8", 0.25)
        self.create_rectangle(0, 0, w, h, fill=sand, outline="")
        for k in range(1, 4):
            y0 = h * k / 4
            pts = []
            for x in range(0, w + px(10), px(10)):
                pts += [x, y0 + math.sin(x / px(40)) * h * 0.06]
            if len(pts) >= 4:
                self.create_line(pts, fill=blend(sand, "#ffffff", 0.35), smooth=True)
        r = h * 0.4
        for cx in range(px(120), w, px(420)):
            self.create_arc(cx - r, h / 2 - r, cx + r, h / 2 + r, start=110, extent=320, style="arc",
                            outline=blend(sand, "#1c1c1a", 0.7), width=max(2, int(h / 8)))

def rrect(c: tk.Canvas, x0: float, y0: float, x1: float, y1: float, r: float, **kw) -> int:
    """Прямоугольник со скруглёнными углами (сглаженный многоугольник)."""
    r = max(1.0, min(r, (x1 - x0) / 2, (y1 - y0) / 2))
    pts = [x0 + r, y0, x1 - r, y0, x1, y0, x1, y0 + r, x1, y1 - r, x1, y1, x1 - r, y1, x0 + r, y1,
           x0, y1, x0, y1 - r, x0, y0 + r, x0, y0]
    return c.create_polygon(pts, smooth=True, **kw)


def glow_line(c: tk.Canvas, coords, col: str, width: int = 2) -> None:
    """Неоновая линия: широкий тусклый ореол, средний слой, яркая сердцевина."""
    for k, wd in ((0.22, width + px(5)), (0.5, width + px(2)), (1.0, width)):
        c.create_line(*coords, fill=blend(theme.BG, col, k), width=wd, capstyle="round")


def draw_gear(c: tk.Canvas, cx: float, cy: float, r: float, teeth: int, fill: str, outline: str,
              angle: float = 0.0) -> None:
    pts = []
    for i in range(teeth * 2):
        a = angle + math.pi * i / teeth
        rr = r if i % 2 == 0 else r * 0.78
        pts += [cx + rr * math.cos(a), cy + rr * math.sin(a)]
    c.create_polygon(pts, fill=fill, outline=outline)
    c.create_oval(cx - r * 0.28, cy - r * 0.28, cx + r * 0.28, cy + r * 0.28, fill=theme.BG, outline=outline)


class GaugeCanvas(tk.Canvas):
    """Прибор внизу дока: радар (Звездолёт) или манометр с шестернями (Стимпанк).

    Статичный рисунок — он про атмосферу, а не про данные; на CPU не влияет.
    """

    def __init__(self, master, profile: str, size: int = 150) -> None:
        super().__init__(master, bg=master["bg"], highlightthickness=0, width=px(size), height=px(size))
        self.living_skip = True
        self.profile = profile
        self._size = None
        self.bind("<Configure>", self._on_size)

    def _on_size(self, e) -> None:
        size = (int(e.width), int(e.height))
        if size != self._size:
            self._size = size
            self.delete("all")
            (self._radar if self.profile == "starship" else self._manometer)(*size)

    def _radar(self, w: int, h: int) -> None:
        s = min(w, h)
        cx, cy, r = w / 2, h / 2, s / 2 - px(6)
        self.create_oval(cx - r, cy - r, cx + r, cy + r, fill=blend(theme.BG, theme.CYAN, 0.05), outline=theme.CYAN_DIM)
        for k in (0.66, 0.33):
            self.create_oval(cx - r * k, cy - r * k, cx + r * k, cy + r * k, outline=theme.LINE)
        self.create_line(cx - r, cy, cx + r, cy, fill=theme.LINE)
        self.create_line(cx, cy - r, cx, cy + r, fill=theme.LINE)
        self.create_arc(cx - r, cy - r, cx + r, cy + r, start=20, extent=40, fill=blend(theme.BG, theme.CYAN, 0.25),
                        outline="")
        self.create_line(cx, cy, cx + r * math.cos(math.radians(-60)), cy + r * math.sin(math.radians(-60)),
                         fill=theme.CYAN, width=2)
        for (dx, dy, col) in ((0.4, -0.3, theme.AMBER), (-0.5, 0.2, theme.GREEN), (0.15, 0.55, theme.CYAN)):
            x, y = cx + r * dx, cy + r * dy
            self.create_oval(x - px(2), y - px(2), x + px(2), y + px(2), fill=col, outline="")

    def _manometer(self, w: int, h: int) -> None:
        s = min(w, h)
        brass = blend(theme.PANEL, theme.AMBER, 0.35)
        draw_gear(self, w * 0.78, h * 0.80, s * 0.20, 10, blend(theme.PANEL, theme.AMBER, 0.2), theme.LINE)
        draw_gear(self, w * 0.20, h * 0.84, s * 0.13, 8, blend(theme.PANEL, theme.AMBER, 0.15), theme.LINE, 0.3)
        cx, cy, r = w / 2, h * 0.42, s * 0.34
        self.create_oval(cx - r - px(4), cy - r - px(4), cx + r + px(4), cy + r + px(4), fill=brass, outline=theme.LINE_HI,
                         width=2)
        self.create_oval(cx - r, cy - r, cx + r, cy + r, fill=blend(theme.TEXT, theme.PANEL, 0.12), outline=theme.BG)
        for i in range(11):   # шкала 0…10 по дуге 240°
            a = math.radians(210 - 24 * i)
            r1 = r * (0.78 if i % 5 else 0.70)
            self.create_line(cx + r1 * math.cos(a), cy - r1 * math.sin(a), cx + r * 0.92 * math.cos(a),
                             cy - r * 0.92 * math.sin(a), fill=theme.BG, width=2 if i % 5 == 0 else 1)
        self.create_arc(cx - r * 0.9, cy - r * 0.9, cx + r * 0.9, cy + r * 0.9, start=-30, extent=50,
                        style="arc", outline=theme.RED, width=3)
        a = math.radians(70)
        self.create_line(cx, cy, cx + r * 0.75 * math.cos(a), cy - r * 0.75 * math.sin(a), fill=theme.RED, width=2)
        self.create_oval(cx - px(4), cy - px(4), cx + px(4), cy + px(4), fill=theme.LINE_HI, outline=theme.BG)


# ---------------------------------------------------------------------------
# Рамки окон: каждый профиль задаёт свой стиль, механизм один
# ---------------------------------------------------------------------------

# Стиль рамки профиля; JSON скина может переопределить: "alt_ui": {"frame": "hud"}.
FRAME_OF_PROFILE = {"starship": "hud", "steampunk": "brass", "bathyscaphe": "porthole", "neon_city": "neon", "old_england": "engraved", "scriptorium": "illumin", "zen_garden": "brush", "generic": "plain"}
FRAME_STYLES = ("hud", "brass", "porthole", "neon", "engraved", "illumin", "brush", "plain")


def frame_style(profile: str, data: dict | None = None) -> str:
    if data is None:
        try:
            data = theme.current()
        except Exception:  # noqa: BLE001
            data = {}
    f = ((data or {}).get("alt_ui") or {}).get("frame")
    return f if f in FRAME_STYLES else FRAME_OF_PROFILE.get(profile, "plain")


class SkinFrame(tk.Frame):
    """Рамка вокруг окна/панели: четыре кромки-холста, внутри ``inner``.

    hud   — Звездолёт: иллюминатор/голо-панель — светящаяся кромка в 3 слоя,
            срезанные углы, болты переборки, метки шкалы.
    brass — Стимпанк: латунный брус с заклёпками, деревянная вставка,
            шестерни в углах, маленький манометр справа сверху.
    plain — тонкая линия токена LINE (для скинов без своего стиля).
    Перерисовка кромок — только при смене их размера.
    """

    def __init__(self, master, style: str, *, bg: str | None = None, edge: int = 10, title: str = "") -> None:
        bg = bg or theme.BG
        super().__init__(master, bg=bg)
        self.style = style
        self.title = title
        e = px(edge if style != "plain" else 2)
        self.edge = e
        self.grid_rowconfigure(1, weight=1)
        self.grid_columnconfigure(1, weight=1)
        self._edges = {}
        for side, (r, c, cs, kw) in {"top": (0, 0, 3, {"height": e, "width": 1}), "bottom": (2, 0, 3, {"height": e, "width": 1}),
                                     "left": (1, 0, 1, {"width": e, "height": 1}), "right": (1, 2, 1, {"width": e, "height": 1})}.items():
            cv = tk.Canvas(self, bg=bg, highlightthickness=0, bd=0, **kw)
            cv.living_skip = True
            cv.grid(row=r, column=c, columnspan=cs, sticky="nsew")
            cv._size = None
            cv.bind("<Configure>", lambda ev, s=side: self._on_edge(s, ev))
            self._edges[side] = cv
        self.inner = tk.Frame(self, bg=bg)
        self.inner.grid(row=1, column=1, sticky="nsew")

    def _on_edge(self, side: str, ev) -> None:
        cv = self._edges[side]
        size = (int(ev.width), int(ev.height))
        if size == cv._size:
            return
        cv._size = size
        cv.delete("all")
        getattr(self, f"_edge_{self.style}", self._edge_plain)(cv, side, *size)

    def _edge_plain(self, cv, side, w, h) -> None:
        cv.create_rectangle(0, 0, w, h, fill=theme.LINE, outline="")

    def _edge_hud(self, cv, side, w, h) -> None:
        e = self.edge
        glow = [blend(theme.BG, theme.CYAN, k) for k in (0.18, 0.45, 1.0)]
        horiz = side in ("top", "bottom")
        # переборка: тёмная обшивка
        cv.create_rectangle(0, 0, w, h, fill=blend(theme.BG, theme.PANEL, 0.7), outline="")
        for i, col in enumerate(glow):   # светящаяся кромка стекла — к внутренней стороне
            off = e - 1 - (2 - i) * max(1, e // 5)
            if horiz:
                y = off if side == "top" else (h - 1 - off)
                cv.create_line(e, y, w - e, y, fill=col, width=1 if i < 2 else 2)
            else:
                x = off if side == "left" else (w - 1 - off)
                cv.create_line(x, 0, x, h, fill=col, width=1 if i < 2 else 2)
        if horiz:
            for x in range(e * 4, w - e * 4, px(16)):   # метки шкалы
                y0 = 1 if side == "top" else h - 3
                cv.create_line(x, y0, x, y0 + 2, fill=theme.CYAN_DIM)
            for x in (e // 2, w - e // 2):   # болты переборки в углах
                cy = h / 2
                cv.create_oval(x - 3, cy - 3, x + 3, cy + 3, fill=theme.LINE_HI, outline=theme.BG)
            # срез угла голо-панели
            cv.create_line(0, h if side == "top" else 0, e * 2, (h - e) if side == "top" else e, fill=theme.CYAN, width=2)
            cv.create_line(w, h if side == "top" else 0, w - e * 2, (h - e) if side == "top" else e, fill=theme.CYAN, width=2)
            if side == "top" and self.title:
                cv.create_text(e * 4, h / 2, anchor="w", text=self.title, fill=theme.CYAN, font=theme.font(7, True))
        else:
            cv.create_rectangle(1, h * 0.4, w - 1, h * 0.4 + px(30), fill=theme.AMBER_DIM, outline="")

    def _edge_brass(self, cv, side, w, h) -> None:
        e = self.edge
        brass = blend(theme.PANEL, theme.AMBER, 0.38)
        copper = blend(theme.PANEL, theme.RED, 0.35)
        wood = blend(theme.BG, theme.PANEL, 0.5)
        horiz = side in ("top", "bottom")
        cv.create_rectangle(0, 0, w, h, fill=brass, outline="")
        # внутренняя деревянная вставка и медная окантовка
        if horiz:
            yi = h - 3 if side == "top" else 0
            cv.create_rectangle(0, yi, w, yi + 3, fill=wood, outline="")
            cv.create_line(0, 0 if side == "top" else h - 1, w, 0 if side == "top" else h - 1, fill=theme.LINE_HI)
            cv.create_line(0, h / 2 + (2 if side == "top" else -2), w, h / 2 + (2 if side == "top" else -2), fill=copper)
            r = max(2, e // 5)
            for x in range(e * 3, w - e * 3, px(26)):   # заклёпки
                cv.create_oval(x - r, h / 2 - r - 1, x + r, h / 2 + r - 1, fill=theme.LINE_HI, outline=theme.BG)
            for x in (e, w - e):   # шестерни в углах
                draw_gear(cv, x, h / 2, e * 0.95, 8, copper, theme.BG)
            if side == "top":
                if self.title:
                    tw = len(self.title) * px(6) + px(16)
                    cv.create_rectangle(e * 3, 1, e * 3 + tw, h - 1, fill=blend(brass, theme.TEXT, 0.15), outline=theme.BG)
                    cv.create_text(e * 3 + px(8), h / 2, anchor="w", text=self.title, fill=theme.BG,
                                   font=theme.font(7, True))
                gx = w - e * 4   # маленький манометр на кромке
                cv.create_oval(gx - e, 0, gx + e, h, fill=blend(theme.TEXT, theme.PANEL, 0.15), outline=theme.LINE_HI)
                cv.create_line(gx, h / 2, gx + e * 0.6, h * 0.2, fill=theme.RED, width=2)
        else:
            xi = w - 3 if side == "left" else 0
            cv.create_rectangle(xi, 0, xi + 3, h, fill=wood, outline="")
            cv.create_line(w / 2, 0, w / 2, h, fill=copper)
            r = max(2, e // 5)
            for y in range(e * 2, h - e, px(26)):
                cv.create_oval(w / 2 - r, y - r, w / 2 + r, y + r, fill=theme.LINE_HI, outline=theme.BG)


    def _edge_porthole(self, cv, side, w, h) -> None:
        """Батискаф: клёпаный корпус, латунный кант, иллюминаторы в углах, метки сонара."""
        e = self.edge
        hull = blend(theme.BG, theme.PANEL, 0.85)
        brass = blend(theme.PANEL, theme.AMBER, 0.55)
        horiz = side in ("top", "bottom")
        cv.create_rectangle(0, 0, w, h, fill=hull, outline="")
        r = max(2, e // 6)
        if horiz:
            yo = 0 if side == "top" else h - 1
            yi = h - 2 if side == "top" else 1
            cv.create_line(0, yo, w, yo, fill=brass, width=2)
            cv.create_line(e, yi, w - e, yi, fill=theme.CYAN, width=1)
            for x in range(e * 3, w - e * 3, px(22)):   # заклёпки корпуса
                cv.create_oval(x - r, h / 2 - r, x + r, h / 2 + r, fill=brass, outline=theme.BG)
            for x in (e, w - e):   # иллюминаторы в углах
                rr = e * 0.9
                cv.create_oval(x - rr, h / 2 - rr, x + rr, h / 2 + rr, fill=brass, outline=theme.BG)
                gi = rr * 0.62
                cv.create_oval(x - gi, h / 2 - gi, x + gi, h / 2 + gi, fill=blend(theme.BG, theme.CYAN, 0.35),
                               outline=theme.CYAN)
                cv.create_arc(x - gi * 0.7, h / 2 - gi * 0.7, x + gi * 0.7, h / 2 + gi * 0.7, start=100, extent=70,
                              style="arc", outline=theme.TEXT)
            if side == "top":
                if self.title:
                    cv.create_text(e * 3, h / 2, anchor="w", text=self.title, fill=theme.CYAN, font=theme.font(7, True))
                sx = w - e * 4   # импульс сонара
                for k in (1, 2, 3):
                    cv.create_arc(sx - e * k * 0.6, h / 2 - e * k * 0.6, sx + e * k * 0.6, h / 2 + e * k * 0.6,
                                  start=-35, extent=70, style="arc", outline=blend(theme.CYAN, hull, 0.25 * k))
        else:
            xo = 0 if side == "left" else w - 1
            xi = w - 2 if side == "left" else 1
            cv.create_line(xo, 0, xo, h, fill=brass, width=2)
            cv.create_line(xi, 0, xi, h, fill=theme.CYAN)
            for y in range(e * 2, h - e, px(22)):
                cv.create_oval(w / 2 - r, y - r, w / 2 + r, y + r, fill=brass, outline=theme.BG)

    def _edge_neon(self, cv, side, w, h) -> None:
        """Неон-Сити: две светящиеся трубки (маджента снаружи, циан внутри), срезанные углы,
        жёлтые штрихи «вывески» и бегущие огни."""
        e = self.edge
        cv.create_rectangle(0, 0, w, h, fill=theme.BG, outline="")
        horiz = side in ("top", "bottom")
        mag, cy_ = theme.LINE, theme.CYAN
        if horiz:
            yo = e * 0.3 if side == "top" else h - e * 0.3
            yi = h - 2 if side == "top" else 2
            # внешняя трубка со срезанными углами
            c = e * 1.6
            yc = h if side == "top" else 0
            glow_line(cv, (0, yc, c * 0.6, yo, w - c * 0.6, yo, w, yc), mag, 2)
            glow_line(cv, (c, yi, w - c, yi), cy_, 1)
            for x in range(int(e * 6), int(w - e * 6), px(46)):   # штрихи вывески
                cv.create_line(x, yo, x + px(14), yo, fill=theme.AMBER, width=2)
            if side == "top" and self.title:
                tx = e * 3
                cv.create_rectangle(tx - px(4), 1, tx + len(self.title) * px(6) + px(8), h - 1, fill=theme.BG,
                                    outline="")
                cv.create_text(tx, h / 2, anchor="w", text=self.title, fill=mag, font=theme.font(7, True))
        else:
            xo = e * 0.3 if side == "left" else w - e * 0.3
            xi = w - 2 if side == "left" else 2
            glow_line(cv, (xo, 0, xo, h), mag, 2)
            glow_line(cv, (xi, 0, xi, h), cy_, 1)
            for i, y in enumerate(range(e * 2, h - e, px(34))):   # бегущие огни
                col = (theme.AMBER, cy_, mag)[i % 3]
                cv.create_rectangle(w / 2 - 1, y, w / 2 + 1, y + px(8), fill=col, outline="")

    def _edge_engraved(self, cv, side, w, h) -> None:
        """Старая Англия: гравированная рама — двойная золотая линейка, красная лента
        «королевской гвардии» с синей окантовкой, по углам мини-Юнион Джек, на сторонах розетки."""
        e = self.edge
        gold, red, navy = "#c9a24a", "#b3202c", "#1f2c66"
        cv.create_rectangle(0, 0, w, h, fill=blend(theme.BG, navy, 0.35), outline="")
        horiz = side in ("top", "bottom")
        if horiz:
            for y, col, wd in ((1, gold, 1), (e * 0.5, red, max(2, e // 3)), (h - 2, gold, 1)):
                cv.create_line(0, y, w, y, fill=col, width=wd)
            cv.create_line(0, e * 0.5 - e // 5, w, e * 0.5 - e // 5, fill=navy, width=1)
            for x in range(int(e * 5), int(w - e * 4), px(90)):     # розетки
                cv.create_oval(x - 3, e * 0.5 - 3, x + 3, e * 0.5 + 3, fill=gold, outline=red)
            for x0 in (0, w - e * 2):                               # Юнион Джек
                x1, y0, y1 = x0 + e * 2, 1, h - 1
                cv.create_rectangle(x0, y0, x1, y1, fill=navy, outline=gold)
                cv.create_line(x0, y0, x1, y1, fill="white", width=2)
                cv.create_line(x0, y1, x1, y0, fill="white", width=2)
                cv.create_line((x0 + x1) / 2, y0, (x0 + x1) / 2, y1, fill="white", width=4)
                cv.create_line(x0, (y0 + y1) / 2, x1, (y0 + y1) / 2, fill="white", width=4)
                cv.create_line((x0 + x1) / 2, y0, (x0 + x1) / 2, y1, fill=red, width=2)
                cv.create_line(x0, (y0 + y1) / 2, x1, (y0 + y1) / 2, fill=red, width=2)
            if side == "top" and self.title:
                tx = e * 3
                cv.create_rectangle(tx - px(4), 1, tx + len(self.title) * px(6) + px(8), h - 1,
                                    fill=blend(theme.BG, navy, 0.35), outline=gold)
                cv.create_text(tx, h / 2, anchor="w", text=self.title, fill=gold, font=theme.font(7, True))
        else:
            for x, col, wd in ((1, gold, 1), (w * 0.5, red, max(2, e // 3)), (w - 2, gold, 1)):
                cv.create_line(x, 0, x, h, fill=col, width=wd)
            for y in range(e * 3, h - e * 2, px(90)):
                cv.create_oval(w / 2 - 3, y - 3, w / 2 + 3, y + 3, fill=gold, outline=red)

    def _edge_illumin(self, cv, side, w, h) -> None:
        """Скрипторий: пергаментная кайма, двойная чернильная линейка, красно-золотая
        ромбовая плетёнка и иллюминированные квадраты по углам."""
        e = self.edge
        parch, ink, red, gold = "#d9c69a", "#3a2a1a", "#875240", "#b89b62"
        cv.create_rectangle(0, 0, w, h, fill=blend(theme.BG, parch, 0.22), outline="")
        horiz = side in ("top", "bottom")
        L = w if horiz else h
        m = (h if horiz else w) / 2
        def ln(a, b, p, **kw):
            if horiz:
                cv.create_line(a, p, b, p, **kw)
            else:
                cv.create_line(p, a, p, b, **kw)
        ln(0, L, 1, fill=ink, width=1)
        ln(0, L, (h if horiz else w) - 2, fill=ink, width=1)
        step, r = px(14), max(2, int(m * 0.55))
        for i, a in enumerate(range(int(e * 2.5), int(L - e * 2), step)):
            col = red if i % 2 else gold
            pts = (a, m - r, a + step / 2, m, a, m + r, a - step / 2, m) if horiz else                   (m - r, a, m, a + step / 2, m + r, a, m, a - step / 2)
            cv.create_polygon(pts, fill="", outline=col, width=1)
        if horiz:
            for x0 in (0, w - e * 2):
                cv.create_rectangle(x0 + 1, 1, x0 + e * 2 - 1, h - 1, fill=red, outline=gold, width=2)
                cv.create_oval(x0 + e * 0.6, h * 0.3, x0 + e * 1.4, h * 0.7, fill=gold, outline="")
            if side == "top" and self.title:
                tx = e * 3
                cv.create_rectangle(tx - px(4), 1, tx + len(self.title) * px(6) + px(8), h - 1,
                                    fill=blend(theme.BG, parch, 0.22), outline="")
                cv.create_text(tx, h / 2, anchor="w", text=self.title, fill=red, font=theme.font(7, True))

    def _edge_brush(self, cv, side, w, h) -> None:
        """Сад дзен: мазок туши переменной толщины, бамбуковые узлы на боковинах,
        красная печать-ханко в углах верхней кромки."""
        e = self.edge
        ink, seal, bamboo = "#3a3a36", "#94664c", "#8a9a78"
        cv.create_rectangle(0, 0, w, h, fill=blend(theme.BG, "#e8e0cc", 0.18), outline="")
        horiz = side in ("top", "bottom")
        L = w if horiz else h
        m = (h if horiz else w) / 2
        rnd = random.Random(hash(side) & 0xFFFF)
        seg = px(24)
        for a in range(0, int(L), seg):
            wd = max(1, int(m * (0.35 + 0.5 * abs(math.sin(a / px(70))))) + rnd.randint(-1, 1))
            if horiz:
                cv.create_line(a, m, a + seg + 1, m, fill=blend(theme.BG, ink, 0.85), width=wd, capstyle="round")
            else:
                cv.create_line(m, a, m, a + seg + 1, fill=blend(bamboo, ink, 0.3), width=max(2, int(m)))
        if not horiz:
            for y in range(e * 3, h, px(70)):                     # узлы бамбука
                cv.create_line(1, y, w - 1, y, fill=blend(bamboo, "#ffffff", 0.35), width=2)
        elif side == "top":
            s = h - 2
            cv.create_rectangle(w - e * 2 - s, 1, w - e * 2, 1 + s, fill=seal, outline="")
            cv.create_text(w - e * 2 - s / 2, h / 2, text="禅", fill="white", font=theme.font(max(6, int(s * 0.45)), True))
            if self.title:
                tx = e * 3
                cv.create_rectangle(tx - px(4), 1, tx + len(self.title) * px(6) + px(8), h - 1,
                                    fill=blend(theme.BG, "#e8e0cc", 0.18), outline="")
                cv.create_text(tx, h / 2, anchor="w", text=self.title, fill=theme.TEXT, font=theme.font(7, True))

def wrap(master, profile: str, *, bg: str | None = None, title: str = "", edge: int = 10) -> SkinFrame:
    """Обернуть панель рамкой стиля скина: ``wrap(parent, prof).inner`` — сюда класть содержимое."""
    return SkinFrame(master, frame_style(profile), bg=bg, title=title, edge=edge)


# ---------------------------------------------------------------------------
# Отсеки: у каждого свой фон-панорама и переход «шлюзом»
# ---------------------------------------------------------------------------

# Концепции отсеков: (заголовок-подпись сцены, акцентный токен). Рисунок — в _scene_*.
COMPARTMENTS: dict[str, dict[str, tuple[str, str]]] = {
    "starship": {
        "bridge": (tr_("ХОДОВАЯ РУБКА · ОБЗОРНЫЙ ИЛЛЮМИНАТОР"), "CYAN"),
        "languages": (tr_("ЛИНГВОМОДУЛЬ · ПАНЕЛЬ ЯЗЫКОВ"), "GREEN"),
        "english": (tr_("ОТСЕК СВЯЗИ С ЗЕМЛЁЙ · ЛИНГВОМОДУЛЬ"), "GREEN"),
        "speedread": (tr_("ГИПЕРДВИГАТЕЛЬНЫЙ ОТСЕК"), "PURPLE"),
        "lounge": (tr_("ОРАНЖЕРЕЯ · КАЮТ-КОМПАНИЯ"), "GREEN"),
        "radio": (tr_("АНТЕННЫЙ ОТСЕК · ДАЛЬНЯЯ СВЯЗЬ"), "AMBER"),
        "comm": (tr_("ПОСТ СВЯЗИ ЭКИПАЖА"), "CYAN"),
        "docs": (tr_("ШТУРМАНСКАЯ · БОРТОВОЙ АРХИВ"), "GREEN"),
        "orion": (tr_("ЯДРО БОРТОВОГО РАЗУМА"), "PURPLE"),
        "lab": (tr_("ЛАБОРАТОРИЯ · ЗВЁЗДНАЯ КАРТА ЗНАНИЙ"), "CYAN"),
        "terraformer": (tr_("АНГАР ТЕРРАФОРМЕРОВ · ЗАГРУЗКА"), "CYAN"),
        "shop": (tr_("ГРУЗОВОЙ ДОК · ВИТРИНА ПРИЛОЖЕНИЙ"), "AMBER"),
        "settings": (tr_("ИНЖЕНЕРНЫЙ ОТСЕК"), "AMBER"),
    },
    "steampunk": {
        "bridge": (tr_("КОТЕЛЬНАЯ · ГЛАВНЫЙ ПАРОВОЙ ПУЛЬТ"), "AMBER"),
        "languages": (tr_("ЗАЛ ПОЛИГЛОТОВ · АТЛАС РЕЧЕЙ"), "GREEN"),
        "english": (tr_("БИБЛИОТЕКА ПУТЕШЕСТВЕННИКА"), "TEXT"),
        "speedread": (tr_("ЧАСОВАЯ МАСТЕРСКАЯ"), "AMBER"),
        "lounge": (tr_("ЧАЙНЫЙ САЛОН"), "GREEN"),
        "radio": (tr_("ГРАММОФОННАЯ"), "AMBER"),
        "comm": (tr_("ТЕЛЕГРАФНАЯ · ПНЕВМОПОЧТА"), "CYAN"),
        "docs": (tr_("КОНТОРА ПИСАРЯ · ПИШУЩАЯ МАШИНКА"), "AMBER"),
        "orion": (tr_("КАБИНЕТ АВТОМАТОНА · ПЛАНЕТАРИЙ"), "PURPLE"),
        "lab": (tr_("ЛАБОРАТОРИЯ АЛХИМИКА · АСТРОЛЯБИЯ"), "AMBER"),
        "terraformer": (tr_("СБОРОЧНЫЙ ЦЕХ ПАРОВЫХ МАШИН · ЗАГРУЗКА"), "AMBER"),
        "shop": (tr_("ЛАВКА ИЗОБРЕТАТЕЛЯ · ВИТРИНА"), "AMBER"),
        "settings": (tr_("ВЕРСТАК МЕХАНИКА"), "AMBER"),
    },
}


def compartment(profile: str, zone: str | None) -> tuple[str, str] | None:
    return COMPARTMENTS.get(profile, {}).get(zone or "")


# ---------------------------------------------------------------------------
# Обои отсеков: у каждого отсека своя картинка на весь фон (Звездолёт — вид
# из окон корпуса, Стимпанк — комнаты мастерской изобретателя). Файлы:
# stamina/assets/alt_wallpapers/<profile>/<zone>.jpg (генератор —
# tools/gen_alt_wallpapers.py). Нет файла или Pillow — фон цветом скина.
# Затемнение (alt_wallpaper_dim, 0…0.9) держит текст читаемым.
# ---------------------------------------------------------------------------
WALL_DIR = Path(__file__).resolve().parent / "assets" / "alt_wallpapers"
WALL_DIM = 0.35
# Отсек без своих обоев берёт панорамы родственного (пока своих картинок нет)
# Лаборатория рисует свой фон на холсте (туманность); чужие панорамы не подставляем.
WALL_ALIAS = {"docs": "comm", "terraformer": "lab", "shop": "comm", "languages": "english"}


def wallpaper_paths(profile: str, zone: str | None) -> list[Path]:
    """Набор обоев отсека для слайдшоу: ``<zone>.jpg``, ``<zone>_2.jpg``, ``<zone>_3.jpg``…"""
    if not zone:
        return []
    d = WALL_DIR / profile
    out: list[Path] = []
    if zone in WALL_ALIAS and not any(d.glob(f"{zone}.*")) and not any(d.glob(f"{zone}_*.*")):
        zone = WALL_ALIAS[zone]
    for ext in ("jpg", "png"):
        p = d / f"{zone}.{ext}"
        if p.is_file():
            out.append(p)
    try:
        extra = sorted(q for q in d.glob(f"{zone}_*.*") if q.suffix.lower() in (".jpg", ".png"))
    except OSError:
        extra = []
    return out + extra


def wallpaper_path(profile: str, zone: str | None) -> Path | None:
    ps = wallpaper_paths(profile, zone)
    return ps[0] if ps else None


WALL_INTERVALS = (0, 15, 30, 60)   # секунды смены обоев; 0 — слайдшоу выключено
WALL_INTERVAL = 30


def wall_interval(settings: dict | None) -> int:
    try:
        v = int((settings or {}).get("alt_wall_interval", WALL_INTERVAL))
    except (TypeError, ValueError):
        v = WALL_INTERVAL
    return v if v in WALL_INTERVALS else WALL_INTERVAL


def _wall_image(profile, zone, w, h, dim, path: Path | None = None):
    """PIL-картинка cover под размер (w, h) с затемнением токеном BG; None — нет."""
    p = path or wallpaper_path(profile, zone)
    if p is None or w < 8 or h < 8:
        return None
    try:
        from PIL import Image
        im = Image.open(p).convert("RGB")
    except Exception:  # noqa: BLE001 — нет Pillow или битый файл: фолбэк
        return None
    sc = max(w / im.width, h / im.height)
    im = im.resize((max(w, int(im.width * sc) + 1), max(h, int(im.height * sc) + 1)))
    l, t = (im.width - w) // 2, (im.height - h) // 2
    im = im.crop((l, t, l + w, t + h))
    if dim > 0:
        bg = theme.BG.lstrip("#")
        im = Image.blend(im, Image.new("RGB", im.size, tuple(int(bg[i:i + 2], 16) for i in (0, 2, 4))), dim)
    return im


class Wallpaper:
    """Обои за доком и окном: Label во всю площадь body, опущен под панели.

    Слайдшоу: у отсека 3–5 картинок, раз в ``alt_wall_interval`` секунд они
    сменяются плавным наплывом (константы наплыва — те же, что у слайдшоу простоя,
    ``stamina/idle``). Перерисовка — только при смене отсека, размера или кадра
    (без update_idletasks — см. docs/HANG_100_CPU_2026-10-20.md)."""

    def __init__(self, body: tk.Frame, profile: str, dim: float = WALL_DIM, interval: int = WALL_INTERVAL) -> None:
        self.body, self.profile, self.dim = body, profile, max(0.0, min(0.9, dim))
        self.interval = interval
        self.zone: str | None = None
        self.index = 0
        self.size = (0, 0)
        self.photo = None
        self.current = None      # PIL-кадр на экране (для наплыва)
        self.label = tk.Label(body, bg=body.cget("bg"), bd=0, highlightthickness=0)
        self.label.living_skip = True
        self.label.place(x=0, y=0, relwidth=1, relheight=1)
        self.label.lower()
        self._job = None
        self._timer = None
        self._fade = None
        body.bind("<Configure>", self._on_size, add="+")

    @property
    def available(self) -> bool:
        return wallpaper_path(self.profile, self.zone) is not None

    @property
    def paths(self) -> list[Path]:
        return wallpaper_paths(self.profile, self.zone)

    def _on_size(self, e) -> None:
        if e.widget is not self.body:
            return
        size = (int(e.width), int(e.height))
        if size != self.size:
            self.size = size
            self._schedule()

    def set_zone(self, zone: str | None) -> None:
        if zone != self.zone:
            self.zone = zone
            self.index = 0
            self._schedule(0)

    def set_interval(self, sec: int) -> None:
        self.interval = sec
        self._arm()

    def _cancel(self, attr: str) -> None:
        job = getattr(self, attr)
        if job is not None:
            try:
                self.body.after_cancel(job)
            except tk.TclError:
                pass
        setattr(self, attr, None)

    def _schedule(self, delay: int = 150) -> None:
        self._cancel("_job")
        try:
            self._job = self.body.after(delay, self._paint)
        except tk.TclError:
            self._job = None

    def _arm(self) -> None:
        """Взвести таймер следующей картинки (если слайдшоу включено и картинок > 1)."""
        self._cancel("_timer")
        if self.interval > 0 and len(self.paths) > 1:
            try:
                self._timer = self.body.after(self.interval * 1000, self.next)
            except tk.TclError:
                self._timer = None

    def _frame(self):
        ps = self.paths
        if not ps:
            return None
        return _wall_image(self.profile, self.zone, *self.size, self.dim, ps[self.index % len(ps)])

    def _set(self, im) -> None:
        from PIL import ImageTk
        self.photo = ImageTk.PhotoImage(im, master=self.body)
        self.label.configure(image=self.photo)
        self.label.lower()

    def _paint(self) -> None:
        self._job = None
        self._cancel("_fade")
        im = self._frame()
        try:
            if im is None:
                self.photo = self.current = None
                self.label.configure(image="")
                return
            self.current = im
            self._set(im)
        except Exception:  # noqa: BLE001
            self.photo = self.current = None
        self._arm()

    def next(self) -> None:
        """Следующая картинка отсека с наплывом."""
        self._timer = None
        ps = self.paths
        if len(ps) < 2:
            return
        self.index = (self.index + 1) % len(ps)
        new = self._frame()
        old = self.current
        if new is None:
            return
        if old is None or old.size != new.size:
            self.current = new
            self._schedule(0)
            return
        try:
            from stamina.idle import XFADE_MS
        except Exception:  # noqa: BLE001
            XFADE_MS = 1200
        steps = 8      # меньше кадров, чем у простоя: обои под рабочим экраном
        self._step_fade(old, new, 1, steps, max(30, XFADE_MS // steps))

    def _step_fade(self, old, new, k, steps, dt) -> None:
        self._fade = None
        try:
            from PIL import Image
            self._set(Image.blend(old, new, k / steps) if k < steps else new)
        except Exception:  # noqa: BLE001
            return
        if k < steps:
            self._fade = self.body.after(dt, lambda: self._step_fade(old, new, k + 1, steps, dt))
        else:
            self.current = new
            self._arm()


class CompartmentBanner(tk.Canvas):
    """Панорама отсека над экраном. Перерисовка — только при смене отсека или размера.

    Переход между отсеками — «шлюз»: две створки сходятся и расходятся
    (8 кадров ≈ 0.25 с, затем таймеры гаснут). При «уменьшении движения»
    или transition=False — мгновенная смена.
    """

    FRAMES = 8
    STEP_MS = 30

    def __init__(self, master, profile: str, height: int = 64, transition: bool = True) -> None:
        super().__init__(master, bg=theme.BG, highlightthickness=0, height=px(height))
        self.living_skip = True
        self.profile = profile
        self.zone: str | None = None
        self.transition = transition
        self._size = None
        self._job = None
        self.bind("<Configure>", self._on_size)

    def _on_size(self, e) -> None:
        size = (int(e.width), int(e.height))
        if size != self._size:
            self._size = size
            self._paint()

    def set_zone(self, zone: str | None, animate: bool = True) -> None:
        if zone == self.zone:
            return
        first = self.zone is None
        self.zone = zone
        if self._job is not None:
            try:
                self.after_cancel(self._job)
            except tk.TclError:
                pass
            self._job = None
        if first or not (animate and self.transition) or self._size is None:
            self._paint()
            return
        self._airlock(0)

    def _airlock(self, k: int) -> None:
        """Створки шлюза: 0…F/2 — сходятся, затем смена сцены и расхождение."""
        w, h = self._size or (0, 0)
        half = self.FRAMES // 2
        if k == half:
            self._paint()
        closed = 1 - abs(k - half) / half          # 0 → 1 → 0
        self.delete("door")
        if closed > 0:
            dw = w / 2 * closed
            col = blend(theme.PANEL, theme.AMBER, 0.25) if self.profile == "steampunk" else theme.PANEL
            edge = theme.LINE_HI
            self.create_rectangle(0, 0, dw, h, fill=col, outline=edge, tags="door")
            self.create_rectangle(w - dw, 0, w, h, fill=col, outline=edge, tags="door")
            for y in range(px(8), h, px(12)):
                self.create_line(dw - px(10), y, dw - px(2), y, fill=edge, tags="door")
        if k >= self.FRAMES:
            self.delete("door")
            self._job = None
            return
        try:
            self._job = self.after(self.STEP_MS, lambda: self._airlock(k + 1))
        except tk.TclError:
            self._job = None

    def _paint(self) -> None:
        self.delete("all")
        if not self._size:
            return
        w, h = self._size
        info = compartment(self.profile, self.zone)
        if info is None:
            OrnamentBand._draw_generic(self, w, h)   # type: ignore[arg-type]
            return
        title, tok = info
        acc = getattr(theme, tok, theme.CYAN)
        base = blend(theme.BG, acc, 0.06)
        self.create_rectangle(0, 0, w, h, fill=base, outline="")
        self._photo = None
        im = _wall_image(self.profile, self.zone, w, h, 0.15)
        if im is not None:
            try:
                from PIL import ImageTk
                self._photo = ImageTk.PhotoImage(im, master=self)
                self.create_image(0, 0, image=self._photo, anchor="nw")
            except Exception:  # noqa: BLE001
                self._photo = None
        fn = getattr(self, f"_{self.profile}_{self.zone}", None)
        rnd = random.Random(sum(map(ord, f"{self.profile}{self.zone}")))
        if fn and self._photo is None:   # фолбэк: процедурная сцена
            fn(w, h, acc, rnd)
        # табличка отсека
        f = theme.font(9, True)
        txt = self.create_text(px(22), h - px(16), anchor="w", text=tr_(title), fill=theme.TEXT, font=f)
        bb = self.bbox(txt)
        tw = (bb[2] - px(10) + px(12)) if bb else len(tr_(title)) * px(8) + px(24)
        if self.profile == "steampunk":
            plate = blend(theme.PANEL, theme.AMBER, 0.35)
            pid = self.create_rectangle(px(10), h - px(26), px(10) + tw, h - px(6), fill=plate, outline=theme.LINE_HI, width=2)
            rv = [self.create_oval(x - 2, h - px(18), x + 2, h - px(14), fill=theme.LINE_HI, outline="")
                  for x in (px(15), px(5) + tw)]
        else:
            pid = self.create_polygon(chamfer(px(10), h - px(26), px(10) + tw, h - px(6), px(6)),
                                      fill=blend(theme.BG, acc, 0.15), outline=acc)
            rv = []
        self.tag_raise(pid)
        for r in rv:
            self.tag_raise(r)
        self.tag_raise(txt)
        self.create_line(0, h - 1, w, h - 1, fill=blend(acc, theme.BG, 0.5))

    # --- Звездолёт -------------------------------------------------------
    def _stars(self, w, h, rnd, n=None):
        for _ in range(n or max(20, w // 10)):
            x, y = rnd.randrange(0, max(1, w)), rnd.randrange(0, max(1, h))
            self.create_rectangle(x, y, x + 1, y + 1, fill=theme.TEXT if rnd.random() > 0.85 else theme.MUTED, outline="")

    def _starship_bridge(self, w, h, acc, rnd):
        self._stars(w, h, rnd)
        r = h * 1.4   # планета в иллюминаторе
        self.create_oval(w * 0.72, h * 0.35, w * 0.72 + r, h * 0.35 + r, fill=blend(theme.BG, acc, 0.25), outline=acc)
        for x in range(0, w, px(160)):   # рёбра иллюминатора
            self.create_line(x, 0, x + px(20), h, fill=theme.LINE, width=3)

    def _starship_english(self, w, h, acc, rnd):
        self._stars(w, h, rnd, w // 25)
        cx, cy = w * 0.8, h * 0.6
        for i in range(1, 6):   # волны передачи к Земле
            self.create_arc(cx - i * px(18), cy - i * px(18), cx + i * px(18), cy + i * px(18), start=120, extent=60,
                            style="arc", outline=blend(acc, theme.BG, i / 7), width=2)
        self.create_oval(w * 0.93, h * 0.2, w * 0.93 + px(30), h * 0.2 + px(30), fill=blend(theme.BG, theme.CYAN, 0.4),
                         outline=theme.GREEN)

    def _starship_speedread(self, w, h, acc, rnd):
        cx, cy = w * 0.7, h * 0.45
        for _ in range(60):   # гиперпространственные штрихи
            a = rnd.uniform(0, 2 * math.pi)
            r1, r2 = rnd.uniform(px(10), w * 0.2), rnd.uniform(w * 0.22, w * 0.5)
            self.create_line(cx + r1 * math.cos(a), cy + r1 * math.sin(a) * 0.3, cx + r2 * math.cos(a),
                             cy + r2 * math.sin(a) * 0.3, fill=blend(acc, theme.BG, rnd.uniform(0.2, 0.7)))

    def _starship_lounge(self, w, h, acc, rnd):
        self._stars(w, h, rnd, w // 30)
        for x in range(px(260), w, px(70)):   # листья оранжереи
            hh = rnd.uniform(h * 0.3, h * 0.8)
            self.create_arc(x, h - hh, x + px(40), h + hh * 0.2, start=60, extent=80, style="arc", outline=acc, width=2)
            self.create_line(x + px(20), h, x + px(20), h - hh * 0.8, fill=theme.GREEN_DIM)

    def _starship_radio(self, w, h, acc, rnd):
        self._stars(w, h, rnd, w // 25)
        bx = w * 0.82
        self.create_line(bx, h, bx, h * 0.25, fill=theme.LINE_HI, width=3)
        self.create_arc(bx - px(30), h * 0.05, bx + px(30), h * 0.55, start=200, extent=140, style="arc", outline=acc, width=3)
        for i in range(1, 5):
            self.create_arc(bx - i * px(26), h * 0.25 - i * px(16), bx + i * px(26), h * 0.25 + i * px(16), start=30,
                            extent=120, style="arc", outline=blend(acc, theme.BG, i / 6))

    def _starship_comm(self, w, h, acc, rnd):
        pts = [(rnd.uniform(w * 0.3, w), rnd.uniform(0, h)) for _ in range(14)]
        for i, (x, y) in enumerate(pts):   # сеть связи экипажа
            x2, y2 = pts[(i * 5 + 3) % len(pts)]
            self.create_line(x, y, x2, y2, fill=blend(acc, theme.BG, 0.65))
            self.create_oval(x - 3, y - 3, x + 3, y + 3, fill=acc, outline="")

    def _starship_docs(self, w, h, acc, rnd):
        x0 = w * 0.62   # стопка бортовых листов
        for i in range(4):
            dx, dy = i * px(10), i * px(8)
            self.create_rectangle(x0 + dx, h * 0.25 + dy, x0 + dx + px(90), h * 0.25 + dy + px(110),
                                  outline=blend(acc, theme.BG, 0.3 + i * 0.15), fill="")
        for k in range(5):
            y = h * 0.25 + px(40) + k * px(14)
            self.create_line(x0 + px(40), y, x0 + px(110), y, fill=blend(acc, theme.BG, 0.5))

    def _starship_orion(self, w, h, acc, rnd):
        cx, cy = w * 0.78, h * 0.5
        for i in range(1, 6):   # кольца ядра
            r = i * px(14)
            self.create_oval(cx - r * 1.8, cy - r * 0.5, cx + r * 1.8, cy + r * 0.5, outline=blend(acc, theme.BG, i / 7))
        self.create_oval(cx - px(9), cy - px(9), cx + px(9), cy + px(9), fill=acc, outline=theme.TEXT)

    def _starship_settings(self, w, h, acc, rnd):
        for x in range(0, w, px(24)):   # инженерная сетка и трубопроводы
            self.create_line(x, 0, x, h, fill=theme.LINE)
        for y in range(0, h, px(16)):
            self.create_line(0, y, w, y, fill=theme.LINE)
        self.create_line(w * 0.35, h * 0.3, w, h * 0.3, fill=acc, width=3)
        self.create_line(w * 0.5, h * 0.3, w * 0.5, h, fill=acc, width=3)

    # --- Стимпанк --------------------------------------------------------
    def _pipes(self, w, h, y, col):
        self.create_line(0, y, w, y, fill=col, width=max(4, px(7)))
        self.create_line(0, y - px(3), w, y - px(3), fill=theme.LINE_HI)
        for x in range(px(80), w, px(180)):
            self.create_rectangle(x - px(4), y - px(7), x + px(4), y + px(7), fill=theme.LINE_HI, outline=theme.BG)

    def _steampunk_bridge(self, w, h, acc, rnd):
        self._pipes(w, h, h * 0.3, theme.CYAN_DIM)
        bx = w * 0.82   # котёл с топкой
        self.create_rectangle(bx, h * 0.1, bx + px(90), h, fill=blend(theme.PANEL, acc, 0.3), outline=theme.LINE_HI, width=2)
        self.create_oval(bx + px(25), h * 0.45, bx + px(65), h * 0.45 + px(30), fill=theme.RED, outline=theme.LINE_HI)
        draw_gear(self, w * 0.68, h * 0.7, h * 0.45, 12, blend(theme.PANEL, acc, 0.2), theme.LINE)

    def _steampunk_english(self, w, h, acc, rnd):
        for x in range(int(w * 0.3), w, px(14)):   # корешки книг на полке
            bh = rnd.uniform(h * 0.4, h * 0.85)
            self.create_rectangle(x, h - bh, x + px(11), h - px(2),
                                  fill=blend(theme.PANEL, rnd.choice([theme.AMBER, theme.RED, theme.GREEN]), 0.35),
                                  outline=theme.BG)
        self.create_line(w * 0.3, h - px(2), w, h - px(2), fill=theme.LINE_HI, width=3)

    def _steampunk_speedread(self, w, h, acc, rnd):
        for i, (fx, r, t) in enumerate(((0.55, 0.5, 14), (0.68, 0.32, 10), (0.8, 0.6, 16), (0.93, 0.28, 8))):
            draw_gear(self, w * fx, h * (0.4 + 0.25 * (i % 2)), h * r, t, blend(theme.PANEL, acc, 0.15 + 0.07 * i),
                      theme.LINE, i * 0.2)

    def _steampunk_lounge(self, w, h, acc, rnd):
        cx = w * 0.8   # чайник и пар
        self.create_oval(cx - px(30), h * 0.4, cx + px(30), h, fill=blend(theme.PANEL, theme.AMBER, 0.35), outline=theme.LINE_HI)
        self.create_line(cx + px(28), h * 0.65, cx + px(52), h * 0.45, fill=theme.LINE_HI, width=4)
        for i in range(3):
            x = cx - px(10) + i * px(10)
            self.create_line(x, h * 0.38, x - px(6), h * 0.2, x + px(4), h * 0.05, smooth=True, fill=theme.MUTED)

    def _steampunk_radio(self, w, h, acc, rnd):
        cx, cy = w * 0.85, h * 0.4   # раструб граммофона
        self.create_polygon(cx, cy, cx - px(70), cy - h * 0.35, cx - px(70), cy + h * 0.45, fill=blend(theme.PANEL, acc, 0.45),
                            outline=theme.LINE_HI)
        self.create_rectangle(cx - px(5), cy, cx + px(40), h, fill=blend(theme.PANEL, theme.RED, 0.3), outline=theme.LINE_HI)
        for i in range(1, 4):
            self.create_arc(cx - px(70) - i * px(14), cy - i * px(14), cx - px(70) + i * px(14), cy + i * px(14), start=150,
                            extent=60, style="arc", outline=blend(acc, theme.BG, i / 5))

    def _steampunk_comm(self, w, h, acc, rnd):
        for k in range(3):   # трубы пневмопочты
            y = h * (0.2 + 0.25 * k)
            self._pipes(w, h, y, theme.CYAN_DIM)
        self.create_oval(w * 0.75, h * 0.1, w * 0.75 + px(40), h * 0.1 + px(18), fill=acc, outline=theme.BG)

    def _steampunk_docs(self, w, h, acc, rnd):
        cx, cy = w * 0.78, h * 0.55   # пишущая машинка: каретка и рычажки
        self.create_rectangle(cx - px(60), cy, cx + px(60), cy + px(40), fill=blend(theme.PANEL, acc, 0.25),
                              outline=theme.LINE_HI)
        self.create_rectangle(cx - px(70), cy - px(12), cx + px(70), cy - px(4), fill=acc, outline="")
        for i in range(-4, 5):
            self.create_line(cx + i * px(10), cy + px(4), cx + i * px(6), cy - px(30), fill=theme.LINE_HI)

    def _steampunk_orion(self, w, h, acc, rnd):
        cx, cy = w * 0.8, h * 0.5   # латунный планетарий
        for i, r in enumerate((px(14), px(28), px(42))):
            self.create_oval(cx - r * 1.6, cy - r * 0.6, cx + r * 1.6, cy + r * 0.6, outline=theme.LINE_HI)
            a = 0.8 + i
            x, y = cx + r * 1.6 * math.cos(a), cy + r * 0.6 * math.sin(a)
            self.create_oval(x - 4, y - 4, x + 4, y + 4, fill=acc, outline="")
        self.create_oval(cx - px(8), cy - px(8), cx + px(8), cy + px(8), fill=theme.AMBER, outline=theme.LINE_HI)

    def _steampunk_settings(self, w, h, acc, rnd):
        self.create_rectangle(w * 0.3, h * 0.75, w, h, fill=blend(theme.PANEL, theme.AMBER, 0.2), outline=theme.LINE)
        for i, x in enumerate(range(int(w * 0.4), w, px(60))):   # инструменты на верстаке
            if i % 2:
                self.create_line(x, h * 0.2, x, h * 0.72, fill=theme.LINE_HI, width=4)
                self.create_oval(x - px(8), h * 0.1, x + px(8), h * 0.28, outline=theme.LINE_HI, width=3)
            else:
                draw_gear(self, x, h * 0.45, h * 0.22, 8, blend(theme.PANEL, acc, 0.25), theme.LINE)


# ---------------------------------------------------------------------------
# Док отсеков (замена горизонтальной ленты зон)
# ---------------------------------------------------------------------------

class AltRail(tk.Frame):
    """Вертикальный док зон. Повторяет контракт HScrollStrip, который ждёт кабина:
    ``inner``, ``wire(widget)``, ``_sync()``."""

    def __init__(self, master, profile: str, bg: str) -> None:
        super().__init__(master, bg=bg)
        self.profile = profile
        self.inner = tk.Frame(self, bg=bg)
        self.inner.pack(side=tk.TOP, fill=tk.X)

    def wire(self, _w) -> None:   # прокрутка колёсиком доку не нужна: зоны всегда влезают
        return None

    def _sync(self, _e=None) -> None:
        return None


# ---------------------------------------------------------------------------
# Окно с прокруткой: экран никогда не обрезается — если он выше окна,
# появляется тонкая полоса прокрутки в стиле скина (колесо, перетаскивание,
# фокус с клавиатуры прокручивает к кнопке).
# ---------------------------------------------------------------------------

class SlimBar(tk.Canvas):
    """Тонкая полоса прокрутки, нарисованная токенами скина."""

    def __init__(self, master, view: "ScrollViewport", bg: str) -> None:
        super().__init__(master, bg=bg, highlightthickness=0, width=px(10), cursor="hand2")
        self.view = view
        self.first, self.last = 0.0, 1.0
        self.bind("<Configure>", lambda _e: self._draw())
        self.bind("<Button-1>", self._press)
        self.bind("<B1-Motion>", self._drag)
        self._grab = None

    def set(self, first, last) -> None:
        self.first, self.last = float(first), float(last)
        self._draw()

    def _draw(self) -> None:
        self.delete("all")
        h, w = self.winfo_height(), self.winfo_width()
        if self.last - self.first >= 0.999 or h < 4:
            return
        y0, y1 = self.first * h, max(self.first * h + px(18), self.last * h)
        self.create_rectangle(w // 2 - 1, 0, w // 2 + 1, h, fill=blend(theme.BG, theme.CYAN, 0.15), outline="")
        self.create_rectangle(1, y0, w - 1, y1, fill=blend(theme.BG, theme.AMBER if self.view.profile == "steampunk"
                                                           else theme.CYAN, 0.6), outline="")

    def _press(self, e) -> None:
        h = max(1, self.winfo_height())
        f = e.y / h
        if self.first <= f <= self.last:
            self._grab = f - self.first
        else:
            self._grab = (self.last - self.first) / 2
            self.view.canvas.yview_moveto(f - self._grab)

    def _drag(self, e) -> None:
        if self._grab is not None:
            self.view.canvas.yview_moveto(e.y / max(1, self.winfo_height()) - self._grab)


def _expands(w) -> bool:
    try:
        m = w.winfo_manager()
        if m == "pack":
            return str(w.pack_info().get("expand")) not in ("0", "False")
        if m == "grid":
            st = str(w.grid_info().get("sticky", ""))
            return "n" in st and "s" in st
    except tk.TclError:
        pass
    return False


def _inner_scroller(root, depth: int = 7):
    """Растягиваемая внутренняя прокрутка (ScrollFrame / Text|Listbox|Canvas со Scrollbar) в ``root``."""
    stack = [(root, 0)]
    while stack:
        w, d = stack.pop()
        try:
            kids = w.winfo_children()
        except tk.TclError:
            continue
        for c in kids:
            try:
                if c.winfo_manager() == "":
                    continue
                if hasattr(c, "canvas") and hasattr(c, "bar") and not isinstance(c, ScrollViewport) and _expands(c):
                    return c
                if c.winfo_class() in ("Scrollbar", "TScrollbar") and _expands(w) or (
                        c.winfo_class() in ("Text", "Listbox") and _expands(c) and
                        any(k.winfo_class() in ("Scrollbar", "TScrollbar") for k in w.winfo_children())):
                    return w if c.winfo_class() in ("Scrollbar", "TScrollbar") else c
            except tk.TclError:
                continue
            if d < depth and _expands(c):
                stack.append((c, d + 1))
    return None


def _self_scrolls(page) -> bool:
    """Страница со своей растягиваемой прокруткой — вписываем в окно, иначе двойная прокрутка
    и панели вытягиваются на высоту самой длинной страницы."""
    return _inner_scroller(page) is not None


def _fit_height(page, own: int, h: int) -> int:
    """Высота для страницы со своей прокруткой: по окну, но не меньше, чем нужно её
    постоянной части (кнопки/шапка) + 120 px на сам список."""
    sc = _inner_scroller(page)
    if sc is None:
        return own
    try:
        fixed = own - sc.winfo_reqheight() + px(120)
    except tk.TclError:
        return own
    return min(own, max(h, fixed))


# экраны без страниц, где вся высота — один список со своей прокруткой (вписываем в окно);
# в остальных (трюм, скорочтение) соседняя колонка выше списка — там остаётся одна внешняя прокрутка
ALT_FIT_SCREENS = {"help", "docs"}


class ScrollViewport(tk.Frame):
    """Рамка, в которой лежат экраны кабины (``app.content`` = ``inner``)."""

    def __init__(self, master, app, bg: str, profile: str = "generic") -> None:
        super().__init__(master, bg=bg)
        self.app, self.profile = app, profile
        self.canvas = tk.Canvas(self, bg=bg, highlightthickness=0, bd=0, yscrollincrement=px(24))
        self.bar = SlimBar(self, self, bg)
        self.canvas.pack(side=tk.LEFT, fill=tk.BOTH, expand=True)
        self.inner = tk.Frame(self.canvas, bg=bg)
        self.win = self.canvas.create_window(0, 0, anchor="nw", window=self.inner)
        self.canvas.configure(yscrollcommand=self.bar.set)
        self.canvas.bind("<Configure>", lambda _e: self.relayout())
        self.need = 0
        self._bar_on = False
        from stamina import wheel_router
        wheel_router.install(app)     # колесо крутит область под курсором (и эту рамку)
        app.bind_all("<FocusIn>", self._focus, add="+")
        self.after(1000, self._watch)

    def _current(self):
        return (getattr(self.app, "screens", None) or {}).get(getattr(self.app, "current", None))

    def required(self) -> int:
        scr = self._current()
        wp = working_page(scr) if scr is not None else None
        if wp and getattr(wp[0], "alt_fit", False):
            # страница сама подгоняет содержимое под высоту (читалка): по окну, без прокрутки
            # ниже своего минимума страница не ужимается — тогда включается прокрутка
            around = scr.winfo_reqheight() - wp[0].master.winfo_reqheight()      # шапка отсека
            return max(px(wp[0].alt_fit) + max(0, around), self.canvas.winfo_height())
        if wp:
            # рабочая страница: высота — её собственная (а не самой высокой страницы
            # в общей ячейке grid), прокрутка — только если карточка правда не влезает
            try:
                page = wp[0]
                return int(scr.winfo_reqheight() - page.master.winfo_reqheight() + page.winfo_reqheight())
            except tk.TclError:
                return 0
        try:
            pages, cur = getattr(scr, "pages", None), getattr(scr, "current", None)
            page = pages.get(cur) if isinstance(pages, dict) and cur else None
            if page is not None and page.winfo_manager() == "grid" and getattr(self.app, "current", None) == "english":
                # страницы лежат в общей ячейке grid: считаем высоту текущей, а не самой высокой
                own = int(scr.winfo_reqheight() - page.master.winfo_reqheight() + page.winfo_reqheight())
                if (getattr(self.app, "current", None) in ALT_FIT_SCREENS | {"english"}) and _self_scrolls(page):
                    return _fit_height(page, own, self.canvas.winfo_height())   # своя прокрутка — по окну
                return own
            if page is None and scr is not None and getattr(self.app, "current", None) in ALT_FIT_SCREENS \
                    and _self_scrolls(scr):
                return _fit_height(scr, int(scr.winfo_reqheight()), self.canvas.winfo_height())
        except tk.TclError:
            pass
        try:
            return int(scr.winfo_reqheight()) if scr is not None else 0
        except tk.TclError:
            return 0

    def relayout(self) -> None:
        try:
            w, h = self.canvas.winfo_width(), self.canvas.winfo_height()
        except tk.TclError:
            return
        if w < 4 or h < 4:
            return
        need = self.required()
        self.need = need
        full = max(h, need)
        self.canvas.itemconfigure(self.win, width=w, height=full)
        self.canvas.configure(scrollregion=(0, 0, w, full))
        over = need > h + 1
        if over != self._bar_on:
            self._bar_on = over
            if over:
                self.bar.pack(side=tk.RIGHT, fill=tk.Y, before=self.canvas)
            else:
                self.bar.pack_forget()
        if not over:
            self.canvas.yview_moveto(0)
            self._work_seen = None
            return
        # вошли в рабочую страницу, а она не влезает — прокрутить к ней (карточка сразу
        # на виду, навигация отсека выше — колесом/полосой)
        scr = self._current()
        wp = working_page(scr) if scr is not None else None
        key = (id(scr), id(wp[0])) if wp else None
        if key is not None and key != getattr(self, "_work_seen", None):
            self._work_seen = key
            try:
                focus = getattr(wp[0], "panel", None) or wp[0]   # сама карточка, если есть
                top = focus.winfo_rooty() - self.inner.winfo_rooty()
                self.canvas.yview_moveto(max(0, top - px(6)) / max(1, full))
            except tk.TclError:
                pass
        elif key is None:
            self._work_seen = None

    @property
    def overflow(self) -> bool:
        try:
            return self.need > self.canvas.winfo_height() + 1
        except tk.TclError:
            return False

    def _watch(self) -> None:
        """Раз в секунду: не вырос ли экран (вкладка, раскрытый список). Дёшево:
        одно winfo_reqheight, перестройка только при изменении."""
        try:
            scr = self._current()
            if getattr(self.app, "_alt_pressing", False):
                pass           # между нажатием и отпусканием экран не трогаем (иначе кнопка уезжает)
            elif scr is not None and bool(working_page(scr)) != bool(getattr(self.app, "_alt_working", False)):
                refresh_screen(self.app)   # страницу сменили без щелчка (клавиша, программно)
            elif self.required() != self.need:
                self.relayout()
            self.after(1000, self._watch)
        except tk.TclError:
            pass

    def _inside(self, w) -> bool:
        try:
            return str(w).startswith(str(self.inner))
        except Exception:  # noqa: BLE001
            return False

    def _wheel(self, e):
        """Колесо: общий роутер (stamina.wheel_router) — область под курсором."""
        from stamina import wheel_router
        return wheel_router.route(e)

    def _focus(self, e) -> None:
        w = e.widget
        if not isinstance(w, tk.Misc) or not self.overflow or not self._inside(w):
            return
        if getattr(self.app, "_alt_pressing", False):
            return     # фокус от щелчка мышью: кнопка уже видна, прокрутка увела бы её из-под курсора
        scr = self._current()
        pages = getattr(scr, "pages", None)
        if isinstance(pages, dict):
            cur = getattr(scr, "current", None)
            if any(k != cur and str(w).startswith(f"{p}.") for k, p in pages.items()):
                return     # фокус взяла скрытая страница (читалка под «Обзором»): к ней не прокручиваем
        self.see(w)

    def see(self, w) -> None:
        try:
            y = w.winfo_rooty() - self.inner.winfo_rooty()
            hh = w.winfo_height()
            top = self.canvas.canvasy(0)
            vh = self.canvas.winfo_height()
            full = max(1, self.need)
            if y < top:
                self.canvas.yview_moveto(max(0, y - px(10)) / full)
            elif y + hh > top + vh:
                self.canvas.yview_moveto(max(0, y + hh + px(10) - vh) / full)
        except tk.TclError:
            pass


# ---------------------------------------------------------------------------
# Окно входа, вариант «Пульт-кабина»: сцена над карточками пилотов.
# Звездолёт — шлюз / терминал посадки (створки, табло, слайдшоу обоев космоса),
# Стимпанк — вход в мастерскую / реестр изобретателя в рамке ар-нуво.
# Живой предпросмотр: сцена перестраивается при каждом выборе скина или варианта.
# ---------------------------------------------------------------------------
LOGIN_STAGE = {
    "starship": (tr_("ШЛЮЗ · ТЕРМИНАЛ ПОСАДКИ"), tr_("Выберите пилота — створки шлюза откроются"), "CYAN"),
    "steampunk": (tr_("МАСТЕРСКАЯ · РЕЕСТР ИЗОБРЕТАТЕЛЯ"), tr_("Распишитесь в реестре — мастерская ждёт"), "AMBER"),
}
LOGIN_SLIDE_MS = 7000


def login_wallpapers(profile: str) -> list[Path]:
    d = WALL_DIR / profile
    try:
        return sorted(q for q in d.glob("*.*") if q.suffix.lower() in (".jpg", ".png"))
    except OSError:
        return []


class LoginStage(tk.Frame):
    """Сцена окна входа. ``set(profile, variant, pair)`` — показать/спрятать и перерисовать."""

    def __init__(self, master, height: int = 130) -> None:
        super().__init__(master, bg=theme.BG)
        self.h = height
        self.profile = None
        self.shown = False
        self.pair = ""
        self.paths: list[Path] = []
        self.i = 0
        self.photo = None
        self.cv = None
        self._job = None
        self._paint_job = None

    def set(self, profile: str, variant: str, pair: str = "") -> bool:
        show = variant == "alt" and profile in LOGIN_STAGE
        self.pair = pair
        self._cancel()
        for w in self.winfo_children():
            w.destroy()
        self.cv = None
        self.configure(bg=theme.BG)
        self.shown = show
        if not show:
            return False
        self.profile = profile
        self.paths = login_wallpapers(profile)
        random.Random(len(self.paths)).shuffle(self.paths)
        frame = wrap(self, profile, edge=10)
        frame.pack(fill=tk.BOTH, expand=True)
        self.cv = tk.Canvas(frame.inner, height=px(self.h), bg=theme.BG2, highlightthickness=0, bd=0)
        self.cv.living_skip = True
        self.cv.pack(fill=tk.BOTH, expand=True)
        self.cv.bind("<Configure>", lambda _e: self._schedule())
        self._job = self.after(LOGIN_SLIDE_MS, self._next)
        return True

    def dispose(self) -> None:
        """Снять таймеры слайдшоу и отпустить картинку — сцена больше не нужна."""
        self._cancel()
        self.photo = None
        self.paths = []

    def destroy(self) -> None:
        self.dispose()
        super().destroy()

    def _cancel(self) -> None:
        for a in ("_job", "_paint_job"):
            j = getattr(self, a)
            if j is not None:
                try:
                    self.after_cancel(j)
                except tk.TclError:
                    pass
                setattr(self, a, None)

    def _schedule(self) -> None:
        if self._paint_job is not None:
            try:
                self.after_cancel(self._paint_job)
            except tk.TclError:
                pass
        self._paint_job = self.after(60, self._paint)

    def _next(self) -> None:
        self._job = None
        if not self.shown or not self.winfo_exists():
            return
        if self.paths:
            self.i = (self.i + 1) % len(self.paths)
            self._paint()
        self._job = self.after(LOGIN_SLIDE_MS, self._next)

    def _paint(self) -> None:
        self._paint_job = None
        cv = self.cv
        if cv is None or not cv.winfo_exists():
            return
        w, h = cv.winfo_width(), cv.winfo_height()
        if w < 20 or h < 20:
            return
        cv.delete("all")
        prof = self.profile
        title, sub, tok = LOGIN_STAGE[prof]
        acc = getattr(theme, tok, theme.CYAN)
        if self.paths:
            im = _wall_image(prof, None, w, h, 0.45, self.paths[self.i % len(self.paths)])
            if im is not None:
                from PIL import ImageTk
                self.photo = ImageTk.PhotoImage(im, master=cv)
                cv.create_image(0, 0, image=self.photo, anchor="nw")
        if prof == "starship":
            self._airlock(cv, w, h, acc)
        else:
            self._nouveau(cv, w, h, acc)
        cx = w // 2
        cv.create_text(cx, h // 2 - px(16), text=tr_(title), fill=acc, font=theme.font(15, True))
        cv.create_text(cx, h // 2 + px(10), text=tr_(sub), fill=theme.TEXT, font=theme.font(9))
        if self.pair:
            cv.create_text(cx, h - px(14), text=self.pair, fill=theme.MUTED, font=theme.font(8, True))
        if len(self.paths) > 1:
            cv.create_text(w - px(84), px(14), anchor="e", fill=acc, font=theme.font(8, True),
                           text=f"◆ {self.i % len(self.paths) + 1} / {len(self.paths)}")

    def _airlock(self, cv, w, h, acc) -> None:
        """Створки шлюза: скошенные панели по краям, жёлто-чёрная разметка, табло."""
        d = min(w // 5, px(170))
        for side in (0, 1):
            x0 = 0 if side == 0 else w
            sgn = 1 if side == 0 else -1
            pts = [x0, 0, x0 + sgn * d, 0, x0 + sgn * (d - px(26)), h // 2, x0 + sgn * d, h, x0, h]
            cv.create_polygon(*pts, fill=theme.BG2, outline=acc, width=2, stipple="gray50")
            for k in range(6):
                y = px(8) + k * (h - px(16)) // 6
                cv.create_line(x0 + sgn * px(6), y, x0 + sgn * px(22), y + px(10), fill=theme.AMBER, width=px(3))
        cv.create_rectangle(w // 2 - px(110), px(6), w // 2 + px(110), px(24), outline=acc)
        cv.create_text(w // 2, px(15), text=tr_("ДОК 7 · ДАВЛЕНИЕ НОРМА"), fill=theme.GREEN, font=theme.font(7, True))

    def _nouveau(self, cv, w, h, acc) -> None:
        """Ар-нуво: изогнутые латунные стебли и завитки по углам, шестерня-печать реестра."""
        col = theme.AMBER
        r = min(h // 2, px(60))
        for (x, y, a0) in ((0, 0, 270), (w, 0, 180), (0, h, 0), (w, h, 90)):
            for k in (1.0, 0.72, 0.46):
                rr = int(r * k)
                cv.create_arc(x - rr, y - rr, x + rr, y + rr, start=a0, extent=90, style="arc", outline=col, width=2)
        cv.create_line(px(70), h - px(26), w // 2 - px(130), h - px(26), fill=col, width=2, smooth=True)
        cv.create_line(w // 2 + px(130), h - px(26), w - px(70), h - px(26), fill=col, width=2)
        draw_gear(cv, w - px(70), h // 2, px(22), 10, theme.BG2, col)
        cv.create_text(w - px(70), h // 2, text="№", fill=acc, font=theme.font(10, True))


# ---------------------------------------------------------------------------
# Настройки в «Пульт-кабине»: вместо вкладок — все группы одна под другой в
# прокрутке, каждая сворачивается заголовком «▾ / ▸». Свёрнутые запоминаются
# у пилота (alt_settings_closed). Кнопки вкладок остаются: раскрывают группу и
# прокручивают к ней — горячие клавиши Alt+1…4 / Ctrl+Tab работают как раньше.
# ---------------------------------------------------------------------------
SECTION_KEY = "alt_settings_closed"


def settings_sections(scr) -> None:
    pnl0 = scr.tabs[next(iter(scr.tabs))][0]
    host = pnl0.master
    host.grid_rowconfigure(0, weight=0)
    st = scr.app.store.settings
    closed = set(st.get(SECTION_KEY) or [])
    scr._alt_sections = {}

    def title(key):
        return scr.tab_btns[key]._text.split(" · ")[0]

    def set_open(key, open_, save=True):
        pnl, head = scr._alt_sections[key]
        head.set_text(("▾ " if open_ else "▸ ") + title(key))
        head.set_active(open_)
        if open_:
            pnl.grid()
            closed.discard(key)
        else:
            pnl.grid_remove()
            closed.add(key)
        if save:
            st[SECTION_KEY] = sorted(closed)
            try:
                scr.app.store.save_settings()
            except Exception:  # noqa: BLE001 — сохранение свёрток не критично
                pass
        _later(scr.app, 60)

    for i, (key, (pnl, _inner)) in enumerate(scr.tabs.items()):
        head = HudButton(host, "▾ " + title(key), lambda k=key: set_open(k, k in closed),
                         height=28, font_size=10, color=theme.AMBER)
        head.grid(row=2 * i, column=0, sticky="w", pady=(px(8) if i else 0, px(2)))
        pnl.grid(row=2 * i + 1, column=0, sticky="nsew")
        scr._alt_sections[key] = (pnl, head)
        if key in closed:
            set_open(key, False, save=False)

    def show_tab(key):
        scr.current_tab = key
        for k, b in scr.tab_btns.items():
            b.set_active(k == key)
        if key in closed:
            set_open(key, True)
        vp = getattr(scr.app, "_alt_view", None)
        if vp is not None:
            scr.after(80, lambda: vp.see(scr._alt_sections[key][1]))

    scr.show_tab = show_tab
    scr._alt_set_open = set_open


# ---------------------------------------------------------------------------
# «Меньше кнопок на каждом уровне»: в строке кнопок экрана остаются видимыми не
# больше ROW_MAX (активные — всегда), остальные убираются в кнопку «⋯ ЕЩЁ» —
# список команд в стиле скина. Сами кнопки не пересоздаются: список вызывает
# их invoke(), поэтому функции и состояния те же, что в классическом виде.
# ---------------------------------------------------------------------------
ROW_MAX = 4
MORE_LABEL = {"starship": tr_("⋯ КОНСОЛЬ"), "steampunk": tr_("⚙ ЯЩИК"), "generic": tr_("⋯ ЕЩЁ")}


def _is_cmd(w) -> bool:
    return isinstance(w, HudButton) and not isinstance(w, AltNavButton) and not getattr(w, "_alt_more", False)


class RowCompactor:
    """Состояние одной свёрнутой строки кнопок."""

    def __init__(self, row: tk.Misc, buttons: list, profile: str) -> None:
        self.row, self.buttons, self.profile = row, buttons, profile
        self.info = {}
        for b in buttons:
            i = dict(b.pack_info())
            i.pop("in", None)
            self.info[b] = i
        side = self.info[buttons[-1]].get("side", "left")
        self.more = HudButton(row, f"{tr_(MORE_LABEL.get(profile, MORE_LABEL['generic']))} · {0}", self.popup,
                              height=30, font_size=8, color=theme.AMBER)
        self.more._alt_more = True
        self.more.pack(side=side, padx=px(3), after=buttons[-1])
        row._alt_row = self
        self.hidden: list = []
        self.slot_btn = None      # кнопка в слоте строки заголовка, если этот ряд там показан
        self.apply()

    def button(self):
        """Видимая кнопка списка: в слоте заголовка или своя в ряду."""
        return self.slot_btn if self.slot_btn is not None else self.more

    def alive(self) -> list:
        out = []
        for b in self.buttons:
            try:
                if b.winfo_exists():
                    out.append(b)
            except tk.TclError:
                pass
        self.buttons = out
        return out

    def apply(self) -> None:
        bs = self.alive()
        if not bs:
            return
        actives = [b for b in bs if getattr(b, "_active", False)]
        protected = [b for b in bs if getattr(b, "_alt_nocompact", False)]
        # ряд-выбор (одна активная из ≥3) → выпадающий список «текущее ▾»: место под обои
        choice = len(bs) >= 3 and len(actives) == 1
        if choice:
            keep = set(protected)
        elif len(bs) <= ROW_MAX:
            keep = set(bs)
        else:
            keep = [b for b in bs if getattr(b, "_active", False) or getattr(b, "_alt_nocompact", False)]
            for b in bs:
                if len(keep) >= ROW_MAX - 1:
                    break
                if b not in keep:
                    keep.append(b)
            keep = set(keep)
        keep = self._fit_width(bs, keep)
        for b in bs:
            b.pack_forget()
        # «ещё» должна быть упакована, иначе pack(before=…) падает и кнопки теряются
        if self.more.winfo_manager() != "pack":
            self.more.pack(side=self.info[bs[-1]].get("side", "left"), padx=px(3))
        for b in bs:
            if b in keep:
                b.pack(**self.info[b], before=self.more)
        self.hidden = [b for b in bs if b not in keep]
        try:
            if choice:
                self.more.set_text(f"{actives[0]._text}  ▾")
                self._place("left")
            elif self.hidden:
                self.slot_btn = None
                self.more.set_text(f"{tr_(MORE_LABEL.get(self.profile, MORE_LABEL['generic']))} · {len(self.hidden)}")
                self._place("right")
            else:
                self.more.pack_forget()
        except tk.TclError:
            pass

    def _place(self, side: str) -> None:
        """Единое место во всех отсеках: список раздела - первым слева в своём ряду,
        «⋯ ещё» - у правого края ряда."""
        m = self.more
        if side == "left" and self.slot_btn is not None:
            m.pack_forget()          # показан в слоте заголовка; текст обновит sync_slot
            m._alt_kind = "slotted"
            return
        if side == "left":
            first = next((k for k in self.row.pack_slaves() if k is not m), None)
            if first is not None:
                m.pack(side="left", padx=px(3), before=first)
            else:
                m.pack(side="left", padx=px(3))
        else:
            m.pack(side="right", padx=px(3))
        m._alt_kind = "section" if side == "left" else "more"

    def _fit_width(self, bs: list, keep: set) -> set:
        """Сколько кнопок реально влезает в ширину ряда (без update_idletasks:
        берём уже посчитанную ширину; 1 px — ряд ещё не разложен)."""
        avail = _avail(self.row)
        if avail <= 1:
            return keep
        pad = px(8)
        others = 0
        for k in self.row.winfo_children():
            try:
                if k not in bs and k is not self.more and k.winfo_manager() == "pack" \
                        and _pack_side(k) in ("left", "right"):
                    others += k.winfo_reqwidth() + pad
            except tk.TclError:
                pass

        def need(ks):
            n = others + sum(b.winfo_reqwidth() + pad for b in bs if b in ks)
            return n + (self.more.winfo_reqwidth() + pad if len(ks) < len(bs) else 0)
        order = [b for b in reversed(bs) if not getattr(b, "_active", False)]
        keep = set(keep)
        while keep and need(keep) > avail and order:
            b = order.pop(0)
            keep.discard(b)
        return keep

    def entries(self) -> list[tuple[str, object, bool, bool]]:
        """(подпись, кнопка, активна, доступна) — для меню и для теста паритета."""
        return [(b._text, b, bool(getattr(b, "_active", False)), bool(getattr(b, "_enabled", True)))
                for b in self.hidden]

    def popup(self) -> None:
        DropList(self.more, self.entries(), self._run, self.profile)

    def _run(self, b) -> None:
        b.invoke()
        try:
            self.row.after(50, self.apply)
            if self.slot_btn is not None:   # подпись в слоте заголовка - после пересборки ряда
                _later(self.row.winfo_toplevel(), 80)
        except tk.TclError:
            pass


POLL_MS = 300


def _app_in_background(top) -> bool:
    """Программа в фоне? На Windows - по владельцу активного окна ОС (focus_displayof у Tk
    там врёт: блокировка переднего плана, тосты); иначе - по фокусу Tk."""
    if sys.platform == "win32":
        try:
            import ctypes
            u = ctypes.windll.user32
            hwnd = u.GetForegroundWindow()
            if not hwnd:
                return False
            pid = ctypes.c_ulong()
            u.GetWindowThreadProcessId(hwnd, ctypes.byref(pid))
            return pid.value != os.getpid()
        except Exception:  # noqa: BLE001 - запасной путь ниже
            pass
    return top.focus_displayof() is None


class DropList(tk.Toplevel):
    """Выпадающий список в стиле скина (вместо системного меню): рамка акцентного
    цвета, ✓ у активного пункта. Мышь, ↑ ↓ Enter, Esc и щелчок мимо — закрыть."""

    current: "DropList | None" = None

    def __init__(self, anchor, entries, run, profile: str = "generic") -> None:
        if DropList.current is not None:
            DropList.current.close()
        # родитель - окно, а не кнопка: перестройка ряда не должна убивать список
        super().__init__(anchor.winfo_toplevel())
        DropList.current = self
        self.overrideredirect(True)
        try:
            # без transient(): в Tk 9 на Windows overrideredirect+transient не показывается
            # поверх всего: иначе окно программы с -topmost (или чужое) закрывает список,
            # и он «открыт», но невидим. Список закрывается при уходе фокуса - не мешает.
            self.attributes("-topmost", True)
        except tk.TclError:
            pass
        self.run = run
        acc = theme.AMBER if profile == "steampunk" else theme.CYAN
        self.configure(bg=acc)
        box = tk.Frame(self, bg=theme.PANEL)
        box.pack(padx=px(2), pady=px(2))
        self.items: list = []
        self.cur = -1
        for text, b, active, enabled in entries:
            lab = tk.Label(box, text=("✓ " if active else "    ") + text, anchor="w", bg=theme.PANEL,
                           fg=(acc if active else theme.TEXT) if enabled else theme.FAINT,
                           font=theme.font(10, True), padx=px(12), pady=px(5), cursor="hand2")
            lab.pack(fill=tk.X)
            k = len(self.items)
            if enabled:
                lab.bind("<Button-1>", lambda _e, b=b: self.pick(b))
                lab.bind("<Enter>", lambda _e, k=k: self.hi(k))
            self.items.append((lab, b, enabled))
        self.anchor_w = anchor
        # позиция — в момент щелчка, от якоря, в пределах ЕГО монитора (окно могли перетащить)
        monitors.place_below(self, anchor)
        for seq, fn in (("<Escape>", lambda _e: self.close()), ("<Up>", lambda _e: self.step(-1)),
                        ("<Down>", lambda _e: self.step(1)), ("<Return>", lambda _e: self.enter()),
                        ("<space>", lambda _e: self.enter())):
            self.bind(seq, fn)
        # колесо мыши - по пунктам (Windows: delta, Linux: Button-4/5)
        self.bind("<MouseWheel>", lambda e: self.step(-1 if e.delta > 0 else 1))
        self.bind("<Button-4>", lambda _e: self.step(-1))
        self.bind("<Button-5>", lambda _e: self.step(1))
        for lab, _b, _en in self.items:
            lab.bind("<MouseWheel>", lambda e: self.step(-1 if e.delta > 0 else 1))
        # Закрытие не через <FocusOut>: на Windows фокус у overrideredirect-окна ненадёжен,
        # и список закрывался сам сразу после щелчка. Закрываем щелчком мимо, Esc, уходом
        # из программы (опрос), выбором пункта.
        self._top = anchor.winfo_toplevel()
        self._click_id = self._top.bind("<Button-1>", self._outside, add="+")
        self.after(1, self._clamp)
        self.focus_force()
        self.step(1)
        self.after(POLL_MS, self._check_focus)

    def _clamp(self) -> None:
        try:
            w, h = self.winfo_reqwidth(), self.winfo_reqheight()
            x, y = monitors.below_pos(self.anchor_w, w, h)
            # список не вылезает за окно программы: не влез вниз - открываем вверх
            top = self._top
            win_bottom = top.winfo_rooty() + top.winfo_height()
            a_top = self.anchor_w.winfo_rooty()
            win_top = top.winfo_rooty()
            below_room = win_bottom - y
            above_room = a_top - win_top
            if h > below_room and h > above_room and not getattr(self, "_compact", False):
                # не влез ни вниз, ни вверх - сначала плотнее строки
                self._compact = True
                for lab, _b, _en in self.items:
                    lab.configure(pady=px(1))
                self.update_idletasks()
                return self._clamp()
            if h > below_room and above_room > below_room:
                y = max(win_top, a_top - h)
                h = min(h, above_room)
            else:
                h = min(h, max(below_room, px(80)))
            self.geometry(f"{w}x{h}+{x}+{y}")
        except tk.TclError:
            pass

    def _outside(self, e) -> None:
        """Щелчок в окне программы (не в списке): закрыть; по своей кнопке - откроется заново."""
        if e.widget is not self.anchor_w:
            self.close()

    def _check_focus(self) -> None:
        """Программа ушла в фон (Alt+Tab, другое окно) - список закрываем."""
        if DropList.current is not self:
            return
        try:
            if _app_in_background(self._top) and self.focus_displayof() is None:
                # два опроса подряд: Windows на миг отдаёт фокус уведомлениям и т.п.
                self._bg_hits = getattr(self, "_bg_hits", 0) + 1
                if self._bg_hits >= 2:
                    self.close()
                    return
            else:
                self._bg_hits = 0
            self.after(POLL_MS, self._check_focus)
        except (tk.TclError, KeyError):
            self.close()

    def hi(self, k: int) -> None:
        for n, (lab, _b, _en) in enumerate(self.items):
            lab.configure(bg=blend(theme.PANEL, theme.AMBER, 0.25) if n == k else theme.PANEL)
        self.cur = k

    def step(self, d: int) -> None:
        ok = [n for n, it in enumerate(self.items) if it[2]]
        if not ok:
            return
        if self.cur not in ok:
            self.hi(ok[0] if d > 0 else ok[-1])
        else:
            self.hi(ok[(ok.index(self.cur) + d) % len(ok)])

    def enter(self) -> None:
        if 0 <= self.cur < len(self.items) and self.items[self.cur][2]:
            self.pick(self.items[self.cur][1])

    def pick(self, b) -> None:
        self.close()
        self.run(b)

    def close(self) -> None:
        if DropList.current is self:
            DropList.current = None
        try:
            self._top.unbind("<Button-1>", self._click_id)
        except (tk.TclError, AttributeError):
            pass
        try:
            self.destroy()
        except tk.TclError:
            pass


def _pack_side(w) -> str:
    try:
        return str(w.pack_info().get("side", ""))
    except tk.TclError:
        return ""


def _avail(w) -> int:
    """Ширина, которую ряд реально может занять: своя, но не дальше правого края
    прокручиваемой области экрана (ряд может быть шире родителя и «уезжать» вправо)."""
    try:
        own = w.winfo_width()
        vp = getattr(w.winfo_toplevel(), "_alt_view", None)
        if vp is None or own <= 1:
            return own
        right = vp.canvas.winfo_rootx() + vp.canvas.winfo_width() - px(6)
        return max(1, min(own, right - w.winfo_rootx()))
    except tk.TclError:
        return 1


def _stack_panels(w, kids) -> bool:
    """Ряд крупных панелей бок о бок не влезает — переставить их столбиком (side=top)."""
    packed = [k for k in kids if k.winfo_manager() == "pack"]
    big = [k for k in packed if k.winfo_reqwidth() > px(180) and k.winfo_class() in ("Frame", "Canvas")
           and k.winfo_children()]
    starved = [k for k in packed if k.winfo_width() <= 1 and k.winfo_reqwidth() > px(40)
               and _pack_side(k) in ("left", "right") and not _is_cmd(k)]
    if starved and sum(1 for k in packed if _is_cmd(k)) >= 3:
        return False  # ряд вкладок не ставим столбцом: его свернёт compact() в <текущее ▾>
    if starved:   # сосед-панель «съела» ширину: всё боковое — столбиком
        for k in packed:
            if _pack_side(k) in ("left", "right"):
                k.pack_configure(side=tk.TOP, anchor="w")
        return True
    if len(big) < 2 or any(_pack_side(k) not in ("left", "right") for k in big):
        return False
    for k in big:
        k.pack_configure(side=tk.TOP, fill=tk.X, expand=False)
    return True


def _stack_grid(w) -> bool:
    """Сетка из нескольких колонок крупных панелей не влезает по ширине (первые колонки
    съедают всё, последние получают 1 px) — перестроить в одну колонку, сверху вниз."""
    slaves = w.grid_slaves()
    if getattr(w, "_alt_responsive", False):
        return False     # сетка сама подбирает число колонок под ширину
    if len(slaves) < 2 or getattr(w, "_alt_stacked", False):
        return False
    info = [(k, k.grid_info()) for k in slaves]
    cols = {int(i.get("column", 0)) for _k, i in info}
    if len(cols) < 2 or not any(k.winfo_reqwidth() > px(180) for k, _i in info):
        return False
    info.sort(key=lambda t: (int(t[1].get("row", 0)), int(t[1].get("column", 0))))
    ncol, nrow = max(cols) + 1, max(int(i.get("row", 0)) + int(i.get("rowspan", 1)) for _k, i in info)
    for c in range(ncol):
        w.grid_columnconfigure(c, weight=1 if c == 0 else 0, minsize=0, uniform="")
    for r in range(max(nrow, len(info))):
        w.grid_rowconfigure(r, weight=0, minsize=0, uniform="")
    for n, (k, i) in enumerate(info):
        k.grid_configure(row=n, column=0, columnspan=1, rowspan=1, sticky="nsew")
    w._alt_stacked = True
    return True


def _shrink_overflow(root, skip=None) -> int:
    """Ряды, которые в узком окне шире своего места: pack отдаёт последним кнопкам 0 px
    и они пропадают. Ужимаем «резиновых» соседей — поля ввода (они всё равно растянутся
    fill/expand) и длинные подписи (перенос строк). Только конфигурация, без update_idletasks."""
    n = 0
    stack = [root]
    while stack:
        w = stack.pop()
        if skip is not None and w is skip:
            continue
        try:
            kids = w.winfo_children()
            over = w.winfo_width() > 1 and w.winfo_reqwidth() > _avail(w) + 2
        except tk.TclError:
            continue
        stack.extend(k for k in kids if not isinstance(k, (tk.Text, tk.Listbox)))
        if not over:
            continue
        try:
            if _stack_grid(w) or _stack_panels(w, kids):
                n += 1
                continue
        except tk.TclError:
            pass
        for k in kids:
            try:
                cls = k.winfo_class()
                if cls in ("Entry", "TEntry", "Spinbox", "TCombobox") and int(k.cget("width")) > ENTRY_MIN:
                    k.configure(width=ENTRY_MIN); n += 1
                elif cls == "Text" and int(k.cget("width")) > 20:
                    k.configure(width=20); n += 1
                elif cls == "Label" and len(str(k.cget("text"))) > 16 and not int(k.cget("wraplength") or 0):
                    k.configure(wraplength=max(px(160), w.winfo_width() // 3)); n += 1
            except (tk.TclError, ValueError):
                pass
    return n


NAV_SIDES = ("left", "right", "top", "bottom")
ENTRY_MIN = 20          # поле ввода не уже 20 знаков: подсказка (<СКАНИРОВАТЬ СЛОВО>) видна целиком


def compact(root, profile: str = "generic", skip=None) -> int:
    """Пройти по дереву ``root`` и свернуть длинные строки кнопок. Возвращает число строк.
    ``skip`` — рабочая страница: её не трогаем (правило «глубинных окон»)."""
    n = 0
    stack = [root]
    while stack:
        w = stack.pop()
        if (skip is not None and w is skip) or getattr(w, "_alt_nocompact", False):
            continue      # _alt_nocompact: блок разложен как в классике (не сворачивать в «КОНСОЛЬ»)
        try:
            kids = w.winfo_children()
        except tk.TclError:
            continue
        rc = getattr(w, "_alt_row", None)
        if rc is not None:
            new = [k for k in kids if _is_cmd(k) and k not in rc.buttons and k.winfo_manager() == "pack"
                   and _pack_side(k) in NAV_SIDES]
            if new:   # экран дорисовал кнопки — пересобрать строку
                for b in new:
                    i = dict(b.pack_info()); i.pop("in", None)
                    rc.info[b] = i
                rc.buttons = [k for k in kids if k in rc.info]
            rc.apply()
            n += 1
        else:
            # ряд (left/right) или столбец (top/bottom) вкладок - сворачиваются одинаково
            btns = [k for k in kids if _is_cmd(k) and k.winfo_manager() == "pack" and _pack_side(k) in NAV_SIDES]
            nact = sum(1 for b in btns if getattr(b, "_active", False))
            try:
                side_kids = [k for k in kids if k.winfo_manager() == "pack" and _pack_side(k) in ("left", "right")]
                over = len(btns) >= 2 and w.winfo_width() > 1 and \
                    sum(k.winfo_reqwidth() + px(8) for k in side_kids) > _avail(w)
            except tk.TclError:
                over = False
            if len(btns) > ROW_MAX or (len(btns) >= 3 and nact == 1) or over:
                RowCompactor(w, btns, profile)
                n += 1
        stack.extend(k for k in kids if not isinstance(k, (tk.Text, tk.Listbox)))
    return n


def hidden_commands(root) -> list[tuple[str, object]]:
    """Все команды, убранные в «⋯ ЕЩЁ» под ``root``: (подпись, кнопка)."""
    out = []
    stack = [root]
    while stack:
        w = stack.pop()
        rc = getattr(w, "_alt_row", None)
        if rc is not None:
            out += [(t, b) for t, b, _a, _e in rc.entries()]
        try:
            stack.extend(w.winfo_children())
        except tk.TclError:
            pass
    return out


# ---------------------------------------------------------------------------
# Правило «глубинных окон»: рабочая страница (сеанс карточек, урок, читалка) видна
# целиком, как в классике — без прокрутки поверх, без баннера, без сворачивания её
# кнопок в «ещё»; ширина ограничена и по центру. Экран сообщает о ней методом
# ``alt_working() -> (страница, макс. ширина px) | None``. Классика этот метод не вызывает.
# ---------------------------------------------------------------------------

def working_page(scr):
    fn = getattr(scr, "alt_working", None)
    if fn is None:
        return None
    try:
        return fn()
    except Exception:  # noqa: BLE001
        return None


def card_width(avail: int, maxw: int) -> int:
    """Ширина рабочей страницы: не шире maxw; в узком окне — всё окно (минимум не режем)."""
    return max(0, min(avail, maxw))


BANNER_MIN_WIN_H = 900   # ниже — декоративный баннер сворачивается (контролы влезают в экран)


def apply_working(app, scr) -> bool:
    wp = working_page(scr)
    ban = getattr(app, "_alt_banner", None)
    if ban is not None:
        try:
            if not hasattr(ban, "_alt_h"):
                ban._alt_h = int(ban.cget("height"))
            try:
                short = app.winfo_height() < BANNER_MIN_WIN_H    # низкое окно: баннер прячем ради содержимого
            except tk.TclError:
                short = False
            ban.configure(height=1 if (wp or short) else ban._alt_h)
        except tk.TclError:
            pass
    app._alt_working = wp is not None
    if wp:
        page, maxw = wp
        try:
            avail = page.master.winfo_width()
            if avail > 4:
                pad = max(0, (avail - card_width(avail, px(maxw))) // 2)
                if page.grid_info() and int(str(page.grid_info().get("padx", 0)).split()[0]) != pad:
                    page.grid_configure(padx=pad)
        except (tk.TclError, ValueError):
            pass
    return wp is not None


def refresh_screen(app) -> None:
    """Свернуть строки кнопок текущего экрана и подменю, пересчитать прокрутку."""
    if DropList.current is not None or getattr(app, "_alt_pressing", False):
        _later(app)            # открыт список или кнопка мыши зажата: не трогаем экран (иначе он теряет фокус и закрывается)
        return
    prof = getattr(app, "_alt_profile", "generic")
    scr = (getattr(app, "screens", None) or {}).get(getattr(app, "current", None))
    try:
        if scr is not None:
            apply_working(app, scr)
            wp = working_page(scr)
            skip = wp[0] if wp else None
            if _shrink_overflow(scr, skip):
                _later(app, 80)       # пересчитать после того, как Tk разложит ужатые ряды
            compact(scr, prof, skip)
            tune_hud(scr)
        if getattr(app, "subnav", None) is not None:
            compact(app.crumbs, prof)
        sync_slot(app, scr, prof)
    except tk.TclError:
        pass
    vp = getattr(app, "_alt_view", None)
    if vp is not None:
        vp.relayout()


def tune_hud(root) -> None:
    """alt: табло без наложения подписи на цифру, дорожка кольца видна на любом скине
    (через атрибуты виджетов hud, классика их не включает)."""
    from stamina.hud import Readouts, RingGauge
    q = [root]
    while q:
        w = q.pop()
        try:
            q.extend(w.winfo_children())
        except tk.TclError:
            continue
        if isinstance(w, Readouts) and not w.stack:
            w.stack = True
            w._request_draw()
        elif isinstance(w, RingGauge) and w.track is None:
            w.track = blend(theme.PANEL, theme.MUTED, 0.75)
            w._request_draw()


def _section_rows(app, scr) -> list:
    """Ряды-выбор («раздел ▾») текущего экрана (сначала подменю мостика), по порядку дерева."""
    out = []
    sub = getattr(app, "subnav", None)
    # подменю мостика упаковано только на мостике (до отрисовки окна ismapped ещё 0)
    crumbs = getattr(app, "crumbs", None) if sub is not None and sub.winfo_manager() else None
    roots = [r for r in (crumbs, scr) if r is not None]
    for root in roots:
        q = [root]
        while q:
            w = q.pop(0)
            rc = getattr(w, "_alt_row", None)
            if rc is not None and getattr(rc.more, "_alt_kind", "") in ("section", "slotted"):
                out.append(rc)
            try:
                q.extend(w.winfo_children())
            except tk.TclError:
                pass
    return out


SLOT_GAP = 14


def overview_label() -> str:
    """Подпись единой кнопки шапки - одна во всех отсеках и скинах."""
    return f"{tr_('ОБЗОР')}  ▾"


def sync_slot(app, scr, prof: str) -> None:
    """Первый ряд-выбор экрана уходит в меню «ОБЗОР ▾» шапки (его кнопка в ряду прячется);
    кнопка «ОБЗОР ▾» есть всегда, даже если у отсека один экран."""
    if getattr(app, "_alt_slot", None) is None:
        return
    old = getattr(app, "_alt_slot_owner", None)
    rows = _section_rows(app, scr) if scr is not None else []
    rc = rows[0] if rows else None
    if old is not None and old is not rc:
        old.slot_btn = None
    btn = app._alt_slot_btn
    if btn._text != overview_label():
        btn.set_text(overview_label())
    if not btn.winfo_manager():
        btn.pack(side=tk.LEFT)
    app._alt_slot_owner = rc
    if rc is None:
        return
    rc.more.pack_forget()
    rc.more._alt_kind = "slotted"
    rc.slot_btn = btn


def overview_entries(app) -> list:
    """Пункты «ОБЗОР ▾»: все экраны отсека, ✓ у текущего. Без ряда-выбора - один пункт (текущий)."""
    rc = getattr(app, "_alt_slot_owner", None)
    if rc is not None:
        return rc.entries()
    title = getattr(app, "_alt_title", None)
    text = title.cget("text").strip() if title is not None else ""
    return [(text or overview_label(), None, True, True)]


def _slot_popup(app) -> None:
    rc = getattr(app, "_alt_slot_owner", None)
    run = rc._run if rc is not None else (lambda _b: None)
    DropList(app._alt_slot_btn, overview_entries(app), run, getattr(app, "_alt_profile", "generic"))


def _later(app, delay: int = 250) -> None:
    job = getattr(app, "_alt_refresh_job", None)
    if job is not None:
        try:
            app.after_cancel(job)
        except tk.TclError:
            pass

    def run():
        app._alt_refresh_job = None
        if DropList.current is not None:
            # список открыт: пересборка экрана отняла бы фокус и закрыла его -
            # откладываем до закрытия
            app._alt_refresh_job = app.after(delay, run)
            return
        refresh_screen(app)
    app._alt_refresh_job = app.after(delay, run)


def make_content(app, host) -> tk.Frame:
    """``app.content`` для alt: внутренняя рамка окна с прокруткой."""
    vp = ScrollViewport(host, app, theme.BG, getattr(app, "_alt_profile", "generic"))
    vp.pack(fill=tk.BOTH, expand=True)
    app._alt_view = vp
    app._alt_page_hook = lambda: (_later(app, 1), _sync_title(app))   # экран сменил внутреннюю страницу
    # после любого щелчка экран мог дорисовать кнопки (вкладка, список) — свернуть их
    app._alt_pressing = False

    def _press(_e):
        app._alt_pressing = True

    def _release(_e):
        app._alt_pressing = False
        _later(app)
    app.bind_all("<ButtonPress-1>", _press, add="+")
    app.bind_all("<ButtonRelease-1>", _release, add="+")
    return vp.inner


# ---------------------------------------------------------------------------
# Сборка рамы
# ---------------------------------------------------------------------------

def build_chrome(app) -> tk.Frame:
    """Собрать раму альтернативного вида на ``app`` (Cockpit). Возвращает рамку,
    в которую кабина кладёт ``content`` (справа от дока)."""
    from stamina import tips
    from stamina.hud import HudButton as HB
    prof = profile_id()
    pdata = PROFILES[prof]
    app._alt_profile = prof
    st = app.store.settings
    BG, PANEL = theme.BG, theme.PANEL
    head_bg = blend(BG, theme.AMBER, 0.06) if prof == "steampunk" else BG
    app._compact = True

    OrnamentBand(app, prof, "top", height=12 if prof == "steampunk" else 10).pack(fill=tk.X)
    head = tk.Frame(app, bg=head_bg)
    head.pack(fill=tk.X, padx=0)
    logo = tk.Canvas(head, bg=head_bg, highlightthickness=0, width=px(200), height=px(44))
    logo.pack(side=tk.LEFT, padx=(px(10), 0), pady=px(4))
    app._draw_logo(logo)

    right = tk.Frame(head, bg=head_bg)
    right.pack(side=tk.RIGHT, padx=(0, px(10)))
    app.clock = tk.Label(right, text="", bg=head_bg, fg=theme.CYAN, font=theme.font(14, True, mono=True))
    app.clock.pack(side=tk.RIGHT, padx=(px(10), 0))
    app.rank_label = tk.Canvas(right, bg=head_bg, highlightthickness=0, height=px(44), width=px(190),
                               cursor="hand2")
    app.rank_label.pack(side=tk.RIGHT, padx=px(6))
    app.rank_label.bind("<Button-1>", lambda _e: app.pilot_menu())
    app.btn_tools = HB(right, f"☰ {tr_(pdata['drawer'])} · F8", lambda: toggle_drawer(app), height=36,
                       font_size=9, color=theme.CYAN)
    app.btn_tools.pack(side=tk.RIGHT, padx=px(4))
    # СЛАЙДЫ — прямо в шапке: запуск слайдшоу не прячется в полку (PgUp — то же)
    app.btn_slides = HB(right, tr_("СЛАЙДЫ"), lambda: app.idle.open(), height=36, font_size=9, width=90,
                        color=theme.CYAN)
    app.btn_slides.pack(side=tk.RIGHT, padx=px(4))
    app.btn_help = HB(right, "? F1", app.open_help, height=36, font_size=9, width=60, color=theme.AMBER)
    app.btn_help.pack(side=tk.RIGHT, padx=px(4))
    if getattr(app, "pilot", None) is not None:
        from stamina import comm_mini
        comm_mini.add_button(app, right, make=HB)
    app.btn_orion = HB(right, tr_("ОРИОН"), app._call_orion, height=36, font_size=9, width=90,
                       color=theme.GREEN)
    app.btn_orion._alt_nocompact = True
    app.btn_orion.pack(side=tk.RIGHT, padx=px(4))

    mid = tk.Frame(head, bg=head_bg)
    mid.pack(side=tk.LEFT, fill=tk.X, expand=True, padx=px(16))
    # шапка отсека одна для всех (ПРАВИЛА НАВИГАЦИИ, docs/ALT_UI.md): строка 1 - заголовок
    # и сразу справа от него «ОБЗОР ▾» (всегда, в каждом отсеке, тот же отступ); строка 2 -
    # подзаголовок. Шапка вне прокрутки - кнопка не уезжает и не сворачивается.
    trow = tk.Frame(mid, bg=head_bg)
    trow.pack(side=tk.TOP, anchor="w", fill=tk.X)
    # хлебные крошки: предки текущего экрана (кликабельны) › заголовок › ОБЗОР ▾
    app._alt_crumbs = tk.Frame(trow, bg=head_bg)
    app._alt_crumbs.pack(side=tk.LEFT, anchor="w")
    app._alt_crumbs_key = None
    app._alt_title = tk.Label(trow, text="", bg=head_bg, fg=theme.TEXT, font=theme.font(16, True), anchor="w")
    app._alt_title.pack(side=tk.LEFT, anchor="w")
    app._alt_slot = tk.Frame(trow, bg=head_bg)
    app._alt_slot.pack(side=tk.LEFT, padx=(px(SLOT_GAP), 0))
    app._alt_slot_owner = None
    app._alt_slot_btn = OverviewButton(app._alt_slot, overview_label(), lambda: _slot_popup(app), height=30,
                                       font_size=9, color=theme.AMBER)
    app._alt_slot_btn._alt_more = True
    app._alt_slot_btn._alt_kind = "section"
    app._alt_slot_btn.pack(side=tk.LEFT)
    srow = tk.Frame(mid, bg=head_bg)
    srow.pack(side=tk.TOP, anchor="w", fill=tk.X)
    # подзаголовок переносится по словам, а не обрезается (узкая шапка, шрифт с засечками)
    sub = tk.Label(srow, text=tr_(pdata["subtitle"]), bg=head_bg, fg=theme.MUTED, font=theme.font(7, True),
                   anchor="w", justify="left", wraplength=px(260))
    sub.pack(side=tk.LEFT, anchor="w", fill=tk.X, expand=True, padx=(px(8), 0))
    app._alt_subtitle = sub
    app._alt_logo = logo
    app._alt_head_level = 0
    app.bind("<Configure>", lambda e: _fit_head(app, e) if e.widget is app else None, add="+")

    def _wrap_sub(e, lbl=sub):
        wl = max(px(80), int(e.width) - px(12))
        if abs(int(lbl.cget("wraplength")) - wl) > 4:
            lbl.configure(wraplength=wl)
    srow.bind("<Configure>", _wrap_sub)

    # «ПРИБОРЫ» — выдвижная полка (по умолчанию спрятана, F8)
    app._mini_row = tk.Frame(app, bg=blend(BG, theme.CYAN, 0.05))
    app._alt_drawer_open = False
    drawer_bg = app._mini_row["bg"]
    tk.Label(app._mini_row, text=tr_(pdata["drawer"]) + ":", bg=drawer_bg, fg=theme.MUTED,
             font=theme.font(8, True)).pack(side=tk.LEFT, padx=(px(12), px(6)), pady=px(4))
    app.btn_sound = HB(app._mini_row, tr_("♪ ЗВУК ВЫКЛ"), app.toggle_sound, height=32, font_size=9, width=116)
    app.btn_sound.pack(side=tk.LEFT, padx=px(3), pady=px(4))
    app.btn_screen = HB(app._mini_row, tr_("⛶ ЭКРАН"), app.toggle_fullscreen, height=32, font_size=9, width=104,
                        color=theme.CYAN)
    app.btn_screen.pack(side=tk.LEFT, padx=px(3))
    HB(app._mini_row, tr_("? СПРАВКА"), app.open_help, height=32, font_size=9, width=104,
       color=theme.AMBER).pack(side=tk.LEFT, padx=px(3))
    # звание в узкой шапке скрывается — меню пилота всегда есть здесь
    HB(app._mini_row, tr_("★ ПИЛОТ"), lambda: app.pilot_menu(), height=32, font_size=9, width=104,
       color=theme.AMBER).pack(side=tk.LEFT, padx=px(3))
    tk.Label(app._mini_row, text=tr_("F9 звук · PgDn экран"), bg=drawer_bg, fg=theme.MUTED,
             font=theme.font(8)).pack(side=tk.LEFT, padx=px(8))
    app._radio_mini = None
    try:
        from stamina.radio.minibark import RadioMiniBar
        app._radio_mini = RadioMiniBar(app._mini_row, app, draggable=False)  # в alt — своя панель
    except Exception:  # noqa: BLE001
        app._radio_mini = None
    app._alt_band = OrnamentBand(app, prof, "bottom", height=10)
    app._alt_band.pack(fill=tk.X)

    body = tk.Frame(app, bg=BG)
    body.pack(fill=tk.BOTH, expand=True)
    app._alt_body = body   # статус-строка кабины встаёт ниже этой рамки
    app._alt_wall = Wallpaper(body, prof, float(st.get("alt_wallpaper_dim", WALL_DIM)), wall_interval(st))
    # поля: широкие на большом экране (видны обои), узкие на маленьком — экран важнее
    _mw, _mh = monitors.area_size(app)
    small = _mw <= 1366 or _mh <= 800
    gap = px(8 if small else 14)    # обои видны вокруг панелей, но рабочее место важнее
    rail_bg = blend(BG, theme.AMBER, 0.05) if prof == "steampunk" else blend(BG, theme.CYAN, 0.03)
    rail_box = wrap(body, prof, bg=rail_bg, title=tr_(pdata["rail"]) if prof != "generic" else "", edge=10)
    rail_box.pack(side=tk.LEFT, fill=tk.Y, padx=(gap, 0), pady=gap)
    app._alt_frames = [rail_box]
    rail = AltRail(rail_box.inner, prof, rail_bg)
    rail.pack(fill=tk.BOTH, expand=True)
    app.nav_strip = rail
    app._alt_rail = rail
    hdr = tk.Frame(rail.inner, bg=rail_bg)
    hdr.pack(fill=tk.X, pady=(px(6), px(4)))
    app._alt_rail_label = tk.Label(hdr, text=tr_(pdata["rail"]), bg=rail_bg, fg=theme.MUTED,
                                   font=theme.font(8, True))
    app._alt_rail_label.pack(side=tk.LEFT, padx=px(10))
    app._alt_rail_toggle = HB(hdr, "◂", lambda: toggle_rail(app), width=28, height=24, font_size=9)
    app._alt_rail_toggle.pack(side=tk.RIGHT, padx=px(6))
    app.nav_buttons = {}
    for i, (name, title) in enumerate(app.SCREENS, 1):
        b = AltNavButton(rail.inner, title, lambda n=name: app.show_zone(n), profile=prof,
                         glyph_char=glyph(prof, name), width=RAIL_WIDE, height=38, font_size=9)
        if name == "bridge":
            b.bind("<Button-3>", lambda _e: app.bridge_menu())
        b.pack(side=tk.TOP, padx=px(6), pady=px(2), anchor="w")
        b.nav_menu = True
        tips.attach(b, lambda n=name, t=title, b=b: tips.zone_caption(t, n, [z for z, _t in app.SCREENS]) if b.narrow else "",
                    "right")
        app.nav_buttons[name] = b
    app._alt_rail_hint = tk.Label(rail.inner, text=tr_("Ctrl+1…{0} — отсеки").format(len(app.SCREENS)), bg=rail_bg,
                                  fg=theme.FAINT, font=theme.font(7))
    app._alt_rail_hint.pack(side=tk.TOP, pady=(px(4), 0))
    app._alt_gauge = None
    if prof in ("starship", "steampunk"):
        app._alt_gauge = GaugeCanvas(rail, prof, size=150)
        app._alt_gauge.pack(side=tk.BOTTOM, pady=px(8))
        app._alt_gauge_label = tk.Label(rail, text=tr_(pdata["gauge"]), bg=rail_bg, fg=theme.FAINT,
                                        font=theme.font(7, True))
        app._alt_gauge_label.pack(side=tk.BOTTOM)

    win = wrap(body, prof, bg=BG, edge=12)
    win.pack(side=tk.LEFT, fill=tk.BOTH, expand=True, padx=gap, pady=gap)
    app._alt_frames.append(win)
    col = win.inner
    app.crumbs = tk.Frame(col, bg=BG)
    app.crumbs.pack(fill=tk.X, padx=px(14), pady=(px(4), 0))
    app.crumb_path = tk.Frame(app.crumbs, bg=BG)
    # путь уже написан в шапке крупно; здесь его не показываем — строка отдана работе
    app.subnav = tk.Frame(app.crumbs, bg=BG)
    app.subnav.pack(side=tk.LEFT)
    app.subnav_buttons = {}
    app._alt_banner = None
    if prof in COMPARTMENTS:
        app._alt_banner = CompartmentBanner(col, prof, height=72, transition=bool(st.get("alt_transition", True)))
        app._alt_banner.pack(fill=tk.X, padx=px(14), pady=(px(4), 0))
    for i, (key, title) in enumerate(nav.BRIDGE_LEAVES, 1):
        b = HB(app.subnav, tr_(title), lambda k=key: app.show(k), height=26, font_size=8)
        b.pack(side=tk.LEFT, padx=px(2))
        b.nav_menu = True
        app.subnav_buttons[key] = b

    # плавающая панель радио справа (вид по скину, логика — плашки классики)
    app._alt_radio = None
    try:
        from stamina.radio.altpanel import AltRadioPanel
        app._alt_radio = AltRadioPanel(app, body, prof)
        body.bind("<Destroy>", lambda e, p=app._alt_radio: p.eng.unsubscribe(p._on_eng) if e.widget is body else None,
                  add="+")
    except Exception:  # noqa: BLE001
        app._alt_radio = None
    app.bind("<F8>", lambda _e: toggle_drawer(app) or "break")
    rail.bind("<Configure>", lambda e: _fit_rail(app, int(e.height)), add="+")
    if st.get("alt_rail_narrow", True):
        toggle_rail(app, narrow=True, save=False)
    return col


HEAD_LEVELS = (1700, 1400, 1150)   # логическая ширина окна (до px), ниже которой шапка ужимается


def _logo_text(c, show: bool) -> None:
    """Узкая шапка: только эмблема, без обрезанной надписи."""
    for i in c.find_all():
        if c.type(i) == "text":
            c.itemconfigure(i, state="normal" if show else "hidden")


def _fit_head(app, e) -> None:
    """Шапка без обрезки на 1024×768 / 1280×720: по мере сужения окна — короткая
    подпись «☰ F8», без звания (оно на полке «ПРИБОРЫ» → «ПИЛОТ»), без часов и
    подсказки в статус-строке, узкий логотип. Только pack/forget — без update_idletasks."""
    w = int(e.width) / max(0.01, px(100) / 100)
    level = sum(1 for t in HEAD_LEVELS if w < t)
    if level == getattr(app, "_alt_head_level", 0):
        return
    app._alt_head_level = level
    pdata = PROFILES[getattr(app, "_alt_profile", "generic")]
    try:
        app.btn_tools.set_text(f"☰ {tr_(pdata['drawer'])} · F8" if level < 1 else "☰ F8")
        if level >= 2:
            app.rank_label.pack_forget()
        elif not app.rank_label.winfo_manager():
            app.rank_label.pack(side=tk.RIGHT, padx=px(6), before=app.btn_tools)
        if level >= 3:
            app.clock.pack_forget()
            app.btn_help.pack_forget()          # F1 и «? СПРАВКА» на полке остаются
            app._alt_logo.configure(width=px(52))
            _logo_text(app._alt_logo, False)
            _title_font(app, 11)
        else:
            if not app.btn_help.winfo_manager():
                app.btn_help.pack(side=tk.RIGHT, padx=px(4), before=app.btn_orion)
            _title_font(app, 16)
            if not app.clock.winfo_manager():
                app.clock.pack(side=tk.RIGHT, padx=(px(10), 0), before=app.rank_label if app.rank_label.winfo_manager() else app.btn_tools)
            app._alt_logo.configure(width=px(200))
            _logo_text(app._alt_logo, True)
        hint = getattr(app, "_status_hint", None)
        if hint is not None:
            if level >= 2:
                hint.pack_forget()
            elif not hint.winfo_manager():
                hint.pack(side=tk.RIGHT, padx=px(10))
    except tk.TclError:
        pass


RAIL_BTN, RAIL_BTN_MIN = 38, 20


def _fit_rail(app, height: int) -> None:
    """Все отсеки в доке видны сразу: в низком окне кнопки становятся ниже, а не уходят за край."""
    bs = [b for b in app.nav_buttons.values() if isinstance(b, AltNavButton)]
    if not bs or height < 10:
        return
    gap = max(1, min(px(2), height // (len(bs) * 14)))
    free = height - px(34) - len(bs) * 2 * gap      # 34 — строка со стрелкой дока
    h = max(px(RAIL_BTN_MIN), min(px(RAIL_BTN), free // len(bs)))
    if (h, gap) == getattr(app, "_alt_rail_fit", None):
        return
    app._alt_rail_fit = (h, gap)
    for b in bs:
        b.configure(height=h)
        b.pack_configure(pady=gap)


def toggle_drawer(app, open_: bool | None = None) -> None:
    """Показать / спрятать полку «ПРИБОРЫ» (звук, экран, слайды, приёмник)."""
    want = (not getattr(app, "_alt_drawer_open", False)) if open_ is None else open_
    try:
        if want:
            app._mini_row.pack(fill=tk.X, before=app._alt_band)
        else:
            app._mini_row.pack_forget()
        app._alt_drawer_open = want
        app.btn_tools.set_active(want)
    except (tk.TclError, AttributeError):
        pass


def toggle_rail(app, narrow: bool | None = None, save: bool = True) -> None:
    """Свернуть док до значков / развернуть обратно (запоминается у пилота)."""
    want = (not app.store.settings.get("alt_rail_narrow", True)) if narrow is None else narrow
    for b in app.nav_buttons.values():
        if isinstance(b, AltNavButton):
            b.set_narrow(want)
            b.configure(width=px(RAIL_NARROW if want else RAIL_WIDE))
    try:
        app._alt_rail_toggle.set_text("▸" if want else "◂")
        if want:
            app._alt_rail_label.pack_forget()
            app._alt_rail_hint.pack_forget()
        else:
            app._alt_rail_label.pack(side=tk.LEFT, padx=px(10))
            app._alt_rail_hint.pack(side=tk.TOP, pady=(px(4), 0))
        if getattr(app, "_alt_gauge", None) is not None:
            if want:
                app._alt_gauge.pack_forget()
                app._alt_gauge_label.pack_forget()
            else:
                app._alt_gauge.pack(side=tk.BOTTOM, pady=px(8))
                app._alt_gauge_label.pack(side=tk.BOTTOM)
    except (tk.TclError, AttributeError):
        pass
    app.store.settings["alt_rail_narrow"] = want
    if save:
        try:
            app.store.save_settings()
        except Exception:  # noqa: BLE001
            pass


def on_screen(app) -> None:
    """После смены экрана: крупное имя отсека в шапке."""
    ban = getattr(app, "_alt_banner", None)
    if ban is not None:
        ban.set_zone(nav.zone_of(app.current))
    _later(app, 60)
    wall = getattr(app, "_alt_wall", None)
    if wall is not None:
        wall.set_zone(nav.zone_of(app.current))
    _sync_title(app)


# корневая страница экранов с вкладками (крошка на экран ведёт туда)
_SUB_ROOT = {"english": "overview", "speedread": "overview", "radio": "air", "orion": "chat"}


def _sub_path(app) -> list:
    """Внутренняя страница экрана (Английский) как последний сегмент пути."""
    root = _SUB_ROOT.get(app.current)
    if root is None:
        return []
    scr = getattr(app, "screens", {}).get(app.current)
    cur = getattr(scr, "current", None) or getattr(scr, "current_tab", None)
    if not cur or cur == root:
        return []
    try:
        if app.current != "english":
            b = getattr(scr, "tab_btns", {}).get(cur)
            return [(b._text if b is not None else cur, app.current)]
        from stamina.english.screen import SUBPAGES
        return [(dict(SUBPAGES).get(cur, cur), "english")]
    except Exception:  # noqa: BLE001
        return []


def _crumb_go(app, target: str) -> None:
    """Клик по крошке: свой же экран — на его первую страницу, иначе app.show."""
    if target == app.current and target in _SUB_ROOT:
        scr = getattr(app, "screens", {}).get(target)
        if scr is not None and getattr(scr, "_built", True):
            (getattr(scr, "show_tab", None) or scr.show)(_SUB_ROOT[target])
        return
    app.show(target)


def _sync_title(app) -> None:
    lbl = getattr(app, "_alt_title", None)
    if lbl is None:
        return
    segs = nav.path(app.current) + _sub_path(app)
    g = glyph(app._alt_profile, nav.zone_of(app.current) or "")
    _sync_crumbs(app, segs[:-1], g)
    last = segs[-1][0] if segs else ""
    lead = "" if len(segs) > 1 else f"{g}  "
    try:
        lbl.configure(text=f"{lead}{last}" if last else "")
    except tk.TclError:
        pass


CRUMB_SEP = "  \u203a  "


def _sync_crumbs(app, anc: list, g: str) -> None:
    """Предки пути (одна модель - nav.path) кликабельны и ведут на свой уровень через app.show.
    Перестраиваем только при смене пути: без штормов перерисовки."""
    fr = getattr(app, "_alt_crumbs", None)
    if fr is None:
        return
    key = (tuple(anc), g, getattr(app, "_alt_profile", ""))
    if key == app._alt_crumbs_key:
        return
    app._alt_crumbs_key = key
    for w in fr.winfo_children():
        w.destroy()
    if not anc:
        fr.pack_forget()
        return
    font = app._alt_title.cget("font")
    bg = fr.cget("bg")
    for i, (title, target) in enumerate(anc):
        text = (f"{g}  " if i == 0 else "") + title
        c = tk.Label(fr, text=text, bg=bg, fg=theme.AMBER, font=font, cursor="hand2")
        c._alt_crumb = target
        c.bind("<Button-1>", lambda _e, k=target: _crumb_go(app, k))
        c.bind("<Enter>", lambda _e, w=c: w.configure(fg=theme.TEXT))
        c.bind("<Leave>", lambda _e, w=c: w.configure(fg=theme.AMBER))
        c.pack(side=tk.LEFT)
        tk.Label(fr, text=CRUMB_SEP, bg=bg, fg=theme.MUTED, font=font).pack(side=tk.LEFT)
    if not fr.winfo_manager():
        fr.pack(side=tk.LEFT, anchor="w", before=app._alt_title)


def _title_font(app, size: int) -> None:
    f = theme.font(size, True)
    app._alt_title.configure(font=f)
    for w in app._alt_crumbs.winfo_children():
        w.configure(font=f)


def status_hint(n: int) -> str:
    return tr_("F1 справка и все клавиши · F8 приборы · Home Орион · Ctrl+1…{0} отсеки").format(n)


# Подписи профилей идут в tr_() не литералом — перечисляем их здесь, чтобы
# i18n-сборщик видел ключи (функция не вызывается).
def _i18n_keys() -> None:  # pragma: no cover
    tr_("БОРТОВОЙ КОМПЬЮТЕР · ОТСЕКИ КОРАБЛЯ"); tr_("МАСТЕРСКАЯ ИЗОБРЕТАТЕЛЯ · СМОТРОВЫЕ СТЁКЛА")
    tr_("ПУЛЬТ ПИЛОТА"); tr_("ОТСЕКИ"); tr_("РЫЧАГИ"); tr_("ПРИБОРЫ"); tr_("МАНОМЕТРЫ")
    tr_("РАДАР"); tr_("ДАВЛЕНИЕ"); tr_("⋯ КОНСОЛЬ"); tr_("⚙ ЯЩИК"); tr_("⋯ ЕЩЁ"); tr_("★ ПИЛОТ"); tr_("? СПРАВКА"); tr_("ОБЗОР")
    for prof in COMPARTMENTS.values():
        for title, _tok in prof.values():
            tr_(title)
