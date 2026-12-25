"""Учебный Go: подмножество языка без установленного компилятора.

Программа разбирается, проходит проверку типов (неиспользованная переменная или
``int + string`` — ошибка компиляции, как в настоящем Go) и превращается в
замыкания Python. Горутины — потоки, из которых в каждый момент работает ровно
один: переключение только на каналах, ``sync`` и ``time.Sleep``, поэтому вывод
повторяем, а взаимная блокировка обнаруживается.

Есть: пакет main, func/методы/замыкания/variadic/defer/panic/recover, struct,
встраивание, interface, type switch, срезы, map, указатели, for/range/switch/
select, каналы, fmt, strings, strconv, errors, sort, math, sync, time, os.Exit.
Нет: дженериков, меток, рефлексии, работы с файлами и сетью.
"""
from __future__ import annotations

import math
import re
import threading
import time as _time
from fractions import Fraction

STEP_LIMIT = 3_000_000
TIME_LIMIT = 6.0
MAX_GOROUTINES = 200
OUT_LIMIT = 20000
MEM_LIMIT = 8_000_000            # ячеек и символов за программу


class GoError(Exception):
    """Ошибка компиляции."""


class GoPanic(Exception):
    def __init__(self, value, typ=None, runtime=False) -> None:
        super().__init__(value)
        self.value, self.typ, self.runtime = value, typ, runtime


class _Exit(Exception):
    pass


class _Kill(BaseException):
    pass


class _Break(Exception):
    pass


class _Continue(Exception):
    pass


class _Return(Exception):
    def __init__(self, vals) -> None:
        self.vals = vals


# ─── лексер ────────────────────────────────────────────────────────────────────

KEYWORDS = {"package", "import", "func", "var", "const", "type", "struct", "interface", "map", "chan", "if",
            "else", "for", "range", "switch", "case", "default", "return", "break", "continue", "go", "defer",
            "select", "fallthrough", "goto"}
_LEX = re.compile(r"""
    (?P<nl>\n) | (?P<ws>[ \t\r]+|//[^\n]*) | (?P<cm>/\*.*?\*/)
  | (?P<float>\d+\.\d*(?:[eE][+-]?\d+)?|\d+[eE][+-]?\d+|\.\d+)
  | (?P<int>0[xX][0-9a-fA-F_]+|0[bB][01_]+|\d[\d_]*)
  | (?P<raw>`[^`]*`) | (?P<str>"(?:\\.|[^"\\\n])*") | (?P<rune>'(?:\\.[^']*|[^'\\])')
  | (?P<id>[^\W\d]\w*)
  | (?P<op><<=|>>=|&\^=|\.\.\.|&&|\|\||<-|\+\+|--|==|!=|<=|>=|:=|\+=|-=|\*=|/=|%=|&=|\|=|\^=|<<|>>|&\^|[-+*/%&|^<>=!()\[\]{},;.:~])
""", re.X | re.S)
_ESC = {"n": "\n", "t": "\t", "r": "\r", "\\": "\\", '"': '"', "'": "'", "0": "\0", "a": "\a", "b": "\b"}


def _unescape(s: str) -> str:
    def one(m):
        x = m[1]
        return chr(int(x[1:], 16)) if x[0] in "xuU" and len(x) > 1 else _ESC.get(x, x)
    return re.sub(r"\\(x[0-9a-fA-F]{2}|u[0-9a-fA-F]{4}|U[0-9a-fA-F]{8}|.)", one, s)


