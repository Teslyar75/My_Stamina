"""Проверка курса Advanced Grammar in Use (C1): те же правила, что и у Мёрфи.

python tools/advanced_grammar_check.py — проверить индекс и все написанные уроки.
Код возврата 1, если есть ошибки. Урок без файла не считается ошибкой:
каталог может пополняться порциями.
"""
from __future__ import annotations

import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(ROOT))
sys.path.insert(0, str(ROOT / "tools"))

from stamina.english.grammar import advanced as A  # noqa: E402
from grammar_lessons_check import check_lesson  # noqa: E402


def main() -> int:
    problems: list[str] = []
    units = A.units()
    if len(units) != 10:
        problems.append(f"в индексе {len(units)} юнитов, ожидалось 10")
    module_ids = {m["id"] for m in A.modules()}
    for u in units:
        uid = str(u["n"])
        if str(u.get("level", "")).lower() != "c1":
            problems.append(f"{uid}: уровень {u.get('level')!r}, ожидалось C1")
        if u.get("module") not in module_ids:
            problems.append(f"{uid}: нет модуля {u.get('module')!r}")
        problems.extend(f"{uid}: {e}" for e in check_lesson(uid, u, A))
        if A.lesson_exists(uid):
            lesson = A.load_lesson(uid)
            if not str(lesson.get("attribution") or "").strip():
                problems.append(f"{uid}: нет attribution (источник тем)")
    for e in problems:
        print(e)
    written = A.available()
    print(f"юнитов в индексе: {len(units)}, написано: {written}, ошибок: {len(problems)}")
    return 1 if problems else 0


if __name__ == "__main__":
    if hasattr(sys.stdout, "reconfigure"):
        sys.stdout.reconfigure(encoding="utf-8")
    sys.exit(main())
