"""Старт кабины: окно показывается один раз и сразу в итоговой геометрии.

Пилот видел, что при запуске окно рисовалось несколько раз: сначала обычным,
потом шире (подгонка под содержимое через 800 мс), потом развёрнутым
(сохранённое состояние «zoomed» применялось через after(10) уже после показа).
Теперь кабина скрыта до конца сборки, разворот и подгонка делаются до показа.
"""
import os
import tempfile
import time
import tkinter as tk
from pathlib import Path

import pytest


def _pump(app, seconds):
    t0 = time.time()
    while time.time() - t0 < seconds:
        app.update()
        time.sleep(0.01)


def _start(geometry):
    from stamina import pilots
    tmp = tempfile.mkdtemp()
    pilots.reset_root(Path(tmp))
    os.environ["APPDATA"] = tmp
    _pid = pilots.create("StartProbe")
    pilots.activate(_pid["id"] if isinstance(_pid, dict) else _pid)
    d = pilots.load_app()
    d["geometry"] = geometry
    pilots.save_app(d)
    from stamina.cockpit import Cockpit
    from stamina.english import screen as scr_mod
    from stamina.english.pages_main import ScannerPage
    from stamina.english.pages_sets_split import SetsScannerSplit

    counts = {"EnglishScreen": 0, "SetsScannerSplit": 0, "ScannerPage": 0, "Cockpit": 0}
    saved = []

    def wrap(cls, name):
        orig = cls.__init__
        saved.append((cls, orig))

        def init(self, *a, **k):
            counts[name] += 1
            return orig(self, *a, **k)
        cls.__init__ = init

    wrap(Cockpit, "Cockpit")
    wrap(scr_mod.EnglishScreen, "EnglishScreen")
    wrap(SetsScannerSplit, "SetsScannerSplit")
    wrap(ScannerPage, "ScannerPage")
    try:
        app = Cockpit()
    except tk.TclError:
        pytest.skip("нет дисплея")
    try:
        app.guide.stop()
    except Exception:
        pass
    events = []
    app.bind("<Map>", lambda e: events.append(("map", app.state(), app.winfo_width(), app.winfo_height()))
             if e.widget is app else None, add="+")
    app.bind("<Configure>", lambda e: events.append(("cfg", app.state(), app.winfo_width(), app.winfo_height()))
             if e.widget is app else None, add="+")
    return app, counts, events, saved


@pytest.mark.parametrize("geometry", ["", "1300x760+40+40", "zoomed"])
def test_startup_shows_window_once_in_final_geometry(geometry):
    old = os.environ.get("APPDATA")
    try:
        if geometry == "zoomed":
            try:
                _probe = tk.Tk()
                _probe.withdraw()
                try:
                    _probe.state("zoomed")
                finally:
                    _probe.destroy()
            except tk.TclError:
                pytest.skip("оконный менеджер не умеет zoomed")
        app, counts, events, saved = _start(geometry)
        try:
            _pump(app, 2.5)          # пережидаем bootstrap, подгонку 800 мс и первые Configure
            maps = [e for e in events if e[0] == "map"]
            assert len(maps) == 1, f"окно показано {len(maps)} раз: {events}"
            shown = maps[0]
            if geometry == "zoomed":
                assert shown[1] == "zoomed", f"первый показ не развёрнутый: {events}"
            first_map = events.index(shown)
            # Configure до показа (на X11 у скрытого окна state() даёт iconic) не в счёт
            later = [e for e in events[first_map:] if e[0] == "cfg"]
            changed = [e for e in later if (e[2], e[3], e[1]) != (shown[2], shown[3], shown[1])]
            assert not changed, f"после показа геометрия менялась: {events}"

            app.show("english")
            scr = app.screens["english"]
            t0 = time.time()
            while not scr._built and time.time() - t0 < 90:     # словарь грузится в фоне; на медленном CI дольше 1,5 с
                _pump(app, 0.1)
            assert scr._built, "отсек английского не собрался"
            scr.show("sets")
            _pump(app, 1.5)
            assert counts["Cockpit"] == 1, counts
            assert counts["EnglishScreen"] == 1, counts
            assert counts["SetsScannerSplit"] == 1, counts
            assert counts["ScannerPage"] == 1, counts
        finally:
            for cls, orig in saved:
                cls.__init__ = orig
            app.destroy()
    finally:
        if old is None:
            os.environ.pop("APPDATA", None)
        else:
            os.environ["APPDATA"] = old
