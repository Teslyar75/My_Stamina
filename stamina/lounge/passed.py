"""Сколько пройдено в каждой игре «Отдыха»: (сделано, всего) или None, если конца нет."""
from __future__ import annotations

import json

from . import store


def _course(cls, data: dict) -> tuple[int, int]:
    from .courses import loader, progress
    ids = {it["id"] for les in loader.lessons(cls.course) for it in les["items"]}
    state = (data.get("courses") or {}).get(cls.course)
    return len(ids & progress.done_ids(state if isinstance(state, dict) else {})), len(ids)


def _terminal(cls, data: dict) -> tuple[int, int]:
    ids = {m["id"] for m in cls.missions if m["id"] != "sandbox"}
    saved = data.get(cls.game_id)
    saved = saved if isinstance(saved, dict) else {}
    if "earned" in saved:
        return len(ids & set(saved["earned"] or {})), len(ids)
    # запись прошлой версии: номера миссий старого списка (terminal_game.load_progress)
    old = {cls.legacy[i] for i in saved.get("completed") or ()
           if isinstance(i, int) and 0 <= i < len(cls.legacy) and cls.legacy[i]}
    return len(ids & {cls.missions[n - 1]["id"] for n in old}), len(ids)


def _vim(_cls, data: dict) -> tuple[int, int]:
    from .vim_trainer import LESSONS
    saved = data.get("vim_trainer")
    done = saved.get("completed") if isinstance(saved, dict) else ()
    return len({i for i in done or () if isinstance(i, int) and 0 <= i < len(LESSONS)}), len(LESSONS)


def _trainer(_cls, _data: dict) -> tuple[int, int]:
    from stamina import terraformer_strategy as strategy, terraformer_trainer as tt
    try:                                  # сама игра не нужна - только список заданий из сохранения
        saved = json.loads(tt.blueprint_path().read_text(encoding="utf-8")).get("missions")
    except (OSError, ValueError, AttributeError):
        saved = None
    book = strategy.MissionBook.from_dict(saved) if isinstance(saved, dict) else strategy.MissionBook()
    return book.done_count(), len(book.missions)


def _planet(_cls, data: dict) -> tuple[int, int]:
    from stamina.planet_model import SECTORS
    saved = data.get("planet")
    stars = saved.get("valleys") if isinstance(saved, dict) else None
    return sum(bool(stars.get(s.id)) for s in SECTORS) if isinstance(stars, dict) else 0, len(SECTORS)


def of(cls, data: dict | None = None) -> tuple[int, int] | None:
    data = store.load() if data is None else data
    try:
        if hasattr(cls, "course"):
            return _course(cls, data)
        if getattr(cls, "missions", None) and hasattr(cls, "legacy"):
            return _terminal(cls, data)
        how = {"vim_trainer": _vim, "trainer": _trainer, "planet": _planet}.get(cls.game_id)
        return how(cls, data) if how else None
    except Exception:  # noqa: BLE001 - испорченная запись не должна закрывать лобби
        return None
