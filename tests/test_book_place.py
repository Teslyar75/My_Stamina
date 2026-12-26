"""Место печати книги не теряется, когда между делом набирают предложения из карточек."""
from __future__ import annotations

from types import SimpleNamespace

import pytest

from stamina import session_storage as ss
from stamina import storage
from stamina.bridge import Bridge
from stamina.cockpit import Cockpit
from stamina.english import typing_cards as tc
from stamina.library import Library, processor

BOOK = "It was a bright cold day in April. The clocks were striking thirteen."
OTHER = "Call me Ishmael. Some years ago I went to sea."
CARDS = "Der Hund schläft.\nDie Katze trinkt Milch."
OPTS = {"lower": True, "punct": True, "spaces": True, "glue": False}


class Store:
    def __init__(self):
        self.settings = {"cargo_opts": dict(OPTS)}
        self.cargo = ("", "")

    def save_cargo(self, adapted, original):
        self.cargo = (adapted, original)

    def load_cargo(self):
        return self.cargo


class Bridge:
    """Настоящие persist/_full_index мостика без окна."""
    persist = Bridge.persist
    _full_index = Bridge._full_index

    def __init__(self):
        self.engine, self.meta = None, {}
        self._full_text, self._offset = "", 0
        self._session_dirty, self._last_persist = False, 0.0

    def start(self, text, *, resume=None, keep=True, original="", **_kw):
        self.persist(force=True)
        self._full_text, self.original = text, original
        self.meta = {"mode": "cargo", "keep": keep}
        self.engine = SimpleNamespace(text=text, index=resume.index if resume else 0, typed=0, errors=0,
                                      finished=False, elapsed=lambda _n: 1.0, case_sensitive=False)


class App:
    for _n in ("start_cargo", "resume_cargo", "_start_cargo_engine", "_original_for", "cargo_process",
               "_cargo_opts", "_typing_library", "forget_typing_place"):
        locals()[_n] = Cockpit.__dict__[_n]
    del _n

    def __init__(self, lib):
        self.store = Store()
        self.screens = {"bridge": Bridge(), "speedread": SimpleNamespace(lib=lib)}

    def show(self, _name):
        pass


@pytest.fixture
def app(tmp_path, monkeypatch):
    monkeypatch.setattr(storage, "DATA_DIR", tmp_path)
    monkeypatch.setattr(ss, "SESSION_PATH", tmp_path / "session.json")
    tc.remember("de", [{"en": s, "ru": "перевод"} for s in CARDS.split("\n")])
    return App(Library(tmp_path / "library"))


def prep(text):
    return processor(OPTS)(text)


def test_cards_leave_the_book_untouched(app):
    app.start_cargo(prep(BOOK), BOOK)
    bridge = app.screens["bridge"]
    bridge.engine.index = 25
    app.start_cargo(prep(CARDS), CARDS)
    assert bridge.meta["keep"] is False and bridge._full_text == prep(CARDS)
    bridge.engine.index = 7
    bridge.persist(force=True)
    saved = ss.load_session()
    assert (saved.text, saved.index) == (prep(BOOK), 25)
    assert app.store.cargo == (prep(BOOK), BOOK)
    assert len(app.screens["speedread"].lib.all()) == 1      # практика не попадает на полку
    app.resume_cargo()
    assert bridge.engine.index == 25 and bridge.original == BOOK      # перевод под набором остаётся


def test_another_text_keeps_the_place_on_the_shelf(app):
    lib = app.screens["speedread"].lib
    app.start_cargo(prep(BOOK), BOOK)
    app.screens["bridge"].engine.index = 25
    app.start_cargo(prep(OTHER), OTHER)
    tid = lib.find_by_prepared(prep(BOOK))
    assert lib.meta(tid)["positions"]["typing"]["char"] == 25
    app.forget_typing_place(prep(BOOK))
    assert lib.meta(tid)["positions"]["typing"]["char"] == 0


def test_resume_takes_the_original_from_the_library(app):
    app.start_cargo(prep(BOOK), BOOK)
    app.screens["bridge"].engine.index = 9
    app.screens["bridge"].persist(force=True)
    app.store.cargo = ("", "")
    app.resume_cargo()
    assert app.screens["bridge"].original == BOOK


def test_book_with_a_few_cards_added_is_still_a_book(app):
    assert tc.is_cards(CARDS)
    assert not tc.is_cards(BOOK * 20 + "\n" + CARDS)
    assert not tc.is_cards(BOOK)


def test_two_library_objects_do_not_lose_books(tmp_path):
    a, b = Library(tmp_path / "lib"), Library(tmp_path / "lib")
    first = a.add(BOOK, opts=OPTS)["id"]
    second = b.add(OTHER, opts=OPTS)["id"]
    a.set_position(first, "typing", 5)
    assert set(Library(tmp_path / "lib").ids()) == {first, second}
