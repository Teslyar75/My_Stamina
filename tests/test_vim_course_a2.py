"""Уроки 31–38 (модуль 6): поля, сетка и прохождение клавишами."""

import unittest

from stamina.lounge.vim_course_a2 import LESSONS_A2
from stamina.lounge.vim_engine import get_cursor_pos, get_grid_text, init_from_grid
from stamina.lounge.vim_trainer import LESSONS, VimTrainerGame


class _Event:
    def __init__(self, keysym="", keycode=0, char="", state=0):
        self.keysym = keysym
        self.keycode = keycode
        self.char = char
        self.state = state


SEQUENCES = {
    "course_append_insert": [
        "A", " ", "o", "k", "Escape",
        "j", "I", "#", " ", "Escape",
        "j", "A", " ", "o", "K", "Escape", "~",
    ],
    "course_substitute_commands": [
        "s", "P", "Escape",
        "j", "S", "l", "o", "g", ":", " ", "g", "a", "m", "m", "a", "Escape",
        "j", "^", "C", "t", "m", "p", ":", " ", "n", "e", "w", "Escape",
        "j", "^", "l", "l", "l", "l", "D",
    ],
    "course_join_lines": ["3", "J"],
    "course_case_ops": [
        "g", "U", "U",
        "j", "g", "u", "u",
        "j", "g", "~", "~",
    ],
    "course_operator_count": [
        "3", "d", "d",
        "2", "J",
        "j", "d", "2", "w",
    ],
    "course_inner_objects": [
        "c", "i", '"', "n", "e", "w", "Escape",
        "j", "f", "(", "l", "c", "i", "(", "n", "e", "w", "Escape",
        "j", "f", "{", "l", "c", "i", "{", "n", "e", "w", "Escape",
        "j", "f", "[", "l", "d", "i", "[",
        "k", "k", "f", "(", "l", "y", "i", "(",
    ],
    "course_paragraph_delete": ["d", "i", "p", "j", "d", "a", "p"],
    "course_put_swap": [
        "d", "l", "p",
        "j", "j", "d", "d", "j", "p",
        "j", "y", "y", "j", "P",
    ],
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


class VimCourseA2LessonTests(unittest.TestCase):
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
        ids = [lesson["id"] for lesson in LESSONS_A2]
        self.assertEqual(len(ids), len(set(ids)), "дубликаты id")
        self.assertEqual(len(LESSONS_A2), 8)
        for lesson in LESSONS_A2:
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
                self.assertTrue(lesson["focus"])

    def test_expect_is_not_satisfied_on_start_grid(self):
        for lesson in LESSONS_A2:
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