def lex(src: str) -> list[tuple]:
    toks, i, line = [], 0, 1

    def semi():
        if toks and (toks[-1][0] in ("id", "int", "float", "str", "rune")
                     or toks[-1][1] in ("break", "continue", "fallthrough", "return", "++", "--", ")", "]", "}")):
            toks.append(("op", ";", line, True))
    while i < len(src):
        m = _LEX.match(src, i)
        if not m:
            raise GoError(f"строка {line}: неожиданный символ «{src[i]}»")
        kind, val = m.lastgroup, m[0]
        i = m.end()
        if kind == "nl":
            semi()
        elif kind == "int":
            toks.append(("int", int(val.replace("_", ""), 0) if not re.fullmatch(r"0\d+", val) else int(val, 8), line))
        elif kind == "float":
            toks.append(("float", Fraction(val), line))   # константы Go точные: 0.1+0.2 == 0.3
        elif kind == "str":
            toks.append(("str", _unescape(val[1:-1]), line))
        elif kind == "raw":
            toks.append(("str", val[1:-1], line))
        elif kind == "rune":
            toks.append(("rune", ord(_unescape(val[1:-1])), line))
        elif kind == "id":
            toks.append(("kw" if val in KEYWORDS else "id", val, line))
        elif kind == "op":
            toks.append(("op", val, line))
        line += val.count("\n")
    semi()
    toks.append(("eof", "конец файла", line))
    return toks


# ─── типы ──────────────────────────────────────────────────────────────────────

class T:
    """Тип Go. kind: int-семейство, float64, string, bool, slice, array, map, ptr,
    struct, func, chan, iface, tuple, nil, untyped-*."""
    __slots__ = ("kind", "name", "elem", "key", "n", "fields", "params", "results", "variadic", "methods",
                 "under", "dir", "imeth")

    def __init__(self, kind, name="", **kw) -> None:
        self.kind, self.name = kind, name
        for s in ("elem", "key", "n", "fields", "params", "results", "variadic", "methods", "under", "dir", "imeth"):
            setattr(self, s, kw.get(s))

    def __str__(self) -> str:
        if self.name:
            return self.name
        k = self.kind
        if k == "slice":
            return f"[]{self.elem}"
        if k == "array":
            return f"[{self.n}]{self.elem}"
        if k == "map":
            return f"map[{self.key}]{self.elem}"
        if k == "ptr":
            return f"*{self.elem}"
        if k == "chan":
            return {"send": "chan<- ", "recv": "<-chan "}.get(self.dir, "chan ") + str(self.elem)
        if k == "func":
            ps = [str(p) for p in self.params]
            if self.variadic:
                ps[-1] = "..." + str(self.params[-1].elem)
            r = self.results
            return "func(" + ", ".join(ps) + ")" + (
                "" if not r else " " + str(r[0]) if len(r) == 1 else " (" + ", ".join(map(str, r)) + ")")
        if k == "iface":
            return "interface {}" if not self.imeth else "interface { " + "; ".join(self.imeth) + " }"
        if k == "struct":
            return "struct {" + "; ".join(f" {n} {t}" for n, t, _ in self.fields) + " }"
        if k == "tuple":
            return "(" + ", ".join(map(str, self.fields)) + ")"
        return k.replace("untyped-", "untyped ")


INTS = {"int": 64, "int8": 8, "int16": 16, "int32": 32, "int64": 64,
        "uint": -64, "uint8": -8, "uint16": -16, "uint32": -32, "uint64": -64}
INT, FLOAT, STRING, BOOL = T("int", "int"), T("float64", "float64"), T("string", "string"), T("bool", "bool")
BASIC = {"int": INT, "float64": FLOAT, "string": STRING, "bool": BOOL,
         **{k: T(k, k) for k in INTS if k != "int"}, "float32": T("float32", "float32")}
BASIC["byte"], BASIC["rune"] = BASIC["uint8"], BASIC["int32"]
U_INT, U_FLOAT, U_RUNE = T("untyped-int"), T("untyped-float"), T("untyped-rune")
U_STR, U_BOOL = T("untyped-string"), T("untyped-bool")
NIL, VOID = T("nil"), T("tuple", fields=[])
ANY = T("iface", imeth={})
ERROR = T("iface", "error", imeth={"Error": T("func", params=[], results=[STRING])})
DURATION = T("int64", "time.Duration", methods={})
DEFAULTS = {"untyped-int": INT, "untyped-float": FLOAT, "untyped-rune": BASIC["int32"],
            "untyped-string": STRING, "untyped-bool": BOOL}


