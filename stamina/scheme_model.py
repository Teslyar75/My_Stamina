"""Правки блок-схемы и макета — без Tk: выделение, история, выравнивание, вставка.

Экран (scheme_editor.py) только рисует и передаёт сюда действия. Те же правила у веба —
frontend/src/docs/scheme/model.ts.
"""
from __future__ import annotations

import copy
import json

from stamina import scheme_core as core

HISTORY = 100
G = core.GRID


def snap(v: float) -> int:
    return core.rnd(v / G) * G


class History:
    """Отмена и повтор снимками: схема мала, снимок проще и надёжнее обратных операций."""

    def __init__(self) -> None:
        self._undo: list[str] = []
        self._redo: list[str] = []

    def remember(self, data: dict) -> None:
        shot = json.dumps(data, ensure_ascii=False)
        if self._undo and self._undo[-1] == shot:
            return
        self._undo.append(shot)
        del self._undo[:-HISTORY]
        self._redo.clear()

    def swap(self, data: dict, back: bool) -> dict | None:
        src, dst = (self._undo, self._redo) if back else (self._redo, self._undo)
        now = json.dumps(data, ensure_ascii=False)
        while src:
            shot = src.pop()
            if shot != now:                       # правка могла ничего не изменить
                dst.append(now)
                return json.loads(shot)
        return None


