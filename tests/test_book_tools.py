"""Инструменты читалки: поиск, слово, отметки; плеер, голоса, клавиши — на живой странице."""
from __future__ import annotations

import time
import types

import pytest

from stamina.speedread import book_tools as bt
from stamina.ui.experienced import open_leaf
from tests.test_experienced_ui import xp_app  # noqa: F401

TEXT = "\n\n".join(["Глава 1"] + [f"Ещё один вечер номер {i}. Старый паромщик зажёг фонарь и сел у воды." for i in range(40)]
                   + ["Глава 2"] + [f"Утро номер {i}. Река молчала, и только весло плескало вдали." for i in range(40)])


def pump(app, seconds):
    end = time.time() + seconds
    while time.time() < end:
        app.update()
        time.sleep(0.01)


def test_find_ignores_case_yo_and_spaces():
    text = "Ещё не вечер.\n\nЕЩЕ  не поздно."
    assert [text[a:b] for a, b in bt.find_all(text, "еще не")] == ["Ещё не", "ЕЩЕ  не"]
    assert bt.find_all(text, "  ") == [] and bt.find_all("a.b", "a+b") == []
    assert len(bt.find_all("а" * 50, "а", limit=7)) == 7


def test_word_and_phrase_around_a_character():
    text = "Он сказал: «Кто-то идёт».\n\nIt isn't late. Go home."
    assert text[slice(*bt.word_span(text, text.index("то идёт")))] == "Кто-то"
    assert text[slice(*bt.word_span(text, text.index("n't")))] == "isn't"
    assert bt.word_span(text, 2) is None
    assert text[slice(*bt.phrase_span(text, text.index("late")))] == "It isn't late."
    assert text[slice(*bt.phrase_span(text, text.index("home")))] == "Go home."


def test_mark_finds_its_place_after_trimming():
    mark = {"start": 20, "end": 25, "text": "фонарь", "ts": 1}
    assert bt.settle_mark(mark, "Он зажёг фонарь.")["start"] == 9
    assert bt.settle_mark(mark, "Темно.") is None


@pytest.fixture(params=["1500x900", "1024x740"])
def book(request, xp_app, monkeypatch):  # noqa: F811
    monkeypatch.setattr(bt.edge_engine.tts_edge, "ready", lambda: True)
    app = xp_app(slides=False)
    app.geometry(request.param + "+0+0")
    open_leaf(app, "speedread:book")
    scr = app.screens["speedread"]
    scr.lib.upsert_from_cargo(TEXT, TEXT, {})
    page = scr.pages["book"]
    page.set_mode("spread")
    page.open(scr.lib.ids()[0])
    open_leaf(app, "speedread:book")            # пустая полка увела в «Библиотеку»
    end = time.time() + 5
    while time.time() < end and not (page._drawn and len(page._pages) > 1):
        pump(app, 0.1)
    pump(app, 0.3)
    page.pump = lambda s=0.2: pump(app, s)
    page.said = []

    class Quiet:
        available, last_error, notice, name = True, "", "", "quiet"

        def speak(self, text, **kw):
            page.said.append((text, kw.get("voice")))
            return len(page.said)

        def poll(self):
            return []

        def stop(self):
            pass

        close = _cancel = stop
    from stamina.voice import engine
    monkeypatch.setattr(engine, "make_engine_for", lambda spec="": (Quiet(), spec.partition(":")[2]))
    return page