def is_int(t):
    return t.kind in INTS or t.kind in ("untyped-int", "untyped-rune")


def is_float(t):
    return t.kind in ("float64", "float32", "untyped-float")


def is_num(t):
    return is_int(t) or is_float(t)


def is_str(t):
    return t.kind in ("string", "untyped-string")


def is_bool(t):
    return t.kind in ("bool", "untyped-bool")


def untyped(t):
    return t.kind.startswith("untyped-")


def default(t):
    return DEFAULTS.get(t.kind, t)


def same(a: T, b: T) -> bool:
    if a is b:
        return True
    if a.name or b.name:
        return a.name == b.name and a.kind == b.kind and a.kind not in ("struct",) or False
    if a.kind != b.kind:
        return False
    k = a.kind
    if k in ("slice", "ptr"):
        return same(a.elem, b.elem)
    if k == "chan":
        return a.dir == b.dir and same(a.elem, b.elem)
    if k == "array":
        return a.n == b.n and same(a.elem, b.elem)
    if k == "map":
        return same(a.key, b.key) and same(a.elem, b.elem)
    if k == "func":
        return (len(a.params) == len(b.params) and len(a.results) == len(b.results)
                and bool(a.variadic) == bool(b.variadic)
                and all(same(x, y) for x, y in zip(a.params + a.results, b.params + b.results)))
    if k == "iface":
        return a.imeth.keys() == b.imeth.keys()
    if k == "struct":
        return len(a.fields) == len(b.fields) and all(
            x[0] == y[0] and same(x[1], y[1]) for x, y in zip(a.fields, b.fields))
    return True


# ─── значения ──────────────────────────────────────────────────────────────────

class Slice:
    __slots__ = ("arr", "off", "len", "cap")

    def __init__(self, arr, off=0, n=None, cap=None) -> None:
        self.arr, self.off = arr, off
        self.len = len(arr) - off if n is None else n
        self.cap = len(arr) - off if cap is None else cap

    def items(self):
        return self.arr[self.off:self.off + self.len]


class Struct:
    __slots__ = ("t", "f")

    def __init__(self, t, f) -> None:
        self.t, self.f = t, f


class Ptr:
    """Указатель: на структуру (obj) либо на ячейку через get/set."""
    __slots__ = ("get", "set", "key")

    def __init__(self, get, set_, key) -> None:
        self.get, self.set, self.key = get, set_, key


class Cell:
    __slots__ = ("v",)

    def __init__(self, v) -> None:
        self.v = v


class Iface:
    """Значение внутри интерфейса вместе с динамическим типом."""
    __slots__ = ("t", "v")

    def __init__(self, t, v) -> None:
        self.t, self.v = t, v


class ErrVal:
    """errors.New / fmt.Errorf."""
    __slots__ = ("msg", "wraps")

    def __init__(self, msg, wraps=()) -> None:
        self.msg, self.wraps = msg, wraps


ERR_T = T("ptr", "*errors.errorString", methods={})


def copy_val(v):
    """Структуры и массивы в Go копируются при присваивании."""
    if type(v) is Struct:
        return Struct(v.t, {k: copy_val(x) for k, x in v.f.items()})
    if type(v) is list:
        return [copy_val(x) for x in v]
    return v


def zero(t: T):
    k = t.kind
    if k in INTS:
        return 0
    if k in ("float64", "float32"):
        return 0.0
    if k == "string":
        return ""
    if k == "bool":
        return False
    if k == "struct":
        return Struct(t, {n: zero(ft) for n, ft, _ in t.fields})
    if k == "array":
        return [zero(t.elem) for _ in range(t.n)]
    if k == "sync":
        return SyncObj(t.name)
    return None


def wrap_int(v: int, kind: str) -> int:
    bits = INTS[kind]
    if bits > 0:
        half = 1 << (bits - 1)
        return v if -half <= v < half else (v + half) % (1 << bits) - half
    return v & ((1 << -bits) - 1)


