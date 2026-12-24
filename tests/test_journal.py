"""Журнал занятий десктопа: ничего не теряется, лишний раз не отправляется."""
from __future__ import annotations

import json
import time

import pytest

from stamina import journal
from stamina.english.progress import Progress
from stamina.languages.core.progress import LanguageProgress
from stamina.mobile_module.service import SyncError
from stamina.speedread.store import SpeedStore


class Server:
    def __init__(self) -> None:
        self.rows: dict[str, dict] = {}
        self.calls = 0
        self.fail = False

    def __call__(self, rows) -> None:
        self.calls += 1
        if self.fail:
            raise SyncError(0)
        assert 0 < len(rows) <= journal.BATCH
        self.rows.update({r["id"] if "run" not in r else f"run{r['at']}": r for r in rows})


def test_every_section_writes(tmp_path) -> None:
    en = Progress(path=tmp_path / "english.json")
    en.record_attempt("house", "speaking", "sentence", True, 4, 88)
    en.grammar_mark(7, 3, 10)
    en.log_spoken("phrasal", "pv:give-up", 90, True)
    de = LanguageProgress(tmp_path, "de")
    de.record_attempt("haus-noun", False, "review")
    de.record_grammar("de-a1-01", 9, 10)
    sp = SpeedStore(tmp_path / "speedread.json")
    sp.add_session({"words": 300, "secs": 61, "avg_wpm": 295, "comp": 0.8})
    sp.add_exercise("schulte", "5x5", 30.0, 2)
    journal.add_run(tmp_path, {"mode": "cargo", "chars": 50, "typed": 52, "errors": 1, "cpm": 200, "acc": 98.1,
                               "elapsed": 15, "ts": time.time(), "mission": "ru-03"})
    rows, _ = journal.waiting(tmp_path)
    assert [(r["section"], r.get("lang", ""), r.get("ok"), r.get("score")) for r in rows] == [
        ("speaking", "en", True, 88), ("grammar", "en", False, 30), ("phrasal", "en", True, 90),
        ("review", "de", False, None), ("grammar", "de", True, 90), ("speedread", "", None, None),
        ("speedread", "", None, None), ("typing", "ru", True, 98)]
    ids = [r["id"] for r in rows if r["id"] != "run"]
    assert len(set(ids)) == len(ids)


def test_waits_for_the_server_and_sends_once(tmp_path) -> None:
    for i in range(journal.BATCH + 20):
        journal.add(tmp_path, "review", lang="fr", ref=f"w{i}", ok=True)
    srv = Server()
    srv.fail = True
    with pytest.raises(SyncError):
        journal.flush(tmp_path, srv)
    assert len(journal.waiting(tmp_path, 9999)[0]) == journal.BATCH + 20
    srv.fail = False
    assert journal.flush(tmp_path, srv) == len(srv.rows) == journal.BATCH + 20
    assert journal.waiting(tmp_path) == ([], 0)
    before = srv.calls
    assert journal.flush(tmp_path, srv) == 0 and srv.calls == before


def test_row_written_during_sending_stays(tmp_path) -> None:
    journal.add(tmp_path, "review", ref="first")
    seen = []

    def post(rows) -> None:
        if not seen:
            journal.add(tmp_path, "review", ref="late")
        seen.extend(r["ref"] for r in rows)

    journal.flush(tmp_path, post)
    assert seen == ["first", "late"]


def test_old_history_goes_once_with_the_same_numbers(tmp_path) -> None:
    en = Progress(path=tmp_path / "english.json")
    en.record_attempt("house", "speaking", "sentence", True, 4, 88)     # и в журнале, и в файле прогресса
    en.data["attempts"].insert(0, {"ts": time.time() - 5000, "slug": "old", "mode": "review", "ok": False})
    en.data["attempts"].insert(0, {"ts": "вчера", "slug": "broken"})
    # Progress.save() писал бы файл сам, но битую запись он не проверяет
    (tmp_path / "english.json").write_text(json.dumps(en.data), encoding="utf-8")
    srv = Server()
    journal.flush(tmp_path, srv)
    assert sorted(r["ref"] for r in srv.rows.values()) == ["house", "old"]
    calls = srv.calls
    journal.flush(tmp_path, srv)
    assert srv.calls == calls


def test_torn_line_and_overflow(tmp_path, monkeypatch) -> None:
    (tmp_path / journal.FILE).write_bytes(b'{"id": "a", "sec\n')
    journal.add(tmp_path, "review", ref="ok")
    assert [r["ref"] for r in journal.waiting(tmp_path)[0]] == ["ok"]
    monkeypatch.setattr(journal, "MAX_BYTES", 2000)
    for i in range(100):
        journal.add(tmp_path, "review", ref=f"n{i}")
    rows, size = journal.waiting(tmp_path)
    assert size <= 2100 and rows[-1]["ref"] == "n99"


def test_disk_error_does_not_break_the_lesson(tmp_path) -> None:
    (tmp_path / "file").write_text("x")
    journal.add(tmp_path / "file" / "pilot", "review", ref="x")
