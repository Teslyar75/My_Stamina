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


def _lesson(index, *words):
    items = [{"key": f"w:{w}", "kind": "word", "slug": w, "label": w, "n": 2,
              "examples": [{"en": f"The {w} is here.", "ru": "Вот"}, {"en": f"My {w}", "ru": "Мой"}]} for w in words]
    grammar = [{"key": "g:1", "kind": "grammar", "source_id": "1", "label": "Be", "examples": [], "n": 0}]
    return {"id": f"L{index}", "index": index, "topic": "Дом", "part": 0, "style": "num", "blocks": [{"kind": "words", "items": items},
                                                       {"kind": "frequency", "items": items},
                                                       {"kind": "grammar", "items": grammar}]}


def test_rows_of_the_current_lesson(data):
    prog, vocab = data
    words = tc.lesson_words(_lesson(1, "cup", "table"))
    assert [w["word"] for w in words] == ["cup", "table"]           # без повторов и без грамматики
    items, total = tc.rows(prog, vocab, tc.LESSON, per_word=1, lesson=words)
    assert total == 2 and [i["en"] for i in items] == ["The cup is here.", "The table is here."]


def test_current_lesson_follows_the_path(data, monkeypatch):
    from types import SimpleNamespace

    from stamina.languages import path_data
    prog, _vocab = data
    lessons = [_lesson(1, "cup"), _lesson(2, "road"), _lesson(3, "tree")]
    monkeypatch.setattr(path_data, "lessons_of", lambda _p, _lv: lessons)
    pack = SimpleNamespace(code="de", is_english=False, cefr=SimpleNamespace(available=lambda: ["A1", "A2"]))

    def words():
        level, lesson = path_data.current_lesson(pack, prog)
        return level, [w["word"] for w in tc.lesson_words(lesson)]
    assert words() == ("A1", ["cup"])                               # в «Путь» ещё не заходили
    prog.data["path_place"] = {"level": "A2", "n": 2}
    assert words() == ("A2", ["road"])
    prog.data["path_place"]["n"] = 3                                 # перешёл на следующий урок
    assert words() == ("A2", ["tree"])
    prog.data["path_place"] = {"level": "C9", "n": "?"}
    assert words() == ("A1", ["cup"])
