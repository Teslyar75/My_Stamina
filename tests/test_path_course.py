"""«Путь» A1–C2 на десктопе: уроки, доступ, отметки, хранение и обмен с сайтом."""
from __future__ import annotations

import json
from types import SimpleNamespace

import pytest

from stamina.english import langpack
from stamina.english.progress import Progress
from stamina.languages import lesson_path as lp
from stamina.languages import path_data
from stamina.mobile_module import sync


def _course(tmp_path, code="en"):
    pack = langpack.get(code)
    if code == "en":
        prog = Progress(path=tmp_path / "english.json")
    else:
        prog = pack.make_progress(None)
        prog.path = tmp_path / f"lang_{code}.json"
    return path_data.course(SimpleNamespace(lang=pack, progress=prog))


@pytest.fixture()
def en(tmp_path):
    return _course(tmp_path)


def _first(course, level, kind):
    return next(b for x in path_data.lessons_of(course.pack, level) for b in x["blocks"] if b["kind"] == kind)["items"][0]


def test_every_level_has_lessons(en) -> None:
    assert en.levels[0] == "A1" and en.levels[-1] == "C2"
    counts = [len(path_data.lessons_of(en.pack, level)) for level in en.levels]
    assert counts == [43, 48, 43, 44, 46, 48, 33, 33]        # столько же отдаёт сайт
    first = path_data.lessons_of(en.pack, "A1")[0]
    assert [b["kind"] for b in first["blocks"]] == ["words", "frequency", "grammar", "verbs", "phrasal", "formation"]


@pytest.mark.parametrize("code", ["de", "es", "fr", "it"])
def test_other_languages(tmp_path, code) -> None:
    c = _course(tmp_path, code)
    for level in c.levels:
        assert path_data.lessons_of(c.pack, level), (code, level)
        assert c.locked(level) is None
    it = _first(c, c.levels[0], "words")
    card = c.card(it)
    assert card["steps"] and it["key"].startswith(f"{code}:w:")


def test_levels_open_in_order(en) -> None:
    assert en.locked("A1") is None
    level, need, now = en.locked("C2")
    assert (level, now) == ("C1", 0) and need > 0


def test_every_card_opens(en) -> None:
    for kind in ("words", "grammar", "verbs", "phrasal", "formation"):
        it = _first(en, "A1", kind)
        card = en.card(it)
        assert card["steps"] and all(s["en"] for s in card["steps"]), kind
    assert len(en.card(_first(en, "A1", "verbs"))["steps"]) == 12
    assert en.card(_first(en, "A1", "grammar"))["theory"]


def test_marks_reach_view_and_file(en, tmp_path) -> None:
    it = _first(en, "A1", "words")
    en.record(it, mark="known")
    assert en.view("A1").item(it)["status"] == lp.MASTERED
    saved = json.loads((tmp_path / path_data.FILE).read_text(encoding="utf-8"))
    assert saved["progress"][it["key"]]["known"] is True
    en.record(it, mark="review")
    assert en.view("A1").item(it)["status"] != lp.MASTERED


def test_verb_scores_are_shared_with_verbs_page(en) -> None:
    it = _first(en, "A1", "verbs")
    en.record(it, step=0, score=91)
    en.record(it, step=0, score=60)
    en.record(it, mark="known")
    data = en.progress.data
    assert data["verb_scores"][f"{it['source_id']}:present_simple"] == 91
    assert data["verb_marks"][it["source_id"]] == "known"


def test_known_from_other_pages_counts(en) -> None:
    it = _first(en, "A1", "phrasal")
    en.progress.data["phrasal_known"] = [it["source_id"]]
    assert en.view("A1").item(it)["status"] == lp.IN_PROGRESS      # знакомо, но в уроке ещё не проверено


def test_broken_file_does_not_break_page(tmp_path) -> None:
    (tmp_path / path_data.FILE).write_text("{oops", encoding="utf-8")
    assert path_data.Store(tmp_path).progress == {}


def test_exchange_with_server_converges() -> None:
    mine = {"w:case": lp.record_example(None, 0, 90), "w:book": lp.set_known(None, True)}
    theirs = {"w:case": lp.record_example(None, 1, 85), "v:be": lp.record_example(None, 3, 88)}
    keep, push = sync.merge_path(mine, theirs)
    assert set(keep) >= {"v:be", "w:case"} and set(push) >= {"w:book", "w:case"}
    assert set(keep["w:case"]["examples"]) == {"0", "1"}
    mine.update(keep)
    theirs.update(push)
    assert sync.merge_path(mine, theirs) == ({}, {})
    assert not sync.is_empty({"path": push}, 0) and sync.is_empty({"path": {}}, 0)
