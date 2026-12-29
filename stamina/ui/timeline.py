from __future__ import annotations

import inspect
import tkinter as tk
import tkinter.font as tkfont
from dataclasses import dataclass, field

from stamina import monitors, skinkit, theme
from stamina.theme import blend, px


@dataclass
class TimelineItem:
    id: str
    label: str
    status: str | None = None
    unread: int = 0
    children: list["TimelineItem"] = field(default_factory=list)


class Timeline(tk.Canvas):
    """Interactive ribbon of ticks.

    orientation: horizontal|vertical. Items: list[dict|TimelineItem].

    With ``surface=`` the ticks are drawn as tagged items on a foreign canvas
    (the full-window slideshow), while this widget only owns the logic/events.
    ``region`` returns ``(x, y, w, h)`` in that canvas' coordinates.
    """

    def __init__(self, master, *, orientation: str = "horizontal", command=None,
                 on_hover=None, bg: str | None = None, scrim: str = "#0B0E14",
                 surface: tk.Canvas | None = None, region=None, tag: str | None = None,
                 dash_width=None, children_of=None, has_children=None, **kw):
        self.orientation = orientation
        self.command = command
        self.on_hover = on_hover
        self.surface = surface
        self.dash_width = int(dash_width) if dash_width is not None else px(30)
        self._region_fn = region
        self._tag = tag or f"timeline_{id(self):x}"
        self._children_of, self._has_children = children_of, has_children
        self._cols: list[_Column] = []      # списки: у чёрточки и дальше влево
        self._depth = 0                     # в скольких списках стоит курсор клавиатуры
        self._keys = False                  # списком ведут клавиши, а не мышь
        self._caption = False
        self._items: list[TimelineItem] = []
        self._active_id: str | None = None
        self._hover_id: str | None = None
        # Плавный рост штриха: 0 — обычный, 1 — рядом с курсором. Один таймер
        # на всю ленту, при достижении цели он сам останавливается.
        self._hover_progress: dict[str, float] = {}
        self._hover_targets: dict[str, float] = {}
        self._anim_job: str | None = None
        self._tick_boxes: dict[str, tuple[float, float, float, float]] = {}
        self._popup: tk.Frame | None = None
        self._popup_for: str | None = None
        self._popup_buttons: list[tk.Widget] = []
        self._popup_item: TimelineItem | None = None
        self._focus_idx: int = -1
        self._popup_auto_close_job: str | None = None
        self._item_boxes: dict[str, tuple[int, int, int, int]] = {}
        self._scroll = 0
        self._total = 0
        self._scrim = scrim
        bg = bg or theme.BG

        if surface is not None:
            # Never mapped: the visible drawing belongs to ``surface``.
            super().__init__(master, width=1, height=1, highlightthickness=0, bd=0)
            try:
                self.place_forget()
            except tk.TclError:
                pass
            self.canvas = surface
            self._bind_surface(surface)
        else:
            strip = px(40) if orientation == "horizontal" else px(52)
            w = kw.pop("width", strip if orientation == "vertical" else 200)
            h = kw.pop("height", strip if orientation == "horizontal" else 200)
            super().__init__(master, bg=bg, highlightthickness=0, width=w, height=h, **kw)
            self.canvas = self
            self.bind("<Configure>", lambda _e: self.redraw())
            self.bind("<Motion>", self._on_motion)
            self.bind("<Leave>", self._on_leave)
            self.bind("<Button-1>", self._on_click)
            self.bind("<MouseWheel>", self._on_wheel)
            self.bind("<Button-4>", lambda e: self._on_wheel(e, delta=120))
            self.bind("<Button-5>", lambda e: self._on_wheel(e, delta=-120))
        if surface is None:
            self.bind("<Left>", self._on_key_left)
            self.bind("<Right>", self._on_key_right)
            self.bind("<Up>", self._on_key_up)
            self.bind("<Down>", self._on_key_down)
            self.bind("<Return>", self._on_key_activate)
            self.bind("<KP_Enter>", self._on_key_activate)
            self.bind("<Escape>", lambda _e: self.close_popup())
            self.bind("<Tab>", self._on_tab)
            self.bind("<FocusOut>", lambda _e: self.after_idle(self._maybe_close_popup))

    def _bind_surface(self, surface: tk.Canvas) -> None:
        """Events follow the visible canvas when ribbons move over a work window."""
        surface.bind("<Motion>", self._on_surface_motion, add="+")
        surface.bind("<Button-1>", self._on_surface_click, add="+")
        surface.bind("<Leave>", lambda _e: self._on_leave(), add="+")
        surface.bind("<MouseWheel>", self._on_wheel, add="+")
        surface.bind("<Button-4>", lambda e: self._on_wheel(e, delta=120), add="+")
        surface.bind("<Button-5>", lambda e: self._on_wheel(e, delta=-120), add="+")

    def set_surface(self, surface: tk.Canvas) -> None:
        """Draw the same ribbon on another canvas (home photo ↔ work overlay)."""
        if surface is self.canvas:
            self.lift()
            return
        self.close_popup()
        old = self.canvas
        self.canvas = surface
        self.surface = surface
        if old is not None and old is not surface:
            try:
                old.delete(self._tag)
            except tk.TclError:
                pass
        self._bind_surface(surface)
        self.redraw()

    # --- geometry helpers -------------------------------------------------
    def _region(self) -> tuple[int, int, int, int]:
        if self._region_fn is not None:
            try:
                x, y, w, h = self._region_fn()
                return int(x), int(y), max(1, int(w)), max(1, int(h))
            except Exception:  # noqa: BLE001
                pass
        if self.surface is None:
            return 0, 0, max(1, self.winfo_width()), max(1, self.winfo_height())
        w = max(1, self.surface.winfo_width())
        h = max(1, self.surface.winfo_height())
        strip = px(40) if self.orientation == "horizontal" else px(52)
        if self.orientation == "horizontal":
            return 0, 0, w, strip
        return w - strip, 0, strip, h

    def _view_size(self) -> tuple[int, int]:
        _x, _y, w, h = self._region()
        return w, h

    def _screen_origin(self) -> tuple[int, int]:
        """Top-left of the ribbon's local coordinate system in screen pixels."""
        if self.surface is None:
            return self.winfo_rootx(), self.winfo_rooty()
        rx, ry, _w, _h = self._region()
        return self.surface.winfo_rootx() + rx, self.surface.winfo_rooty() + ry

    def _xy(self, x: float, y: float) -> tuple[float, float]:
        rx, ry, _w, _h = self._region()
        return x + rx, y + ry

    def _dash_screen_box(self, item: TimelineItem) -> tuple[int, int, int, int]:
        """Экранные границы зоны штриха (старый API, используется тестами)."""
        box = self._item_boxes.get(item.id)
        if not box:
            return 0, 0, 0, 0
        x0, y0, x1, y1 = box
        ox, oy = self._screen_origin()
        return ox + x0, oy + y0, ox + x1, oy + y1

    def _tick_screen_box(self, item: TimelineItem) -> tuple[float, float, float, float]:
        """Экранные границы самого штриха — меню прижимается к нему, а не к зоне."""
        box = self._tick_boxes.get(item.id) or self._item_boxes.get(item.id)
        if not box:
            return 0, 0, 0, 0
        x0, y0, x1, y1 = box
        ox, oy = self._screen_origin()
        return ox + x0, oy + y0, ox + x1, oy + y1

    def _full_tick_screen_box(self, item: TimelineItem) -> tuple[float, float, float, float]:
        """Границы штриха в полностью выросшем состоянии.

        Popup ставится сразу сюда и больше не едет: иначе меню появляется у
        короткого штриха, а затем его «толкает» растущая чёрточка, и кнопка
        дёргается перед глазами.
        """
        box = self._item_boxes.get(item.id)
        if not box:
            return self._tick_screen_box(item)
        x0, y0, x1, y1 = box
        ox, oy = self._screen_origin()
        if self.orientation == "horizontal":
            cx = (x0 + x1) / 2
            top = y0 + px(6)
            return ox + cx, oy + top, ox + cx, oy + top + px(30)
        cy = (y0 + y1) / 2
        right = x1 - px(6)
        return ox + right - px(28), oy + cy, ox + right, oy + cy

    def lift(self) -> None:
        """Keep dashes above a freshly drawn slideshow frame."""
        if self.surface is not None:
            self.surface.tag_raise(self._tag)

    def _emit(self, item: TimelineItem, from_popup: bool) -> None:
        if self.command is None:
            return
        try:
            arity = len(inspect.signature(self.command).parameters)
        except (TypeError, ValueError):
            arity = 2
        if arity >= 3:
            self.command(item.id, item, from_popup)
        else:
            self.command(item.id, item)

    # --- items/drawing ----------------------------------------------------
    @staticmethod
    def _coerce(item) -> TimelineItem:
        if isinstance(item, TimelineItem):
            return item
        children = [Timeline._coerce(c) for c in (item.get("children") or [])]
        return TimelineItem(id=str(item.get("id", "")), label=str(item.get("label", "")),
                            status=item.get("status"), unread=int(item.get("unread") or 0),
                            children=children)

    def set_items(self, items) -> None:
        self._items = [self._coerce(i) for i in (items or [])]
        ids = {i.id for i in self._items}
        self._hover_progress = {k: v for k, v in self._hover_progress.items() if k in ids}
        self._hover_targets = {k: v for k, v in self._hover_targets.items() if k in ids}
        self._hover_id = self._hover_id if self._hover_id in ids else None
        if self._active_id not in ids:
            self._active_id = self._items[0].id if self._items else None
        self._clamp_scroll()
        self.redraw()

    def set_active(self, item_id: str | None) -> None:
        self._active_id = item_id
        self.redraw()

    def items(self) -> list[TimelineItem]:
        return list(self._items)

    def active_id(self) -> str | None:
        return self._active_id

    def _gap(self) -> int:
        if self.orientation == "horizontal":
            return px(44)
        # Длинный раздел (22 игры и курса): точки ближе друг к другу, но все на виду.
        room = self.canvas.winfo_height() if self.surface is not None else self.winfo_height()
        free = max(px(200), room - px(150)) if room > 1 else px(600)
        return max(px(12), min(px(34), int(free / max(1, len(self._items)))))

    def _group_gap(self) -> int:
        return px(18)

    def _clamp_scroll(self) -> None:
        view = max(1, self._view_size()[0 if self.orientation == "horizontal" else 1])
        self._scroll = max(0, min(self._scroll, max(0, self._total - view + px(20))))

    def redraw(self) -> None:
        if self.surface is not None:
            self.canvas.delete(self._tag)
        else:
            self.delete("all")
        self._item_boxes.clear()
        self._tick_boxes.clear()
        if not self._items:
            return
        gap = self._gap()
        group_gap = self._group_gap()
        pos = px(14) - self._scroll
        active_color = theme.CYAN
        idle_color = theme.MUTED
        hover_color = theme.TEXT
        for idx, item in enumerate(self._items):
            if idx and self._is_group_break(idx):
                pos += group_gap
            x0, y0, x1, y1 = self._tick_bbox(pos)
            self._item_boxes[item.id] = (x0, y0, x1, y1)
            active = item.id == self._active_id
            hover = item.id == self._hover_id
            color = active_color if active else hover_color if hover else idle_color
            self._draw_tick(item, x0, y0, x1, y1, color=color, active=active, hover=hover,
                            glow=self._hover_progress.get(item.id, 0.0))
            pos += gap
        self._total = pos + self._scroll + px(14)
        self._draw_scroll_hint()
        self.lift()
        if self._popup is not None and self._popup_item is not None:
            self._place_popup(self._popup_item)

    def _is_group_break(self, idx: int) -> bool:
        it = self._items[idx]
        return bool(getattr(it, "group_break", False) or it.status == "group")

    def _tick_bbox(self, pos: int) -> tuple[int, int, int, int]:
        w, h = self._view_size()
        if self.orientation == "horizontal":
            return pos - px(10), px(6), pos + px(10), h - px(6)
        return px(6), pos - px(10), w - px(6), pos + px(10)

    def _tags(self, item: TimelineItem) -> tuple[str, ...]:
        return (self._tag, "timeline", "dash", item.id, self.orientation)

    def _draw_tick(self, item: TimelineItem, x0, y0, x1, y1, *, color: str, active: bool,
                   hover: bool, glow: float = 0.0) -> None:
        tags = self._tags(item)
        glow = max(0.0, min(1.0, glow))
        # Чёрточку должно быть видно на любом фото: даже в покое она толще волоска и светлее
        # приглушённого цвета, а у курсора — длиннее и ярче.
        bright = blend(color, theme.TEXT, 0.12 + 0.60 * glow if active else 0.55 + 0.35 * glow)
        width = 4 if glow > 0.6 else 3 if active or hover or glow > 0.1 else 2
        if self.orientation == "horizontal":
            # Верхняя лента растёт вниз — к меню, а не вверх под край окна.
            cx, base_y = (x0 + x1) // 2, y0 + px(6)
            base_h = px(14) if active else px(11)
            tick_h = base_h + (px(30) - base_h) * glow
            x, ya = self._xy(cx, base_y)
            _, ybb = self._xy(cx, base_y + tick_h)
            self._tick_boxes[item.id] = (cx, base_y, cx, base_y + tick_h)
            self._draw_dash(x, ya, x, ybb, bright, width, tags, active)
            if active and skinkit.get("dash") != "bubble":
                x3, y3 = self._xy(cx - px(3), base_y + tick_h)
                x4, y4 = self._xy(cx + px(3), base_y + tick_h + px(6))
                self.canvas.create_oval(x3, y3, x4, y4, fill=bright, outline="", tags=tags)
            if item.unread:
                x3, y3 = self._xy(cx + px(4), base_y + tick_h - px(2))
                x4, y4 = self._xy(cx + px(8), base_y + tick_h + px(2))
                self.canvas.create_oval(x3, y3, x4, y4, fill=theme.AMBER, outline="", tags=tags)
        else:
            # Правая лента растёт ВЛЕВО — навстречу меню, а не за край окна.
            cy, base_x = (y0 + y1) // 2, x1 - px(6)
            base_w = px(14) if active else px(11)
            tick_w = base_w + (px(28) - base_w) * glow
            xa, ya = self._xy(base_x - tick_w, cy)
            xb, _ = self._xy(base_x, cy)
            self._tick_boxes[item.id] = (base_x - tick_w, cy, base_x, cy)
            self._draw_dash(xa, ya, xb, ya, bright, width, tags, active)
            if active and skinkit.get("dash") != "bubble":
                x3, y3 = self._xy(base_x + px(1), cy - px(3))
                x4, y4 = self._xy(base_x + px(7), cy + px(3))
                self.canvas.create_oval(x3, y3, x4, y4, fill=bright, outline="", tags=tags)
            if item.unread:
                x3, y3 = self._xy(base_x - px(6), cy - px(8))
                x4, y4 = self._xy(base_x - px(2), cy - px(4))
                self.canvas.create_oval(x3, y3, x4, y4, fill=theme.AMBER, outline="", tags=tags)

    def _draw_dash(self, x0: float, y0: float, x1: float, y1: float, color: str, width: int, tags, active: bool = False) -> None:
        """Чёрточка в форме мира скина. Подложка цвета фона держит её видимой на любом фото."""
        cv, style = self.canvas, skinkit.get("dash")
        halo = theme.BG
        under = tags[:3] + tags[4:]      # подложка — часть ленты, но не сама чёрточка (tags[3] — её id)
        vert = x0 == x1
        n = abs(y1 - y0) if vert else abs(x1 - x0)

        def capsule(half: float, col: str, tags=tags) -> None:
            box = (x0 - half, y0, x0 + half, y1) if vert else (x0, y0 - half, x1, y0 + half)
            cv.create_polygon(skinkit.rounded(*box, half), fill=col, outline="", tags=tags)

        if style == "bubble":
            # Один пункт — один пузырёк: по их числу пилот видит, сколько пунктов в разделе.
            # Выбранный и тот, что под курсором, растут, но с общей оси не сходят.
            x, y = (x0, y0 + px(5)) if vert else (x1 - px(5), y0)
            r = min(px(7), px(3.2) + (n - px(11)) * 0.2)
            cv.create_oval(x - r - 1.5, y - r - 1.5, x + r + 1.5, y + r + 1.5, fill=halo, outline="", tags=under)
            cv.create_oval(x - r, y - r, x + r, y + r, fill=color if active else halo,
                           outline=color if active else blend(color, theme.TEXT, 0.5), width=max(1.5, width - 1), tags=tags)
        elif style == "pebble":          # речные камешки
            half = px(2) + width * 0.5
            capsule(half + 1.5, halo, under)
            capsule(half, color)
        else:
            cv.create_line(x0, y0, x1, y1, fill=halo, width=width + px(4), capstyle="round", tags=under)
            if style == "bar":           # неоновая трубка из сегментов
                cv.create_line(x0, y0, x1, y1, fill=color, width=width + 2, dash=(6, 2), tags=tags)
            elif style == "rule":        # двойная типографская линейка
                o = 2
                a, b = ((o, 0) if vert else (0, o))
                cv.create_line(x0 - a, y0 - b, x1 - a, y1 - b, fill=color, width=width, tags=tags)
                cv.create_line(x0 + a, y0 + b, x1 + a, y1 + b, fill=color, width=1, tags=tags)
            elif style == "quill":       # штрих пера: от нажима к волоску
                o = 1.5 + width * 0.6
                pts = (x0 - o, y0, x0 + o, y0, x1, y1) if vert else (x1, y0 - o, x1, y0 + o, x0, y0)
                cv.create_polygon(*pts, fill=color, outline="", tags=tags)
            else:
                cv.create_line(x0, y0, x1, y1, fill=color, width=width, tags=tags)
                if style == "rivet":     # рычаг с латунной головкой
                    r = px(1.6) + width * 0.5
                    x, y = (x0, y0) if vert else (x1, y1)
                    cv.create_oval(x - r, y - r, x + r, y + r, fill=color, outline=halo, tags=tags)

    def _draw_scroll_hint(self) -> None:
        w, h = self._view_size()
        if self._total <= w + px(20) if self.orientation == "horizontal" else self._total <= h + px(20):
            return
        if self.orientation == "horizontal":
            x, y = self._xy(w - px(8), px(8))
        else:
            x, y = self._xy(px(8), h - px(8))
        self.canvas.create_text(x, y, text="?", fill=theme.MUTED, font=theme.font(8, True),
                                anchor="ne" if self.orientation == "horizontal" else "sw",
                                tags=(self._tag, "timeline", "dash"))

    def _item_at(self, x: int, y: int) -> TimelineItem | None:
        best, near = None, None          # точки могут стоять тесно: берём ближайшую, а не первую
        for item in self._items:
            box = self._item_boxes.get(item.id)
            if not box:
                continue
            x0, y0, x1, y1 = box
            pad = px(8)
            if x0 - pad <= x <= x1 + pad and y0 - pad <= y <= y1 + pad:
                far = abs(x - (x0 + x1) / 2) if self.orientation == "horizontal" else abs(y - (y0 + y1) / 2)
                if near is None or far < near:
                    best, near = item, far
        return best

    def _near_items(self, x: int, y: int) -> dict[str, float]:
        """Цели анимации для штрихов под курсором и рядом с ним.

        Верхняя лента растёт вниз, правая — влево. «Рядом» — полшага до
        соседнего штриха: он тоже начинает светиться, но чуть слабее.
        """
        out: dict[str, float] = {}
        rx, ry, rw, rh = self._region()
        pad = px(14)
        if not (-pad <= x <= rw + pad and -pad <= y <= rh + pad):
            return out
        gap = self._gap()
        for item in self._items:
            box = self._item_boxes.get(item.id)
            if not box:
                continue
            x0, y0, x1, y1 = box
            if self.orientation == "horizontal":
                cx, half = (x0 + x1) / 2, (x1 - x0) / 2
                dist = abs(x - cx)
                span = y0 - pad <= y <= y1 + gap / 2 + pad
            else:
                cy, half = (y0 + y1) / 2, (y1 - y0) / 2
                dist = abs(y - cy)
                span = x0 - pad <= x <= x1 + gap / 2 + pad
            if not span or dist > gap / 2 + px(10):
                continue
            out[item.id] = 1.0 if dist <= half + px(8) else 0.45
        return out

    def _set_hover_targets(self, targets: dict[str, float]) -> None:
        self._hover_targets = dict(targets)
        for iid in list(self._hover_progress):
            if iid not in self._hover_targets:
                self._hover_targets[iid] = 0.0
        if self._anim_job is None and any(
            abs(self._hover_progress.get(iid, 0.0) - target) > 0.001
            for iid, target in self._hover_targets.items()
        ):
            self._anim_job = self.after(16, self._animate_hover)

    def _animate_hover(self) -> None:
        self._anim_job = None
        try:
            if not self.winfo_exists():
                return
        except tk.TclError:
            return
        changed = False
        for iid, target in list(self._hover_targets.items()):
            cur = self._hover_progress.get(iid, 0.0)
            if abs(cur - target) <= 0.001:
                continue
            step = 0.20 if cur < target else 0.14
            nxt = min(target, cur + step) if cur < target else max(target, cur - step)
            self._hover_progress[iid] = nxt
            changed = True
        if changed:
            self.redraw()
        if any(abs(self._hover_progress.get(iid, 0.0) - target) > 0.001
               for iid, target in self._hover_targets.items()):
            try:
                self._anim_job = self.after(16, self._animate_hover)
            except tk.TclError:
                pass

    # --- events -----------------------------------------------------------
    def _local(self, e) -> tuple[int, int] | None:
        if self.surface is None:
            return e.x, e.y
        rx, ry, w, h = self._region()
        x, y = e.x - rx, e.y - ry
        if 0 <= x <= w and 0 <= y <= h:
            return x, y
        return None

    def _on_surface_motion(self, e) -> None:
        pt = self._local(e)
        if pt is None:
            self._on_leave()
            return
        self._on_motion(_Point(pt[0], pt[1]))

    def _on_surface_click(self, e) -> None:
        pt = self._local(e)
        if pt is not None:
            self._on_click(_Point(pt[0], pt[1]))

    def _on_motion(self, e) -> None:
        targets = self._near_items(e.x, e.y)
        item = self._item_at(e.x, e.y)
        if item is None and targets:
            nearest = max(targets, key=lambda iid: targets[iid])
            item = next((i for i in self._items if i.id == nearest), None)
        hid = item.id if item else None
        if hid != self._hover_id:
            self._hover_id = hid
        self._set_hover_targets(targets)
        if item is not None:
            self._show_popup(item)
            if callable(self.on_hover):
                try:
                    self.on_hover(item)
                except Exception:  # noqa: BLE001
                    pass
        elif self._popup is not None and self._popup_item is not None:
            self._place_popup(self._popup_item)

    def _on_leave(self, _e=None) -> None:
        self.after(160, self._maybe_close_popup)
        self._hover_id = None
        self._set_hover_targets({})

    def _on_click(self, e) -> None:
        item = self._item_at(e.x, e.y)
        if item is None:
            return
        self.focus_set()
        self.activate(item)

    def activate(self, item: TimelineItem, *, from_popup: bool = False) -> None:
        self.set_active(item.id)
        self._emit(item, from_popup)

    def _on_wheel(self, e, delta=None) -> None:
        d = delta if delta is not None else getattr(e, "delta", 0)
        if d == 0:
            return
        step = px(40)
        self._scroll = max(0, self._scroll - (step if d > 0 else -step))
        self._clamp_scroll()
        self.redraw()
        return "break"

    # --- popup ------------------------------------------------------------
    def _rows_of(self, item: TimelineItem) -> list[TimelineItem]:
        """Вложенный список пункта: свои children или то, что даст ``children_of``."""
        if item.children:
            return item.children
        if self._children_of is None:
            return []
        return [TimelineItem(id=k, label=label) for k, label in self._children_of(item.id)]

    def _show_popup(self, item: TimelineItem, *, keys: bool = False, caption: bool = False) -> None:
        """Список у чёрточки. keys — ведут клавишами: список не гаснет сам. caption — только название."""
        self._keys = keys
        if self._popup_for == item.id and self._popup is not None and self._caption == caption:
            self._arm_popup_auto_close()
            self._place_popup(item)   # чёрточка выросла — меню едет за её концом
            return
        # close_popup() сбрасывает _focus_idx; сохраняем выделение клавиатуры.
        _focus = self._focus_idx
        self.close_popup()
        self._focus_idx, self._keys, self._caption = _focus, keys, caption
        rows = [] if caption else self._rows_of(item)
        # у пункта без вложенных название уже на самой кнопке; «ДОМОЙ» не пишем дважды
        title = item.label if rows and rows[0].label != item.label else ""
        col = _Column(self, title, rows or [item], leaf=not rows)
        self._cols = [col]
        self._popup = col.frame
        self._popup_for = item.id
        self._popup_item = item
        self._popup_buttons = col.buttons
        self._place_popup(item)
        self._arm_popup_auto_close()

    def _row_label(self, item: TimelineItem) -> str:
        """Стрелка у строки, за которой есть ещё список (он откроется левее)."""
        text = item.label if len(item.label) <= 46 else item.label[:45].rstrip() + "…"
        return f"◂ {text}" if self._has_children is not None and self._has_children(item.id) else text

    def _row_enter(self, col: "_Column", i: int) -> None:
        """Мышь на строке. Список, возникший под неподвижным курсором, клавиши не сбивает."""
        if self._keys:
            return
        self._arm_popup_auto_close()
        self._row_pick(col, i)

    def _row_motion(self, col: "_Column", i: int) -> None:
        if self._keys:
            self._keys = False
            self._row_enter(col, i)
        else:
            self._arm_popup_auto_close()

    def _row_pick(self, col: "_Column", i: int) -> None:
        if col not in self._cols:
            return
        depth = self._cols.index(col) + 1
        if col.sel == i and len(self._cols) >= depth:
            return
        for deeper in self._cols[depth:]:
            deeper.frame.destroy()
        del self._cols[depth:]
        col.select(i)
        if self.orientation == "vertical" and not col.leaf:
            self._depth = depth
            self._preview(depth)

    def _preview(self, depth: int) -> None:
        """Показать список выбранной строки левее неё, не входя в него."""
        item = self._cols[depth - 1].item
        rows = self._rows_of(item) if item is not None else []
        if rows:
            self._cols.append(_Column(self, item.label, rows))
            self._place_cols()

    # --- вход в списки стрелками -------------------------------------------
    def list_in(self) -> bool:
        """← — войти в список, который виден у чёрточки или у выбранной строки."""
        if len(self._cols) <= self._depth or self._cols[self._depth].leaf:
            return False
        self._keys = True
        self._cancel_popup_auto_close()
        self._depth += 1
        self._cols[self._depth - 1].select(0)
        self._preview(self._depth)
        return True

    def list_out(self) -> bool:
        """→ — выйти на уровень вправо; False — уже на самой чёрточке."""
        if not self._depth:
            return False
        for col in self._cols[self._depth:]:
            col.frame.destroy()
        del self._cols[self._depth:]
        self._depth -= 1
        self._cols[self._depth].select(-1)
        return True

    def list_move(self, delta: int) -> None:
        col = self._cols[self._depth - 1]
        i = max(0, min(len(col.rows) - 1, col.sel + delta))
        if i == col.sel:
            return
        for deeper in self._cols[self._depth:]:
            deeper.frame.destroy()
        del self._cols[self._depth:]
        col.select(i)
        self._preview(self._depth)

    @property
    def depth(self) -> int:
        """0 — на чёрточке, 1 и дальше — внутри списков."""
        return self._depth

    def chosen(self) -> TimelineItem | None:
        """Что откроет Enter: строка списка или сама чёрточка."""
        return self._cols[self._depth - 1].item if self._depth else self._current_focus_item()

    def _place_cols(self) -> None:
        """Вложенные списки — ступенькой влево от родительской строки."""
        root = self.winfo_toplevel()
        for prev, col in zip(self._cols, self._cols[1:]):
            info = prev.frame.place_info()
            if not info:
                return
            col.frame.update_idletasks()
            w, h = max(px(150), col.frame.winfo_reqwidth()), col.frame.winfo_reqheight()
            x = max(px(4), int(info["x"]) - px(6) - w)
            y = int(info["y"]) + prev.row_y() - px(6)
            y = max(px(4), min(y, root.winfo_height() - h - px(4)))
            col.frame.place(x=x, y=y, width=w)
            tk.Misc.tkraise(col.frame)

    def _place_popup(self, item: TimelineItem) -> None:
        popup = self._popup
        if popup is None:
            return
        if not getattr(popup, "_measured", False):
            # размер меню меряем один раз: на каждом кадре анимации это пересчитывало всё окно
            popup._measured = True
            popup.update_idletasks()
        x0, y0, x1, y1 = self._full_tick_screen_box(item)
        if x1 <= x0 and y1 <= y0:
            return
        root = popup.winfo_toplevel()
        rx, ry = root.winfo_rootx(), root.winfo_rooty()
        pw = max(px(180), popup.winfo_reqwidth())
        ph = popup.winfo_reqheight()
        gap = px(10)   # чуть шире, чтобы выросший штрих не «толкал» кнопки
        # place() expects coordinates relative to the parent (the toplevel),
        # not screen coordinates.
        if self.orientation == "horizontal":
            sx, sy = (x0 + x1) / 2 - pw / 2, y1 + gap
        else:
            sx, sy = x0 - gap - pw, (y0 + y1) / 2 - ph / 2
        x, y = sx - rx, sy - ry
        max_x = root.winfo_width() - pw - px(4)
        max_y = root.winfo_height() - ph - px(4)
        x = max(px(4), min(x, max(px(4), max_x)))
        y = max(px(4), min(y, max(px(4), max_y)))
        # Окно может стоять на втором мониторе с отрицательными координатами:
        # winfo_screenwidth() знает только основной экран, поэтому границы
        # берём из рабочей области монитора, на котором находится чёрточка.
        anchor_x, anchor_y = int((x0 + x1) / 2), int((y0 + y1) / 2)
        area = monitors.work_area(self, anchor_x, anchor_y)
        sx, sy = monitors.fit(rx + x, ry + y, pw, ph, area)
        popup.place(x=int(sx - rx), y=int(sy - ry), width=pw)
        popup.lift()
        self._place_cols()

    def _in_popup_zone(self, x: int, y: int) -> bool:
        """Меню живёт, пока курсор идёт от чёрточки к кнопкам и по самому меню."""
        popup = self._popup
        item = self._popup_item
        if popup is None or item is None:
            return False
        pad = px(40)
        dx0, dy0, dx1, dy1 = self._full_tick_screen_box(item)
        px0 = popup.winfo_rootx()
        py0 = popup.winfo_rooty()
        px1, py1 = px0 + popup.winfo_width(), py0 + popup.winfo_height()
        if (dx0 - pad <= x <= dx1 + pad and dy0 - pad <= y <= dy1 + pad) or \
           (px0 - pad <= x <= px1 + pad and py0 - pad <= y <= py1 + pad):
            return True
        for col in self._cols[1:]:
            f = col.frame
            cx, cy = f.winfo_rootx(), f.winfo_rooty()
            if cx - pad <= x <= cx + f.winfo_width() + pad and cy - pad <= y <= cy + f.winfo_height() + pad:
                return True
        # Коридор между выросшим штрихом и меню: при диагональном движении
        # курсор не должен покидать зону на полпути к кнопке.
        return min(dx0, px0) - pad <= x <= max(dx1, px1) + pad and \
               min(dy0, py0) - pad <= y <= max(dy1, py1) + pad

    def close_popup(self) -> None:
        self._cancel_popup_auto_close()
        for col in self._cols:
            try:
                col.frame.destroy()
            except tk.TclError:
                pass
        self._cols, self._depth, self._keys, self._caption = [], 0, False, False
        self._popup = None
        self._popup_for = None
        self._popup_item = None
        self._popup_buttons = []
        self._focus_idx = -1

    def _arm_popup_auto_close(self) -> None:
        """Закрыть таблицу через 2 с, если выбор не сделан."""
        self._cancel_popup_auto_close()
        if self._keys:
            return
        try:
            self._popup_auto_close_job = self.after(2000, self._auto_close_popup)
        except tk.TclError:
            self._popup_auto_close_job = None

    def _cancel_popup_auto_close(self) -> None:
        job = self._popup_auto_close_job
        self._popup_auto_close_job = None
        if job is not None:
            try:
                self.after_cancel(job)
            except tk.TclError:
                pass

    def _auto_close_popup(self) -> None:
        self._popup_auto_close_job = None
        if self._popup is not None:
            self.close_popup()

    def _maybe_close_popup(self) -> None:
        if self._keys:
            return
        try:
            x, y = self.winfo_pointerxy()
            w = self.winfo_containing(x, y)
        except tk.TclError:
            self.close_popup()
            return
        if self._in_popup_zone(x, y):
            return
        cur = w
        while cur is not None:
            if cur is self or cur is self._popup:
                return
            cur = getattr(cur, "master", None)
        self.close_popup()

    def _popup_activate(self, child: TimelineItem) -> None:
        self.close_popup()
        if any(i.id == child.id for i in self._items):
            self.activate(child, from_popup=True)
        else:                            # строка списка: чёрточка остаётся на своём пункте
            self._emit(child, True)

    def focused(self) -> bool:
        try:
            f = self.focus_get()
        except Exception:
            return False
        cur = f
        while cur is not None:
            if cur is self or cur is self._popup:
                return True
            cur = getattr(cur, "master", None)
        return False

    def _move_focus(self, delta: int) -> str | None:
        if not self._items:
            return None
        if self._focus_idx < 0:
            try:
                cur = self._active_id or self._items[0].id
                self._focus_idx = [i.id for i in self._items].index(cur)
            except ValueError:
                self._focus_idx = 0
        self._focus_idx = max(0, min(len(self._items) - 1, self._focus_idx + delta))
        item = self._items[self._focus_idx]
        # Клавиатурная навигация двигает ту же выделенную чёрточку, что и
        # хоткеи: активный и hover-состояние синхронизированы, чтобы не было
        # двух разных подсветок на разных чёрточках.
        self._active_id = item.id
        self._hover_id = item.id
        self._set_hover_targets({item.id: 1.0})
        self.redraw()
        self._show_popup(item, keys=True, caption=self.orientation == "horizontal")
        if callable(self.on_hover):
            try:
                self.on_hover(item)
            except Exception:  # noqa: BLE001
                pass
        return "break"

    def _on_key_left(self, _e):
        if self.orientation == "horizontal":
            return self._move_focus(-1)
        return None

    def _on_key_right(self, _e):
        if self.orientation == "horizontal":
            return self._move_focus(1)
        return None

    def _on_key_up(self, _e):
        if self.orientation == "vertical":
            return self._move_focus(-1)
        if self.orientation == "horizontal":
            item = self._current_focus_item()
            if item:
                self._show_popup(item)
                if self._popup_buttons:
                    self._popup_buttons[0].focus_set()
                return "break"
        return None

    def _on_key_down(self, _e):
        if self.orientation == "vertical":
            return self._move_focus(1)
        if self.orientation == "horizontal":
            item = self._current_focus_item()
            if item:
                self._show_popup(item)
                if self._popup_buttons:
                    self._popup_buttons[0].focus_set()
                return "break"
        return None

    def _current_focus_item(self) -> TimelineItem | None:
        if not self._items:
            return None
        if 0 <= self._focus_idx < len(self._items):
            return self._items[self._focus_idx]
        for i in self._items:
            if i.id == self._active_id:
                return i
        return self._items[0]

    def _on_key_activate(self, _e):
        item = self._current_focus_item()
        if item is None:
            return None
        if self.orientation == "vertical" and not item.children:
            self.close_popup()           # пункт один и уже назван рядом с точкой: открываем сразу
            self.activate(item, from_popup=True)
            return "break"
        # Выделенная чёрточка должна раскрыть свою таблицу, даже если
        # фокус ещё не внутри кнопок: иначе Enter ничего не делает.
        if self._popup is None or self._popup_for != item.id:
            self._show_popup(item)
        if self._popup_buttons:
            focused = self.focus_get()
            if focused in self._popup_buttons:
                focused.invoke()
            else:
                self._popup_buttons[0].focus_set()
            return "break"
        self.activate(item)
        return "break"

    def _on_tab(self, _e):
        self.close_popup()
        return None


