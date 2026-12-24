"""Достижения пилота на десктопе: `achievements.json` в его папке.

Работает без сети: полученное видно сразу. Когда рядом сервер, `exchange` отдаёт своё и забирает
полученное на сайте и в телефоне; подтверждённое сервером помечено `ok`. Каталог и правила — общие
с сервером (stamina/achievements.py), здесь только факты из файлов пилота и хранение.

    {"v": 1, "seen": true, "got": {"de:known_100": {"day": "2026-12-01", "value": 100, "ok": true}}, "tally": {…}}

Пустой день — получено раньше, чем появился этот файл, и дата неизвестна.
"""
from __future__ import annotations

import json
import threading
import time
from datetime import date
from pathlib import Path
from typing import Any

from stamina import achievements as rules
from stamina import pilots
from stamina.i18n import t as _t

FILE = "achievements.json"
TICK_MS, LOOK_EVERY = 3_000, 5          # раз в 3 с — что нового; раз в 15 с — изменились ли файлы пилота
_SOURCES = ("stats.json", "session.json", "speedread.json", "english.json",
            *(f"lang_{c}.json" for c in rules.LANGS))

_lock = threading.RLock()
_fresh: list[tuple[str, str]] = []      # (папка, ключ) — ещё не показанное пилоту


def _today() -> str:
    return date.today().isoformat()


def _iso(x: Any) -> str:
    try:
        return date.fromisoformat(str(x)[:10]).isoformat()
    except ValueError:
        return ""


def _day(ts: Any) -> str:
    try:
        return time.strftime("%Y-%m-%d", time.localtime(float(ts))) if ts else ""
    except (TypeError, ValueError, OverflowError, OSError):
        return ""


def _read(folder: Path) -> dict:
    d = pilots.read_json(Path(folder) / FILE)
    d = d if isinstance(d, dict) else {}
    if not isinstance(d.get("got"), dict):
        d["got"] = {}
    d["got"] = {k: v for k, v in d["got"].items() if isinstance(v, dict) and rules.rule_of(k)}
    return d


def _write(folder: Path, d: dict) -> None:
    path = Path(folder) / FILE
    tmp = path.with_suffix(".json.tmp")
    try:
        path.parent.mkdir(parents=True, exist_ok=True)
        tmp.write_text(json.dumps({**d, "v": 1}, ensure_ascii=False, separators=(",", ":")), encoding="utf-8")
        tmp.replace(path)
    except OSError:
        pass                            # занятию это не мешает: посчитаем в следующий раз


def _put(folder: Path, d: dict, new: dict[str, dict], tell: bool) -> list[str]:
    for key, x in new.items():
        d["got"][key] = {"day": x["day"], "value": x["value"]}
        if tell:
            _fresh.append((str(folder), key))
    return list(new)


# ------------------------------------------------------------------- счётчики по журналу
def _open(folder: Path) -> dict:
    """Файл пилота. В первый раз счётчики собираются по всей прежней истории."""
    d = _read(folder)
    if not isinstance(d.get("tally"), dict):
        from stamina import journal
        tally = rules.Tally()
        rows = {r["id"] if r["id"] != "run" else f"run{r['at']}": r
                for r in journal.history(folder) + journal.waiting(folder, 10 ** 9)[0]}
        for row in sorted(rows.values(), key=lambda r: r["at"]):
            _put(folder, d, tally.feed(row, d["got"]), False)
        d["tally"] = tally.data
        d["built"] = True
    return d


def feed(folder: Path, row: dict) -> None:
    """Занятие только что записано в журнал (journal._append)."""
    try:
        with _lock:
            d = _open(folder)
            if not d.pop("built", False):
                _put(folder, d, rules.Tally(d["tally"]).feed(row, d["got"]), True)
            _write(folder, d)
    except Exception as exc:  # noqa: BLE001 — достижение не важнее самого занятия
        pilots.log_error(f"achievements: {type(exc).__name__}: {exc}", "achievements_error.log")


