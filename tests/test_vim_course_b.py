"""Tests for course lessons 43–55 (stamina/lounge/vim_course_b.py).

Каждый урок проходится рабочей последовательностью клавиш (SEPARATE_SEQUENCES),
как в VimTrainerAdvancedLessonTests из tests/test_vim_trainer.py. Индекс урока
находится через next(i for i, l in enumerate(LESSONS) if l["id"] == lesson_id).
"""
import unittest

from stamina.lounge.vim_engine import (
    get_cursor_pos,
    get_grid_text,
    init_from_grid,
)
from stamina.lounge.vim_course_b import LESSONS_B
from stamina.lounge.vim_course_c import LESSONS_C
from stamina.lounge.vim_trainer import LESSONS, VimTrainerGame


class _Event:
    def __init__(self, keysym="", keycode=0, char="", state=0):
        self.keysym = keysym
        self.keycode = keycode
        self.char = char
        self.state = state


# id урока -> рабочая последовательность нажатий (односимвольные клавиши;
# "Return" — Enter, "Escape"/"Esc" — выход из вставки/команды).
SEQUENCES = {
    "course_s_flags": [":", "s", "/", "e", "r", "r", "o", "r", "/", "f", "i", "x",
                       "/", "g", "i", "Return"],  # урок 43
    "course_percent_s": [":", "%", "s", "/", "f", "i", "x", "m", "e", "/", "&", "!",
                         "!", "/", "g", "Return"],  # урок 44
    "course_patterns": [":", "s", "/", "^", "/", "#", " ", "/", "g", "Return",
                        ":", "s", "/", "$", "/", ".", "/", "g", "Return",
                        ":", "s", "/", "\\", "<", "b", "u", "y", "\\", ">", "/", "g",
                        "e", "t", "/", "g", "Return"],  # урок 45
    "course_global_delete": [":", "g", "/", "T", "O", "D", "O", "/", "d", "Return",
                             ":", "v", "/", "d", "o", "n", "e", "/", "d", "Return"],  # урок 46
    "course_ranges": [":", "2", ",", "4", "d", "Return",
                      ":", "1", "Return",
                      ":", "2", "Return",
                      ":", "t", ".", "Return"],  # урок 47
    "course_dot_repeat": ["x", "j", ".", "j", "."],  # урок 48
    "course_macro": ["q", "x", "q", "j", "@", "j", "@"],  # урок 49
    "course_registers": ['"', "a", "y", "y", '"', "a", "p", "j", '"', "b",
                         "y", "y", '"', "b", "p"],  # урок 50
    "course_normal": [":", "%", "n", "o", "r", "m", "a", "l", " ", "A", ";",
                      "Return"],  # урок 51
    "course_log_typos": ["j", ":", "s", "/", "e", "n", "g", "i", "n", "s", "/",
                         "e", "n", "g", "i", "n", "e", "s", "/", "g", "Return",
                         "j", "j", ":", "s", "/", "w", "e", "t", "h", "e", "r",
                         "/", "w", "e", "a", "t", "h", "e", "r", "/", "g",
                         "Return"],  # урок 52
    "course_config": [":", "%", "s", "/", "8", "0", "8", "0", "/", "8", "0",
                      "8", "1", "/", "g", "Return", ":", "2", "d", "Return"],  # урок 53
    "course_crew_case": ["j", "d", "d", "k", "g", "u", "u", "~", "j", "~"],  # урок 54
    "course_exam": ["~", "j", ":", "s", "/", "e", "n", "g", "i", "n", "s",
                    "/", "e", "n", "g", "i", "n", "e", "s", "/", "g", "Return",
                    "j", ":", "s", "/", "w", "e", "t", "h", "e", "r",
                    "/", "w", "e", "a", "t", "h", "e", "r", "/", "g", "Return",
                    "j", ":", "s", "/", "8", "0", "8", "0", "/", "8", "0",
                    "8", "1", "/", "g", "Return", ":", "5", "d", "Return",
                    "g", "u", "u"],  # урок 55 (экзамен)
    "daily_config": ["j", "w", *"ciw9090", "Escape", "j", *"ciwprod", "Escape", "j", *"ciwoff", "Escape"],
    "daily_args": [*"f(ci(crew", "Escape", *"j0f(."],
    "daily_comment": [*":2,4s/^/# /", "Return"],
    "daily_csv": [*":g/^$/d", "Return", *":%s/;/,/g", "Return"],
    "daily_lines": [*"ddpGyyp$r4"],
}


def _lesson_index(lesson_id: str) -> int:
    return next(i for i, l in enumerate(LESSONS) if l["id"] == lesson_id)


class VimCourseBLessonTests(unittest.TestCase):
    def _make_game(self, idx: int):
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

    def test_every_course_b_lesson_completes(self):
        for lesson_id, sequence in SEQUENCES.items():
            with self.subTest(lesson=lesson_id):
                idx = _lesson_index(lesson_id)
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
                    event = _Event(key, char=key if len(key) == 1 else "")
                    VimTrainerGame.on_key(g, event)
                self.assertIn(idx, g.completed_lessons, lesson_id)
                self.assertIn("Урок пройден", g.message, lesson_id)
                par = LESSONS[idx].get("par")
                if par:
                    self.assertEqual(g._strokes, par, lesson_id)

    def test_lesson_fields_and_grid_limits(self):
        required = ("id", "title", "keys", "desc", "grid", "cursor", "hint",
                    "hints", "tasks", "focus", "expect")
        for lesson in LESSONS_B + LESSONS_C:
            for field in required:
                self.assertIn(field, lesson, lesson["id"])
            self.assertTrue(len(lesson["grid"]) <= 8, lesson["id"])
            for row in lesson["grid"]:
                self.assertTrue(len(row) <= 18, lesson["id"])
            self.assertTrue(len(lesson.get("hints") or []) >= 2, lesson["id"])
            self.assertTrue(len(lesson.get("tasks") or []) >= 1, lesson["id"])
            self.assertTrue(lesson.get("focus"), lesson["id"])

    def test_ids_unique_and_exam_flag(self):
        ids = [lesson["id"] for lesson in LESSONS_B]
        self.assertEqual(len(ids), len(set(ids)), "дубликаты id")
        exams = [lesson["id"] for lesson in LESSONS_B if lesson.get("exam")]
        self.assertEqual(exams, ["course_exam"], exams)


if __name__ == "__main__":
    unittest.main()
