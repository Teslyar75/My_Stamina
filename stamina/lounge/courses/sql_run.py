"""SQL-стенд: настоящий SQLite в памяти с учебной базой орбитальной станции.

Каждый запуск получает свежую копию базы, поэтому ``DROP TABLE`` ничего не портит.
Проверка сравнивает результат ученика с эталонным, а не текст запроса.
"""
from __future__ import annotations

import sqlite3
import time

MAX_ROWS = 200
TIME_LIMIT = 3.0

SCHEMA = """
CREATE TABLE ships (
  id INTEGER PRIMARY KEY, name TEXT NOT NULL UNIQUE, class TEXT NOT NULL,
  capacity INTEGER NOT NULL, launched INTEGER);
CREATE TABLE crew (
  id INTEGER PRIMARY KEY, name TEXT NOT NULL, role TEXT NOT NULL,
  salary INTEGER NOT NULL, ship_id INTEGER REFERENCES ships(id),
  boss_id INTEGER REFERENCES crew(id), hired TEXT NOT NULL);
CREATE TABLE planets (
  id INTEGER PRIMARY KEY, name TEXT NOT NULL, distance REAL NOT NULL, habitable INTEGER NOT NULL);
CREATE TABLE missions (
  id INTEGER PRIMARY KEY, title TEXT NOT NULL, ship_id INTEGER NOT NULL REFERENCES ships(id),
  planet_id INTEGER NOT NULL REFERENCES planets(id), status TEXT NOT NULL,
  started TEXT NOT NULL, cost INTEGER);
CREATE TABLE mission_crew (
  mission_id INTEGER NOT NULL REFERENCES missions(id), crew_id INTEGER NOT NULL REFERENCES crew(id),
  hours INTEGER NOT NULL, PRIMARY KEY (mission_id, crew_id));
INSERT INTO ships VALUES
 (1,'Orion','cruiser',12,2018),(2,'Vega','scout',4,2021),(3,'Lyra','cargo',8,2015),
 (4,'Nova','scout',3,2023),(5,'Atlas','cargo',10,NULL);
INSERT INTO crew VALUES
 (1,'Ada','captain',9500,1,NULL,'2018-03-01'),(2,'Boris','engineer',6200,1,1,'2019-07-15'),
 (3,'Chen','pilot',7100,1,1,'2020-01-10'),(4,'Dina','captain',8800,2,NULL,'2021-02-20'),
 (5,'Egor','pilot',6900,2,4,'2021-05-05'),(6,'Fatima','engineer',6400,3,8,'2016-11-30'),
 (7,'Gleb','medic',5900,1,1,'2022-08-01'),(8,'Hana','captain',8600,3,NULL,'2015-09-12'),
 (9,'Ivan','pilot',7100,3,8,'2023-04-18'),(10,'Jun','engineer',6200,NULL,NULL,'2024-06-03');
INSERT INTO planets VALUES
 (1,'Mars',225.0,0),(2,'Europa',628.0,0),(3,'Kepler-22b',5870000.0,1),(4,'Titan',1200.0,0),(5,'Proxima b',40100.0,1);
INSERT INTO missions VALUES
 (1,'Ice drill',1,2,'done','2024-01-15',1200),(2,'Red supply',3,1,'done','2024-02-10',450),
 (3,'Deep look',2,5,'active','2024-05-01',3100),(4,'Methane lake',1,4,'failed','2024-06-20',900),
 (5,'Second base',3,1,'active','2024-09-05',700),(6,'New home',1,3,'planned','2025-01-10',NULL);
INSERT INTO mission_crew VALUES
 (1,1,120),(1,2,200),(1,3,150),(2,6,80),(2,8,60),(3,4,310),(3,5,290),(4,1,40),(4,3,55),(4,7,70),(5,8,90),(5,9,110);
"""

#: Что можно в учебной песочнице; ATTACH и расширения дали бы доступ к файлам.
_DENY = {sqlite3.SQLITE_ATTACH, sqlite3.SQLITE_DETACH}


class SqlError(Exception):
    pass


def _connect() -> sqlite3.Connection:
    con = sqlite3.connect(":memory:", isolation_level=None)
    con.executescript(SCHEMA)
    con.execute("PRAGMA foreign_keys = ON")
    con.execute("PRAGMA max_page_count = 8192")          # 32 МБ на базу — учебной хватит

    def guard(action, a1, _a2, _db, _trg):
        if action == sqlite3.SQLITE_PRAGMA and _a2 is not None and str(a1).lower() in (
                "max_page_count", "page_size", "temp_store_directory", "cache_size", "mmap_size"):
            return sqlite3.SQLITE_DENY
        if action in _DENY or (action == sqlite3.SQLITE_FUNCTION and str(_a2).lower() == "load_extension"):
            return sqlite3.SQLITE_DENY
        return sqlite3.SQLITE_OK

    con.set_authorizer(guard)
    if hasattr(con, "setlimit"):                         # Python 3.11+
        con.setlimit(sqlite3.SQLITE_LIMIT_LENGTH, 1_000_000)
    return con


