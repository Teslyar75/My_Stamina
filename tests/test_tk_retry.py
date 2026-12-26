"""Повтор запуска Tk в conftest: только при сбое чтения файлов Tcl, остальные ошибки сразу видны."""
import tkinter as tk

import pytest

import conftest


@pytest.mark.parametrize("message, calls", [
    ('invalid command name "tcl_findLibrary"', 3),
    ("Can't find a usable tk.tcl in the following directories: x", 3),
    ("no display name and no $DISPLAY environment variable", 1),
])
def test_only_broken_tcl_files_are_retried(monkeypatch, message, calls):
    seen = []

    def broken(self, *_a, **_k):
        seen.append(1)
        raise tk.TclError(message)
    monkeypatch.setattr("time.sleep", lambda _s: None)
    monkeypatch.setattr(tk.Tk, "__init__", broken)
    conftest._retry_tk_start()
    with pytest.raises(tk.TclError):
        tk.Tk()
    assert len(seen) == calls


def test_recovers_after_one_failure(monkeypatch):
    seen = []

    def once(self, *_a, **_k):
        seen.append(1)
        if len(seen) == 1:
            raise tk.TclError('invalid command name "tcl_findLibrary"')
    monkeypatch.setattr("time.sleep", lambda _s: None)
    monkeypatch.setattr(tk.Tk, "__init__", once)
    conftest._retry_tk_start()
    tk.Tk()
    assert len(seen) == 2
