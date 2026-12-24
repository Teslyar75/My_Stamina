"""Журнал занятий: что сделано, когда и с каким результатом.

Раздел вызывает `add` — строка дописывается в `journal.jsonl` в папке пилота. Когда рядом
работает сервер, `Sender` отдаёт накопленное и убирает из файла только то, что сервер
подтвердил. Нет сети — записи ждут. Повторная отправка безопасна: у каждой записи свой
номер, и сервер второй раз её не считает (backend/app/study_log.py веб-версии).

При первой отправке уходит и прежняя история из файлов прогресса (`history`).
"""
from __future__ import annotations

import json
import threading
import time
from pathlib import Path

from stamina import pilots, storage

FILE = "journal.jsonl"
STATE = "journal.json"            # {"v": 1, "history": true} — прежняя история уже отдана
BATCH = 500                       # не больше, чем сервер берёт за раз
MAX_BYTES = 4_000_000             # сервера нет годами — храним последние записи (около 20 000)
FIRST_MS, PERIOD_MS = 20_000, 180_000

_lock = threading.RLock()
_last_ms = 0


def _answer_id(section: str, lang: str, at: float) -> str:
    """Номер занятия — его время, как в `history`. Два ответа в одну миллисекунду получают соседние номера."""
    global _last_ms
    with _lock:
        ms = round(at * 1000)
        _last_ms = ms if ms > _last_ms else _last_ms + 1
        return f"sr:{_last_ms}" if section == "speedread" else f"a:{lang}:{_last_ms}"


def _row(rid: str, at: float, section: str, **more) -> dict:
    row = {"id": rid, "at": round(at, 3), "day": time.strftime("%Y-%m-%d", time.localtime(at)), "section": section[:24]}
    row.update({k: v for k, v in more.items() if v is not None and v != ""})
    if "ref" in row:
        row["ref"] = str(row["ref"])[:160]
    if "score" in row:
        row["score"] = max(0, min(100, round(row["score"])))
    return row


def add(folder: Path, section: str, *, lang: str = "", ref: str = "", ok: bool | None = None,
        score: float | None = None, seconds: float | None = None, at: float | None = None) -> None:
    """Записать занятие. Ошибка диска занятию не мешает."""
    at = at or time.time()
    _append(Path(folder), _row(_answer_id(section, lang, at), at, section, lang=lang, ref=ref, ok=ok, score=score,
                               seconds=seconds))


def _run_row(run: dict) -> dict:
    """Заход набора: сервер узнаёт его по этим же полям, если он уже пришёл полным обменом."""
    acc, mission = float(run.get("acc") or 0), str(run.get("mission") or "")
    return _row("run", float(run.get("ts") or time.time()), "typing",
                lang=mission.split("-")[0][:8] if "-" in mission else "", ref=mission or str(run.get("mode") or ""),
                ok=acc >= 95, score=acc, seconds=float(run.get("elapsed") or 0),
                run={"mode": str(run.get("mode") or "")[:32], "cpm": float(run.get("cpm") or 0),
                     "elapsed": float(run.get("elapsed") or 0),
                     **{k: int(run.get(k) or 0) for k in ("chars", "typed", "errors")}})


def add_run(folder: Path, run: dict) -> None:
    _append(Path(folder), _run_row(run))


