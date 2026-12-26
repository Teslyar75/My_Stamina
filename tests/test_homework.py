"""Задания учителя: копия, очередь ответов, проверка без сети, чужой аккаунт."""
from __future__ import annotations

import datetime as dt
import json

import pytest

from stamina import homework, pilots, teacher_page
from stamina.mobile_module import account, service
from stamina.mobile_module.service import SyncError


def item(key: str, **kw) -> dict:
    return {"key": key, "type": "word", "label": key, "good": 0, "attempts": 0, "done": False, **kw}


def task(tid: int = 1, **kw) -> dict:
    return {"id": tid, "title": "Слова", "role": "assigned", "state": "new", "late": False, "lang": "en", "goal": 1,
            "deadline": "", "done_items": 0, "items": [item("a"), item("b")],
            "exercises": [{"key": "a", "kind": "word", "label": "cat"}, {"key": "b", "kind": "word", "label": "dog"}], **kw}


class Server:
    """Маленький сервер заданий: помнит, какие ответы уже принял."""

    def __init__(self, rows) -> None:
        self.rows, self.latest, self.down, self.gone = rows, 1, False, False
        self.seen: list[dict] = []

    def __call__(self, method, body, path):
        if self.down:
            raise SyncError(0)
        if path.endswith("/count"):
            return {"open": 1, "latest": self.latest}
        if path.endswith("/pack"):
            return {"tasks": json.loads(json.dumps(self.rows))}
        if self.gone:
            raise SyncError(404)
        t = next(t for t in self.rows if f"/{t['id']}/" in path)
        i = next(i for i in t["items"] if i["key"] == body["item_key"])
        self.seen.append(body)
        i["good"], i["done"], i["attempts"] = 1, True, i["attempts"] + 1
        return {"counted": True, "score": 100, "parts": [], "good": 1, "goal": 1, "done": True,
                "complete": all(x["done"] for x in t["items"])}


@pytest.fixture
def folder(tmp_path):
    pilots.reset_root(tmp_path)
    p = pilots.create("Mila")
    pilots.activate(p["id"])
    yield pilots.pilot_dir(p["id"])
    pilots.reset_root()


def test_offline_answers_wait_and_go_once(folder):
    srv = Server([task()])
    assert homework.exchange(folder, srv) == 1 and homework.open_count(folder) == 1
    srv.down = True
    homework.put(folder, 1, "a", answers={"text": "cat"}, ok=True)
    homework.put(folder, 1, "b", answers={"text": "dgo"}, ok=False)
    with pytest.raises(SyncError):
        homework.exchange(folder, srv)
    t = homework.tasks(folder)[0]
    assert homework.waiting(folder) == 2 and t["state"] == "progress"
    assert [i["ready"] for i in t["items"]] == [True, False], "неверный ответ пункт не закрывает"
    assert homework.next_item(t["items"], 0) == 1
    srv.down = False
    assert homework.exchange(folder, srv) == 0, "новостей от учителя не было"
    assert homework.waiting(folder) == 0 and [b["item_key"] for b in srv.seen] == ["a", "b"]
    assert len({b["event_id"] for b in srv.seen}) == 2 and all(b["day"] and b["done_at"].endswith("+00:00") for b in srv.seen)
    homework.flush(folder, srv)
    assert len(srv.seen) == 2


def test_break_in_the_middle_keeps_the_rest(folder):
    srv = Server([task()])
    homework.exchange(folder, srv)
    homework.put(folder, 1, "a", answers={"text": "cat"}, ok=True)
    homework.put(folder, 1, "b", answers={"text": "dog"}, ok=True)

    def once(method, body, path):
        if srv.seen:
            raise SyncError(0)
        return srv(method, body, path)

    with pytest.raises(SyncError):
        homework.flush(folder, once)
    assert homework.waiting(folder) == 1
    assert homework.tasks(folder)[0]["items"][0]["done"], "принятое сервером видно и до новой загрузки"
    homework.flush(folder, srv)
    assert homework.tasks(folder)[0]["state"] == "done"


def test_deleted_task_does_not_block_the_queue(folder):
    srv = Server([task()])
    homework.exchange(folder, srv)
    homework.put(folder, 1, "a", answers={"text": "cat"}, ok=True)
    srv.gone = True
    assert list(homework.flush(folder, srv).values()) == [{}] and homework.waiting(folder) == 0


def test_other_account_gets_nothing(folder, monkeypatch):
    homework.exchange(folder, Server([task()]))
    homework.put(folder, 1, "a", answers={"text": "cat"}, ok=True)
    acc = {"url": "https://other.example.com", "nick": "m", "callsign": "Mila"}
    monkeypatch.setattr(account, "load", lambda _f: acc)
    other = Server([task(1)])
    assert homework.tasks(folder) == [] and homework.flush(folder, other) == {} and not other.seen
    monkeypatch.undo()
    pilots.activate(pilots.active()["id"])
    assert homework.waiting(folder) == 1, "вернулись в прежний аккаунт — ответ на месте"


def test_broken_line_and_old_deadline(folder):
    homework.save(folder, [task(deadline="2020-01-01"), task(2, role="created")], 3)
    (folder / homework.QUEUE).write_text('{"owner": "x"\n[]\n', encoding="utf-8")
    assert [t["state"] for t in homework.tasks(folder)] == ["overdue"] and homework.waiting(folder) == 0


@pytest.mark.parametrize(("ex", "answers", "right"), [
    ({"kind": "word", "label": "Don’t"}, {"text": " don't "}, True),
    ({"kind": "sentence", "label": "I like it, really."}, {"text": "i like it really"}, True),
    ({"kind": "word", "label": "house"}, {"text": "hause"}, False),
    ({"kind": "verb", "v2": "was/were", "v3": "been"}, {"v2": "were", "v3": "been"}, True),
    ({"kind": "verb", "v2": "went", "v3": "gone"}, {"v2": "went", "v3": "went"}, False),
])
def test_local_check(ex, answers, right):
    ok, parts = homework.check(ex, answers)
    assert ok is right and all(p["answer"] for p in parts)


def test_lesson_waits_for_the_server():
    assert homework.check({"kind": "lesson", "drills": []}, {"e1": "is"}) is None


def test_dates_typed_by_hand():
    year = dt.date.today().year
    assert teacher_page.parse_day("31.12.2030") == teacher_page.parse_day("2030-12-31") == teacher_page.parse_day("31.12.30") == "2030-12-31"
    assert teacher_page.parse_day(" ") == "" and teacher_page.parse_day("31.12") == f"{year}-12-31"
    for bad in ("31.02.2030", "завтра", "5"):
        with pytest.raises(ValueError):
            teacher_page.parse_day(bad)


def test_interface_language_goes_with_the_request(monkeypatch):
    seen = {}

    class Opener:
        def open(self, req, timeout):
            seen.update(req.headers)
            raise OSError("нет сети")

    monkeypatch.setattr(service.urllib.request, "build_opener", lambda *_a: Opener())
    with pytest.raises(SyncError):
        service._request("GET", "/api/english/practice/count")
    assert seen["X-ui-lang"] == "ru"


def test_check_waits_for_server() -> None:
    """Срез приходит без правильных ответов: сам десктоп вердикт не выносит."""
    ex = {"key": "w:1", "kind": "word", "label": "", "translation": "дом", "exam": True}
    assert homework.check(ex, {"text": "house"}) is None
    assert homework.check({**ex, "label": "house", "exam": False}, {"text": "house"})[0] is True
