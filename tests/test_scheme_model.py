"""Правки схемы и макета без экрана: выделение, отмена, выравнивание, страницы."""
import unittest

from stamina import scheme_core as core
from stamina import scheme_templates as templates
from stamina.scheme_model import FlowModel, SiteModel


class FlowTest(unittest.TestCase):
    def setUp(self):
        self.m = FlowModel(core.empty("flow"))
        self.a = self.m.add("step", 100, 100, "А")
        self.b = self.m.add("step", 100, 300, "Б")

    def test_grow_connects_and_finds_place(self):
        self.m.pick(self.a)
        c = self.m.grow()
        d = (self.m.pick(self.a), self.m.grow())[1]
        self.assertEqual({(e["from"], e["to"]) for e in self.m.edges}, {(self.a, c), (self.a, d)})
        self.assertNotEqual((self.m.node(c)["x"], self.m.node(c)["y"]), (self.m.node(d)["x"], self.m.node(d)["y"]))
        core.clean(self.m.data)

    def test_undo_redo(self):
        self.m.set_text(self.a, "Новое")
        self.m.connect(self.a, self.b)
        self.assertTrue(self.m.undo())
        self.assertEqual(self.m.edges, [])
        self.assertIsNone(self.m.edge)
        self.m.undo()
        self.assertEqual(self.m.node(self.a)["text"], "А")
        self.m.undo(False)
        self.m.undo(False)
        self.assertEqual((self.m.node(self.a)["text"], len(self.m.edges)), ("Новое", 1))
        self.assertFalse(self.m.undo(False))

    def test_same_arrow_twice_and_loop_are_refused(self):
        self.assertTrue(self.m.connect(self.a, self.b))
        self.assertIsNone(self.m.connect(self.a, self.b))
        self.assertIsNone(self.m.connect(self.a, self.a))
        self.m.pick_edge(self.m.edges[0]["id"])
        self.m.edit_edge(fs="r", text="да")
        self.m.reverse()
        self.assertEqual(self.m.edges[0], {"id": "e1", "from": self.b, "to": self.a, "text": "да", "ts": "r"})

    def test_delete_takes_arrows(self):
        self.m.connect(self.a, self.b)
        self.m.pick(self.a)
        self.m.delete()
        self.assertEqual((len(self.m.nodes), self.m.edges), (1, []))

    def test_align_and_spread(self):
        c = self.m.add("if", 333, 900)
        self.m.pick_all()
        self.m.align("center")
        self.assertEqual(len({n["x"] + n["w"] / 2 for n in self.m.nodes}), 1)
        self.m.spread("y")
        a, b, d = (self.m.node(i) for i in (self.a, self.b, c))
        self.assertEqual(b["y"] - a["y"] - a["h"], d["y"] - b["y"] - b["h"])

    def test_frame_carries_inside(self):
        self.m.add("frame", 100, 200)
        f = self.m.selected()[0]
        f["w"], f["h"] = 600, 600
        f["x"], f["y"] = -200, -100
        before = self.m.node(self.a)["x"]
        self.m.nudge(10, 0)
        self.assertEqual(self.m.node(self.a)["x"], before + 10)

    def test_copy_paste_keeps_inner_arrows(self):
        self.m.connect(self.a, self.b)
        self.m.pick_all()
        self.assertTrue(self.m.duplicate())
        self.assertEqual((len(self.m.nodes), len(self.m.edges)), (4, 2))
        core.clean(self.m.data)

    def test_cycle_walks_everything_and_leaves(self):
        self.m.connect(self.a, self.b)
        self.m.pick(None)
        steps = 0
        while self.m.cycle(1):
            steps += 1
        self.assertEqual(steps, 3)
        self.assertFalse(self.m.sel or self.m.edge)


class SiteTest(unittest.TestCase):
    def setUp(self):
        self.m = SiteModel(dict((t[0], t[3]) for t in templates.templates())["shop"]())

    def test_new_page_keeps_header_and_footer(self):
        self.m.add_page("Доставка")
        self.assertEqual([b["type"] for b in self.m.here["blocks"]], ["header", "menu", "footer"])
        self.m.add_block(templates.new_block("text", "x"))
        self.assertEqual([b["type"] for b in self.m.here["blocks"]], ["header", "menu", "text", "footer"])
        core.clean(self.m.data)

    def test_delete_page_drops_links(self):
        self.m.open_page("item")
        self.assertTrue(self.m.delete_page())
        self.assertNotIn("'to': 'item'", str(self.m.data))
        self.assertEqual(core.clean(self.m.data), self.m.data)
        self.m.undo()
        self.assertIn("item", {p["id"] for p in self.m.pages})

    def test_last_page_stays(self):
        while self.m.delete_page():
            pass
        self.assertEqual(len(self.m.pages), 1)

    def test_blocks(self):
        self.m.cycle(1)
        first = self.m.block
        self.m.move_block(1)
        self.assertEqual(self.m.here["blocks"][1]["id"], first)
        self.m.edit(title="Другое")
        self.m.duplicate()
        self.assertEqual(self.m.current["title"], "Другое")
        self.m.delete_block()
        self.m.undo()
        self.m.undo()
        self.m.undo()
        self.assertNotIn("Другое", str(self.m.data))
