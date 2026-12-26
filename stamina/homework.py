"""Задания учителя на десктопе: копия для работы без сети и ответы, ждущие отправки.

Задания выдаёт и проверяет сервер (backend/app/teacher_cabinet.py, practice_check.py веб-версии).
Здесь их копия (`homework.json`) и очередь ответов (`homework_answers.jsonl`) в папке пилота.
Ответ сначала ложится в очередь и лишь потом уходит: обрыв связи ничего не теряет, а номер ответа
не даёт серверу засчитать его дважды. Время и день ставит устройство: сделанное вовремя без сети
опозданием не считается. Копия и ответы помнят, чей это аккаунт: на другой сервер они не уйдут.
"""
from __future__ import annotations

import json
import re
import threading
import time
import uuid
from datetime import datetime, timezone
from pathlib import Path

from stamina import pilots, storage

FILE, QUEUE = "homework.json", "homework_answers.jsonl"
API = "/api/english/practice/"
FIRST_MS, PERIOD_MS = 25_000, 180_000
CLOSED = ("done", "accepted")
GONE = (400, 403, 404, 422)          # задание удалили или изменили: повтор этому ответу не поможет

_lock = threading.RLock()            # очередь отдаёт и фоновый обмен, и открытый экран


def _owner(folder: Path) -> str:
    from stamina.mobile_module import account, service
    acc = account.load(folder)
    return f"{acc['url']}|{acc['callsign']}" if acc else service.SERVER


# ------------------------------------------------------------------- копия
def load(folder: Path) -> dict:
    """{"tasks", "latest", "at"} — пусто, если копии нет или она от другого аккаунта."""
    d = storage._read_json(Path(folder) / FILE)
    if not isinstance(d, dict) or d.get("owner") != _owner(folder) or not isinstance(d.get("tasks"), list):
        return {"tasks": [], "latest": 0, "at": 0}
    return d


def save(folder: Path, tasks: list[dict], latest: int) -> None:
    storage.write_json(Path(folder) / FILE, {"owner": _owner(folder), "at": time.time(), "latest": latest, "tasks": tasks})


def tasks(folder: Path) -> list[dict]:
    """Задания с учётом ответов, которые ещё не ушли: у пункта `waiting` — сколько их."""
    rows = [t for t in load(folder)["tasks"] if t.get("role") != "created"]
    late: dict[tuple, int] = {}
    for a in _rows(folder):
        key = (a["task"], a["body"]["item_key"])
        late[key] = late.get(key, 0) + (1 if a.get("ok") is not False else 0)
    today = time.strftime("%Y-%m-%d")
    for t in rows:
        for i in t["items"]:
            i["waiting"] = late.get((t["id"], i["key"]), 0)
            i["ready"] = bool(i["done"]) or i["good"] + i["waiting"] >= t["goal"]
        if t["state"] in ("new", "progress") and t.get("deadline") and t["deadline"] < today:
            t["state"] = "overdue"                 # копия старая, а срок с тех пор вышел
        if t["state"] == "new" and any(i["waiting"] for i in t["items"]):
            t["state"] = "progress"
    return rows


def open_count(folder: Path) -> int:
    return sum(1 for t in tasks(folder) if t["role"] == "assigned" and t["state"] not in CLOSED)


def next_item(items: list[dict], at: int) -> int:
    """Следующий незакрытый пункт после `at` по кругу; -1 — всё готово."""
    for n in range(1, len(items) + 1):
        i = (at + n) % len(items)
        if not items[i]["ready"]:
            return i
    return -1


# ------------------------------------------------------------------- очередь
def _rows(folder: Path) -> list[dict]:
    owner, out = _owner(folder), []
    try:
        text = (Path(folder) / QUEUE).read_text(encoding="utf-8")
    except (OSError, ValueError):
        return out
    for line in text.splitlines():
        try:
            row = json.loads(line)
            if row["owner"] == owner and row["body"]["item_key"] and row["task"]:
                out.append(row)
        except (ValueError, KeyError, TypeError):
            continue                               # оборванная строка
    return out


def waiting(folder: Path) -> int:
    return len(_rows(folder))


def put(folder: Path, task_id: int, key: str, *, answers: dict | None = None, score: int | None = None,
        ok: bool | None = None) -> str:
    """Записать ответ в очередь. `ok` — что решило само устройство (None — решит сервер)."""
    now = datetime.now(timezone.utc)
    body = {"item_key": key, "event_id": f"hw:{uuid.uuid4().hex[:24]}", "done_at": now.isoformat(timespec="seconds"),
            "day": time.strftime("%Y-%m-%d")}
    body.update({"answers": answers} if answers is not None else {"score": max(0, min(100, round(score or 0)))})
    row = {"owner": _owner(folder), "task": task_id, "ok": ok, "body": body}
    with _lock:
        folder = Path(folder)
        folder.mkdir(parents=True, exist_ok=True)
        with open(folder / QUEUE, "a", encoding="utf-8") as f:
            f.write(json.dumps(row, ensure_ascii=False) + "\n")
    return body["event_id"]


