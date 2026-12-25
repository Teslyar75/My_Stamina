"""Учебный MongoDB: язык mongosh поверх документов в памяти.

Понимает ``db.<коллекция>.<метод>(...)`` с цепочками ``.sort().limit()``: find, insert,
update, delete, aggregate, индексы, explain. Ни сети, ни ``eval`` — свой разборщик
литералов JavaScript, поэтому тот же модуль безопасно работает на веб-сервере.
"""
from __future__ import annotations

import copy
import json
import re
import threading
from functools import cmp_to_key

MAX_DOCS = 20_000
MAX_STEPS = 400_000
_budget = threading.local()


class MongoError(Exception):
    pass


def _tick() -> None:
    """Общий бюджет запроса: вложенные массивы умеют расти экспоненциально."""
    _budget.n = getattr(_budget, "n", 0) + 1
    if _budget.n > MAX_STEPS:
        raise MongoError("запрос слишком большой для тренажёра")


class ObjectId(str):
    pass


class Date(str):
    pass


class Regex:
    def __init__(self, src: str, flags: str = "") -> None:
        # re держит GIL: повтор группы вроде (a+)+ на сервере остановил бы всех
        bare = re.sub(r"\\.|\[(?:\\.|[^\]])*\]", "x", src)
        if len(src) > 200 or re.search(r"\)\s*[*+{]", bare) or len(re.findall(r"[*+]|\{\d*,\d*\}", bare)) > 3:
            raise MongoError("регулярное выражение слишком сложное: не больше трёх повторов и без повтора групп")
        try:
            self.re = re.compile(src, re.I if "i" in flags else 0)
        except re.error as exc:
            raise MongoError(f"регулярное выражение: {exc}") from exc
        self.src = f"/{src}/{flags}"

    def __eq__(self, other):
        return isinstance(other, Regex) and self.src == other.src


def seed() -> dict[str, list[dict]]:
    crew = [
        ("Ada", "captain", 41, ["command", "navigation"], "Orion", "Mars", 9500, True),
        ("Boris", "engineer", 35, ["repair", "docker"], "Orion", "Mars", 6200, True),
        ("Chen", "pilot", 29, ["navigation", "python"], "Orion", "Earth", 7100, True),
        ("Dina", "captain", 45, ["command"], "Vega", "Earth", 8800, False),
        ("Egor", "pilot", 33, ["navigation"], "Vega", "Titan", 6900, True),
        ("Fatima", "engineer", 38, ["repair", "python", "sql"], "Lyra", "Mars", 6400, True),
        ("Gleb", "medic", 52, ["surgery"], "Orion", "Titan", 5900, False),
        ("Hana", "captain", 48, ["command", "sql"], "Lyra", "Earth", 8600, True),
    ]
    logs = [("Orion", "info", 3), ("Orion", "error", 12), ("Vega", "error", 7), ("Lyra", "info", 1),
            ("Orion", "warn", 5), ("Vega", "info", 2), ("Orion", "error", 9), ("Lyra", "warn", 4)]
    return {
        "crew": [{"_id": i, "name": n, "role": r, "age": a, "skills": s, "ship": sh,
                  "home": {"planet": p, "zone": "north" if i % 2 else "south"}, "salary": sal, "active": act}
                 for i, (n, r, a, s, sh, p, sal, act) in enumerate(crew, 1)],
        "ships": [{"_id": "Orion", "class": "cruiser", "fuel": 80,
                   "modules": [{"name": "lab", "power": 40}, {"name": "radar", "power": 15}]},
                  {"_id": "Vega", "class": "scout", "fuel": 35, "modules": [{"name": "radar", "power": 25}]},
                  {"_id": "Lyra", "class": "cargo", "fuel": 60, "modules": []}],
        "logs": [{"_id": i, "ship": s, "level": lv, "ms": ms} for i, (s, lv, ms) in enumerate(logs, 1)],
    }


# ─── разбор mongosh ────────────────────────────────────────────────────────────

_TOKEN = re.compile(r"""
    (?P<ws>\s+|//[^\n]*|/\*.*?\*/)
  | (?P<num>-?\d+(?:\.\d+)?(?:[eE][+-]?\d+)?)
  | (?P<str>"(?:\\.|[^"\\\n])*"|'(?:\\.|[^'\\\n])*')
  | (?P<name>[A-Za-z_$][\w$]*)
  | (?P<punct>[{}\[\]():,.;])
""", re.X | re.S)


def _tokens(text: str) -> list[tuple[str, object]]:
    out: list[tuple[str, object]] = []
    i = 0
    while i < len(text):
        if text[i] == "/" and text[i:i + 2] not in ("//", "/*") and (not out or out[-1][1] in ("(", ":", ",", "[")):
            m = re.compile(r"/((?:\\.|[^/\\\n])+)/([a-z]*)").match(text, i)
            if m:
                out.append(("regex", Regex(m[1], m[2])))
                i = m.end()
                continue
        m = _TOKEN.match(text, i)
        if not m:
            raise MongoError(f"не понимаю символ «{text[i]}» возле: {text[i:i + 20]!r}")
        i = m.end()
        kind = m.lastgroup
        if kind == "ws":
            continue
        val: object = m[0]
        if kind == "num":
            val = float(m[0]) if re.search(r"[.eE]", m[0]) else int(m[0])
        elif kind == "str":
            val = re.sub(r"\\(.)", lambda k: {"n": "\n", "t": "\t"}.get(k[1], k[1]), m[0][1:-1])
        out.append((kind, val))
    return out


