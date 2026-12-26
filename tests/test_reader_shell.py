"""Скорочтение в «Опытном пилоте»: книга, гипердрайв и библиотека не теряют кнопок."""
import time

import pytest

from stamina.hud import HudButton
from stamina.ui.experienced import open_leaf
from tests.test_experienced_ui import xp_app  # noqa: F401 — фикстура

TEXT = "\n\n".join(f"Глава {i}\n" + "Обычный абзац книги для проверки кнопок вокруг неё. " * 12 for i in range(1, 9))


def pump(app, seconds):
    end = time.time() + seconds
    while time.time() < end:
        app.update()
        time.sleep(0.01)


def buttons(w, skip):
    for c in w.winfo_children():
        if c is skip:
            continue
        if isinstance(c, HudButton):
            yield c
        yield from buttons(c, skip)


@pytest.mark.parametrize("page", ["book", "reader", "library"])
def test_no_button_is_folded_or_cut(xp_app, page):  # noqa: F811
    app = xp_app(slides=False)
    app.geometry("1500x900+0+0")
    open_leaf(app, "speedread:book")
    scr = app.screens["speedread"]
    scr.lib.upsert_from_cargo(TEXT, TEXT, {})
    scr.pages["book"].open(scr.lib.ids()[0])
    open_leaf(app, f"speedread:{page}")
    pump(app, 1.4)
    assert scr.current == page
    view = app._alt_view.canvas
    right, bottom = view.winfo_rootx() + view.winfo_width(), view.winfo_rooty() + view.winfo_height()
    lost, seen = [], 0
    for b in buttons(scr.pages[page], getattr(scr.pages[page], "quiz_view", None)):
        seen += 1
        inner = "scrollframe" in str(b)       # настройки гипердрайва крутятся сами — их край не считаем
        if not b.winfo_ismapped() or (not inner and (
                b.winfo_rootx() + b.winfo_width() > right + 3 or b.winfo_rooty() + b.winfo_height() > bottom + 3
                or b.winfo_height() < b.winfo_reqheight() * 0.7)):
            lost.append(b._text)
    assert seen >= 9 and not lost


def test_aa_panel_survives_full_screen(xp_app):  # noqa: F811
    """«Aa» открывается и в полном экране, и после выхода из него."""
    app = xp_app(slides=False)
    app.geometry("1500x900+0+0")
    open_leaf(app, "speedread:book")
    scr = app.screens["speedread"]
    scr.lib.upsert_from_cargo(TEXT, TEXT, {})
    book = scr.pages["book"]
    book.open(scr.lib.ids()[0])
    open_leaf(app, "speedread:book")
    pump(app, 0.5)
    for step in (lambda: None, book.enter_fullscreen, book.exit_fullscreen):
        step()
        pump(app, 0.6)
        book.toggle_aa()
        pump(app, 0.3)
        assert book._aa_visible() and book._aa_frame.winfo_viewable()
        area = book._fs_area if book._fullscreen else book.read_shell
        assert book._aa_frame.master is area, "панель не должна оставаться под полным экраном"
