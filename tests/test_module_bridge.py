"""Мост с «Мобильным модулем» и служба обмена без Tk и сети."""
from __future__ import annotations

import hashlib
import json
import time

import pytest

from stamina import pilots, storage
from stamina.mobile_module import bridge, service

URL = "http://127.0.0.1:8000/mobile-module/"


def msg(**kw) -> str:
    return json.dumps({"source": "mylingo-module", "v": 1, **kw})


def test_messages_only_from_our_page() -> None:
    assert bridge.parse(URL, URL, msg(type="ready")) == {"source": "mylingo-module", "v": 1, "type": "ready"}
    assert bridge.parse(URL, "https://example.com/", msg(type="ready")) is None
    assert bridge.parse(URL, "http://127.0.0.1:9999/mobile-module/", msg(type="ready")) is None
    assert bridge.parse(URL, URL, json.dumps({"type": "ready"})) is None
    assert bridge.parse(URL, URL, "не json") is None


class FakeApp:
    """after() складывает задачи, run() выполняет их, пока не кончатся."""

    def __init__(self, stats) -> None:
        self.screens = {}
        self.jobs = []
        self.saved = 0
        self.pilot = pilots.active()
        self.store = type("S", (), {"stats": stats, "settings": {"skin": "steampunk"},
                                    "save_stats": lambda s: setattr(self, "saved", self.saved + 1)})()

    def after(self, _ms, fn):
        self.jobs.append(fn)
        return fn

    def after_cancel(self, fn):
        if fn in self.jobs:
            self.jobs.remove(fn)

    def update_rank(self):
        pass

    def run(self, until, timeout=20):
        end = time.time() + timeout
        while not until() and time.time() < end:
            jobs, self.jobs = self.jobs, []
            for job in jobs:
                job()
            time.sleep(0.01)
        assert until()


@pytest.fixture
def pilot(tmp_path, monkeypatch):
    root = pilots.ROOT_DIR
    old = pilots._active
    pilots.reset_root(tmp_path)
    p = pilots.create("Ada", accent="cyan")
    pilots.activate(p["id"])
    yield p
    pilots.reset_root(root)
    pilots._active = old


def test_ticket_stores_only_a_hash(pilot) -> None:
    folder = pilots.active_dir()
    ticket = service.issue_ticket(folder)
    raw = (folder / service.TICKET_FILE).read_text(encoding="utf-8")
    assert ticket not in raw and hashlib.sha256(ticket.encode()).hexdigest() in raw


def test_exchange_backs_up_then_writes(pilot, monkeypatch) -> None:
    folder = pilots.active_dir()
    storage.write_json(folder / "english.json", {"words": {"cat": {"known": True}}})
    calls = []
    empty = {"known": [], "not_known": []}
    doc = {"v": 1, "callsign": "ada", "xp": 40, "runs": [], "missions": {}, "keys": {},
           "langs": {c: dict(empty) for c in service.sync.LANGS}}
    doc["langs"]["en"]["known"] = ["dog"]
    doc["langs"]["de"]["known"] = ["haus"]
    doc["path"] = {"w:case": {"known": True, "examples": {}, "at": 5}}
    storage.write_json(folder / "path.json", {"v": 1, "progress": {"v:be": {"known": True, "examples": {}, "at": 7}}})

    def fake(method, path, body=None, token=None, timeout=60):
        calls.append((method, path, body, token))
        if path.endswith("desktop-ticket"):
            return {"token": "T"}
        return doc if method == "GET" else {"ok": True}

    monkeypatch.setattr(service, "_request", fake)
    app = FakeApp({"xp": 5, "runs": [], "missions": {}, "keys": {}, "total_time": 0.0, "total_chars": 0})
    states = []
    svc = service.SyncService(app, states.append)
    svc.request()
    app.run(lambda: states[-1:] in (["ok"], ["off"]))
    assert states[-1] == "ok"
    en = storage._read_json(folder / "english.json")
    assert en["words"]["cat"]["known"] and en["words"]["dog"]["known"]
    assert storage._read_json(folder / "lang_de.json")["words"]["haus"]["known"]
    assert app.store.stats["xp"] == 40 and app.saved == 1
    copies = list((folder / "backups" / "web-sync").iterdir())
    assert len(copies) == 1
    assert storage._read_json(copies[0] / "english.json") == {"words": {"cat": {"known": True}}}
    post = [c for c in calls if c[0] == "POST" and c[1].endswith("/sync")]
    assert len(post) == 1 and post[0][2]["langs"]["en"]["known"] == ["cat"] and post[0][3] == "T"
    assert post[0][2]["path"] == {"v:be": {"known": True, "examples": {}, "at": 7}}
    assert set(storage._read_json(folder / "path.json")["progress"]) == {"w:case", "v:be"}
    assert set(storage._read_json(copies[0] / "path.json")["progress"]) == {"v:be"}
    assert (folder / service.BASE_FILE).is_file()


def test_failed_backup_means_no_write(pilot, monkeypatch) -> None:
    folder = pilots.active_dir()
    storage.write_json(folder / "english.json", {"words": {}})
    before = (folder / "english.json").read_bytes()
    doc = {"v": 1, "callsign": "Ada", "xp": 0, "langs": {"en": {"known": ["dog"]}}}
    monkeypatch.setattr(service, "_request",
                        lambda m, p, *a, **k: {"token": "T"} if p.endswith("ticket") else doc)

    def boom(*_a, **_k):
        raise OSError("диск полон")

    monkeypatch.setattr(service, "backup_pilot", boom)
    app = FakeApp({"xp": 0, "runs": [], "missions": {}, "keys": {}})
    states = []
    service.SyncService(app, states.append).request()
    app.run(lambda: states[-1:] in (["ok"], ["off"]))
    assert states[-1] == "off" and (folder / "english.json").read_bytes() == before


def test_foreign_callsign_is_refused(pilot, monkeypatch) -> None:
    doc = {"v": 1, "callsign": "Bob", "xp": 999, "langs": {}}
    monkeypatch.setattr(service, "_request",
                        lambda m, p, *a, **k: {"token": "T"} if p.endswith("ticket") else doc)
    app = FakeApp({"xp": 1})
    states = []
    service.SyncService(app, states.append).request()
    app.run(lambda: states[-1:] in (["ok"], ["off"]))
    assert states[-1] == "off" and app.store.stats == {"xp": 1}


def test_english_progress_survives_languages_migration(tmp_path) -> None:
    from stamina.english.progress import Progress
    from stamina.languages.migrate import migrate_english_progress
    storage.write_json(tmp_path / "english.json", {"words": {"cat": {"known": True}}})
    assert migrate_english_progress(tmp_path)
    p = Progress(path=tmp_path / "english.json")
    assert p.is_known("cat")
    p.save()
    assert Progress(path=tmp_path / "english.json").is_known("cat")
