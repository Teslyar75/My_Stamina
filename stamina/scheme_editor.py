"""Экран правки блок-схем и макетов сайтов в отсеке «Документы».

Правила правок — scheme_model.py, рисунок — scheme_core.py; здесь только холст, мышь, клавиши и
кнопки. Хозяин (docs_scheme.py) получает on_change(data) после каждой правки и сам сохраняет.
Клавиши ловит холст, поэтому в полях ввода они ничему не мешают.
"""
from __future__ import annotations

import json
import sys
import tkinter as tk

from stamina import scheme_core as core
from stamina import scheme_templates, theme, wheel_router
from stamina.adapt import make_vscroll
from stamina.english.ui import Flow
from stamina.hud import HudButton
from stamina.i18n import t as _t
from stamina.scheme_model import FlowModel, SiteModel, snap
from stamina.theme import px

WIN = sys.platform.startswith("win")
VK = {65: "a", 67: "c", 68: "d", 78: "n", 83: "s", 86: "v", 88: "x", 89: "y", 90: "z"}


def key_of(e) -> str:
    """Буква клавиши в любой раскладке; у остальных — keysym."""
    if WIN and e.keycode in VK:
        return VK[e.keycode]
    return e.keysym.lower() if len(e.keysym) == 1 else e.keysym


def skin_colors(data: dict) -> dict:
    """Схема на экране — в цветах скина; макет сайта — светлый лист, как настоящая страница."""
    out = core.palette(data)
    if data["kind"] == "site":
        return out
    out.update({"paper": theme.BG2, "ink": theme.TEXT, "line": theme.blend(theme.TEXT, theme.BG2, 0.35)})
    for name, color in (("blue", theme.CYAN), ("green", theme.GREEN), ("amber", theme.AMBER), ("red", theme.RED),
                        ("violet", theme.PURPLE), ("gray", theme.MUTED)):
        out["s:" + name] = color
        out["f:" + name] = theme.blend(theme.BG2, color, 0.16)
    return out


def mono_family() -> str:
    from stamina.zen import _mono_family
    return _mono_family()


class Painter:
    """Рисует сцену на холсте: координаты сцены → экран."""

    def __init__(self, canvas: tk.Canvas) -> None:
        self.c = canvas
        self.k, self.ox, self.oy = 1.0, 0.0, 0.0
        self.family = mono_family()

    def at(self, x, y) -> tuple[float, float]:
        return x * self.k + self.ox, y * self.k + self.oy

    def world(self, sx, sy) -> tuple[float, float]:
        return (sx - self.ox) / self.k, (sy - self.oy) / self.k

    def paint(self, items: list[dict], colors: dict, ref: str = "") -> None:
        c, k = self.c, self.k
        for it in items:
            tags = ("scene", "r_" + (it.get("ref") or ref))
            kind = it["k"]
            if kind == "text":
                size = core.rnd(it["size"] * k)
                if size < 4:
                    continue
                x, y = self.at(it["x"], it["y"])
                c.create_text(x, y, text=it["s"], fill=colors[it["color"]], tags=tags,
                              anchor="center" if it["a"] == "m" else "w",
                              font=(self.family, -size, "bold") if it["b"] else (self.family, -size))
                continue
            fill, stroke = colors.get(it.get("fill", ""), ""), colors.get(it.get("stroke", ""), "")
            w = max(1, core.rnd(it["sw"] * k))
            if kind == "line":
                c.create_line(*[v for p in it["pts"] for v in self.at(*p)], fill=stroke, width=w, tags=tags,
                              dash=(6, 4) if it["dash"] else None)
            elif kind == "poly":
                c.create_polygon(*[v for p in it["pts"] for v in self.at(*p)], fill=fill, outline=stroke,
                                 width=w if stroke else 0, tags=tags)
            elif kind == "ellipse":
                c.create_oval(*self.at(it["x"], it["y"]), *self.at(it["x"] + it["w"], it["y"] + it["h"]),
                              fill=fill, outline=stroke, width=w, tags=tags)
            else:
                x1, y1 = self.at(it["x"], it["y"])
                x2, y2 = self.at(it["x"] + it["w"], it["y"] + it["h"])
                r = min(it["r"] * k, (x2 - x1) / 2, (y2 - y1) / 2)
                if r < 2:
                    c.create_rectangle(x1, y1, x2, y2, fill=fill, outline=stroke, width=w if stroke else 0, tags=tags,
                                       dash=(6, 4) if it["dash"] else None)
                else:
                    pts = [x1 + r, y1, x1 + r, y1, x2 - r, y1, x2 - r, y1, x2, y1, x2, y1 + r, x2, y1 + r, x2, y2 - r,
                           x2, y2 - r, x2, y2, x2 - r, y2, x2 - r, y2, x1 + r, y2, x1 + r, y2, x1, y2, x1, y2 - r,
                           x1, y2 - r, x1, y1 + r, x1, y1 + r, x1, y1]
                    c.create_polygon(pts, smooth=True, fill=fill, outline=stroke, width=w if stroke else 0,
                                     tags=tags, dash=(6, 4) if it["dash"] else None)


class _Editor(tk.Frame):
    """Общее у обоих редакторов: лента кнопок, отмена, выгрузка, строка подсказки."""

    HINT = ""

    def __init__(self, master, model, *, on_change, on_close=None, on_export=None, on_save=None, compact=False) -> None:
        super().__init__(master, bg=theme.PANEL)
        self.compact = compact                  # низкое окно: кнопки мельче, строки подсказки нет
        self.model = model
        self.on_change, self.on_close, self.on_export, self.on_save = on_change, on_close, on_export, on_save
        self.colors = skin_colors(model.data)
        self.bar = Flow(self, bg=theme.PANEL)
        self.bar.pack(fill=tk.X, pady=(0, px(4)))
        self.hint = tk.Label(self, text=self.HINT, bg=theme.PANEL, fg=theme.MUTED, font=theme.font(8), anchor="w",
                             justify="left")
        if not compact:
            self.hint.pack(side=tk.BOTTOM, fill=tk.X)
        self.hint.bind("<Configure>", lambda e: self.hint.configure(wraplength=max(200, e.width)))
        self.buttons: dict[str, HudButton] = {}

    def button(self, key, label, command, color=None, gap=4, width=None) -> HudButton:
        b = HudButton(self.bar, label, command, height=28, font_size=9, width=width, color=color or theme.CYAN)
        if self.compact:
            b.rescale(0.8)
        self.bar.add(b, gap_before=gap if self.buttons else 0)
        self.buttons[key] = b
        return b

    def _common_buttons(self) -> None:
        self.button("undo", "↶", lambda: self.undo(True), gap=8, width=30)
        self.button("redo", "↷", lambda: self.undo(False), gap=2, width=30)
        self.button("delete", _t("УДАЛИТЬ"), self.delete, theme.MUTED)
        if self.on_export:
            self.button("export", _t("КАРТИНКОЙ ▾"), self.export_menu, theme.AMBER, gap=8)

    def menu(self, master=None) -> tk.Menu:
        return tk.Menu(master or self, tearoff=0, bg=theme.PANEL, fg=theme.TEXT, activebackground=theme.CYAN)

    def popup(self, m: tk.Menu, key: str) -> None:
        b = self.buttons[key]
        m.tk_popup(b.winfo_rootx(), b.winfo_rooty() + b.winfo_height())

    def export_menu(self) -> None:
        m = self.menu()
        m.add_command(label="PNG", command=lambda: self.on_export("png", self.model.data))
        m.add_command(label="SVG", command=lambda: self.on_export("svg", self.model.data))
        if self.model.data["kind"] == "site":
            m.add_separator()
            m.add_command(label=_t("Страницы HTML (.zip)"), command=lambda: self.on_export("zip", self.model.data))
        self.popup(m, "export")

    def say(self, text: str = "") -> None:
        if self.compact:                        # без подсказки, но сообщение показать нужно
            if text:
                self.hint.pack(side=tk.BOTTOM, fill=tk.X)
            else:
                self.hint.pack_forget()
        self.hint.configure(text=text or self.HINT, fg=theme.AMBER if text else theme.MUTED)

    def changed(self) -> None:
        self.on_change(self.model.data)
        self.redraw()

    def undo(self, back: bool) -> None:
        if self.model.undo(back):
            self.changed()

    def flush(self) -> None:
        """Забрать недописанное из полей ввода."""
        raise NotImplementedError

    def delete(self) -> None:
        raise NotImplementedError

    def redraw(self) -> None:
        raise NotImplementedError

    def color_menu(self, key: str, command) -> None:
        m = self.menu()
        for cid, name in scheme_templates.color_names().items():
            m.add_command(label="■ " + name, foreground=self.colors["s:" + cid], command=lambda c=cid: command(c))
        self.popup(m, key)


