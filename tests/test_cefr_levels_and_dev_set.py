"""Тесты CEFR-уровней и тематического набора dev-interview."""
import os
import tempfile
import time
import tkinter as tk

import pytest

from stamina.english import cefr
from stamina import pilots


def _app(current_set=None):
    tmp = tempfile.mkdtemp()
    pilots.reset_root(tmp)
    os.environ["APPDATA"] = tmp
    from stamina.cockpit import Cockpit
    try:
        app = Cockpit()
    except tk.TclError:
        pytest.skip("нет дисплея")
    try:
        app.guide.stop()
    except Exception:
        pass
    return app


def _pump(app, seconds):
    t0 = time.time()
    while time.time() - t0 < seconds:
        app.update()
        time.sleep(0.01)


def test_cefr_levels_stay_on_cefr(monkeypatch):
    monkeypatch.setattr(pilots, "is_captain", lambda *a, **k: True)
    app = _app("cefr-a1")
    try:
        app.show("english")
        scr = app.screens["english"]
        if not scr._built:
            t0 = time.time()
            while not scr._built and time.time() - t0 < 90:
                _pump(app, 0.1)
        assert scr._built, "отсек английского не собрался"
        _pump(app, 1.0)

        scr.show("sets")
        hub = scr.pages["sets"]
        hub.show_tab("cefr")
        _pump(app, 0.6)

        for lv in cefr.available():
            hub.cefr.select(lv)
            _pump(app, 0.6)
            assert hub.current == "cefr", f"hub.current={hub.current} для уровня {lv}"
            assert hub.cefr.level == lv, f"hub.cefr.level={hub.cefr.level}, ожидался {lv}"
            expected_set = cefr.SET_ID[lv]
            assert hub.cefr.scanner_split.f["set"] == expected_set, (
                f"scanner_split.f[set]={hub.cefr.scanner_split.f['set']}, ожидался {expected_set} для {lv}"
            )
    finally:
        app.destroy()


def test_dev_interview_returns_all_579_words():
    app = _app("dev-interview")
    try:
        app.show("english")
        scr = app.screens["english"]
        if not scr._built:
            t0 = time.time()
            while not scr._built and time.time() - t0 < 90:
                _pump(app, 0.1)
        assert scr._built, "отсек английского не собрался"
        _pump(app, 1.0)

        words = scr.vocab.in_set("dev-interview")
        assert len(words) == 579, f"ожидалось 579 слов в dev-interview, получено {len(words)}"
    finally:
        app.destroy()
