"""Проверка курса Advanced Grammar in Use (C1 и C2): те же правила, что и у Мёрфи.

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


EXPECTED_TOTAL = 100
EXPECTED_PER_LEVEL = 50


def main() -> int:
    problems: list[str] = []
    units = A.units()
    if len(units) != EXPECTED_TOTAL:
        problems.append(f"в индексе {len(units)} юнитов, ожидалось {EXPECTED_TOTAL}")
    for level in A.LEVELS:
        count = len(A.by_level(level))
        if count != EXPECTED_PER_LEVEL:
            problems.append(
                f"уровень {level.upper()}: {count} юнитов, ожидалось {EXPECTED_PER_LEVEL}"
            )
    modules = {m["id"]: m for m in A.modules()}
    book = next((b for b in A.books() if b.get("id") == "advanced"), {})
    if int(book.get("units") or 0) != len(units):
        problems.append(f"в книге заявлено {book.get('units')} юнитов, в индексе {len(units)}")
    if [str(x).upper() for x in book.get("levels") or []] != [x.upper() for x in A.LEVELS]:
        problems.append(f"в книге указаны уровни {book.get('levels')!r}, ожидалось {A.LEVELS!r}")
    for u in units:
        uid = str(u["n"])
        level = str(u.get("level", "")).lower()
        if level not in A.LEVELS:
            problems.append(f"{uid}: уровень {u.get('level')!r}, ожидалось {A.LEVELS!r}")
        module = modules.get(u.get("module"))
        if module is None:
            problems.append(f"{uid}: нет модуля {u.get('module')!r}")
        elif str(module.get("level") or "").lower() != level:
            problems.append(f"{uid}: модуль {u.get('module')!r} другого уровня")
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
