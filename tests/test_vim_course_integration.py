"""Инфраструктура полного курса VIM: модули, expect, экзамен и NEXT_KEYS."""

import unittest

from stamina.lounge.vim_course import COURSE_LESSONS, COURSE_MODULES, module_of
from stamina.lounge.vim_engine import init_from_grid
from stamina.lounge.vim_trainer import LESSONS, NEXT_KEYS, VimTrainerGame, next_key_for
from stamina.i18n import t as _t

EXAM_IDX = next((i for i, l in enumerate(LESSONS) if l.get("exam")), 24)


class _Event:
    def __init__(self, keysym="", keycode=0, char="", state=0):
        self.keysym = keysym
        self.keycode = keycode
        self.char = char
        self.state = state


class VimCourseStructureTests(unittest.TestCase):
    def test_contiguous_modules(self):
        self.assertEqual(len(COURSE_MODULES), 11)
        expected_first = 1
        for number, module in enumerate(COURSE_MODULES, start=1):
            self.assertEqual(module["first"], expected_first)
            self.assertLessEqual(module["first"], module["last"])
            self.assertTrue(module["title"].startswith("Модуль {0}: ".format(number)),
                            module["title"])
            expected_first = module["last"] + 1
        self.assertEqual(COURSE_MODULES[-1]["last"], 60)

    def test_module_of_boundaries(self):
        self.assertIsNone(module_of(0))
        self.assertEqual(module_of(1), COURSE_MODULES[0])
        self.assertEqual(module_of(6), COURSE_MODULES[0])
        self.assertEqual(module_of(7), COURSE_MODULES[1])
        self.assertEqual(module_of(25), COURSE_MODULES[4])
        self.assertEqual(module_of(55), COURSE_MODULES[-2])
        self.assertEqual(module_of(60), COURSE_MODULES[-1])
        self.assertIsNone(module_of(61))

    def test_lessons_are_base_plus_course(self):
        self.assertEqual(LESSONS[:24][0]["id"], "motion_basic")
        self.assertEqual(LESSONS[24:], COURSE_LESSONS)
        self.assertTrue(LESSONS[EXAM_IDX].get("exam"))

    def test_next_keys_cover_all_lessons_and_fallback(self):
        self.assertEqual(len(NEXT_KEYS), len(LESSONS))
        for idx, lesson in enumerate(LESSONS[24:], start=24):
            focus = lesson.get("focus") or []
            self.assertEqual(NEXT_KEYS[idx], focus[0] if focus else "")
        self.assertEqual(next_key_for(EXAM_IDX), (LESSONS[EXAM_IDX].get("focus") or [""])[0])
        self.assertEqual(next_key_for(len(LESSONS) + 10), "")
        self.assertEqual(next_key_for(-1), "")


