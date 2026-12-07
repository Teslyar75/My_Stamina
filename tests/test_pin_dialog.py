"""Окно задания кода доступа: два режима — свой код и сгенерированный.

Проверяем то, что нельзя проверить в чистой логике: кнопка «ПРИДУМАТЬ»
заполняет оба поля, показывает код открыто (иначе его не записать) и сохранение
проходит тот же путь, что и с кодом, набранным руками.
"""
from __future__ import annotations

import os
import tempfile
from pathlib import Path

import pytest

tk = pytest.importorskip("tkinter")

from stamina import pilot_pin, pilots


@pytest.fixture()
def pilot(tmp_path):
    pilots.reset_root(tmp_path)
    p = pilots.create("Tester", accent="amber")
    pilots.activate(p["id"])
    yield p
    pilots.reset_root()


@pytest.fixture()
def root():
    r = tk.Tk()
    r.withdraw()
    yield r
    r.destroy()


def _dialog(root, pilot):
    from stamina.pilot_screens import SetPinDialog

    return SetPinDialog(root, pilots.get(pilot["id"]), first_time=True)


def test_generate_fills_both_fields(root, pilot):
    dlg = _dialog(root, pilot)
    assert dlg.e1.get() == "" and dlg.e2.get() == ""
    dlg.suggest()
    code = dlg.e1.get()
    assert code and code == dlg.e2.get()
    assert pilot_pin.valid_code(code)
    assert len(code) == pilot_pin.CODE_GEN_LEN
    dlg.destroy()


def test_generate_shows_code_to_write_down(root, pilot):
    """Код показывается открыто: после сохранения останется только хэш."""
    dlg = _dialog(root, pilot)
    dlg.suggest()
    assert dlg.e1.cget("show") == ""
    assert dlg.e2.cget("show") == ""
    assert "Запишите код" in dlg.msg.cget("text")
    dlg.destroy()


def test_generated_code_saves_and_verifies(root, pilot):
    dlg = _dialog(root, pilot)
    dlg.suggest()
    code = dlg.e1.get()
    dlg.save()
    assert dlg.result == "set"
    ok, _msg = pilot_pin.verify(pilot["id"], code)
    assert ok
    dlg.destroy()


def test_manual_code_still_works(root, pilot):
    """Ручной ввод — второй режим, не менее рабочий."""
    dlg = _dialog(root, pilot)
    for field in (dlg.e1, dlg.e2):
        field.insert(0, "СвойКод2026")
    dlg.save()
    assert dlg.result == "set"
    assert pilot_pin.verify(pilot["id"], "СвойКод2026")[0]
    dlg.destroy()


def test_mismatch_is_reported(root, pilot):
    dlg = _dialog(root, pilot)
    dlg.e1.insert(0, "abcdef")
    dlg.e2.insert(0, "abcdefg")
    dlg.save()
    assert dlg.result is None
    assert "не совпадают" in dlg.msg.cget("text")
    dlg.destroy()


def test_too_short_manual_code_is_reported(root, pilot):
    dlg = _dialog(root, pilot)
    dlg.e1.insert(0, "ab")
    dlg.e2.insert(0, "ab")
    dlg.save()
    assert dlg.result is None
    assert "4 до 32" in dlg.msg.cget("text")
    dlg.destroy()