class _Parser:
    def __init__(self, text: str) -> None:
        self.toks = _tokens(text)
        self.i = 0

    def peek(self):
        return self.toks[self.i] if self.i < len(self.toks) else ("end", "конец")

    def next(self):
        tok = self.peek()
        self.i += 1
        return tok

    def expect(self, ch: str) -> None:
        kind, val = self.next()
        if kind != "punct" or val != ch:
            raise MongoError(f"ожидалось «{ch}», а встретилось «{val}»: проверь скобки и запятые")

    def is_punct(self, ch: str) -> bool:
        return self.peek() == ("punct", ch)

    def value(self):
        kind, val = self.next()
        if kind in ("num", "str", "regex"):
            return val
        if kind == "name":
            if val in ("true", "false", "null", "undefined"):
                return {"true": True, "false": False}.get(val)
            if val == "new":
                return self.value()
            if val in ("ObjectId", "ISODate", "Date", "NumberInt", "NumberLong", "NumberDecimal"):
                args = self.args()
                arg = args[0] if args else "2026-11-21T10:00:00Z"
                if val == "ObjectId":
                    return ObjectId(arg)
                return Date(arg) if val in ("ISODate", "Date") else arg
            raise MongoError(f"неизвестное слово «{val}»: строки пишут в кавычках")
        if val == "{":
            obj: dict = {}
            while not self.is_punct("}"):
                k, key = self.next()
                if k not in ("name", "str", "num"):
                    raise MongoError(f"ожидалось имя поля, а встретилось «{key}»")
                if k == "name" and self.is_punct("."):
                    raise MongoError(f"поле с точкой берут в кавычки: \"{key}....\"")
                self.expect(":")
                obj[str(key)] = self.value()
                if not self.is_punct("}"):
                    self.expect(",")
            self.next()
            return obj
        if val == "[":
            arr = []
            while not self.is_punct("]"):
                arr.append(self.value())
                if not self.is_punct("]"):
                    self.expect(",")
            self.next()
            return arr
        raise MongoError(f"неожиданное «{val}»")

    def args(self) -> list:
        self.expect("(")
        out = []
        while not self.is_punct(")"):
            out.append(self.value())
            if not self.is_punct(")"):
                self.expect(",")
        self.next()
        return out

    def statements(self) -> list[tuple[str, list[tuple[str, list]]]]:
        """[(коллекция, [(метод, аргументы), …]), …]; коллекция '' — методы самого db."""
        out = []
        while self.i < len(self.toks):
            if self.is_punct(";"):
                self.next()
                continue
            kind, val = self.next()
            if (kind, val) == ("name", "show"):
                what = self.next()[1]
                if what not in ("collections", "tables"):
                    raise MongoError("поддерживается show collections")
                out.append(("", [("getCollectionNames", [])]))
                continue
            if (kind, val) != ("name", "db"):
                raise MongoError(f"команда начинается с db.<коллекция>, а не с «{val}»")
            self.expect(".")
            path = [self.next()[1]]
            calls: list[tuple[str, list]] = []
            while True:
                if self.is_punct("("):
                    calls.append((str(path.pop()), self.args()))
                    if self.is_punct("."):
                        self.next()
                        path.append(self.next()[1])
                        continue
                    break
                if self.is_punct("."):
                    self.next()
                    path.append(self.next()[1])
                    continue
                raise MongoError(f"у db.{'.'.join(map(str, path))} нет вызова метода: добавь ()")
            if path:
                coll = ".".join(map(str, path))
            elif calls[0][0] == "getCollection":
                coll = str(calls.pop(0)[1][0])
            else:
                coll = ""
            out.append((coll, calls))
        return out


# ─── значения и сравнение ──────────────────────────────────────────────────────

_MISSING = object()


def _rank(v) -> int:
    if v is None or v is _MISSING:
        return 1
    if isinstance(v, bool):
        return 8
    if isinstance(v, (int, float)):
        return 2
    if isinstance(v, ObjectId):
        return 7
    if isinstance(v, Date):
        return 9
    if isinstance(v, str):
        return 3
    if isinstance(v, dict):
        return 4
    return 5 if isinstance(v, list) else 10


def _cmp(a, b) -> int:
    _tick()
    ra, rb = _rank(a), _rank(b)
    if ra != rb:
        return -1 if ra < rb else 1
    if ra == 1:
        return 0
    if ra == 4:
        a, b = list(a.items()), list(b.items())
    if isinstance(a, (list, tuple)):
        for x, y in zip(a, b):
            c = _cmp(list(x), list(y)) if isinstance(x, tuple) else _cmp(x, y)
            if c:
                return c
        a, b = len(a), len(b)
    return (a > b) - (a < b)


def _values(doc, path: str) -> list:
    """Все значения по пути «a.b.c»; массивы раскрываются, как в MongoDB."""
    head, _, rest = path.partition(".")
    if isinstance(doc, list):
        if head.isdigit():
            if int(head) >= len(doc):
                return []
            return _values(doc[int(head)], rest) if rest else [doc[int(head)]]
        return [v for d in doc if isinstance(d, dict) for v in _values(d, path)]
    if not isinstance(doc, dict) or head not in doc:
        return []
    return _values(doc[head], rest) if rest else [doc[head]]


