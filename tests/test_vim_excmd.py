"""Ex-команды: подстановка, :g/:v, переходы, :d, :t и :normal."""

import unittest

from stamina.lounge.vim_engine import (
    get_cursor_pos,
    get_grid_text,
    get_mode,
    init_from_grid,
    process_key,
)
from stamina.lounge.vim_excmd import run_ex


class VimExSubstituteTests(unittest.TestCase):
    def test_substitute_current_line(self):
        state = init_from_grid(["vim vim vim", "vim is fun"])
        ok, _ = run_ex(state, "s/vim/VIM/")
        self.assertTrue(ok)
        self.assertEqual(get_grid_text(state)[0], "VIM vim vim")
        self.assertEqual(get_grid_text(state)[1], "vim is fun")

    def test_substitute_global_flag(self):
        state = init_from_grid(["vim vim vim"])
        ok, _ = run_ex(state, "s/vim/VIM/g")
        self.assertTrue(ok)
        self.assertEqual(get_grid_text(state)[0], "VIM VIM VIM")

    def test_substitute_whole_buffer(self):
        state = init_from_grid(["vim vim", "vim is fun", "no match"])
        ok, _ = run_ex(state, "%s/vim/VIM/g")
        self.assertTrue(ok)
        self.assertEqual(get_grid_text(state), ["VIM VIM", "VIM is fun", "no match"])

    def test_substitute_whole_buffer_without_g_stops_at_first_per_line(self):
        state = init_from_grid(["a a a", "a a"])
        run_ex(state, "%s/a/b/")
        self.assertEqual(get_grid_text(state), ["b a a", "b a"])

    def test_substitute_range(self):
        state = init_from_grid(["x", "x", "x", "x"])
        ok, _ = run_ex(state, "2,3s/x/y/g")
        self.assertTrue(ok)
        self.assertEqual(get_grid_text(state), ["x", "y", "y", "x"])

    def test_substitute_dot_and_dollar_addresses(self):
        state = init_from_grid(["a", "a", "a"])
        state.cursor_y = 1
        run_ex(state, ".s/a/b/")
        self.assertEqual(get_grid_text(state), ["a", "b", "a"])
        run_ex(state, "$s/a/c/")
        self.assertEqual(get_grid_text(state), ["a", "b", "c"])

    def test_substitute_anchors(self):
        state = init_from_grid(["abab"])
        run_ex(state, "s/^a/X/")
        self.assertEqual(get_grid_text(state)[0], "Xbab")
        state = init_from_grid(["abab"])
        run_ex(state, "s/b$/Y/")
        self.assertEqual(get_grid_text(state)[0], "abaY")

    def test_substitute_dot_star(self):
        state = init_from_grid(["start middle end"])
        run_ex(state, "s/start.*end/done/")
        self.assertEqual(get_grid_text(state)[0], "done")

    def test_substitute_word_boundaries(self):
        state = init_from_grid(["cat scatter cat"])
        run_ex(state, r"s/\<cat\>/dog/g")
        self.assertEqual(get_grid_text(state)[0], "dog scatter dog")

    def test_substitute_digit_class(self):
        state = init_from_grid(["abc 123 def 45"])
        run_ex(state, r"s/\d\+/#/g")
        self.assertEqual(get_grid_text(state)[0], "abc # def #")

    def test_substitute_ampersand_is_match(self):
        state = init_from_grid(["abc"])
        run_ex(state, "s/b/[&]/")
        self.assertEqual(get_grid_text(state)[0], "a[b]c")

    def test_substitute_case_insensitive(self):
        state = init_from_grid(["Vim vim VIM"])
        run_ex(state, "s/vim/x/gi")
        self.assertEqual(get_grid_text(state)[0], "x x x")

    def test_substitute_escaped_slash(self):
        state = init_from_grid(["a/b/c"])
        run_ex(state, r"s/a\/b/X/")
        self.assertEqual(get_grid_text(state)[0], "X/c")

    def test_substitute_bad_pattern_reports_without_raising(self):
        state = init_from_grid(["abc"])
        ok, msg = run_ex(state, "s/*/x/")
        self.assertTrue(ok)
        self.assertTrue(msg)
        self.assertEqual(get_grid_text(state)[0], "abc")

    def test_substitute_missing_parts_reports(self):
        state = init_from_grid(["abc"])
        ok, msg = run_ex(state, "s/abc")
        self.assertTrue(ok)
        self.assertIn("Ошибка", msg)

    def test_substitute_no_match_message(self):
        state = init_from_grid(["abc"])
        ok, msg = run_ex(state, "s/zzz/x/")
        self.assertTrue(ok)
        self.assertIn("не найдено", msg)

    def test_substitute_undo_restores_whole_buffer(self):
        state = init_from_grid(["vim vim", "vim"])
        run_ex(state, "%s/vim/VIM/g")
        self.assertEqual(get_grid_text(state), ["VIM VIM", "VIM"])
        process_key(state, "u")
        self.assertEqual(get_grid_text(state), ["vim vim", "vim"])