class FlowModel:
    def __init__(self, data: dict) -> None:
        self.data = copy.deepcopy(data)
        self.sel: set[str] = set()                # выделенные фигуры
        self.edge: str | None = None              # выделенная стрелка
        self.history = History()

    # -- доступ ------------------------------------------------------------------
    @property
    def nodes(self) -> list[dict]:
        return self.data["nodes"]

    @property
    def edges(self) -> list[dict]:
        return self.data["edges"]

    def node(self, nid) -> dict | None:
        return next((n for n in self.nodes if n["id"] == nid), None)

    def get_edge(self, eid) -> dict | None:
        return next((e for e in self.edges if e["id"] == eid), None)

    def _ids(self) -> set[str]:
        return {n["id"] for n in self.nodes} | {e["id"] for e in self.edges}

    def selected(self) -> list[dict]:
        return [n for n in self.nodes if n["id"] in self.sel]

    def remember(self) -> None:
        self.history.remember(self.data)

    def undo(self, back: bool = True) -> bool:
        data = self.history.swap(self.data, back)
        if data is None:
            return False
        self.data = data
        self.sel &= {n["id"] for n in self.nodes}
        if self.get_edge(self.edge) is None:
            self.edge = None
        return True

    # -- выделение -----------------------------------------------------------------
    def pick(self, nid: str | None, more: bool = False) -> None:
        self.edge = None
        if nid is None:
            self.sel = set()
        elif more:
            self.sel ^= {nid}
        elif nid not in self.sel:
            self.sel = {nid}

    def pick_edge(self, eid: str) -> None:
        self.sel, self.edge = set(), eid

    def pick_box(self, x1, y1, x2, y2) -> None:
        self.edge = None
        self.sel = {n["id"] for n in self.nodes
                    if n["x"] >= x1 and n["y"] >= y1 and n["x"] + n["w"] <= x2 and n["y"] + n["h"] <= y2}

    def pick_all(self) -> None:
        self.edge, self.sel = None, {n["id"] for n in self.nodes}

    def cycle(self, step: int) -> bool:
        """Tab: следующая фигура, за последней — стрелки. False — дошли до края."""
        order = [("n", n["id"]) for n in self.nodes] + [("e", e["id"]) for e in self.edges]
        now = ("e", self.edge) if self.edge else next((("n", n["id"]) for n in self.nodes if n["id"] in self.sel), None)
        i = order.index(now) + step if now in order else (0 if step > 0 else len(order) - 1)
        if not 0 <= i < len(order):
            self.pick(None)
            return False
        kind, key = order[i]
        if kind == "n":
            self.edge, self.sel = None, {key}
        else:
            self.pick_edge(key)
        return True

    # -- фигуры ----------------------------------------------------------------------
    def _free(self, x: int, y: int, w: int, h: int) -> tuple[int, int]:
        """Ближайшее место правее, где новая фигура никого не накроет."""
        for _ in range(200):
            hit = next((n for n in self.nodes if n["shape"] != "frame" and x < n["x"] + n["w"] + G
                        and x + w + G > n["x"] and y < n["y"] + n["h"] + G and y + h + G > n["y"]), None)
            if hit is None:
                break
            x = hit["x"] + hit["w"] + 4 * G
        return x, y

    def add(self, shape: str, cx: float, cy: float, text: str = "", free: bool = False) -> str | None:
        if len(self.nodes) >= core.MAX_NODES:
            return None
        self.remember()
        w, h = core.SIZES[shape]
        x, y = snap(cx - w / 2), snap(cy - h / 2)
        if free:
            x, y = self._free(x, y, w, h)
        nid = core.new_id("n", self._ids())
        n = {"id": nid, "shape": shape, "x": x, "y": y, "w": w, "h": h, "text": text, "color": core.DEFAULT_COLOR[shape]}
        n["h"] = core.fit_height(n)
        self.nodes.append(n)
        self.sel, self.edge = {nid}, None
        return nid

    def grow(self, shape: str = "step") -> str | None:
        """Новая фигура под выделенной и стрелка к ней — быстрый набор без мыши."""
        src = self.selected()
        if len(src) != 1 or src[0]["shape"] == "frame":
            return None
        s = src[0]
        _w, h = core.SIZES[shape]
        nid = self.add(shape, s["x"] + s["w"] // 2, s["y"] + s["h"] + 5 * G + h / 2, free=True)
        if nid:
            self._link(s["id"], nid)
        return nid

    def set_text(self, nid: str, text: str) -> None:
        n = self.node(nid)
        text = text.strip()[:core.MAX_TEXT]
        if n is None or n["text"] == text:
            return
        self.remember()
        n["text"] = text
        n["h"] = core.fit_height(n)

    def set_color(self, color: str) -> None:
        if self.sel:
            self.remember()
            for n in self.selected():
                n["color"] = color

    def set_shape(self, shape: str) -> None:
        """Сменить фигуру, оставив центр, надпись и стрелки."""
        if self.sel:
            self.remember()
            for n in self.selected():
                cx, cy = n["x"] + n["w"] / 2, n["y"] + n["h"] / 2
                n["w"], n["h"] = core.SIZES[shape]
                n["shape"], n["color"] = shape, core.DEFAULT_COLOR[shape]
                n["h"] = core.fit_height(n)
                n["x"], n["y"] = snap(cx - n["w"] / 2), snap(cy - n["h"] / 2)

    def carried(self) -> set[str]:
        """Что двигается вместе с выделением: рамка забирает фигуры внутри себя."""
        ids = set(self.sel)
        for f in self.selected():
            if f["shape"] == "frame":
                ids |= {n["id"] for n in self.nodes if n["x"] >= f["x"] and n["y"] >= f["y"]
                        and n["x"] + n["w"] <= f["x"] + f["w"] and n["y"] + n["h"] <= f["y"] + f["h"]}
        return ids

    def nudge(self, dx: int, dy: int) -> None:
        if self.sel:
            self.remember()
            ids = self.carried()
            for n in self.nodes:
                if n["id"] in ids:
                    n["x"] += dx
                    n["y"] += dy

    def resize(self, nid: str, w: float, h: float) -> None:
        """Во время перетаскивания уголка — без записи в историю."""
        n = self.node(nid)
        n["w"], n["h"] = max(40, min(3000, snap(w))), max(30, min(3000, snap(h)))

    def delete(self) -> None:
        if self.edge:
            self.remember()
            self.data["edges"] = [e for e in self.edges if e["id"] != self.edge]
            self.edge = None
        elif self.sel:
            self.remember()
            self.data["nodes"] = [n for n in self.nodes if n["id"] not in self.sel]
            self.data["edges"] = [e for e in self.edges if e["from"] not in self.sel and e["to"] not in self.sel]
            self.sel = set()

    def copy(self) -> dict:
        ids = self.carried()
        return {"v": 1, "kind": "flow", "nodes": [dict(n) for n in self.nodes if n["id"] in ids],
                "edges": [dict(e) for e in self.edges if e["from"] in ids and e["to"] in ids]}

    def paste(self, part: dict, dx: int = 2 * G, dy: int = 2 * G) -> bool:
        if not part["nodes"] or len(self.nodes) + len(part["nodes"]) > core.MAX_NODES \
                or len(self.edges) + len(part["edges"]) > core.MAX_EDGES:
            return False
        self.remember()
        used, names = self._ids(), {}
        for n in part["nodes"]:
            nid = names[n["id"]] = core.new_id("n", used)
            used.add(nid)
            self.nodes.append({**n, "id": nid, "x": n["x"] + dx, "y": n["y"] + dy})
        for e in part["edges"]:
            eid = core.new_id("e", used)
            used.add(eid)
            self.edges.append({**e, "id": eid, "from": names[e["from"]], "to": names[e["to"]]})
        self.sel, self.edge = set(names.values()), None
        return True

    def duplicate(self) -> bool:
        return self.paste(self.copy())

    # -- выравнивание -------------------------------------------------------------------
    def align(self, how: str) -> None:
        """left/center/right — по вертикальной линии, top/middle/bottom — по горизонтальной."""
        ns = self.selected()
        if len(ns) < 2:
            return
        self.remember()
        x1, x2 = min(n["x"] for n in ns), max(n["x"] + n["w"] for n in ns)
        y1, y2 = min(n["y"] for n in ns), max(n["y"] + n["h"] for n in ns)
        for n in ns:
            if how == "left":
                n["x"] = x1
            elif how == "right":
                n["x"] = x2 - n["w"]
            elif how == "center":
                n["x"] = core.rnd((x1 + x2 - n["w"]) / 2)
            elif how == "top":
                n["y"] = y1
            elif how == "bottom":
                n["y"] = y2 - n["h"]
            else:
                n["y"] = core.rnd((y1 + y2 - n["h"]) / 2)

    def spread(self, axis: str) -> None:
        """Одинаковые промежутки между фигурами; крайние остаются на месте."""
        size = "w" if axis == "x" else "h"
        ns = sorted(self.selected(), key=lambda n: (n[axis], n["id"]))
        if len(ns) < 3:
            return
        self.remember()
        span = ns[-1][axis] + ns[-1][size] - ns[0][axis]
        gap = (span - sum(n[size] for n in ns)) / (len(ns) - 1)
        at = ns[0][axis]
        for n in ns:
            n[axis] = core.rnd(at)
            at += n[size] + gap

    # -- стрелки ---------------------------------------------------------------------------
    def _link(self, a: str, b: str) -> str | None:
        if a == b or len(self.edges) >= core.MAX_EDGES or any(e["from"] == a and e["to"] == b for e in self.edges):
            return None
        eid = core.new_id("e", self._ids())
        self.edges.append({"id": eid, "from": a, "to": b, "text": ""})
        return eid

    def connect(self, a: str, b: str) -> str | None:
        self.remember()
        eid = self._link(a, b)
        if eid:
            self.pick_edge(eid)
        return eid

    def edit_edge(self, **changes) -> None:
        """Подпись и вид стрелки; значение None убирает поле."""
        e = self.get_edge(self.edge)
        if e is None:
            return
        self.remember()
        for key, value in changes.items():
            if value is None:
                e.pop(key, None)
            else:
                e[key] = value

    def reverse(self) -> None:
        e = self.get_edge(self.edge)
        if e is None or any(o["from"] == e["to"] and o["to"] == e["from"] for o in self.edges):
            return
        self.remember()
        e["from"], e["to"] = e["to"], e["from"]
        fs, ts = e.pop("fs", None), e.pop("ts", None)
        if ts:
            e["fs"] = ts
        if fs:
            e["ts"] = fs


class SiteModel:
    def __init__(self, data: dict) -> None:
        self.data = copy.deepcopy(data)
        self.page = self.data["pages"][0]["id"]
        self.block: str | None = None
        self.history = History()

    def remember(self) -> None:
        self.history.remember(self.data)

    def undo(self, back: bool = True) -> bool:
        data = self.history.swap(self.data, back)
        if data is None:
            return False
        self.data = data
        if not any(p["id"] == self.page for p in self.pages):
            self.page = self.pages[0]["id"]
        if self.current is None:
            self.block = None
        return True

    @property
    def pages(self) -> list[dict]:
        return self.data["pages"]

    @property
    def here(self) -> dict:
        return next(p for p in self.pages if p["id"] == self.page)

    @property
    def current(self) -> dict | None:
        return next((b for b in self.here["blocks"] if b["id"] == self.block), None)

    def open_page(self, pid: str) -> None:
        if any(p["id"] == pid for p in self.pages):
            self.page, self.block = pid, None

    def add_page(self, name: str, like: bool = False) -> bool:
        """Новая страница; like — копия текущей. Шапка и подвал сайта на новой странице сразу есть."""
        if len(self.pages) >= core.MAX_PAGES:
            return False
        self.remember()
        pid = core.new_id("p", {p["id"] for p in self.pages})
        keep = [b for b in self.here["blocks"] if like or b["type"] in ("header", "menu", "footer")]
        at = self.pages.index(self.here) + 1
        self.pages.insert(at, {"id": pid, "name": name, "blocks": copy.deepcopy(keep)})
        self.open_page(pid)
        return True

    def rename_page(self, name: str) -> None:
        if name.strip() and name.strip() != self.here["name"]:
            self.remember()
            self.here["name"] = name.strip()[:core.MAX_LABEL]

    def delete_page(self) -> bool:
        """Последнюю страницу не удаляем; ссылки на удалённую — гасим."""
        if len(self.pages) < 2:
            return False
        self.remember()
        gone = self.page
        self.data["pages"] = [p for p in self.pages if p["id"] != gone]
        for p in self.pages:
            for b in p["blocks"]:
                for it in b["items"]:
                    if it["to"] == gone:
                        it["to"] = ""
        self.page, self.block = self.pages[0]["id"], None
        return True

    def add_block(self, block: dict) -> bool:
        """Новый блок — под выделенным, иначе в конец, но перед подвалом."""
        blocks = self.here["blocks"]
        if len(blocks) >= core.MAX_BLOCKS:
            return False
        self.remember()
        block = {**copy.deepcopy(block), "id": core.new_id("b", {b["id"] for b in blocks})}
        if self.current is not None:
            at = blocks.index(self.current) + 1
        else:
            at = len(blocks) - (1 if blocks and blocks[-1]["type"] == "footer" and block["type"] != "footer" else 0)
        blocks.insert(at, block)
        self.block = block["id"]
        return True

    def duplicate(self) -> bool:
        return self.current is not None and self.add_block(self.current)

    def delete_block(self) -> None:
        if self.current is not None:
            self.remember()
            blocks = self.here["blocks"]
            i = blocks.index(self.current)
            del blocks[i]
            self.block = blocks[min(i, len(blocks) - 1)]["id"] if blocks else None

    def move_block(self, step: int) -> None:
        if self.current is not None:
            self.place_block(self.here["blocks"].index(self.current) + step)

    def place_block(self, at: int) -> None:
        blocks, b = self.here["blocks"], self.current
        if b is None or not 0 <= at < len(blocks) or blocks[at] is b:
            return
        self.remember()
        blocks.remove(b)
        blocks.insert(at, b)

    def cycle(self, step: int) -> bool:
        blocks = self.here["blocks"]
        i = blocks.index(self.current) + step if self.current is not None else (0 if step > 0 else len(blocks) - 1)
        if not 0 <= i < len(blocks):
            return False
        self.block = blocks[i]["id"]
        return True

    def edit(self, **changes) -> None:
        """Поля выделенного блока: title, text, items."""
        b = self.current
        if b is not None and any(b[k] != v for k, v in changes.items()):
            self.remember()
            b.update(copy.deepcopy(changes))

    def set_accent(self, color: str) -> None:
        self.remember()
        self.data["accent"] = color
