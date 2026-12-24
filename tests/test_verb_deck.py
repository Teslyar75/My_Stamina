"""Вкладка ГЛАГОЛЫ: разделы, возврат в конец списка, фильтры, «Фокус», обмен с сайтом."""
from __future__ import annotations

import time
import tkinter as tk
from types import SimpleNamespace

import pytest

from stamina.english import verbs
from stamina.english.progress import Progress
from stamina.languages import lesson_path as lp
from stamina.languages.path_data import VerbDeck
from stamina.mobile_module import sync


@pytest.fixture
def deck(tmp_path):
    return VerbDeck(Progress(path=tmp_path / "english.json"))


def labels(data) -> list[str]:
    return [x["label"] for x in data["items"]]


def test_returned_verbs_go_to_the_end_in_order(deck) -> None:
    every = labels(deck.view())
    assert len(every) == len(verbs.entries()) > 1000
    a, b = every[:2]
    deck.sort(a, "known")
    deck.sort(b, "unknown")
    data = deck.view()
    assert data["counts"] == {"main": len(every) - 2, "known": 1, "unknown": 1}
    assert labels(deck.view(view="known")) == [a] and labels(deck.view(view="unknown")) == [b]
    deck.sort(b, "")
    time.sleep(0.003)
    deck.sort(a, "")
    assert labels(deck.view())[-2:] == [b, a]            # в порядке возврата
    deck.sort(b, "known")                                # с конца списка — снова в «Знаю»
    assert labels(deck.view())[-1] == a


def test_filters_and_search(deck) -> None:
    data = deck.view()
    assert sum(data["kinds"].values()) == len(data["items"])
    assert len(deck.view(kind="irregular")["items"]) == data["kinds"]["irregular"]
    assert all(x["level"] == "A1" for x in deck.view(level="A1")["items"])
    assert labels(deck.view(q="went"))[0] == "go"        # по форме
    assert "write" in labels(deck.view(q="писать"))      # по переводу
    assert deck.view(status=lp.MASTERED)["items"] == []


def test_marks_follow_the_module_rules(deck) -> None:
    deck.sort("go", "known")
    assert deck.item("go")["info"]["status"] == lp.MASTERED
    deck.sort("go", "unknown")                           # «Не знаю» — повторить все времена
    go = deck.item("go")
    assert go["info"]["status"] == lp.NEEDS_REVIEW and {x["status"] for x in go["steps"]} == {lp.NEEDS_REVIEW}
    deck.sort("go", "")
    assert deck.item("go")["info"]["status"] == lp.NOT_STARTED
    deck.record("go", 0, mark="review")
    deck.record("go", 0, score=90)                       # оценка речи снимает ручную отметку
    assert deck.item("go")["steps"][0]["status"] == lp.MASTERED
    deck.record("go", 1, mark="known")
    deck.record("go", 1)
    assert deck.item("go")["steps"][1]["status"] == lp.NOT_STARTED



def test_sync_keeps_the_order_and_one_score_per_tense() -> None:
    data = {"verb_marks": {}, "verb_back": {"go": 50}, "verb_scores": {"go:4": 90}}
    full = {"words": {}, "lists": [], "xp": {}, **data}
    _ch, push, snap = sync.merge_lang("en", full, {"marks": {}, "marks_back": {"be": 70, "go": 20},
                                                  "scores": {"go:past_simple": 80, "be:past_simple": 60}},
                                      {"marks": {"go": "known"}})
    assert full["verb_back"] == {"go": 50, "be": 70} and push["marks_back"] == {"go": 50}
    assert push["scores"] == {"go:past_simple": 90}
    assert full["verb_scores"] == {"go:4": 90, "be:past_simple": 60}      # своё не переписываем
    full["verb_marks"] = {"be": "known"}
    _ch, push, _ = sync.merge_lang("en", full, {"marks_back": {"be": 70}}, snap)
    assert "be" not in full["verb_back"] and push["marks"] == {"be": "known"}


# ------------------------------------------------------------------- экран
class Ctx:
    def __init__(self, progress) -> None:
        self.progress = progress

    def audio_button(self, parent, text, text_fn, **kw):
        return tk.Button(parent, text=text)


@pytest.fixture
def tab(tmp_path):
    from stamina.english.pages_verbs import VerbsTab
    try:
        root = tk.Tk()
    except tk.TclError:
        pytest.skip("Tk display unavailable")
    root.geometry("1200x800")
    page = VerbsTab(root, Ctx(Progress(path=tmp_path / "english.json")))
    page.pack(fill="both", expand=True)
    pump(root)
    yield page
    from stamina import zen_mode
    zen_mode._ACTIVE.clear()
    root.destroy()


def pump(root, ms=400) -> None:
    end = time.time() + ms / 1000
    while time.time() < end:
        root.update()
        time.sleep(0.01)


def test_list_moves_one_card_and_shows_the_end(tab) -> None:
    lst = tab.list
    first, second, third = labels({"items": lst.items[:3]})
    assert list(lst.tiles)[:3] == [first, second, third] and len(lst.tiles) == lst.CHUNK
    tab.sort_verb(second, "known")
    pump(tab)
    assert second not in lst.tiles and len(lst.tiles) == lst.CHUNK and tab.slug == first
    tab.sort_verb(first, "unknown")                      # открытый глагол ушёл — открыт соседний
    assert tab.slug == third
    lst.set("view", "known")
    pump(tab)
    assert list(lst.tiles) == [second]
    tab.sort_verb(second, "")
    assert lst.items == [] and lst.counts["known"] == 0
    lst.set("view", "main")
    lst.to_end()
    pump(tab)
    assert list(lst.tiles)[-1] == second and lst.sf.canvas.yview()[1] > 0.99
    lst.show_above()
    assert len(lst.tiles) == 2 * lst.CHUNK
    order = [w for w in lst.sf.inner.pack_slaves() if w in lst.tiles.values()]
    assert [lst.tiles[x["source_id"]] for x in lst.items[lst.first:lst.last]] == order


def test_swipe_in_side_section_returns_to_main(tab) -> None:
    slug = tab.slug
    tab.mark_verb("known", advance=True)
    tab.list.set("view", "known")
    tab.select_verb(slug)
    tab._on_swipe_start(SimpleNamespace(x_root=300, y_root=10))
    tab._on_swipe_end(SimpleNamespace(x_root=100, y_root=10))
    assert tab.verb_mark(slug) == "" and tab.ctx.progress.verb_returned_at(slug)


def test_menu_focus_and_verb_itself(tab) -> None:
    tab.toggle_menu()
    assert not tab.list.winfo_manager()
    tab.toggle_menu()
    assert tab.list.winfo_manager()
    tab.toggle_focus()
    assert tab.in_focus()
    tab.toggle_focus()
    assert not tab.in_focus()
    tab.select_row(-1)
    tab.on_speech([], 90)
    assert tab.deck.rec(tab.slug)["wordBest"] == 90
    tab.mark_tense(0, "known")
    assert tab.card["steps"][0]["status"] == lp.MASTERED
    assert tab._next_tense(-1) == 1                      # изученное время пропускаем
