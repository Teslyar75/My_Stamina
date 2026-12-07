"""Ctrl+цифра работает, когда фокус на кнопке — как в ALT и опытном виде."""
from __future__ import annotations

import inspect

from stamina import keynav


def test_button_handler_has_ctrl_digit_branch():
    """_on_button_key обязан ловить Ctrl+цифру, иначе раздел не открывается."""
    src = inspect.getsource(keynav._on_button_key)
    assert "0x4" in src, "проверка Ctrl"
    assert "isdigit" in src, "проверка цифры"
    assert "show_zone" in src, "вызов показа раздела"
    assert "_hotkey_zones" in src, "карта клавиш → зоны"


def test_branch_before_home_prior_next():
    """Ветка Ctrl+цифра стоит до chrome-хоткеев, чтобы не теряться."""
    src = inspect.getsource(keynav._on_button_key)
    digit_at = src.index("isdigit")
    home_at = src.index('"Home"')
    assert digit_at < home_at
