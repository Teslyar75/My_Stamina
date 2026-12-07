"""Оповещение о входе в отсек — только для новичков и не больше пяти раз на отсек.

Правила (просьба пилота):
1. Говорим только новичку: новый пилот и первые входы.
2. На каждый отсек — не больше LIMIT оповещений; после пятого молчим.
3. Счёт ведётся по отсеку: если в «Радиорубку» заходили пять раз, а в
   «Документы» ни разу — по документам оповещение будет.
4. Пилот, который уже обошёл отсеки, не слышит ничего.

Счётчик живёт в папке пилота (`zone_visits.json`), поэтому он свой у каждого
пилота и переживает перезапуск. Гость без пилота — отдельный файл в корне.
"""
from __future__ import annotations

import json
from pathlib import Path

#: Сколько раз максимум проговариваем отсек.
LIMIT = 5

FILE = "zone_visits.json"


def _store_path() -> Path:
    """Файл счётчика: в папке активного пилота, иначе в корне данных."""
    try:
        from stamina import pilots

        base = pilots.active_dir()
    except Exception:  # noqa: BLE001 — без реестра пилотов работаем в корне
        base = Path.home() / ".stamina"
    try:
        base.mkdir(parents=True, exist_ok=True)
    except OSError:
        pass
    return base / FILE


def _read() -> dict:
    path = _store_path()
    try:
        data = json.loads(path.read_text(encoding="utf-8"))
    except (OSError, ValueError):
        return {}
    return data if isinstance(data, dict) else {}


def _write(data: dict) -> None:
    path = _store_path()
    tmp = path.with_suffix(".tmp")
    try:
        tmp.write_text(json.dumps(data, ensure_ascii=False, indent=1), encoding="utf-8")
        tmp.replace(path)
    except OSError:
        pass


def visits(zone: str) -> int:
    """Сколько раз пилот заходил в этот отсек."""
    return int(_read().get(str(zone), 0) or 0)


def should_greet(zone: str) -> bool:
    """Пора ли проговаривать отсек: не больше LIMIT раз и только если есть о чём."""
    zone = str(zone or "")
    if not zone:
        return False
    return visits(zone) < LIMIT


def note_visit(zone: str) -> int:
    """Записать вход в отсек и вернуть новое число входов."""
    zone = str(zone or "")
    if not zone:
        return 0
    data = _read()
    n = int(data.get(zone, 0) or 0) + 1
    data[zone] = n
    _write(data)
    return n


def reset() -> None:
    """Сбросить счётчики (например, при «Начать заново» в настройках)."""
    _write({})
