"""Перевод карточек на языке интерфейса (stamina/english/glossing.py)."""
import time

import pytest

from stamina import i18n
from stamina.english import glossing as g
from stamina.english import typing_cards


@pytest.fixture
def ui(monkeypatch, tmp_path):
    monkeypatch.setattr(g, "_cache", {"ru|uk|кошка": "кішка", "ru|uk|Это кот.": "Це кіт.", "en|ru|house": "дом",
                                      "de|uk|Haus": "будинок"})
    monkeypatch.setattr(g, "_attached", False)
    was = i18n.language()
    yield i18n.set_language
    i18n.set_language(was)


def test_word_and_sentence_in_interface_language(ui):
    ui("uk")
    assert g.tr("кошка") == "кішка" and g.word({"word": "cat", "ru": "кошка"}) == "кішка"
    s = g.sentences([{"en": "It is a cat.", "ru": "Это кот."}])[0]
    assert s["ru"] == s.get("ru") == "Це кіт." and dict.get(s, "ru") == "Это кот."
    assert g.tr("новое") == "новое"                       # перевода ещё нет — исходный
    assert g.word({"word": "Haus", "ru": ""}, "de") == "будинок"
    assert g.word({"word": "Baum", "ru": ""}, "de") == ""


def test_russian_interface_keeps_dictionary_and_translates_english_gloss(ui):
    ui("ru")
    items = [{"en": "Hi.", "ru": "Привет."}]
    assert g.sentences(items) is items and g.tr("кошка") == "кошка" and g.tr("house", "de") == "дом"


def test_studying_the_interface_language_changes_nothing(ui):
    ui("en")
    assert g.tr("Это кот.", "en") == "Это кот."


def test_scan_of_the_whole_dictionary_asks_no_network(ui, monkeypatch):
    ui("uk")
    monkeypatch.setattr(g, "_attached", True)
    monkeypatch.setattr(g, "online_allowed", lambda: True)
    monkeypatch.setattr(g, "_start", lambda: None)
    g._pending.clear()
    with g.quiet():
        g.tr("тишина")
    assert not g._pending
    for i in range(g.KEEP_PENDING + 5):
        g.tr(f"слово {i}")
    assert len(g._pending) == g.KEEP_PENDING and g._take()[2][0] == f"слово {g.KEEP_PENDING + 4}"
    g._pending.clear()


def test_batch_out_of_step_goes_line_by_line(monkeypatch):
    monkeypatch.setattr("stamina.translator._google", lambda t, sl, tl: "каша" if "\n" in t else t.upper())
    assert g.fetch(["a", "b"], "en", "ru") == ["A", "B"]


def test_labels_change_on_screen():
    tk = pytest.importorskip("tkinter")
    try:
        root = tk.Tk()
    except tk.TclError:
        pytest.skip("нет экрана")
    try:
        a = tk.Label(root, text="Это кот.")
        b = tk.Label(root, text="cat — кошка")
        c = tk.Label(root, text="кошкам")
        g.replace(root, [("Это кот.", "Це кіт."), ("кошка", "кішка")])
        assert [w.cget("text") for w in (a, b, c)] == ["Це кіт.", "cat — кішка", "кошкам"]
    finally:
        root.destroy()


def test_typing_text_gets_the_interface_translation(ui, monkeypatch, tmp_path):
    monkeypatch.setattr(typing_cards, "_path", lambda: tmp_path / "c.json")
    typing_cards.remember("en", [{"en": "It is a cat.", "ru": "Это кот."}])
    _lang, known = typing_cards.lookup("It is a cat.")
    assert g.cached(known["It is a cat."], "uk") == "Це кіт." and g.cached("Это кот.", "ru") == "Это кот."
    assert g.cached("Это кот.", "fr") == ""


def test_uplink_speaks_every_interface_language(ui):
    from stamina import translator
    for code in i18n.LANGS:
        ui(code)
        assert translator.default_target() == code
