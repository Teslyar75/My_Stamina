"""Экран «ЗАДАНИЯ» в кабине: без сети ученик работает дальше, учитель видит группу."""
from __future__ import annotations

from types import SimpleNamespace

from tests.test_achievements_ui import _texts
from tests.test_homework import task
from tests.test_lang_nav_groups import _pump, scr  # noqa: F401 — готовая кабина

from stamina import homework, pilots
from stamina.mobile_module import service

WORDS = [{"key": k, "lang": "en", "kind": "word", "label": w, "translation": ru, "ipa": "", "sentences": []}
         for k, w, ru in (("a", "cat", "кот"), ("b", "dog", "пёс"))]


def _wait(app, ready) -> None:
    for _ in range(60):
        _pump(app, 0.05)
        if ready():
            return
    raise AssertionError("не дождались")


def test_work_without_network(scr, monkeypatch):  # noqa: F811
    app, _s = scr
    pilots.activate(pilots.create("Mila")["id"])

    def off(*_a, **_k):
        raise service.SyncError(0)

    monkeypatch.setattr(service, "_request", off)
    folder = pilots.active_dir()
    homework.save(folder, [task(exercises=WORDS)], 1)
    app.show("homework")
    page = app.screens["homework"]
    board = page.board
    _wait(app, lambda: any("Нет связи" in t for t in _texts(board)))
    assert "(1)" in page.tabs["board"]._text and not page.tabs["teach"].winfo_ismapped()
    board.open(homework.tasks(folder)[0])
    board.fields["text"].insert(0, "cat")
    board.submit()
    board.submit()                                     # двойное нажатие второй ответ не создаёт
    _wait(app, lambda: board.result is not None)
    assert homework.waiting(folder) == 1 and any("Верно" in t for t in _texts(board))
    board.go()
    assert board.ex["label"] == "dog"
    page.on_key(SimpleNamespace(keysym="Escape"))
    assert board.task is None and app.current == "homework"
    page.on_key(SimpleNamespace(keysym="Escape"))
    assert app.current == "log"


def test_teacher_gives_and_reads_quick_test(scr, monkeypatch):  # noqa: F811
    app, _s = scr
    pilots.activate(pilots.create("Vera")["id"])
    cell = {"task_id": 5, "title": "Срез", "state": "done", "late": False, "device": False, "done_items": 2, "total_items": 2,
            "deadline": "", "done_at": "", "received_at": "", "attempts": 2, "pct": 100, "kind": "check", "result": 72}
    detail = {**task(5), "kind": "check", "result": 72, "goal": 1, "state": "done", "student": {"id": 2, "name": "Мила"},
              "total_items": 2, "done_items": 1, "done_at": "", "received_at": "", "events": []}
    detail["items"][0].update(misses=1, attempts=1, good=0, checked=0, last_score=44)
    detail["items"][1].update(misses=0, attempts=0, good=0, checked=0, last_score=0)
    sent = []

    def net(method, path, body=None, *_a, **_k):
        if path.endswith("/assign"):
            sent.append(body)
            return {"batch": "x", "tasks": 1, "kind": body["kind"]}
        if path.endswith("/desktop-ticket"):
            return {"token": "t"}
        if path.endswith("/table"):
            return {"id": 1, "name": "7-Б", "join_code": "", "students": [{"id": 2, "name": "Мила", "cells": {"x": cell}, "personal": []}],
                    "columns": [{"batch": "x", "title": "Срез", "note": "", "deadline": "", "lang": "en", "total_items": 2, "kind": "check"}]}
        return detail if "/teacher/tasks/5" in path else {"groups": [], "signals": [], "counts": {}, "tasks": [], "latest": 0,
                                                          "total": 0, "items": []}

    monkeypatch.setattr(service, "_request", net)
    app.show("homework")
    page = app.screens["homework"]
    _wait(app, lambda: page._teacher)
    page.tab("teach")
    cab = page.teach
    _wait(app, lambda: any("Создайте группу" in t for t in _texts(cab)))
    cab.go(cab.group, 1)
    _wait(app, lambda: "Срез" in _texts(cab))
    cab.go(cab.task, 5)
    _wait(app, lambda: any("Результат 72%" in t for t in _texts(cab)))
    assert any("44%" in t for t in _texts(cab)) and any("не отвечал" in t for t in _texts(cab))
    cab.go(cab.assign, {"id": 1, "name": "7-Б", "students": []})
    app.update()
    assert cab.goal_row.winfo_manager() and not cab.work_note.winfo_manager()
    cab._set_work("check")
    assert cab.work_note.winfo_manager() and not cab.goal_row.winfo_manager()
    cab.basics[0].insert(0, "Срез")
    cab.chosen = [{"type": "word", "word_id": 1, "source_id": "cat", "label": "cat", "translation": "кот"}]
    cab._give({"id": 1})
    _wait(app, lambda: sent)
    assert sent[0]["kind"] == "check"


def test_teacher_table_and_return_form(scr, monkeypatch):  # noqa: F811
    app, _s = scr
    pilots.activate(pilots.create("Mila")["id"])
    cell = {"task_id": 5, "title": "Слова", "state": "done", "late": True, "device": True, "done_items": 2,
            "total_items": 2, "deadline": "", "done_at": "", "received_at": "", "attempts": 3, "pct": 100}
    detail = {**task(5), "state": "done", "student": {"id": 2, "name": "Мила"}, "total_items": 2, "done_items": 2,
              "done_at": "2026-05-01T10:00:00Z", "received_at": "2026-05-02T10:00:00Z", "events": []}
    for i in detail["items"]:
        i.update(misses=1, attempts=2, good=1, checked=0)
    sent = []

    def net(method, path, body=None, *_a, **_k):
        if method == "POST" and path.endswith("/review"):
            sent.append(body)
        if path.endswith("/desktop-ticket"):
            return {"token": "t"}
        if path.endswith("/table"):
            return {"id": 1, "name": "7-Б", "join_code": "ABCD2345", "students": [
                {"id": 2, "name": "Мила", "cells": {"x": cell}, "personal": []}],
                "columns": [{"batch": "x", "title": "Слова", "note": "", "deadline": "2020-01-01", "lang": "en", "total_items": 2}]}
        return detail if "/teacher/tasks/5" in path else {"groups": [], "signals": [], "counts": {}, "tasks": [], "latest": 0}

    monkeypatch.setattr(service, "_request", net)
    app.show("homework")
    page = app.screens["homework"]
    _wait(app, lambda: page._teacher)
    page.tab("teach")
    cab = page.teach
    _wait(app, lambda: any("Создайте группу" in t for t in _texts(cab)))
    cab.go(cab.group, 1)
    _wait(app, lambda: any("позже срока, оценка с устройства" in t for t in _texts(cab)))
    cab.go(cab.task, 5)
    _wait(app, lambda: any("Получено" in t for t in _texts(cab)))
    cab._review(5, {"action": "accept"})
    _wait(app, lambda: sent)
    page.on_key(SimpleNamespace(keysym="Escape"))
    _wait(app, lambda: any("7-Б" in t for t in _texts(cab)))
    assert app.current == "homework"
