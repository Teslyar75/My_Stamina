"""Tests for course lessons 39–42 (stamina/lounge/vim_course_a3.py).

Каждый урок проходится рабочей последовательностью клавиш (SEQUENCES), как в
VimTrainerAdvancedLessonTests из tests/test_vim_trainer.py.
"""
import unittest

from stamina.lounge.vim_engine import (
    get_cursor_pos,
    get_grid_text,
    init_from_grid,
)
from stamina.lounge.vim_trainer import LESSONS, VimTrainerGame
from stamina.lounge.vim_course_a3 import LESSONS_A3


class _Event:
    def __init__(self, keysym="", keycode=0, char="", state=0):
        self.keysym = keysym
        self.keycode = keycode
        self.char = char
        self.state = state


class VimCourseA3LessonTests(unittest.TestCase):
    """Уроки 39–42 проходятся указанными последовательностями клавиш."""

    SEQUENCES = {
        "course_visual_ops": [
            "V", "d", "v", "e", "c", "E", "D", "I", "T", "Escape",
            "w", "w", "v", "e", "y", "j", "p",
        ],
        "course_visual_objects": [
            "v", "i", "p", "d", "j", "f", "(", "v", "a", "(", "d",
        ],
        "course_visual_yank_repeat": [
            "v", "l", "l", "l", "l", "y", "j", "$", "p",
            "j", "$", ".", "j", "$", ".",
        ],
        "course_visual_practice": [
            "V", "d", "k", "f", "=", "l", "v", "e", "c",
            "a", "d", "m", "i", "n", "Escape", "j", "j", "V", "d",
        ],
    }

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

    def test_every_course_a3_lesson_completes(self):
        for lesson_id, sequence in self.SEQUENCES.items():
            idx = next(i for i, l in enumerate(LESSONS) if l["id"] == lesson_id)
            with self.subTest(lesson=lesson_id):
                g = self._make_game(idx)
                expect = LESSONS[idx].get("expect")
                self.assertIsNotNone(expect, lesson_id)
                # Урок не должен пройтись сам по себе, без нажатий.
                self.assertFalse(
                    g._check_expect(
                        expect, get_grid_text(g.state), get_cursor_pos(g.state)
                    ),
                    lesson_id,
                )
                for key in sequence:
                    event = _Event(
                        key, char=key if len(key) == 1 else ""
                    )
                    VimTrainerGame.on_key(g, event)
                self.assertIn(idx, g.completed_lessons, lesson_id)
                self.assertIn("Урок пройден", g.message, lesson_id)

    def test_lesson_fields_and_grid_limits(self):
        required = ("id", "title", "keys", "desc", "grid", "cursor", "hint",
                    "hints", "tasks", "focus", "expect")
        for lesson in LESSONS_A3:
            for field in required:
                self.assertIn(field, lesson, lesson["id"])
            self.assertTrue(len(lesson["grid"]) <= 8, lesson["id"])
            for row in lesson["grid"]:
                self.assertTrue(len(row) <= 18, lesson["id"])
            self.assertTrue(len(lesson.get("hints") or []) >= 2, lesson["id"])
            self.assertTrue(len(lesson.get("tasks") or []) >= 1, lesson["id"])
            self.assertTrue(lesson.get("focus"), lesson["id"])

    def test_ids_unique_and_indices_match(self):
        ids = [lesson["id"] for lesson in LESSONS_A3]
        self.assertEqual(len(ids), len(set(ids)), "дубликаты id")
        for lesson in LESSONS_A3:
            idx = next(i for i, l in enumerate(LESSONS) if l["id"] == lesson["id"])
            self.assertEqual(LESSONS[idx], lesson)


if __name__ == "__main__":
    unittest.main()
