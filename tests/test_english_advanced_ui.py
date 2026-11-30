"""Переключатель книг грамматики английского: Мерфи ↔ Advanced, keys прогресса."""
from __future__ import annotations

import tempfile
import time
import unittest
from pathlib import Path
from types import SimpleNamespace

from stamina.english.grammar import lessons as gl
from stamina.english.pages_grammar import EnglishGrammarCatalog, GrammarPage
from stamina.english.progress import Progress


def _ctx(root: Path) -> SimpleNamespace:
    return SimpleNamespace(
        progress=Progress(path=root / "en.json", app=None),
        audio_button=None,
        status=lambda *a, **k: None,
    )


class SourceFacadeTest(unittest.TestCase):
    def setUp(self) -> None:
        self._tmp = tempfile.TemporaryDirectory()
        self.ctx = _ctx(Path(self._tmp.name))
        self.cat = EnglishGrammarCatalog(self.ctx)

    def tearDown(self) -> None:
        self._tmp.cleanup()

    def test_source_tabs_and_levels(self) -> None:
        self.assertTrue(self.cat.show_source_tabs)
        tabs = self.cat.sources()
        self.assertEqual([tab.id for tab in tabs], ["murphy", "advanced"])
        self.assertIn("Advanced Grammar in Use", tabs[1].title)
        self.assertIn("Хьюингс", tabs[1].title)
        self.assertEqual(list(self.cat.levels), list(gl.LEVELS))
        self.assertEqual(self.cat.current_source_id(), "murphy")

        self.cat.select_source("advanced")
        self.assertEqual(self.cat.current_source_id(), "advanced")
        self.assertEqual(list(self.cat.levels), ["c1", "c2"])
        self.assertIn("Advanced Grammar in Use", self.cat.header_subtitle("c1"))
        self.assertIn("Advanced Grammar in Use", self.cat.header_subtitle("c2"))
        for level in ("c1", "c2"):
            self.assertIn("50", self.cat.header_subtitle(level))
            self.assertNotIn("100", self.cat.header_subtitle(level))

        self.cat.select_source("murphy")
        self.assertEqual(self.cat.current_source_id(), "murphy")
        self.assertEqual(list(self.cat.levels), list(gl.LEVELS))

    def test_advanced_plan_and_lesson(self) -> None:
        self.cat.select_source("advanced")
        plan = self.cat.list_plan("c1")
        units = [item for kind, item in plan if kind == "unit"]
        self.assertEqual(
            [u["id"] for u in units],
            ([f"adv{i:03d}" for i in range(1, 11)]
             + [f"adv{i:03d}" for i in range(21, 51)]
             + [f"adv{i:03d}" for i in range(91, 101)]),
        )
        self.assertEqual(self.cat.first_unit("c1"), "adv001")
        self.assertEqual(self.cat.level_of("adv001"), "c1")
        self.assertIn("из 50", self.cat.hint_for_unit("adv001"))

        c2 = [item for kind, item in self.cat.list_plan("c2") if kind == "unit"]
        self.assertEqual(
            [u["id"] for u in c2],
            [f"adv{i:03d}" for i in range(11, 21)] + [f"adv{i:03d}" for i in range(51, 91)],
        )
        self.assertEqual(self.cat.first_unit("c2"), "adv011")
        self.assertEqual(self.cat.level_of("adv020"), "c2")
        self.assertIn("из 50", self.cat.hint_for_unit("adv020"))
        self.assertNotIn("Урок 20 из", self.cat.hint_for_unit("adv020"))

        lesson = self.cat.load_lesson("adv001")
        self.assertEqual(lesson["n"], "adv001")
        self.assertIn("Хьюингс", lesson["attribution"])
        self.assertIsInstance(lesson["vocabulary"], list)
        answers = self.cat.lesson_answers(lesson["exercises"][0])
        self.assertTrue(answers)
        self.assertTrue(self.cat.gap_ok(answers[0], lesson["exercises"][0]))

        c2_lesson = self.cat.load_lesson("adv020")
        self.assertEqual(c2_lesson["level"], "C2")
        self.assertIn("Хьюингс", c2_lesson["attribution"])
        self.assertTrue(self.cat.lesson_answers(c2_lesson["exercises"][0]))
        self.assertEqual(self.cat.neighbours("adv020"), ("adv019", "adv051"))
        self.assertEqual(self.cat.neighbours("adv090"), ("adv089", None))
        self.assertEqual(self.cat.neighbours("adv100"), ("adv099", None))

    def test_progress_keys_do_not_collide(self) -> None:
        p = self.ctx.progress
        self.assertTrue(p.grammar_mark("adv001", 8, 8))
        self.assertTrue(p.grammar_done("adv001"))
        self.assertTrue(p.grammar_mark("adv020", 8, 8))
        self.assertTrue(p.grammar_done("adv020"))
        self.assertFalse(p.grammar_done(1))
        self.assertTrue(p.grammar_mark(7, 8, 8))
        self.assertTrue(p.grammar_done(7))
        self.assertEqual(set(p.grammar_units()), {"adv001", "adv020", "7"})
        self.assertEqual(p.grammar_unit("adv001")["ok"], 8)
        self.assertEqual(p.grammar_unit(7)["total"], 8)
        self.cat.select_source("advanced")
        self.assertTrue(self.cat.is_done("adv001"))
        self.assertTrue(self.cat.mark_complete("adv002", 8, 8))
        self.assertTrue(p.grammar_done("adv002"))
        self.assertEqual(set(p.grammar_units()), {"adv001", "adv002", "adv020", "7"})


