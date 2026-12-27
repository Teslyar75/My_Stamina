"""Личная копия программы: агент её менял — автообновление больше не пишет поверх.

Обновление из ZIP заменяет файлы целиком и стёрло бы сделанное пилотом с агентом. После первой
правки корабль ставит отметку в данных экипажа; обновить программу по-прежнему можно вручную.
У git-копии отметка не нужна: git сам не обновляет изменённое.
"""
from __future__ import annotations

import time
from pathlib import Path

FILE = "own_copy.json"
#: Где лежит программа: данные пилота и служебные папки сюда не входят.
PARTS = ("stamina", "main.py", ".opencode")


def _path():
    from stamina import orion
    return orion._root() / FILE  # noqa: SLF001


def changed() -> bool:
    return _path().is_file()


def touched(root: Path, since: float) -> bool:
    """Изменился ли с момента since хоть один файл программы."""
    since -= 1.0        # часы файловой системы Windows отстают от системных на доли секунды
    for part in PARTS:
        base = root / part
        files = [base] if base.is_file() else base.rglob("*")
        for path in files:
            if "__pycache__" in path.parts:
                continue
            try:
                if path.is_file() and path.stat().st_mtime >= since:
                    return True
            except OSError:
                continue
    return False


def note(since: float) -> None:
    """После работы агента с правом правки: если файлы программы изменились — поставить отметку."""
    from stamina import orion
    if changed() or not touched(orion.PROJECT_DIR, since):
        return
    try:
        orion._write_json(_path(), {"version": 1, "changed": time.time()})  # noqa: SLF001
    except OSError:
        pass
