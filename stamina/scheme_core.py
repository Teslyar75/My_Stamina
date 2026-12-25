"""Блок-схемы и макеты сайтов: формат, раскладка, картинка — без Tk.

Эталон для обоих клиентов. Веб-бэкенд держит копию этого файла (backend/tools/sync_docs.py), а
frontend/src/docs/scheme/scene.ts повторяет раскладку и сверяется с ней по общим примерам
(tests/data/scheme_cases.json). Меняете числа здесь — пересоберите примеры и копию.

Схема:  {"v": 1, "kind": "flow", "nodes": [...], "edges": [...]}
Макет:  {"v": 1, "kind": "site", "accent": "blue", "pages": [{"id", "name", "blocks": [...]}]}

Раскладка выдаёт список простых фигур («сцену»): rect, ellipse, poly, line, text. Цвета в ней —
роли («f:blue», «ink»), поэтому на экране схема берёт цвета скина, а в файле остаётся светлой.
Шрифт моноширинный: ширина буквы всегда 0.6 кегля, и переносы строк везде одинаковы.
"""
from __future__ import annotations

import html
import io
import json
import math
import re
import zipfile
from functools import lru_cache
from pathlib import Path

VERSION = 1
SHAPES = ("start", "step", "if", "io", "db", "service", "user", "note", "frame")
#: Половины размеров кратны шагу сетки: центры соседних фигур встают на одну линию без изломов стрелок.
SIZES = {"start": (160, 40), "step": (160, 60), "if": (180, 120), "io": (180, 60), "db": (140, 80),
         "service": (180, 60), "user": (120, 80), "note": (160, 80), "frame": (420, 260)}
DEFAULT_COLOR = {"start": "green", "step": "blue", "if": "amber", "io": "violet", "db": "gray",
                 "service": "blue", "user": "green", "note": "amber", "frame": "gray"}
COLORS = ("blue", "green", "amber", "red", "violet", "gray")
SIDES = ("t", "r", "b", "l")
ARROWS = ("end", "both", "none")
BLOCKS = ("header", "menu", "hero", "text", "image", "cards", "form", "buttons", "footer")

MAX_NODES, MAX_EDGES = 1000, 2000
MAX_PAGES, MAX_BLOCKS, MAX_ITEMS = 30, 60, 24
MAX_TEXT, MAX_LABEL = 2000, 200
MAX_XY = 50_000
MAX_JSON = 2_000_000

GRID = 10
FONT, LINE = 14, 18
CHAR = 0.6

LIGHT = {
    "paper": "#FFFFFF", "ink": "#1D2330", "line": "#4A5568",
    "f:blue": "#E3EEFF", "f:green": "#E2F6E8", "f:amber": "#FFF3D6", "f:red": "#FFE4E6",
    "f:violet": "#EFE6FF", "f:gray": "#F1F3F6",
    "s:blue": "#2F6FD6", "s:green": "#2C8A4B", "s:amber": "#B97700", "s:red": "#C43A4B",
    "s:violet": "#7A4BD0", "s:gray": "#6A7585",
    "w:bg": "#FFFFFF", "w:ink": "#1D2330", "w:muted": "#5B6675", "w:line": "#CBD3DE",
    "w:soft": "#F3F5F9", "w:on": "#FFFFFF",
}


class SchemeError(ValueError):
    """Файл схемы не похож на схему или больше допустимого."""


def rnd(v: float) -> int:
    """Округление, одинаковое в Python и JavaScript."""
    return math.floor(v + 0.5)


# -- проверка чужих данных ---------------------------------------------------------
_ID = re.compile(r"^[A-Za-z0-9_-]{1,24}$")
_CTRL = re.compile(r"[\x00-\x08\x0b-\x1f\x7f\u2028\u2029\ud800-\udfff\ufffe\uffff]")


def _text(v, limit: int, lines: bool = True) -> str:
    s = v if isinstance(v, str) else ""
    s = _CTRL.sub("", s.replace("\r\n", "\n"))
    if not lines:
        s = " ".join(s.split())
    return s[:limit]


def _int(v, low: int, high: int, default: int) -> int:
    if isinstance(v, bool) or not isinstance(v, (int, float)) or not math.isfinite(v):
        return default
    return max(low, min(high, rnd(v)))


def _items(v, limit: int, what: str) -> list:
    if v is None:
        return []
    if not isinstance(v, list):
        raise SchemeError(f"{what}: list expected")
    if len(v) > limit:
        raise SchemeError(f"{what}: more than {limit}")
    if not all(isinstance(x, dict) for x in v):
        raise SchemeError(f"{what}: object expected")
    return v


def _id(v, used: set) -> str:
    if not isinstance(v, str) or not _ID.match(v) or v in used:
        raise SchemeError("bad id")
    used.add(v)
    return v


def clean(data) -> dict:
    """Проверенная копия: только известные поля в допустимых пределах. Чужое — SchemeError."""
    if isinstance(data, (str, bytes)):
        if len(data) > MAX_JSON:
            raise SchemeError("too big")
        try:
            data = json.loads(data)
        except (ValueError, RecursionError) as exc:
            raise SchemeError("not json") from exc
    if not isinstance(data, dict):
        raise SchemeError("object expected")
    if data.get("v", VERSION) != VERSION:
        raise SchemeError("unknown version")
    if data.get("kind") == "flow":
        return _clean_flow(data)
    if data.get("kind") == "site":
        return _clean_site(data)
    raise SchemeError("unknown kind")


def _clean_flow(data: dict) -> dict:
    nodes, edges, ids = [], [], set()
    for n in _items(data.get("nodes"), MAX_NODES, "nodes"):
        shape = n.get("shape")
        if shape not in SHAPES:
            raise SchemeError("unknown shape")
        w0, h0 = SIZES[shape]
        color = n.get("color")
        nodes.append({"id": _id(n.get("id"), ids), "shape": shape,
                      "x": _int(n.get("x"), -MAX_XY, MAX_XY, 0), "y": _int(n.get("y"), -MAX_XY, MAX_XY, 0),
                      "w": _int(n.get("w"), 40, 3000, w0), "h": _int(n.get("h"), 30, 3000, h0),
                      "text": _text(n.get("text"), MAX_TEXT),
                      "color": color if color in COLORS else DEFAULT_COLOR[shape]})
    known = set(ids)                            # у фигур и стрелок общий список id: по нему ищут их на холсте
    for e in _items(data.get("edges"), MAX_EDGES, "edges"):
        a, b = e.get("from"), e.get("to")
        if not isinstance(a, str) or not isinstance(b, str) or a not in known or b not in known or a == b:
            raise SchemeError("edge without a shape")
        out = {"id": _id(e.get("id"), ids), "from": a, "to": b, "text": _text(e.get("text"), MAX_LABEL, False)}
        for key in ("fs", "ts"):
            if e.get(key) in SIDES:
                out[key] = e[key]
        if e.get("dash") is True:
            out["dash"] = True
        if e.get("arrow") in ("both", "none"):
            out["arrow"] = e["arrow"]
        edges.append(out)
    return {"v": VERSION, "kind": "flow", "nodes": nodes, "edges": edges}