class GrammarPageSmokeTest(unittest.TestCase):
    def setUp(self) -> None:
        try:
            import tkinter as tk
        except ImportError:
            self.skipTest("нет tkinter")
        try:
            self.root = tk.Tk()
        except tk.TclError:
            self.skipTest("нет дисплея")
        self.root.withdraw()
        self.page = None

    def tearDown(self) -> None:
        if self.page is not None:
            try:
                self.page.destroy()
            except Exception:  # noqa: BLE001
                pass
        self.root.destroy()

    def _pump(self, ticks: int = 30) -> None:
        for _ in range(ticks):
            self.root.update()
            time.sleep(0.02)

    def test_switching_sources_renders_advanced_lesson(self) -> None:
        ctx = _ctx(Path(self._tmp.name))
        self.page = GrammarPage(self.root, ctx)
        self.page.pack()
        self._pump(10)
        self.assertEqual(set(self.page._source_buttons), {"murphy", "advanced"})

        self.page._source_buttons["advanced"].invoke()
        self._pump()
        self.assertEqual(self.page.catalog.current_source_id(), "advanced")
        self.assertEqual(self.page._level, "c1")
        self.assertIn("adv001", self.page._rows)
        self.assertEqual(self.page._unit, "adv001")
        self.assertIsNotNone(self.page._data)
        self.assertEqual(self.page._data["n"], "adv001")
        self.assertIn("Хьюингс", self.page._data["attribution"])
        self.assertIn("Advanced Grammar in Use", self.page._book_lbl.cget("text"))

        self.assertIn("c2", self.page._level_buttons)
        self.page._level_buttons["c2"].invoke()
        self._pump()
        self.assertEqual(self.page._level, "c2")
        self.assertEqual(self.page._unit, "adv011")
        self.assertIn("adv011", self.page._rows)
        self.assertEqual(self.page._data["n"], "adv011")

        self.page._source_buttons["murphy"].invoke()
        self._pump()
        self.assertEqual(self.page.catalog.current_source_id(), "murphy")
        self.assertEqual(self.page._level, "a1")
        self.assertIsNotNone(self.page._data)
        self.assertEqual(self.page._data["n"], 1)

    @property
    def _tmp(self):
        if not hasattr(self, "_tmp_obj"):
            self._tmp_obj = tempfile.TemporaryDirectory()
            self.addCleanup(self._tmp_obj.cleanup)
        return self._tmp_obj


if __name__ == "__main__":
    unittest.main()
