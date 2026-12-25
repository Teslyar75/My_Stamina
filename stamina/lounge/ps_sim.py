"""Учебный PowerShell: по конвейеру идут объекты со свойствами, а не текст.

Разбирает выражения, блоки ``{ $_.CPU -gt 1 }``, переменные, ``if``/``foreach``, фильтры,
сортировку, группировку, JSON и CSV. Процессы, службы и файлы — состояние экземпляра;
настоящая система не затрагивается.
"""
from __future__ import annotations

import fnmatch
import json
import re

from .safe_regex import MAX_LINE, RegexError, compile_safe
from .terminal_sim import FILE_CONTENTS, FakeTerminalSimulator

MAX_STEPS = 20_000
MAX_SIZE = 50_000                # символов в строке, элементов в списке
UNITS = {"kb": 1024, "mb": 1024 ** 2, "gb": 1024 ** 3}
ALIASES = {
    "ls": "get-childitem", "dir": "get-childitem", "gci": "get-childitem", "cat": "get-content", "gc": "get-content",
    "type": "get-content", "cd": "set-location", "sl": "set-location", "pwd": "get-location", "gl": "get-location",
    "ps": "get-process", "gps": "get-process", "kill": "stop-process", "spps": "stop-process", "gsv": "get-service",
    "where": "where-object", "?": "where-object", "select": "select-object", "sort": "sort-object",
    "measure": "measure-object", "group": "group-object", "foreach": "foreach-object", "%": "foreach-object",
    "ft": "format-table", "fl": "format-list", "echo": "write-output", "write": "write-output", "rm": "remove-item",
    "del": "remove-item", "ri": "remove-item", "cp": "copy-item", "copy": "copy-item", "mv": "move-item",
    "move": "move-item", "ren": "rename-item", "ni": "new-item", "mkdir": "new-item", "md": "new-item",
    "sls": "select-string", "gm": "get-member", "gcm": "get-command", "man": "get-help", "help": "get-help",
    "tnc": "test-netconnection", "cls": "clear-host", "clear": "clear-host", "h": "get-history",
    "history": "get-history", "sasv": "start-service", "spsv": "stop-service", "gal": "get-alias",
}


class PsError(Exception):
    pass


class Obj(dict):
    """Объект: свойства + имя типа. Поиск свойства — без учёта регистра."""

    def __init__(self, typ: str, props) -> None:
        super().__init__(props)
        self.typ = typ

    def prop(self, name: str):
        low = name.lower()
        for k, v in self.items():
            if k.lower() == low:
                return v
        if self.typ == "Process":
            alt = {"name": "ProcessName", "processname": "Name", "workingset": "WS"}.get(low)
            return self.get(alt) if alt else None
        return None


class Block(str):
    """Текст блока { … }."""


_TOK = re.compile(r"""
    (?P<ws>[ \t]+|\#[^\n]*)
  | (?P<nl>[\n;])
  | (?P<num>\d+(?:\.\d+)?(?:[kmgKMG][bB])?(?![\w*\\:-]|\.(?!\.)))
  | (?P<sq>'(?:''|[^'])*')
  | (?P<dq>"(?:`.|""|[^"`])*")
  | (?P<var>\$(?:env:\w+|\{\w+\}|\w+|\?|_))
  | (?P<range>\.\.)
  | (?P<punct>&&|\|\||>>|2>|[|(){},=>]|@\{|@\(|\$\(|\+=)
  | (?P<oper>-(?:i|c)?(?:eq|ne|gt|ge|lt|le|like|notlike|match|notmatch|contains|notcontains|in|notin|and|or|not|replace|split|join)(?![\w-]))
  | (?P<param>-[A-Za-z]\w*:?)
  | (?P<word>[^\s|(){},;=>'"$]+)
""", re.X | re.I)


def lex(text: str) -> list[tuple]:
    out, i = [], 0
    while i < len(text):
        m = _TOK.match(text, i)
        if not m:
            raise PsError(f"Не закрыта кавычка или лишний символ возле: {text[i:i + 15]}")
        kind, val = m.lastgroup, m[0]
        glued = i > 0 and not text[i - 1].isspace()
        i = m.end()
        if kind == "ws":
            continue
        out.append((kind, val, glued, m.start(), m.end()))
    return out