def _get(doc, path: str):
    """Значение поля для выражений агрегации (массив объектов → массив значений)."""
    cur = doc
    for i, part in enumerate(path.split(".")):
        if isinstance(cur, list):
            rest = ".".join(path.split(".")[i:])
            return [v for v in (_get(d, rest) for d in cur) if v is not _MISSING]
        if not isinstance(cur, dict) or part not in cur:
            return _MISSING
        cur = cur[part]
    return cur


def _is_ops(cond) -> bool:
    return isinstance(cond, dict) and bool(cond) and all(k.startswith("$") for k in cond)


_TYPES = {"string": 3, "number": 2, "int": 2, "double": 2, "bool": 8, "array": 5, "object": 4, "null": 1, "date": 9}


def _test(op: str, arg, vals: list, cond: dict) -> bool:
    flat = vals + [x for v in vals if isinstance(v, list) for x in v]
    if op == "$eq":
        if isinstance(arg, Regex):
            return any(isinstance(v, str) and arg.re.search(v[:500]) for v in flat)
        if arg is None:
            return not vals or any(v is None for v in flat)
        return any(_cmp(v, arg) == 0 for v in flat)
    if op == "$ne":
        return not _test("$eq", arg, vals, cond)
    if op in ("$gt", "$gte", "$lt", "$lte"):
        ok = {"$gt": lambda c: c > 0, "$gte": lambda c: c >= 0, "$lt": lambda c: c < 0, "$lte": lambda c: c <= 0}[op]
        return any(_rank(v) == _rank(arg) and ok(_cmp(v, arg)) for v in flat)
    if op in ("$in", "$nin", "$all", "$and", "$or", "$nor") and not isinstance(arg, list):
        raise MongoError(f"{op} ждёт массив: {op}: [ ... ]")
    if op == "$in":
        return any(_test("$eq", a, vals, cond) for a in arg)
    if op == "$nin":
        return not _test("$in", arg, vals, cond)
    if op == "$all":
        return all(_test("$eq", a, vals, cond) for a in arg)
    if op == "$exists":
        return bool(vals) == bool(arg)
    if op == "$size":
        return any(isinstance(v, list) and len(v) == arg for v in vals)
    if op == "$type":
        return any(_rank(v) == _TYPES.get(str(arg)) for v in vals)
    if op == "$regex":
        rx = arg if isinstance(arg, Regex) else Regex(str(arg), str(cond.get("$options", "")))
        return _test("$eq", rx, vals, cond)
    if op == "$options":
        return True
    if op == "$not":
        return not _field_match(arg, vals)
    if op == "$mod":
        return any(isinstance(v, (int, float)) and v % arg[0] == arg[1] for v in flat)
    if op == "$elemMatch":
        items = [x for v in vals if isinstance(v, list) for x in v]
        if _is_ops(arg):
            return any(_field_match(arg, [x]) for x in items)
        return any(isinstance(x, dict) and match(x, arg) for x in items)
    raise MongoError(f"неизвестный оператор {op}")


def _field_match(cond, vals: list) -> bool:
    if _is_ops(cond):
        return all(_test(op, arg, vals, cond) for op, arg in cond.items())
    return _test("$eq", cond, vals, {})


def match(doc: dict, query: dict) -> bool:
    if not isinstance(query, dict):
        raise MongoError("фильтр — это объект: { поле: значение }")
    for key, cond in query.items():
        if key in ("$and", "$or", "$nor"):
            if not isinstance(cond, list):
                raise MongoError(f"{key} ждёт массив условий")
            hits = [match(doc, q) for q in cond]
            if not {"$and": all(hits), "$or": any(hits), "$nor": not any(hits)}[key]:
                return False
        elif key == "$expr":
            if not _truthy(expr(cond, doc)):
                return False
        elif key.startswith("$"):
            raise MongoError(f"неизвестный оператор верхнего уровня {key}")
        elif not _field_match(cond, _values(doc, key)):
            return False
    return True


# ─── изменение документов ──────────────────────────────────────────────────────

def _set(doc: dict, path: str, value) -> None:
    parts = path.split(".")
    cur = doc
    for p in parts[:-1]:
        if isinstance(cur, list):
            if not p.isdigit() or int(p) >= len(cur):
                raise MongoError(f"нет элемента «{p}» в массиве")
            cur = cur[int(p)]
        else:
            cur = cur.setdefault(p, {})
        if not isinstance(cur, (dict, list)):
            raise MongoError(f"нельзя создать поле внутри скаляра: {path}")
    if isinstance(cur, list):
        cur[int(parts[-1])] = value
    else:
        cur[parts[-1]] = value


def _unset(doc, path: str) -> None:
    *head, last = path.split(".")
    cur = doc
    for p in head:
        cur = cur.get(p) if isinstance(cur, dict) else None
    if isinstance(cur, dict):
        cur.pop(last, None)