def split_statements(text: str) -> list[str]:
    """Разделить скрипт по «;», не ломая строки, комментарии и тела триггеров."""
    out, buf = [], ""
    for ch in text:
        buf += ch
        if ch == ";" and sqlite3.complete_statement(buf):
            out.append(buf)
            buf = ""
    if buf.strip():
        out.append(buf)
    return [s for s in out if _meaningful(s)]


def _meaningful(sql: str) -> bool:
    lines = [ln.split("--", 1)[0] for ln in sql.splitlines()]
    return bool("".join(lines).strip(" ;\t\n"))


def _run(con: sqlite3.Connection, text: str) -> tuple[list[dict], str]:
    """Выполнить скрипт: таблицы результатов и ошибка (если была)."""
    results: list[dict] = []
    deadline = time.monotonic() + TIME_LIMIT
    con.set_progress_handler(lambda: 1 if time.monotonic() > deadline else 0, 5000)
    try:
        for stmt in split_statements(text):
            cur = con.execute(stmt)
            if cur.description:
                rows = cur.fetchmany(MAX_ROWS + 1)
                results.append({"columns": [d[0] for d in cur.description],
                                "rows": [list(r) for r in rows[:MAX_ROWS]],
                                "more": len(rows) > MAX_ROWS})
            elif cur.rowcount >= 0:
                results.append({"changed": cur.rowcount})
    except sqlite3.OperationalError as exc:
        if "interrupted" in str(exc):
            return results, "Запрос остановлен: выполнялся дольше 3 секунд (нет условия соединения?)"
        return results, f"SQL: {exc}"
    except (sqlite3.Error, sqlite3.Warning) as exc:
        return results, f"SQL: {exc}"
    finally:
        con.set_progress_handler(None, 0)
    return results, ""


def _cell(v) -> str:
    if v is None:
        return "NULL"
    if isinstance(v, bytes):
        return "x'" + v.hex() + "'"
    return str(v)


def format_results(results: list[dict]) -> str:
    parts = []
    for r in results:
        if "changed" in r:
            parts.append(f"OK, изменено строк: {r['changed']}")
            continue
        rows = [[_cell(v) for v in row] for row in r["rows"]]
        widths = [min(40, max([len(c)] + [len(row[i]) for row in rows])) for i, c in enumerate(r["columns"])]
        def fmt(vals, widths=widths):
            return " │ ".join(v[:40].ljust(w) for v, w in zip(vals, widths)).rstrip()
        lines = [fmt(r["columns"]), "─┼─".join("─" * w for w in widths)] + [fmt(row) for row in rows]
        tail = " (показаны первые)" if r["more"] else ""
        parts.append("\n".join(lines) + f"\n({len(rows)} строк{tail})")
    return "\n\n".join(parts)


def _norm_row(row: list) -> tuple:
    return tuple(round(v, 6) if isinstance(v, float) else v for v in row)


def _last_table(results: list[dict]) -> dict | None:
    return next((r for r in reversed(results) if "columns" in r), None)


def _compare(mine: dict | None, want: dict | None, ordered: bool) -> str:
    if want is None:
        return ""
    if mine is None:
        return "Запрос не вернул таблицу: нужен SELECT."
    if len(mine["columns"]) != len(want["columns"]):
        return (f"Столбцов {len(mine['columns'])}, а нужно {len(want['columns'])}: "
                + ", ".join(want["columns"]))
    a, b = [_norm_row(r) for r in mine["rows"]], [_norm_row(r) for r in want["rows"]]
    if len(a) != len(b):
        return f"Строк получилось {len(a)}, а ожидается {len(b)}."
    if a == b:
        return ""
    if sorted(a, key=repr) == sorted(b, key=repr):
        return "Строки верные, но порядок не тот: проверь ORDER BY." if ordered else ""
    return "Число строк верное, но значения отличаются. Проверь столбцы, условия и порядок полей."


def run(code: str, task: dict | None = None) -> dict:
    """Выполнить код; с task — ещё и сверить с эталоном."""
    con = _connect()
    try:
        results, error = _run(con, code)
        res = {"output": format_results(results), "error": error, "ok": False, "message": "", "image": ""}
        if error or task is None:
            return res
        ref = _connect()
        try:
            want, ref_err = _run(ref, task["solution"])
            if ref_err:
                raise SqlError(f"эталон: {ref_err}")
            if task.get("check"):
                # Состояние базы: одни и те же контрольные запросы к обеим копиям
                mine_c, err_c = _run(con, task["check"])
                want_c, _ = _run(ref, task["check"])
                if err_c:
                    res["message"] = "База не в том состоянии: " + err_c
                    return res
                for a, b in zip(mine_c, want_c):
                    if "columns" in b and a != b:
                        res["message"] = "Состояние базы отличается от ожидаемого:\n" + format_results([b])
                        return res
            else:
                ordered = "order by" in task["solution"].lower()
                why = _compare(_last_table(results), _last_table(want), ordered)
                if why:
                    res["message"] = why
                    return res
            res["ok"] = True
            return res
        finally:
            ref.close()
    finally:
        con.close()
