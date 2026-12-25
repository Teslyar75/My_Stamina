"""Отсек «Английский» открывается с любым сохранённым набором и показывает содержимое на каждой вкладке.

Пилот открыл «Иностранные языки › Английский»: вкладки были, а под ними чёрная пустота. Причина —
в english.json лежал current_set="cefr-a1" (его пишет вкладка CEFR хаба «Наборы»), и сборка страницы
наборов падала с StopIteration; исключение глоталось в after-колбэке, а отсек оставался без тела.
"""
import os
import tempfile
import time
import tkinter as tk
from pathlib import Path

import pytest

SUBS = ["overview", "lessons", "sets", "practice", "review", "warehouse", "book", "lists", "log", "settings", "grammar"]


def _app(current_set):
    from stamina import pilots
    tmp = tempfile.mkdtemp()
    pilots.reset_root(Path(tmp))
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


def _visible_content(page):
    """Показанные потомки страницы с реальной высотой (пустой хаб с одними вкладками не в счёт)."""
    out = []

    def walk(w, depth):
        for c in w.winfo_children():
            if c.winfo_ismapped() and c.winfo_height() > 20 and c.winfo_width() > 20:
                out.append(c)
                if depth < 6:
                    walk(c, depth + 1)
    walk(page, 0)
    return out


@pytest.mark.parametrize("current_set", [None, "top-3000", "cefr-a1", "cefr-c2", "набор-которого-нет"])
def test_english_opens_and_every_subtab_has_content(current_set):
    old = os.environ.get("APPDATA")
    app = _app(current_set)
    try:
        app.show("english")
        scr = app.screens["english"]
        if current_set is not None:         # так лежит в english.json пилота; сборка идёт после загрузки словаря
            scr.progress.settings["current_set"] = current_set
        t0 = time.time()
        while not scr._built and time.time() - t0 < 90:
            _pump(app, 0.1)
        assert scr._built, "отсек английского не собрался (в окне только вкладки)"
        _pump(app, 1.0)
        assert scr.current == "overview", scr.current
        assert len(_visible_content(scr.pages["overview"])) >= 3, "вкладка по умолчанию пустая"
        for name in SUBS[1:]:
            scr.show(name)
            _pump(app, 0.8)
            page = scr.pages[name]
            assert page.winfo_ismapped(), f"вкладка {name} не показана"
            assert len(_visible_content(page)) >= 3, f"вкладка {name} пустая"
        hub = scr.pages["sets"]
        scr.show("sets")
        for tab in ("std", "cefr", "verbs", "book"):
            hub.show_tab(tab)
            _pump(app, 0.8)
            assert len(_visible_content(hub.pages[tab])) >= 3, f"вкладка хаба {tab} пустая"
    finally:
        app.destroy()
        if old is None:
            os.environ.pop("APPDATA", None)
        else:
            os.environ["APPDATA"] = old