def apply_update(doc: dict, upd: dict, query: dict, inserting: bool = False) -> None:
    if not _is_ops(upd):
        raise MongoError("обновление состоит из операторов: { $set: { ... } }. Целиком документ меняет replaceOne")
    for op, fields in upd.items():
        if not isinstance(fields, dict):
            raise MongoError(f"{op} ждёт объект полей")
        for path, arg in fields.items():
            if ".$" in path:                    # позиционный оператор: элемент, найденный фильтром
                arr_name = path.split(".$", 1)[0]
                arr = _get(doc, arr_name)
                conds = {k[len(arr_name) + 1:]: v for k, v in query.items() if k.startswith(arr_name + ".")}
                whole = query.get(arr_name)
                if isinstance(whole, dict) and "$elemMatch" in whole:
                    conds = whole["$elemMatch"]
                idx = next((i for i, x in enumerate(arr if isinstance(arr, list) else [])
                            if (isinstance(x, dict) and conds and match(x, conds))
                            or (not conds and whole is not None and _field_match(whole, [x]))), None)
                if idx is None:
                    raise MongoError("позиционный $ требует условия на этот массив в фильтре")
                path = path.replace(".$", f".{idx}", 1)
            old = _get(doc, path)
            if op == "$setOnInsert":
                if inserting:
                    _set(doc, path, copy.deepcopy(arg))
            elif op == "$set":
                _set(doc, path, copy.deepcopy(arg))
            elif op == "$unset":
                _unset(doc, path)
            elif op in ("$inc", "$mul"):
                base = 0 if old is _MISSING else old
                if _rank(base) != 2 or _rank(arg) != 2:
                    raise MongoError(f"{op} работает только с числами: {path}")
                _set(doc, path, base + arg if op == "$inc" else base * arg)
            elif op in ("$min", "$max"):
                if old is _MISSING or (_cmp(arg, old) < 0) == (op == "$min") and _cmp(arg, old) != 0:
                    _set(doc, path, arg)
            elif op == "$rename":
                if old is not _MISSING:
                    _unset(doc, path)
                    _set(doc, str(arg), old)
            elif op in ("$push", "$addToSet", "$pull", "$pop"):
                arr = [] if old is _MISSING else old
                if not isinstance(arr, list):
                    raise MongoError(f"{op}: поле {path} — не массив")
                arr = list(arr)
                if op == "$pull":
                    arr = [x for x in arr if not (match(x, arg) if isinstance(x, dict) and isinstance(arg, dict)
                                                  else _field_match(arg, [x]))]
                elif op == "$pop":
                    arr = arr[:-1] if arg == 1 else arr[1:]
                else:
                    many = arg["$each"] if isinstance(arg, dict) and "$each" in arg else [arg]
                    for x in many:
                        if op == "$push" or not any(_cmp(x, y) == 0 for y in arr):
                            arr.append(copy.deepcopy(x))
                _set(doc, path, arr)
            else:
                raise MongoError(f"неизвестный оператор обновления {op}")


# ─── выражения агрегации ───────────────────────────────────────────────────────

def _truthy(v) -> bool:
    return not (v is _MISSING or v is None or v is False or v == 0 and not isinstance(v, str))


def expr(e, doc):
    _tick()
    if isinstance(e, str) and e.startswith("$$ROOT"):
        return doc
    if isinstance(e, str) and e.startswith("$"):
        return _get(doc, e[1:])
    if isinstance(e, list):
        return [None if (v := expr(x, doc)) is _MISSING else v for x in e]
    if not isinstance(e, dict):
        return e
    if not _is_ops(e):
        return {k: v for k, x in e.items() if (v := expr(x, doc)) is not _MISSING}
    if len(e) != 1:
        raise MongoError("в выражении должен быть один оператор: " + ", ".join(e))
    op, arg = next(iter(e.items()))
    if op == "$literal":
        return arg
    if op == "$cond":
        parts = [arg["if"], arg["then"], arg["else"]] if isinstance(arg, dict) else arg
        return expr(parts[1] if _truthy(expr(parts[0], doc)) else parts[2], doc)
    if op == "$filter":
        name = arg.get("as", "this")
        src = expr(arg["input"], doc) or []
        def sub(x, item):
            if isinstance(x, str) and x.startswith("$$" + name):
                rest = x[len(name) + 3:]
                return {"$literal": _get(item, rest) if rest else item}
            if isinstance(x, list):
                return [sub(y, item) for y in x]
            if isinstance(x, dict):
                return {k: sub(v, item) for k, v in x.items()}
            return x
        return [it for it in src if _truthy(expr(sub(arg["cond"], it), doc))]
    vals = [expr(x, doc) for x in arg] if isinstance(arg, list) else [expr(arg, doc)]
    if op == "$ifNull":
        return next((v for v in vals if v is not None and v is not _MISSING), None)
    if op in ("$eq", "$ne", "$gt", "$gte", "$lt", "$lte"):
        c = _cmp(vals[0], vals[1])
        return {"$eq": c == 0, "$ne": c != 0, "$gt": c > 0, "$gte": c >= 0, "$lt": c < 0, "$lte": c <= 0}[op]
    if op in ("$and", "$or"):
        return (all if op == "$and" else any)(_truthy(v) for v in vals)
    if op == "$not":
        return not _truthy(vals[0])
    if op == "$in":
        return any(_cmp(vals[0], x) == 0 for x in vals[1])
    if op == "$size":
        if not isinstance(vals[0], list):
            raise MongoError("$size: аргумент — не массив")
        return len(vals[0])
    if op in ("$sum", "$avg", "$min", "$max") and (len(vals) > 1 or isinstance(vals[0], list)):
        return _accumulate(op, vals[0] if isinstance(vals[0], list) else vals)
    if any(v is None or v is _MISSING for v in vals):
        return None
    try:
        if op == "$add":
            return sum(vals)
        if op == "$subtract":
            return vals[0] - vals[1]
        if op == "$multiply":
            out = 1
            for v in vals:
                out *= v
            return out
        if op == "$divide":
            q = vals[0] / vals[1]
            return int(q) if q == int(q) else q
        if op == "$mod":
            return vals[0] % vals[1]
        if op == "$round":
            return round(vals[0], vals[1] if len(vals) > 1 else 0) if len(vals) > 1 and vals[1] else int(round(vals[0]))
        if op == "$concat":
            text = "".join(vals)
            if len(text) > 100_000:
                raise MongoError("строка слишком длинная для тренажёра")
            return text
        if op == "$toUpper":
            return str(vals[0]).upper()
        if op == "$toLower":
            return str(vals[0]).lower()
        if op == "$toString":
            return str(vals[0])
        if op == "$arrayElemAt":
            return vals[0][vals[1]]
    except (TypeError, IndexError, ZeroDivisionError) as exc:
        raise MongoError(f"{op}: {exc}") from exc
    raise MongoError(f"неизвестный оператор выражения {op}")


