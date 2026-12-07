"""Опытный пилот: один Esc на мостике ставит полёт на паузу.

Раньше в опытном виде зенид рабочего окна перехватывал первый Esc (нужно было
два нажатия), и до мостика событие не доходило.
"""
from __future__ import annotations

import inspect

from stamina import cockpit


def test_bridge_excluded_from_zen_in_experienced():
    """Для current == 'bridge' зенид-цели нет: Esc остаётся мостику."""
    src = inspect.getsource(cockpit.Cockpit._zen_target)
    assert '== "bridge"' in src, "мостик должен быть исключён из зенида опытного вида"
    # исключение стоит ДО возврата рабочего окна
    bridge_at = src.index('== "bridge"')
    work_at = src.index("_xp_work")
    assert bridge_at < work_at, "проверка мостика идёт раньше рабочего окна"


def test_bridge_escape_toggles_pause():
    """Мостик на Esc зовёт toggle_pause — одно нажатие."""
    from stamina.bridge import Bridge
    src = inspect.getsource(Bridge.on_key)
    start = src.index('"Escape"')
    nearby = src[start:start + 120]
    assert "toggle_pause" in nearby, "Esc на мостике должен ставить паузу сразу"
