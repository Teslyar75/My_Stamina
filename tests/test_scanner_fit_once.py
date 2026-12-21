"""Подгонка сканера при изменении ширины/высоты окна: один проход, без вложенных вызовов.

Пилот видел, как при сужении окна сканер рисуется дважды (два «Сканер объекта», два «Канал связи»
со смещением) и дёргается при каждом шаге. Причина: _fill зовёт update_idletasks(), тот отдаёт
отложенные задачи, среди них снова _fit_normal, и вложенная подгонка перестраивала раскладку
поверх недоделанной внешней (а в худшем случае крутилась без конца).
"""
import os
import tempfile
import time
import tkinter as tk
from pathlib import Path

import pytest


def _app():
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


def _scanner(app):
    scr = app.screens["english"]
    t0 = time.time()
    while not getattr(scr, "_built", True) and time.time() - t0 < 60:
        _pump(app, 0.1)
    scr.show("sets")
    _pump(app, 1.5)
    return scr.pages["sets"].standard.scanner


def _rect(w):
    return (w.winfo_rootx(), w.winfo_rooty(), w.winfo_rootx() + w.winfo_width(), w.winfo_rooty() + w.winfo_height())


def test_fit_is_not_reentrant_and_settles_after_resize_burst():
    from stamina.english.pages_main import ScannerPage
    old = os.environ.get("APPDATA")
    stats = {"depth": 0, "max_depth": 0, "fits": 0, "fills": 0}
    orig_fit, orig_fill = ScannerPage._fit_normal, ScannerPage._fill_impl

    def fit(self, *a, **k):
        stats["fits"] += 1
        return orig_fit(self, *a, **k)

    def fill(self, *a, **k):
        stats["fills"] += 1
        stats["depth"] += 1
        stats["max_depth"] = max(stats["max_depth"], stats["depth"])
        try:
            return orig_fill(self, *a, **k)
        finally:
            stats["depth"] -= 1

    ScannerPage._fit_normal, ScannerPage._fill_impl = fit, fill
    app = _app()
    try:
        app.show("english")
        sc = _scanner(app)
        mw, mh = app.minsize()
        app.state("normal")
        # «перетаскивание»: много быстрых изменений ширины, события обрабатываются пачками
        stats.update(fits=0, fills=0, max_depth=0)
        w = max(mw + 300, 1400)
        for step in range(24):
            app.geometry(f"{max(mw, w - step * 25)}x{max(mh, 760)}+0+0")
            if step % 6 == 5:
                app.update()
        _pump(app, 1.5)
        assert stats["max_depth"] <= 1, f"вложенная подгонка сканера: глубина {stats['max_depth']}"
        settled = stats["fills"]
        assert settled <= 12, f"подгонок слишком много для одной серии изменений: {settled}"
        _pump(app, 1.5)
        assert stats["fills"] == settled, "подгонка не успокоилась: идёт без изменений геометрии"
        # результат один и тот же при повторной подгонке: раскладка не «плавает»
        a0, b0 = _rect(sc.scan_panel), _rect(sc.chan)
        k0 = sc._k
        sc._fit_normal(force=True)
        _pump(app, 0.5)
        assert (_rect(sc.scan_panel), _rect(sc.chan)) == (a0, b0), f"повторная подгонка сдвинула панели: k {k0:.2f} -> {sc._k:.2f}, {a0} {b0} -> {_rect(sc.scan_panel)} {_rect(sc.chan)}"
        # панели не наезжают друг на друга
        assert a0[3] <= b0[1] + 1, f"панели сканера перекрываются: {a0} {b0}"
    finally:
        ScannerPage._fit_normal, ScannerPage._fill_impl = orig_fit, orig_fill
        try:
            app.destroy()
        finally:
            if old is None:
                os.environ.pop("APPDATA", None)
            else:
                os.environ["APPDATA"] = old


