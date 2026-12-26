"""Блок-схемы и макеты: проверка чужих данных, стрелки, раскладка, картинки, схема из списка — без Tk."""
import io
import json
import unittest
import zipfile
from pathlib import Path

from stamina import scheme_core as core
from stamina import scheme_templates as templates

CASES = Path(__file__).parent / "data" / "scheme_cases.json"


def flow(nodes, edges=()):
    return core.clean({"v": 1, "kind": "flow", "nodes": [{"id": i, "shape": s, "x": x, "y": y, "text": t} for i, s, x, y, t in nodes],
                       "edges": [{"id": f"e{k}", "from": a, "to": b} for k, (a, b) in enumerate(edges)]})


def cases() -> list[dict]:
    """Общие примеры для Python и TypeScript: данные и готовая раскладка."""
    datas = [build() for _i, _k, _n, build in templates.templates()]
    every = [(f"n{i}", s, (i % 3) * 260, i // 3 * 190, "Очень длинная надпись, которая точно не помещается в одну строку " * (1 + i % 2))
             for i, s in enumerate(core.SHAPES)]
    odd = flow(every, [("n0", "n4"), ("n4", "n0"), ("n8", "n1"), ("n2", "n6"), ("n5", "n3"), ("n7", "n1")])
    odd["edges"][0].update(fs="l", ts="r", dash=True, text="подпись")
    odd["edges"][1].update(arrow="both")
    odd["edges"][2].update(arrow="none", text="x")
    datas.append(core.clean(odd))
    close = [("a", "step", 0, 0, ""), ("b", "step", 60, 88, ""), ("c", "step", 60, 148, ""), ("d", "step", 221, 150, "")]
    datas.append(flow(close, [("a", "b"), ("b", "c"), ("c", "d"), ("d", "a")]))
    site = core.empty("site", "Пусто")
    site["pages"][0]["blocks"] = [{"id": f"b{i}", "type": t, "title": "Заголовок подлиннее, чтобы был перенос строки на телефоне",
                                   "text": "Строка\nи ещё одна, подлиннее " * 4,
                                   "items": [{"text": f"Пункт номер {k}", "note": "пояснение " * k, "to": "p1" if k % 2 else ""} for k in range(7)]}
                                  for i, t in enumerate(core.BLOCKS)]
    datas.append(core.clean(site))
    out = []
    for d in datas:
        if d["kind"] == "flow":
            out.append({"data": d, "scene": core.flow_scene(d), "fit": [core.fit_height(n) for n in d["nodes"]]})
        else:
            out.append({"data": d, "pages": [[core.page_scene(d, p), core.page_scene(d, p, True)] for p in d["pages"]]})
    return out


class CleanTest(unittest.TestCase):
    def test_unknown_fields_are_dropped(self):
        d = core.clean({"v": 1, "kind": "flow", "evil": 1, "nodes": [
            {"id": "a", "shape": "step", "x": 1.6, "y": "7", "w": 1e9, "text": "ок\x00\x1b", "onclick": "x", "color": "url(x)"}]})
        self.assertEqual(d["nodes"], [{"id": "a", "shape": "step", "x": 2, "y": 0, "w": 3000, "h": 60, "text": "ок", "color": "blue"}])
        self.assertNotIn("evil", d)

    def test_broken_data_is_refused(self):
        node = {"id": "a", "shape": "step"}
        for bad in (None, [], "{", "[1]", {"kind": "flow", "v": 2}, {"kind": "svg"}, {"kind": "site", "pages": []},
                    {"kind": "flow", "nodes": [{"id": "a b", "shape": "step"}]}, {"kind": "flow", "nodes": [node, node]},
                    {"kind": "flow", "nodes": [{"id": "a", "shape": "script"}]}, {"kind": "flow", "nodes": "x"}, {"kind": "flow", "nodes": [1]},
                    {"kind": "flow", "nodes": [node], "edges": [{"id": "e", "from": "a", "to": "zz"}]},
                    {"kind": "flow", "nodes": [node, {"id": "b", "shape": "step"}], "edges": [{"id": "a", "from": "a", "to": "b"}]},
                    {"kind": "flow", "nodes": [{"id": f"n{i}", "shape": "step"} for i in range(core.MAX_NODES + 1)]},
                    {"kind": "site", "pages": [{"id": "p", "blocks": [{"id": "b", "type": "iframe"}]}]}, "[" * 100_000):
            with self.assertRaises(core.SchemeError, msg=str(bad)[:60]):
                core.clean(bad)

    def test_nan_and_dead_links(self):
        d = core.clean({"kind": "flow", "nodes": [{"id": "a", "shape": "db", "x": float("nan"), "y": float("inf"), "w": True}]})
        self.assertEqual((d["nodes"][0]["x"], d["nodes"][0]["y"], d["nodes"][0]["w"]), (0, 0, 140))
        s = core.clean({"kind": "site", "accent": "x", "pages": [{"id": "p", "blocks": [
            {"id": "b", "type": "menu", "items": [{"text": "a", "to": "javascript:alert(1)"}]}]}]})
        self.assertEqual((s["accent"], s["pages"][0]["blocks"][0]["items"][0]["to"]), ("blue", ""))

    def test_templates_are_clean(self):
        for tid, kind, _name, build in templates.templates():
            d = build()
            self.assertEqual(core.clean(json.dumps(d)), d, tid)
            self.assertEqual(d["kind"], kind)


class LayoutTest(unittest.TestCase):
    def test_arrow_holds_the_shapes(self):
        d = flow([("a", "step", 0, 0, ""), ("b", "step", 400, 300, "")])
        a, b = d["nodes"]
        for x, y in ((400, 300), (-500, 0), (0, -400), (30, 200), (170, 10)):
            b["x"], b["y"] = x, y
            pts = core.route(a, b)
            self.assertIn(tuple(pts[0]), {core.anchor(a, s) for s in core.SIDES})
            self.assertIn(tuple(pts[-1]), {core.anchor(b, s) for s in core.SIDES})
            for p, q in zip(pts, pts[1:]):
                self.assertTrue(p[0] == q[0] or p[1] == q[1], pts)

    def test_close_shapes_have_a_simple_arrow(self):
        d = flow([("a", "step", 0, 0, ""), ("b", "step", 60, 88, "")])
        self.assertEqual(len(core.route(*d["nodes"])), 4)
        d["nodes"][1]["y"] = 60                              # вплотную
        self.assertGreaterEqual(len(core.route(*d["nodes"])), 2)

    def test_arrow_goes_around(self):
        d = flow([("a", "step", 0, 0, ""), ("m", "step", 0, 120, ""), ("b", "step", 0, 240, "")])
        a, m, b = d["nodes"]
        pts = core.route(a, b, others=[m])
        self.assertFalse(any(core._hits(*p, *q, m) for p, q in zip(pts, pts[1:])), pts)

    def test_long_text_grows_the_shape(self):
        d = flow([("a", s, 0, 0, "слово " * 40) for s in ("step",)])
        n = d["nodes"][0]
        n["h"] = core.fit_height(n)
        self.assertGreater(n["h"], 60)
        self.assertFalse(any(it["s"].endswith("…") for it in core.node_scene(n) if it["k"] == "text"))

    def test_page_links_and_blocks(self):
        d = dict((t[0], t[3]) for t in templates.templates())["shop"]()
        for phone in (False, True):
            sc = core.page_scene(d, d["pages"][0], phone)
            self.assertEqual([b["id"] for b in sc["blocks"]], [b["id"] for b in d["pages"][0]["blocks"]])
            self.assertIn("item", {h["to"] for h in sc["hits"]})
            self.assertLessEqual(max(it["x"] + it["w"] for it in sc["items"] if "w" in it), sc["w"])

    def test_shared_cases_are_fresh(self):
        """Меняли раскладку? python tests/test_scheme_core.py — пересобрать примеры для веба."""
        now = json.loads(json.dumps(cases()))
        self.assertEqual(json.loads(CASES.read_text(encoding="utf-8")), now)


class PictureTest(unittest.TestCase):
    def test_png(self):
        from PIL import Image
        for _tid, _k, _n, build in templates.templates():
            raw, w, h = core.to_png(build())
            with Image.open(io.BytesIO(raw)) as im:
                self.assertEqual(im.format, "PNG")
                self.assertAlmostEqual(im.width / im.height, w / h, delta=0.05)
                self.assertGreater(len(im.convert("L").getcolors() or range(300)), 5)

    def test_huge_scheme_stays_in_limits(self):
        from PIL import Image
        d = flow([("a", "step", -core.MAX_XY, -core.MAX_XY, ""), ("b", "step", core.MAX_XY, core.MAX_XY, "")], [("a", "b")])
        with Image.open(io.BytesIO(core.to_png(d)[0])) as im:
            self.assertLess(im.width * im.height, core.MAX_PIXELS)

    def test_svg_is_escaped(self):
        import xml.etree.ElementTree as ET
        d = flow([("a", "step", 0, 0, '<script>alert(1)</script>"&')])
        svg = core.to_svg(d)
        self.assertNotIn("<script", svg)
        self.assertEqual({e.tag.split("}")[1] for e in ET.fromstring(svg).iter()}, {"svg", "g", "rect", "text"})

    def test_site_zip(self):
        d = core.empty("site", "<b>")
        d["pages"][0]["blocks"] = [{"id": f"b{i}", "type": t, "title": "<img src=x onerror=1>", "text": "a\n<i>",
                                    "items": [{"text": "<u>", "note": '"><s>', "to": "p1"}]} for i, t in enumerate(core.BLOCKS)]
        with zipfile.ZipFile(io.BytesIO(core.site_zip(core.clean(d)))) as z:
            self.assertEqual(set(z.namelist()), {"index.html", "style.css"})
            page = z.read("index.html").decode()
        for bad in ("<img", "<u>", "<s>", "<i>", "onerror=1>"):
            self.assertNotIn(bad, page)
        self.assertIn('href="index.html"', page)


class FromTextTest(unittest.TestCase):
    def test_branches_and_jumps(self):
        d = core.from_text("Начало\nВвести\nВерно?\n  да: Открыть\n  нет: Ошибка -> Ввести\nКонец")
        by = {n["id"]: n["text"] for n in d["nodes"]}
        links = {(by[e["from"]], by[e["to"]], e["text"]) for e in d["edges"]}
        self.assertEqual(links, {("Начало", "Ввести", ""), ("Ввести", "Верно?", ""), ("Верно?", "Открыть", "да"),
                                 ("Верно?", "Ошибка", "нет"), ("Ошибка", "Ввести", ""), ("Открыть", "Конец", "")})
        self.assertEqual([n["shape"] for n in d["nodes"]], ["start", "step", "if", "step", "step", "start"])

    def test_nothing_overlaps(self):
        d = core.from_text("А?\n да: Б\n   ещё\n нет: В\n может: Г\nДлинный шаг " + "слово " * 60 + "\nЖ?\nЗ -> Нет такого")
        ns = d["nodes"]
        for i, a in enumerate(ns):
            for b in ns[i + 1:]:
                self.assertFalse(a["x"] < b["x"] + b["w"] and b["x"] < a["x"] + a["w"] and a["y"] < b["y"] + b["h"]
                                 and b["y"] < a["y"] + a["h"], (a["text"], b["text"]))
        self.assertIn("Нет такого", [n["text"] for n in ns])

    def test_limits(self):
        self.assertEqual(core.from_text(" \n\n")["nodes"], [])
        with self.assertRaises(core.SchemeError):
            core.from_text("шаг\n" * (core.MAX_NODES + 1))


if __name__ == "__main__":
    CASES.parent.mkdir(exist_ok=True)
    CASES.write_text(json.dumps(cases(), ensure_ascii=False, separators=(",", ":")), encoding="utf-8", newline="\n")
    print("примеры пересобраны:", CASES)
