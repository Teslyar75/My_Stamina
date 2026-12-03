"""Курсовые команды чистого VIM-движка: insert, case, objects, search."""

import unittest

from stamina.lounge.vim_engine import (
    get_cursor_pos,
    get_grid_text,
    get_mode,
    init_from_grid,
    process_insert_char,
    process_key,
    process_special_key,
    word_under_cursor,
)


def _state(grid, x=0, y=0):
    state = init_from_grid(grid)
    state.cursor_x, state.cursor_y = x, y
    return state


def _feed(state, tokens):
    for token in tokens:
        if token == "esc":
            process_special_key(state, "escape")
        elif token.startswith("ctrl+"):
            process_key(state, token[5:], ctrl=True)
        else:
            process_key(state, token)


class InsertShortcutTests(unittest.TestCase):
    def test_A_appends_at_end_of_line(self):
        state = _state(["hello"])
        process_key(state, "A")
        self.assertEqual(get_mode(state), "INSERT")
        self.assertEqual(get_cursor_pos(state), (5, 0))
        process_insert_char(state, "!")
        process_special_key(state, "escape")
        self.assertEqual(get_grid_text(state), ["hello!"])

    def test_I_inserts_before_first_nonblank(self):
        state = _state(["   indented"])
        process_key(state, "I")
        self.assertEqual(get_mode(state), "INSERT")
        self.assertEqual(get_cursor_pos(state), (3, 0))
        process_insert_char(state, "X")
        process_special_key(state, "escape")
        self.assertEqual(get_grid_text(state), ["   Xindented"])

    def test_s_deletes_char_and_enters_insert(self):
        state = _state(["abc"])
        process_key(state, "s")
        self.assertEqual(get_mode(state), "INSERT")
        process_insert_char(state, "X")
        process_special_key(state, "escape")
        self.assertEqual(get_grid_text(state), ["Xbc"])

    def test_s_with_count_deletes_several_chars(self):
        state = _state(["abcdef"], x=1)
        _feed(state, ["3", "s"])
        self.assertEqual(get_mode(state), "INSERT")
        process_insert_char(state, "X")
        process_special_key(state, "escape")
        self.assertEqual(get_grid_text(state), ["aXef"])

    def test_S_clears_line_but_keeps_indent(self):
        state = _state(["    hello"])
        process_key(state, "S")
        self.assertEqual(get_mode(state), "INSERT")
        self.assertEqual(get_cursor_pos(state), (4, 0))
        process_insert_char(state, "n")
        process_special_key(state, "escape")
        self.assertEqual(get_grid_text(state), ["    n"])


class JoinTests(unittest.TestCase):
    def test_J_joins_with_one_space_and_strips_indent(self):
        state = _state(["one", "   two"])
        process_key(state, "J")
        self.assertEqual(get_grid_text(state), ["one two"])

    def test_J_with_count_joins_several_lines(self):
        state = _state(["a", "  b", "c"])
        _feed(state, ["3", "J"])
        self.assertEqual(get_grid_text(state), ["a b c"])

    def test_J_strips_trailing_space_of_current_line(self):
        state = _state(["one   ", "  two"])
        process_key(state, "J")
        self.assertEqual(get_grid_text(state), ["one two"])


class CaseOperatorTests(unittest.TestCase):
    def test_gU_motion_uppercases_word(self):
        state = _state(["hello world"])
        _feed(state, ["g", "U", "w"])
        self.assertEqual(get_grid_text(state), ["HELLO world"])

    def test_gU_text_object_uppercases_inner_word(self):
        state = _state(["hello world"])
        _feed(state, ["g", "U", "i", "w"])
        self.assertEqual(get_grid_text(state), ["HELLO world"])

    def test_guu_lowercases_line(self):
        state = _state(["MiXeD Case"])
        _feed(state, ["g", "u", "u"])
        self.assertEqual(get_grid_text(state), ["mixed case"])

    def test_g_tilde_swaps_case_of_line(self):
        state = _state(["AbC dEf"])
        _feed(state, ["g", "~", "~"])
        self.assertEqual(get_grid_text(state), ["aBc DeF"])

    def test_gU_line_operator_uses_count(self):
        state = _state(["a", "b", "c"])
        _feed(state, ["2", "g", "U", "U"])
        self.assertEqual(get_grid_text(state), ["A", "B", "c"])

    def test_gU_motion_uses_count(self):
        state = _state(["ab cd ef"])
        _feed(state, ["2", "g", "U", "w"])
        self.assertEqual(get_grid_text(state), ["AB CD ef"])

    def test_visual_U_uppercases_selection(self):
        state = _state(["hello world"])
        _feed(state, ["v", "l", "l", "l", "l", "U"])
        self.assertEqual(get_grid_text(state), ["HELLO world"])
        self.assertEqual(get_mode(state), "NORMAL")

    def test_visual_u_lowercases_selection(self):
        state = _state(["HELLO world"])
        _feed(state, ["v", "l", "l", "l", "l", "u"])
        self.assertEqual(get_grid_text(state), ["hello world"])

    def test_visual_tilde_swaps_case_of_selection(self):
        state = _state(["AbC def"])
        _feed(state, ["v", "l", "l", "~"])
        self.assertEqual(get_grid_text(state), ["aBc def"])


class NumberChangeTests(unittest.TestCase):
    def test_ctrl_a_increments_number_to_the_right(self):
        state = _state(["count 41"])
        process_key(state, "a", ctrl=True)
        self.assertEqual(get_grid_text(state), ["count 42"])

    def test_ctrl_a_uses_count(self):
        state = _state(["42"])
        _feed(state, ["5", "ctrl+a"])
        self.assertEqual(get_grid_text(state), ["47"])

    def test_ctrl_x_decrements_number(self):
        state = _state(["10"])
        process_key(state, "x", ctrl=True)
        self.assertEqual(get_grid_text(state), ["9"])