def test_only_current_hub_tab_is_on_screen():
    """«Наборы»: вкладки больше не лежат стопкой — на экране ровно один сканер, нижний не просвечивает."""
    from stamina.english.pages_main import ScannerPage
    old = os.environ.get("APPDATA")
    app = _app()
    try:
        app.show("english")
        _scanner(app)
        hub = app.screens["english"].pages["sets"]

        def viewable():
            out, stack = [], [hub]
            while stack:
                w = stack.pop()
                stack.extend(w.winfo_children())
                if isinstance(w, ScannerPage) and w.winfo_viewable():
                    out.append(w)
            return out

        assert len(viewable()) == 1
        for tab, expect in (("cefr", 1), ("std", 1), ("verbs", 0), ("book", 0), ("cefr", 1), ("std", 1)):
            hub.show_tab(tab)
            _pump(app, 0.8)
            assert len(viewable()) == expect, f"вкладка {tab}: сканеров на экране {len(viewable())}, ждали {expect}"
            on_screen = [k for k, h in hub.pages.items() if h.winfo_viewable()]
            assert on_screen == [tab], f"на экране лишние вкладки: {on_screen}"
        # при сужении окна лишней копии не появляется
        mw, mh = app.minsize()
        app.state("normal")
        app.geometry(f"{mw}x{max(mh, 760)}+0+0")
        _pump(app, 1.5)
        assert len(viewable()) == 1
    finally:
        try:
            app.destroy()
        finally:
            if old is None:
                os.environ.pop("APPDATA", None)
            else:
                os.environ["APPDATA"] = old

def test_focus_enter_exit_and_narrowing_keep_one_scanner():
    """Режим O (фокус): вход, выход и сужение окна не создают второй сканер и не оставляют вторую раскладку."""
    from stamina.english.pages_main import ScannerPage
    old = os.environ.get("APPDATA")
    app = _app()
    try:
        app.show("english")
        sc = _scanner(app)
        scr = app.screens["english"]
        hub = scr.pages["sets"]
        split = hub.standard

        def pages(root):
            out, stack = [], [root]
            while stack:
                w = stack.pop()
                stack.extend(w.winfo_children())
                if isinstance(w, ScannerPage):
                    out.append(w)
            return out

        def panels():
            return [c for c in sc.sf.inner.winfo_children()
                    if type(c).__name__ == "HudPanel" and c.winfo_manager()]

        def check(tag):
            allp = pages(scr)
            assert len(allp) == 1, f"{tag}: экземпляров сканера {len(allp)}"
            assert allp[0] is sc, f"{tag}: сканер пересоздан"
            assert sum(1 for p in allp if p.winfo_viewable()) == 1, f"{tag}: на экране не один сканер"
            titles = [getattr(p, "title", "") for p in panels()]
            assert len(titles) == len(set(titles)), f"{tag}: дубли панелей {titles}"
            left = split.grid_slaves(row=0, column=0)[0]
            if left.winfo_ismapped():
                edge = left.winfo_rootx() + left.winfo_width()
                assert sc.winfo_rootx() >= edge - 1, f"{tag}: сканер наезжает на список"
            a, b = _rect(sc.scan_panel), _rect(sc.chan)
            assert a[3] <= b[1] + 1, f"{tag}: панели сканера перекрываются {a} {b}"

        mw, mh = app.minsize()
        app.state("normal")
        app.geometry(f"{max(mw + 300, 1400)}x{max(mh, 760)}+0+0")
        _pump(app, 1.5)
        check("до фокуса")
        for turn in range(3):
            hub.toggle_focus(True)
            _pump(app, 1.0)
            check(f"фокус {turn}")
            hub.toggle_focus(False)
            _pump(app, 1.0)
            check(f"выход {turn}")
            app.geometry(f"{mw}x{max(mh, 760)}+0+0")
            _pump(app, 1.5)
            check(f"узкое окно {turn}")
            app.geometry(f"{max(mw + 300, 1400)}x{max(mh, 760)}+0+0")
            _pump(app, 1.0)
        # сужение прямо в фокусе и выход уже в узком окне
        hub.toggle_focus(True)
        _pump(app, 1.0)
        app.geometry(f"{mw}x{max(mh, 760)}+0+0")
        _pump(app, 1.5)
        check("сужение в фокусе")
        hub.toggle_focus(False)
        _pump(app, 1.5)
        check("выход в узком окне")
    finally:
        try:
            app.destroy()
        finally:
            if old is None:
                os.environ.pop("APPDATA", None)
            else:
                os.environ["APPDATA"] = old