class _Parser:
    """Разбор и немедленное вычисление. ``env`` — симулятор с переменными."""

    def __init__(self, sim: "PowerShellSimulator", text: str) -> None:
        self.sim, self.text = sim, text
        self.t = lex(text)
        self.i = 0
        self.single = False          # внутри f(a, b) запятая разделяет аргументы, а не строит список

    def peek(self, k=0):
        return self.t[self.i + k] if self.i + k < len(self.t) else ("end", "", False, len(self.text), len(self.text))

    def at(self, *vals) -> bool:
        tok = self.peek()
        return tok[0] in ("punct", "nl", "range") and tok[1] in vals

    def take(self, val: str) -> bool:
        if self.at(val):
            self.i += 1
            return True
        return False

    def need(self, val: str) -> None:
        if not self.take(val):
            raise PsError(f"Ожидалось «{val}», а встретилось «{self.peek()[1] or 'конец строки'}»")

    def block(self) -> Block:
        """Сырой текст { … } — выполнится позже, может быть, много раз."""
        while self.take("\n"):
            pass
        start = self.peek()
        if start[1] not in ("{", "@{"):
            raise PsError(f"Нужен блок в фигурных скобках, а встретилось «{start[1]}»")
        depth = 0
        while True:
            tok = self.peek()
            if tok[0] == "end":
                raise PsError("Не закрыта фигурная скобка }")
            self.i += 1
            depth += (tok[1] in ("{", "@{")) - (tok[1] == "}" and tok[0] == "punct")
            if not depth:
                return Block(self.text[start[4]:tok[3]].strip())

    # -- программа
    def program(self) -> list:
        out: list = []
        while self.peek()[0] != "end":
            if self.take("\n") or self.take(";"):
                continue
            out.extend(self.statement())
            if self.peek()[0] != "end" and not self.at("\n", ";"):
                if self.at("&&"):
                    self.i += 1
                    continue
                raise PsError(f"Неожиданное «{self.peek()[1]}»")
        return out

    def statement(self) -> list:
        self.sim.step()
        kind, val, *_ = self.peek()
        low = val.lower()
        if kind == "word" and low == "if":
            self.i += 1
            return self._if()
        if kind == "word" and low == "foreach" and self.peek(1)[1] == "(":
            self.i += 2
            var = self.peek()[1]
            self.i += 1
            if self.peek()[1].lower() != "in":
                raise PsError("Вид цикла: foreach ($x in $список) { ... }")
            self.i += 1
            items = _list(self._value())
            self.need(")")
            body, out = self.block(), []
            for x in items:
                self.sim.vars[var[1:].lower()] = x
                out += self.sim.run_text(body)
            return out
        if kind == "var" and self.peek(1)[1] in ("=", "+="):
            op = self.peek(1)[1]
            self.i += 2
            val2 = self._value()
            self.sim.assign(val, val2, op == "+=")
            return []
        return self.pipeline()

    def _value(self):
        res = self.pipeline()
        return res[0] if len(res) == 1 else (res or None)

    def _if(self) -> list:
        done, out = False, []
        while True:
            self.need("(")
            cond = truthy(self._value())
            self.need(")")
            body = self.block()
            if cond and not done:
                done, out = True, self.sim.run_text(body)
            k = 0
            while self.peek(k)[1] == "\n":
                k += 1
            word = self.peek(k)[1].lower()
            if word == "elseif":
                self.i += k + 1
                continue
            if word == "else":
                self.i += k + 1
                body = self.block()
                if not done:
                    out = self.sim.run_text(body)
            return out

    def pipeline(self) -> list:
        kind, val, *_ = self.peek()
        if kind == "word" and not val.startswith(("[", "!", "-")) or kind == "oper" and val.lower() != "-not":
            data = self.command(None)
        else:
            data = _list(self.expr())
        while self.take("|"):
            while self.take("\n"):
                pass
            data = self.command(data)
        while self.at(">", ">>", "2>"):
            op = self.peek()[1]
            self.i += 1
            path = str(self.argument())
            if op != "2>":
                self.sim.write(path, self.sim.show(data), op == ">>")
                data = []
        return data

    def command(self, data: list | None) -> list:
        kind, val, *_ = self.peek()
        if kind != "word" or not re.fullmatch(r"[A-Za-z?%][\w.-]*", val):
            raise PsError(f"Здесь нужна команда, а встретилось «{val or 'конец строки'}»")
        self.i += 1
        params: dict[str, object] = {}
        pos: list = []
        name, shown = val.lower(), val
        full = ALIASES.get(name, name)
        if full == "where-object" and self.peek()[1] != "{":      # Where-Object CPU -gt 5
            prop = str(self.argument())
            tok = self.peek()
            if tok[0] != "oper":
                raise PsError("Вид фильтра: Where-Object Свойство -eq Значение или Where-Object { $_.Свойство -eq … }")
            self.i += 1
            want = self.arg_list()
            return [x for x in _list(data) if compare(tok[1], get_prop(x, prop), want)]
        while True:
            kind, val, *_ = self.peek()
            if kind == "end" or self.at("|", "\n", ";", ")", "}", ">", ">>", "2>", "&&"):
                break
            if kind in ("param", "oper"):
                self.i += 1
                key = val.strip("-:").lower()
                nk = self.peek()
                switch = key in SWITCHES or nk[0] in ("param", "end", "oper") or nk[1] in ("|", "\n", ";", ")", "}", ">", "&&")
                params[key] = True if switch and not val.endswith(":") else self.arg_list()
            else:
                pos.append(self.arg_list())
        return self.sim.command(full, params, pos, data, shown)

    def arg_list(self):
        items = [self.argument()]
        while self.take(","):
            items.append(self.argument())
        return items if len(items) > 1 else items[0]

    def argument(self):
        """Аргумент команды: слово без кавычек — строка."""
        kind, val, *_ = self.peek()
        if kind == "punct" and val == "{":
            return self.block()
        if kind == "word":
            self.i += 1
            while self.peek()[2] and self.peek()[0] in ("word", "num", "param", "range", "var"):
                nxt = self.peek()
                val += str(self.sim.var(nxt[1])) if nxt[0] == "var" else nxt[1]
                self.i += 1
            return val
        return self.postfix()

    # -- выражения
    def expr(self):
        left = self.logic()
        return left

    def _oper(self, *names) -> str:
        tok = self.peek()
        if tok[0] == "oper":
            op = tok[1][1:].lower()
            op = op[1:] if op[0] in "ic" and op[1:] in COMPARE else op
            if op in names:
                self.i += 1
                return op
        return ""

    def logic(self):
        left = self.comparison()
        while op := self._oper("and", "or"):
            right = self.comparison()
            left = truthy(left) and truthy(right) if op == "and" else truthy(left) or truthy(right)
        return left

    def comparison(self):
        left = self.additive()
        while op := self._oper(*COMPARE, "replace", "split", "join"):
            right = self.additive()
            if op == "replace":
                a = _list(right)
                text = text_of(left)
                left = sized(compile_safe(text_of(a[0]), re.I).sub(
                    text_of(a[1]) if len(a) > 1 else "", text[:MAX_LINE]) + text[MAX_LINE:])
            elif op == "split":
                left = compile_safe(text_of(right)).split(text_of(left)[:MAX_SIZE])
            elif op == "join":
                left = sized(text_of(right).join(text_of(x) for x in _list(left)))
            elif isinstance(left, list) and op not in ("contains", "notcontains", "in", "notin"):
                left = [x for x in left if compare(op, x, right)]
            else:
                left = compare(op, left, right)
        return left

    def _sign(self, *signs) -> str:
        tok = self.peek()
        if tok[0] == "word" and tok[1] in signs:
            self.i += 1
            return tok[1]
        return ""

    def additive(self):
        left = self.multi()
        while op := self._sign("+", "-"):
            right = self.multi()
            if op == "+" and (isinstance(left, str) or isinstance(left, list)):
                left = sized(left + (_list(right) if isinstance(left, list) else text_of(right)))
            else:
                left = number(left) + number(right) if op == "+" else number(left) - number(right)
        return left

    def multi(self):
        left = self.ranged()
        while op := self._sign("*", "/", "%"):
            right = number(self.ranged())
            if op != "*" and right == 0:
                raise PsError("Attempted to divide by zero.")
            left = number(left)
            left = left * right if op == "*" else left % right if op == "%" else left / right
            left = int(left) if isinstance(left, float) and left == int(left) else left
        return left

    def ranged(self):
        left = self.unary()
        if self.take(".."):
            right = int(number(self.unary()))
            left = int(number(left))
            if abs(right - left) > 5000:
                raise PsError("Слишком длинный диапазон для тренажёра")
            return list(range(left, right + 1)) if left <= right else list(range(left, right - 1, -1))
        return left

    def unary(self):
        if self._oper("not") or self._sign("!"):
            return not truthy(self.unary())
        if self._sign("-"):
            return -number(self.unary())
        first = self.postfix()
        if self.at(",") and not self.single:
            items = [first]
            while self.take(","):
                items.append(self.postfix())
            return items
        return first

    def postfix(self):
        kind, val, _g, start, _e = self.peek()
        if kind == "num":
            self.i += 1
            m = re.fullmatch(r"([\d.]+)([kmg]b)?", val, re.I)
            base = float(m[1]) if "." in m[1] else int(m[1])
            return base * UNITS[m[2].lower()] if m[2] else base
        if kind == "sq":
            self.i += 1
            left = val[1:-1].replace("''", "'")
        elif kind == "dq":
            self.i += 1
            left = self.sim.interpolate(val[1:-1])
        elif kind == "var":
            self.i += 1
            left = self.sim.var(val)
        elif self.take("(") or self.take("$("):
            old, self.single = self.single, False
            res = self.pipeline()
            self.single = old
            self.need(")")
            left = res[0] if len(res) == 1 else res
        elif self.take("@("):
            left = []
            while not self.take(")"):
                left += self.statement()
                self.take(";") or self.take("\n") or self.take(",")
        elif self.at("@{"):
            left = self.hashtable()
        elif kind == "word" and val.startswith("[") and "]" in val:
            self.i += 1                          # приведение типа: [int]"5", [math]::Round(x, 1)
            typ, _, rest = val[1:].partition("]")
            if rest.startswith("::"):
                return self._static(typ.lower(), rest[2:])
            v = self.postfix()
            low = typ.lower()
            return int(number(v)) if low in ("int", "long") else float(number(v)) if low in ("double", "decimal") \
                else text_of(v) if low == "string" else v
        elif kind == "word":
            self.i += 1
            raise PsError(f"The term '{val}' is not recognized as a name of a cmdlet, function, script file, or executable program.")
        else:
            raise PsError(f"Ожидалось значение, а встретилось «{val or 'конец строки'}»")
        while True:
            tok = self.peek()
            if tok[0] == "word" and tok[2] and re.match(r"(\.\w+|\[)", tok[1]):
                self.i += 1
                left = self._members(left, tok[1])
            else:
                return left

    def _args(self) -> list:
        """Аргументы метода после открывающей скобки."""
        old, self.single, out = self.single, True, []
        while not self.at(")"):
            out.append(self.logic())
            if not self.take(","):
                break
        self.single = old
        self.need(")")
        return out

    def _static(self, typ: str, name: str):
        self.need("(")
        args = self._args()
        if typ == "math":
            fn = {"round": lambda x, n=0: round(x, int(n)) if n else int(round(x)), "floor": lambda x: int(x // 1),
                  "max": max, "min": min, "abs": abs, "sqrt": lambda x: x ** 0.5}.get(name.lower())
            if fn:
                return fn(*[number(a) for a in args])
        raise PsError(f"[{typ}]::{name} в тренажёре нет")

    def _members(self, left, chain: str):
        for m in re.finditer(r"\.(\w+)|\[(-?\d+)?\]?", chain):
            if m[1]:
                if self.at("(") and self.peek()[2] and m.end() == len(chain):
                    self.i += 1
                    left = method(left, m[1], self._args())
                else:
                    left = get_prop(left, m[1])
            elif m[2] is not None:
                seq = left if isinstance(left, (list, str)) else [left]
                k = int(m[2])
                left = seq[k] if -len(seq) <= k < len(seq) else None
            else:                                 # [$i] или ["ключ"]
                key = self.expr()
                if self.peek()[1].startswith("]"):
                    rest = self.peek()[1][1:]
                    self.i += 1
                    if isinstance(left, Obj):
                        left = left.prop(text_of(key))
                    else:
                        seq = left if isinstance(left, (list, str)) else [left]
                        k = int(number(key))
                        left = seq[k] if -len(seq) <= k < len(seq) else None
                    if rest:
                        left = self._members(left, rest)
        return left

    def hashtable(self) -> Obj:
        self.i += 1
        out = Obj("Hashtable", {})
        while not self.take("}"):
            if self.take(";") or self.take("\n"):
                continue
            kind, key, *_ = self.peek()
            if kind not in ("word", "sq", "dq"):
                raise PsError("Вид таблицы: @{ Имя = значение; Имя2 = значение2 }")
            self.i += 1
            self.need("=")
            out[key.strip("'\"")] = self.block() if self.at("{") else self.logic()
        return out


SWITCHES = {"descending", "recurse", "force", "unique", "sum", "average", "maximum", "minimum", "listavailable",
            "notypeinformation", "whatif", "confirm", "full", "examples", "autosize", "raw", "line", "word",
            "character", "directory", "file", "append", "passthru", "hidden", "casesensitive", "quiet", "wrap",
            "nonewline", "simplematch", "notmatch"}
COMPARE = ("eq", "ne", "gt", "ge", "lt", "le", "like", "notlike", "match", "notmatch", "contains", "notcontains",
           "in", "notin")


def sized(v):
    """Значение разумного размера: удвоение строки в цикле иначе съест всю память."""
    if len(v) > MAX_SIZE:
        raise PsError("Значение слишком большое для тренажёра")
    return v


def _list(v) -> list:
    if v is None:
        return []
    return v if isinstance(v, list) else [v]


def truthy(v) -> bool:
    if isinstance(v, list):
        return bool(v) and (len(v) > 1 or truthy(v[0]))
    return bool(v)


def number(v) -> float | int:
    if isinstance(v, bool):
        return int(v)
    if isinstance(v, (int, float)):
        return v
    if v is None or v == "":
        return 0
    try:
        return float(v) if "." in str(v) else int(str(v))
    except ValueError:
        raise PsError(f"Cannot convert value \"{text_of(v)}\" to type \"System.Int32\".") from None


def text_of(v) -> str:
    if v is None:
        return ""
    if isinstance(v, bool):
        return "True" if v else "False"
    if isinstance(v, float):
        return f"{round(v, 4):g}" if abs(v) < 1e6 else f"{v:.2f}"
    if isinstance(v, list):
        return " ".join(text_of(x) for x in v)
    if isinstance(v, Obj):
        return str(v.prop("Name") or "") if v.typ in ("File", "Directory") else \
            "@{" + "; ".join(f"{k}={text_of(x)}" for k, x in v.items()) + "}"
    return str(v)


def compare(op: str, a, b) -> bool:
    op = op.lstrip("-").lower()
    if op[0] in "ic" and op[1:] in COMPARE:
        op = op[1:]
    if op in ("in", "notin"):
        return any(compare("eq", a, x) for x in _list(b)) != (op == "notin")
    if op in ("contains", "notcontains"):
        return any(compare("eq", x, b) for x in _list(a)) != (op == "notcontains")
    if op in ("like", "notlike"):
        return fnmatch.fnmatchcase(text_of(a).lower(), text_of(b).lower()) != (op == "notlike")
    if op in ("match", "notmatch"):
        return bool(compile_safe(text_of(b), re.I).search(text_of(a)[:MAX_LINE])) != (op == "notmatch")
    if isinstance(a, (int, float)) and not isinstance(a, bool):
        try:
            b = number(b)
        except PsError:
            return op == "ne"
    elif isinstance(a, bool) or isinstance(b, bool):
        a, b = truthy(a), truthy(b)
    elif a is None or b is None:
        return (a is b) if op == "eq" else (a is not b) if op == "ne" else False
    else:
        a, b = text_of(a).lower(), text_of(b).lower()
    return {"eq": a == b, "ne": a != b, "gt": a > b, "ge": a >= b, "lt": a < b, "le": a <= b}[op]


def get_prop(v, name: str):
    low = name.lower()
    if isinstance(v, Obj):
        hit = v.prop(name)
        return 1 if hit is None and low == "count" and v.typ != "Hashtable" else len(v) if hit is None and low == "count" else hit
    if isinstance(v, list):
        if low in ("count", "length"):
            return len(v)
        got = [p for x in v if (p := get_prop(x, name)) is not None]
        return got[0] if len(got) == 1 else got or None
    if isinstance(v, str) and low == "length":
        return len(v)
    return 1 if low == "count" and v is not None else 0 if low == "count" else None


def method(v, name: str, args: list):
    low, s = name.lower(), text_of(v)
    a = [text_of(x) for x in args]
    table = {
        "toupper": lambda: s.upper(), "tolower": lambda: s.lower(), "trim": lambda: s.strip(),
        "split": lambda: re.split("[" + re.escape(a[0]) + "]", s) if a else s.split(),
        "replace": lambda: sized(s.replace(a[0], a[1])), "contains": lambda: a[0] in s,
        "startswith": lambda: s.startswith(a[0]), "endswith": lambda: s.endswith(a[0]),
        "substring": lambda: s[int(a[0]):int(a[0]) + int(a[1])] if len(a) > 1 else s[int(a[0]):],
        "indexof": lambda: s.find(a[0]), "tostring": lambda: s,
    }
    if low not in table:
        raise PsError(f"Method invocation failed because [{type(v).__name__}] does not contain a method named '{name}'.")
    try:
        return table[low]()
    except (IndexError, ValueError) as exc:
        raise PsError(f"Метод {name}: неверные аргументы") from exc


CREW_CSV = "Name,Role,Salary\nAda,captain,9500\nBoris,engineer,6200\nChen,pilot,7100\nHana,captain,8600\n"
VERBS = {
    "Get-ChildItem": "Список файлов и папок", "Get-Content": "Содержимое файла", "Get-Process": "Процессы",
    "Get-Service": "Службы", "Get-Command": "Какие есть команды", "Get-Help": "Справка по команде",
    "Get-Member": "Свойства и методы объекта", "Get-Location": "Текущая папка", "Get-Date": "Дата и время",
    "Get-Alias": "Псевдонимы", "Get-Variable": "Переменные", "Get-History": "История команд", "Get-Module": "Модули",
    "Get-NetTCPConnection": "Сетевые соединения", "Set-Location": "Перейти в папку", "Set-Content": "Записать файл",
    "Add-Content": "Дописать в файл", "New-Item": "Создать файл или папку", "Remove-Item": "Удалить",
    "Copy-Item": "Копировать", "Move-Item": "Переместить", "Rename-Item": "Переименовать", "Test-Path": "Есть ли путь",
    "Stop-Process": "Завершить процесс", "Start-Service": "Запустить службу", "Stop-Service": "Остановить службу",
    "Restart-Service": "Перезапустить службу", "Set-Service": "Настроить службу", "Where-Object": "Отобрать объекты",
    "Select-Object": "Выбрать свойства или первые N", "Sort-Object": "Отсортировать", "Group-Object": "Сгруппировать",
    "Measure-Object": "Посчитать", "ForEach-Object": "Выполнить для каждого", "Select-String": "Найти текст",
    "ConvertTo-Json": "В JSON", "ConvertFrom-Json": "Из JSON", "Export-Csv": "В файл CSV", "Import-Csv": "Из файла CSV",
    "Out-File": "Вывод в файл", "Write-Output": "Вывести", "Test-NetConnection": "Проверить порт",
    "Resolve-DnsName": "Имя в адрес", "Format-Table": "Показать таблицей", "Format-List": "Показать списком",
}


class PowerShellSimulator(FakeTerminalSimulator):
    """Объектный конвейер поверх старых ответов: незнакомое уходит в базовый класс."""

    def __init__(self) -> None:
        super().__init__()
        self.cwd = "C:\\ship"
        self.vars: dict = {"pilot": "orion", "mission": "patrol", "pid": 1234, "true": True, "false": False,
                           "null": None, "home": "C:\\Users\\orion", "pwd": "C:\\ship"}
        self.env = {"USERNAME": "orion", "COMPUTERNAME": "SHIP", "SHIP_MODE": "patrol", "LOG_LEVEL": "info",
                    "TEMP": "C:\\Temp"}
        self.procs = [Obj("Process", {"Id": i, "ProcessName": n, "CPU": c, "WS": w * 1024 ** 2}) for i, n, c, w in (
            (1234, "pwsh", 0.03, 95), (5678, "svchost", 0.11, 42), (2048, "docker", 0.42, 310), (3100, "orion", 8.1, 128),
            (3777, "runaway", 97.5, 840), (4200, "chrome", 12.4, 620), (4201, "chrome", 3.2, 410))]
        self.services = [Obj("Service", {"Status": s, "Name": n, "DisplayName": d, "StartType": t}) for n, s, d, t in (
            ("docker", "Running", "Docker Engine", "Automatic"), ("Spooler", "Running", "Print Spooler", "Automatic"),
            ("sshd", "Stopped", "OpenSSH SSH Server", "Manual"), ("ship-radio", "Stopped", "Ship Radio", "Automatic"),
            ("orion", "Running", "Orion Core", "Automatic"))]
        log = "\n".join(FILE_CONTENTS["/var/log/app.log"]) + "\n"
        self.files: dict[str, str | None] = {
            "C:": None, "C:\\ship": None, "C:\\ship\\logs": None, "C:\\Temp": None, "C:\\Users": None,
            "C:\\Users\\orion": None, "C:\\ship\\app.log": log, "C:\\ship\\notes.md": "# Заметки\nTODO: карта\n",
            "C:\\ship\\docker-compose.yml": "services:\n  orion:\n    image: ship/orion\n",
            "C:\\ship\\crew.csv": CREW_CSV,
            "C:\\ship\\config.json": '{"name": "Orion", "port": 8080, "modules": ["lab", "radar"]}\n',
            "C:\\ship\\tmp": None, "C:\\ship\\tmp\\old.txt": "старое\n",
            "C:\\ship\\logs\\radio.log": "ok\nERROR timeout\nok\n", "C:\\ship\\logs\\base.log": "ERROR disk\nERROR disk\n",
        }
        self._steps = 0
        self._errors: list[str] = []

    # ═══ вход ═══
    def execute(self, cmd: str) -> tuple[str, int]:
        line = cmd.strip()
        self.calls.append(line)
        self._steps, self._errors = 0, []
        code = 0
        try:
            out = self.show(self.run_text(line))
        except (PsError, RegexError) as exc:
            out, code = f"{exc}\n", 1
        except RecursionError:
            out, code = "Слишком глубокая вложенность\n", 1
        if self._errors:
            out, code = out + "".join(e + "\n" for e in self._errors), 1
        self.last_output = out
        return out[:20000], code

    def step(self) -> None:
        self._steps += 1
        if self._steps > MAX_STEPS:
            raise PsError("Слишком много шагов — похоже на бесконечный цикл")

    def run_text(self, text: str) -> list:
        return _Parser(self, text).program()

    def assign(self, var: str, value, add: bool) -> None:
        name = var[1:].strip("{}")
        if add:
            old = self.var(var)
            value = old + _list(value) if isinstance(old, list) else (old + text_of(value) if isinstance(old, str)
                                                                     else number(old) + number(value))
        if isinstance(value, (str, list)):
            sized(value)
        if name.lower().startswith("env:"):
            self.env[name[4:].upper()] = text_of(value)
        else:
            self.vars[name.lower()] = value

    def var(self, token: str):
        name = token[1:].strip("{}").lower()
        if name.startswith("env:"):
            return self.env.get(name[4:].upper())
        if name == "psversiontable":
            return Obj("Hashtable", {"PSVersion": "7.4.1", "PSEdition": "Core", "OS": "Windows 11"})
        return self.cwd if name == "pwd" else self.vars.get(name)

    def interpolate(self, s: str) -> str:
        out, i = "", 0
        while i < len(s):
            if s[i] == "`" and i + 1 < len(s):
                out += {"n": "\n", "t": "\t"}.get(s[i + 1], s[i + 1])
                i += 2
            elif s.startswith("$(", i):
                depth, j = 1, i + 2
                while j < len(s) and depth:
                    depth += (s[j] == "(") - (s[j] == ")")
                    j += 1
                out += text_of(self.run_text(s[i + 2:j - 1]))
                i = j
            elif m := re.compile(r"\$(?:env:\w+|\{\w+\}|\w+)", re.I).match(s, i):
                out += text_of(self.var(m[0]))
                i = m.end()
            else:
                out += s[i]
                i += 1
            sized(out)
        return out.replace('""', '"')

    def call_block(self, block: Block, item):
        old = self.vars.get("_")
        self.vars["_"] = item
        try:
            return self.run_text(block)
        finally:
            self.vars["_"] = old

    # ═══ пути ═══
    def path(self, p) -> str:
        p = str(p).replace("/", "\\").rstrip("\\")
        if p.startswith("~"):
            p = "C:\\Users\\orion" + p[1:]
        if not re.match(r"[A-Za-z]:", p):
            p = ("C:" if p.startswith("\\") else self.cwd) + ("" if p.startswith("\\") else "\\") + p
        parts: list[str] = []
        for x in p.split("\\"):
            if x == "..":
                if len(parts) > 1:
                    parts.pop()
            elif x not in ("", "."):
                parts.append(x)
        full = "\\".join(parts)
        return next((f for f in self.files if f.lower() == full.lower()), full)

    def _need(self, p) -> str:
        full = self.path(p)
        if full not in self.files:
            raise PsError(f"Cannot find path '{full}' because it does not exist.")
        return full

    def _expand(self, p) -> list[str]:
        full = self.path(p)
        if not re.search(r"[*?]", full):
            return [self._need(p)]
        return [f for f in self.files if f.count("\\") == full.count("\\") and fnmatch.fnmatchcase(f.lower(), full.lower())]

    def write(self, p, text: str, append: bool) -> None:
        full = self.path(p)
        up = full.rpartition("\\")[0]
        if self.files.get(up, "") is not None:
            raise PsError(f"Could not find a part of the path '{full}'.")
        if full in self.files and self.files[full] is None:
            raise PsError(f"Access to the path '{full}' is denied. Это папка.")
        if len(self.files) > 300:
            raise PsError("В учебной системе слишком много файлов")
        self.files[full] = (((self.files.get(full) or "") if append else "") + text)[:100_000]

    def _file_obj(self, full: str) -> Obj:
        text = self.files[full]
        name = full.rpartition("\\")[2]
        ext = "." + name.rpartition(".")[2] if "." in name else ""
        return Obj("Directory" if text is None else "File", {
            "Mode": "d----" if text is None else "-a---", "LastWriteTime": "21.11.2026 10:00",
            "Length": None if text is None else len(text.encode()), "Name": name, "FullName": full, "Extension": ext,
            "BaseName": name[:len(name) - len(ext)] if ext else name})

    # ═══ команды ═══
    def command(self, name: str, p: dict, pos: list, data: list | None, shown: str) -> list:
        self.step()
        fn = getattr(self, "c_" + name.replace("-", "_"), None)
        if fn is None:
            if name in ("invoke-webrequest", "invoke-restmethod"):
                return ["hello from ship/lab"]
            if "-" not in name:
                raise PsError(f"The term '{shown}' is not recognized as a name of a cmdlet, function, script file, or executable program.")
            text = self._powershell(name, [text_of(x) for x in pos])
            if text.startswith("Запрос принят"):
                raise PsError(f"The term '{shown}' is not recognized as a name of a cmdlet. Список команд: Get-Command")
            return [text.rstrip("\n")]
        return fn(p, pos, data)

    @staticmethod
    def _arg(p: dict, pos: list, *names, default=None, at=0):
        for n in names:
            for k, v in p.items():
                if n.startswith(k) and len(k) >= 2:       # сокращённые имена параметров: -Desc, -Prop
                    return v
        return pos[at] if len(pos) > at else default

    def _pick(self, items: list[Obj], names, key: str, what: str) -> list:
        out = []
        for n in _list(names):
            hit = [x for x in items if fnmatch.fnmatchcase(text_of(x.prop(key)).lower(), text_of(n).lower())]
            if not hit and not re.search(r"[*?]", text_of(n)):
                self._errors.append(f"Cannot find a {what} with the name \"{text_of(n)}\". Verify the {what} name and call the cmdlet again.")
            out += [x for x in hit if x not in out]
        return out

    def c_get_process(self, p, pos, _d):
        if "id" in p:
            ids = [int(number(x)) for x in _list(p["id"])]
            hit = [x for x in self.procs if x["Id"] in ids]
            if not hit:
                raise PsError(f"Cannot find a process with the process identifier {ids[0]}.")
            return hit
        name = self._arg(p, pos, "name")
        return self._pick(self.procs, name, "ProcessName", "process") if name else list(self.procs)

    def c_stop_process(self, p, pos, d):
        if d:
            hit = [x for x in self.procs if any(x["Id"] == get_prop(o, "Id") for o in d)]
        elif "name" in p:
            hit = self._pick(self.procs, p["name"], "ProcessName", "process")
        else:
            hit = self.c_get_process({"id": self._arg(p, pos, "id")}, [], None)
        if "whatif" in p:
            return [f"What if: Performing the operation \"Stop-Process\" on target \"{x['ProcessName']} ({x['Id']})\"." for x in hit]
        self.procs = [x for x in self.procs if x not in hit]
        return hit if "passthru" in p else []

    def c_start_process(self, p, pos, _d):
        name = text_of(self._arg(p, pos, "filepath")).rpartition("\\")[2].removesuffix(".exe") or "app"
        self.procs.append(Obj("Process", {"Id": max(x["Id"] for x in self.procs) + 4, "ProcessName": name, "CPU": 0.01, "WS": 20 * 1024 ** 2}))
        return []

    def c_get_service(self, p, pos, _d):
        name = self._arg(p, pos, "name")
        return self._pick(self.services, name, "Name", "service") if name else list(self.services)

    def _service(self, p, pos, d, status):
        hit = [x for x in self.services if x in (d or [])] if d else self._pick(self.services, self._arg(p, pos, "name"), "Name", "service")
        if "whatif" in p:
            return [f"What if: Performing the operation on target \"{x['DisplayName']} ({x['Name']})\"." for x in hit]
        for x in hit:
            x["Status"] = status
        return [dict_obj(x) for x in hit] if "passthru" in p else []

    def c_start_service(self, p, pos, d):
        return self._service(p, pos, d, "Running")

    c_restart_service = c_start_service

    def c_stop_service(self, p, pos, d):
        return self._service(p, pos, d, "Stopped")

    def c_set_service(self, p, pos, _d):
        for x in self._pick(self.services, self._arg(p, pos, "name"), "Name", "service"):
            if "startuptype" in p:
                x["StartType"] = text_of(p["startuptype"]).capitalize()
            if "status" in p:
                x["Status"] = text_of(p["status"]).capitalize()
        return []

    def c_get_childitem(self, p, pos, _d):
        where = self._arg(p, pos, "path", default=self.cwd)
        if text_of(where).lower().startswith("env:"):
            return [Obj("Env", {"Name": k, "Value": v}) for k, v in self.env.items()]
        roots = self._expand(where)
        flt = p.get("filter") or p.get("include")
        out = []
        for r in roots:
            if self.files[r] is not None:
                out.append(r)
                continue
            pre = r + "\\"
            out += [f for f in sorted(self.files, key=str.lower) if f.startswith(pre) and ("recurse" in p or "\\" not in f[len(pre):])]
        res = [self._file_obj(f) for f in out]
        if flt:
            res = [x for x in res if fnmatch.fnmatchcase(x["Name"].lower(), text_of(flt).lower())]
        if "file" in p:
            res = [x for x in res if x.typ == "File"]
        if "directory" in p:
            res = [x for x in res if x.typ == "Directory"]
        return res

    c_get_item = c_get_childitem

    def _paths(self, p, pos, d) -> list[str]:
        given = self._arg(p, pos, "path", "literalpath")
        if given is None and d:
            return [get_prop(x, "FullName") or self._need(text_of(x)) for x in d]
        if given is None:
            raise PsError("Не указан параметр -Path")
        return [f for x in _list(given) for f in self._expand(x)]

    def c_get_content(self, p, pos, d):
        out = []
        for f in self._paths(p, pos, d):
            if self.files[f] is None:
                raise PsError(f"Access to the path '{f}' is denied. Это папка.")
            out += [self.files[f]] if "raw" in p else self.files[f].splitlines()
        if "tail" in p:
            n = int(number(p["tail"]))
            out = out[-n:] if n else []
        head = p.get("totalcount", p.get("head", p.get("first")))
        return out[:int(number(head))] if head is not None else out

    def _save(self, p, pos, d, append):
        path = self._arg(p, pos, "path", "filepath")
        value = self._arg(p, pos, "value", at=1)
        items = _list(value) if value is not None else d or []
        text = "".join(text_of(x) + "\n" for x in items) if all(not isinstance(x, Obj) for x in items) else self.show(items)
        self.write(path, text, append)
        return []

    def c_set_content(self, p, pos, d):
        return self._save(p, pos, d, False)

    def c_add_content(self, p, pos, d):
        return self._save(p, pos, d, True)

    def c_out_file(self, p, pos, d):
        self.write(self._arg(p, pos, "filepath", "path"), self.show(d or []), "append" in p)
        return []

    def c_clear_content(self, p, pos, _d):
        for f in self._paths(p, pos, None):
            self.files[f] = ""
        return []

    def c_new_item(self, p, pos, _d):
        path = self._arg(p, pos, "path", default="")
        if "name" in p:
            path = f"{path or self.cwd}\\{text_of(p['name'])}"
        full = self.path(path)
        if full in self.files and "force" not in p:
            raise PsError(f"An item with the specified name {full} already exists.")
        kind = text_of(p.get("itemtype", p.get("type", "Directory" if not path else "File"))).lower()
        if kind == "directory":
            bits = full.split("\\")
            for k in range(2, len(bits) + 1):
                self.files.setdefault("\\".join(bits[:k]), None)
        else:
            self.write(full, text_of(p.get("value")), False)
        return [self._file_obj(full)]

    def c_remove_item(self, p, pos, d):
        for f in self._paths(p, pos, d):
            kids = [x for x in self.files if x.startswith(f + "\\")]
            if kids and "recurse" not in p:
                raise PsError(f"The item at {f} has children and the Recurse parameter was not specified.")
            if "whatif" in p:
                return [f"What if: Performing the operation \"Remove File\" on target \"{f}\"."]
            if f == "C:":
                raise PsError("Диск удалить нельзя")
            for x in [f, *kids]:
                self.files.pop(x, None)
        return []

    def _transfer(self, p, pos, d, move):
        srcs = self._paths(p, pos, d)
        dst = self._arg(p, pos, "destination", at=0 if d and "path" not in p and not len(pos) > 1 else 1)
        if dst is None:
            raise PsError("Не указан параметр -Destination")
        to = self.path(dst)
        for f in srcs:
            goal = f"{to}\\{f.rpartition(chr(92))[2]}" if self.files.get(to, "") is None else to
            kids = [x for x in self.files if x.startswith(f + "\\")]
            if self.files.get(goal.rpartition("\\")[0], "") is not None:
                raise PsError(f"Could not find a part of the path '{goal}'.")
            for x in [f, *(kids if move or "recurse" in p else [])]:
                self.files[goal + x[len(f):]] = self.files[x]
                if move and goal != f:
                    del self.files[x]
        return []

    def c_copy_item(self, p, pos, d):
        return self._transfer(p, pos, d, False)

    def c_move_item(self, p, pos, d):
        return self._transfer(p, pos, d, True)

    def c_rename_item(self, p, pos, d):
        f = self._paths(p, pos, d)[0]
        new = f.rpartition("\\")[0] + "\\" + text_of(self._arg(p, pos, "newname", at=1))
        for x in [x for x in self.files if x == f or x.startswith(f + "\\")]:
            self.files[new + x[len(f):]] = self.files.pop(x)
        return []

    def c_test_path(self, p, pos, _d):
        try:
            return [bool(self._expand(self._arg(p, pos, "path")))]
        except PsError:
            return [False]

    def c_get_location(self, _p, _pos, _d):
        return [Obj("Path", {"Path": self.cwd})]

    def c_set_location(self, p, pos, _d):
        full = self._need(self._arg(p, pos, "path", default="~"))
        if self.files[full] is not None:
            raise PsError(f"'{full}' — это файл, а не папка.")
        self.cwd = full
        return []

    def c_join_path(self, p, pos, _d):
        return [text_of(self._arg(p, pos, "path")).rstrip("\\") + "\\" + text_of(self._arg(p, pos, "childpath", at=1))]

    # -- конвейер
    def c_where_object(self, p, pos, d):
        block = self._arg(p, pos, "filterscript")
        if not isinstance(block, Block):
            raise PsError("Where-Object ждёт { $_.Свойство -eq значение }")
        return [x for x in d or [] if truthy(self.call_block(block, x))]

    def c_foreach_object(self, p, pos, d):
        block = self._arg(p, pos, "process", "membername")
        if isinstance(block, Block):
            return [y for x in d or [] for y in self.call_block(block, x)]
        return [v for x in d or [] if (v := get_prop(x, text_of(block))) is not None]

    def _calc(self, spec, item):
        """Свойство или вычисляемое @{Name=…; Expression={…}} → (имя, значение)."""
        if isinstance(spec, Obj):
            name = spec.prop("Name") or spec.prop("N") or spec.prop("Label") or spec.prop("L")
            ex = spec.prop("Expression") or spec.prop("E")
            val = self.call_block(ex, item) if isinstance(ex, Block) else [ex]
            return text_of(name), val[0] if len(val) == 1 else val
        if isinstance(spec, Block):
            val = self.call_block(spec, item)
            return str(spec), val[0] if val else None
        return text_of(spec), get_prop(item, text_of(spec))

    def c_select_object(self, p, pos, d):
        items = list(d or [])
        if "unique" in p and "property" not in p and not pos and "expandproperty" not in p:
            seen: list = []
            for x in items:
                if not any(compare("eq", x, y) if not isinstance(x, Obj) else x == y for y in seen):
                    seen.append(x)
            items = seen
        if "expandproperty" in p:
            items = [y for x in items for y in _list(get_prop(x, text_of(p["expandproperty"])))]
        else:
            props = self._arg(p, pos, "property")
            if props is not None and props != "*":
                def canon(x, name):
                    return next((k for k in x if k.lower() == name.lower()), name) if isinstance(x, Obj) else name
                rows = []
                for x in items:
                    row = Obj("Custom", {})
                    for s in _list(props):
                        k, v = self._calc(s, x)
                        row[canon(x, k)] = v
                    rows.append(row)
                items = rows
        if "unique" in p:
            uniq: list = []
            for x in items:
                if x not in uniq:
                    uniq.append(x)
            items = uniq
        if "skip" in p:
            items = items[int(number(p["skip"])):]
        if "first" in p:
            items = items[:int(number(p["first"]))]
        if "last" in p:
            n = int(number(p["last"]))
            items = items[-n:] if n else []
        return items

    def c_sort_object(self, p, pos, d):
        props = _list(self._arg(p, pos, "property"))
        items = list(d or [])

        def one(v):
            if v is None:
                return (0, 0, "")
            return (1, v, "") if isinstance(v, (int, float)) else (2, 0, text_of(v).lower())

        def key(x):
            return [one(self._calc(s, x)[1]) for s in props] if props else [one(x)]
        rev = any("descending".startswith(k) and len(k) >= 2 for k in p)
        items.sort(key=key, reverse=rev)
        if "unique" in p:
            out: list = []
            for x in items:
                if not out or key(out[-1]) != key(x):
                    out.append(x)
            return out
        return items

    def c_group_object(self, p, pos, d):
        spec = self._arg(p, pos, "property")
        groups: dict = {}
        for x in d or []:
            v = self._calc(spec, x)[1] if spec is not None else x
            groups.setdefault(text_of(v), []).append(x)
        return [Obj("Group", {"Count": len(v), "Name": k, "Group": v}) for k, v in groups.items()]

    def c_measure_object(self, p, pos, d):
        items = d or []
        if {"line", "word", "character"} & set(p):
            text = [text_of(x) for x in items]
            res = {}
            if "line" in p:
                res["Lines"] = len(text)
            if "word" in p:
                res["Words"] = sum(len(t.split()) for t in text)
            if "character" in p:
                res["Characters"] = sum(map(len, text))
            return [Obj("Measure", res)]
        prop = self._arg(p, pos, "property")
        vals = [get_prop(x, text_of(prop)) for x in items] if prop is not None else items
        vals = [v for v in vals if v is not None]
        res = {"Count": len(vals)}
        nums = [number(v) for v in vals] if any(k in p for k in ("sum", "average", "maximum", "minimum")) else []

        def r(x):
            return round(x, 4) if isinstance(x, float) else x
        if "average" in p:
            res["Average"] = r(sum(nums) / len(nums)) if nums else None
        if "sum" in p:
            res["Sum"] = r(sum(nums))
        if "maximum" in p:
            res["Maximum"] = max(nums, default=None)
        if "minimum" in p:
            res["Minimum"] = min(nums, default=None)
        if prop is not None:
            res["Property"] = text_of(prop)
        return [Obj("Measure", res)]

    def c_select_string(self, p, pos, d):
        pat = text_of(self._arg(p, pos, "pattern"))
        paths = self._arg(p, pos, "path", at=1)
        rows = []
        if paths is not None or d and isinstance(d[0], Obj):
            files = [f for x in _list(paths) for f in self._expand(x)] if paths is not None else [get_prop(x, "FullName") for x in d]
            for f in files:
                rows += [(f, n, ln) for n, ln in enumerate((self.files.get(f) or "").splitlines(), 1)]
        else:
            rows = [("InputStream", n, text_of(x)) for n, x in enumerate(d or [], 1)]
        pat = re.escape(pat) if "simplematch" in p else pat
        return [Obj("Match", {"Filename": f.rpartition("\\")[2], "LineNumber": n, "Line": ln, "Path": f}) for f, n, ln in rows
                if compare("match", ln, pat) != ("notmatch" in p)]

    # -- форматы
    def c_convertto_json(self, p, _pos, d):
        def plain(v):
            if isinstance(v, dict):
                return {k: plain(x) for k, x in v.items()}
            return [plain(x) for x in v] if isinstance(v, list) else v
        data = [plain(x) for x in d or []]
        return [json.dumps(data[0] if len(data) == 1 else data, ensure_ascii=False, indent=2)]

    def c_convertfrom_json(self, p, pos, d):
        text = "\n".join(text_of(x) for x in (d or _list(self._arg(p, pos, "inputobject"))))

        def wrap(v):
            if isinstance(v, dict):
                return Obj("Custom", {k: wrap(x) for k, x in v.items()})
            return [wrap(x) for x in v] if isinstance(v, list) else v
        try:
            return _list(wrap(json.loads(text)))
        except ValueError as exc:
            raise PsError(f"Conversion from JSON failed: {exc}") from exc

    def _csv(self, d) -> str:
        if not d:
            return ""
        cols = list(d[0]) if isinstance(d[0], Obj) else ["Length"]
        rows = [[text_of(get_prop(x, c)) for c in cols] for x in d]
        return "\n".join(",".join(f'"{v}"' for v in row) for row in [cols, *rows]) + "\n"

    def c_convertto_csv(self, _p, _pos, d):
        return self._csv(d).splitlines()

    def c_export_csv(self, p, pos, d):
        self.write(self._arg(p, pos, "path"), self._csv(d or []), "append" in p)
        return []

    def _from_csv(self, text: str) -> list:
        import csv
        rows = list(csv.reader(text.splitlines()))
        return [Obj("Custom", dict(zip(rows[0], r))) for r in rows[1:]] if rows else []

    def c_import_csv(self, p, pos, d):
        return [x for f in self._paths(p, pos, d) for x in self._from_csv(self.files[f] or "")]

    def c_convertfrom_csv(self, _p, _pos, d):
        return self._from_csv("\n".join(text_of(x) for x in d or []))

    def c_format_table(self, p, pos, d):
        props = self._arg(p, pos, "property")
        rows = self.c_select_object({"property": props}, [], d) if props is not None else d or []
        return [self._table(rows, list(rows[0])).rstrip("\n")] if rows and isinstance(rows[0], Obj) else rows

    def c_format_list(self, p, pos, d):
        props = self._arg(p, pos, "property")
        rows = self.c_select_object({"property": props}, [], d) if props not in (None, "*") else d or []
        return ["\n\n".join(self._list_view(x) for x in rows)] if rows and isinstance(rows[0], Obj) else rows

    def c_out_string(self, _p, _pos, d):
        return [self.show(d or [])]

    def c_out_null(self, _p, _pos, _d):
        return []

    def c_write_output(self, _p, pos, d):
        return [y for x in pos for y in _list(x)] or d or []

    def c_write_host(self, _p, pos, _d):
        return [" ".join(text_of(x) for x in pos)]

    def c_clear_host(self, _p, _pos, _d):
        return []

    # -- справка и система
    def c_get_command(self, p, pos, _d):
        name = text_of(self._arg(p, pos, "name", default="*"))
        if "noun" in p:
            name = "*-" + text_of(p["noun"])
        if "verb" in p:
            name = text_of(p["verb"]) + "-*"
        hit = [n for n in VERBS if fnmatch.fnmatchcase(n.lower(), name.lower())]
        if not hit:
            raise PsError(f"The term '{name}' is not recognized as a name of a cmdlet.")
        return [Obj("Command", {"CommandType": "Cmdlet", "Name": n, "Definition": VERBS[n]}) for n in sorted(hit)]

    def c_get_help(self, p, pos, _d):
        name = text_of(self._arg(p, pos, "name", default="Get-Help"))
        name = next((n for n in VERBS if n.lower() == ALIASES.get(name.lower(), name.lower())), None)
        if name is None:
            raise PsError("Справки по этой команде нет. Список: Get-Command")
        return [f"NAME\n    {name}\n\nSYNOPSIS\n    {VERBS[name]}.\n\nПримеры и параметры — в учебнике (F2)."]

    def c_get_member(self, _p, _pos, d):
        if not d:
            raise PsError("You must specify an object for the Get-Member cmdlet. Подай объект через конвейер.")
        x = d[0]
        if isinstance(x, Obj):
            return [Obj("Member", {"Name": k, "MemberType": "Property", "Definition": {str: "string", float: "double", int: "int", bool: "bool"}.get(type(v), "object")})
                    for k, v in sorted(x.items())]
        return [Obj("Member", {"Name": n, "MemberType": "Method" if n != "Length" else "Property", "Definition": "string"})
                for n in ("Contains", "Length", "Replace", "Split", "Substring", "ToLower", "ToUpper", "Trim")]

    def c_get_alias(self, p, pos, _d):
        name = text_of(self._arg(p, pos, "name", default="*")).lower()
        proper = {n.lower(): n for n in VERBS}
        return [Obj("Alias", {"Name": a, "Definition": proper.get(c, c)}) for a, c in sorted(ALIASES.items())
                if fnmatch.fnmatchcase(a, name)]

    def c_get_variable(self, p, pos, _d):
        name = text_of(self._arg(p, pos, "name", default="*")).lower()
        return [Obj("Variable", {"Name": k, "Value": text_of(v)}) for k, v in self.vars.items()
                if k not in ("true", "false", "null", "_") and fnmatch.fnmatchcase(k, name)]

    def c_set_variable(self, p, pos, _d):
        self.vars[text_of(self._arg(p, pos, "name")).lower()] = self._arg(p, pos, "value", at=1)
        return []

    c_new_variable = c_set_variable

    def c_get_history(self, _p, _pos, _d):
        return [Obj("History", {"Id": n, "CommandLine": c}) for n, c in enumerate(self.calls[-30:], 1)]

    def c_get_date(self, p, _pos, _d):
        if "format" in p:
            f = text_of(p["format"])
            for a, b in (("yyyy", "2026"), ("MM", "11"), ("dd", "21"), ("HH", "10"), ("mm", "01"), ("ss", "12")):
                f = f.replace(a, b)
            return [f]
        return ["Saturday, 21 November 2026 10:01:12"]

    def c_test_netconnection(self, p, pos, _d):
        host, port = text_of(self._arg(p, pos, "computername", default="localhost")), p.get("port")
        res = {"ComputerName": host, "RemoteAddress": "127.0.0.1" if host == "localhost" else "10.0.0.5"}
        if port is None:
            return [Obj("Net", {**res, "PingSucceeded": True})]
        return [Obj("Net", {**res, "RemotePort": port, "TcpTestSucceeded": number(port) in (8080, 22, 443, 9000)})]

    def c_get_nettcpconnection(self, p, _pos, _d):
        rows = [Obj("Tcp", {"LocalAddress": "0.0.0.0", "LocalPort": port, "State": st, "OwningProcess": pid})
                for port, st, pid in ((8080, "Listen", 3100), (22, "Listen", 5678), (9000, "Listen", 2048), (50112, "Established", 4200))]
        if "localport" in p:
            rows = [r for r in rows if r["LocalPort"] in [number(x) for x in _list(p["localport"])]]
        if "state" in p:
            rows = [r for r in rows if compare("eq", r["State"], p["state"])]
        if not rows:
            raise PsError("No matching MSFT_NetTCPConnection objects found.")
        return rows

    # ═══ вывод ═══
    VIEW = {"Process": ("Id", "ProcessName", "CPU", "WS"), "Service": ("Status", "Name", "DisplayName"),
            "File": ("Mode", "LastWriteTime", "Length", "Name"), "Directory": ("Mode", "LastWriteTime", "Length", "Name"),
            "Group": ("Count", "Name", "Group"), "Command": ("CommandType", "Name", "Definition")}

    def show(self, items: list) -> str:
        out, k = "", 0
        while k < len(items):
            x = items[k]
            if not isinstance(x, Obj):
                out += text_of(x).rstrip("\n") + "\n"
                k += 1
                continue
            j = k
            while j < len(items) and isinstance(items[j], Obj) and self._family(items[j]) == self._family(x):
                j += 1
            run = items[k:j]
            if x.typ == "Match":
                out += "".join(f"{m['Filename']}:{m['LineNumber']}:{m['Line']}\n" if m["Filename"] != "InputStream"
                               else m["Line"] + "\n" for m in run)
            elif x.typ == "Hashtable":
                rows = [Obj("Custom", {"Name": n, "Value": v}) for h in run for n, v in h.items()]
                out += self._table(rows, ["Name", "Value"])
            elif x.typ in ("Measure", "Net") or x.typ not in self.VIEW and len(x) > 4:
                out += "\n\n".join(self._list_view(m) for m in run) + "\n"
            else:
                if x.typ in ("File", "Directory"):
                    out += f"    Directory: {x['FullName'].rpartition(chr(92))[0]}\n\n"
                out += self._table(run, self.VIEW.get(x.typ, list(x)))
            k = j
        return out

    @staticmethod
    def _family(x: Obj):
        return ("fs", x["FullName"].rpartition("\\")[0]) if x.typ in ("File", "Directory") else (x.typ, tuple(x) if x.typ == "Custom" else ())

    @staticmethod
    def _list_view(x: Obj) -> str:
        w = max(map(len, x), default=0)
        return "\n".join(f"{k:<{w}} : {text_of(v)}" for k, v in x.items())

    @staticmethod
    def _table(rows: list, cols) -> str:
        heads = {"WS": "WS(M)"} if rows and rows[0].typ == "Process" else {}

        def cell(x, c):
            v = x.get(c)
            if c == "WS" and heads:
                return f"{v / 1024 ** 2:.0f}"
            return "{" + ", ".join(text_of(get_prop(g, "Name") or g) for g in v[:3]) + ("…" if len(v) > 3 else "") + "}" \
                if isinstance(v, list) else text_of(v)
        body = [[cell(x, c) for c in cols] for x in rows]
        names = [heads.get(c, c) for c in cols]
        ws = [max([len(n)] + [len(r[i]) for r in body]) for i, n in enumerate(names)]
        right = [all(x.get(c) is None or isinstance(x[c], (int, float)) for x in rows) for c in cols]

        def line(cells):
            return " ".join(v.rjust(w) if r else v.ljust(w) for v, w, r in zip(cells, ws, right)).rstrip()
        return "\n".join([line(names), line(["-" * len(n) for n in names]), *map(line, body)]) + "\n"

    # ═══ сохранение ═══
    def to_dict(self) -> dict:
        def plain(v):
            return v is None or isinstance(v, (str, int, float, bool)) or \
                type(v) is list and all(x is None or isinstance(x, (str, int, float, bool)) for x in v)
        return {**super().to_dict(), "sim": "powershell", "files": self.files,
                "procs": [dict(x) for x in self.procs], "services": [dict(x) for x in self.services],
                "vars": {k: v for k, v in self.vars.items() if plain(v)}}

    @classmethod
    def from_dict(cls, data: dict) -> "PowerShellSimulator":
        sim = cls()
        if data.get("sim") != "powershell":
            return sim
        sim.cwd, sim.files, sim.env = data["cwd"], dict(data["files"]), dict(data["env"])
        sim.procs = [Obj("Process", x) for x in data["procs"]]
        sim.services = [Obj("Service", x) for x in data["services"]]
        sim.vars = {**sim.vars, **data["vars"]}
        return sim


def dict_obj(x: Obj) -> Obj:
    return Obj(x.typ, x)