def go_eq(a, b) -> bool:
    if type(a) is Iface or type(b) is Iface:
        if a is None or b is None:
            return False
        if type(a) is not Iface or type(b) is not Iface:
            return go_eq(a.v if type(a) is Iface else a, b.v if type(b) is Iface else b)
        return same(a.t, b.t) and go_eq(a.v, b.v)
    if type(a) is Struct and type(b) is Struct:
        return all(go_eq(a.f[k], b.f[k]) for k in a.f)
    if type(a) is Ptr and type(b) is Ptr:
        return a.key == b.key
    if type(a) is ErrVal or type(b) is ErrVal:
        return a is b
    if type(a) is list and type(b) is list:
        return all(go_eq(x, y) for x, y in zip(a, b))
    if a is None or b is None:
        return a is b
    return a == b


def map_key(v):
    """Ключ словаря Python для значения Go (структуры и интерфейсы тоже годятся)."""
    if type(v) is Struct:
        return ("s", str(v.t), tuple(map_key(x) for x in v.f.values()))
    if type(v) is Iface:
        return ("i", str(v.t), map_key(v.v))
    if type(v) is Ptr:
        return ("p", v.key)
    if type(v) is list:
        return ("a", tuple(map_key(x) for x in v))
    if isinstance(v, bool):
        return ("b", v)
    return v


# ─── планировщик ───────────────────────────────────────────────────────────────

class Sched:
    """Горутины: очередь готовых и «эстафетная палочка» — работает один поток."""

    def __init__(self) -> None:
        self.ready: list = []
        self.sleeping: list = []
        self.now = 0
        self.count = 0
        self.dead = False
        self.failure: BaseException | None = None
        self.main_done = threading.Event()
        self.threads: list[threading.Thread] = []
        self.steps = 0
        self.deadline = _time.monotonic() + TIME_LIMIT
        self.out: list[str] = []
        self.out_len = 0
        self.mem = 0
        self.cur = None

    def write(self, s: str) -> None:
        self.out_len += len(s)
        if self.out_len > OUT_LIMIT:
            self.out.append("\n… вывод обрезан")
            raise GoPanic("слишком много вывода — похоже на бесконечный цикл", runtime=True)
        self.out.append(s)

    def tick(self) -> None:
        self.steps += 1
        if self.steps > STEP_LIMIT or (self.steps & 1023 == 0 and _time.monotonic() > self.deadline):
            raise GoPanic("программа работает слишком долго — похоже на бесконечный цикл", runtime=True)

    def alloc(self, n: int) -> None:
        """Учесть память: удвоение строки или среза в цикле иначе съест всё."""
        self.mem += n
        if self.mem > MEM_LIMIT:
            raise GoPanic("программе не хватило памяти тренажёра", runtime=True)

    def spawn(self, fn) -> None:
        self.count += 1
        if self.count > MAX_GOROUTINES:
            raise GoPanic(f"в тренажёре можно запустить до {MAX_GOROUTINES} горутин", runtime=True)
        g = threading.Event()

        def body():
            g.wait()
            if self.dead:
                return
            self.cur = g
            try:
                fn()
            except _Kill:
                return
            except BaseException as exc:  # noqa: BLE001 — паника горутины роняет программу
                self.stop(exc)
                return
            self._switch_away()
        th = threading.Thread(target=body, daemon=True)
        self.threads.append(th)
        th.start()
        self.ready.append(g)

    def stop(self, exc=None) -> None:
        if exc is not None and self.failure is None:
            self.failure = exc
        self.dead = True
        for g in self.ready:
            g.set()
        self.main_done.set()

    def _next(self):
        if self.ready:
            return self.ready.pop(0)
        if self.sleeping:
            self.sleeping.sort(key=lambda x: x[0])
            when, wake = self.sleeping.pop(0)
            self.now = max(self.now, when)
            wake()
            return self._next()
        return None

    def _switch_away(self) -> None:
        g = self._next()
        if g is None:
            self.stop(GoPanic("all goroutines are asleep - deadlock!", runtime="fatal"))
        else:
            g.set()

    def park(self) -> None:
        """Уснуть, пока кто-то не вернёт горутину в ready."""
        me = self.cur
        me.clear()
        g = self._next()
        if g is None:
            raise GoPanic("all goroutines are asleep - deadlock!", runtime="fatal")
        if g is not me:
            g.set()
            me.wait()
        if self.dead:
            raise _Kill()
        self.cur = me
        me.clear()

    def yield_(self) -> None:
        self.ready.append(self.cur)
        self.park()

    def sleep(self, ns: int) -> None:
        me = self.cur
        self.sleeping.append((self.now + max(0, ns), lambda: self.ready.append(me)))
        self.park()


