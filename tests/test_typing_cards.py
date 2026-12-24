"""Предложения из карточек слов для слепой печати."""
from __future__ import annotations

import json

import pytest

from stamina import storage
from stamina.english import typing_cards as tc
from stamina.english.progress import Progress
from stamina.text_processing import process_text
from stamina.translator import Segments, Translator


class Vocab:
    def __init__(self, words):
        self.by = {w["slug"]: w for w in words}

    def get(self, slug):
        return self.by.get(slug)

    def sentences(self, w):
        return w["sentences"]

    def sentence_count(self, w):
        return len(w["sentences"])


def _w(slug, rank, *sents):
    return {"slug": slug, "word": slug, "rank": rank, "sentences": [{"en": e, "ru": r} for e, r in sents]}


@pytest.fixture
def data(tmp_path, monkeypatch):
    monkeypatch.setattr(storage, "DATA_DIR", tmp_path)
    vocab = Vocab([_w("cat", 5, ("The cat sleeps.", "Кот спит."), ("A cat", "Кот")),
                   _w("dog", 2, ("The dog runs.", "Пёс бежит.")),
                   _w("sun", 1, ("The sun is up. It is hot!", "Солнце взошло. Жарко!")),
                   _w("bare", 3)])
    prog = Progress(path=tmp_path / "english.json")
    prog.set_mark("cat", "unknown")
    prog.set_mark("dog", "unknown")
    prog.set_mark("bare", "unknown")
    prog.add_card("sun")
    return prog, vocab


def test_sources_and_rows(data):
    prog, vocab = data
    counts = {sid: n for sid, _name, n in tc.sources(prog, vocab)}
    assert counts["unknown"] == 2 and counts["review"] == 1 and counts["study"] == 3 and counts["known"] == 0
    items, total = tc.rows(prog, vocab, "unknown", per_word=2)
    assert [i["en"] for i in items] == ["The dog runs.", "The cat sleeps.", "A cat."] and total == 3
    page, total = tc.rows(prog, vocab, "study", per_word=1, limit=2, offset=2)
    assert total == 3 and [i["slug"] for i in page] == ["sun"]


def test_lists_are_sources(data):
    prog, vocab = data
    lst = prog.create_list("Еда")
    prog.toggle_in_list(lst["id"], "cat")
    assert (f"list:{lst['id']}", "Еда", 1) in tc.sources(prog, vocab)
    assert tc.rows(prog, vocab, f"list:{lst['id']}")[0][0]["ru"] == "Кот спит."


def test_card_translation_per_sentence(data):
    """Каждая карточка — один фрагмент, даже если в ней два предложения или два слова."""
    items, _ = tc.rows(*data, "study", per_word=2)
    tc.remember("en", items)
    text = tc.join(items)
    lang, known = tc.lookup(text)
    assert lang == "en"
    adapted = process_text(text)
    segs = Segments(adapted, text, process_text, known=known)
    assert segs.from_original and segs.sources == [i["en"] for i in items]
    i = segs.index_at(adapted.index("it is hot"))
    assert known[segs.sources[i]] == "Солнце взошло. Жарко!"


def test_foreign_words_are_not_split(data):
    items = [{"en": "Acabo de salir.", "ru": "Я только что вышел."}, {"en": "¿Has dormido?", "ru": "Ты спал?"}]
    tc.remember("es", items)
    text = tc.join(items)
    assert process_text(text, glue=True) != process_text(text, glue=False)
    assert tc.keep_glue(text, True) is False
    assert process_text(text, glue=tc.keep_glue(text, True)) == "acabo de salir has dormido"
    assert tc.keep_glue("Обычный текст книги.", True) is True


def test_own_text_is_untouched(data):
    tc.remember("es", [{"en": "Hola.", "ru": "Привет."}])
    assert tc.lookup("Hola.\nсвоя строка\nещё одна") == ("", {})
    text = "First sentence here. Second sentence is longer."
    assert Segments(process_text(text), text, process_text).sources == ["First sentence here.", "Second sentence is longer."]


def test_memory_survives_broken_file_and_is_bounded(data, monkeypatch):
    monkeypatch.setattr(tc, "KEEP", 2)
    tc.remember("en", [{"en": f"S{i}.", "ru": ""} for i in range(5)])
    assert list(tc.load()) == ["S3.", "S4."]
    tc._path().write_text("{", encoding="utf-8")
    assert tc.load() == {} and tc.lookup("S4.") == ("", {})


def test_put_many_needs_no_network():
    tr = Translator()
    tr.put_many({"Hola.": "Привет.", "Sin.": ""}, "es", "ru")
    assert tr.cached("Hola.", "es", "ru") == "Привет."
    assert tr.cached("Sin.", "es", "ru") is None


def test_saved_file_is_json(data):
    tc.remember("de", [{"en": "Hallo.", "ru": "Привет."}])
    assert json.loads(tc._path().read_text(encoding="utf-8"))["items"] == {"Hallo.": ["de", "Привет."]}