def _append(folder: Path, row: dict) -> None:
    line = (json.dumps(row, ensure_ascii=False) + "\n").encode()
    try:
        with _lock:
            folder.mkdir(parents=True, exist_ok=True)
            with open(folder / FILE, "ab") as f:
                f.write(line)
                size = f.tell()
            if size > MAX_BYTES:
                _cut(folder, size // 2)
    except OSError:
        return
    from stamina import pilot_achievements
    pilot_achievements.feed(folder, row)


def _cut(folder: Path, upto: int) -> None:
    """Убрать первые `upto` байт; строка, попавшая на границу, уходит целиком."""
    path = folder / FILE
    with _lock:
        data = path.read_bytes()
        if upto and data[upto - 1:upto] != b"\n":
            upto = data.find(b"\n", upto) + 1 or len(data)
        tmp = path.with_suffix(".tmp")
        tmp.write_bytes(data[upto:])
        tmp.replace(path)


def waiting(folder: Path, limit: int = BATCH) -> tuple[list[dict], int]:
    """(записи, сколько байт они занимают в начале файла)."""
    rows, size = [], 0
    try:
        with _lock, open(Path(folder) / FILE, "rb") as f:
            for line in f:
                if len(rows) >= limit or not line.endswith(b"\n"):
                    break
                size += len(line)
                try:
                    row = json.loads(line)
                except ValueError:
                    continue                     # оборванная строка: её уже не восстановить
                if isinstance(row, dict) and row.get("id"):
                    rows.append(row)
    except OSError:
        pass
    return rows, size


# --------------------------------------------------------------- прежняя история
def history(folder: Path) -> list[dict]:
    """Занятия, сделанные до появления журнала: они лежат в файлах прогресса."""
    folder, rows = Path(folder), []

    def read(name: str) -> dict:
        return storage._read_json(folder / name) or {}

    def take(items, make) -> None:
        for x in items if isinstance(items, list) else []:
            try:
                if x["ts"] > 0:
                    rows.append(make(x))
            except (KeyError, TypeError, ValueError, OverflowError, OSError):
                continue                         # чужая или битая запись: остальные важнее

    for lang, name in [("en", "english.json")] + [(c, f"lang_{c}.json") for c in ("de", "es", "fr", "it")]:
        take(read(name).get("attempts"), lambda a, lang=lang: _row(
            f"a:{lang}:{round(a['ts'] * 1000)}", a["ts"], str(a.get("mode") or "practice"), lang=lang,
            ref=a.get("slug"), ok=bool(a.get("ok", a.get("correct"))), score=a.get("score")))
    take(read("stats.json").get("runs"), _run_row)
    speed = read("speedread.json")
    take(speed.get("sessions"), lambda s: _row(
        f"sr:{round(s['ts'] * 1000)}", s["ts"], "speedread", ref="reading", seconds=s.get("secs")))
    for code, variants in (speed.get("exercises") or {}).items():
        for rec in (variants or {}).values():
            take(rec.get("runs"), lambda r, code=code: _row(
                f"sr:{round(r['ts'] * 1000)}", r["ts"], "speedread", ref=code))
    return sorted(rows, key=lambda r: r["at"])


def flush(folder: Path, post) -> int:
    """Отдать всё, что накопилось. `post(записи)` бросает исключение, если сервер не принял."""
    folder, sent = Path(folder), 0
    state = storage._read_json(folder / STATE) or {}
    if not state.get("history"):
        old = history(folder)
        for i in range(0, len(old), BATCH):
            post(old[i:i + BATCH])
        sent += len(old)
        storage.write_json(folder / STATE, {**state, "v": 1, "history": True})
    while True:
        rows, size = waiting(folder)
        if not size:
            return sent
        if rows:
            post(rows)
        with _lock:                              # пока ждали сервер, переполненный файл могли укоротить
            if waiting(folder, 1)[0][:1] == rows[:1]:
                _cut(folder, size)
        sent += len(rows)


class Sender:
    """Раз в несколько минут отдаёт журнал серверу. Экран не ждёт: всё в фоновом потоке."""

    def __init__(self, app) -> None:
        from stamina.mobile_module import service
        self.app, self.net = app, service.SyncService(app)
        self._thread: threading.Thread | None = None
        self._old_server = ""                # адрес сервера, который журнала не знает
        self._met: tuple = ()                # с каким пилотом и сервером достижения уже сверяли после запуска
        app.after(FIRST_MS, self._tick)

    def _tick(self) -> None:
        self.app.after(PERIOD_MS, self._tick)
        self.send()

    def send(self) -> None:
        cur = self.net.pilot()
        if cur is None or self._old_server == self.net.server() or (self._thread is not None and self._thread.is_alive()):
            return
        folder = cur[1]
        from stamina import pilot_achievements
        if (self._met == (str(folder), self.net.server()) and not waiting(folder, 1)[1] and not pilot_achievements.waiting(folder)
                and (storage._read_json(folder / STATE) or {}).get("history")):
            return                               # нового нет — сервер не беспокоим
        self._thread = threading.Thread(target=self._run, args=cur, name="journal", daemon=True)
        self._thread.start()

    def _run(self, pilot: dict, folder: Path) -> None:
        from stamina import pilot_achievements
        from stamina.mobile_module.service import SyncError
        try:
            flush(folder, lambda rows: self.net.call(pilot, folder, "POST", {"events": rows}, "/api/journal"))
            pilot_achievements.exchange(
                folder, lambda body: self.net.call(pilot, folder, "POST", body, "/api/achievements"))
            self._met = (str(folder), self.net.server())
        except SyncError as exc:
            if exc.status in (404, 405):
                self._old_server = self.net.server()     # сервер без журнала: спросим после перезапуска
            elif exc.status not in (0, 401, 503):
                pilots.log_error(f"journal: {exc}", "web_sync_error.log")
        except Exception as exc:  # noqa: BLE001 — записи остались в файле, попробуем позже
            pilots.log_error(f"journal: {type(exc).__name__}: {exc}", "web_sync_error.log")
