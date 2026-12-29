"""Очистка книги для скорочтения: признаки, ответы ИИ, вырезание и место чтения."""
from __future__ import annotations

import json

import pytest

from stamina import book_trim as bt

P = "Он вышел на улицу и долго смотрел на пустую дорогу, по которой никто не ехал. " * 4
RU = "\n\n".join([
    "Иван Петров", "ДОРОГА", "УДК 821\nISBN 978-5-00-000000-0\n© Издательство «Маяк», 2020",
    "СОДЕРЖАНИЕ", "Глава 1. Утро", "Глава 2. День", "Предисловие", "Критик. " + P, "Критик ещё. " + P,
    "Посвящается маме",
    "Глава 1", "Первая. " + P, "— 12 —", "Вторая. " + P, "[1] Сноска переводчика.", "Глава 2", "Третья. " + P,
    "Четвёртая. " + P, "Пятая. " + P, "Шестая. " + P, "Седьмая. " + P, "Восьмая. " + P, "Эпилог", "Девятая. " + P,
    "Примечания", "1. Река в Сибири.", "Об авторе", "Иван Петров родился в 1970 году.",
]) + "\n"


def kinds(plan):
    return [(x["kind"], x["ranges"], x["sure"]) for x in plan["items"]]


def test_rules_find_everything_around_the_story() -> None:
    p = bt.plan(RU)
    assert p["by"] == "rules" and p["blocks"] == 28
    assert kinds(p) == [
        ("publisher", [[0, 2]], True), ("contents", [[3, 5]], True), ("preface", [[6, 9]], True),
        ("notes", [[24, 25]], True), ("about", [[26, 27]], True), ("pages", [[12, 12], [14, 14]], True)]
    text = bt.cut(RU, [r for x in p["items"] for r in x["ranges"]])
    assert text.startswith("Глава 1\n\nПервая.") and text.endswith("Девятая. " + P + "\n")
    assert "Критик" not in text and "Сноска" not in text and "Эпилог" in text


@pytest.mark.parametrize("text", [
    "\n\n".join(["PRIDE AND PREJUDICE", "By Jane Austen", "Chapter 1", *[f"{i} " + P for i in range(30)]]),
    "\n\n".join(["1", P * 20, "2", P * 20, "3", P * 20, "4", P * 20, "5", P * 20, "6", P * 20]),
    "\n\n".join(["Часть первая", "Глава 1", *[P] * 12]),
])
def test_clean_books_lose_nothing_by_default(text) -> None:
    p = bt.plan(text)
    assert [x for x in p["items"] if x["sure"]] == []


def test_contents_lines_are_not_the_first_chapter() -> None:
    text = "\n\n".join(["Contents", "Chapter 1", "Chapter 2", "Chapter 3", "Preface", P, P, "Chapter 1", *[P] * 12])
    got = kinds(bt.plan(text))
    assert got == [("contents", [[0, 3]], True), ("preface", [[4, 6]], True)]


def test_contents_right_before_the_first_book() -> None:
    text = "\n\n".join(["Contents", "Chapter 1", "Chapter 2", "Chapter 3", "Book One", "Chapter 1", *[P] * 12])
    assert kinds(bt.plan(text)) == [("contents", [[0, 3]], True)]


def test_own_introduction_is_offered_but_not_ticked() -> None:
    text = "\n\n".join(["Введение", P, P, "Глава 1", *[P] * 12])
    assert kinds(bt.plan(text)) == [("preface", [[0, 2]], False)]


def test_book_without_blank_lines_is_split_by_lines() -> None:
    text = "\n".join(["Содержание", "Глава 1", "Глава 2", "Глава 1", *[P.strip()] * 10])
    p = bt.plan(text)
    assert kinds(p) == [("contents", [[0, 2]], True)]
    assert bt.cut(text, [[0, 2]]) == "\n".join(["Глава 1", *[P.strip()] * 10]) + "\n"


def test_ai_names_numbers_and_text_stays_word_for_word() -> None:
    seen = []

    def ask(q):
        seen.append(q)
        return 'Вот: [{"from": 0, "to": 9, "kind": "preface"}, {"from": 24, "to": 99, "kind": "x"}, {"from": "?"}]'

    p = bt.plan(RU, ask, "Дорога")
    assert p["by"] == "ai" and len(seen) == 1
    assert "«Дорога»" in seen[0] and "10 [2] Глава 1" in seen[0] and P not in seen[0]
    assert kinds(p)[:2] == [("preface", [[0, 9]], True), ("other", [[24, 27]], True)]
    assert kinds(p)[2][0] == "pages"


@pytest.mark.parametrize("reply", ["", "Не могу", "[1, 2", '{"a": 1}'])
def test_silent_ai_falls_back_to_rules(reply) -> None:
    assert bt.plan(RU, lambda _q: reply)["by"] == "rules"