def test_every_drawn_word_is_where_the_text_says(book):
    for mode in ("spread", "page"):
        book.set_mode(mode)
        book.pump()
        assert book._drawn
        for ln in book._drawn:
            words = list(book._line_words(ln))
            assert " ".join(book.text[a:b] for a, b, _x, _y in words).split() == book._drawn[ln][2].split()
            for a, _b, x0, x1 in words:
                y = book._drawn[ln][1] + 3
                assert a <= book._char_at(types.SimpleNamespace(x=(x0 + x1) // 2, y=y)) < _b


def test_scroll_mode_places(book):
    book.set_mode("scroll")
    book.pump()
    a = book.text.index("паромщик")
    assert book.scroll_view.get(book._char_to_tk(a), book._char_to_tk(a + 8)) == "паромщик"
    assert book._tk_index_to_char(book.scroll_view.index(book._char_to_tk(a))) == a


def test_search_turns_the_page(book):
    book.toggle_find()
    book.find("утро номер 39")
    book.pump()
    a, b = book._page_range()
    assert a <= book.text.index("Утро номер 39") < b
    assert book.spread.find_withtag("marks") and book.lbl_find.cget("text") == "1 / 1"
    x0, y0, x1, y1 = next(iter(book._span_boxes(*book._find[0])))
    px0 = book._panel.winfo_rootx() - book.spread.winfo_rootx()
    py0 = book._panel.winfo_rooty() - book.spread.winfo_rooty()
    assert (x1 <= px0 or x0 >= px0 + book._panel.winfo_width()
            or y1 <= py0 or y0 >= py0 + book._panel.winfo_height()), "панель закрыла найденное"
    book.toggle_find()
    assert not book._panel_visible() and not book.spread.find_withtag("marks")


def test_bookmark_quote_and_note(book):
    book.bookmark_here()
    a = book.text.index("Старый паромщик")
    book.add_mark(a, a + 15)
    assert [m["end"] > m["start"] for m in book.marks()] == [False, True]
    assert len(book.spread.find_withtag("marks")) >= 2
    book.note_mark(book.marks()[1]["ts"], " красиво ")
    book.toggle_marks()
    book.pump()
    assert book.marks()[1]["note"] == "красиво"
    book.bookmark_here()
    assert len(book.marks()) == 1


def test_player_opens_with_every_button_visible(book):
    assert not book._player_open()
    book.player_toggle()
    book.pump(0.5)
    row = book.player_row
    assert book.said and book.tts.state == "playing" and row.winfo_ismapped()
    right = row.winfo_rootx() + row.winfo_width()
    assert all(w.winfo_ismapped() and w.winfo_rootx() + w.winfo_width() <= right for w in row.winfo_children())
    book._speech_status("голос Windows · вслух · 12% · ≈ 25 мин")
    book.pump()
    assert book.lbl_speech.winfo_width() >= book.lbl_speech.winfo_reqwidth(), "состояние чтения обрезано"
    bottom = book.bot_bar.winfo_rooty() + book.bot_bar.winfo_height()
    assert all(w.winfo_rooty() + w.winfo_height() <= bottom for w in row.winfo_children()), "строка ушла под край"
    book.enter_fullscreen()
    book.pump(0.7)
    assert book.player_row.winfo_ismapped()
    book.exit_fullscreen()
    book.pump(0.3)
    book.player_close()
    assert book.tts.state == "idle" and book.player_row is None


def test_voice_follows_the_language_of_the_book(book):
    assert book._speech_voice() == "edge:ru-RU-DmitryNeural"
    book.set_voice("edge:ru-RU-SvetlanaNeural")
    book.set_voice("edge:en-GB-SoniaNeural")
    assert book._speech_voice() == "edge:ru-RU-SvetlanaNeural"
    book.st["book_speech_lang"] = "en"
    assert book._speech_voice() == "edge:en-GB-SoniaNeural"
    book.st["book_speech_lang"] = "pl"
    assert book._speech_voice() == ""
    book.st["book_speech_lang"] = ""
    book.set_voice("windows")
    assert book._speech_voice() == ""


def test_reading_from_the_clicked_phrase_and_sleep(book):
    a = book.text.index("Утро номер 5.")
    book.read_from(a)
    assert book.said[-1][0].startswith("Утро номер 5")
    book._sleep_at = 1.0
    assert book._sleep_due()
    book._sleep_now()
    assert book.tts.state == "paused" and not book._sleep_due()


def test_chapter_bounds(book):
    a, b = book.chapter_span(book.text.index("Утро номер 3."))
    assert book.text[a:].startswith("Глава 2") and b == len(book.text)
    book.chapters = []
    assert book.chapter_span(0) == (0, len(book.text))


def test_word_card(book, monkeypatch):
    class Tr:
        def request(self, *_a, **_kw):
            pass

        def cached(self, *_a):
            return "ferryman"

        def poll(self):
            return []
    monkeypatch.setattr(book.ctx.app, "get_translator", lambda: Tr(), raising=False)
    ln = next(iter(book._drawn))
    word = next(w for n in book._drawn for w in book._line_words(n) if book.text[w[0]:w[1]].startswith("паромщик"))
    ln = next(n for n in book._drawn if word in list(book._line_words(n)))
    book.on_word(types.SimpleNamespace(x=int(word[2]) + 5, y=book._drawn[ln][1] + 4, widget=book.spread))
    assert book._panel_name == "word" and book.lbl_word.cget("text") == "ferryman"
    book._on_esc_speech()
    assert not book._panel_visible()


def test_look_keeps_the_place(book):
    book._goto_char(book.text.index("Утро номер 20"))
    place = book._page_start_char()
    book.toggle_aa()
    book.set_look("book_margin", "wide")
    book.pump(0.4)
    a, b = book._page_range()
    assert a <= place < b