def _accumulate(op: str, vals: list):
    nums = [v for v in vals if _rank(v) == 2 and v is not _MISSING]
    live = [v for v in vals if v is not None and v is not _MISSING]
    if op == "$sum":
        return sum(nums)
    if op == "$avg":
        if not nums:
            return None
        q = sum(nums) / len(nums)
        return int(q) if q == int(q) else q
    if op in ("$min", "$max"):
        if not live:
            return None
        return (min if op == "$min" else max)(live, key=cmp_to_key(_cmp))
    if op == "$first":
        return vals[0] if vals and vals[0] is not _MISSING else None
    if op == "$last":
        return vals[-1] if vals and vals[-1] is not _MISSING else None
    if op == "$push":
        return [v for v in vals if v is not _MISSING]
    if op == "$addToSet":
        out: list = []
        for v in live:
            if not any(_cmp(v, x) == 0 for x in out):
                out.append(v)
        return sorted(out, key=cmp_to_key(_cmp))     # порядок в Mongo не определён; здесь — стабильный
    raise MongoError(f"неизвестный аккумулятор {op}")


def _sort(docs: list, spec: dict) -> list:
    if not isinstance(spec, dict) or any(d not in (1, -1) for d in spec.values()):
        raise MongoError("сортировка: { поле: 1 } по возрастанию или { поле: -1 } по убыванию")
    def key_cmp(a, b):
        for path, direction in spec.items():
            va, vb = _values(a, path), _values(b, path)
            c = _cmp(va[0] if va else None, vb[0] if vb else None)
            if c:
                return c * direction
        return 0
    return sorted(docs, key=cmp_to_key(key_cmp))


def project(doc: dict, spec: dict, agg: bool = False) -> dict:
    flags = {k: v for k, v in spec.items() if k != "_id"}
    plain = [v for v in flags.values() if isinstance(v, (int, bool))]
    include = any(plain) or (agg and any(not isinstance(v, (int, bool)) for v in flags.values()))
    if include and any(not v for v in plain):
        raise MongoError("в проекции нельзя смешивать 1 и 0 (кроме _id)")
    if not include:
        out = copy.deepcopy(doc)
        for k, v in spec.items():
            if not v:
                _unset(out, k)
        return out
    out: dict = {}
    if spec.get("_id", 1) and "_id" in doc:
        out["_id"] = doc["_id"]
    for k, v in spec.items():
        if k == "_id" and isinstance(v, (int, bool)):
            continue
        if isinstance(v, (int, bool)):
            head, _, rest = k.partition(".")
            if head not in doc:
                continue
            if not rest:
                out[k] = doc[head]
            elif isinstance(doc[head], list):
                out[head] = [project(x, {rest: 1}) for x in doc[head] if isinstance(x, dict)]
            elif isinstance(doc[head], dict):
                out.setdefault(head, {}).update(project(doc[head], {rest: 1}))
        else:
            val = expr(v, doc)
            if val is not _MISSING:
                _set(out, k, val)
    return out


# ─── база ──────────────────────────────────────────────────────────────────────

