"""Тесты CEFR-уровней и тематического набора dev-interview."""
import os
import tempfile
import time
import tkinter as tk

import pytest

from stamina import pilots

# английский и четыре языка на том же экране
_LANGS = ("en", "de", "fr", "it", "es")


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


def _wait_built(app, scr, what: str) -> None:
    if not scr._built:
        t0 = time.time()
        while not scr._built and time.time() - t0 < 90:
            _pump(app, 0.1)
    assert scr._built, f"{what} не собрался"


def _open_lang(app, code: str):
    """Экран языка: английский — свой отсек, остальные — тот же экран из сетки языков."""
    if code == "en":
        app.show("english")
        scr = app.screens["english"]
        _wait_built(app, scr, "отсек английского")
        return scr
    app.show("languages")
    ls = app.screens["languages"]
    ls._select_language(code)
    scr = ls.lang_screen
    assert scr is not None, f"экран {code} не открылся"
    _wait_built(app, scr, f"экран {code}")
    return scr


def test_cefr_levels_stay_on_cefr(monkeypatch):
    monkeypatch.setattr(pilots, "is_captain", lambda *a, **k: True)
    app = _app("cefr-a1")
    try:
        for code in _LANGS:
            scr = _open_lang(app, code)
            _pump(app, 0.4)
            scr.show("sets")
            hub = scr.pages["sets"]
            hub.show_tab("cefr")
            _pump(app, 0.4)
            pack = hub.cefr.cefr
            seen = []
            for lv in pack.available():
                hub.cefr.select(lv)
                _pump(app, 0.3)
                assert hub.current == "cefr", f"{code}: hub.current={hub.current} для уровня {lv}"
                assert hub.cefr.level == lv, f"{code}: уровень {hub.cefr.level}, ожидался {lv}"
                expected_set = pack.SET_ID[lv]
                assert hub.cefr.scanner_split.f["set"] == expected_set, (
                    f"{code}: набор {hub.cefr.scanner_split.f['set']}, ожидался {expected_set} для {lv}"
                )
                words = scr.vocab.in_set(expected_set)
                assert words, f"{code}: уровень {lv} открылся пустым"
                seen.append(frozenset(w["slug"] for w in words))
            assert len(set(seen)) == len(seen), f"{code}: у разных уровней одинаковый список"
    finally:
        app.destroy()


def test_dev_interview_returns_all_579_words():
    app = _app("dev-interview")
    try:
        app.show("english")
        scr = app.screens["english"]
        _wait_built(app, scr, "отсек английского")
        _pump(app, 1.0)

        words = scr.vocab.in_set("dev-interview")
        assert len(words) == 579, f"ожидалось 579 слов в dev-interview, получено {len(words)}"
    finally:
        app.destroy()
