"""Ctrl+1…9 идут по порядку чёрточек, без прыжков через закреплённые зоны."""
from __future__ import annotations

from stamina import nav


def test_numbers_follow_header_order():
    """Позиция в шапке = номер клавиши: 1,2,3… без дыр."""
    rows = nav.zone_hotkeys(list(nav.ZONE_ORDER))
    # позиционные 1…8 — подряд; 9 закреплена за настройками
    positional = [int(k) for k, _ in rows if k.isdigit() and len(k) == 1 and k not in ("0", "9")]
    assert positional == [1, 2, 3, 4, 5, 6, 7, 8], positional
    # и порядок зон совпадает с шапкой
    # zone_hotkeys отдаёт пары (клавиша, зона)
    order = [zone for _key, zone in sorted(rows, key=lambda p: nav.ZONE_ORDER.index(p[1]))]
    expected = [n for n in nav.ZONE_ORDER if n in order]
    assert order == expected


def test_languages_gets_second_key():
    """«Иностранные языки» вторая чёрточка — значит Ctrl+2."""
    rows = dict((name, key) for key, name in nav.zone_hotkeys(list(nav.ZONE_ORDER)))
    assert rows["languages"] == "2"
    assert rows["bridge"] == "1"
    assert rows["speedread"] == "3"


def test_fixed_hotkeys_win():
    """Настройки — Ctrl+9, как закреплено; у убранных отсеков клавиш нет."""
    rows = dict((name, key) for key, name in nav.zone_hotkeys(list(nav.ZONE_ORDER)))
    assert rows.get("settings") == "9"
    assert "lab" not in rows and "terraformer" not in rows
    assert rows.get("shop") == "10", "магазин — двухзначный номер, но клавиша есть"


def test_no_duplicate_keys():
    rows = nav.zone_hotkeys(list(nav.ZONE_ORDER))
    keys = [k for k, _ in rows]
    assert len(keys) == len(set(keys)), f"клавиши повторяются: {keys}"
