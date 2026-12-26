"""Плеер «Опытного пилота» на виду во всех скинах — и до первой станции тоже."""
import pytest

from stamina import theme
from stamina.ui import experienced
from tests.test_experienced_ui import xp_app  # noqa: F401 — фикстура


@pytest.mark.parametrize("skin", [m["id"] for m in theme.list_themes()])
def test_player_is_always_in_sight(xp_app, skin):  # noqa: F811
    app = xp_app(skin=skin, slides=False)
    app.show("missions")
    experienced.close_work(app)
    app.update()
    panel = app._alt_radio
    assert panel.eng.station is None and panel.frame.winfo_ismapped()
    experienced.open_work(app)
    app.update()
    assert panel.tab.winfo_ismapped() and not panel.frame.winfo_ismapped()
    panel._enter()                                   # навели курсор — раскрылся
    app.update()
    assert panel.frame.winfo_ismapped()
    button = app._xp_screen_button
    assert 0 <= button.winfo_x() <= app.winfo_width() - button.winfo_width()


def test_play_starts_last_station_or_opens_radio(xp_app, monkeypatch):  # noqa: F811
    app = xp_app(slides=False)
    panel, played = app._alt_radio, []
    monkeypatch.setattr(panel.eng, "play_station", played.append)
    monkeypatch.setattr(panel.eng, "data", {"last": None, "favorites": []})
    panel.toggle()
    assert app.current == "radio" and app._xp_work_open
    monkeypatch.setattr(panel.eng, "data", {"last": {"name": "Classic"}, "favorites": []})
    panel.toggle()
    assert played == [{"name": "Classic"}]
