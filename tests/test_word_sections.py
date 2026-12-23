"""Разделы «Основной список / Знаю / Не знаю» в наборах — как в «Мобильном модуле»."""
from __future__ import annotations

import time

import pytest

from stamina.english.pages_sets_split import SetsScannerSplit
from stamina.english.progress import Progress
from stamina.mobile_module import sync
from tests.test_sets_scanner import Ctx, _make_root


def test_marks_are_exclusive_and_return_is_remembered(tmp_path) -> None:
    p = Progress(tmp_path / "english.json")
    p.set_mark("cat", "unknown")
    assert p.mark("cat") == "unknown" and not p.is_known("cat") and not p.returned_at("cat")
    p.set_mark("cat", "known")
    assert p.mark("cat") == "known" and p.is_known("cat")
    p.set_mark("cat", "")
    assert p.mark("cat") == "" and p.returned_at("cat") > 0
    p.set_known("cat", True)                       # галочка сканера и миссии ведут себя так же
    p.set_mark("cat", "unknown")
    assert p.mark("cat") == "unknown" and not p.is_known("cat") and not p.returned_at("cat")
    p.set_mark("dog", "")
    assert not p.returned_at("dog")                # не разбирали — не «возвращённое»
    assert Progress(tmp_path / "english.json").mark("cat") == "unknown"


@pytest.fixture
def page(tmp_path):
    root = _make_root()
    ctx = Ctx(tmp_path)
    ctx.vocab.load_async()
    for _ in range(400):
        if ctx.vocab.ready:
            break
        root.update()
        time.sleep(0.02)
    pg = SetsScannerSplit(root, ctx)
    pg.pack(fill="both", expand=True)
    pg.open_set("top-1000")
    pg._set("sort", "freq")
    root.update()
    yield pg
    root.destroy()


def test_sorting_moves_words_and_returned_go_last(page) -> None:
    p, total = page.ctx.progress, len(page.items)
    a, b, c = [w["slug"] for w in page.items[:3]]
    page._select(b)
    page._mark(a, "unknown")
    page._mark(b, "known")
    assert page._counts == {"main": total - 2, "known": 1, "unknown": 1}
    assert page.items[0]["slug"] == c == page._slug     # открылось соседнее слово
    assert a not in page._rows and len(page._rows) == page.CHUNK
    page.set_view("unknown")
    assert [w["slug"] for w in page.items] == [a]
    page._mark(a, "")
    assert page.items == [] and p.mark(a) == ""
    page.set_view("known")
    time.sleep(0.005)
    page._mark(b, "")
    page.set_view("main")
    assert [w["slug"] for w in page.items[-2:]] == [a, b] and page._counts["main"] == total
    page._set("sort", "random")
    assert [w["slug"] for w in page.items[-2:]] == [a, b]


def test_scanner_checkbox_moves_the_word(page) -> None:
    slug = page.items[0]["slug"]
    page._select(slug)
    page.scanner.toggle_known()
    assert page._counts["known"] == 1 and slug not in page._rows


def _srv(**kw) -> dict:
    return {"known": [], "not_known": [], "unsure": [], "back": {}, **kw}


def _loc(words) -> dict:
    return {"words": words, "cards": {}, "lists": [], "xp": {"total": 0, "by_day": {}, "awarded": {}}}


def test_sections_exchange_with_server() -> None:
    d = _loc({"cat": {"unsure": True}, "dog": {"known": False, "back": 50}})
    _, push, snap = sync.merge_lang("en", d, _srv(unsure=["owl"], back={"fox": 70, "dog": 20}), {})
    assert d["words"]["owl"]["unsure"] and d["words"]["fox"]["back"] == 70
    assert push["unsure"] == ["cat"] and push["back"] == {"dog": 50} and "unsure_off" not in push
    assert snap["unsure"] == ["cat", "owl"]
    # повторный обмен молчит
    changed, push, _ = sync.merge_lang("en", d, _srv(unsure=["cat", "owl"], not_known=["cat", "owl"],
                                                     back={"dog": 50, "fox": 70}), snap)
    assert not changed and push == {}


def test_section_changes_travel_both_ways() -> None:
    base = {"unsure": ["cat", "dog", "owl"], "known": ["fox"]}
    d = _loc({"cat": {"known": True}, "dog": {"unsure": True}, "owl": {"back": 90}, "fox": {"known": True}})
    _, push, snap = sync.merge_lang(
        "en", d, _srv(unsure=["cat", "owl", "fox"], not_known=["cat", "owl", "fox", "dog"], back={"dog": 80}), base)
    w = d["words"]
    assert push["known"] == ["cat"] and push["unsure_off"] == ["cat", "owl"] and push["back"] == {"owl": 90}
    assert not w["dog"].get("unsure") and w["dog"]["back"] == 80       # вернули в вебе
    assert w["fox"]["unsure"] and not w["fox"]["known"]                # в вебе переложили в «Не знаю»
    assert snap["unsure"] == ["fox"] and snap["known"] == ["cat"]
