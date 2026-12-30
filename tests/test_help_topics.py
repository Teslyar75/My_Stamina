"""F1: у каждого отсека и вкладки — своя справка, и она говорит о том, что есть на самом деле."""
from __future__ import annotations

import re

from stamina import i18n, nav, page_help
from stamina.english.screen import GROUPS


def text(key: str) -> str:
    return page_help.content_for(key)[1]


def test_every_zone_has_its_own_page():
    lost = [z for z in nav.ZONE_ORDER if z not in page_help.PAGES and not any(k.startswith(z + ".") for k in page_help.PAGES)]
    assert not lost
    for zone, rows in nav.INNER_LEAVES.items():
        if zone in ("speedread", "orion", "settings"):
            assert not [k for k, _ in rows if f"{zone}.{k}" not in page_help.PAGES], zone


def test_language_grid_does_not_show_the_bridge():
    app = type("App", (), {"current": "languages", "screens": {"languages": type("S", (), {"page_help_key": lambda self: ""})()}})()
    assert page_help.resolve_key(app) == "languages"


def test_facts_in_the_text():
    assert all(name.lower() in text("settings.systems").lower() for name in i18n.LANGS.values())
    assert all(title in text("english") for _k, title, _p in GROUPS)
    assert all(title.capitalize() in text("lounge") for _k, title, _i in nav.LOUNGE_PARTS)
    for key in ("bridge", "orion"):
        assert re.search("ещё одно нажатие отправляет", text(key))
    assert "голосом Windows" not in text("orion.chat")
