"""Показатель прохождения на превью: честный процент и верный подсчёт по сохранённым данным."""
import tkinter as tk
from types import SimpleNamespace

import pytest

from stamina import progress_mark as pm
from stamina.lounge import passed
from stamina.lounge.screen import GAMES

BY_ID = {g["id"]: g["cls"] for g in GAMES}


@pytest.mark.parametrize("done, total, want", [(0, 0, 0), (0, 9, 0), (1, 5000, 1), (12, 48, 25), (999, 1000, 99),
                                               (48, 48, 100), (60, 48, 100)])
def test_percent_is_honest(done, total, want):
    assert pm.percent(done, total) == want


def test_caption_and_label():
    assert pm.caption(12, 48) == "12 / 48 · 25%" and pm.caption(12, 48, short=True) == "25%"
    assert pm.with_percent("ПРОЙДЕНО: 12 / 48") == "ПРОЙДЕНО: 12 / 48 · 25%"
    assert pm.with_percent("нет данных") == "нет данных"


def test_every_game_with_an_end_has_progress(monkeypatch, tmp_path):
    monkeypatch.setattr("stamina.terraformer_trainer.blueprint_path", lambda: tmp_path / "none.json")
    endless = {gid for gid, cls in BY_ID.items() if passed.of(cls, {}) is None}
    assert endless == {"tetris", "snake", "breakout"}
    assert all(passed.of(cls, {})[0] == 0 < passed.of(cls, {})[1] for gid, cls in BY_ID.items() if gid not in endless)


def test_saved_progress_is_counted():
    docker = BY_ID["docker_trainer"]
    ids = [m["id"] for m in docker.missions if m["id"] != "sandbox"]
    data = {"docker_trainer": {"earned": {ids[0]: 10, ids[1]: 10, "sandbox": 5, "нет такой": 1}},
            "vim_trainer": {"completed": [0, 1, 2, 10 ** 6]},
            "courses": {"sql": {"items": {passed_id: {"done": True} for passed_id in _course_ids("sql")[:3]}}}}
    assert passed.of(docker, data) == (2, len(ids))
    assert passed.of(BY_ID["vim_trainer"], data)[0] == 3
    assert passed.of(BY_ID["course_sql"], data)[0] == 3
    assert passed.of(docker, {"docker_trainer": {"completed": [0, 1]}}) == (2, len(ids))      # старая запись


def _course_ids(course):
    from stamina.lounge.courses import loader
    return [it["id"] for les in loader.lessons(course) for it in les["items"]]


def test_mark_draws_and_hides_when_no_data():
    try:
        root = tk.Tk()
    except tk.TclError:
        pytest.skip("нет дисплея")
    try:
        root.geometry("300x60+10+10")
        mark = pm.ProgressMark(root)
        mark.pack(fill="x")
        root.update()
        assert not mark.find_withtag("mark")
        mark.set(12, 48)
        texts = [mark.itemcget(i, "text") for i in mark.find_withtag("mark") if mark.type(i) == "text"]
        bars = [mark.coords(i) for i in mark.find_withtag("mark") if mark.type(i) == "rectangle"]
        assert texts == ["12 / 48 · 25%"]
        assert abs((bars[1][2] - bars[1][0]) / (bars[0][2] - bars[0][0]) - 0.25) < 0.05
        mark.set(0, 0)
        assert not mark.find_withtag("mark")
    finally:
        root.destroy()


@pytest.mark.parametrize("target", ["grammar", "verbs", "phrasal", "word_formation", "cefr", "frequency"])
def test_lesson_sections_know_their_size(target, tmp_path):
    from stamina.english import langpack
    from stamina.english.pages_lessons import LessonsPage
    from stamina.english.progress import Progress
    from stamina.english.vocab import Vocab
    ctx = SimpleNamespace(progress=Progress(tmp_path / "p.json"), vocab=Vocab(), lang=None)
    ctx.vocab.load()
    ctx.lang = langpack.of(ctx)
    page = SimpleNamespace(ctx=ctx, _pack_of_lang=lambda: ctx.lang)
    done, total = LessonsPage._passed(page, target)
    assert done == 0 and total > 0


def test_lessons_page_fills_marks_after_opening(tmp_path):
    from stamina.english import langpack
    from stamina.english.pages_lessons import LessonsPage
    from stamina.english.progress import Progress
    from stamina.english.vocab import Vocab
    try:
        root = tk.Tk()
    except tk.TclError:
        pytest.skip("нет дисплея")
    try:
        ctx = SimpleNamespace(progress=Progress(tmp_path / "p.json"), vocab=Vocab(), lang=None)
        ctx.vocab.load()
        ctx.lang = langpack.of(ctx)
        ctx.progress.grammar_mark(1, 10, 10)
        page = LessonsPage(root, ctx)
        page.pack()
        assert not any(m.total for m in page._marks.values())       # открытие ничего не считает
        done = tk.BooleanVar(root, False)
        root.after(8000, lambda: done.set(True))
        while not done.get() and not page._marks["frequency"].total:
            root.update()
        assert page._marks["grammar"].text.startswith("1 / ")
        assert not page._marks["search"].winfo_manager()
    finally:
        root.destroy()
