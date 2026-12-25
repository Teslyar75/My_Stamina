"""Прогресс курса: XP, цена подсказок и интервальное повторение.

Состояние — обычный словарь, его хранит вызывающий (lounge.json или БД):
``{"items": {id: {"xp", "box", "due", "tries", "hints", "done"}}, "drafts": {id: код}, "lesson": id}``.
"""
from __future__ import annotations

import time

DAY = 86400
#: Через сколько дней вернуть задание; box растёт при решении без подсказок.
INTERVALS = (1, 3, 7, 21, 60)
SOLUTION = 99                    # «подсказка», открывающая решение


def empty() -> dict:
    return {"items": {}, "drafts": {}, "lesson": ""}


def entry(state: dict, item_id: str) -> dict:
    return state.setdefault("items", {}).setdefault(
        item_id, {"xp": 0, "box": 0, "due": 0, "tries": 0, "hints": 0, "done": False})


def note_hint(state: dict, item_id: str, level: int) -> None:
    e = entry(state, item_id)
    e["hints"] = max(int(e.get("hints", 0)), int(level))


def reward(xp: int, tries: int, hints: int) -> int:
    """Полная награда — за самостоятельное решение; за подсмотренное — четверть."""
    if hints >= SOLUTION:
        return max(1, xp // 4)
    return max(1, round(xp * max(0.4, 1 - 0.2 * hints - 0.1 * min(tries, 3))))


def record(state: dict, item_id: str, ok: bool, xp: int, now: float | None = None) -> int:
    """Записать попытку. Возвращает начисленный XP (один раз за задание)."""
    now = time.time() if now is None else now
    e = entry(state, item_id)
    if not ok:
        e["tries"] = int(e.get("tries", 0)) + 1
        if e.get("done"):                    # забыл на повторении — вернуть в начало
            e["box"], e["due"] = 0, now + DAY
        return 0
    clean = not e.get("hints") and not e.get("tries")
    gained = 0
    if not e.get("done"):
        gained = reward(xp, int(e.get("tries", 0)), int(e.get("hints", 0)))
        e["xp"], e["done"] = gained, True
        e["box"] = 1 if clean else 0
    elif now >= e.get("due", 0):
        e["box"] = min(int(e.get("box", 0)) + 1, len(INTERVALS) - 1) if clean else 0
    e["due"] = now + INTERVALS[e["box"]] * DAY
    e["tries"] = e["hints"] = 0
    return gained


def due(state: dict, now: float | None = None) -> list[str]:
    """Что пора повторить: самые просроченные — первыми."""
    now = time.time() if now is None else now
    rows = [(e.get("due", 0), k) for k, e in (state.get("items") or {}).items()
            if e.get("done") and e.get("due", 0) <= now]
    return [k for _, k in sorted(rows)]


def score(state: dict) -> int:
    return sum(int(e.get("xp", 0)) for e in (state.get("items") or {}).values())


def done_ids(state: dict) -> set[str]:
    return {k for k, e in (state.get("items") or {}).items() if e.get("done")}
