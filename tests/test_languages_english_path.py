"""Английский открывается из сетки языков, но содержимое — его родной отсек.

Вход делается той же карточкой, что и у немецкого/французского, однако внутри
английского остаётся старый хаб «СТАНДАРТ · CEFR · ГЛАГОЛЫ · ИЗ КНИГИ»: общая
страница «Наборы» рассчитана на частотные наборы с суффиксом уровня и потому
английскому не подходит.
"""
from __future__ import annotations

import pytest


class _FakeApp:
    def __init__(self):
        self.shown = []
        self._layout = "classic"

    def show(self, name):
        self.shown.append(name)


def _screen(root, monkeypatch, app):
    from stamina.languages import screen as screen_module

    monkeypatch.setattr(screen_module.pilots, "active", lambda: None)
    return screen_module.LanguagesScreen(root, app)


def test_english_card_leads_to_its_own_compartment(monkeypatch):
    tk = pytest.importorskip("tkinter")
    try:
        root = tk.Tk()
    except tk.TclError:
        pytest.skip("нет дисплея")
    app = _FakeApp()
    try:
        root.withdraw()
        scr = _screen(root, monkeypatch, app)
        codes = [entry["plugin"].code for entry in scr.lang_cards]
        assert codes.count("en") == 1
        english = next(entry for entry in scr.lang_cards if entry["plugin"].code == "en")
        assert english["locked"] is False
        scr._select_language("en")
        assert app.shown == ["english"], "карточка ведёт в родной отсек английского"
        assert scr.current_lang != "en", "общая страница «Наборы» для английского не строится"
        container = getattr(scr, "page_container", None)
        assert container is None or not container.winfo_children()
    finally:
        root.destroy()


@pytest.mark.parametrize("code", ["de", "fr", "es", "it"])
def test_other_languages_share_inplace_ui(monkeypatch, code):
    tk = pytest.importorskip("tkinter")
    try:
        root = tk.Tk()
    except tk.TclError:
        pytest.skip("нет дисплея")
    app = _FakeApp()
    try:
        root.withdraw()
        scr = _screen(root, monkeypatch, app)
        scr._select_language(code)
        assert scr.current_lang == code
        assert scr.current_page == "overview"
        # тот же экран, что у английского, остаётся внутри сетки языков
        assert scr.lang_screen is not None, "язык открывается экраном английского отсека"
        assert scr.lang_screen.lang.code == code
        assert scr.lang_screen.winfo_children(), "экран языка должен собраться"
        assert app.shown == [], "перехода в отдельный отсек нет"
        scr._close_lang_screen()
    finally:
        root.destroy()


def test_experienced_english_keeps_work_window(monkeypatch):
    """В опытном виде show() убирает зенид; без повторного open_work экран не виден."""
    tk = pytest.importorskip("tkinter")
    try:
        root = tk.Tk()
    except tk.TclError:
        pytest.skip("нет дисплея")
    app = _FakeApp()
    app._layout = "experienced"
    from stamina.ui import experienced
    opened = []
    monkeypatch.setattr(experienced, "open_work", lambda a: opened.append(a))
    try:
        root.withdraw()
        scr = _screen(root, monkeypatch, app)
        scr._select_language("en")
        assert app.shown == ["english"]
        assert opened == [app], "рабочее окно должно открыться после перехода в английский"
    finally:
        root.destroy()


def test_english_place_does_not_rebuild_generic_page(monkeypatch):
    tk = pytest.importorskip("tkinter")
    try:
        root = tk.Tk()
    except tk.TclError:
        pytest.skip("нет дисплея")
    app = _FakeApp()
    try:
        root.withdraw()
        scr = _screen(root, monkeypatch, app)
        from stamina.nav_back import Place

        scr.restore_place(Place(screen="languages", lang="en", sub="sets"))
        assert app.shown == ["english"]
        assert scr.current_lang != "en"
        container = getattr(scr, "page_container", None)
        assert container is None or not container.winfo_children()
    finally:
        root.destroy()


@pytest.mark.parametrize("code", ["en", "xx"])
def test_unknown_plugin_has_no_shared_grammar_catalog(code):
    """`en` и неизвестные коды не должны тихо уйти в GermanGrammarCatalog."""
    from types import SimpleNamespace

    from stamina.languages import grammar_page

    with pytest.raises(ValueError, match=f"Нет каталога грамматики для языка '{code}'"):
        grammar_page._catalog_for_plugin(SimpleNamespace(code=code))


@pytest.mark.parametrize(
    ("code", "catalog"),
    [
        ("de", "GermanGrammarCatalog"),
        ("fr", "FrenchGrammarCatalog"),
        ("es", "SpanishGrammarCatalog"),
        ("it", "ItalianGrammarCatalog"),
    ],
)
def test_shared_grammar_catalogs_are_explicit(code, catalog):
    from types import SimpleNamespace

    from stamina.languages import grammar_page

    result = grammar_page._catalog_for_plugin(SimpleNamespace(code=code))
    assert result.__name__ == catalog