class Chan:
    def __init__(self, sched: Sched, cap: int) -> None:
        self.s, self.cap = sched, cap
        self.buf: list = []
        self.closed = False
        self.recvq: list = []       # [g, box, token]
        self.sendq: list = []       # [g, value, token]

    @staticmethod
    def _live(q: list):
        while q:
            w = q.pop(0)
            if not w[2]["done"]:
                w[2]["done"] = True
                return w
        return None

    def try_send(self, v) -> bool:
        if self.closed:
            raise GoPanic("send on closed channel", runtime=True)
        w = self._live(self.recvq)
        if w:
            w[1].update(v=v, ok=True, who=w[3])
            self.s.ready.append(w[0])
            return True
        if len(self.buf) < self.cap:
            self.buf.append(v)
            return True
        return False

    def try_recv(self):
        if self.buf:
            v = self.buf.pop(0)
            w = self._live(self.sendq)
            if w:
                self.buf.append(w[1])
                w[2]["who"] = w[3]
                self.s.ready.append(w[0])
            return True, v, True
        w = self._live(self.sendq)
        if w:
            w[2]["who"] = w[3]
            self.s.ready.append(w[0])
            return True, w[1], True
        if self.closed:
            return True, None, False
        return False, None, False

    def send(self, v) -> None:
        if not self.try_send(v):
            tok = {"done": False}
            self.sendq.append([self.s.cur, v, tok, 0])
            self.s.park()
            if tok.get("closed"):
                raise GoPanic("send on closed channel", runtime=True)

    def recv(self):
        got, v, ok = self.try_recv()
        if got:
            return v, ok
        box: dict = {}
        self.recvq.append([self.s.cur, box, {"done": False}, 0])
        self.s.park()
        return box.get("v"), box.get("ok", False)

    def close(self) -> None:
        if self.closed:
            raise GoPanic("close of closed channel", runtime=True)
        self.closed = True
        while (w := self._live(self.recvq)):
            w[1].update(v=None, ok=False, who=w[3])
            self.s.ready.append(w[0])
        while (w := self._live(self.sendq)):
            w[2]["closed"] = True
            self.s.ready.append(w[0])


class SyncObj:
    """WaitGroup, Mutex, RWMutex, Once."""

    def __init__(self, name: str) -> None:
        self.name, self.n, self.waiters, self.locked, self.readers = name, 0, [], False, 0


SYNC = {n: T("sync", "sync." + n, methods={}) for n in ("WaitGroup", "Mutex", "RWMutex", "Once")}


# ─── форматирование ────────────────────────────────────────────────────────────

def _float(v: float, bits=64) -> str:
    if v != v:
        return "NaN"
    if v in (math.inf, -math.inf):
        return "+Inf" if v > 0 else "-Inf"
    if v == 0:
        return "-0" if math.copysign(1, v) < 0 else "0"
    r = repr(float(f"{v:.8g}")) if bits == 32 else repr(v)
    exp = math.floor(math.log10(abs(v)))
    if exp < -4 or exp >= 21:
        m = f"{v:e}" if "e" not in r else r
        mant, _, e = m.partition("e")
        mant = mant.rstrip("0").rstrip(".") if "." in mant else mant
        return f"{mant}e{'-' if e.startswith('-') else '+'}{int(e.lstrip('+-')):02d}"
    if "e" in r:
        r = f"{v:.0f}"
    return r[:-2] if r.endswith(".0") else r


