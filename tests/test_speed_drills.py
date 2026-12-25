"""Тренажёры скорочтения: задания, подсчёт, переводы и прохождение каждого экрана."""
from __future__ import annotations

import json
import os
import tempfile
import time
import tkinter as tk
import unittest
from pathlib import Path

from stamina import i18n
from stamina.speedread import drill_core as core

BOOK = "\n\n".join(core.TEXTS["en"].replace("keeper", f"keeper{'s' * (i % 2)}") for i in range(12))
PLAYED = [c for c, k in core.KIND.items() if k != "grid"]


class CoreTests(unittest.TestCase):
    def test_every_drill_is_playable_in_every_language(self):
        for lang in core.TEXTS:
            for code in PLAYED:
                for seed in range(4):
                    d = core.make(code, "", lang, wpm=220, seed=seed)
                    for q in d.get("quiz", []) + d.get("items", []) + [i for x in d.get("levels", []) for i in x["items"]]:
                        if "options" in q:
                            self.assertEqual(len(set(q["options"])), len(q["options"]), (lang, code, q))
                            self.assertLess(q["answer"], len(q["options"]))
                    if d["kind"] == "read":
                        self.assertGreaterEqual(len(d["quiz"]), 4, (lang, code))
                    json.dumps(d)

    def test_task_comes_from_the_book(self):
        d = core.make("E-WPM", BOOK, "en", seed=1)
        self.assertTrue(d["own"])
        self.assertIn(d["text"][:60], " ".join(BOOK.split()))
        for q in d["quiz"]:
            if q["tr"]:
                self.assertEqual(q["text"].rstrip("…") in d["text"], q["answer"] == 0)
        prepared = " ".join(core._WORD.findall(BOOK.lower()))        # текст без точек и заглавных
        self.assertGreaterEqual(len(core.make("E-RR", prepared, "en", seed=2)["quiz"]), 4)

    def test_fakes_and_pairs(self):
        d = core.make("E-LEX", BOOK, "en", seed=3)
        words = {core.core(t) for t in BOOK.split()}
        for x in d["items"]:
            self.assertEqual(x["text"] in words, x["answer"] == 0)
        for x in core.make("E-EYE", BOOK, "en", seed=3)["items"]:
            diff = sum(a != b for a, b in zip(x["left"], x["right"]))
            self.assertEqual(diff, x["answer"])

    def test_scores_need_comprehension_and_punish_guessing(self):
        fast = {"words": 200, "secs": [20], "total": 6}
        self.assertEqual(core.finish("E-WPM", {**fast, "right": 2})["stars"], 0)
        self.assertEqual(core.finish("E-WPM", {**fast, "right": 6})["result"], 600)
        self.assertEqual(core.finish("E-LEX", {"right": 15, "total": 30, "secs": 20})["result"], 0)
        up = core.finish("E-PCR", {"words": 160, "secs": [40], "pace": 200, "right": 6, "total": 6})
        down = core.finish("E-PCR", {"words": 160, "secs": [40], "pace": 200, "right": 2, "total": 6})
        self.assertGreater(up["pace"], 200)
        self.assertLess(down["pace"], 200)

    def test_ladder(self):
        x = core.Ladder(5)
        for _ in range(4):
            x.answer(True)
        self.assertEqual((x.best, x.level), (1, 2))
        x.answer(False)
        self.assertEqual((x.best, x.level), (1, 1))
        for _ in range(20):
            x.answer(True)
        self.assertEqual((x.best, x.level), (4, 4))

    def test_today_offers_what_was_not_trained(self):
        self.assertEqual(core.today({}), ["E-WPM", "E-TAC", "E-SKM"])
        self.assertEqual(core.today({"E-WPM": 5, "E-TAC": 9, "E-LEX": 3, "E-SKM": 1}), ["E-RR", "E-GAP", "E-FND"])

    def test_all_captions_are_translated(self):
        for lang in ("uk", "en", "de", "es", "fr", "it"):
            table = json.loads((i18n.DIR / f"{lang}.json").read_text(encoding="utf-8"))
            self.assertEqual([s for s in core.strings() if s not in table], [], lang)


class ScreenTests(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        from stamina import pilots
        cls.tmp = tempfile.mkdtemp()
        cls.appdata = os.environ.get("APPDATA")
        pilots.reset_root(Path(cls.tmp))
        os.environ["APPDATA"] = cls.tmp
        try:
            from stamina.cockpit import Cockpit
            cls.app = Cockpit()
        except tk.TclError:
            raise unittest.SkipTest("нет дисплея")
        cls.app.geometry("1280x720+0+0")
        cls.pump(1.0)
        cls.app.show("speedread")
        cls.pump(0.3)
        cls.sr = cls.app.screens["speedread"]
        tid = cls.sr.lib.add(BOOK, title="Lighthouse")["id"]
        cls.sr.lib.set_active("reading", tid)

    @classmethod
    def tearDownClass(cls):
        from stamina import pilots
        cls.app.destroy()
        pilots.reset_root()
        if cls.appdata is not None:
            os.environ["APPDATA"] = cls.appdata

    @classmethod
    def pump(cls, s):
        t = time.time()
        while time.time() - t < s:
            cls.app.update()

    def key(self, ks):
        self.sr.on_key(type("E", (), {"keysym": ks, "state": 0, "widget": self.app, "char": ""})())
        self.app.update()

    def play(self, code):
        page = self.sr.pages["exercises"]
        page.launch(code)
        v = page.active
        v.after = lambda ms, fn=None, *a: tk.Misc.after(v, min(ms, 5), fn, *a)     # без ожиданий
        self.key("Return")
        end = time.time() + 20
        while v.phase != "result":
            self.assertLess(time.time(), end, (code, v.phase))
            self.app.update()
            if code in ("E-WPM", "E-RR", "E-PCR", "E-SKM"):
                if v.phase == "run" and v.reading:
                    v.t0 -= 30
                    self.key("Return")
                elif v.phase == "pause":
                    self.key("Return")
                elif v.phase == "quiz":
                    self.key(str(v.task["quiz"][v.qi]["answer"] + 1))
            elif code == "E-FND":
                v.t0 -= 2
                v.pick(v.task["cores"].index(v.task["targets"][v.k]))
            elif v.can:
                a = v.item["answer"]
                self.key(str(a + 1) if v.item.get("options") else ("Left", "Right")[a])
        rec = self.sr.sstore.data["exercises"][code]["v2"]
        self.assertGreater(rec["best"], 0, code)
        return rec

    def test_play_every_drill(self):
        for code in PLAYED:
            with self.subTest(code):
                self.play(code)
        self.assertGreater(self.sr.sstore.settings["drill_wpm"], 0)
        self.key("Escape")
        self.assertIsNone(self.sr.pages["exercises"].active)
        self.sr.show("overview")
        self.sr.show("journal")
        self.app.update()

    def test_old_results_do_not_mix_with_new_ones(self):
        st = self.sr.sstore
        st.data["exercises"]["E-GAP"] = {"default": {"best": 11000, "stars": 3, "runs": []}}
        self.assertIsNone(st.exercise_best("E-GAP"))


if __name__ == "__main__":
    unittest.main()