def _clean_site(data: dict) -> dict:
    raw = _items(data.get("pages"), MAX_PAGES, "pages")
    if not raw:
        raise SchemeError("no pages")
    ids: set = set()
    pages = [{"id": _id(p.get("id"), ids), "name": _text(p.get("name"), MAX_LABEL, False)} for p in raw]
    for page, p in zip(pages, raw):
        blocks, bids = [], set()
        for b in _items(p.get("blocks"), MAX_BLOCKS, "blocks"):
            if b.get("type") not in BLOCKS:
                raise SchemeError("unknown block")
            items = []
            for it in _items(b.get("items"), MAX_ITEMS, "items"):
                to = it.get("to")
                items.append({"text": _text(it.get("text"), MAX_LABEL, False), "note": _text(it.get("note"), MAX_TEXT),
                              "to": to if isinstance(to, str) and to in ids else ""})
            blocks.append({"id": _id(b.get("id"), bids), "type": b["type"],
                           "title": _text(b.get("title"), MAX_LABEL, False),
                           "text": _text(b.get("text"), MAX_TEXT), "items": items})
        page["blocks"] = blocks
    accent = data.get("accent")
    return {"v": VERSION, "kind": "site", "accent": accent if accent in COLORS else "blue", "pages": pages}


def words(data: dict) -> str:
    """Все надписи одной строкой — для поиска по списку документов."""
    out = []
    if data["kind"] == "flow":
        out = [n["text"] for n in data["nodes"]] + [e["text"] for e in data["edges"]]
    else:
        for p in data["pages"]:
            out.append(p["name"])
            for b in p["blocks"]:
                out += [b["title"], b["text"]]
                for it in b["items"]:
                    out += [it["text"], it["note"]]
    return " ".join(" ".join(s.split()) for s in out if s.strip())


# -- текст ---------------------------------------------------------------------------
def wrap(text: str, width: int, size: int) -> list[str]:
    """Перенос по словам; слово длиннее строки режется."""
    per = max(1, math.floor(width / (CHAR * size) + 1e-6))
    out: list[str] = []
    for para in text.split("\n"):
        line = ""
        for word in para.split(" "):
            while len(word) > per:
                if line:
                    out.append(line)
                    line = ""
                out.append(word[:per])
                word = word[per:]
            if not line:
                line = word
            elif len(line) + 1 + len(word) <= per:
                line += " " + word
            else:
                out.append(line)
                line = word
        out.append(line)
    return out


def _t(x, y, s, size, color, anchor="m", bold=False) -> dict:
    return {"k": "text", "x": x, "y": y, "s": s, "size": size, "color": color, "a": anchor, "b": bold}


def _rect(x, y, w, h, fill="", stroke="", r=0, sw=2, dash=False) -> dict:
    return {"k": "rect", "x": x, "y": y, "w": w, "h": h, "r": r, "fill": fill, "stroke": stroke, "sw": sw,
            "dash": dash}


def _ellipse(x, y, w, h, fill="", stroke="", sw=2) -> dict:
    return {"k": "ellipse", "x": x, "y": y, "w": w, "h": h, "fill": fill, "stroke": stroke, "sw": sw}


def _poly(pts, fill="", stroke="", sw=2) -> dict:
    return {"k": "poly", "pts": pts, "fill": fill, "stroke": stroke, "sw": sw}


def _line(pts, stroke="line", sw=2, dash=False) -> dict:
    return {"k": "line", "pts": pts, "stroke": stroke, "sw": sw, "dash": dash}


# -- блок-схема --------------------------------------------------------------------------
def _box(n: dict) -> tuple[int, int, int, int]:
    """Место под надпись внутри фигуры: x, y, w, h."""
    x, y, w, h, s = n["x"], n["y"], n["w"], n["h"], n["shape"]
    if s == "if":
        return x + w // 4, y + h // 4, w - 2 * (w // 4), h - 2 * (h // 4)
    if s == "db":
        return x + 8, y + 20, w - 16, h - 30
    if s == "user":
        return x, y + 48, w, h - 48
    if s == "frame":
        return x + 10, y + 6, w - 20, 24
    pad = {"start": 14, "io": 24, "service": 18, "note": 10}.get(s, 8)
    return x + pad, y + 4, w - 2 * pad, h - 8


