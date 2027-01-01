"""«Опытный пилот»: сверху разделы (←/→), справа их пункты (↓, ↑/↓), влево — вложенные списки."""
import tkinter as tk

import pytest

from stamina import nav
from stamina.ui import experienced
from tests.test_experienced_ui import xp_app  # noqa: F401 — фикстура


def press(app, key):
    e = tk.Event()
    e.keysym, e.keycode, e.state, e.char, e.widget = key, 0, 0, "", app
    app._on_key(e)
    app.update()


def ids(app):
    return [i.id for i in app._xp_side.items()]


def test_lists_match_the_compartments():
    from stamina.comm_screen import CommScreen
    from stamina.english import langpack
    from stamina.lounge.screen import GAMES, PARTS
    from stamina.orion_screen import OrionScreen
    from stamina.speedread.screen import TABS
    inner = {zone: [k for k, _ in rows] for zone, rows in nav.INNER_LEAVES.items()}
    assert inner["lounge"] == [p[0] for p in PARTS]
    assert nav.LOUNGE_TITLES == {g["id"]: g["title"] for g in GAMES}
    assert inner["speedread"] == [k for k, _ in TABS]
    assert inner["orion"] == [k for k, _ in OrionScreen.TABS]
    assert inner["comm"] == [k for k in CommScreen._names() if k != "moderation"]
    assert set(inner["languages"]) == {"en", *langpack.PLUGIN_LANGS}


def test_right_ribbon_follows_the_top_one(xp_app):  # noqa: F811
    app = xp_app(slides=False)
    app.show("bridge")
    experienced.close_work(app)
    app.update()
    seen = {}
    zones = [name for name, _ in app.SCREENS]
    for zone in zones[1:]:
        press(app, "Right")
        assert app._xp_top.active_id() == zone
        seen[zone] = ids(app)
        assert ids(app) == [k for k, _ in nav.leaves(zone)]
        boxes = [app._xp_side._item_boxes[i] for i in ids(app)]
        assert len({b[0] for b in boxes}) == 1, "пункты стоят друг над другом"
        assert all(a[1] < b[1] for a, b in zip(boxes, boxes[1:]))
    assert len(seen["settings"]) == 5 and len(seen["speedread"]) == 8 and len(seen["lounge"]) == 4
    press(app, "Left")
    assert ids(app) == seen[zones[-2]]


@pytest.mark.parametrize("zone,downs,attr", [("settings", 2, "current_tab"), ("speedread", 3, "current")])
def test_arrows_and_enter_open_the_leaf(xp_app, zone, downs, attr):  # noqa: F811
    app = xp_app(slides=False)
    app.show("bridge")
    experienced.close_work(app)
    app.update()
    while app._xp_top.active_id() != zone:
        press(app, "Right")
    for _ in range(downs + 1):           # первое ↓ — войти в правую ленту, на первый пункт
        press(app, "Down")
    want = ids(app)[downs]
    assert app._xp_side.active_id() == want
    press(app, "Return")
    assert app._xp_work_open and app.current == zone
    assert f"{zone}:{getattr(app.screens[zone], attr)}" == want


def test_dot_follows_the_tab_inside(xp_app):  # noqa: F811
    app = xp_app(slides=False)
    experienced.open_leaf(app, "settings:skins")
    app.update()
    assert app.screens["settings"].current_tab == "skins"
    assert app._xp_side.active_id() == "settings:skins"


def test_enter_opens_the_dot_after_its_caption_is_gone(xp_app):  # noqa: F811
    """Подпись у точки гаснет сама через 2 с: Enter всё равно открывает выбранную точку."""
    app = xp_app(slides=False)
    app.show("bridge")
    experienced.close_work(app)
    app.update()
    while app._xp_top.active_id() != "settings":
        press(app, "Right")
    press(app, "Down")
    want = app._xp_side.active_id()
    app._xp_side.close_popup()
    press(app, "Return")
    assert app._xp_work_open
    assert f"settings:{app.screens['settings'].current_tab}" == want


# --- единое правило стрелок -----------------------------------------------------------------

def start(xp_app, zone):  # noqa: F811
    app = xp_app(slides=False)
    app.show("bridge")
    experienced.close_work(app)
    app.update()
    while app._xp_top.active_id() != zone:
        press(app, "Right")
    return app


def walk(iid):
    yield iid
    for child, label in nav.sub(iid):
        assert label.strip()
        yield from walk(child)


def test_every_place_has_a_list_or_opens_at_once():
    seen = [i for zone in nav.ZONE_ORDER for leaf, _ in nav.leaves(zone) for i in walk(leaf)]
    assert len(seen) == len(set(seen)) > 600
    assert all(nav.has_sub(i) == bool(nav.sub(i)) for i in seen)


def test_left_goes_in_and_right_comes_out(xp_app):  # noqa: F811
    app = start(xp_app, "languages")
    top, side = app._xp_top, app._xp_side
    assert side._popup is None and top._popup is not None
    press(app, "Down")
    assert side.depth == 0 and side.chosen().id == "languages:en"
    assert len(side._cols) == 1, "список виден сразу, но в него ещё не вошли"
    press(app, "Left")
    assert side.depth == 1 and side.chosen().id == "languages:en/today"
    for _ in range(3):
        press(app, "Down")
    assert side.chosen().id == "languages:en/words"
    press(app, "Left")
    press(app, "Left")
    assert side.depth == 3 and side.chosen().id == "languages:en/words/sets/std"
    press(app, "Left")
    assert side.depth == 3, "глубже некуда — стоим на месте"
    press(app, "Right")
    press(app, "Right")
    assert side.depth == 1 and side.chosen().id == "languages:en/words"
    press(app, "Right")
    assert side.depth == 0 and app._xp_key_ribbon is side
    press(app, "Right")
    assert app._xp_key_ribbon is top and top.active_id() == "languages"
    press(app, "Right")
    assert top.active_id() == "speedread"