class FlowEditor(_Editor):
    """Блок-схема: фигуры, стрелки, масштаб, выравнивание."""

    MIN, MAX = 0.1, 4.0
    CLIP: dict | None = None                   # свой буфер: фигуры между схемами
    HINT = _t("Двойной щелчок — новая фигура или надпись · точки у фигуры — потянуть стрелку · колесо с Ctrl — масштаб · "
              "Tab — следующая · 1–9 — фигура · N — следующий шаг · C — стрелка · Enter — надпись · стрелки — сдвиг")

    def __init__(self, master, data, **kw) -> None:
        super().__init__(master, FlowModel(data), **kw)
        if self.on_close:
            self.button("back", _t("◀ К ТЕКСТУ"), self.on_close, theme.GREEN)
        self.button("add", _t("+ ФИГУРА ▾"), self.add_menu, theme.GREEN)
        self.button("link", _t("СТРЕЛКА ▾"), self.link_menu)
        self.button("text", _t("НАДПИСЬ"), self.edit_text)
        self.button("color", _t("ЦВЕТ ▾"), lambda: self.color_menu("color", self.set_color))
        self.button("align", _t("РОВНЯТЬ ▾"), self.align_menu)
        self.button("minus", "−", lambda: self.zoom(1 / 1.25), gap=8, width=30)
        self.button("plus", "+", lambda: self.zoom(1.25), gap=2, width=30)
        self.button("fit", _t("ВПИСАТЬ"), self.fit, gap=2)
        self._common_buttons()
        c = self.canvas = tk.Canvas(self, bg=theme.BG2, highlightthickness=1, highlightbackground=theme.LINE,
                                    highlightcolor=theme.CYAN, takefocus=1)
        c.pack(fill=tk.BOTH, expand=True)
        self.p = Painter(c)
        self.box: tk.Text | None = None         # поле ввода надписи
        self.link_from: str | None = None       # откуда тянем стрелку с клавиатуры
        self.drag: dict | None = None
        self._job = None
        self._touched = False
        for seq, fn in (("<ButtonPress-1>", self._press), ("<B1-Motion>", self._motion), ("<ButtonRelease-1>", self._release),
                        ("<Double-Button-1>", self._double), ("<ButtonPress-2>", self._pan_start), ("<B2-Motion>", self._pan),
                        ("<Button-3>", self._context), ("<Key>", self._key), ("<Configure>", self._on_size)):
            c.bind(seq, fn)
        wheel_router.bind_scroll(c, lambda d: self.shift(0, -60 * d))
        for seq in ("<Shift-MouseWheel>", "<Control-MouseWheel>"):
            c.bind(seq, self._wheel)

    def flush(self) -> None:
        self._commit()

    # -- рисование -----------------------------------------------------------------------
    def _on_size(self, e) -> None:
        if not self._touched and e.width > 50:       # окно ещё раскладывается — держим схему целиком на виду
            self.fit()

    def redraw(self) -> None:
        self.canvas.delete("all")
        self.p.paint(core.flow_scene(self.model.data)["items"], self.colors)
        if not self.model.nodes:
            self.canvas.create_text(self.canvas.winfo_width() // 2, self.canvas.winfo_height() // 2, fill=theme.MUTED,
                                    font=theme.font(11), justify="center", tags="empty",
                                    text=_t("Пока пусто.\nДвойной щелчок — первая фигура, или кнопка «+ ФИГУРА»."))
        self._marks()

    def _marks(self) -> None:
        """Рамки выделения, точки для стрелок и уголок размера."""
        c, p = self.canvas, self.p
        c.delete("mark")
        chosen = self.model.selected()
        for n in chosen:
            c.create_rectangle(*p.at(n["x"] - 4, n["y"] - 4), *p.at(n["x"] + n["w"] + 4, n["y"] + n["h"] + 4),
                               outline=theme.AMBER, dash=(4, 3), width=2, tags="mark")
        if self.link_from:
            n = self.model.node(self.link_from)
            if n:
                c.create_rectangle(*p.at(n["x"] - 7, n["y"] - 7), *p.at(n["x"] + n["w"] + 7, n["y"] + n["h"] + 7),
                                   outline=theme.GREEN, width=2, tags="mark")
        if len(chosen) == 1:
            n = chosen[0]
            if n["shape"] != "frame":
                for side in core.SIDES:
                    x, y = p.at(*core.anchor(n, side))
                    c.create_oval(x - 6, y - 6, x + 6, y + 6, fill=theme.AMBER, outline=theme.BG2,
                                  tags=("mark", "port_" + side))
            x, y = p.at(n["x"] + n["w"] + 4, n["y"] + n["h"] + 4)
            c.create_rectangle(x - 5, y - 5, x + 5, y + 5, fill=theme.CYAN, outline=theme.BG2, tags=("mark", "grip"))
        e = self.model.get_edge(self.model.edge)
        if e:
            pts = core.route(self.model.node(e["from"]), self.model.node(e["to"]), e.get("fs"), e.get("ts"),
                             core.obstacles(self.model.data, e))
            c.create_line(*[v for pt in pts for v in p.at(*pt)], fill=theme.AMBER, width=max(4, 4 * p.k), tags="mark")
            c.tag_lower("mark", "scene")

    # -- масштаб и сдвиг -----------------------------------------------------------------------
    def fit(self) -> None:
        sc = core.flow_scene(self.model.data)
        w, h = max(1, self.canvas.winfo_width()), max(1, self.canvas.winfo_height())
        self.p.k = max(self.MIN, min(1.0 * theme.UI, w / sc["w"], h / sc["h"]))
        self.p.ox = (w - sc["w"] * self.p.k) / 2 - sc["x"] * self.p.k
        self.p.oy = (h - sc["h"] * self.p.k) / 2 - sc["y"] * self.p.k
        self.redraw()

    def zoom(self, by: float, x=None, y=None) -> None:
        self._commit()
        self._touched = True
        x = self.canvas.winfo_width() / 2 if x is None else x
        y = self.canvas.winfo_height() / 2 if y is None else y
        k = max(self.MIN, min(self.MAX, self.p.k * by))
        by = k / self.p.k
        self.p.ox, self.p.oy, self.p.k = x - (x - self.p.ox) * by, y - (y - self.p.oy) * by, k
        if self._job is None:
            self._job = self.after(15, self._zoomed)

    def _zoomed(self) -> None:
        self._job = None
        self.redraw()

    def shift(self, dx, dy) -> None:
        self._commit()
        self._touched = True
        self.p.ox += dx
        self.p.oy += dy
        self.canvas.move("all", dx, dy)

    def _wheel(self, e):
        d = wheel_router.direction(e)
        if e.state & 0x4:
            self.zoom(1 / 1.15 if d > 0 else 1.15, e.x, e.y)
        elif d:
            self.shift(-60 * d, 0)
        return "break"

    def _pan_start(self, e) -> None:
        self.drag = {"mode": "pan", "x": e.x, "y": e.y}

    def _pan(self, e) -> None:
        d = self.drag
        if d and d["mode"] == "pan":
            self.shift(e.x - d["x"], e.y - d["y"])
            d["x"], d["y"] = e.x, e.y

    def show_selected(self) -> None:
        """Выбранное с клавиатуры должно быть видно."""
        ns = self.model.selected()
        if not ns:
            return
        x, y = self.p.at(ns[0]["x"] + ns[0]["w"] / 2, ns[0]["y"] + ns[0]["h"] / 2)
        w, h = self.canvas.winfo_width(), self.canvas.winfo_height()
        if not (30 < x < w - 30 and 30 < y < h - 30):
            self.shift(w / 2 - x, h / 2 - y)

    # -- мышь -------------------------------------------------------------------------------------
    def hit(self, x, y) -> tuple[str, str] | None:
        """("port", сторона) | ("grip", "") | ("node", id) | ("edge", id) под точкой."""
        ids = self.canvas.find_overlapping(x - 4, y - 4, x + 4, y + 4)
        found = None
        for item in reversed(ids):
            tags = self.canvas.gettags(item)
            for tag in tags:
                if tag.startswith("port_"):
                    return "port", tag[5:]
                if tag == "grip":
                    return "grip", ""
                if tag.startswith("r_") and found is None:
                    ref = tag[2:]
                    found = ("node", ref) if self.model.node(ref) and not self._is_edge(item, ref) else ("edge", ref)
        return found

    def _is_edge(self, item, ref) -> bool:
        return self.model.get_edge(ref) is not None

    def _press(self, e):
        self._commit()
        self._touched = True
        self.canvas.focus_set()
        got = self.hit(e.x, e.y)
        wx, wy = self.p.world(e.x, e.y)
        more = bool(e.state & 0x5)
        self.drag = None
        if got and got[0] == "node" and self.link_from:
            self._finish_link(got[1])
        elif got and got[0] == "port":
            src = self.model.selected()[0]
            self.drag = {"mode": "link", "from": src["id"], "side": got[1]}
        elif got and got[0] == "grip":
            n = self.model.selected()[0]
            self.model.remember()
            self.drag = {"mode": "size", "id": n["id"], "dx": n["x"] + n["w"] - wx, "dy": n["y"] + n["h"] - wy}
        elif got and got[0] == "node":
            self.model.pick(got[1], more)
            if self.model.sel:
                self.drag = {"mode": "move", "x": wx, "y": wy, "dx": 0, "dy": 0, "ids": self.model.carried()}
        elif got:
            self.model.pick_edge(got[1])
        else:
            if not more:
                self.model.pick(None)
            self.drag = {"mode": "box", "x": e.x, "y": e.y}
        self._marks()

    def _motion(self, e) -> None:
        d = self.drag
        if not d:
            return
        wx, wy = self.p.world(e.x, e.y)
        if d["mode"] == "move":
            dx, dy = snap(wx - d["x"]), snap(wy - d["y"])
            if (dx, dy) != (d["dx"], d["dy"]):
                self._drag_nodes(d, dx, dy)
        elif d["mode"] == "size":
            self.model.resize(d["id"], wx + d["dx"] - self.model.node(d["id"])["x"], wy + d["dy"] - self.model.node(d["id"])["y"])
            self.redraw()
        elif d["mode"] == "link":
            self.canvas.delete("rubber")
            x, y = self.p.at(*core.anchor(self.model.node(d["from"]), d["side"]))
            self.canvas.create_line(x, y, e.x, e.y, fill=theme.AMBER, width=2, arrow=tk.LAST, tags="rubber")
        elif d["mode"] == "box":
            self.canvas.delete("rubber")
            self.canvas.create_rectangle(d["x"], d["y"], e.x, e.y, outline=theme.CYAN, dash=(3, 3), tags="rubber")

    def _drag_nodes(self, d, dx, dy) -> None:
        """На лету двигаем готовые фигуры холста, заново считаем только задетые стрелки."""
        if not d.get("moved"):
            self.model.remember()
            d["moved"] = True
        sx, sy = dx - d["dx"], dy - d["dy"]
        d["dx"], d["dy"] = dx, dy
        for n in self.model.nodes:
            if n["id"] in d["ids"]:
                n["x"] += sx
                n["y"] += sy
                self.canvas.move("r_" + n["id"], sx * self.p.k, sy * self.p.k)
        by_id = {n["id"]: n for n in self.model.nodes}
        for ed in self.model.edges:
            if ed["from"] in d["ids"] or ed["to"] in d["ids"]:
                self.canvas.delete("r_" + ed["id"])
                self.p.paint(core.edge_scene(ed, by_id), self.colors, ed["id"])
        self._marks()

    def _release(self, e) -> None:
        d, self.drag = self.drag, None
        self.canvas.delete("rubber")
        if not d:
            return
        if d["mode"] in ("move", "size"):
            if d["mode"] == "size" or d.get("moved"):
                self.changed()
        elif d["mode"] == "box":
            if abs(e.x - d["x"]) + abs(e.y - d["y"]) > 6:
                (x1, y1), (x2, y2) = self.p.world(d["x"], d["y"]), self.p.world(e.x, e.y)
                self.model.pick_box(min(x1, x2), min(y1, y2), max(x1, x2), max(y1, y2))
                self._marks()
        elif d["mode"] == "link":
            got = self.hit(e.x, e.y)
            if got and got[0] == "node" and got[1] != d["from"]:
                self.model.connect(d["from"], got[1])
                self.changed()
            elif got is None:
                nid = self.model.add("step", *self.p.world(e.x, e.y))
                if nid:
                    self.model._link(d["from"], nid)
                    self.changed()
                    self.edit_text()

    def _double(self, e):
        got = self.hit(e.x, e.y)
        self.drag = None
        if got is None:
            self.add("step", *self.p.world(e.x, e.y))
        elif got[0] in ("node", "edge"):
            self.edit_text()
        return "break"

    def _context(self, e):
        got = self.hit(e.x, e.y)
        if got and got[0] == "node" and got[1] not in self.model.sel:
            self.model.pick(got[1])
        elif got and got[0] == "edge":
            self.model.pick_edge(got[1])
        self._marks()
        m = self.menu()
        if self.model.edge:
            self._fill_link_menu(m)
        elif self.model.sel:
            m.add_command(label=_t("Надпись"), command=self.edit_text)
            sub = self.menu(m)
            for sid, name in scheme_templates.shape_names().items():
                sub.add_command(label=name, command=lambda s=sid: (self.model.set_shape(s), self.changed()))
            m.add_cascade(label=_t("Сменить фигуру"), menu=sub)
            m.add_command(label=_t("Следующий шаг (N)"), command=self.grow)
            m.add_command(label=_t("Копия (Ctrl+D)"), command=self.duplicate)
            m.add_command(label=_t("Удалить"), command=self.delete)
        else:
            self._fill_add_menu(m, self.p.world(e.x, e.y))
        m.tk_popup(e.x_root, e.y_root)
        return "break"

    # -- действия ------------------------------------------------------------------------------------
    def _center(self) -> tuple[float, float]:
        return self.p.world(self.canvas.winfo_width() / 2, self.canvas.winfo_height() / 2)

    def _fill_add_menu(self, m, at=None) -> None:
        for i, (sid, name) in enumerate(scheme_templates.shape_names().items(), 1):
            m.add_command(label=name, accelerator=str(i),
                          command=lambda s=sid: self.add(s, *(at or self._center()), free=at is None))

    def add_menu(self) -> None:
        m = self.menu()
        self._fill_add_menu(m)
        self.popup(m, "add")

    def add(self, shape, x, y, free=False) -> None:
        if self.model.add(shape, x, y, free=free) is None:
            self.say(_t("Слишком много фигур: предел — {0}").format(core.MAX_NODES))
            return
        self.changed()
        self.show_selected()
        self.edit_text()

    def grow(self) -> None:
        if self.model.grow():
            self.changed()
            self.show_selected()
            self.edit_text()

    def duplicate(self) -> None:
        if self.model.duplicate():
            self.changed()

    def set_color(self, color) -> None:
        self.model.set_color(color)
        self.changed()

    def delete(self) -> None:
        self._commit()
        self.model.delete()
        self.changed()
        self.canvas.focus_set()

    def align_menu(self) -> None:
        m = self.menu()
        if len(self.model.sel) < 2:
            m.add_command(label=_t("Выделите две фигуры или больше: рамкой мышью или щелчком с Shift"), state=tk.DISABLED)
        else:
            for how, name in (("left", _t("По левому краю")), ("center", _t("По центру, друг под другом")),
                              ("right", _t("По правому краю")), ("top", _t("По верху")),
                              ("middle", _t("По середине, в один ряд")), ("bottom", _t("По низу"))):
                m.add_command(label=name, command=lambda h=how: (self.model.align(h), self.changed()))
            m.add_separator()
            for axis, name in (("x", _t("Равные промежутки в ряду")), ("y", _t("Равные промежутки в столбце"))):
                m.add_command(label=name, command=lambda a=axis: (self.model.spread(a), self.changed()),
                              state=tk.NORMAL if len(self.model.sel) > 2 else tk.DISABLED)
        self.popup(m, "align")

    def _fill_link_menu(self, m) -> None:
        def edit(**kw):
            self.model.edit_edge(**kw)
            self.changed()

        def reverse():
            self.model.reverse()
            self.changed()
        e = self.model.get_edge(self.model.edge)
        if e is None:
            m.add_command(label=_t("Провести от выделенной фигуры (C)"), command=self.start_link,
                          state=tk.NORMAL if len(self.model.sel) == 1 else tk.DISABLED)
            return
        m.add_command(label=_t("Надпись"), command=self.edit_text)
        m.add_command(label=_t("Развернуть"), command=reverse)
        m.add_command(label=_t("Сплошная") if e.get("dash") else _t("Пунктир"),
                      command=lambda: edit(dash=None if e.get("dash") else True))
        for value, name in ((None, _t("Стрелка в конце")), ("both", _t("Стрелки с двух сторон")), ("none", _t("Без стрелок"))):
            m.add_command(label=("● " if e.get("arrow") == value else "   ") + name, command=lambda v=value: edit(arrow=v))
        sides = {None: _t("сама"), "t": _t("сверху"), "r": _t("справа"), "b": _t("снизу"), "l": _t("слева")}
        for key, name in (("fs", _t("Откуда выходит")), ("ts", _t("Куда входит"))):
            sub = self.menu(m)
            for side, label in sides.items():
                sub.add_command(label=("● " if e.get(key) == side else "   ") + label,
                                command=lambda k=key, s=side: edit(**{k: s}))
            m.add_cascade(label=name, menu=sub)
        m.add_command(label=_t("Удалить"), command=self.delete)

    def link_menu(self) -> None:
        m = self.menu()
        self._fill_link_menu(m)
        self.popup(m, "link")

    def start_link(self) -> None:
        if len(self.model.sel) == 1:
            self.link_from = next(iter(self.model.sel))
            self.say(_t("Куда вести стрелку? Щёлкните фигуру или выберите её клавишей Tab и нажмите Enter. Esc — отмена."))
            self.canvas.focus_set()
            self._marks()

    def _finish_link(self, nid: str | None) -> None:
        src, self.link_from = self.link_from, None
        self.say()
        if src and nid and src != nid:
            self.model.connect(src, nid)
        self.changed()

    # -- надпись ----------------------------------------------------------------------------------------
    def edit_text(self) -> None:
        """Поле ввода поверх фигуры или стрелки. Enter — готово, Shift+Enter — новая строка, Esc — отмена."""
        self._commit()
        e = self.model.get_edge(self.model.edge)
        ns = self.model.selected()
        if e is None and len(ns) != 1:
            return
        size = max(9, core.rnd(core.FONT * self.p.k))
        if e:
            pts = core.route(self.model.node(e["from"]), self.model.node(e["to"]), e.get("fs"), e.get("ts"),
                             core.obstacles(self.model.data, e))
            x, y = self.p.at(*core.label_at(pts))
            w, h, text = 180, size + 12, e["text"]
            x, y = x - w / 2, y - h / 2
        else:
            n = ns[0]
            x, y = self.p.at(n["x"], n["y"])
            w, h, text = max(120, n["w"] * self.p.k), max(size * 2 + 14, n["h"] * self.p.k), n["text"]
            if n["shape"] == "frame":
                h = size * 2 + 10
        box = self.box = tk.Text(self.canvas, bg=theme.PANEL, fg=theme.TEXT, insertbackground=theme.CYAN, wrap=tk.WORD,
                                 font=(self.p.family, -size), relief=tk.FLAT, highlightthickness=2,
                                 highlightbackground=theme.AMBER, highlightcolor=theme.AMBER, undo=True)
        box.target = ("edge", e["id"]) if e else ("node", ns[0]["id"])
        box.insert("1.0", text)
        box.tag_add("sel", "1.0", "end-1c")
        box.place(x=x, y=y, width=w, height=h)
        box.focus_set()
        box.bind("<Return>", self._box_return)
        box.bind("<Escape>", lambda _e: self._commit(False) or "break")
        box.bind("<Tab>", lambda _e: self._commit() or "break")
        box.bind("<FocusOut>", lambda _e: self._commit())

    def _box_return(self, e):
        if e.state & 0x1:
            return None
        self._commit()
        return "break"

    def _commit(self, keep: bool = True) -> None:
        box, self.box = self.box, None
        if box is None:
            return
        text = box.get("1.0", "end-1c")
        kind, ref = box.target
        had_focus = self.focus_get() is box
        box.destroy()
        if had_focus:
            self.canvas.focus_set()
        if not keep:
            return
        if kind == "node":
            n = self.model.node(ref)
            if n and n["text"] != text.strip():
                self.model.set_text(ref, text)
                self.changed()
        else:
            e = self.model.get_edge(ref)
            text = " ".join(text.split())[:core.MAX_LABEL]
            if e and e["text"] != text:
                self.model.pick_edge(ref)
                self.model.edit_edge(text=text)
                self.changed()

    # -- клавиши --------------------------------------------------------------------------------------------
    def _key(self, e):
        ctrl, shift = bool(e.state & 0x4), bool(e.state & 0x1)
        k = key_of(e)
        m = self.model
        if ctrl:
            if k == "z":
                self.undo(not shift)
            elif k == "y":
                self.undo(False)
            elif k == "a":
                m.pick_all()
                self._marks()
            elif k == "d":
                self.duplicate()
            elif k in ("c", "x") and m.sel:
                FlowEditor.CLIP = m.copy()
                if k == "x":
                    self.delete()
            elif k == "v" and FlowEditor.CLIP:
                if m.paste(FlowEditor.CLIP):
                    self.changed()
                    self.show_selected()
            elif k == "s" and self.on_save:
                self.on_save()
            else:
                return None
            return "break"
        step = {"Left": (-1, 0), "Right": (1, 0), "Up": (0, -1), "Down": (0, 1)}.get(k)
        shapes = list(scheme_templates.shape_names())
        if k in ("Tab", "ISO_Left_Tab"):
            if not m.cycle(-1 if shift or k == "ISO_Left_Tab" else 1):
                self._marks()
                return None                          # дошли до края — Tab уходит к кнопкам
            self._marks()
            self.show_selected()
        elif step and m.sel:
            by = 1 if shift else core.GRID
            m.nudge(step[0] * by, step[1] * by)
            self.changed()
            self.show_selected()
        elif step:
            self.shift(-60 * step[0], -60 * step[1])
        elif k in ("Return", "KP_Enter", "F2"):
            if self.link_from:
                self._finish_link(next(iter(m.sel), None))
            else:
                self.edit_text()
        elif k in ("Delete", "BackSpace"):
            if not (m.sel or m.edge):
                return None if k == "Delete" else "break"
            self.delete()
        elif k == "Escape":
            if self.link_from:
                self._finish_link(None)
            elif m.sel or m.edge:
                m.pick(None)
                self._marks()
            elif self.on_close:
                self.on_close()
            else:
                return None
        elif k == "n":
            self.grow()
        elif k == "c":
            self.start_link()
        elif k in ("plus", "equal", "KP_Add"):
            self.zoom(1.25)
        elif k in ("minus", "KP_Subtract"):
            self.zoom(1 / 1.25)
        elif k == "0":
            self.fit()
        elif k in "123456789" and len(k) == 1:
            self.add(shapes[int(k) - 1], *self._center(), free=True)
        else:
            return None
        return "break"