class Mongo:
    def __init__(self) -> None:
        self.data = seed()
        self.indexes: dict[str, list[dict]] = {}
        self._n = 0

    def _coll(self, name: str) -> list[dict]:
        return self.data.get(name, [])

    def _new_id(self) -> ObjectId:
        self._n += 1
        return ObjectId(f"6740a0c0f1e2d3c4b5a6{self._n:04x}")

    # выполнение
    def execute(self, text: str) -> list:
        """Результаты всех команд скрипта (последний — главный)."""
        stmts = _Parser(text).statements()
        if not stmts:
            raise MongoError("пустой запрос")
        return [self._statement(c, calls) for c, calls in stmts]

    def _statement(self, coll: str, calls: list[tuple[str, list]]):
        if not coll:
            name, args = calls[0]
            if name == "getCollectionNames":
                return sorted(self.data)
            if name == "createCollection":
                self.data.setdefault(str(args[0]), [])
                return {"ok": 1}
            if name == "dropDatabase":
                self.data.clear()
                return {"ok": 1}
            raise MongoError(f"db.{name} в тренажёре нет")
        name, args = calls[0]
        rest = calls[1:]
        method = getattr(self, "m_" + name, None)
        if method is None:
            raise MongoError(f"метода {name} в тренажёре нет")
        if name in ("find", "aggregate"):
            return self._cursor(coll, name, args, rest)
        if name == "explain":
            return self._cursor(coll, rest[0][0], rest[0][1], rest[1:] + [("explain", [])])
        if rest:
            raise MongoError(f"после {name}() нельзя вызвать .{rest[0][0]}()")
        try:
            return method(coll, *args)
        except TypeError as exc:
            if "argument" in str(exc):
                raise MongoError(f"{name}: неверное число аргументов") from exc
            raise

    def _cursor(self, coll: str, name: str, args: list, chain: list[tuple[str, list]]):
        opts: dict = {}
        tail = ""
        for m, a in chain:
            if m in ("sort", "limit", "skip"):
                opts[m] = a[0] if a else None
            elif m in ("toArray", "pretty"):
                pass
            elif m in ("count", "explain"):
                tail = m
            else:
                raise MongoError(f"у курсора нет метода .{m}()")
        if name == "aggregate":
            docs = self.m_aggregate(coll, *args)
        else:
            query = args[0] if args else {}
            if tail == "explain":
                return self._explain(coll, query)
            docs = self.m_find(coll, query)
        if "sort" in opts:
            docs = _sort(docs, opts["sort"])
        docs = docs[int(opts.get("skip") or 0):]
        if opts.get("limit"):
            docs = docs[:int(opts["limit"])]
        if tail == "count":
            return len(docs)
        if name == "find" and len(args) > 1:
            docs = [project(d, args[1]) for d in docs]
        return copy.deepcopy(docs)

    def _explain(self, coll: str, query: dict) -> dict:
        docs = self._coll(coll)
        hit = sum(match(d, query) for d in docs)
        first = next((k for k in query if not k.startswith("$")), "")
        idx = next((i for i in self.indexes.get(coll, []) if next(iter(i["key"])) in query), None)
        if first == "_id" and idx is None:
            idx = {"name": "_id_", "key": {"_id": 1}}
        if idx is None:
            return {"stage": "COLLSCAN", "nReturned": hit, "totalKeysExamined": 0, "totalDocsExamined": len(docs)}
        lead = next(iter(idx["key"]))
        scanned = sum(match(d, {lead: query[lead]}) for d in docs)
        return {"stage": "IXSCAN", "indexName": idx["name"], "nReturned": hit,
                "totalKeysExamined": scanned, "totalDocsExamined": scanned}

    # чтение
    def m_find(self, coll, query=None, _proj=None):
        return [d for d in self._coll(coll) if match(d, query or {})]

    def m_findOne(self, coll, query=None, proj=None):
        doc = next(iter(self.m_find(coll, query)), None)
        return copy.deepcopy(project(doc, proj) if doc and proj else doc)

    def m_countDocuments(self, coll, query=None):
        return len(self.m_find(coll, query))

    def m_estimatedDocumentCount(self, coll):
        return len(self._coll(coll))

    def m_distinct(self, coll, field, query=None):
        out: list = []
        for d in self.m_find(coll, query):
            for v in _values(d, field):
                out.extend(v if isinstance(v, list) else [v])
        return _accumulate("$addToSet", out)

    # запись
    def _unique_check(self, coll: str, doc: dict, skip: dict | None = None) -> None:
        keys = [["_id"]] + [list(i["key"]) for i in self.indexes.get(coll, []) if i.get("unique")]
        for fields in keys:
            for other in self._coll(coll):
                if other is not doc and other is not skip and all(
                        _cmp(_get(other, f), _get(doc, f)) == 0 for f in fields):
                    shown = {f: _plain(_get(doc, f)) for f in fields}
                    raise MongoError(f"E11000 duplicate key error collection: ship.{coll} dup key: {shown}")

    def _insert(self, coll: str, doc: dict):
        if not isinstance(doc, dict):
            raise MongoError("вставляют документ: { поле: значение }")
        doc = copy.deepcopy(doc)
        if "_id" not in doc:
            doc = {"_id": self._new_id(), **doc}
        self._unique_check(coll, doc)
        self.data.setdefault(coll, []).append(doc)
        return doc["_id"]

    def m_insertOne(self, coll, doc):
        return {"acknowledged": True, "insertedId": self._insert(coll, doc)}

    def m_insertMany(self, coll, docs, _opts=None):
        if not isinstance(docs, list):
            raise MongoError("insertMany ждёт массив документов: [ {...}, {...} ]")
        return {"acknowledged": True, "insertedIds": [self._insert(coll, d) for d in docs]}

    def _update(self, coll, query, upd, opts, many):
        hits = self.m_find(coll, query)
        if not many:
            hits = hits[:1]
        changed = 0
        for d in hits:
            new = copy.deepcopy(d)
            apply_update(new, upd, query)
            if new.get("_id") != d.get("_id"):
                raise MongoError("поле _id менять нельзя")
            self._unique_check(coll, new, skip=d)
            if new != d:
                changed += 1
                d.clear()
                d.update(new)
        res = {"acknowledged": True, "matchedCount": len(hits), "modifiedCount": changed, "upsertedCount": 0}
        if not hits and (opts or {}).get("upsert"):
            doc: dict = {}
            for k, v in query.items():
                if not k.startswith("$") and not _is_ops(v):
                    _set(doc, k, v)
            apply_update(doc, upd, query, inserting=True)
            res["upsertedId"], res["upsertedCount"] = self._insert(coll, doc), 1
        elif not hits:
            _check = {}
            if not _is_ops(upd):
                apply_update(_check, upd, query)
        return res

    def m_updateOne(self, coll, query, upd, opts=None):
        return self._update(coll, query, upd, opts, False)

    def m_updateMany(self, coll, query, upd, opts=None):
        return self._update(coll, query, upd, opts, True)

    def m_replaceOne(self, coll, query, doc, _opts=None):
        if any(k.startswith("$") for k in doc):
            raise MongoError("replaceOne принимает документ без операторов")
        hits = self.m_find(coll, query)[:1]
        for d in hits:
            keep = d["_id"]
            d.clear()
            d.update({"_id": keep, **copy.deepcopy(doc)})
        return {"acknowledged": True, "matchedCount": len(hits), "modifiedCount": len(hits)}

    def _delete(self, coll, query, many):
        if query is None:
            raise MongoError("удалению нужен фильтр; всё сразу — deleteMany({})")
        hits = self.m_find(coll, query)
        if not many:
            hits = hits[:1]
        ids = {id(d) for d in hits}
        if coll in self.data:
            self.data[coll] = [d for d in self.data[coll] if id(d) not in ids]
        return {"acknowledged": True, "deletedCount": len(hits)}

    def m_deleteOne(self, coll, query=None):
        return self._delete(coll, query, False)

    def m_deleteMany(self, coll, query=None):
        return self._delete(coll, query, True)

    def m_drop(self, coll):
        return self.data.pop(coll, None) is not None

    # индексы
    def m_createIndex(self, coll, key, opts=None):
        name = "_".join(f"{k}_{v}" for k, v in key.items())
        idx = {"name": name, "key": key, **({"unique": True} if (opts or {}).get("unique") else {})}
        if idx.get("unique"):
            seen: list = []
            for d in self._coll(coll):
                val = [_get(d, f) for f in key]
                if any(all(_cmp(a, b) == 0 for a, b in zip(val, s)) for s in seen):
                    raise MongoError(f"E11000 duplicate key error: уже есть повторы по {list(key)}")
                seen.append(val)
        if not any(i["name"] == name for i in self.indexes.setdefault(coll, [])):
            self.indexes[coll].append(idx)
        return name

    def m_getIndexes(self, coll):
        return [{"name": "_id_", "key": {"_id": 1}}] + copy.deepcopy(self.indexes.get(coll, []))

    def m_dropIndex(self, coll, name):
        self.indexes[coll] = [i for i in self.indexes.get(coll, []) if i["name"] != name and i["key"] != name]
        return {"ok": 1}

    def m_explain(self, coll):
        raise MongoError("explain пишут в конце: db.crew.find({...}).explain()")

    # агрегация
    def m_aggregate(self, coll, pipeline=None, _opts=None):
        if not isinstance(pipeline, list):
            raise MongoError("aggregate ждёт массив стадий: [ { $match: ... }, ... ]")
        docs = copy.deepcopy(self._coll(coll))
        for stage in pipeline:
            if not isinstance(stage, dict) or len(stage) != 1:
                raise MongoError("стадия — объект с одним оператором: { $match: { ... } }")
            op, arg = next(iter(stage.items()))
            docs = self._stage(op, arg, docs)
            if len(docs) > MAX_DOCS:
                raise MongoError("слишком много документов в конвейере")
        return docs

    def _stage(self, op, arg, docs):
        if op == "$match":
            return [d for d in docs if match(d, arg)]
        if op == "$project":
            return [project(d, arg, agg=True) for d in docs]
        if op in ("$addFields", "$set"):
            for d in docs:
                vals = {k: expr(v, d) for k, v in arg.items()}
                for k, v in vals.items():
                    if v is not _MISSING:
                        _set(d, k, v)
            return docs
        if op == "$unset":
            for d in docs:
                for k in arg if isinstance(arg, list) else [arg]:
                    _unset(d, k)
            return docs
        if op == "$sort":
            return _sort(docs, arg)
        if op == "$limit":
            return docs[:arg]
        if op == "$skip":
            return docs[arg:]
        if op == "$count":
            return [{str(arg): len(docs)}] if docs else []
        if op == "$sortByCount":
            return self._stage("$sort", {"count": -1}, self._stage("$group", {"_id": arg, "count": {"$sum": 1}}, docs))
        if op == "$unwind":
            path = (arg["path"] if isinstance(arg, dict) else arg).lstrip("$")
            keep = isinstance(arg, dict) and arg.get("preserveNullAndEmptyArrays")
            out = []
            for d in docs:
                val = _get(d, path)
                if isinstance(val, list) and val:
                    for x in val:
                        new = copy.deepcopy(d)
                        _set(new, path, x)
                        out.append(new)
                elif keep or (val is not _MISSING and val is not None and not isinstance(val, list)):
                    if val == []:
                        _unset(d, path)
                    out.append(d)
                if len(out) > MAX_DOCS:
                    raise MongoError("слишком много документов в конвейере")
            return out
        if op == "$lookup":
            other = self._coll(arg["from"])
            for d in docs:
                val = _get(d, arg["localField"])
                val = None if val is _MISSING else val
                conds = val if isinstance(val, list) else [val]
                d[arg["as"]] = [copy.deepcopy(o) for o in other
                                if any(_field_match({"$eq": c}, _values(o, arg["foreignField"])) for c in conds)]
            return docs
        if op == "$group":
            if "_id" not in arg:
                raise MongoError("$group требует поле _id — по чему группируем")
            groups: list[tuple[object, list]] = []
            for d in docs:
                key = expr(arg["_id"], d)
                key = None if key is _MISSING else key
                for k, items in groups:
                    if _cmp(k, key) == 0:
                        items.append(d)
                        break
                else:
                    groups.append((key, [d]))
            out = []
            for key, items in groups:
                row = {"_id": key}
                for field, acc in arg.items():
                    if field == "_id":
                        continue
                    if not _is_ops(acc) or len(acc) != 1:
                        raise MongoError(f"поле {field}: нужен аккумулятор, например {{ $sum: 1 }}")
                    a_op, a_arg = next(iter(acc.items()))
                    row[field] = len(items) if a_op == "$count" else _accumulate(a_op, [expr(a_arg, d) for d in items])
                out.append(row)
            return out
        raise MongoError(f"неизвестная стадия {op}")