def test_ai_empty_answer_means_clean_book() -> None:
    p = bt.plan(RU, lambda _q: "[]")
    assert p["by"] == "ai" and [x["kind"] for x in p["items"]] == ["pages"]


def test_ai_that_takes_too_much_is_not_ticked() -> None:
    p = bt.plan(RU, lambda _q: json.dumps([{"from": 0, "to": 20, "kind": "preface"}]))
    assert not any(x["sure"] for x in p["items"] if x["kind"] == "preface")


def test_ai_is_asked_on_while_the_preface_goes_on() -> None:
    text = "\n\n".join([f"{i} " + P for i in range(600)])
    asked = []

    def ask(q):
        first = int(q.splitlines()[-bt.WINDOW].split()[0])
        asked.append(first)
        return json.dumps([{"from": 0, "to": 149, "kind": "preface"}]) if "начало" in q else "[]"

    p = bt.plan(text, ask)
    assert asked == [0, 110, 490]
    assert bt.cut(text, [r for x in p["items"] for r in x["ranges"]]).startswith("150 ")


def test_reading_place_moves_with_the_text() -> None:
    ranges = [r for x in bt.plan(RU)["items"] for r in x["ranges"]]
    new = bt.cut(RU, ranges).split()
    old = RU.split()
    for i, w in enumerate(old):
        if w in ("Первая.", "Третья.", "Девятая."):
            assert new[bt.move_word(RU, ranges, i)] == w
    assert bt.move_word(RU, ranges, 0) == 0
    assert bt.move_word(RU, ranges, 10**9) == len(new)


def test_library_keeps_the_full_book(tmp_path) -> None:
    from stamina.library import Library
    lib = Library(tmp_path / "library")
    full = lib.add(RU, title="Дорога", author="Петров")
    lib.set_position(full["id"], "reading", RU.split().index("Третья."))
    ranges = [r for x in bt.plan(RU)["items"] for r in x["ranges"]]
    new = lib.add_trimmed(full["id"], ranges)
    assert new["id"] != full["id"] and new["author"] == "Петров" and "Дорога" in new["title"]
    text = lib.original(new["id"])
    assert text.split()[new["positions"]["reading"]["word"]] == "Третья."
    assert "Критик" not in text and "критик" not in lib.prepared(new["id"])
    assert lib.original(full["id"]) == RU
    assert lib.add_trimmed(full["id"], ranges)["id"] == new["id"]
    assert lib.add_trimmed(full["id"], [[0, 999]]) is None


def test_window_returns_ticked_ranges() -> None:
    import tkinter as tk

    from stamina.book_trim_dialog import TrimWindow
    try:
        root = tk.Tk()
    except tk.TclError:
        pytest.skip("нет дисплея")
    try:
        p, got = bt.plan(RU), []
        w = TrimWindow(root, p, got.append)
        assert len(w.vars) == len(p["items"])
        w.vars[0].set(False)
        assert str(sum(x["words"] for x in p["items"][1:])) in w.total.cget("text")
        w._apply()
        assert got == [[r for x in p["items"][1:] for r in x["ranges"]]]
        w = TrimWindow(root, p, got.append)
        w._all(False)
        w._apply()
        assert len(got) == 1
    finally:
        root.destroy()


def test_search_does_not_wait_for_a_silent_agent(monkeypatch) -> None:
    import threading

    from stamina import book_trim_dialog as dlg
    gate, jobs, got = threading.Event(), [], []
    monkeypatch.setattr(dlg, "asker", lambda: lambda _q: gate.wait(5) and "")
    app = type("App", (), {"after": lambda self, _ms, fn: jobs.append(fn)})()
    s = dlg.Search(app, RU, "", got.append)
    jobs.pop()()
    assert got == [] and len(jobs) == 1
    s.skip()
    jobs.pop()()
    gate.set()
    assert got[0]["by"] == "rules" and len(got) == 1 and jobs == []


def test_patterns_are_understood_by_go_and_browser() -> None:
    raw = (bt.Path(bt.__file__).parent / "book_trim.json").read_text(encoding="utf-8")
    assert "\\\\W" not in raw and "\\\\w" not in raw and "(?!" not in raw and "(?=" not in raw


def test_shared_examples_with_site_go_and_reader() -> None:
    """Те же примеры проверяют Go-ядро и мобильная читалка: правишь правила — обнови файл всюду."""
    from pathlib import Path
    data = json.loads((Path(__file__).parent / "data_book_trim.json").read_text(encoding="utf-8"))
    for c in data["cases"]:
        assert bt.plan(c["text"]) == c["plan"]
        ranges = [r for x in c["plan"]["items"] for r in x["ranges"]]
        assert bt.cut(c["text"], ranges) == c["cut"]
        assert [[w, bt.move_word(c["text"], ranges, w)] for w, _n in c["moves"]] == c["moves"]
    for a in data["ai"]:
        got = bt.plan(data["cases"][0]["text"], lambda _q, r=a["reply"]: r)
        assert (got["by"], got["items"]) == (a["by"], a["items"])