class SiteEditor(_Editor):
    """Макет сайта: страница из блоков, справа — поля выбранного блока."""

    HINT = _t("Щелчок — выбрать блок, перетащить — переставить · ↑ ↓ — по блокам · Alt+↑ ↓ — переставить · "
              "Enter — к полям · Ctrl+D — копия · Delete — удалить")

    def __init__(self, master, data, **kw) -> None:
        super().__init__(master, SiteModel(data), **kw)
        self.phone = self.play = False
        if self.on_close:
            self.button("back", _t("◀ К ТЕКСТУ"), self.on_close, theme.GREEN)
        self.button("page", "", self.page_menu, theme.GREEN)
        self.button("add", _t("+ БЛОК ▾"), self.add_menu, theme.GREEN)
        self.button("up", "▲", lambda: self.move(-1), width=30)
        self.button("down", "▼", lambda: self.move(1), gap=2, width=30)
        self.button("phone", _t("ТЕЛЕФОН"), self.toggle_phone, gap=8)
        self.button("play", _t("▶ ПРОКЛИКАТЬ"), self.toggle_play, theme.AMBER)
        self.button("color", _t("ЦВЕТ ▾"), lambda: self.color_menu("color", self.set_accent))
        self._common_buttons()
        body = tk.Frame(self, bg=theme.PANEL)
        body.pack(fill=tk.BOTH, expand=True)
        self.side = tk.Frame(body, bg=theme.PANEL, width=px(270), height=px(170))
        self.side.pack_propagate(False)
        sb = make_vscroll(body)
        sb.pack(side=tk.RIGHT, fill=tk.Y)
        self._narrow = None
        body.bind("<Configure>", lambda e: self._place_side(e.width < px(600)))
        c = self.canvas = tk.Canvas(body, bg=theme.BG2, highlightthickness=1, highlightbackground=theme.LINE,
                                    highlightcolor=theme.CYAN, takefocus=1, yscrollcommand=sb.set)
        c.pack(side=tk.LEFT, fill=tk.BOTH, expand=True)
        sb.config(command=c.yview)
        self.p = Painter(c)
        # страница известна сразу, рисунок появится после первой раскладки (_on_size): щелчок или
        # клавиша до неё не должны падать на пустой сцене
        self.scene: dict = core.page_scene(self.model.data, self.model.here, self.phone)
        self.drag: dict | None = None
        self._size_job = self._field_job = None
        self._fields: dict = {}
        for seq, fn in (("<ButtonPress-1>", self._press), ("<B1-Motion>", self._motion), ("<ButtonRelease-1>", self._release),
                        ("<Double-Button-1>", lambda _e: self.focus_fields()), ("<Key>", self._key),
                        ("<Configure>", self._on_size), ("<Motion>", self._hover)):
            c.bind(seq, fn)
        self._place_side(False)
        self.inspect()

    def _place_side(self, narrow: bool) -> None:
        """Поля блока — справа, а на узком окне под страницей: иначе она сжимается до марки."""
        if narrow == self._narrow:
            return
        self._narrow = narrow
        first = self.side.master.winfo_children()[1]          # полоса прокрутки: поля встают раньше неё
        if narrow:
            self.side.pack(side=tk.BOTTOM, fill=tk.X, padx=0, pady=(px(4), 0), before=first)
        else:
            self.side.pack(side=tk.RIGHT, fill=tk.Y, padx=(px(6), 0), pady=0, before=first)

    # -- рисование ------------------------------------------------------------------------
    def _on_size(self, _e) -> None:
        if self._size_job is None:
            self._size_job = self.after(30, self._sized)

    def _sized(self) -> None:
        self._size_job = None
        self.redraw()

    def redraw(self) -> None:
        c, p = self.canvas, self.p
        self.colors = skin_colors(self.model.data)
        sc = self.scene = core.page_scene(self.model.data, self.model.here, self.phone)
        w = max(50, c.winfo_width())
        p.k = min(theme.UI, (w - 24) / sc["w"])
        p.ox, p.oy = (w - sc["w"] * p.k) / 2, 12
        top = c.yview()[0]
        c.delete("all")
        p.paint(sc["items"], self.colors)
        if not self.model.here["blocks"]:
            c.create_text(w / 2, 120, text=_t("Страница пуста. «+ БЛОК» — добавить шапку, текст, картинку…"),
                          fill=self.colors["w:muted"], font=theme.font(11), width=w * 0.7, justify="center")
        c.configure(scrollregion=(0, 0, w, sc["h"] * p.k + 24))
        c.yview_moveto(top)
        self._marks()
        self.buttons["page"].set_text(self._short(self.model.here["name"] or _t("Без названия")) + " ▾")
        self.buttons["phone"].set_active(self.phone)
        self.buttons["play"].set_active(self.play)

    @staticmethod
    def _short(s: str) -> str:
        return s if len(s) < 19 else s[:17] + "…"

    def place_of(self, bid) -> dict | None:
        return next((b for b in self.scene["blocks"] if b["id"] == bid), None)

    def _marks(self) -> None:
        self.canvas.delete("mark")
        b = self.place_of(self.model.block)
        if b and not self.play:
            self.canvas.create_rectangle(*self.p.at(0, b["y"]), *self.p.at(self.scene["w"], b["y"] + b["h"]),
                                         outline=theme.AMBER, width=3, tags="mark")

    def show_block(self) -> None:
        b = self.place_of(self.model.block)
        if b is None:
            return
        total = max(1, self.scene["h"] * self.p.k + 24)
        a, z = self.canvas.yview()
        top, low = self.p.at(0, b["y"])[1] / total, self.p.at(0, b["y"] + b["h"])[1] / total
        if top < a or low > z:
            self.canvas.yview_moveto(max(0.0, top - 0.02))

    # -- мышь ----------------------------------------------------------------------------------
    def _where(self, e) -> tuple[float, float]:
        return self.p.world(self.canvas.canvasx(e.x), self.canvas.canvasy(e.y))

    def _link_at(self, e) -> str:
        x, y = self._where(e)
        return next((h["to"] for h in self.scene["hits"] if h["x"] <= x <= h["x"] + h["w"] and h["y"] <= y <= h["y"] + h["h"]), "")

    def _hover(self, e) -> None:
        self.canvas.configure(cursor="hand2" if self.play and self._link_at(e) else "")

    def _block_at(self, y) -> int | None:
        return next((i for i, b in enumerate(self.scene["blocks"]) if b["y"] <= y < b["y"] + b["h"]), None)

    def _press(self, e) -> None:
        self.flush()
        self.canvas.focus_set()
        if self.play:
            to = self._link_at(e)
            if to:
                self.open_page(to)
            return
        i = self._block_at(self._where(e)[1])
        self.select(self.scene["blocks"][i]["id"] if i is not None else None)
        self.drag = {"y": e.y, "from": i, "to": None} if i is not None else None

    def _motion(self, e) -> None:
        d = self.drag
        if not d or abs(e.y - d["y"]) < 8 and d["to"] is None:
            return
        i = self._block_at(self._where(e)[1])
        if i is None:
            return
        d["to"] = i
        self.canvas.delete("drop")
        b = self.scene["blocks"][i]
        y = self.p.at(0, b["y"] + (b["h"] if i > d["from"] else 0))[1]
        self.canvas.create_line(self.p.ox, y, self.p.ox + self.scene["w"] * self.p.k, y, fill=theme.GREEN, width=4, tags="drop")

    def _release(self, _e) -> None:
        d, self.drag = self.drag, None
        self.canvas.delete("drop")
        if d and d["to"] is not None and d["to"] != d["from"]:
            self.model.place_block(d["to"])
            self.changed()

    # -- действия --------------------------------------------------------------------------------------
    def select(self, bid: str | None) -> None:
        if bid != self.model.block:
            self.model.block = bid
            self.inspect()
        self._marks()

    def refresh(self) -> None:
        """После правки извне полей: и холст, и поля."""
        self.changed()
        self.inspect()
        self.show_block()

    def undo(self, back: bool) -> None:
        self.flush()
        if self.model.undo(back):
            self.refresh()

    def delete(self) -> None:
        self.flush()
        self.model.delete_block()
        self.refresh()

    def move(self, step: int) -> None:
        self.flush()
        self.model.move_block(step)
        self.changed()
        self.show_block()

    def add_menu(self) -> None:
        m = self.menu()
        for i, (bid, name) in enumerate(scheme_templates.block_names().items(), 1):
            m.add_command(label=name, accelerator=str(i), command=lambda b=bid: self.add(b))
        self.popup(m, "add")

    def add(self, kind: str) -> None:
        self.flush()
        if not self.model.add_block(scheme_templates.new_block(kind, "new")):
            self.say(_t("На странице слишком много блоков: предел — {0}").format(core.MAX_BLOCKS))
            return
        self.refresh()

    def duplicate(self) -> None:
        self.flush()
        if self.model.duplicate():
            self.refresh()

    def set_accent(self, color) -> None:
        self.model.set_accent(color)
        self.changed()

    def toggle_phone(self) -> None:
        self.phone = not self.phone
        self.redraw()

    def toggle_play(self) -> None:
        self.flush()
        self.play = not self.play
        self.redraw()
        self.say(_t("Щёлкайте по кнопкам и ссылкам, как на настоящем сайте. Ещё раз «ПРОКЛИКАТЬ» — вернуться к правке.")
                 if self.play else "")

    def open_page(self, pid: str) -> None:
        self.flush()
        self.model.open_page(pid)
        self.canvas.yview_moveto(0)
        self.redraw()
        self.inspect()

    def page_menu(self) -> None:
        m = self.menu()
        for p in self.model.pages:
            m.add_command(label=("● " if p["id"] == self.model.page else "   ") + (p["name"] or _t("Без названия")),
                          command=lambda i=p["id"]: self.open_page(i))
        m.add_separator()
        m.add_command(label=_t("Новая страница…"), command=self.new_page)
        m.add_command(label=_t("Копия этой страницы…"), command=lambda: self.new_page(True))
        m.add_command(label=_t("Переименовать…"), command=self.rename_page)
        m.add_command(label=_t("Удалить страницу"), command=self.delete_page,
                      state=tk.NORMAL if len(self.model.pages) > 1 else tk.DISABLED)
        self.popup(m, "page")

    def ask_name(self, title: str, value: str = "") -> str:
        return NameDialog(self, title, value).run() or ""

    def new_page(self, like: bool = False) -> None:
        self.flush()
        name = self.ask_name(_t("Новая страница"))
        if not name:
            return
        if self.model.add_page(name, like):
            self.refresh()
        else:
            self.say(_t("Слишком много страниц: предел — {0}").format(core.MAX_PAGES))

    def rename_page(self) -> None:
        name = self.ask_name(_t("Название страницы"), self.model.here["name"])
        if name:
            self.model.rename_page(name)
            self.refresh()

    def delete_page(self) -> None:
        self.flush()
        if self.model.delete_page():
            self.refresh()

    # -- поля блока -------------------------------------------------------------------------------------------
    TITLES = {"header", "hero", "text", "image", "cards", "form", "buttons", "footer"}
    TEXTS = {"hero", "text", "image", "cards", "form", "footer"}
    ITEMS = {"header", "menu", "hero", "cards", "form", "buttons", "footer"}

    def _entry(self, master, value: str) -> tk.Entry:
        e = tk.Entry(master, bg=theme.BG2, fg=theme.TEXT, insertbackground=theme.CYAN, relief=tk.FLAT, font=theme.font(10),
                     highlightthickness=1, highlightbackground=theme.LINE, highlightcolor=theme.CYAN)
        e.insert(0, value)
        e.bind("<KeyRelease>", self._typed)
        e.bind("<FocusOut>", lambda _e: self.flush())
        return e

    def _caption(self, master, text: str) -> None:
        tk.Label(master, text=text, bg=theme.PANEL, fg=theme.MUTED, font=theme.font(9), anchor="w").pack(fill=tk.X, pady=(px(6), 0))

    def inspect(self) -> None:
        """Собрать поля для выбранного блока."""
        for w in self.side.winfo_children():
            w.destroy()
        self._fields = {}
        b = self.model.current
        if b is None:
            tk.Label(self.side, text=_t("Выберите блок на странице — здесь появятся его надписи и ссылки."), bg=theme.PANEL,
                     fg=theme.MUTED, font=theme.font(10), wraplength=px(250), justify="left", anchor="nw").pack(fill=tk.X)
            return
        sb = make_vscroll(self.side)
        sb.pack(side=tk.RIGHT, fill=tk.Y)
        cv = tk.Canvas(self.side, bg=theme.PANEL, highlightthickness=0, yscrollcommand=sb.set)
        cv.pack(fill=tk.BOTH, expand=True)
        sb.config(command=cv.yview)
        f = tk.Frame(cv, bg=theme.PANEL)
        win = cv.create_window(0, 0, window=f, anchor="nw")
        cv.bind("<Configure>", lambda e: e.width > 1 and cv.itemconfigure(win, width=e.width))
        f.bind("<Configure>", lambda _e: cv.configure(scrollregion=(0, 0, f.winfo_reqwidth(), f.winfo_reqheight())))
        kind = b["type"]
        tk.Label(f, text=scheme_templates.block_names()[kind].upper(), bg=theme.PANEL, fg=theme.CYAN,
                 font=theme.font(10, True), anchor="w").pack(fill=tk.X)
        if kind in self.TITLES:
            self._caption(f, _t("Заголовок"))
            self._fields["title"] = self._entry(f, b["title"])
            self._fields["title"].pack(fill=tk.X, ipady=px(2))
        if kind in self.TEXTS:
            self._caption(f, _t("Надпись на кнопке") if kind == "form" else _t("Текст"))
            t = tk.Text(f, height=1 if kind == "form" else 4, width=10, wrap=tk.WORD, bg=theme.BG2, fg=theme.TEXT,
                        insertbackground=theme.CYAN, relief=tk.FLAT, font=theme.font(10), highlightthickness=1,
                        highlightbackground=theme.LINE, highlightcolor=theme.CYAN)
            t.insert("1.0", b["text"])
            t.bind("<KeyRelease>", self._typed)
            t.bind("<FocusOut>", lambda _e: self.flush())
            t.pack(fill=tk.X)
            self._fields["text"] = t
        if kind in self.ITEMS:
            self._caption(f, {"cards": _t("Карточки"), "form": _t("Поля"), "hero": _t("Кнопки"), "buttons": _t("Кнопки")}
                          .get(kind, _t("Ссылки")))
            rows = self._fields["items"] = []
            for i, it in enumerate(b["items"]):
                rows.append(self._item_row(f, i, it, kind))
            HudButton(f, _t("+ СТРОКА"), self.add_item, height=26, font_size=9, color=theme.GREEN).pack(anchor="w", pady=px(6))
        for w in self._all(f):
            if isinstance(w, (tk.Entry, tk.Text)):
                w.bind("<Escape>", lambda _e: (self.flush(), self.canvas.focus_set(), "break")[2])

    def _all(self, w):
        for c in w.winfo_children():
            yield c
            yield from self._all(c)

    def _item_row(self, f, i: int, it: dict, kind: str) -> dict:
        box = tk.Frame(f, bg=theme.PANEL, highlightthickness=1, highlightbackground=theme.LINE)
        box.pack(fill=tk.X, pady=(px(3), 0))
        top = tk.Frame(box, bg=theme.PANEL)
        top.pack(fill=tk.X)
        x = tk.Label(top, text="✕", bg=theme.PANEL, fg=theme.MUTED, font=theme.font(9, True), cursor="hand2", takefocus=1)
        x.pack(side=tk.RIGHT, padx=px(4))
        for seq in ("<Button-1>", "<Return>", "<space>"):
            x.bind(seq, lambda _e: self.delete_item(i) or "break")
        row = {"text": self._entry(top, it["text"]), "note": None, "to": it["to"]}
        row["text"].pack(side=tk.LEFT, fill=tk.X, expand=True)
        if kind in ("cards", "form"):
            row["note"] = self._entry(box, it["note"])
            row["note"].pack(fill=tk.X)
        if kind != "form":
            names = {"": _t("никуда не ведёт"), **{p["id"]: "→ " + (p["name"] or _t("Без названия")) for p in self.model.pages}}
            to = tk.Menubutton(box, text=names.get(it["to"], ""), bg=theme.PANEL, fg=theme.CYAN if it["to"] else theme.MUTED,
                               activebackground=theme.PANEL, activeforeground=theme.TEXT, font=theme.font(9), anchor="w",
                               relief=tk.FLAT, bd=0, takefocus=1, cursor="hand2")
            m = self.menu(to)
            for pid, name in names.items():
                m.add_command(label=name, command=lambda p=pid: self.set_link(i, p))
            to.configure(menu=m)
            to.pack(fill=tk.X)
        return row

    def _typed(self, _e=None) -> None:
        if self._field_job is not None:
            self.after_cancel(self._field_job)
        self._field_job = self.after(350, self.flush)

    def flush(self) -> None:
        """Набранное в полях — в макет."""
        if self._field_job is not None:
            self.after_cancel(self._field_job)
            self._field_job = None
        b = self.model.current
        if b is None or not self._fields:
            return
        new = {}
        try:
            if "title" in self._fields:
                new["title"] = " ".join(self._fields["title"].get().split())[:core.MAX_LABEL]
            if "text" in self._fields:
                new["text"] = self._fields["text"].get("1.0", "end-1c")[:core.MAX_TEXT]
            if "items" in self._fields:
                new["items"] = [{"text": " ".join(r["text"].get().split())[:core.MAX_LABEL],
                                 "note": r["note"].get()[:core.MAX_TEXT] if r["note"] else it["note"], "to": it["to"]}
                                for r, it in zip(self._fields["items"], b["items"])]
        except tk.TclError:
            return                                    # поля уже разобраны
        if any(b[k] != v for k, v in new.items()):
            self.model.edit(**new)
            self.changed()

    def _items_edit(self, change) -> None:
        self.flush()
        items = [dict(it) for it in self.model.current["items"]]
        change(items)
        self.model.edit(items=items)
        self.refresh()

    def add_item(self) -> None:
        if len(self.model.current["items"]) < core.MAX_ITEMS:
            self._items_edit(lambda items: items.append({"text": _t("Пункт"), "note": "", "to": ""}))
            self._fields["items"][-1]["text"].focus_set()
            self._fields["items"][-1]["text"].selection_range(0, tk.END)

    def delete_item(self, i: int) -> None:
        self._items_edit(lambda items: items.pop(i))

    def set_link(self, i: int, pid: str) -> None:
        self._items_edit(lambda items: items[i].update(to=pid))

    def focus_fields(self) -> None:
        w = self._fields.get("title") or self._fields.get("text") or next(
            (r["text"] for r in self._fields.get("items", [])), None)
        if w is not None:
            w.focus_set()

    # -- клавиши ---------------------------------------------------------------------------------------------------
    def _key(self, e):
        ctrl, shift, alt = bool(e.state & 0x4), bool(e.state & 0x1), bool(e.state & (0x20000 if WIN else 0x8))
        k = key_of(e)
        kinds = list(scheme_templates.block_names())
        if ctrl:
            if k == "z":
                self.undo(not shift)
            elif k == "y":
                self.undo(False)
            elif k == "d":
                self.duplicate()
            elif k == "s" and self.on_save:
                self.on_save()
            else:
                return None
        elif k in ("Up", "Down"):
            d = 1 if k == "Down" else -1
            if alt:
                self.move(d)
            else:
                self.model.cycle(d)
                self.inspect()
                self._marks()
                self.show_block()
        elif k in ("Return", "KP_Enter", "F2"):
            self.focus_fields()
        elif k in ("Delete", "BackSpace"):
            if self.model.current is None:
                return None if k == "Delete" else "break"
            self.delete()
        elif k == "Escape":
            if self.play:
                self.toggle_play()
            elif self.model.block:
                self.select(None)
            elif self.on_close:
                self.on_close()
            else:
                return None
        elif k in "123456789" and len(k) == 1:
            self.add(kinds[int(k) - 1])
        else:
            return None
        return "break"