# ------------------------------------------------------------------- факты из файлов
def _words(d: dict) -> list[tuple[str, int]]:
    words = {s: w for s, w in (d.get("words") or {}).items() if isinstance(w, dict) and w.get("known")}
    cards = [s for s, c in (d.get("cards") or {}).items()
             if isinstance(c, dict) and (c.get("interval") or 0) >= 21 and s not in words]
    return rules.counted([_iso(w.get("known_at")) for w in words.values()] + [""] * len(cards))


def facts(folder: Path) -> tuple[dict[str, Any], dict[str, dict]]:
    """(факты для `rules.check`, знаки отличия языков, полученные прежними версиями)."""
    folder = Path(folder)

    def read(name: str) -> dict:
        d = pilots.read_json(folder / name)
        return d if isinstance(d, dict) else {}

    stats, session, speed = read("stats.json"), read("session.json"), read("speedread.json")
    runs = [r for r in stats.get("runs") or [] if isinstance(r, dict) and (r.get("chars") or 0) >= rules.MIN_CHARS]
    stars = [(m or {}).get("stars") or 0 for m in (stats.get("missions") or {}).values()]
    text = session.get("text") or ""
    out: dict[str, Any] = {
        "cpm": [(_day(r.get("ts")), r.get("cpm") or 0) for r in runs],
        "clean": [(_day(r.get("ts")), r.get("cpm") or 0) for r in runs if (r.get("acc") or 0) >= 97],
        "acc": [(_day(r.get("ts")), r.get("acc") or 0) for r in runs],
        "missions": sum(s > 0 for s in stars), "missions_3star": sum(s >= 3 for s in stars),
        "xp": int(stats.get("xp") or 0),
        "book": 100 * min(1.0, int(session.get("index") or 0) / len(text)) if text else 0,
        "read": [(_day(s.get("ts")), s["eff_wpm"]) for s in speed.get("sessions") or []
                 if isinstance(s, dict) and s.get("eff_wpm")],
        "schulte": [(_day(r.get("ts")), r.get("result")) for v, rec in
                    ((speed.get("exercises") or {}).get("E-SHL") or {}).items() if v.startswith("5x5")
                    for r in (rec or {}).get("runs") or []],
    }
    before: dict[str, dict] = {}
    for lang in rules.LANGS:
        d = read(f"lang_{lang}.json") if lang != "en" else read("english.json") or read("lang_en.json")
        if not d:
            continue
        out[f"{lang}:known"] = _words(d)
        out[f"{lang}:set_1000"] = 1 if d.get("set_1000_done") else 0
        for rid, x in (d.get("achievements") or {}).items():
            key = f"{lang}:{rid}"
            rule = rules.rule_of(key)
            if rule:
                before[key] = {"day": _iso(x.get("unlocked_at") if isinstance(x, dict) else x),
                               "value": rule["need"]}
    return out, before


def _values(d: dict, found: dict) -> dict:
    tally = d.get("tally") if isinstance(d.get("tally"), dict) else {}
    return {**(tally.get("best") or {}), **found}


def _langs(d: dict, found: dict) -> set[str]:
    tally = rules.Tally(json.loads(json.dumps(d.get("tally") or {})))
    return tally.langs | {k.split(":")[0] for k, v in found.items() if k.endswith(":known") and v}


def update(folder: Path) -> list[str]:
    """Пересчитать по файлам пилота. Возвращает новые ключи."""
    found, before = facts(folder)
    with _lock:
        d = _open(folder)
        d.pop("built", None)
        first = not d.get("seen")
        legacy = {k: v for k, v in before.items() if k not in d["got"]}
        new = _put(folder, d, legacy, False)          # об этих знаках отсек языка уже сообщил сам
        more = rules.check(found, d["got"], rules.LANGS)
        for x in more.values():
            x["day"] = x["day"] or ("" if first else _today())
        new += _put(folder, d, more, not first)
        d["seen"] = True
        _write(folder, d)
    return new


