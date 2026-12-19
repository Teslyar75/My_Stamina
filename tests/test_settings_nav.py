"""Настройки: длинная панель прокручивается полосой и с клавиатуры."""
from __future__ import annotations

import os
import tempfile
import tkinter as tk
import unittest
from pathlib import Path
from unittest import mock

from stamina import pilots, wheel_router


class _Store:
    def __init__(self):
        self.settings = {}

    def save_settings(self):
        pass


class SettingsScrollTest(unittest.TestCase):
    def setUp(self):
        wheel_router._INSTALLED.clear()
        self._tmp = tempfile.TemporaryDirectory()
        self._env = mock.patch.dict(os.environ, {"STAMINA_PILOT_DIR": ""})
        self._env.start()
        os.environ.pop("STAMINA_PILOT_DIR", None)
        pilots.reset_root(Path(self._tmp.name))
        try:
            self.root = tk.Tk()
        except tk.TclError:
            self.skipTest("нет дисплея")
        self.root.geometry("1024x600")
        from stamina.screens import SettingsScreen
        self.app = mock.Mock(store=_Store(), _alt_view=None)
        self.scr = SettingsScreen(self.root, self.app)
        self.scr.pack(fill=tk.BOTH, expand=True)
        self.root.update()

    def tearDown(self):
        self.root.destroy()
        self._env.stop()
        self._tmp.cleanup()
        pilots.reset_root()
        wheel_router._INSTALLED.clear()

    def _key(self, ks, state=0x4):
        return type("E", (), {"keysym": ks, "state": state})()

    def test_each_tab_has_scroll(self):
        for key in ("systems", "more", "skins", "crew"):
            self.assertIn(key, self.scr.tab_sf)
            self.assertIs(self.scr.tab_sf[key].inner, self.scr.tabs[key][1])

    def test_long_tab_scrolls_with_bar(self):
        """На 1024×600 «ЕЩЁ» выше окна — раньше нижние строки были недоступны."""
        self.scr.show_tab("more")
        self.root.update()
        sf = self.scr.tab_sf["more"]
        self.assertGreater(sf.inner.winfo_reqheight(), sf.canvas.winfo_height())
        self.assertTrue(sf.bar.winfo_manager())

    def test_short_tab_has_no_bar(self):
        self.scr.show_tab("crew")
        self.root.update()
        sf = self.scr.tab_sf["crew"]
        self.assertFalse(sf.bar.winfo_manager())

    def test_ctrl_page_keys_scroll(self):
        self.scr.show_tab("more")
        self.root.update()
        sf = self.scr.tab_sf["more"]
        self.assertEqual(sf.canvas.yview()[0], 0.0)
        self.scr.on_key(self._key("End"))
        self.root.update()
        self.assertGreater(sf.canvas.yview()[0], 0.0)
        self.scr.on_key(self._key("Home"))
        self.root.update()
        self.assertEqual(sf.canvas.yview()[0], 0.0)

    def test_plain_keys_ignored(self):
        self.scr.show_tab("more")
        self.root.update()
        sf = self.scr.tab_sf["more"]
        self.scr.on_key(self._key("End", state=0))
        self.root.update()
        self.assertEqual(sf.canvas.yview()[0], 0.0)

