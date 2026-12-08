"""Опытный пилот: незаконченный текст уже готов на мостике при входе.

Раньше `_bootstrap_main` в опытном виде выходил до возобновления, поэтому книга
не появлялась на мостике — приходилось искать её в «Своём тексте».
"""
from __future__ import annotations

import inspect

from stamina import cockpit


def test_experienced_branch_resumes_before_return():
    """В опытном режиме загрузка текста идёт ДО выхода из ветки."""
    src = inspect.getsource(cockpit.Cockpit._bootstrap_main)
    start = src.index('if self._layout == "experienced":')
    end = src.index("return", start)
    branch = src[start:end]

    assert "_start_cargo_engine" in branch, "текст должен загружаться в опытном режиме"
    assert "switch=False" in branch, "вид остаётся пустым: отсек не открываем сами"
    assert "saved.is_unfinished" in branch, "возобновляем только незаконченный текст"


def test_other_layouts_unchanged():
    """Обычный вид по-прежнему открывает мостик сразу после возобновления."""
    src = inspect.getsource(cockpit.Cockpit._bootstrap_main)
    tail = src[src.index('if self._layout == "experienced":'):]
    after_branch = tail[tail.index("return") :]
    assert "_start_cargo_engine(" in after_branch
    assert "self.show(\"bridge\")" in after_branch