def _modal():
    from stamina.pilot_screens import Modal
    return Modal


class NameDialog(_modal()):
    """Одна строка ввода."""

    def __init__(self, master, title: str, value: str = "") -> None:
        super().__init__(master, title, accent=theme.CYAN)
        self.entry = tk.Entry(self.body, width=36, bg=theme.BG2, fg=theme.TEXT, insertbackground=theme.CYAN, relief=tk.FLAT,
                              font=theme.font(11), highlightthickness=1, highlightbackground=theme.LINE,
                              highlightcolor=theme.CYAN)
        self.entry.insert(0, value)
        self.entry.selection_range(0, tk.END)
        self.entry.pack(fill=tk.X, ipady=px(3))
        row = tk.Frame(self.body, bg=theme.PANEL)
        row.pack(fill=tk.X, pady=(px(10), 0))
        HudButton(row, _t("ГОТОВО"), self.ok, height=32, font_size=9, color=theme.GREEN).pack(side=tk.LEFT)
        HudButton(row, _t("ОТМЕНА"), self.cancel, height=32, font_size=9, color=theme.MUTED).pack(side=tk.LEFT, padx=px(6))
        self.bind("<Return>", lambda _e: self.ok())
        self.after(30, self.entry.focus_set)

    def ok(self) -> None:
        self.result = self.entry.get().strip() or None
        self.destroy()


