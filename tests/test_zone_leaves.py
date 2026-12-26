"""«Опытный пилот»: сверху разделы (←/→), справа пункты выбранного раздела (↑/↓)."""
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
    from stamina.lounge.screen import GAMES
    from stamina.orion_screen import OrionScreen
    from stamina.speedread.screen import TABS
    inner = {zone: [k for k, _ in rows] for zone, rows in nav.INNER_LEAVES.items()}
    assert inner["lounge"] == [g["id"] for g in GAMES]
    assert dict(nav.INNER_LEAVES["lounge"]) == {g["id"]: g["title"] for g in GAMES}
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
    assert len(seen["settings"]) == 5 and len(seen["speedread"]) == 8 and len(seen["lounge"]) == 22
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
    for _ in range(downs):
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
