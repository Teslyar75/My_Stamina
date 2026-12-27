"""Смена скина на лету: без нового процесса и повторного входа, с тем же полётом и вкладкой."""
import json
import time
import tkinter as tk
from pathlib import Path

import pytest

from stamina import alt_ui, live, nav, skinkit, theme
from stamina.ui import experienced

SKINS = [m["id"] for m in theme.list_themes()]


@pytest.fixture()
def app(monkeypatch, tmp_path):
    from stamina import app as app_mod
    from stamina import cockpit, pilots, session_storage, storage
    from stamina.ui.earth_downloader import EarthDownloader
    monkeypatch.setenv("APPDATA", str(tmp_path))
    pilots.reset_root(Path(tmp_path))
    session_storage.reset_path()
    storage.reset_paths()
    st = dict(storage.DEFAULT_SETTINGS, sound=False, topmost=False, living_space="off", idle_minutes=0,
              guide_enabled=False)
    storage.SETTINGS_PATH.parent.mkdir(parents=True, exist_ok=True)
    storage.SETTINGS_PATH.write_text(json.dumps(st), encoding="utf-8")
    monkeypatch.setattr(EarthDownloader, "start", lambda self: None)
    monkeypatch.setattr(cockpit.Cockpit, "_show_update_notice", lambda self: None)
    monkeypatch.setattr(cockpit.Cockpit, "_check_updates_bg", lambda self: None)
    monkeypatch.setattr(app_mod, "relaunch", lambda *_a: pytest.fail("скин не должен перезапускать программу"))
    try:
        win = cockpit.Cockpit()
    except tk.TclError:
        pytest.skip("нет дисплея")
    win.report_callback_exception = lambda e, v, t: errors.append(v)
    errors = win.test_errors = []
    pump(win)
    yield win
    win.destroy()
    pilots.reset_root()
    session_storage.reset_path()
    storage.reset_paths()
    theme.load_theme("spaceship", apply_ui=False)
    live.refresh()


def pump(win, ms=150):
    """Своим циклом, а не wait_variable: пересборка снимает все таймеры окна."""
    end = time.monotonic() + ms / 1000
    while time.monotonic() < end or getattr(win, "_reskin_job", None):
        win.update()
        time.sleep(0.005)


def press(win, chars):
    for ch in chars:
        e = tk.Event()
        e.keysym = e.char = ch
        e.state, e.keycode, e.widget = 0, 0, win
        win._on_key(e)


def test_switch_keeps_flight_tab_and_window(app):
    bridge = app.screens["bridge"]
    press(app, bridge.engine.text[:12])
    text, index, typed = bridge._full_text, bridge._full_index(), bridge.engine.typed
    assert index == 12
    app.show("settings")
    app.screens["settings"].show_tab("skins")
    before = len(app.tk.splitlist(app.tk.call("after", "info")))
    window = app.winfo_id()
    for skin in ("old_england", "zen_garden", "spaceship"):
        app.screens["settings"]._set_skin(skin)
        pump(app, 400)
        assert theme.theme_id() == skin and app.winfo_id() == window
        assert (app.current, app.screens["settings"].current_tab) == ("settings", "skins")
        now = app.screens["bridge"]
        assert now is not bridge
        assert (now._full_text, now._full_index(), now.engine.typed) == (text, index, typed)
        assert not hasattr(app, "test_errors") or not app.test_errors
    assert len(app.tk.splitlist(app.tk.call("after", "info"))) <= before + 4, "таймеры копятся"


def test_module_constants_follow_the_skin(app):
    from stamina import homework_page
    assert nav.ZONE_TITLES["bridge"] == "МОСТИК"
    app.store.settings["skin"] = "old_england"
    app.restyle()
    pump(app, 400)
    assert nav.ZONE_TITLES["bridge"] == "ФЛИТ-СТРИТ"
    assert app.nav_buttons["bridge"].nav_title == "ФЛИТ-СТРИТ"
    assert homework_page.STATES["progress"][1] == theme.CYAN
    app.store.settings["skin"] = "spaceship"
    app.restyle()
    pump(app, 400)
    assert nav.ZONE_TITLES["bridge"] == "МОСТИК"


@pytest.mark.parametrize("base", ["classic", "alt"])
def test_shell_lies_over_any_skin(app, base):
    from stamina import reskin
    st = app.store.settings
    alt_ui.set_base(st, base)
    alt_ui.set_shell(st, True)
    for skin in SKINS:
        st["skin"] = skin
        reskin.rebuild(app)
        assert app._layout == "experienced" and theme.theme_id() == skin
        frames = [str(p) for p in app._xp_slideshow._frames]
        home = alt_ui.profile_id(skin) if skin == "spaceship" or base == "alt" else skin
        assert frames and all(home in f or (skin == "spaceship" and "earth" in f) for f in frames), skin
        app.show("missions")              # как лента: сначала экран, затем окно
        experienced.open_work(app)
        assert app._xp_work_open
        experienced.close_work(app)
    app.toggle_shell()
    pump(app, 400)
    assert app._layout == base and theme.theme_id() == SKINS[-1]


def test_shell_setting_and_old_profiles():
    st = {"ui_layout": "experienced"}          # профиль до 12.2026
    assert alt_ui.layout_of(st) == "experienced" and alt_ui.base_layout(st) == "classic"
    alt_ui.set_base(st, "alt")
    assert st == {"ui_layout": "alt", "pilot_shell": True}
    alt_ui.set_shell(st, False)
    assert alt_ui.layout_of(st) == "alt"


def test_worlds_differ_in_form_not_only_colour():
    kits = {m["id"]: {**skinkit.DEFAULT, **m["data"].get("kit", {})} for m in theme.list_themes()}
    for part in ("button", "panel", "key", "channel", "bridge", "dash"):
        assert len({k[part] for k in kits.values()}) == len(kits), part
    for m in theme.list_themes():
        assert set(m["data"].get("kit", {})) <= set(skinkit.DEFAULT)
        assert theme.theme_idea(m["data"])


def test_live_constants_keep_plain_data():
    word = "обычная строка"
    box = {"a": [live.Live("старое", "x", "key")], "b": word}
    live.register("x", lambda key: "новое " + key)
    try:
        live._conv(box, {})
        assert box["a"][0] == "новое key" and box["b"] is word
        assert json.loads(json.dumps(box))["a"] == ["новое key"]
    finally:
        live._resolvers.pop("x")


@pytest.mark.parametrize("base", ["classic", "alt"])
def test_icon_names_itself_on_hover(app, base):
    if base == "alt":
        alt_ui.set_base(app.store.settings, "alt")
        app.restyle()
        pump(app, 300)

    def tips():
        return [w for w in app.winfo_children() if type(w) is tk.Label and w.winfo_ismapped()]
    button = app.nav_buttons["speedread"]
    button.event_generate("<Enter>")
    pump(app, 400)
    assert [w.cget("text") for w in tips()] == ["СКОРОЧТЕНИЕ · Ctrl+3"]
    button.event_generate("<Leave>")
    pump(app, 50)
    assert not tips()


def test_menu_folds_and_remembers(app):
    assert app._nav_collapsed                                    # по умолчанию — значки
    low = app.content.winfo_height()
    app.toggle_nav()
    pump(app, 200)
    assert app.nav_buttons["bridge"]._text == nav.ZONE_TITLES["bridge"]
    assert app.store.settings["nav_collapsed"] is False
    assert app.content.winfo_height() < low
    app.toggle_nav()
    pump(app, 200)
    assert app.content.winfo_height() == low