class ListDialog(_modal()):
    """«Схема из списка»: шаги строчками → блок-схема. result — данные схемы."""

    def __init__(self, master) -> None:
        super().__init__(master, _t("Схема из списка"), accent=theme.CYAN)
        tk.Label(self.body, bg=theme.PANEL, fg=theme.MUTED, font=theme.font(9), justify="left", anchor="w", wraplength=px(520),
                 text=_t("Каждая строка — шаг. Строка со знаком вопроса — условие, под ним с отступом ветки «да: …» и «нет: …». "
                         "«-> Название шага» ведёт стрелку к этому шагу.")).pack(fill=tk.X, pady=(0, px(6)))
        self.text = tk.Text(self.body, width=60, height=12, bg=theme.BG2, fg=theme.TEXT, insertbackground=theme.CYAN,
                            relief=tk.FLAT, font=theme.font(11, mono=True), highlightthickness=1, undo=True,
                            highlightbackground=theme.LINE, highlightcolor=theme.CYAN)
        self.text.insert("1.0", scheme_templates.example_text())
        self.text.pack(fill=tk.BOTH, expand=True)
        self.error = tk.Label(self.body, text="", bg=theme.PANEL, fg=theme.AMBER, font=theme.font(9), anchor="w")
        self.error.pack(fill=tk.X)
        row = tk.Frame(self.body, bg=theme.PANEL)
        row.pack(fill=tk.X, pady=(px(6), 0))
        HudButton(row, _t("ПОСТРОИТЬ  Ctrl+Enter"), self.ok, height=32, font_size=9, color=theme.GREEN).pack(side=tk.LEFT)
        HudButton(row, _t("ОТМЕНА"), self.cancel, height=32, font_size=9, color=theme.MUTED).pack(side=tk.LEFT, padx=px(6))
        self.text.bind("<Control-Return>", lambda _e: self.ok() or "break")
        self.after(30, self.text.focus_set)

    def ok(self) -> None:
        try:
            data = core.from_text(self.text.get("1.0", "end-1c"))
        except core.SchemeError:
            data = None
        if not data or not data["nodes"]:
            self.error.configure(text=_t("Напишите хотя бы один шаг (и не больше {0})").format(core.MAX_NODES))
            return
        self.result = data
        self.destroy()


def open_editor(master, data: dict, **kw) -> _Editor:
    return (FlowEditor if data["kind"] == "flow" else SiteEditor)(master, json.loads(json.dumps(data)), **kw)