class TextObjectTests(unittest.TestCase):
    def test_di_quote_deletes_inner_text(self):
        state = _state(['say "hello world" now'], x=5)
        _feed(state, ["d", "i", '"'])
        self.assertEqual(get_grid_text(state), ['say "" now'])

    def test_da_quote_deletes_quotes_too(self):
        state = _state(['say "hello world" now'], x=5)
        _feed(state, ["d", "a", '"'])
        self.assertEqual(get_grid_text(state), ["say  now"])

    def test_di_single_quote(self):
        state = _state(["x 'abc' y"], x=3)
        _feed(state, ["d", "i", "'"])
        self.assertEqual(get_grid_text(state), ["x '' y"])

    def test_di_paren_alias(self):
        state = _state(["call(one two)end"], x=6)
        _feed(state, ["d", "i", "b"])
        self.assertEqual(get_grid_text(state), ["call()end"])

    def test_da_brace_alias(self):
        state = _state(["{inner}"], x=2)
        _feed(state, ["d", "a", "B"])
        self.assertEqual(get_grid_text(state), [""])

    def test_di_bracket(self):
        state = _state(["list[item]"], x=6)
        _feed(state, ["d", "i", "["])
        self.assertEqual(get_grid_text(state), ["list[]"])

    def test_dip_deletes_paragraph(self):
        state = _state(["one", "two", "", "three"])
        _feed(state, ["d", "i", "p"])
        self.assertEqual(get_grid_text(state), ["", "three"])

    def test_dap_deletes_paragraph_with_blank_line(self):
        state = _state(["one", "two", "", "three"])
        _feed(state, ["d", "a", "p"])
        self.assertEqual(get_grid_text(state), ["three"])

    def test_yank_inner_quote_fills_register(self):
        state = _state(['say "hello" now'], x=5)
        _feed(state, ["y", "i", '"'])
        self.assertEqual(state.registers['"'], ["hello"])

    def test_visual_text_object_selects_inner_quote(self):
        state = _state(['say "hello" now'], x=5)
        _feed(state, ["v", "i", '"', "d"])
        self.assertEqual(get_grid_text(state), ['say "" now'])


class SearchWordTests(unittest.TestCase):
    def test_star_searches_forward_and_sets_pattern(self):
        state = _state(["foo bar foo baz foo"])
        process_key(state, "*")
        self.assertEqual(state.search_pattern, "foo")
        self.assertEqual(get_cursor_pos(state), (8, 0))

    def test_hash_searches_backward(self):
        state = _state(["foo bar foo baz foo"], x=16)
        process_key(state, "#")
        self.assertEqual(state.search_pattern, "foo")
        self.assertEqual(get_cursor_pos(state), (8, 0))

    def test_n_and_N_repeat_search(self):
        state = _state(["foo bar foo baz foo"])
        process_key(state, "*")
        process_key(state, "n")
        self.assertEqual(get_cursor_pos(state), (16, 0))
        process_key(state, "N")
        self.assertEqual(get_cursor_pos(state), (8, 0))

    def test_word_under_cursor(self):
        state = _state(["hello world"], x=2)
        self.assertEqual(word_under_cursor(state), "hello")


class MotionTests(unittest.TestCase):
    def test_WORD_motions_use_whitespace_only(self):
        state = _state(["foo.bar baz-qux  end"])
        process_key(state, "W")
        self.assertEqual(get_cursor_pos(state), (8, 0))
        process_key(state, "E")
        self.assertEqual(get_cursor_pos(state), (14, 0))
        process_key(state, "B")
        self.assertEqual(get_cursor_pos(state), (8, 0))

    def test_WORD_motion_uses_count(self):
        state = _state(["foo.bar baz-qux  end"])
        _feed(state, ["2", "W"])
        self.assertEqual(get_cursor_pos(state), (17, 0))

    def test_screen_top_middle_bottom(self):
        state = _state(["a", "b", "c", "d", "e"])
        process_key(state, "H")
        self.assertEqual(get_cursor_pos(state), (0, 0))
        process_key(state, "M")
        self.assertEqual(get_cursor_pos(state), (0, 2))
        process_key(state, "L")
        self.assertEqual(get_cursor_pos(state), (0, 4))

    def test_paragraph_motions(self):
        state = _state(["a", "b", "", "c", "d"])
        process_key(state, "}")
        self.assertEqual(get_cursor_pos(state), (0, 2))
        process_key(state, "}")
        self.assertEqual(get_cursor_pos(state), (0, 4))
        process_key(state, "{")
        self.assertEqual(get_cursor_pos(state), (0, 2))

    def test_dW_deletes_WORD(self):
        state = _state(["foo.bar baz"])
        _feed(state, ["d", "W"])
        self.assertEqual(get_grid_text(state), ["baz"])

    def test_d_paragraph_operator(self):
        state = _state(["a", "b", "", "c"])
        _feed(state, ["d", "}"])
        self.assertEqual(get_grid_text(state), ["", "c"])


class SaveTests(unittest.TestCase):
    def test_ZZ_marks_state_saved(self):
        state = _state(["hello"])
        self.assertFalse(state.saved)
        _feed(state, ["Z", "Z"])
        self.assertTrue(state.saved)
        self.assertEqual(get_grid_text(state), ["hello"])

    def test_single_Z_does_not_save(self):
        state = _state(["hello"])
        _feed(state, ["Z", "j"])
        self.assertFalse(state.saved)


if __name__ == "__main__":
    unittest.main()