# ─── вывод и проверка ──────────────────────────────────────────────────────────

def _plain(v):
    if v is _MISSING:
        return None
    if isinstance(v, dict):
        return {k: _plain(x) for k, x in v.items()}
    if isinstance(v, list):
        return [_plain(x) for x in v]
    return v


def show(v, indent: int = 0) -> str:
    """Вывод в стиле mongosh: ключи без кавычек, ObjectId('…')."""
    _tick()
    if v is None or v is _MISSING:
        return "null"
    if isinstance(v, bool):
        return "true" if v else "false"
    if isinstance(v, ObjectId):
        return f"ObjectId('{v}')"
    if isinstance(v, Date):
        return f"ISODate('{v}')"
    if isinstance(v, Regex):
        return v.src
    if isinstance(v, float):
        return repr(int(v)) if v == int(v) else repr(round(v, 6))
    if isinstance(v, (str, int)):
        return json.dumps(v, ensure_ascii=False)
    pad = "  " * (indent + 1)
    if isinstance(v, list):
        flat = "[ " + ", ".join(show(x, indent + 1) for x in v) + " ]" if v else "[]"
        if len(flat) <= 76 and "\n" not in flat and not any(isinstance(x, dict) for x in v):
            return flat
        return "[\n" + ",\n".join(pad + show(x, indent + 1) for x in v) + "\n" + "  " * indent + "]"
    body = [(k if re.fullmatch(r"[A-Za-z_$][\w$]*", k) else json.dumps(k)) + ": " + show(x, indent + 1)
            for k, x in v.items()]
    flat = "{ " + ", ".join(body) + " }" if body else "{}"
    if len(flat) <= 90 and "\n" not in flat:
        return flat
    return "{\n" + ",\n".join(pad + b for b in body) + "\n" + "  " * indent + "}"


