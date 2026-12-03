"""Уроки 25–30 (модуль 5): поля, сетка и прохождение клавишами."""

import re
import unittest

from stamina.lounge.vim_course_a1 import LESSONS_A1
from stamina.lounge.vim_engine import get_cursor_pos, get_grid_text, init_from_grid
from stamina.lounge.vim_trainer import LESSONS, VimTrainerGame


class _Event:
    def __init__(self, keysym="", keycode=0, char="", state=0):
        self.keysym = keysym
        self.keycode = keycode
        self.char = char
        self.state = state


SEQUENCES = {
    "course_hml": ["H", "M", "L"],
    "course_paragraphs": ["}", "}", "{", "{"],
    "course_bigword": ["w", "W", "B", "E"],
    "course_star": ["*", "n", "N", "#"],
    "course_counts": ["3", "w", "2", "e", "4", "j", "b", "d", "3", "w"],
    "course_motion_practice": ["H", "}", "}", "}", "w"],
}

REQUIRED_FIELDS = (
    "id", "title", "keys", "desc", "grid", "cursor", "hint", "hints",
    "tasks", "focus", "expect",
)


def _lesson_index(lesson_id):
    return next(i for i, lesson in enumerate(LESSONS) if lesson["id"] == lesson_id)


def _make_game(idx):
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
    g._targets = {"word": set(), "line": set()}
    g._search_text = ""
    g._search_hits = set()
    g._command = ""
    g._command_prefix = ""
    g._vim_found_count = 0
    g._did_undo_redo = False
    g._used_count = False
    g._ensure_tracking()
    g._reset_progress_state()
    g.btn_iso = None
    g.backs = []
    g._back = lambda: g.backs.append(True)
    g.redraw = lambda *a, **k: None
    g.save_progress = lambda *a, **k: None
    g.add_score = lambda *a, **k: None
    g.handle_help_keys = lambda *a, **k: False
    g.reference_open = lambda *a, **k: False
    g._next_lesson = lambda *a, **k: None
    g._prev_lesson = lambda *a, **k: None
    g._restore_focus = lambda *a, **k: None
    return g


class VimCourseA1LessonTests(unittest.TestCase):
    def test_every_lesson_completes(self):
        for lesson_id, sequence in SEQUENCES.items():
            with self.subTest(lesson=lesson_id):
                idx = _lesson_index(lesson_id)
                g = _make_game(idx)
                for key in sequence:
                    event = _Event(key, char=key if len(key) == 1 else "")
                    VimTrainerGame.on_key(g, event)
                self.assertIn(idx, g.completed_lessons)
                self.assertIn("Урок пройден", g.message)

    def test_lesson_fields_and_grid_limits(self):
        for lesson in LESSONS_A1:
            with self.subTest(lesson=lesson["id"]):
                for field in REQUIRED_FIELDS:
                    self.assertIn(field, lesson)
                self.assertRegex(lesson["id"], r"^[a-z0-9_]+$")
                self.assertTrue(lesson["title"].startswith("Урок "))
                self.assertLessEqual(len(lesson["grid"]), 8)
                for row in lesson["grid"]:
                    self.assertLessEqual(len(row), 18, row)
                self.assertGreaterEqual(len(lesson["hints"]), 2)
                self.assertGreaterEqual(len(lesson["tasks"]), 3)

    def test_expect_is_not_satisfied_on_start_grid(self):
        for lesson in LESSONS_A1:
            with self.subTest(lesson=lesson["id"]):
                idx = _lesson_index(lesson["id"])
                g = _make_game(idx)
                grid_text = get_grid_text(g.state)
                pos = get_cursor_pos(g.state)
                self.assertFalse(
                    g._check_expect(lesson["expect"], grid_text, pos),
                    "урок пройден без единой клавиши",
                )
                self.assertNotIn(idx, g.completed_lessons)


if __name__ == "__main__":
    unittest.main()