def grant(folder: Path, key: str) -> bool:
    """Получено то, что видно только самому разделу (пройден уровень «Пути»)."""
    rule = rules.rule_of(key)
    with _lock:
        if rule is None or key in _read(folder)["got"]:
            return False
        d = _open(folder)
        d.pop("built", None)
        _put(folder, d, {key: {"day": _today(), "value": rule["need"]}}, True)
        _write(folder, d)
    return True


def take_new(folder: Path) -> list[str]:
    """Ещё не показанные пилоту ключи; второй раз не вернутся."""
    with _lock:
        mine = [k for f, k in _fresh if f == str(folder)]
        _fresh[:] = [x for x in _fresh if x[0] != str(folder)]
    return list(dict.fromkeys(mine))


# ------------------------------------------------------------------- показ
def view(folder: Path) -> list[dict]:
    """Список для экрана. Только читает: подходит для любого пилота экипажа."""
    d = _read(folder)
    found, before = facts(folder)
    got = {**before, **d["got"]}
    got.update(rules.check(found, got, rules.LANGS))
    return rules.view(got, _values(d, found), _langs(d, found))


def name_of(x: dict) -> tuple[str, str]:
    """(название, условие) на языке интерфейса."""
    title, desc = rules.TEXT[x["text"]]
    arg = _t(x["arg"]) if isinstance(x["arg"], str) else x["arg"]
    return _t(title).format(arg, x["need"]), _t(desc).format(arg, x["need"])


def describe(key: str) -> str:
    """Название одной строкой: у языковых — с языком."""
    lang, _, _rid = key.rpartition(":")
    title = name_of(rules.rule_of(key))[0]
    return f"{lang.upper()} · {title}" if lang else title


# ------------------------------------------------------------------- обмен с сервером
def waiting(folder: Path) -> bool:
    return any(not x.get("ok") for x in _read(folder)["got"].values())


def exchange(folder: Path, post) -> list[str]:
    """Отдать своё, забрать общее. `post(тело)` → ответ сервера. Возвращает пришедшее оттуда."""
    mine = _read(folder)["got"]
    res = post({"items": [{"key": k, "day": x.get("day") or "", "value": x.get("value") or 0}
                          for k, x in mine.items()]})
    items = {x["key"]: x for x in res.get("items") or [] if isinstance(x, dict) and rules.rule_of(x.get("key") or "")}
    with _lock:
        d = _open(folder)
        d.pop("built", None)
        came = [k for k in items if k not in d["got"]]
        for key, x in items.items():
            d["got"][key] = {"day": _iso(x.get("day")), "value": x.get("value") or 0, "source": x.get("source") or "",
                             "ok": True}
        for key, x in d["got"].items():
            if key not in items:
                x.pop("ok", None)       # другой сервер или новая база: отправим снова
        _write(folder, d)
    return came


class Watcher:
    """Показывает новое достижение и следит за файлами пилота. Считает в фоновом потоке."""

    def __init__(self, app, tell) -> None:
        self.app, self.tell = app, tell
        self._stamp: tuple | None = None
        self._thread: threading.Thread | None = None
        self._n = 0
        app.after(TICK_MS, self._tick)

    def _tick(self) -> None:
        self.app.after(TICK_MS, self._tick)
        if pilots.active() is None:
            return
        folder = Path(pilots.active_dir())
        new = take_new(folder)
        if new:
            self.tell(new)
        self._n += 1
        if self._n % LOOK_EVERY == 1:
            self.look(folder)

    def look(self, folder: Path) -> None:
        stamp = (str(folder), *(_mtime(folder / n) for n in _SOURCES))
        if stamp == self._stamp or (self._thread is not None and self._thread.is_alive()):
            return
        self._stamp = stamp
        self._thread = threading.Thread(target=self._run, args=(folder,), name="achievements", daemon=True)
        self._thread.start()

    @staticmethod
    def _run(folder: Path) -> None:
        try:
            update(folder)
        except Exception as exc:  # noqa: BLE001 — посчитаем, когда файлы изменятся снова
            pilots.log_error(f"achievements: {type(exc).__name__}: {exc}", "achievements_error.log")


def _mtime(path: Path) -> int:
    try:
        return path.stat().st_mtime_ns
    except OSError:
        return 0