def test_up_from_the_first_dot_returns_to_sections(xp_app):  # noqa: F811
    app = start(xp_app, "settings")
    press(app, "Down")
    press(app, "Down")
    press(app, "Up")
    assert app._xp_key_ribbon is app._xp_side
    press(app, "Up")
    assert app._xp_key_ribbon is app._xp_top and app._xp_top.active_id() == "settings"


def test_escape_steps_back_one_level(xp_app):  # noqa: F811
    app = start(xp_app, "lounge")
    press(app, "Down")
    press(app, "Down")                   # «Тренажёры»
    for _ in range(3):
        press(app, "Left")
    assert app._xp_side.chosen().id == "lounge:vim_trainer/m0/0"
    for want in (2, 1, 0):
        press(app, "Escape")
        assert app._xp_side.depth == want
    press(app, "Escape")
    assert app._xp_key_ribbon is app._xp_top
    press(app, "Escape")
    assert app._xp_top._popup is None and not app._xp_work_open


def test_long_list_keeps_the_choice_visible(xp_app):  # noqa: F811
    app = start(xp_app, "lounge")
    app._xp_key_ribbon = app._xp_side
    app._xp_side._move_focus(1)
    press(app, "Left")
    press(app, "Down")
    press(app, "Down")
    assert app._xp_side.chosen().id == "lounge:linux_trainer"
    press(app, "Left")
    col = app._xp_side._cols[1]
    for _ in range(len(col.rows) + 3):
        press(app, "Down")
        assert col.first <= col.sel < col.first + col.size
    assert col.sel == len(col.rows) - 1
    assert col.frame.winfo_rooty() + col.frame.winfo_height() <= app.winfo_rooty() + app.winfo_height()


def test_home_has_its_own_items(xp_app):  # noqa: F811
    app = xp_app(slides=False)
    experienced.close_work(app)
    while app._xp_top.active_id() != experienced.HOME_ID:
        press(app, "Left")
    assert ids(app) == [experienced.SKIN_ID, experienced.OFF_ID]
    calls = []
    app.toggle_shell = lambda on=None: calls.append(on)
    press(app, "Down")
    press(app, "Down")
    press(app, "Return")
    assert calls == [False]


@pytest.mark.parametrize("iid,check", [
    ("lounge:vim_trainer/m1/7", lambda a: a.screens["lounge"].game.lesson_idx == 7),
    ("lounge:courses", lambda a: a.screens["lounge"].part == "courses" and a.screens["lounge"].game is None),
    ("lounge:project_player/m3", lambda a: a.screens["lounge"].game.lesson["id"] == "storage"),
    ("lounge:docker_trainer/3", lambda a: a.screens["lounge"].game.mission_idx == 3),
    ("lounge:course_sql/m1", lambda a: a.screens["lounge"].game.lesson["module"] == nav.sub("lounge:course_sql")[1][1]),
    ("speedread:exercises/warm/E-SHL", lambda a: a.screens["speedread"].pages["exercises"].active is not None),
    ("lounge:planet/hangar", lambda a: a.screens["lounge"].game.tab == "hangar"),
    ("log/honor", lambda a: a.current == "honor"),
    ("missions/ru", lambda a: a.current == "missions" and a.screens["missions"].lang == "ru"),
    ("missions/en/en-01", lambda a: a.current == "bridge" and a.screens["bridge"].engine is not None),
    ("missions/en/en-05", lambda a: a.current == "missions" and a.screens["missions"].lang == "en"),
])
def test_deep_places_open(xp_app, iid, check):  # noqa: F811
    app = xp_app(slides=False)
    experienced.open_leaf(app, iid)
    app.update()
    assert app._xp_work_open and check(app)


@pytest.mark.parametrize("iid,page,check", [
    ("languages:en/words/sets/cefr", "sets", lambda p: p.current == "cefr"),
    ("languages:de/grammar/B1", "grammar", lambda p: str(p.inner.spread._level).upper() == "B1"),
    ("languages:en/grammar/grammar/A2", "grammar", lambda p: str(p._level).upper() == "A2"),
    ("languages:fr/path/A1", "path", lambda p: p.level == "A1"),
    ("languages:es/drills/dictation", "drills", lambda p: p.name == "dictation"),
])
def test_language_places_open_after_loading(xp_app, iid, page, check):  # noqa: F811
    import time
    app = xp_app(slides=False)
    experienced.open_leaf(app, iid)
    end = time.time() + 25
    while time.time() < end:
        app.update()
        scr = app.screens["english"] if app.current == "english" else app.screens["languages"].lang_screen
        if scr is not None and scr._built and scr.current == page and check(scr.pages[page]):
            return
        time.sleep(0.02)
    raise AssertionError(iid)


def test_return_from_a_place_starts_at_the_sections(xp_app):  # noqa: F811
    app = start(xp_app, "settings")
    press(app, "Down")
    press(app, "Return")
    assert app._xp_work_open
    experienced.close_work(app)
    app.update()
    assert app._xp_key_ribbon is app._xp_top and app._xp_top.active_id() == "settings"
    press(app, "Right" if app._xp_top.items()[-1].id != "settings" else "Left")
    assert app._xp_top.active_id() != "settings"


def test_dot_follows_the_part_of_the_lounge(xp_app):  # noqa: F811
    app = xp_app(slides=False)
    experienced.open_leaf(app, "lounge:course_sql")
    app.update()
    assert app._xp_side.active_id() == "lounge:courses"
    app.screens["lounge"].show_lobby()
    app.screens["lounge"].show_part("workshop")
    app.update()
    assert app._xp_side.active_id() == "lounge:workshop"