class VimCourseExpectTests(unittest.TestCase):
    def _make_game(self, idx=0, grid=None):
        g = VimTrainerGame.__new__(VimTrainerGame)
        g.state = init_from_grid(grid or ["@hello world", "second line"])
        g.lesson_idx = idx
        g.practice = False
        g.completed_lessons = set()
        g.message = ""
        g.message_color = "#fff"
        g._pending_count = ""
        g._hint_index = 0
        g._idle_keys = 0
        g._progress_sig = None
        g._ensure_tracking()
        g._reset_progress_state()
        g.redraw = lambda *a, **k: None
        g.save_progress = lambda *a, **k: None
        g.add_score = lambda *a, **k: 0
        g._check_lesson_complete = lambda *a, **k: None
        g.handle_help_keys = lambda *a, **k: False
        g.reference_open = lambda *a, **k: False
        return g

    def test_expect_all_cursor_mode(self):
        g = self._make_game()
        expect = {"kind": "all", "of": [
            {"kind": "cursor", "pos": (0, 0)},
            {"kind": "mode", "mode": "NORMAL"},
        ]}
        self.assertTrue(g._check_expect(expect, [], (0, 0)))
        self.assertFalse(g._check_expect(expect, [], (1, 0)))
        g.state.mode = "INSERT"
        self.assertFalse(g._check_expect(expect, [], (0, 0)))

    def test_expect_register_reads_state_registers(self):
        g = self._make_game()
        g.state.registers['"'] = ["hello world"]
        g.state.registers["a"] = ["named"]
        self.assertTrue(g._check_expect(
            {"kind": "register", "name": '"', "lines": ["hello world"]}, [], (0, 0)))
        self.assertTrue(g._check_expect(
            {"kind": "register", "name": "a", "lines": ["named"]}, [], (0, 0)))
        self.assertFalse(g._check_expect(
            {"kind": "register", "name": '"', "lines": ["other"]}, [], (0, 0)))

    def test_expect_keys_requires_consecutive_sequence(self):
        g = self._make_game()
        g._key_log = ["x", "g", "U", "i", "w", "j"]
        self.assertTrue(g._check_expect(
            {"kind": "keys", "seq": ["g", "U", "i", "w"]}, [], (0, 0)))
        self.assertFalse(g._check_expect(
            {"kind": "keys", "seq": ["w", "g"]}, [], (0, 0)))
        self.assertFalse(g._check_expect({"kind": "keys", "seq": []}, [], (0, 0)))

    def test_expect_all_combines_text_and_keys(self):
        g = self._make_game()
        g._key_log = ["d", "d"]
        expect = {"kind": "all", "of": [
            {"kind": "text", "rows": ["new first"]},
            {"kind": "keys", "seq": ["d", "d"]},
        ]}
        self.assertTrue(g._check_expect(expect, ["new first", "second line"], (0, 0)))
        self.assertFalse(g._check_expect(expect, ["old first"], (0, 0)))

    def test_reset_clears_key_log(self):
        g = self._make_game()
        g._key_log = ["g", "U"]
        g._reset_progress_state()
        self.assertEqual(g._key_log, [])


class VimCourseExamTests(unittest.TestCase):
    def _make_game(self, idx):
        lesson = LESSONS[idx]
        g = VimTrainerGame.__new__(VimTrainerGame)
        g.state = init_from_grid(lesson["grid"])
        if "cursor" in lesson:
            g.state.cursor_x, g.state.cursor_y = lesson["cursor"]
        g.lesson_idx = idx
        g.practice = False
        g.completed_lessons = set()
        g.message = ""
        g.message_color = "#fff"
        g._pending_count = ""
        g._hint_index = 0
        g._idle_keys = 0
        g._progress_sig = None
        g._ensure_tracking()
        g._reset_progress_state()
        g.redraw = lambda *a, **k: None
        g.save_progress = lambda *a, **k: None
        g.add_score = lambda *a, **k: 0
        g._check_lesson_complete = lambda *a, **k: None
        g.handle_help_keys = lambda *a, **k: False
        g.reference_open = lambda *a, **k: False
        return g

    def test_question_shows_exam_message(self):
        g = self._make_game(EXAM_IDX)
        self.assertTrue(g._is_exam_lesson())
        VimTrainerGame.on_key(g, _Event("question", char="?"))
        self.assertEqual(g.message, _t("Экзамен: без подсказок"))

    def test_auto_hint_shows_exam_message(self):
        g = self._make_game(EXAM_IDX)
        before = g._progress_signature()
        g._idle_keys = 2
        g._after_key(before)
        self.assertEqual(g.message, _t("Экзамен: без подсказок"))

    def test_exam_mark_in_header_and_module_title(self):
        g = self._make_game(EXAM_IDX)
        header = g.lesson_header()
        mod = module_of(EXAM_IDX + 1)
        self.assertIn(f"Модуль {COURSE_MODULES.index(mod) + 1}", header)
        self.assertIn(f"Урок {EXAM_IDX + 1} из", header)
        self.assertIn(_t("ЭКЗАМЕН"), header)
        self.assertEqual(g.lesson_module_title(), mod["title"])
        self.assertIn(_t("ЭКЗАМЕН"), g.lesson_display_title(LESSONS[EXAM_IDX]))

    def test_module_page_fits_55_lessons(self):
        g = self._make_game(EXAM_IDX)
        first, last = g.module_page_range()
        self.assertLessEqual(first, EXAM_IDX)
        self.assertGreater(last, EXAM_IDX)
        self.assertLessEqual(last - first, 12)


if __name__ == "__main__":
    unittest.main()
