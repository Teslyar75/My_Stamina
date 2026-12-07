"""Мостик: один Esc — пауза, два быстрых — выход из отсека."""
from __future__ import annotations

import time
from types import SimpleNamespace

import pytest

tk = pytest.importorskip("tkinter")

from stamina import bridge as bridge_mod


class _FakeEngine:
    finished = False
    current = "a"

    def press(self, *_a, **_kw):
        return None


def _bridge(tmp_path, *, layout="experienced", work_open=True, state="run"):
    """Минимальный мостик: нужны только пауза и выход."""
    br = bridge_mod.Bridge.__new__(bridge_mod.Bridge)
    calls = {"pause": 0, "resume": 0, "exit": 0, "shown": []}

    br.engine = _FakeEngine()
    br.state = state
    br.debrief = None
    br.meta = {"mode": "mission"}
    br._esc_at = 0.0

    def toggle_pause():
        calls["pause"] += 1
        br.state = "pause" if br.state != "pause" else "run"

    br.toggle_pause = toggle_pause
    br.app = SimpleNamespace(
        _layout=layout,
        _xp_work_open=work_open,
        show=lambda name: calls["shown"].append(name),
    )
    br._exit_zone = lambda: calls.__setitem__("exit", calls["exit"] + 1)
    return br, calls


def _esc(br):
    br.on_key(SimpleNamespace(keysym="Escape", char="", state=0, widget=None))


def test_single_escape_pauses(tmp_path):
    br, calls = _bridge(tmp_path)
    _esc(br)
    assert calls["pause"] == 1, "одно нажатие ставит паузу"
    assert calls["exit"] == 0, "выхода нет"


def test_double_escape_exits(tmp_path):
    br, calls = _bridge(tmp_path)
    _esc(br)
    _esc(br)
    assert calls["exit"] == 1, "второе быстрое нажатие выходит из отсека"


def test_slow_second_escape_is_pause_again(tmp_path, monkeypatch):
    br, calls = _bridge(tmp_path)
    _esc(br)
    # искусственно отодвигаем первое нажатие в прошлое
    br._esc_at = time.monotonic() - (bridge_mod.ESC_EXIT_WINDOW + 1)
    _esc(br)
    assert calls["exit"] == 0, "медленное второе нажатие — снова пауза"


def test_bridge_not_closed_by_first_escape():
    """Опытная ветка close_work не должна срабатывать на мостике."""
    import inspect

    from stamina import cockpit

    src = inspect.getsource(cockpit.Cockpit._on_key)
    start = src.index('if (e.keysym == "Escape" and self._layout == "experienced"')
    block = src[start:start + 700]
    assert 'self.current != "bridge"' in block, "мостик исключён из закрытия окна"
