"""Каталог Advanced Grammar in Use (C1 и C2): индекс, уроки, ответы, независимость от Мёрфи."""
from __future__ import annotations

import json
import sys
import unittest
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(ROOT / "tools"))

from grammar_lessons_check import check_lesson  # noqa: E402
from stamina.english.grammar import advanced as ag  # noqa: E402
from stamina.english.grammar import lessons as gl  # noqa: E402


class AdvancedIndexTest(unittest.TestCase):
    def test_index_has_hundred_units_in_two_levels(self) -> None:
        units = ag.units()
        expected = [f"adv{i:03d}" for i in range(1, 101)]
        self.assertEqual(len(units), 100)
        self.assertEqual([str(u["n"]) for u in units], expected)
        self.assertEqual({u["level"] for u in units}, {"C1", "C2"})
        self.assertEqual(ag.LEVELS, ("c1", "c2"))
        for level in ag.LEVELS:
            self.assertEqual(len(ag.by_level(level)), 50, level)
        self.assertTrue(all(isinstance(u["n"], str) for u in units))

    def test_modules_and_books(self) -> None:
        modules = {m["id"]: m for m in ag.modules()}
        for u in ag.units():
            self.assertIn(u["module"], modules, u["n"])
            self.assertEqual(str(modules[u["module"]]["level"]).upper(),
                             str(u["level"]).upper(), u["n"])
            self.assertTrue(str(u["title"]).strip(), u["n"])
        book = ag.book_of("adv001")
        self.assertEqual(book["id"], "advanced")
        self.assertEqual(int(book["units"]), 100)
        self.assertEqual([str(x).upper() for x in book["levels"]], ["C1", "C2"])
        self.assertEqual(ag.book_of("adv020")["id"], "advanced")

    def test_neighbours_stay_inside_level(self) -> None:
        self.assertEqual(ag.neighbours("adv001"), (None, "adv002"))
        self.assertEqual(ag.neighbours("adv010"), ("adv009", "adv021"))
        self.assertEqual(ag.neighbours("adv021"), ("adv010", "adv022"))
        self.assertEqual(ag.neighbours("adv050"), ("adv049", "adv091"))
        self.assertEqual(ag.neighbours("adv091"), ("adv050", "adv092"))
        self.assertEqual(ag.neighbours("adv011"), (None, "adv012"))
        self.assertEqual(ag.neighbours("adv020"), ("adv019", "adv051"))
        self.assertEqual(ag.neighbours("adv090"), ("adv089", None))
        self.assertEqual(ag.neighbours("adv100"), ("adv099", None))
        # Видимый счёт идёт с начала каждого уровня; ключи прогресса не меняются.
        self.assertEqual(ag.unit_number("adv001"), 1)
        self.assertEqual(ag.unit_number("adv010"), 10)
        self.assertEqual(ag.unit_number("adv021"), 11)
        self.assertEqual(ag.unit_number("adv011"), 1)
        self.assertEqual(ag.unit_number("adv020"), 10)
        self.assertEqual(ag.unit_number("adv051"), 11)
        self.assertEqual(ag.unit_number("adv100"), 50)
        self.assertEqual(ag.first_unit(), "adv001")
        self.assertEqual(ag.total(), 100)

    def test_murphy_catalog_untouched(self) -> None:
        self.assertEqual(gl.TOTAL_UNITS, 251)
        self.assertEqual(len(gl.by_level("b2")), 136)
        murphy_names = {p.name for p in gl.DIR.glob("*.json")}
        for u in ag.units():
            self.assertNotIn(ag.lesson_path(u["n"]).name, murphy_names)


class AdvancedContentTest(unittest.TestCase):
    def test_all_units_have_lessons(self) -> None:
        missing = [str(u["n"]) for u in ag.units() if not ag.lesson_exists(u["n"])]
        self.assertEqual(missing, [])
        self.assertEqual(ag.available(), 100)

    def test_lesson_matches_index_and_has_credit(self) -> None:
        for u in ag.units():
            uid = str(u["n"])
            data = ag.load_lesson(uid)
            self.assertEqual(data["n"], uid)
            self.assertEqual(data["title"], u["title"], uid)
            self.assertEqual(data["level"], u["level"], uid)
            self.assertEqual(data["module"], u["module"], uid)
            self.assertTrue(data["theory"], uid)
            self.assertTrue(data["exercises"], uid)
            self.assertIn("Хьюингс", data["attribution"], uid)

    def test_exercises_are_answerable(self) -> None:
        for u in ag.units():
            uid = str(u["n"])
            for ex in ag.load_lesson(uid)["exercises"]:
                answers = ag.lesson_answers(ex)
                self.assertTrue(answers, f"{uid}: упражнение без ответа")
                for answer in answers:
                    self.assertTrue(ag.answer_ok(answer, answers),
                                    f"{uid}: ответ {answer!r} не проверяется")

    def test_answer_check_matches_murphy(self) -> None:
        variants = ["The meeting has been cancelled", "meeting cancelled"]
        self.assertTrue(ag.answer_ok("  the meeting has been cancelled. ", variants))
        self.assertFalse(ag.answer_ok("the meeting was cancel", variants))
        self.assertEqual(ag.normalize("Don\u2019t   stop."), "don't stop")

    def test_lesson_files_are_utf8_without_bom(self) -> None:
        for u in ag.units():
            raw = ag.lesson_path(u["n"]).read_bytes()
            self.assertFalse(raw.startswith(b"\xef\xbb\xbf"), u["n"])
            json.loads(raw.decode("utf-8"))

    def test_content_validator_is_clean(self) -> None:
        for u in ag.units():
            uid = str(u["n"])
            self.assertEqual(check_lesson(uid, u, ag), [], uid)


if __name__ == "__main__":
    unittest.main()