def fit_height(n: dict) -> int:
    """Высота, при которой надпись помещается целиком (фигуру не уменьшаем)."""
    _x, _y, w, h = _box(n)
    if n["shape"] == "frame":
        return n["h"]
    need = len(wrap(n["text"], w, FONT)) * LINE
    if need <= h:
        return n["h"]
    extra = (need - h) * (2 if n["shape"] == "if" else 1)
    return min(3000, (n["h"] + extra + 2 * GRID - 1) // (2 * GRID) * (2 * GRID))


def node_scene(n: dict) -> list[dict]:
    x, y, w, h, shape = n["x"], n["y"], n["w"], n["h"], n["shape"]
    f, s = "f:" + n["color"], "s:" + n["color"]
    if shape == "start":
        out = [_rect(x, y, w, h, f, s, min(w, h) // 2)]
    elif shape == "if":
        out = [_poly([[x + w // 2, y], [x + w, y + h // 2], [x + w // 2, y + h], [x, y + h // 2]], f, s)]
    elif shape == "io":
        out = [_poly([[x + 16, y], [x + w, y], [x + w - 16, y + h], [x, y + h]], f, s)]
    elif shape == "db":
        out = [_ellipse(x, y + h - 20, w, 20, f, s), _rect(x, y + 10, w, h - 20, f),
               _line([[x, y + 10], [x, y + h - 10]], s), _line([[x + w, y + 10], [x + w, y + h - 10]], s),
               _ellipse(x, y, w, 20, f, s)]
    elif shape == "service":
        out = [_rect(x, y, w, h, f, s, 4), _line([[x + 10, y], [x + 10, y + h]], s),
               _line([[x + w - 10, y], [x + w - 10, y + h]], s)]
    elif shape == "user":
        c = x + w // 2
        out = [_ellipse(c - 10, y, 20, 20, f, s),
               _poly([[c - 20, y + 46], [c - 14, y + 26], [c + 14, y + 26], [c + 20, y + 46]], f, s)]
    elif shape == "note":
        out = [_poly([[x, y], [x + w - 14, y], [x + w, y + 14], [x + w, y + h], [x, y + h]], f, s),
               _line([[x + w - 14, y], [x + w - 14, y + 14], [x + w, y + 14]], s)]
    elif shape == "frame":
        out = [_rect(x, y, w, h, "", s, 8, 2, True)]
    else:
        out = [_rect(x, y, w, h, f, s, 4)]
    bx, by, bw, bh = _box(n)
    lines = wrap(n["text"], bw, FONT) if n["text"] else []
    room = max(1, bh // LINE)
    if len(lines) > room:
        lines = lines[:room]
        lines[-1] = lines[-1][:-1] + "…"
    if shape == "frame":
        return out + [_t(bx, by + 12, ln, FONT, s, "l", True) for ln in lines[:1]]
    top = by + (0 if shape == "user" else rnd((bh - len(lines) * LINE) / 2))
    return out + [_t(bx + bw // 2, top + i * LINE + LINE // 2, ln, FONT, "ink") for i, ln in enumerate(lines)]


DIR = {"t": (0, -1), "b": (0, 1), "l": (-1, 0), "r": (1, 0)}
STUB, AROUND = 18, 26


def anchor(n: dict, side: str) -> tuple[int, int]:
    x, y, w, h = n["x"], n["y"], n["w"], n["h"]
    if n["shape"] == "user" and side in ("l", "r"):          # у человечка — от плеч, а не от края подписи
        return x + w // 2 + (24 if side == "r" else -24), y + 30
    return {"t": (x + w // 2, y), "b": (x + w // 2, y + h),
            "l": (x, y + h // 2), "r": (x + w, y + h // 2)}[side]


def auto_sides(a: dict, b: dict) -> tuple[str, str]:
    """Какими сторонами соединить фигуры, если пилот не указал сам."""
    apart = b["x"] >= a["x"] + a["w"] or b["x"] + b["w"] <= a["x"]
    right = b["x"] + b["w"] // 2 >= a["x"] + a["w"] // 2
    if b["y"] >= a["y"] + a["h"]:
        if a["shape"] == "if" and apart:
            return ("r" if right else "l"), "t"
        return "b", "t"
    if b["y"] + b["h"] <= a["y"]:
        if not apart:
            return "r", "r"
    return ("r", "l") if right else ("l", "r")


def _hits(x1, y1, x2, y2, n: dict) -> bool:
    return (min(x1, x2) < n["x"] + n["w"] - 1 and max(x1, x2) > n["x"] + 1
            and min(y1, y2) < n["y"] + n["h"] - 1 and max(y1, y2) > n["y"] + 1)


def _tidy(pts: list) -> list:
    out: list = []
    for p in pts:
        if out and out[-1] == p:
            continue
        if len(out) >= 2:
            a, b = out[-2], out[-1]
            if (a[0] == b[0] == p[0] and (b[1] - a[1]) * (p[1] - b[1]) > 0) or (
                    a[1] == b[1] == p[1] and (b[0] - a[0]) * (p[0] - b[0]) > 0):
                out[-1] = p
                continue
        out.append(p)
    return out


def route(a: dict, b: dict, fs: str | None = None, ts: str | None = None, others=()) -> list:
    """Ломаная от фигуры a к фигуре b под прямыми углами, по возможности в обход остальных."""
    auto = auto_sides(a, b)
    fs, ts = fs or auto[0], ts or auto[1]
    s, e = anchor(a, fs), anchor(b, ts)
    stub = STUB
    if DIR[fs][0] == -DIR[ts][0] and DIR[fs][1] == -DIR[ts][1]:      # смотрят друг на друга вплотную — без лишних изломов
        gap = (e[0] - s[0]) * DIR[fs][0] + (e[1] - s[1]) * DIR[fs][1]
        if gap >= 0:
            stub = max(1, min(STUB, gap // 2))
    p = (s[0] + DIR[fs][0] * stub, s[1] + DIR[fs][1] * stub)
    q = (e[0] + DIR[ts][0] * stub, e[1] + DIR[ts][1] * stub)
    mx, my = (p[0] + q[0]) // 2, (p[1] + q[1]) // 2
    left, right = min(a["x"], b["x"]) - AROUND, max(a["x"] + a["w"], b["x"] + b["w"]) + AROUND
    top, low = min(a["y"], b["y"]) - AROUND, max(a["y"] + a["h"], b["y"] + b["h"]) + AROUND
    ways = [[(q[0], p[1])], [(p[0], q[1])], [(mx, p[1]), (mx, q[1])], [(p[0], my), (q[0], my)],
            [(right, p[1]), (right, q[1])], [(left, p[1]), (left, q[1])],
            [(p[0], low), (q[0], low)], [(p[0], top), (q[0], top)]]
    near = [n for n in others if n["x"] < right + AROUND and n["x"] + n["w"] > left - AROUND
            and n["y"] < low + AROUND and n["y"] + n["h"] > top - AROUND]
    best, best_cost = [], None
    for way in ways:
        pts = _tidy([s, p, *way, q, e])
        cost = 40 * len(pts)
        for i in range(len(pts) - 1):
            (x1, y1), (x2, y2) = pts[i], pts[i + 1]
            cost += abs(x2 - x1) + abs(y2 - y1)
            if i and ((x1 == x2 == pts[i - 1][0]) or (y1 == y2 == pts[i - 1][1])):
                cost += 5000                       # стрелка возвращается по самой себе
            cost += 3000 * (_hits(x1, y1, x2, y2, a) + _hits(x1, y1, x2, y2, b))
            for n in near:
                if _hits(x1, y1, x2, y2, n):
                    cost += 600
        if best_cost is None or cost < best_cost:
            best, best_cost = pts, cost
    return [list(pt) for pt in best]


def _arrow(tip, before) -> dict:
    dx, dy = (tip[0] > before[0]) - (tip[0] < before[0]), (tip[1] > before[1]) - (tip[1] < before[1])
    x, y = tip
    return _poly([[x, y], [x - 10 * dx - 5 * dy, y - 10 * dy - 5 * dx], [x - 10 * dx + 5 * dy, y - 10 * dy + 5 * dx]],
                 "line")


def label_at(pts: list) -> tuple[int, int]:
    """Середина самого длинного отрезка — место подписи."""
    size, at = -1, (0, 0)
    for (x1, y1), (x2, y2) in zip(pts, pts[1:]):
        d = abs(x2 - x1) + abs(y2 - y1)
        if d > size:
            size, at = d, ((x1 + x2) // 2, (y1 + y2) // 2)
    return at


def edge_scene(e: dict, by_id: dict, others=()) -> list[dict]:
    pts = route(by_id[e["from"]], by_id[e["to"]], e.get("fs"), e.get("ts"), others)
    out = [_line(pts, "line", 2, bool(e.get("dash")))]
    arrow = e.get("arrow", "end")
    if arrow != "none":
        out.append(_arrow(pts[-1], pts[-2]))
    if arrow == "both":
        out.append(_arrow(pts[0], pts[1]))
    if e["text"]:
        x, y = label_at(pts)
        w = math.ceil(len(e["text"]) * 12 * CHAR) + 8
        out += [_rect(x - w // 2, y - 9, w, 18, "paper"), _t(x, y, e["text"], 12, "ink")]
    return out


#: Фигуры × стрелки. Дальше стрелки перестают обходить посторонние фигуры: иначе большая схема тормозит.
AVOID_LIMIT = 200_000


def obstacles(data: dict, e: dict) -> list[dict]:
    if len(data["nodes"]) * len(data["edges"]) > AVOID_LIMIT:
        return []
    return [n for n in data["nodes"] if n["shape"] != "frame" and n["id"] not in (e["from"], e["to"])]


def flow_scene(data: dict) -> dict:
    """Вся схема: {"x", "y", "w", "h", "items"}; у каждой фигуры "ref" — id узла или стрелки."""
    by_id = {n["id"]: n for n in data["nodes"]}
    items: list[dict] = []

    def add(ref, more):
        for it in more:
            it["ref"] = ref
            items.append(it)

    for n in data["nodes"]:
        if n["shape"] == "frame":
            add(n["id"], node_scene(n))
    for e in data["edges"]:
        add(e["id"], edge_scene(e, by_id, obstacles(data, e)))
    for n in data["nodes"]:
        if n["shape"] != "frame":
            add(n["id"], node_scene(n))
    x1, y1, x2, y2 = bounds(items + data["nodes"])
    return {"x": x1 - 24, "y": y1 - 24, "w": x2 - x1 + 48, "h": y2 - y1 + 48, "items": items}


def bounds(items: list[dict]) -> tuple[int, int, int, int]:
    xs, ys = [], []
    for it in items:
        if "w" in it:
            xs += [it["x"], it["x"] + it["w"]]
            ys += [it["y"], it["y"] + it["h"]]
        elif "pts" in it:
            xs += [p[0] for p in it["pts"]]
            ys += [p[1] for p in it["pts"]]
    if not xs:
        return 0, 0, 400, 200
    return min(xs), min(ys), max(xs), max(ys)


# -- макет сайта -----------------------------------------------------------------------------
DESKTOP, PHONE = 1200, 390


class _Page:
    """Набор фигур одного блока: координаты считаются от верха страницы."""

    def __init__(self, w: int, phone: bool, y: int) -> None:
        self.w, self.phone, self.y = w, phone, y
        self.pad = 20 if phone else 80
        self.items: list[dict] = []
        self.hits: list[dict] = []

    def para(self, text, size, color="w:ink", bold=False, center=False, x=None, w=None) -> None:
        x = self.pad if x is None else x
        w = self.w - 2 * self.pad if w is None else w
        step = rnd(size * 1.4)
        for ln in wrap(text, w, size) if text else []:
            self.items.append(_t(x + w // 2 if center else x, self.y + step // 2, ln, size, color,
                                 "m" if center else "l", bold))
            self.y += step

    def link(self, x, y, w, h, to) -> None:
        if to:
            self.hits.append({"x": x, "y": y, "w": w, "h": h, "to": to})

    def buttons(self, items, center=True) -> None:
        h, size, gap = 44, 15, 12
        room = self.w - 2 * self.pad
        rows: list = [[]]
        used = 0
        for it in items:
            w = room if self.phone else min(room, math.ceil(len(it["text"]) * size * CHAR) + 48)
            if rows[-1] and used + gap + w > room:
                rows.append([])
                used = 0
            rows[-1].append((it, w))
            used += w + (gap if len(rows[-1]) > 1 else 0)
        first = True
        for row in rows:
            if not row:
                continue
            total = sum(w for _i, w in row) + gap * (len(row) - 1)
            x = (self.w - total) // 2 if center else self.pad
            for it, w in row:
                s = wrap(it["text"], w - 16, size)[0]
                self.items.append(_rect(x, self.y, w, h, "w:accent" if first else "w:bg", "w:accent", 8))
                self.items.append(_t(x + w // 2, self.y + h // 2, s, size, "w:on" if first else "w:accent",
                                     "m", True))
                self.link(x, self.y, w, h, it["to"])
                x += w + gap
                first = False
            self.y += h + gap
        if not first:
            self.y -= gap


def _b_header(p: _Page, b: dict) -> None:
    y, h, size = p.y, 72, 15
    p.items.append(_rect(0, y, p.w, h, "w:bg"))
    widths = [math.ceil(len(i["text"]) * size * CHAR) for i in b["items"]]
    room = p.w - 2 * p.pad
    title = wrap(b["title"], room - 60, 20)[0]
    free = room - math.ceil(len(title) * 20 * CHAR) - 40
    p.items.append(_t(p.pad, y + h // 2, title, 20, "w:ink", "l", True))
    if b["items"] and (p.phone or sum(widths) + 28 * (len(widths) - 1) > free):
        for i in range(3):
            p.items.append(_line([[p.w - p.pad - 26, y + 28 + 8 * i], [p.w - p.pad, y + 28 + 8 * i]], "w:ink", 3))
    else:
        x = p.w - p.pad - sum(widths) - 28 * (len(widths) - 1)
        for it, w in zip(b["items"], widths):
            p.items.append(_t(x, y + h // 2, it["text"], size, "w:accent" if it["to"] else "w:muted", "l"))
            p.link(x, y + 20, w, 32, it["to"])
            x += w + 28
    p.items.append(_line([[0, y + h], [p.w, y + h]], "w:line", 1))
    p.y = y + h


def _b_menu(p: _Page, b: dict) -> None:
    y, size = p.y, 15
    room = p.w - 2 * p.pad
    rows: list = [[]]
    used = 0
    for it in b["items"]:
        w = min(room, math.ceil(len(it["text"]) * size * CHAR))
        if rows[-1] and (p.phone or used + 28 + w > room):
            rows.append([])
            used = 0
        rows[-1].append((it, w))
        used += w + (28 if len(rows[-1]) > 1 else 0)
    h = 44 * len(rows)
    p.items.append(_rect(0, y, p.w, h, "w:soft"))
    for r, row in enumerate(rows):
        x = p.pad if p.phone else (p.w - sum(w for _i, w in row) - 28 * max(0, len(row) - 1)) // 2
        for it, w in row:
            p.items.append(_t(x, y + 44 * r + 22, wrap(it["text"], room, size)[0], size,
                              "w:accent" if it["to"] else "w:ink", "l"))
            p.link(x, y + 44 * r + 6, w, 32, it["to"])
            x += w + 28
    p.y = y + h


def _b_hero(p: _Page, b: dict) -> None:
    back = _rect(0, p.y, p.w, 0, "w:soft")
    p.items.append(back)
    p.y += 40 if p.phone else 80
    p.para(b["title"], 28 if p.phone else 42, "w:ink", True, True)
    p.y += 12
    p.para(b["text"], 16 if p.phone else 18, "w:muted", False, True)
    if b["items"]:
        p.y += 24
        p.buttons(b["items"])
    p.y += 40 if p.phone else 80
    back["h"] = p.y - back["y"]


def _title(p: _Page, b: dict, center=False) -> None:
    if b["title"]:
        p.para(b["title"], 22 if p.phone else 28, "w:ink", True, center)
        p.y += 10


def _b_text(p: _Page, b: dict) -> None:
    p.y += 32
    _title(p, b)
    p.para(b["text"], 16, "w:ink")
    p.y += 32


def _b_image(p: _Page, b: dict) -> None:
    p.y += 24
    x, y, w, h = p.pad, p.y, p.w - 2 * p.pad, 200 if p.phone else 360
    p.items += [_rect(x, y, w, h, "w:soft", "w:line", 0, 2), _line([[x, y], [x + w, y + h]], "w:line", 1),
                _line([[x + w, y], [x, y + h]], "w:line", 1)]
    if b["title"]:
        s = wrap(b["title"], w - 40, 16)[0]
        lw = math.ceil(len(s) * 16 * CHAR) + 20
        p.items += [_rect(x + (w - lw) // 2, y + h // 2 - 15, lw, 30, "w:bg"),
                    _t(x + w // 2, y + h // 2, s, 16, "w:muted")]
    p.y = y + h
    if b["text"]:
        p.y += 10
        p.para(b["text"], 14, "w:muted", False, True)
    p.y += 24


def _b_cards(p: _Page, b: dict) -> None:
    p.y += 32
    _title(p, b, True)
    p.para(b["text"], 16, "w:muted", False, True)
    if b["text"]:
        p.y += 10
    cols = 1 if p.phone else max(1, min(3, len(b["items"])))
    gap = 20
    w = (p.w - 2 * p.pad - gap * (cols - 1)) // cols
    for at in range(0, len(b["items"]), cols):
        top, low, backs = p.y, p.y, []
        for c, it in enumerate(b["items"][at:at + cols]):
            x = p.pad + c * (w + gap)
            back = _rect(x, top, w, 0, "w:bg", "w:line", 10, 1)
            backs.append((back, it["to"]))
            p.items.append(back)
            p.y = top + 18
            p.para(it["text"], 17, "w:accent" if it["to"] else "w:ink", True, False, x + 18, w - 36)
            if it["note"]:
                p.y += 6
                p.para(it["note"], 14, "w:muted", False, False, x + 18, w - 36)
            low = max(low, p.y + 18)
        for back, to in backs:
            back["h"] = low - top
            p.link(back["x"], top, w, low - top, to)
        p.y = low + gap
    if b["items"]:
        p.y -= gap
    p.y += 32


def _b_form(p: _Page, b: dict) -> None:
    p.y += 32
    _title(p, b, True)
    w = min(520, p.w - 2 * p.pad)
    x = (p.w - w) // 2
    for it in b["items"]:
        p.para(it["text"], 14, "w:muted", False, False, x, w)
        p.items.append(_rect(x, p.y + 4, w, 42, "w:bg", "w:line", 6, 1))
        if it["note"]:
            p.items.append(_t(x + 12, p.y + 25, wrap(it["note"], w - 24, 14)[0], 14, "w:line", "l"))
        p.y += 60
    if b["text"]:
        p.items += [_rect(x, p.y, w, 44, "w:accent", "w:accent", 8),
                    _t(x + w // 2, p.y + 22, wrap(b["text"], w - 16, 15)[0], 15, "w:on", "m", True)]
        p.y += 44
    p.y += 32


def _b_buttons(p: _Page, b: dict) -> None:
    p.y += 24
    _title(p, b, True)
    p.buttons(b["items"])
    p.y += 24


def _b_footer(p: _Page, b: dict) -> None:
    back = _rect(0, p.y, p.w, 0, "w:soft")
    p.items.append(back)
    p.items.append(_line([[0, p.y], [p.w, p.y]], "w:line", 1))
    p.y += 24
    if b["title"]:
        p.para(b["title"], 16, "w:ink", True)
    for it in b["items"]:
        top = p.y
        p.para(it["text"], 14, "w:accent" if it["to"] else "w:muted")
        p.link(p.pad, top, p.w - 2 * p.pad, p.y - top, it["to"])
    if b["text"]:
        p.y += 6
        p.para(b["text"], 13, "w:muted")
    p.y += 24
    back["h"] = p.y - back["y"]


_DRAW = {"header": _b_header, "menu": _b_menu, "hero": _b_hero, "text": _b_text, "image": _b_image,
         "cards": _b_cards, "form": _b_form, "buttons": _b_buttons, "footer": _b_footer}


def page_scene(data: dict, page: dict, phone: bool = False) -> dict:
    """Страница макета: фигуры, места блоков ("blocks") и ссылки на другие страницы ("hits")."""
    w = PHONE if phone else DESKTOP
    items: list[dict] = [_rect(0, 0, w, 0, "w:bg")]
    y, places, hits = 0, [], []
    for b in page["blocks"]:
        p = _Page(w, phone, y)
        _DRAW[b["type"]](p, b)
        h = max(24, p.y - y)
        for it in p.items:
            it["ref"] = b["id"]
        items += p.items
        hits += p.hits
        places.append({"id": b["id"], "y": y, "h": h})
        y += h
    h = max(y, 700 if phone else 600)
    items[0]["h"] = h
    return {"x": 0, "y": 0, "w": w, "h": h, "items": items, "blocks": places, "hits": hits}


# -- картинки: PNG и SVG -----------------------------------------------------------------------
def palette(data: dict) -> dict:
    return {**LIGHT, "w:accent": LIGHT["s:" + data.get("accent", "blue")]}


def sheets(data: dict) -> list[dict]:
    """Листы для картинки: у схемы один, у макета — по одному на страницу (компьютер и телефон рядом).
    Лист: {"w", "h", "parts": [(сцена, x, y)], "title"}."""
    if data["kind"] == "flow":
        sc = flow_scene(data)
        return [{"w": sc["w"], "h": sc["h"], "parts": [(sc, 0, 0)], "title": ""}]
    out = []
    for page in data["pages"]:
        big, small = page_scene(data, page), page_scene(data, page, True)
        out.append({"w": DESKTOP + PHONE + 90, "h": max(big["h"], small["h"]) + 90,
                    "parts": [(big, 30, 60), (small, DESKTOP + 60, 60)], "title": page["name"]})
    return out


def overview(data: dict) -> dict:
    """Один лист со всеми страницами — картинка макета в тексте документа."""
    all_ = sheets(data)
    if len(all_) == 1:
        return all_[0]
    cols = math.ceil(math.sqrt(len(all_)))
    parts, y, width = [], 0, cols * all_[0]["w"]
    titles = []
    for at in range(0, len(all_), cols):
        row = all_[at:at + cols]
        for c, sh in enumerate(row):
            x = c * sh["w"]
            parts += [(sc, px + x, py + y) for sc, px, py in sh["parts"]]
            titles.append((x + 30, y + 32, sh["title"]))
        y += max(sh["h"] for sh in row)
    return {"w": width, "h": y, "parts": parts, "title": "", "titles": titles}


def _titles(sheet: dict) -> list:
    return sheet.get("titles") or ([(30, 32, sheet["title"])] if sheet["title"] else [])


FONT_NAME = "RobotoMono-VariableFont_wght.ttf"


def font_path() -> Path | None:
    here = Path(__file__).resolve().parent
    for p in (here / "assets" / "fonts" / "roboto_mono" / FONT_NAME, here / "fonts" / FONT_NAME):
        if p.is_file():
            return p
    return None


@lru_cache(maxsize=64)
def _font(size: int, bold: bool):
    from PIL import ImageFont
    path = font_path()
    if path is None:
        return ImageFont.load_default(size)
    f = ImageFont.truetype(str(path), size)
    try:
        f.set_variation_by_axes([700 if bold else 400])
    except (OSError, AttributeError):
        pass
    return f


def _dashes(pts, on: float, off: float):
    for (x1, y1), (x2, y2) in zip(pts, pts[1:]):
        d = math.hypot(x2 - x1, y2 - y1)
        k = 0.0
        while k < d:
            m = min(d, k + on)
            yield (x1 + (x2 - x1) * k / d, y1 + (y2 - y1) * k / d), (x1 + (x2 - x1) * m / d, y1 + (y2 - y1) * m / d)
            k += on + off


MAX_PIXELS = 24_000_000


def to_png(data: dict, sheet: dict | None = None, scale: float = 2.0) -> tuple[bytes, int, int]:
    """PNG на белом; → (байты, логическая ширина, логическая высота)."""
    from PIL import Image, ImageDraw
    sheet = sheet or overview(data)
    colors = palette(data)
    # рисуем вдвое крупнее и уменьшаем: у Pillow нет сглаживания линий
    k = min(scale * 2, math.sqrt(MAX_PIXELS / max(1, sheet["w"] * sheet["h"])))
    size = max(1, rnd(sheet["w"] * k)), max(1, rnd(sheet["h"] * k))
    img = Image.new("RGB", size, colors["paper"])
    d = ImageDraw.Draw(img)

    def text(x, y, s, fs, color, a="l", bold=False):
        px = rnd(fs * k)
        if px >= 3:
            d.text((x * k, y * k), s, font=_font(px, bold), fill=color, anchor=a + "m")

    for sc, ox, oy in sheet["parts"]:
        ox, oy = ox - sc["x"], oy - sc["y"]
        for it in sc["items"]:
            kind = it["k"]
            fill, stroke = colors.get(it.get("fill", "")), colors.get(it.get("stroke", ""))
            sw = max(1, rnd(it.get("sw", 1) * k))
            if kind == "text":
                text(it["x"] + ox, it["y"] + oy, it["s"], it["size"], colors[it["color"]], it["a"], it["b"])
            elif kind in ("rect", "ellipse"):
                box = [(it["x"] + ox) * k, (it["y"] + oy) * k, (it["x"] + it["w"] + ox) * k, (it["y"] + it["h"] + oy) * k]
                if box[2] <= box[0] or box[3] <= box[1]:
                    continue
                if kind == "ellipse":
                    d.ellipse(box, fill, stroke, sw if stroke else 0)
                elif it["dash"]:
                    x1, y1, x2, y2 = box
                    for a, b in _dashes([(x1, y1), (x2, y1), (x2, y2), (x1, y2), (x1, y1)], 8 * k, 6 * k):
                        d.line([a, b], stroke, sw)
                else:
                    d.rounded_rectangle(box, it["r"] * k, fill, stroke, sw if stroke else 0)
            else:
                pts = [((x + ox) * k, (y + oy) * k) for x, y in it["pts"]]
                if kind == "poly":
                    d.polygon(pts, fill)
                    if stroke:
                        d.line([*pts, pts[0], pts[1]], stroke, sw, joint="curve")
                elif it["dash"]:
                    for a, b in _dashes(pts, 8 * k, 6 * k):
                        d.line([a, b], stroke, sw)
                else:
                    d.line(pts, stroke, sw, joint="curve")
    for x, y, s in _titles(sheet):
        text(x, y, s, 24, colors["ink"], "l", True)
    if size[0] > 1 and size[1] > 1:
        img = img.resize((max(1, size[0] // 2), max(1, size[1] // 2)), Image.Resampling.LANCZOS)
    buf = io.BytesIO()
    img.save(buf, "PNG", optimize=False)
    return buf.getvalue(), sheet["w"], sheet["h"]


def to_svg(data: dict, sheet: dict | None = None) -> str:
    """SVG собираем сами из проверенных данных; надписи экранированы, ссылок и скриптов нет."""
    sheet = sheet or overview(data)
    colors = palette(data)
    out = [f'<svg xmlns="http://www.w3.org/2000/svg" width="{sheet["w"]}" height="{sheet["h"]}" '
           f'viewBox="0 0 {sheet["w"]} {sheet["h"]}" font-family="\'Roboto Mono\',Consolas,monospace">',
           f'<rect width="100%" height="100%" fill="{colors["paper"]}"/>']

    def paint(it):
        s = f' fill="{colors.get(it.get("fill", ""), "none")}"'
        if it.get("stroke"):
            s += f' stroke="{colors[it["stroke"]]}" stroke-width="{it["sw"]}" stroke-linejoin="round"'
        return s + (' stroke-dasharray="8 6"' if it.get("dash") else "")

    def text(x, y, s, size, color, a, bold):
        ta = {"m": "middle", "l": "start"}[a]
        w = ' font-weight="700"' if bold else ""
        return (f'<text x="{x}" y="{rnd(y + size * 0.35)}" font-size="{size}" fill="{color}" text-anchor="{ta}"{w} '
                f'xml:space="preserve">{html.escape(s)}</text>')

    for sc, ox, oy in sheet["parts"]:
        out.append(f'<g transform="translate({ox - sc["x"]} {oy - sc["y"]})">')
        for it in sc["items"]:
            k = it["k"]
            if k == "text":
                out.append(text(it["x"], it["y"], it["s"], it["size"], colors[it["color"]], it["a"], it["b"]))
            elif k == "rect":
                out.append(f'<rect x="{it["x"]}" y="{it["y"]}" width="{it["w"]}" height="{it["h"]}" rx="{it["r"]}"{paint(it)}/>')
            elif k == "ellipse":
                rx, ry = it["w"] / 2, it["h"] / 2
                out.append(f'<ellipse cx="{it["x"] + rx:g}" cy="{it["y"] + ry:g}" rx="{rx:g}" ry="{ry:g}"{paint(it)}/>')
            else:
                pts = " ".join(f"{x},{y}" for x, y in it["pts"])
                out.append(f'<{"polygon" if k == "poly" else "polyline"} points="{pts}"{paint(it)}/>')
        out.append("</g>")
    for x, y, s in _titles(sheet):
        out.append(text(x, y, s, 24, colors["ink"], "l", True))
    out.append("</svg>")
    return "\n".join(out)


# -- заготовка сайта: настоящие HTML-страницы -------------------------------------------------------
_CSS = """:root{--accent:%s;--ink:#1d2330;--muted:#5b6675;--line:#cbd3de;--soft:#f3f5f9}
*{box-sizing:border-box}body{margin:0;font:16px/1.5 system-ui,'Segoe UI',sans-serif;color:var(--ink)}
a{color:var(--accent);text-decoration:none}.wrap{max-width:1040px;margin:0 auto;padding:0 20px}
header .wrap{display:flex;flex-wrap:wrap;gap:8px 28px;align-items:center;min-height:72px}header{border-bottom:1px solid var(--line)}
header strong{font-size:20px;margin-right:auto}nav{display:flex;flex-wrap:wrap;gap:8px 28px}
.menu{background:var(--soft);padding:10px 0}.menu nav{justify-content:center}
.hero{background:var(--soft);text-align:center;padding:80px 0}.hero h1{font-size:42px;line-height:1.2;margin:0 0 12px}
.hero p{font-size:18px;color:var(--muted);margin:0 0 24px}section{padding:32px 0}
.btns{display:flex;flex-wrap:wrap;gap:12px;justify-content:center}
.btn{display:inline-block;padding:10px 24px;border:2px solid var(--accent);border-radius:8px;font-weight:700;background:#fff;color:var(--accent);font-size:15px}
.btn:first-child,button.btn{background:var(--accent);color:#fff}
.photo{height:360px;border:2px solid var(--line);background:var(--soft);display:grid;place-items:center;color:var(--muted)}
.cards{display:grid;grid-template-columns:repeat(auto-fit,minmax(260px,1fr));gap:20px}
.card{border:1px solid var(--line);border-radius:10px;padding:18px;color:inherit}.card b{font-size:17px}.card p{margin:6px 0 0;color:var(--muted)}
form{max-width:520px;margin:0 auto;display:grid;gap:14px}label{display:grid;gap:4px;color:var(--muted);font-size:14px}
input{font:inherit;padding:10px 12px;border:1px solid var(--line);border-radius:6px}.center{text-align:center}
footer{background:var(--soft);border-top:1px solid var(--line);padding:24px 0;color:var(--muted);font-size:14px}footer nav{flex-direction:column;gap:4px}
@media(max-width:640px){.hero{padding:40px 0}.hero h1{font-size:28px}.photo{height:200px}.btns{flex-direction:column}.btn{text-align:center}}
"""


def site_zip(data: dict) -> bytes:
    """Макет → архив с HTML-страницами и общим style.css: с этого можно начать настоящий сайт."""
    esc = html.escape
    names = {p["id"]: "index.html" if i == 0 else f"page-{i + 1}.html" for i, p in enumerate(data["pages"])}

    def br(s):
        return esc(s).replace("\n", "<br>")

    def a(it, cls=""):
        href = names.get(it["to"], "#")
        return f'<a{cls} href="{href}">{esc(it["text"])}</a>'

    def nav(b):
        return "<nav>" + "".join(a(i) for i in b["items"]) + "</nav>"

    def block(b):
        t, items = b["type"], b["items"]
        head = f'<h2>{esc(b["title"])}</h2>' if b["title"] else ""
        if t == "header":
            return f'<header><div class="wrap"><strong>{esc(b["title"])}</strong>{nav(b)}</div></header>'
        if t == "menu":
            return f'<div class="menu"><div class="wrap">{nav(b)}</div></div>'
        btns = '<div class="btns">' + "".join(a(i, ' class="btn"') for i in items) + "</div>"
        if t == "hero":
            return (f'<div class="hero"><div class="wrap"><h1>{esc(b["title"])}</h1><p>{br(b["text"])}</p>'
                    f'{btns if items else ""}</div></div>')
        if t == "footer":
            return (f'<footer><div class="wrap"><b>{esc(b["title"])}</b>{nav(b)}<p>{br(b["text"])}</p></div></footer>')
        if t == "image":
            body = f'<div class="photo">{esc(b["title"])}</div><p class="center">{br(b["text"])}</p>'
        elif t == "cards":
            cards = "".join(
                (f'<a class="card" href="{names[i["to"]]}">' if i["to"] else '<div class="card">')
                + f'<b>{esc(i["text"])}</b><p>{br(i["note"])}</p>' + ("</a>" if i["to"] else "</div>") for i in items)
            body = f'<div class="center">{head}<p>{br(b["text"])}</p></div><div class="cards">{cards}</div>'
        elif t == "form":
            fields = "".join(f'<label>{esc(i["text"])}<input placeholder="{esc(i["note"])}"></label>' for i in items)
            send = f'<button class="btn" type="button">{esc(b["text"])}</button>' if b["text"] else ""
            body = f'<div class="center">{head}</div><form>{fields}{send}</form>'
        elif t == "buttons":
            body = f'<div class="center">{head}</div>{btns}'
        else:
            body = f'{head}<p>{br(b["text"])}</p>'
        return f'<section><div class="wrap">{body}</div></section>'

    buf = io.BytesIO()
    with zipfile.ZipFile(buf, "w", zipfile.ZIP_DEFLATED) as z:
        z.writestr("style.css", _CSS % palette(data)["w:accent"])
        for p in data["pages"]:
            z.writestr(names[p["id"]],
                       '<!doctype html>\n<html>\n<head>\n<meta charset="utf-8">\n'
                       '<meta name="viewport" content="width=device-width,initial-scale=1">\n'
                       f'<title>{esc(p["name"])}</title>\n<link rel="stylesheet" href="style.css">\n</head>\n<body>\n'
                       + "\n".join(block(b) for b in p["blocks"]) + "\n</body>\n</html>\n")
    return buf.getvalue()


# -- схема из списка шагов ---------------------------------------------------------------------------
_ENDS = {"начало", "конец", "старт", "финиш", "стоп", "start", "end", "stop", "begin", "finish", "початок", "кінець",
         "anfang", "ende", "inicio", "fin", "début", "debut", "inizio", "fine"}
_BRANCH = re.compile(r"^([^:]{1,40}):\s*(.*)$")


def _steps(text: str) -> list[dict]:
    """Разбор списка: шаги и ветки под условиями."""
    main: list[dict] = []

    def split(s):
        name, sep, to = s.partition("->")
        return name.strip()[:MAX_TEXT], to.strip()[:MAX_TEXT] if sep else ""

    for raw in text.replace("\t", "    ").split("\n"):
        line = raw.strip()
        if not line:
            continue
        if raw[0] == " " and main and main[-1]["text"].endswith("?"):
            ways = main[-1]["ways"]
            m = _BRANCH.match(line)
            if m or not ways:
                ways.append({"label": m.group(1).strip() if m else "", "steps": [], "to": ""})
                line = m.group(2) if m else line
            name, to = split(line)
            if name:
                ways[-1]["steps"].append(name)
            ways[-1]["to"] = to
            continue
        name, to = split(line)
        if name:
            main.append({"text": name, "to": to, "ways": []})
    return main


def from_text(text: str) -> dict:
    """Строка — шаг, строка со знаком вопроса — условие. Под условием с отступом — ветки «да: …»,
    «нет: … -> Название шага». Ветка без «->» вливается в следующий шаг."""
    nodes: list[dict] = []
    edges: list[dict] = []
    jumps: list[tuple] = []                       # (id, подпись, куда по названию)
    ends: list[tuple] = []                        # (id, подпись): концы, ждущие следующий шаг
    y = 0

    def link(a, b, label):
        if a != b:
            edges.append({"id": f"e{len(edges) + 1}", "from": a, "to": b, "text": label})

    def make(name, cx, top):
        if len(nodes) >= MAX_NODES:
            raise SchemeError(f"nodes: more than {MAX_NODES}")
        shape = "if" if name.endswith("?") else "start" if name.lower().strip(" .!") in _ENDS else "step"
        w, h = SIZES[shape]
        n = {"id": f"n{len(nodes) + 1}", "shape": shape, "x": cx - w // 2, "y": top, "w": w, "h": h,
             "text": name, "color": DEFAULT_COLOR[shape]}
        n["h"] = fit_height(n)
        nodes.append(n)
        return n

    def finish(at, to):
        if to:
            jumps.append((*at, to))
        else:
            ends.append(at)

    for step in _steps(text):
        n = make(step["text"], 0, y)
        for a, label in ends:
            link(a, n["id"], label)
        ends.clear()
        y = below = n["y"] + n["h"] + 50
        if not step["ways"]:
            finish((n["id"], ""), step["to"])
        for i, way in enumerate(step["ways"]):
            # первая ветка — под условием, вторая — справа, третья — слева и так далее
            cx = (i + 1) // 2 * 240 * (1 if i % 2 else -1)
            at, top = (n["id"], way["label"]), below
            for name in way["steps"]:
                m = make(name, cx, top)
                link(at[0], m["id"], at[1])
                at, top = (m["id"], ""), m["y"] + m["h"] + 50
            y = max(y, top)
            finish(at, way["to"])
    by_name: dict = {}
    for n in nodes:
        by_name.setdefault(n["text"].casefold(), n["id"])
    for a, label, to in jumps:
        if to.casefold() not in by_name:
            n = make(to, 0, y)
            y = n["y"] + n["h"] + 50
            by_name[to.casefold()] = n["id"]
        link(a, by_name[to.casefold()], label)
    return clean({"v": VERSION, "kind": "flow", "nodes": nodes, "edges": edges})


def empty(kind: str, page: str = "") -> dict:
    if kind == "flow":
        return {"v": VERSION, "kind": "flow", "nodes": [], "edges": []}
    return {"v": VERSION, "kind": "site", "accent": "blue", "pages": [{"id": "p1", "name": page, "blocks": []}]}


def new_id(prefix: str, used) -> str:
    i = 1
    while f"{prefix}{i}" in used:
        i += 1
    return f"{prefix}{i}"