class _Column:
    """Один список: заголовок и строки. Длинный листается, вокруг выбранной строки."""

    def __init__(self, line: Timeline, title: str, rows: list[TimelineItem], leaf: bool = False) -> None:
        self.line, self.rows, self.leaf = line, rows, leaf
        self.sel, self.first = -1, 0
        root = line.winfo_toplevel()
        self.frame = tk.Frame(root, bg=theme.PANEL, bd=0, highlightthickness=1,
                              highlightbackground=blend(theme.LINE, theme.CYAN, 0.45))
        scrim = tk.Frame(self.frame, bg=line._scrim)
        scrim.pack(fill=tk.BOTH, expand=True)
        inner = tk.Frame(scrim, bg=theme.PANEL)
        inner.pack(fill=tk.BOTH, expand=True, padx=1, pady=1)
        if title:
            tk.Label(inner, text=title, bg=theme.PANEL, fg=theme.CYAN, font=theme.font(9, True),
                     anchor="w").pack(fill=tk.X, padx=px(10), pady=(px(8), px(4)))
        # ширина — по самой длинной строке, а не по тем, что видны сейчас
        font = tkfont.Font(root=root, font=theme.font(9))
        longest = max(font.measure(line._row_label(r)) for r in rows)
        tk.Frame(inner, bg=theme.PANEL, height=1, width=longest + px(24)).pack()
        self.up = tk.Label(inner, text="▴", bg=theme.PANEL, fg=theme.MUTED, font=theme.font(7))
        self.down = tk.Label(inner, text="▾", bg=theme.PANEL, fg=theme.MUTED, font=theme.font(7))
        room = max(px(200), root.winfo_height() - px(110))
        self.size = min(len(rows), max(4, int(room / px(26))))
        self.buttons = [self._button(inner, n) for n in range(self.size)]
        if self.size < len(rows):
            self.up.pack(fill=tk.X, before=self.buttons[0])
            self.down.pack(fill=tk.X)
        self.frame.bind("<Leave>", lambda _e: line.after(120, line._maybe_close_popup))
        self.frame.bind("<Enter>", lambda _e: line._arm_popup_auto_close())
        self.paint()

    def _button(self, inner: tk.Frame, n: int) -> tk.Button:
        line = self.line
        b = tk.Button(inner, anchor="w", relief="flat", bd=0, bg=theme.PANEL, fg=theme.TEXT, takefocus=0,
                      activebackground=theme.PANEL_HI, activeforeground=theme.CYAN, font=theme.font(9),
                      cursor="hand2", command=lambda: line._popup_activate(self.rows[self.first + n]))
        b.pack(fill=tk.X, padx=px(6), pady=px(1))
        b.bind("<Enter>", lambda _e: line._row_enter(self, self.first + n))
        b.bind("<Motion>", lambda _e: line._row_motion(self, self.first + n))
        b.bind("<MouseWheel>", lambda e: self.scroll(-1 if e.delta > 0 else 1))
        b.bind("<Button-4>", lambda _e: self.scroll(-1))
        b.bind("<Button-5>", lambda _e: self.scroll(1))
        b.bind("<Escape>", lambda _e: line.close_popup())
        b.bind("<Tab>", line._on_tab)
        return b

    @property
    def item(self) -> TimelineItem | None:
        return self.rows[self.sel] if 0 <= self.sel < len(self.rows) else None

    def select(self, i: int) -> None:
        self.sel = i
        if i >= 0:                       # держим соседние строки на виду
            low, high = i - self.size + 2, i - 1
            self.first = max(0, min(max(low, min(self.first, high)), len(self.rows) - self.size))
        self.paint()

    def scroll(self, d: int) -> str:
        self.first = max(0, min(self.first + d, len(self.rows) - self.size))
        self.paint()
        return "break"

    def paint(self) -> None:
        for n, b in enumerate(self.buttons):
            i = self.first + n
            on = i == self.sel
            b.configure(text=self.line._row_label(self.rows[i]) if not self.leaf else self.rows[i].label,
                        bg=theme.PANEL_HI if on else theme.PANEL, fg=theme.CYAN if on else theme.TEXT)
        self.up.configure(fg=theme.CYAN if self.first else theme.PANEL)
        self.down.configure(fg=theme.CYAN if self.first + self.size < len(self.rows) else theme.PANEL)

    def row_y(self) -> int:
        """Верх выбранной строки внутри списка."""
        n = max(0, min(self.sel - self.first, self.size - 1))
        self.frame.update_idletasks()
        return self.buttons[n].winfo_y()


class _Point:
    __slots__ = ("x", "y")

    def __init__(self, x: int, y: int) -> None:
        self.x, self.y = x, y