class Fmt:
    def __init__(self, it) -> None:
        self.it = it

    def text(self, v, t: T, verb="v", top=True) -> str:
        """%v / %+v / %#v для значения статического типа t."""
        if t.kind == "iface":
            if v is None:
                return "<nil>"
            return self.text(v.v, v.t, verb, top)
        if type(v) is ErrVal:
            return v.msg
        if verb != "#v":
            for name in ("Error", "String"):
                fn = self.it.find_method(t, name)
                if fn is not None and v is not None:
                    return self.it.call_method(v, t, name, [])
        k = t.kind
        if t.name == "time.Duration":
            return _duration(v)
        if v is None:
            return {"slice": "[]", "map": "map[]"}.get(k, "<nil>")
        if k == "bool":
            return "true" if v else "false"
        if k in INTS:
            return str(v)
        if k in ("float64", "float32"):
            return _float(v, 32 if k == "float32" else 64)
        if k == "string":
            return _quote(v) if verb == "#v" else v
        if k in ("slice", "array"):
            items = v.items() if k == "slice" else v
            if verb == "#v":
                return f"{t}{{" + ", ".join(self.text(x, t.elem, verb, False) for x in items) + "}"
            return "[" + " ".join(self.text(x, t.elem, verb, False) for x in items) + "]"
        if k == "map":
            pairs = sorted(v.values(), key=lambda p: (str(type(p[0])), p[0]) if isinstance(p[0], (int, float, str))
                           else ("", self.text(p[0], t.key)))
            sep = ", " if verb == "#v" else " "
            body = sep.join(self.text(a, t.key, verb, False) + ":" + self.text(b, t.elem, verb, False) for a, b in pairs)
            return (f"{t}{{{body}}}") if verb == "#v" else f"map[{body}]"
        if k == "struct":
            parts = []
            for n, ft, _ in t.fields:
                s = self.text(v.f[n], ft, verb, False)
                parts.append(s if verb == "v" else f"{n}:{s}")
            if verb == "#v":
                return f"main.{t}{{" + ", ".join(parts) + "}"
            return "{" + " ".join(parts) + "}"
        if k == "ptr":
            if t.elem.kind == "struct" and top:
                return "&" + self.text(v.get(), t.elem, verb, False)
            return f"0xc{id(v.key if not isinstance(v.key, tuple) else v.key[0]) & 0xffffffff:09x}"
        return f"0x{id(v) & 0xffffff:x}"

    def sprint(self, args, ln: bool) -> str:
        parts = [self.text(v, ANY) for v in args]
        if ln:
            return " ".join(parts) + "\n"
        out = ""
        for i, p in enumerate(parts):
            if i and not (args[i] is not None and args[i].t.kind == "string") \
                    and not (args[i - 1] is not None and args[i - 1].t.kind == "string"):
                out += " "
            out += p
        return out

    def sprintf(self, fmt: str, args) -> str:
        out, n = [], 0
        pos = 0
        for m in re.finditer(r"%([-+# 0]*)(\*|\d+)?(?:\.(\d+))?([a-zA-Z%])", fmt):
            out.append(fmt[pos:m.start()])
            pos = m.end()
            flags, width, prec, verb = m.groups()
            if verb == "%":
                out.append("%")
                continue
            if width == "*":
                width = str(args[n].v) if n < len(args) and args[n] else "0"
                n += 1
            if n >= len(args):
                out.append(f"%!{verb}(MISSING)")
                continue
            a = args[n]
            n += 1
            s = self._verb(a, flags, prec, verb)
            w = int(width or 0)
            if len(s) < w:
                if "-" in flags:
                    s = s.ljust(w)
                elif "0" in flags and verb in "dfgxXbeo":
                    sign = s[0] if s[:1] in "+-" else ""
                    s = sign + s[len(sign):].rjust(w - len(sign), "0")
                else:
                    s = s.rjust(w)
            out.append(s)
        out.append(fmt[pos:])
        if n < len(args):
            extra = ", ".join(f"{a.t}={self.text(a, ANY)}" if a else "<nil>" for a in args[n:])
            out.append(f"%!(EXTRA {extra})")
        return "".join(out)

    def _verb(self, a, flags, prec, verb) -> str:
        v, t = (a.v, a.t) if a is not None else (None, None)
        bad = f"%!{verb}({t}={self.text(a, ANY)})" if a is not None else f"%!{verb}(<nil>)"
        if verb == "v":
            return self.text(a, ANY, "+v" if "+" in flags else "#v" if "#" in flags else "v")
        if verb == "T":
            return _type_name(t) if t else "<nil>"
        if a is None:
            return bad
        k = t.kind
        if verb in ("s", "w"):
            if k in ("slice",) and t.elem.kind == "uint8":
                return bytes(v.items()).decode("utf-8", "replace")
            s = self.text(a, ANY)
            plain = k in INTS or k in ("bool", "float64", "float32")
            if plain and not (self.it.find_method(t, "String") or self.it.find_method(t, "Error") or t.name == "time.Duration"):
                return bad
            return s[:int(prec)] if prec else s
        if verb == "q":
            if k == "string":
                return _quote(v)
            if k in INTS:
                return "'" + chr(v) + "'"
            if k == "slice" and t.elem.kind == "string":
                return "[" + " ".join(_quote(x) for x in v.items()) + "]"
            return bad
        if verb == "t":
            return ("true" if v else "false") if k == "bool" else bad
        if verb == "p":
            return self.text(v, T("chan", elem=INT))
        if k in INTS:
            if verb == "d":
                return ("+" if "+" in flags and v >= 0 else "") + str(v)
            if verb == "c":
                return chr(v)
            if verb == "U":
                return f"U+{v:04X}"
            if verb in "xXbo":
                return ("0x" if "#" in flags and verb == "x" else "") + format(v, verb)
            return bad
        if k in ("slice", "array") and verb == "d":
            return "[" + " ".join(self._verb(Iface(t.elem, x), flags, prec, verb)
                                  for x in (v.items() if k == "slice" else v or [])) + "]"
        if k in ("float64", "float32"):
            if verb in "fF":
                return ("+" if "+" in flags and v >= 0 else "") + f"{v:.{int(prec if prec is not None else 6)}f}"
            if verb == "e":
                return f"{v:.{int(prec if prec is not None else 6)}e}"
            if verb == "g":
                return f"{v:.{int(prec)}g}" if prec else _float(v)
            return bad
        if k == "string" and verb in "xX":
            return v.encode().hex() if verb == "x" else v.encode().hex().upper()
        return bad


def _type_name(t: T) -> str:
    if t is ERR_T:
        return t.name
    if t.name:
        return t.name if t.name in BASIC or "." in t.name or t.name == "error" else "main." + t.name
    if t.kind in ("ptr", "slice"):
        return ("*" if t.kind == "ptr" else "[]") + _type_name(t.elem)
    if t.kind == "map":
        return f"map[{_type_name(t.key)}]{_type_name(t.elem)}"
    return str(t)


def _quote(s: str) -> str:
    return '"' + s.replace("\\", "\\\\").replace('"', '\\"').replace("\n", "\\n").replace("\t", "\\t") + '"'


def _duration(ns: int) -> str:
    if ns == 0:
        return "0s"
    sign, ns = ("-", -ns) if ns < 0 else ("", ns)
    for lim, div, unit in ((10**3, 1, "ns"), (10**6, 10**3, "µs"), (10**9, 10**6, "ms")):
        if ns < lim:
            return f"{sign}{_float(ns / div)}{unit}"
    sec = ns / 10**9
    h, rem = divmod(sec, 3600)
    m, s = divmod(rem, 60)
    out = (f"{int(h)}h" if h else "") + (f"{int(m)}m" if h or m else "")
    return sign + out + _float(round(s, 9)) + "s"