def _drop(folder: Path, event_id: str) -> None:
    path = Path(folder) / QUEUE
    keep = [x for x in path.read_text(encoding="utf-8").splitlines() if x.strip() and f'"{event_id}"' not in x]
    tmp = path.with_suffix(".tmp")
    tmp.write_text("".join(x + "\n" for x in keep), encoding="utf-8")
    tmp.replace(path)


def flush(folder: Path, call) -> dict[str, dict]:
    """Отдать очередь по порядку: {номер ответа: ответ сервера}. Нет связи — исключение, остаток ждёт."""
    from stamina.mobile_module.service import SyncError
    done: dict[str, dict] = {}
    with _lock:
        for row in _rows(folder):
            eid = row["body"]["event_id"]
            try:
                done[eid] = call("POST", row["body"], f"{API}tasks/{row['task']}/attempt")
            except SyncError as exc:
                if exc.status not in GONE:
                    raise
                pilots.log_error(f"homework: ответ не принят: {exc}", "web_sync_error.log")
                done[eid] = {}
            else:
                _note(folder, row, done[eid])
            _drop(folder, eid)
    return done


def _note(folder: Path, row: dict, reply: dict) -> None:
    """Зачёт сервера — в копию: до следующей загрузки она должна показывать сделанное."""
    data = load(folder)
    for t in data["tasks"]:
        if t.get("id") != row["task"]:
            continue
        for i in t["items"]:
            if i["key"] == row["body"]["item_key"]:
                i.update(good=reply["good"], done=reply["done"], attempts=int(i.get("attempts") or 0) + 1)
        t["done_items"] = sum(1 for i in t["items"] if i["done"])
        t["state"] = "done" if reply["complete"] else "progress" if t["state"] == "new" else t["state"]
        save(folder, data["tasks"], data["latest"])


def exchange(folder: Path, call) -> int:
    """Отдать ответы и взять свежие задания. Возвращает, сколько новостей от учителя."""
    flush(folder, call)
    before = load(folder)
    latest = int(call("GET", None, API + "count").get("latest") or 0)
    save(folder, call("GET", None, API + "pack").get("tasks") or [], latest)
    return 1 if latest > int(before["latest"]) else 0


# -------------------------------------------------------------- проверка на месте
def _norm(text: str) -> str:
    s = str(text or "").replace("’", "'").replace("`", "'").casefold()
    return " ".join(re.sub(r"[^\w' ]+", " ", s).split())


def check(ex: dict, answers: dict) -> tuple[bool, list[dict]] | None:
    """Проверка без сети — по тем же правилам, что на сервере. None — урок: его правила знает только сервер."""
    def part(name: str, right: str, forms: list[str]) -> dict:
        got = _norm(answers.get(name, ""))
        return {"id": name, "ok": bool(got) and got in [_norm(f) for f in forms], "answer": right, "why": ""}

    if ex.get("exam"):                       # срез: правильных ответов сервер не присылает, проверит сам
        return None
    if ex["kind"] in ("word", "sentence"):
        parts = [part("text", ex["label"], [ex["label"]])]
    elif ex["kind"] == "verb":
        parts = [part(k, ex[k], [ex[k], *(x.strip() for x in re.split(r"[/,]", ex[k]) if x.strip())]) for k in ("v2", "v3")]
    else:
        return None
    return all(p["ok"] for p in parts), parts


class Watcher:
    """Раз в несколько минут: отдать ответы, забрать задания, сказать о новом. Сеть — в фоне."""

    def __init__(self, app, tell) -> None:
        from stamina.mobile_module import service
        self.app, self.tell, self.net = app, tell, service.SyncService(app)
        self._busy = False
        self._old_server = ""                      # сервер без заданий: спросим после перезапуска
        app.after(FIRST_MS, self._tick)

    def _tick(self) -> None:
        self.app.after(PERIOD_MS, self._tick)
        self.look()

    def look(self) -> None:
        cur = self.net.pilot()
        if cur is None or self._busy or self._old_server == self.net.server():
            return
        self._busy = True
        from stamina.mobile_module import service
        folder = cur[1]
        service.run(self.app, lambda: self._work(*cur), lambda new, exc: self._done(folder, new, exc))

    def _work(self, pilot: dict, folder: Path) -> int:
        def call(method, body, path):
            return self.net.call(pilot, folder, method, body, path)
        if not waiting(folder):                    # чаще всего нового нет: хватает одного короткого вопроса
            old = load(folder)
            got = call("GET", None, API + "count")
            if old["at"] and int(got.get("latest") or 0) == old["latest"] and int(got.get("open") or 0) == sum(
                    1 for t in old["tasks"] if t["role"] == "assigned" and t["state"] not in CLOSED):
                return 0
        return exchange(folder, call)

    def _done(self, folder: Path, new: int | None, exc: Exception | None) -> None:
        from stamina.mobile_module.service import SyncError
        self._busy = False
        if isinstance(exc, SyncError):
            if exc.status in (404, 405):
                self._old_server = self.net.server()
            elif exc.status not in (0, 401, 503):
                pilots.log_error(f"homework: {exc}", "web_sync_error.log")
        elif exc is not None:
            pilots.log_error(f"homework: {type(exc).__name__}: {exc}", "web_sync_error.log")
        elif new and pilots.active() is not None and Path(pilots.active_dir()) == folder:
            self.tell(open_count(folder))