def _same(a, b) -> bool:
    _tick()
    if isinstance(a, float) or isinstance(b, float):
        return _rank(a) == _rank(b) == 2 and abs(a - b) < 1e-6
    if isinstance(a, dict) and isinstance(b, dict):
        return a.keys() == b.keys() and all(_same(a[k], b[k]) for k in a)
    if isinstance(a, list) and isinstance(b, list):
        return len(a) == len(b) and all(_same(x, y) for x, y in zip(a, b))
    return _cmp(a, b) == 0


def _same_docs(a, b, ordered: bool) -> bool:
    if ordered or not (isinstance(a, list) and isinstance(b, list)):
        return _same(a, b)
    left = list(b)
    for x in a:
        i = next((i for i, y in enumerate(left) if _same(x, y)), None)
        if i is None:
            return False
        left.pop(i)
    return not left


def run(code: str, task: dict | None = None) -> dict:
    db = Mongo()
    _budget.n = 0
    res = {"output": "", "error": "", "ok": False, "message": "", "image": ""}
    try:
        results = db.execute(code)
        res["output"] = "\n".join(show(r) for r in results)[:20000]
    except MongoError as exc:
        res["error"] = f"MongoServerError: {exc}"
        return res
    except (RecursionError, TypeError, KeyError, AttributeError, ValueError, IndexError) as exc:
        res["error"] = f"Не удалось выполнить запрос: проверь вид аргументов ({type(exc).__name__}: {exc})"
        return res
    if task is None:
        return res
    _budget.n = 0
    ref = Mongo()
    want = ref.execute(task["solution"])
    if task.get("check"):
        a, b = db.execute(task["check"])[-1], ref.execute(task["check"])[-1]
        if not _same_docs(a, b, False):
            res["message"] = "База не в том состоянии. Должно быть:\n" + show(b)[:1500]
            return res
    else:
        ordered = "sort" in task["solution"]
        if not _same_docs(results[-1], want[-1], ordered):
            a, b = results[-1], want[-1]
            if isinstance(a, list) and isinstance(b, list) and len(a) != len(b):
                res["message"] = f"Документов {len(a)}, а ожидается {len(b)}."
            elif ordered and _same_docs(a, b, False):
                res["message"] = "Документы верные, но порядок не тот: проверь sort."
            else:
                res["message"] = "Результат отличается. Должно быть:\n" + show(b)[:1500]
            return res
    res["ok"] = True
    return res
