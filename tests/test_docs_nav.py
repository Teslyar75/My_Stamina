"""Документы: список листается с клавиатуры, Ctrl+F — поиск, Enter — открыть."""
import os
import tempfile
import tkinter as tk
import unittest
from pathlib import Path
from unittest import mock

from stamina import pilots


def _key(ks, state=0, widget=None):
    return type("E", (), {"keysym": ks, "state": state, "char": "", "widget": widget})()


class DocsNavTest(unittest.TestCase):
    def setUp(self):
        self._tmp = tempfile.TemporaryDirectory()
        self._env = mock.patch.dict(os.environ, {"STAMINA_PILOT_DIR": ""})
        self._env.start()
        os.environ.pop("STAMINA_PILOT_DIR", None)
        pilots.reset_root(Path(self._tmp.name))
        try:
            self.root = tk.Tk()
        except tk.TclError:
            self.skipTest("нет дисплея")
        self.root.withdraw()
        from stamina.docs_screen import DocsScreen
        self.scr = DocsScreen(self.root, mock.Mock(store=None))
        self.scr.new_doc()

    def tearDown(self):
        self.root.destroy()
        self._env.stop()
        self._tmp.cleanup()
        pilots.reset_root()

    def _add(self, title):
        self.scr.new_doc()
        self.scr.title_var.set(title)
        self.scr.text.insert("1.0", "текст " + title)
        self.scr.save_now()

    def test_down_opens_next(self):
        for t in ("А", "Б", "В"):
            self._add(t)
        self.scr.refresh()
        self.scr.listbox.selection_clear(0, tk.END)
        self.scr.on_key(_key("Down", 0x4))
        self.assertEqual(self.scr.listbox.curselection(), (0,))
        self.assertTrue(self.scr.doc and self.scr.doc.title)

    def test_up_wraps_to_last(self):
        for t in ("А", "Б", "В"):
            self._add(t)
        self.scr.refresh()
        self.scr.listbox.selection_clear(0, tk.END)
        self.scr.on_key(_key("Up", 0x4))
        self.assertEqual(self.scr.listbox.curselection(), (2,))

    def test_down_clamps_at_end(self):
        for t in ("А", "Б"):
            self._add(t)
        self.scr.refresh()
        for _ in range(5):
            self.scr.on_key(_key("Down", 0x4))
        self.assertEqual(self.scr.listbox.curselection(), (1,))

    def test_page_keys_jump_ten(self):
        for i in range(14):
            self._add("Д%d" % i)
        self.scr.refresh()
        self.scr.listbox.selection_clear(0, tk.END)
        self.scr.on_key(_key("Next", 0x4))
        self.assertEqual(self.scr.listbox.curselection(), (9,))
        self.scr.on_key(_key("Prior", 0x4))
        self.assertEqual(self.scr.listbox.curselection(), (0,))

    def test_ctrl_f_focuses_search(self):
        seen = []
        self.scr.search_entry.focus_set = lambda: seen.append("search")
        self.assertTrue(self.scr._docs_list_key(_key("f", 0x4)))
        self.assertEqual(seen, ["search"])

    def test_enter_in_list_opens_and_plain_keys_pass(self):
        self._add("А")
        self.scr.refresh()
        self.scr.listbox.selection_set(0)
        self.assertFalse(self.scr._docs_list_key(_key("a")))
        self.assertTrue(self.scr._docs_list_key(_key("Return", 0, self.scr.listbox)))

    def test_empty_list_is_harmless(self):
        self.scr.refresh()
        self.assertTrue(self.scr._docs_list_key(_key("Down", 0x4)))
        self.assertEqual(self.scr.status.cget("text")[:6], "Список")