class VimExGlobalTests(unittest.TestCase):
    def test_global_delete_matching_lines(self):
        state = init_from_grid(["keep", "drop me", "keep too", "drop"])
        ok, _ = run_ex(state, "g/drop/d")
        self.assertTrue(ok)
        self.assertEqual(get_grid_text(state), ["keep", "keep too"])

    def test_global_inverse_v_deletes_lines_without_match(self):
        state = init_from_grid(["keep", "drop me", "keep too"])
        ok, _ = run_ex(state, "v/keep/d")
        self.assertTrue(ok)
        self.assertEqual(get_grid_text(state), ["keep", "keep too"])

    def test_global_inverse_bang_deletes_lines_without_match(self):
        state = init_from_grid(["keep", "drop me", "keep too"])
        ok, _ = run_ex(state, "g!/keep/d")
        self.assertTrue(ok)
        self.assertEqual(get_grid_text(state), ["keep", "keep too"])

    def test_global_substitute_only_matching_lines(self):
        state = init_from_grid(["foo old", "bar old", "foo old"])
        ok, _ = run_ex(state, "g/foo/s/old/new/")
        self.assertTrue(ok)
        self.assertEqual(get_grid_text(state), ["foo new", "bar old", "foo new"])

    def test_global_substitute_global_flag(self):
        state = init_from_grid(["a a a", "a a"])
        run_ex(state, "g/a/s/a/b/g")
        self.assertEqual(get_grid_text(state), ["b b b", "b b"])

    def test_global_delete_undo(self):
        state = init_from_grid(["keep", "drop", "keep"])
        run_ex(state, "g/drop/d")
        self.assertEqual(get_grid_text(state), ["keep", "keep"])
        process_key(state, "u")
        self.assertEqual(get_grid_text(state), ["keep", "drop", "keep"])

    def test_global_bad_pattern(self):
        state = init_from_grid(["abc"])
        ok, msg = run_ex(state, "g/[/d")
        self.assertTrue(ok)
        self.assertIn("Ошибка шаблона", msg)


class VimExLineCommandTests(unittest.TestCase):
    def test_goto_line_one_based(self):
        state = init_from_grid(["one", "two", "three"])
        ok, _ = run_ex(state, "2")
        self.assertTrue(ok)
        self.assertEqual(get_cursor_pos(state), (0, 1))

    def test_goto_out_of_range_reports(self):
        state = init_from_grid(["one", "two"])
        ok, msg = run_ex(state, "9")
        self.assertTrue(ok)
        self.assertIn("вне диапазона", msg)
        self.assertEqual(get_cursor_pos(state), (0, 0))

    def test_delete_current_line(self):
        state = init_from_grid(["one", "two", "three"])
        run_ex(state, "d")
        self.assertEqual(get_grid_text(state), ["two", "three"])

    def test_delete_range(self):
        state = init_from_grid(["one", "two", "three", "four"])
        run_ex(state, "2,3d")
        self.assertEqual(get_grid_text(state), ["one", "four"])

    def test_delete_all_leaves_one_empty_line(self):
        state = init_from_grid(["one", "two"])
        run_ex(state, "%d")
        self.assertEqual(get_grid_text(state), [""])

    def test_delete_undo(self):
        state = init_from_grid(["one", "two", "three"])
        run_ex(state, "2,3d")
        process_key(state, "u")
        self.assertEqual(get_grid_text(state), ["one", "two", "three"])

    def test_copy_current_line_below(self):
        state = init_from_grid(["copy me", "next"])
        ok, _ = run_ex(state, "t.")
        self.assertTrue(ok)
        self.assertEqual(get_grid_text(state), ["copy me", "copy me", "next"])
        self.assertEqual(get_cursor_pos(state)[1], 1)

    def test_copy_range_to_dollar(self):
        state = init_from_grid(["a", "b", "c"])
        run_ex(state, "1,2t$")
        self.assertEqual(get_grid_text(state), ["a", "b", "c", "a", "b"])

    def test_copy_undo(self):
        state = init_from_grid(["copy me"])
        run_ex(state, "t.")
        process_key(state, "u")
        self.assertEqual(get_grid_text(state), ["copy me"])


class VimExNormalTests(unittest.TestCase):
    def test_normal_range_deletes_first_char_each_line(self):
        state = init_from_grid(["abc", "def", "ghi"])
        ok, _ = run_ex(state, "1,2normal x")
        self.assertTrue(ok)
        self.assertEqual(get_grid_text(state), ["bc", "ef", "ghi"])

    def test_normal_whole_buffer(self):
        state = init_from_grid(["abc", "def"])
        run_ex(state, "%normal x")
        self.assertEqual(get_grid_text(state), ["bc", "ef"])

    def test_normal_insert_auto_escape(self):
        state = init_from_grid(["one", "two"])
        ok, _ = run_ex(state, "%normal iX")
        self.assertTrue(ok)
        self.assertEqual(get_grid_text(state), ["Xone", "Xtwo"])
        self.assertEqual(get_mode(state), "NORMAL")

    def test_normal_undo_reverts_whole_command(self):
        state = init_from_grid(["abc", "def", "ghi"])
        run_ex(state, "%normal x")
        self.assertEqual(get_grid_text(state), ["bc", "ef", "hi"])
        process_key(state, "u")
        self.assertEqual(get_grid_text(state), ["abc", "def", "ghi"])

    def test_normal_without_keys_is_noop(self):
        state = init_from_grid(["abc"])
        ok, _ = run_ex(state, "normal")
        self.assertTrue(ok)
        self.assertEqual(get_grid_text(state), ["abc"])


class VimExCompatibilityTests(unittest.TestCase):
    def test_unknown_and_lesson_commands_are_not_consumed(self):
        state = init_from_grid(["hello"])
        for cmd in ("sp", "vsp", "tabnew", "q", "help", "keyboard", "w"):
            with self.subTest(cmd=cmd):
                ok, _ = run_ex(state, cmd)
                self.assertFalse(ok)

    def test_empty_command_is_not_consumed(self):
        state = init_from_grid(["hello"])
        self.assertFalse(run_ex(state, "")[0])
        self.assertFalse(run_ex(state, "   ")[0])

    def test_leading_colon_is_accepted(self):
        state = init_from_grid(["vim"])
        ok, _ = run_ex(state, ":s/vim/VIM/")
        self.assertTrue(ok)
        self.assertEqual(get_grid_text(state), ["VIM"])


if __name__ == "__main__":
    unittest.main()
