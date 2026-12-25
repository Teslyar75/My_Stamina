"""Компиляция дерева Go в замыкания Python и запуск программы."""
from __future__ import annotations

import math
import sys
import threading

from . import go_interp as G
from .go_interp import (ANY, BASIC, BOOL, DURATION, ERR_T, ERROR, FLOAT, INT, INTS, NIL, STRING, SYNC, U_BOOL,
                        U_FLOAT, U_INT, U_RUNE, U_STR, VOID, Cell, Chan, ErrVal, Fmt, GoError, GoPanic, Iface, Ptr,
                        Slice, Struct, SyncObj, T, copy_val, default, go_eq, is_bool, is_float, is_int, is_num,
                        is_str, map_key, same, untyped, wrap_int, zero)
from .go_parse import Parser

BRK, CNT, FALL, RET = 1, 2, 3, 4
_STACK_LOCK = threading.Lock()
NOVAL = object()


class E:
    """Выражение: тип, вычислитель и (для констант) значение."""
    __slots__ = ("t", "f", "c", "ok", "ref")

    def __init__(self, t, f, c=NOVAL, ok=None, ref=None) -> None:
        self.t, self.f, self.c = t, f, c
        self.ok = ok            # вариант «v, ok» → (v, ok)
        self.ref = ref          # адресуемость: ref(frame) → (get, set, key)


class Func:
    __slots__ = ("run", "name")

    def __init__(self, run, name="func") -> None:
        self.run, self.name = run, name


class Var:
    __slots__ = ("t", "idx", "used", "line", "ctx", "name", "c", "glob")

    def __init__(self, name, t, idx, line, ctx, c=NOVAL, glob=False) -> None:
        self.name, self.t, self.idx, self.line, self.ctx, self.c, self.glob = name, t, idx, line, ctx, c, glob
        self.used = False


class Ctx:
    """Компилируемая функция: ячейки кадра и захваты внешних переменных."""

    def __init__(self, parent, results, named=()) -> None:
        self.parent, self.results, self.named = parent, results, named
        self.n = 2              # 0 — возвращаемое значение, 1 — список defer
        self.caps: dict = {}    # Var внешней функции → (индекс здесь)

    def slot(self) -> int:
        self.n += 1
        return self.n - 1


def nil_deref():
    raise GoPanic("invalid memory address or nil pointer dereference", runtime=True)


def _check_index(i, n):
    if not 0 <= i < n:
        raise GoPanic(f"index out of range [{i}]" + (f" with length {n}" if i >= 0 else ""), runtime=True)


class Program:
    def __init__(self, src: str) -> None:
        self.s = G.Sched()
        self.fmt = Fmt(self)
        self.tl = threading.local()
        self.scopes: list[dict] = [{}]
        self.globals: list = []
        self.vars: list[Var] = []
        self.ctx: Ctx | None = None
        self.errors: list[tuple[int, str]] = []
        tree = Parser(src).file()
        self.compile(tree)

    # ═══ вспомогательное ═══
    def err(self, ln, msg):
        raise GoError(f"строка {ln}: {msg}")

    def declare(self, name, t, ln, c=NOVAL) -> Var:
        if name != "_" and name in self.scopes[-1]:
            self.err(ln, f"{name} redeclared in this block (имя уже объявлено)")
        glob = self.ctx is None
        if glob:
            idx = len(self.globals)
            self.globals.append(Cell(None))
        else:
            idx = self.ctx.slot()
        v = Var(name, t, idx, ln, self.ctx, c, glob)
        if name != "_":
            self.scopes[-1][name] = v
            if not glob and c is NOVAL:
                self.vars.append(v)
        return v

    def lookup(self, name):
        for sc in reversed(self.scopes):
            if name in sc:
                return sc[name]
        return None

    def cell(self, v: Var):
        """Функция frame → Cell переменной, с захватом из внешних функций."""
        if v.glob:
            c = self.globals[v.idx]
            return lambda f: c
        i = self._slot_of(v, self.ctx)
        return lambda f: f[i]

    def _slot_of(self, v: Var, ctx: Ctx) -> int:
        if v.ctx is ctx:
            return v.idx
        if v not in ctx.caps:
            self._slot_of(v, ctx.parent)      # внешняя функция тоже должна захватить
            ctx.caps[v] = ctx.slot()
        return ctx.caps[v]

    # ═══ типы ═══
    def typ(self, x) -> T:
        k, ln = x[0], x[1]
        if k == "tname":
            name = x[2]
            if "." in name:
                pkg, n = name.split(".")
                self.use_pkg(pkg, ln)
                if pkg == "sync" and n in SYNC:
                    return SYNC[n]
                if name == "time.Duration":
                    return DURATION
                self.err(ln, f"тип {name} в тренажёре недоступен")
            t = self.lookup(name)
            if isinstance(t, T):
                return t
            if name in BASIC:
                return BASIC[name]
            if name == "error":
                return ERROR
            if name == "any":
                return ANY
            self.err(ln, f"undefined: {name}" + (" (это не тип)" if t else ""))
        if k == "tptr":
            return T("ptr", elem=self.typ(x[2]))
        if k == "tslice":
            return T("slice", elem=self.typ(x[2]))
        if k == "tarray":
            if x[2] is None:
                return T("array", elem=self.typ(x[3]), n=None)
            n = self.expr(x[2])
            if n.c is NOVAL or not is_int(n.t):
                self.err(ln, "длина массива должна быть целой константой")
            if not 0 <= n.c <= 100_000:
                self.err(ln, "в тренажёре длина массива — от 0 до 100 000")
            return T("array", elem=self.typ(x[3]), n=n.c)
        if k == "tmap":
            key = self.typ(x[2])
            if key.kind in ("slice", "map", "func"):
                self.err(ln, f"invalid map key type {key}")
            return T("map", key=key, elem=self.typ(x[3]))
        if k == "tchan":
            return T("chan", dir=x[2], elem=self.typ(x[3]))
        if k == "tfunc":
            return self.sig(x[2])
        if k == "tstruct":
            return T("struct", fields=[(n, self.typ(t), emb) for n, t, emb in x[2]])
        meths = {}
        for e in x[3]:
            et = self.typ(e)
            if et.kind != "iface":
                self.err(ln, "ограничения типов в тренажёре не поддерживаются")
            meths.update(et.imeth)
        for n, s in x[2]:
            meths[n] = self.sig(s)
        return T("iface", imeth=dict(sorted(meths.items())))

    def sig(self, s) -> T:
        params, variadic, results = s
        return T("func", params=[self.typ(t) for _, t in params], variadic=variadic,
                 results=[self.typ(t) for _, t in results])

    # ═══ методы ═══
    def find_method(self, t: T, name: str, addressable=False):
        """(Func-держатель, получатель-указатель?, сигнатура, путь встраивания)."""
        ptr = t.kind == "ptr" and not t.methods
        base = t.elem if ptr else t
        if base.kind == "iface":
            if ptr or name not in base.imeth:
                return None
            return (None, False, base.imeth[name], ())
        level = [(base, (), ptr or addressable)]
        for _ in range(4):
            nxt = []
            for b, path, canptr in level:
                m = (b.methods or {}).get(name)
                if m and (canptr or not m[1]):
                    return (m[0], m[1], m[2], path)
                if b.kind == "struct":
                    for fn, ft, emb in b.fields:
                        if emb:
                            isp = ft.kind == "ptr"
                            fb = ft.elem if isp else ft
                            if fb.kind == "iface" and name in fb.imeth:
                                return (None, False, fb.imeth[name], path + (fn,))
                            nxt.append((fb, path + (fn,), isp or canptr))
            level = nxt
        return None

    def call_method(self, v, t: T, name: str, args: list):
        """Вызов метода по значению v типа t (динамически)."""
        while t.kind == "iface":
            if v is None:
                nil_deref()
            v, t = v.v, v.t
        if type(v) is ErrVal:
            return v.msg if name == "Error" else None
        m = self.find_method(t, name, addressable=True)
        if m is None:
            raise GoPanic(f"нет метода {name} у {t}", runtime=True)
        fn, wants_ptr, _, path = m
        cur, ct = v, t
        for p in path:
            st = cur.get() if ct.kind == "ptr" else cur
            sd = ct.elem if ct.kind == "ptr" else ct
            ct = next(ft for n, ft, _ in sd.fields if n == p)
            cur = st.f[p]
        if fn is None:
            return self.call_method(cur, ct, name, args)
        if wants_ptr and ct.kind != "ptr":
            cur = self._ptr_to(cur)
        elif not wants_ptr and ct.kind == "ptr":
            if cur is None:
                nil_deref()
            cur = copy_val(cur.get())
        elif not wants_ptr:
            cur = copy_val(cur)
        return fn.run([cur, *args])

    @staticmethod
    def _ptr_to(obj):
        if type(obj) is Struct:
            def put(v, o=obj):
                o.f = copy_val(v).f
            return Ptr(lambda: obj, put, obj)
        c = Cell(obj)
        return Ptr(lambda: c.v, lambda v: setattr(c, "v", v), c)

    def implements(self, t: T, iface: T):
        """Имя недостающего метода или None."""
        for name, want in iface.imeth.items():
            if t is ERR_T:
                if name != "Error":
                    return name
                continue
            m = self.find_method(t, name)
            if m is None or not same(m[2], want):
                return name
        return None

    # ═══ приведение типов ═══
    def conv(self, e: E, t: T, ln, what="value") -> E:
        """Присваиваемость e к типу t; иначе — ошибка компиляции."""
        et = e.t
        if et.kind == "tuple":
            self.err(ln, f"функция возвращает {len(et.fields)} знач., а нужно одно")
        if t.kind == "iface":
            if et.kind == "nil":
                return E(t, lambda f: None)
            if et.kind == "iface":
                miss = next((n for n in t.imeth if n not in et.imeth), None)
                if miss:
                    self.err(ln, f"{et} does not implement {t} (нет метода {miss})")
                return E(t, e.f)
            dt = default(et)
            miss = self.implements(dt, t)
            if miss:
                extra = ""
                if dt.kind != "ptr" and self.find_method(dt, miss, addressable=True):
                    extra = f": метод {miss} объявлен для *{dt}, передай указатель &"
                self.err(ln, f"{dt} does not implement {t} (missing method {miss}{extra})")
            e = self.conv(e, dt, ln)
            fn = e.f
            return E(t, lambda f: Iface(dt, copy_val(fn(f))))
        if et.kind == "nil":
            if t.kind in ("ptr", "slice", "map", "chan", "func"):
                return E(t, lambda f: None)
            self.err(ln, f"cannot use nil as {t} value")
        if untyped(et):
            if e.c is not NOVAL:
                c = e.c
                if is_int(t) and is_num(et):
                    if c != int(c):
                        self.err(ln, f"cannot use {G._float(float(c))} (untyped float constant) as {t} value (truncated)")
                    c = int(c)
                    if wrap_int(c, t.kind) != c:
                        self.err(ln, f"constant {c} overflows {t}")
                    return E(t, lambda f: c, c)
                if is_float(t) and is_num(et):
                    c = float(c)
                    return E(t, lambda f: c, c)
                if (is_str(t) and is_str(et)) or (is_bool(t) and is_bool(et)):
                    return E(t, lambda f: c, c)
            elif is_bool(t) and is_bool(et) or is_int(t) and is_int(et):
                return E(t, e.f)
            self.err(ln, f"cannot use {what} ({et}{' constant' if e.c is not NOVAL else ''}) as {t} value")
        if same(et, t) or (not (et.name and t.name) and et.kind == t.kind and self._same_under(et, t)) \
                or (et.kind == t.kind == "chan" and et.dir is None and same(et.elem, t.elem)):
            return e if et is t else E(t, e.f, e.c, e.ok, e.ref)
        self.err(ln, f"cannot use {what} (type {et}) as {t} value")

    @staticmethod
    def _same_under(a: T, b: T) -> bool:
        if a.kind in BASIC or a.kind == "string":
            return False
        kw = {s: getattr(a, s) for s in ("elem", "key", "n", "fields", "params", "results", "variadic", "imeth", "dir")}
        kb = {s: getattr(b, s) for s in kw}
        return same(T(a.kind, **kw), T(b.kind, **kb))

    def val(self, x, ln=None) -> E:
        """Выражение-значение (не тип, не пустой вызов)."""
        e = self.expr(x)
        if e.t is VOID or (e.t.kind == "tuple" and not e.t.fields):
            self.err(x[1], "функция ничего не возвращает (used as value)")
        return e

    def rval(self, x, t: T, what="value") -> E:
        e = self.conv(self.val(x), t, x[1], what)
        if t.kind in ("struct", "array"):
            fn = e.f
            return E(t, lambda f: copy_val(fn(f)))
        return e

    # ═══ выражения ═══
    def expr(self, x) -> E:
        return getattr(self, "x_" + x[0])(x)

    def const(self, t, c) -> E:
        return E(t, lambda f: c, c)

    def x_int(self, x):
        return self.const(U_INT, x[2])

    def x_float(self, x):
        return self.const(U_FLOAT, x[2])

    def x_str(self, x):
        return self.const(U_STR, x[2])

    def x_rune(self, x):
        return self.const(U_RUNE, x[2])

    def x_paren(self, x):
        return self.expr(x[2])

    def x_type(self, x):
        self.err(x[1], "здесь нужен не тип, а значение")

    def x_typesw(self, x):
        self.err(x[1], "x.(type) можно писать только в switch")

    def x_name(self, x):
        name, ln = x[2], x[1]
        if name == "_":
            self.err(ln, "cannot use _ as value")
        v = self.lookup(name)
        if v is None:
            if name in ("true", "false"):
                return self.const(U_BOOL, name == "true")
            if name == "nil":
                return E(NIL, lambda f: None)
            if name == "iota" and self.iota is not None:
                return self.const(U_INT, self.iota)
            if name in BUILTINS:
                self.err(ln, f"{name} нужно вызвать: {name}(...)")
            if name in PACKAGES:
                self.err(ln, f'undefined: {name} (пакет не импортирован: добавь import "{name}")')
            self.err(ln, f"undefined: {name}")
        if isinstance(v, T):
            self.err(ln, f"{name} — это тип, а не значение")
        if isinstance(v, str):
            self.err(ln, f"use of package {v} without selector")
        v.used = True
        if v.c is not NOVAL:
            return self.const(v.t, v.c)
        cell = self.cell(v)
        if v.glob:
            c = self.globals[v.idx]
            get = lambda f: c.v
        else:
            i = self._slot_of(v, self.ctx)
            get = lambda f: f[i].v
        return E(v.t, get, ref=lambda f: self._cell_ref(cell(f)))

    iota = None

    @staticmethod
    def _cell_ref(c: Cell):
        if type(c.v) is Struct:
            obj = c.v
            return (lambda: c.v), (lambda v: setattr(obj, "f", v.f)), obj
        return (lambda: c.v), (lambda v: setattr(c, "v", v)), c

    def x_funclit(self, x):
        t = self.sig(x[2])
        make = self.func_body(x[2], t, x[3], x[4], None)
        return E(t, make)

    def func_body(self, sig, t: T, body, end_line, recv, name="func"):
        """Скомпилировать тело. Возвращает frame → Func (с захватом переменных)."""
        params, _, results = sig
        outer = self.ctx
        ctx = self.ctx = Ctx(outer, t.results)
        self.scopes.append({})
        slots = []
        if recv:
            slots.append(self.declare(recv[0] or "_", recv[1], end_line).idx)
        for (n, _), pt in zip(params, t.params):
            slots.append(self.declare(n or "_", pt, end_line).idx)
        for v in self.scopes[-1].values():
            v.used = True
        named = []
        if results and results[0][0]:
            for (n, _), rt in zip(results, t.results):
                v = self.declare(n, rt, end_line)
                v.used = True
                named.append((v.idx, rt))
        ctx.named = [i for i, _ in named]
        code = self.block_code(body, scope=False)
        if t.results and not self.terminates(body):
            self.err(end_line, "missing return (функция должна вернуть значение)")
        self.scopes.pop()
        self.ctx = outer
        caps = [(self._slot_of(v, outer) if not v.glob else None, i) for v, i in ctx.caps.items()]
        size = ctx.n
        nres = len(t.results)
        sched, tl = self.s, self.tl

        def make(outer_f):
            cells = [(i, outer_f[o]) for o, i in caps]

            def run(args):
                sched.tick()
                f = [None] * size
                for i, c in cells:
                    f[i] = c
                for i, a in zip(slots, args):
                    f[i] = Cell(a)
                for i, rt in named:
                    f[i] = Cell(zero(rt))
                try:
                    code(f)
                except GoPanic as p:
                    if f[1] is None or p.runtime == "fatal":
                        raise
                    self.run_defers(f, p, tl)
                    if not named:
                        f[0] = tuple(zero(r) for r in t.results) if nres > 1 else zero(t.results[0]) if nres else None
                else:
                    if f[1]:
                        self.run_defers(f, None, tl)
                if named:
                    return f[named[0][0]].v if nres == 1 else tuple(f[i].v for i, _ in named)
                return f[0]
            return Func(run, name)
        return make

    @staticmethod
    def run_defers(f, panic, tl):
        """Отложенные вызовы в обратном порядке; recover() гасит панику."""
        box = [panic]
        prev = getattr(tl, "panic", None)
        while f[1]:
            call = f[1].pop()
            tl.panic = box
            try:
                call()
            except GoPanic as p2:
                box[0] = p2
            finally:
                tl.panic = prev
        if box[0] is not None:
            raise box[0]

    def terminates(self, body) -> bool:
        if not body:
            return False
        s = body[-1]
        k = s[0]
        if k == "return":
            return True
        if k == "block":
            return self.terminates(s[2])
        if k == "if":
            return s[5] is not None and self.terminates(s[4]) and self.terminates(s[5])
        if k == "for":
            return s[3] is None and not self._has_break(s[5])
        if k in ("switch", "typeswitch"):
            cases = s[-1]
            return any(v is None for _, v, _ in cases) and all(
                (self.terminates(b) or (b and b[-1][0] == "fallthrough")) and not self._has_break(b) for _, _, b in cases)
        if k == "select":
            return all(self.terminates(b) and not self._has_break(b) for _, _, b in s[2])
        if k == "expr" and s[2][0] == "call":
            fn = s[2][2]
            return fn[0] == "name" and fn[2] == "panic" or fn[0] == "sel" and fn[2][0] == "name" \
                and fn[2][2] == "os" and fn[3] == "Exit"
        return False

    def _has_break(self, body) -> bool:
        for s in body:
            if s[0] == "break":
                return True
            if s[0] == "block" and self._has_break(s[2]):
                return True
            if s[0] == "if" and (self._has_break(s[4]) or self._has_break(s[5] or [])):
                return True
        return False

    # -- операции
    def x_un(self, x):
        op, e, ln = x[2], self.val(x[3]), x[1]
        fn, t = e.f, e.t
        if op == "!":
            if not is_bool(t):
                self.err(ln, f"operator ! not defined on {t}")
            return self.const(t, not e.c) if e.c is not NOVAL else E(t, lambda f: not fn(f))
        if not is_num(t) or (op == "^" and not is_int(t)):
            self.err(ln, f"operator {op} not defined on {t}")
        if op == "+":
            return e
        if e.c is not NOVAL:
            return self.const(t, -e.c if op == "-" else ~e.c)
        if is_float(t):
            return E(t, lambda f: -fn(f))
        k = t.kind
        return E(t, (lambda f: wrap_int(-fn(f), k)) if op == "-" else (lambda f: wrap_int(~fn(f), k)))

    def x_bin(self, x):
        return self.binary(x[2], self.val(x[3]), self.val(x[4]), x[1])

    def binary(self, op, a: E, b: E, ln) -> E:
        if op in ("<<", ">>"):
            return self.shift(op, a, b, ln)
        for e in (a, b):
            if e.t.kind == "tuple":
                self.err(ln, "функция возвращает несколько значений — сначала присвой их переменным")
        # общий тип
        if untyped(a.t) and untyped(b.t):
            if is_num(a.t) and is_num(b.t):
                order = ("untyped-int", "untyped-rune", "untyped-float")
                t = max(a.t, b.t, key=lambda q: order.index(q.kind))
            elif a.t.kind == b.t.kind:
                t = a.t
            else:
                self.err(ln, f"invalid operation: mismatched types {a.t} and {b.t}")
        elif untyped(a.t) or a.t.kind == "nil":
            a, t = self.conv(a, b.t, ln), b.t
        elif untyped(b.t) or b.t.kind == "nil":
            b, t = self.conv(b, a.t, ln), a.t
        elif same(a.t, b.t):
            t = a.t
        elif op in ("==", "!=") and "iface" in (a.t.kind, b.t.kind):
            t = a.t if a.t.kind == "iface" else b.t
            a, b = self.conv(a, t, ln), self.conv(b, t, ln)
        else:
            self.err(ln, f"invalid operation: mismatched types {a.t} and {b.t} (приведи к одному типу явно)")
        fa, fb = a.f, b.f
        const = a.c is not NOVAL and b.c is not NOVAL
        if op in ("&&", "||"):
            if not is_bool(t):
                self.err(ln, f"operator {op} not defined on {t}")
            if const:
                return self.const(t, (a.c and b.c) if op == "&&" else (a.c or b.c))
            return E(t, (lambda f: fa(f) and fb(f)) if op == "&&" else (lambda f: fa(f) or fb(f)))
        if op in ("==", "!="):
            if t.kind in ("slice", "map", "func") and "nil" not in (a.t.kind, b.t.kind) \
                    and not self._nilish(a, b):
                self.err(ln, f"invalid operation: {t.kind} can only be compared to nil")
            if const:
                return self.const(U_BOOL, (a.c == b.c) == (op == "=="))
            if t.kind in INTS or t.kind in ("string", "bool", "float64", "float32"):
                return E(U_BOOL, (lambda f: fa(f) == fb(f)) if op == "==" else (lambda f: fa(f) != fb(f)))
            return E(U_BOOL, (lambda f: go_eq(fa(f), fb(f))) if op == "==" else (lambda f: not go_eq(fa(f), fb(f))))
        if op in ("<", "<=", ">", ">="):
            if not (is_num(t) or is_str(t)):
                self.err(ln, f"operator {op} not defined on {t}")
            fn = {"<": lambda p, q: p < q, "<=": lambda p, q: p <= q,
                  ">": lambda p, q: p > q, ">=": lambda p, q: p >= q}[op]
            if const:
                return self.const(U_BOOL, fn(a.c, b.c))
            return E(U_BOOL, {"<": lambda f: fa(f) < fb(f), "<=": lambda f: fa(f) <= fb(f),
                              ">": lambda f: fa(f) > fb(f), ">=": lambda f: fa(f) >= fb(f)}[op])
        if op == "+" and is_str(t):
            if const:
                return self.const(t, a.c + b.c)

            def join(f):
                s = fa(f) + fb(f)
                if len(s) > 64:
                    self.s.alloc(len(s))
                return s
            return E(t, join)
        if not is_num(t) or (op in ("%", "&", "|", "^", "&^") and not is_int(t)):
            self.err(ln, f"operator {op} not defined on {t}")
        if op in ("/", "%") and b.c is not NOVAL and b.c == 0 and is_int(t):
            self.err(ln, "invalid operation: division by zero")
        if const:
            c = self.arith(op, a.c, b.c, is_int(t))
            if t.kind in INTS and wrap_int(c, t.kind) != c:
                self.err(ln, f"constant {c} overflows {t}")
            return self.const(t, c)
        if is_float(t):
            if op == "+":
                return E(t, lambda f: fa(f) + fb(f))
            if op == "-":
                return E(t, lambda f: fa(f) - fb(f))
            if op == "*":
                return E(t, lambda f: fa(f) * fb(f))
            return E(t, lambda f: self.arith("/", fa(f), fb(f), False))
        k = t.kind
        if op == "+":
            return E(t, lambda f: wrap_int(fa(f) + fb(f), k))
        if op == "-":
            return E(t, lambda f: wrap_int(fa(f) - fb(f), k))
        if op == "*":
            return E(t, lambda f: wrap_int(fa(f) * fb(f), k))
        return E(t, lambda f: wrap_int(self.arith(op, fa(f), fb(f), True), k))

    @staticmethod
    def _nilish(a: E, b: E) -> bool:
        return a.ref is None and a.c is NOVAL and a.f(None) is None if a.f.__name__ == "<lambda>" and not a.f.__closure__ \
            else b.ref is None and not b.f.__closure__

    @staticmethod
    def arith(op, a, b, ints):
        if op == "+":
            return a + b
        if op == "-":
            return a - b
        if op == "*":
            return a * b
        if op in ("/", "%"):
            if ints:
                if b == 0:
                    raise GoPanic("integer divide by zero", runtime=True)
                q = abs(a) // abs(b)
                q = q if (a < 0) == (b < 0) else -q
                return q if op == "/" else a - q * b
            if b == 0:
                return math.nan if a == 0 or a != a else math.copysign(math.inf, a) * math.copysign(1, b)
            return a / b
        return {"&": a & b, "|": a | b, "^": a ^ b, "&^": a & ~b}[op]

    def shift(self, op, a, b, ln):
        if not is_int(a.t) and not (a.c is not NOVAL and a.c == int(a.c)):
            self.err(ln, f"сдвиг не определён для {a.t}")
        if not is_int(b.t):
            self.err(ln, "величина сдвига должна быть целой")
        if a.c is not NOVAL and b.c is not NOVAL:
            if b.c > 512 or b.c < 0:
                self.err(ln, "недопустимая величина сдвига")
            c = int(a.c) << b.c if op == "<<" else int(a.c) >> b.c
            return self.const(a.t, c)
        if untyped(a.t):
            a = self.conv(a, INT, ln)
        fa, fb, k = a.f, b.f, a.t.kind

        def go(f):
            n = fb(f)
            if n < 0:
                raise GoPanic("negative shift amount", runtime=True)
            return wrap_int(fa(f) << min(n, 64), k) if op == "<<" else fa(f) >> min(n, 64)
        return E(a.t, go)

    def x_addr(self, x):
        inner = x[2]
        while inner[0] == "paren":
            inner = inner[2]
        if inner[0] == "complit":
            e = self.expr(inner)
            fn = e.f
            return E(T("ptr", elem=e.t), lambda f: self._ptr_to(fn(f)))
        e = self.val(inner)
        if e.ref is None:
            self.err(x[1], "cannot take address (у значения нет адреса)")
        ref = e.ref
        return E(T("ptr", elem=e.t), lambda f: Ptr(*ref(f)))

    def x_deref(self, x):
        e = self.val(x[2])
        if e.t.kind != "ptr":
            self.err(x[1], f"invalid operation: cannot indirect (type {e.t} — не указатель)")
        fn = e.f

        def get(f):
            p = fn(f)
            return nil_deref() if p is None else p.get()

        def ref(f):
            p = fn(f)
            if p is None:
                nil_deref()
            return p.get, p.set, p.key
        return E(e.t.elem, get, ref=ref)

    def x_recv(self, x):
        e = self.val(x[2])
        if e.t.kind != "chan" or e.t.dir == "send":
            self.err(x[1], f"invalid operation: cannot receive from {e.t}")
        fn, elem = e.f, e.t.elem

        def pair(f):
            ch = fn(f)
            if ch is None:
                self.s.park()
            v, ok = ch.recv()
            return (v if ok else zero(elem)), ok
        return E(elem, lambda f: pair(f)[0], ok=pair)

    def use_pkg(self, name, ln):
        v = self.lookup(name)
        if not isinstance(v, str):
            self.err(ln, f'undefined: {name}' + (f' (добавь import "{name}")' if name in PACKAGES else ""))
        self.used_pkgs.add(name)

    def x_sel(self, x):
        ln, name = x[1], x[3]
        if x[2][0] == "name" and isinstance(self.lookup(x[2][2]), str):
            pkg = x[2][2]
            self.use_pkg(pkg, ln)
            c = PKG_CONST.get(f"{pkg}.{name}")
            if c is None:
                self.err(ln, f"undefined: {pkg}.{name} (в тренажёре этого нет)")
            return self.const(*c)
        if x[2][0] == "name" and x[2][2] in PACKAGES and self.lookup(x[2][2]) is None:
            self.err(ln, f'undefined: {x[2][2]} (добавь import "{x[2][2]}")')
        e = self.val(x[2])
        fld = self.field(e, name)
        if fld:
            return fld
        m = self.find_method(e.t, name, addressable=e.ref is not None)
        if m:
            call = self.bind(e, m, name, ln)
            return E(m[2], lambda f: Func(call(f), name))
        if e.t.kind != "ptr" and self.find_method(e.t, name, addressable=True):
            self.err(ln, f"cannot call pointer method {name} on {e.t}")
        self.err(ln, f"{e.t} has no field or method {name}")

    def field(self, e: E, name: str) -> E | None:
        """Поле структуры, в том числе через указатель и встраивание."""
        t = e.t
        st = t.elem if t.kind == "ptr" else t
        if st.kind != "struct":
            return None
        level = [(st, ())]
        path = ft = None
        for _ in range(4):
            nxt = []
            for s, p in level:
                for n, typ_, emb in s.fields:
                    if n == name:
                        path, ft = p, typ_
                        break
                    if emb:
                        inner = typ_.elem if typ_.kind == "ptr" else typ_
                        if inner.kind == "struct":
                            nxt.append((inner, p + (n,)))
                if ft:
                    break
            if ft:
                break
            level = nxt
        if ft is None:
            return None
        fn = e.f
        isptr = t.kind == "ptr"

        def owner(f):
            o = fn(f)
            if isptr:
                if o is None:
                    nil_deref()
                o = o.get()
            for p in path:
                o = o.f[p]
                if type(o) is Ptr:
                    o = o.get()
                elif o is None:
                    nil_deref()
            return o

        def ref(f):
            o = owner(f)
            cur = o.f[name]
            if type(cur) is Struct:
                return (lambda: o.f[name]), (lambda v: setattr(cur, "f", v.f)), cur
            return (lambda: o.f[name]), (lambda v: o.f.__setitem__(name, v)), (o, name)
        return E(ft, lambda f: owner(f).f[name], ref=ref if isptr or e.ref is not None else None)

    def bind(self, e: E, m, name, ln):
        """frame → функция args → результат: метод с уже вычисленным получателем."""
        fn, wants_ptr, _, path = m
        if fn is not None and not path:
            hold = fn
            if wants_ptr and e.t.kind != "ptr":
                ref = e.ref

                def go(f):
                    p = Ptr(*ref(f))
                    return lambda args: hold.run([p, *args])
                return go
            src = e.f
            if not wants_ptr and e.t.kind == "ptr":
                def go2(f):
                    p = src(f)
                    if p is None:
                        nil_deref()
                    v = copy_val(p.get())
                    return lambda args: hold.run([v, *args])
                return go2

            def go3(f):
                v = copy_val(src(f)) if not wants_ptr else src(f)
                return lambda args: hold.run([v, *args])
            return go3
        src, t = e.f, e.t

        def dyn(f):
            v = src(f)
            if v is None and t.kind == "iface":
                nil_deref()
            return lambda args: self.call_method(v, t, name, args)
        return dyn

    def x_index(self, x):
        ln = x[1]
        e = self.val(x[2])
        t = e.t
        if t.kind == "ptr" and t.elem.kind == "array":
            e, t = self.x_deref(("deref", ln, x[2])), t.elem
        fa = e.f
        if t.kind == "map":
            key = self.conv(self.val(x[3]), t.key, ln, "ключ").f
            elem = t.elem

            def pair(f):
                m, k = fa(f), key(f)
                hit = m.get(map_key(k)) if m else None
                return (zero(elem), False) if hit is None else (hit[1], True)

            def ref(f):
                m, k = fa(f), key(f)

                def put(v):
                    if m is None:
                        raise GoPanic("assignment to entry in nil map", runtime="plain")
                    m[map_key(k)] = (k, v)

                def cur():
                    hit = m.get(map_key(k)) if m else None
                    return zero(elem) if hit is None else hit[1]
                return cur, put, (id(m), "map")
            r = E(elem, lambda f: pair(f)[0], ok=pair)
            r.ok = pair
            self.map_refs[id(r)] = (r, ref)
            return r
        idx = self.val(x[3])
        if not is_int(idx.t) and not (idx.c is not NOVAL and is_num(idx.t)):
            self.err(ln, f"invalid argument: index (type {idx.t}) must be integer")
        idx = self.conv(idx, INT, ln) if untyped(idx.t) else idx
        fi = idx.f
        if idx.c is not NOVAL and (idx.c < 0 or t.kind == "array" and t.n is not None and idx.c >= t.n):
            self.err(ln, f"invalid argument: index {idx.c} out of bounds [0:{t.n}]")
        if is_str(t):
            def byte(f):
                b, i = fa(f).encode(), fi(f)
                _check_index(i, len(b))
                return b[i]
            return E(BASIC["uint8"], byte)
        if t.kind == "slice":
            def get(f):
                s, i = fa(f), fi(f)
                if s is None or not 0 <= i < s.len:
                    _check_index(i, s.len if s else 0)
                return s.arr[s.off + i]

            def loc(f):
                s, i = fa(f), fi(f)
                _check_index(i, s.len if s else 0)
                return s.arr, s.off + i
        elif t.kind == "array":
            def loc(f):
                a, i = fa(f), fi(f)
                _check_index(i, len(a))
                return a, i

            def get(f):
                a, i = loc(f)
                return a[i]
        else:
            self.err(ln, f"invalid operation: cannot index (type {t})")

        def ref2(f):
            a, i = loc(f)
            cur = a[i]
            if type(cur) is Struct:
                return (lambda: a[i]), (lambda v: setattr(cur, "f", v.f)), cur
            return (lambda: a[i]), (lambda v: a.__setitem__(i, v)), (id(a), i)
        return E(t.elem, get, ref=ref2 if t.kind == "slice" or e.ref is not None else None)

    def x_slice(self, x):
        ln = x[1]
        e = self.val(x[2])
        t = e.t
        parts = [None if p is None else self.conv(self.val(p), INT, ln, "индекс").f for p in x[3:6]]
        lo, hi, mx = parts
        fa = e.f

        def bounds(f, n, cap):
            a = lo(f) if lo else 0
            b = hi(f) if hi else n
            c = mx(f) if mx else cap
            if not 0 <= b <= cap or c > cap:
                raise GoPanic(f"slice bounds out of range [:{b}] with capacity {cap}", runtime=True)
            if not 0 <= a <= b:
                raise GoPanic(f"slice bounds out of range [{a}:{b}]", runtime=True)
            return a, b, c
        if is_str(t):
            def cut(f):
                s = fa(f)
                raw = s.encode()
                a, b, _ = bounds(f, len(raw), len(raw))
                return raw[a:b].decode("utf-8", "replace")
            return E(default(t), cut)
        if t.kind == "array" or t.kind == "ptr" and t.elem.kind == "array":
            isp = t.kind == "ptr"
            at = t.elem if isp else t

            def sl(f):
                arr = fa(f).get() if isp else fa(f)
                a, b, c = bounds(f, len(arr), len(arr))
                return Slice(arr, a, b - a, c - a)
            return E(T("slice", elem=at.elem), sl)
        if t.kind != "slice":
            self.err(ln, f"cannot slice (type {t})")

        def sl2(f):
            s = fa(f)
            a, b, c = bounds(f, s.len if s else 0, s.cap if s else 0)
            return None if s is None else Slice(s.arr, s.off + a, b - a, c - a)
        return E(t, sl2)

    def x_assert(self, x):
        ln = x[1]
        e, t = self.val(x[2]), self.typ(x[3])
        if e.t.kind != "iface":
            self.err(ln, f"invalid operation: {e.t} is not an interface")
        if t.kind != "iface" and self.implements(t, e.t):
            self.err(ln, f"impossible type assertion: {t} does not implement {e.t}")
        fn, src = e.f, e.t
        test = self.type_test(t)

        def pair(f):
            v = fn(f)
            return ((v if t.kind == "iface" else v.v), True) if test(v) else (zero(t), False)

        def must(f):
            v = fn(f)
            if not test(v):
                have = "nil" if v is None else G._type_name(v.t)
                raise GoPanic(f"interface conversion: {'interface {}' if not src.imeth else src} is {have}, not {G._type_name(t)}",
                              runtime="plain")
            return v if t.kind == "iface" else v.v
        return E(t, must, ok=pair)

    def type_test(self, t: T | None):
        if t is None:
            return lambda v: v is None
        if t.kind == "iface":
            return lambda v: v is not None and self.implements(v.t, t) is None
        return lambda v: v is not None and same(v.t, t)

    def x_complit(self, x, hint: T | None = None):
        ln, items = x[1], x[3]
        t = self.typ(x[2]) if x[2] is not None else hint
        if t is None:
            self.err(ln, "у литерала не указан тип")
        ptr = t.kind == "ptr" and x[2] is None
        if ptr:
            t = t.elem

        def sub(v, et):
            if v[0] == "complit" and v[2] is None:
                e = self.x_complit(v, et)
            else:
                e = self.val(v)
            return self.conv(e, et, v[1]).f
        if t.kind == "struct":
            vals = []
            if items and items[0][0] is not None:
                byname = {n: ft for n, ft, _ in t.fields}
                for key, v in items:
                    if key is None or key[0] != "name":
                        self.err(ln, "mixture of field:value and value elements in struct literal")
                    if key[2] not in byname:
                        self.err(key[1], f"unknown field {key[2]} in struct literal of type {t}")
                    vals.append((key[2], sub(v, byname[key[2]])))
            elif items:
                if len(items) != len(t.fields):
                    self.err(ln, f"too {'few' if len(items) < len(t.fields) else 'many'} values in struct literal of type {t}")
                vals = [(n, sub(v, ft)) for (n, ft, _), (_, v) in zip(t.fields, items)]

            def mk(f):
                s = zero(t)
                for n, fn in vals:
                    s.f[n] = copy_val(fn(f))
                return s
        elif t.kind in ("slice", "array"):
            seq, pos, top = [], 0, 0
            for key, v in items:
                if key is not None:
                    k = self.expr(key)
                    if k.c is NOVAL:
                        self.err(ln, "индекс в литерале должен быть константой")
                    pos = k.c
                seq.append((pos, sub(v, t.elem)))
                pos += 1
                top = max(top, pos)
            if t.kind == "array":
                if t.n is None:
                    t = T("array", elem=t.elem, n=top)
                if top > t.n:
                    self.err(ln, f"index {top - 1} out of bounds [0:{t.n}]")
            size = t.n if t.kind == "array" else top
            isarr, elem = t.kind == "array", t.elem
            dense = len(seq) == size

            def mk(f):
                if dense:
                    arr = [copy_val(fn(f)) for _, fn in seq]
                else:
                    arr = [zero(elem) for _ in range(size)]
                    for i, fn in seq:
                        arr[i] = copy_val(fn(f))
                return arr if isarr else Slice(arr)
        elif t.kind == "map":
            pairs = []
            for key, v in items:
                if key is None:
                    self.err(ln, "missing key in map literal")
                kf = self.conv(self.x_complit(key, t.key) if key[0] == "complit" and key[2] is None else self.val(key),
                               t.key, ln, "ключ")
                if kf.c is not NOVAL and any(kf.c == c for c, _, _ in pairs if c is not NOVAL):
                    self.err(ln, f"duplicate key {G._quote(kf.c) if isinstance(kf.c, str) else kf.c} in map literal")
                pairs.append((kf.c, kf.f, sub(v, t.elem)))

            def mk(f):
                m = {}
                for _, kf, vf in pairs:
                    k = kf(f)
                    m[map_key(k)] = (k, copy_val(vf(f)))
                return m
        else:
            self.err(ln, f"invalid composite literal type {t}")
        if ptr:
            return E(T("ptr", elem=t), lambda f: self._ptr_to(mk(f)))
        return E(t, mk)

    # -- вызовы
    def as_type(self, x) -> T | None:
        if x[0] == "paren":
            return self.as_type(x[2])
        if x[0] == "type":
            return self.typ(x[2])
        if x[0] == "deref":
            inner = self.as_type(x[2])
            return T("ptr", elem=inner) if inner else None
        if x[0] == "name":
            v = self.lookup(x[2])
            if isinstance(v, T):
                return v
            if v is None and (x[2] in BASIC or x[2] in ("error", "any")):
                return self.typ(("tname", x[1], x[2]))
        if x[0] == "sel" and x[2][0] == "name" and f"{x[2][2]}.{x[3]}" == "time.Duration":
            return self.typ(("tname", x[1], "time.Duration"))
        return None

    def x_call(self, x):
        ln, fx, args, spread = x[1:]
        t = self.as_type(fx)
        if t is not None:
            if len(args) != 1:
                self.err(ln, f"приведение {t}(x) принимает одно значение")
            return self.convert(self.val(args[0]), t, ln)
        if fx[0] == "name" and self.lookup(fx[2]) is None and fx[2] in BUILTINS:
            return getattr(self, "b_" + fx[2])(ln, args, spread)
        if fx[0] == "sel" and fx[2][0] == "name" and isinstance(self.lookup(fx[2][2]), str):
            pkg, name = fx[2][2], fx[3]
            self.use_pkg(pkg, ln)
            spec = PKG_FUNCS.get(f"{pkg}.{name}")
            if spec is None:
                self.err(ln, f"undefined: {pkg}.{name} (в тренажёре этой функции нет)")
            sig, impl = spec
            if sig is None:
                return impl(self, ln, args)
            fs = self.call_args(sig, args, spread, ln, f"{pkg}.{name}")
            return E(self.result_t(sig), lambda f: impl(self, *[a(f) for a in fs]))
        if fx[0] == "sel":
            e = self.val(fx[2]) if not (fx[2][0] == "name" and fx[2][2] in PACKAGES and self.lookup(fx[2][2]) is None) else None
            if e is not None:
                if e.t.kind == "sync" or e.t.kind == "ptr" and e.t.elem.kind == "sync":
                    return self.sync_call(e, fx[3], args, ln)
                if self.field(e, fx[3]) is None:
                    sync = self._embedded_sync(e, fx[3])
                    if sync:
                        return self.sync_call(sync, fx[3], args, ln)
                    m = self.find_method(e.t, fx[3], addressable=e.ref is not None)
                    if e.t is DURATION and fx[3] in ("Seconds", "Milliseconds", "String"):
                        fn = e.f
                        return {"Seconds": E(FLOAT, lambda f: fn(f) / 1e9),
                                "Milliseconds": E(BASIC["int64"], lambda f: fn(f) // 10**6),
                                "String": E(STRING, lambda f: G._duration(fn(f)))}[fx[3]]
                    if m:
                        bound = self.bind(e, m, fx[3], ln)
                        fs = self.call_args(m[2], args, spread, ln, fx[3])
                        return E(self.result_t(m[2]), lambda f: bound(f)([a(f) for a in fs]))
        fe = self.val(fx)
        if fe.t.kind != "func":
            self.err(ln, f"invalid operation: cannot call non-function (type {fe.t})")
        fs = self.call_args(fe.t, args, spread, ln, fx[2] if fx[0] == "name" else "функции")
        fn = fe.f

        def go(f):
            target = fn(f)
            vals = [a(f) for a in fs]
            if target is None:
                nil_deref()
            return target.run(vals)
        return E(self.result_t(fe.t), go)

    @staticmethod
    def result_t(sig: T) -> T:
        if not sig.results:
            return VOID
        return sig.results[0] if len(sig.results) == 1 else T("tuple", fields=sig.results)

    def call_args(self, sig: T, args, spread, ln, name) -> list:
        """Проверить и подготовить аргументы; f(g()) с несколькими результатами — тоже."""
        params = sig.params
        if len(args) == 1 and len(params) != 1 or len(args) == 1 and sig.variadic and not spread:
            e = self.val(args[0])
            if e.t.kind == "tuple":
                box: list = [None]
                n = len(e.t.fields)

                def part(i):
                    def get(f):
                        if i == 0:
                            box[0] = e.f(f)
                        return box[0][i]
                    return E(e.t.fields[i], get)
                es = [part(i) for i in range(n)]
                return self._bind_args(sig, es, [args[0][1]] * n, False, ln, name)
            es = [e]
        else:
            es = [self.val(a) for a in args]
        return self._bind_args(sig, es, [a[1] for a in args], spread, ln, name)

    def _bind_args(self, sig, es, lines, spread, ln, name) -> list:
        params = sig.params
        need = len(params) - (1 if sig.variadic else 0)
        if len(es) < need or (not sig.variadic and len(es) > need) or (spread and len(es) != len(params)):
            word = "not enough" if len(es) < len(params) else "too many"
            self.err(ln, f"{word} arguments in call to {name}: передано {len(es)}, нужно {need}{'+' if sig.variadic else ''}")
        out = []
        for i, (e, l2) in enumerate(zip(es, lines)):
            if i >= need and not spread:
                break
            t = params[i]
            fn = self.conv(e, t, l2, "аргумент").f
            out.append((lambda f, fn=fn: copy_val(fn(f))) if t.kind in ("struct", "array") else fn)
        if sig.variadic and not spread:
            elem = params[-1].elem
            rest = [self.conv(e, elem, l2, "аргумент").f for e, l2 in zip(es[need:], lines[need:])]
            out.append(lambda f: Slice([copy_val(r(f)) for r in rest]) if rest else None)
        return out

    def convert(self, e: E, t: T, ln) -> E:
        """Явное приведение T(x)."""
        fn, s = e.f, e.t
        if e.c is not NOVAL and (is_num(s) and is_num(t) or is_str(s) and is_str(t) or is_bool(s) and is_bool(t)):
            c = e.c
            if is_int(t) and not isinstance(c, int):
                if c != int(c):
                    self.err(ln, f"cannot convert {G._float(float(c))} (untyped float constant) to type {t} (truncated)")
                c = int(c)
            if is_int(t) and wrap_int(c, t.kind) != c:
                self.err(ln, f"cannot convert {c} to type {t} (constant overflows)")
            return self.const(t, float(c) if is_float(t) else c)
        s2 = default(s)
        if is_int(s2) and is_int(t):
            k = t.kind
            return E(t, lambda f: wrap_int(fn(f), k))
        if is_int(s2) and is_float(t):
            return E(t, lambda f: float(fn(f)))
        if is_float(s2) and is_int(t):
            k = t.kind

            def trunc(f):
                v = fn(f)
                return wrap_int(int(v), k) if math.isfinite(v) else -(1 << 63)
            return E(t, trunc)
        if is_float(s2) and is_float(t):
            return E(t, fn)
        if is_str(t):
            if is_int(s2):
                return E(t, lambda f: chr(fn(f)) if 0 <= fn(f) < 0x110000 else "\ufffd")
            if is_str(s2):
                return E(t, fn)
            if s2.kind == "slice" and s2.elem.kind == "uint8":
                return E(t, lambda f: bytes(fn(f).items()).decode("utf-8", "replace") if fn(f) else "")
            if s2.kind == "slice" and s2.elem.kind == "int32":
                return E(t, lambda f: "".join(map(chr, fn(f).items())) if fn(f) else "")
        if t.kind == "slice" and is_str(s2):
            if t.elem.kind == "uint8":
                return E(t, lambda f: Slice(list(fn(f).encode())))
            if t.elem.kind == "int32":
                return E(t, lambda f: Slice([ord(c) for c in fn(f)]))
        if s2.kind == t.kind and t.kind not in ("iface",) and self._same_under(s2, t):
            def re_t(f):
                v = copy_val(fn(f))
                if type(v) is Struct:
                    v.t = t
                return v
            return E(t, re_t)
        if s2.kind == t.kind and is_bool(t):
            return E(t, fn)
        if t.kind == "iface" or s.kind == "nil" or same(s2, t):
            return self.conv(e, t, ln)
        self.err(ln, f"cannot convert (type {s2}) to type {t}")

    # -- встроенные функции
    def _n(self, args, lo, hi, name, ln):
        if not lo <= len(args) <= hi:
            self.err(ln, f"неверное число аргументов {name}")

    def b_len(self, ln, args, _s, cap=False):
        self._n(args, 1, 1, "cap" if cap else "len", ln)
        e = self.val(args[0])
        t, fn = e.t, e.f
        if is_str(t) and not cap:
            if e.c is not NOVAL:
                return self.const(INT, len(e.c.encode()))
            return E(INT, lambda f: len(s) if (s := fn(f)).isascii() else len(s.encode()))
        if t.kind == "slice":
            return E(INT, (lambda f: s.cap if (s := fn(f)) else 0) if cap else (lambda f: s.len if (s := fn(f)) else 0))
        if t.kind == "array":
            return self.const(INT, t.n)
        if t.kind == "map" and not cap:
            return E(INT, lambda f: len(fn(f) or ()))
        if t.kind == "chan":
            return E(INT, lambda f: fn(f).cap if cap else len(fn(f).buf))
        self.err(ln, f"invalid argument (type {t}) for built-in {'cap' if cap else 'len'}")

    def b_cap(self, ln, args, s):
        return self.b_len(ln, args, s, cap=True)

    def b_append(self, ln, args, spread):
        if not args:
            self.err(ln, "not enough arguments for append")
        base = self.val(args[0])
        t = base.t
        if t.kind != "slice":
            self.err(ln, f"invalid argument: append к {t} — первым идёт срез")
        fb = base.f
        if spread:
            more = self.val(args[1])
            if is_str(more.t) and t.elem.kind == "uint8":
                fm = lambda f: list(more.f(f).encode())
            else:
                fe = self.conv(more, t, ln).f
                fm = lambda f: [copy_val(v) for v in s.items()] if (s := fe(f)) else []
        else:
            fs = [self.conv(self.val(a), t.elem, a[1]).f for a in args[1:]]
            fm = lambda f: [copy_val(fn(f)) for fn in fs]
        elem = t.elem

        def go(f):
            s, new = fb(f), fm(f)
            if s is None:
                s = Slice([], 0, 0, 0)
                if not new:
                    return None
            n = s.len + len(new)
            if n <= s.cap:                       # место есть — пишем в тот же массив
                a = s.off + s.len
                s.arr[a:a + len(new)] = new
                return Slice(s.arr, s.off, n, s.cap)
            cap = s.cap
            cap = n if n > 2 * cap else (2 * cap if cap < 256 else cap + (cap + 768) // 4)
            if elem.kind in ("int", "float64", "int64", "ptr") and n > 2 * s.cap and cap % 2 and cap > 1:
                cap += 1                         # размерные классы аллокатора Go для 8-байтных
            if cap > 1_000_000:
                raise GoPanic("слишком большой срез для тренажёра", runtime=True)
            self.s.alloc(cap)
            arr = s.items() + new + [zero(elem) for _ in range(cap - n)]
            return Slice(arr, 0, n, cap)
        return E(t, go)

    def b_copy(self, ln, args, _s):
        self._n(args, 2, 2, "copy", ln)
        a, b = self.val(args[0]), self.val(args[1])
        if a.t.kind != "slice":
            self.err(ln, "copy: первым аргументом нужен срез")

        def go(f):
            d, s = a.f(f), b.f(f)
            src = list(s.encode()) if isinstance(s, str) else s.items() if s else []
            n = min(d.len if d else 0, len(src))
            if n:
                d.arr[d.off:d.off + n] = [copy_val(v) for v in src[:n]]
            return n
        return E(INT, go)

    def b_make(self, ln, args, _s):
        t = self.as_type(args[0]) if args else None
        if t is None:
            self.err(ln, "make ждёт тип: make([]int, n), make(map[string]int), make(chan int)")
        sizes = [self.conv(self.val(a), INT, ln, "размер").f for a in args[1:]]

        def size(f, i, d=0):
            n = sizes[i](f) if len(sizes) > i else d
            if n < 0 or n > 5_000_000:
                raise GoPanic("makeslice: len out of range", runtime=True)
            return n
        if t.kind == "slice":
            if not sizes:
                self.err(ln, f"invalid operation: make({t}) expects 2 or 3 arguments")
            elem = t.elem

            def mk(f):
                n = size(f, 0)
                c = size(f, 1, n)
                if c < n:
                    raise GoPanic("makeslice: cap out of range", runtime=True)
                self.s.alloc(c)
                return Slice([zero(elem) for _ in range(c)], 0, n, c)
            return E(t, mk)
        if t.kind == "map":
            return E(t, lambda f: {})
        if t.kind == "chan":
            return E(t, lambda f: Chan(self.s, size(f, 0)))
        self.err(ln, f"invalid argument: cannot make {t}")

    def b_new(self, ln, args, _s):
        t = self.as_type(args[0]) if len(args) == 1 else None
        if t is None:
            self.err(ln, "new ждёт тип: new(T)")
        return E(T("ptr", elem=t), lambda f: self._ptr_to(zero(t)))

    def b_delete(self, ln, args, _s):
        self._n(args, 2, 2, "delete", ln)
        m = self.val(args[0])
        if m.t.kind != "map":
            self.err(ln, f"invalid argument: {m.t} is not a map")
        k = self.conv(self.val(args[1]), m.t.key, ln, "ключ").f
        fm = m.f
        return E(VOID, lambda f: (d := fm(f)) and d.pop(map_key(k(f)), None) and None)

    def b_clear(self, ln, args, _s):
        m = self.val(args[0])
        return E(VOID, lambda f: m.f(f) and m.f(f).clear())

    def b_close(self, ln, args, _s):
        c = self.val(args[0])
        if c.t.kind != "chan" or c.t.dir == "recv":
            self.err(ln, f"invalid operation: cannot close {c.t}")
        return E(VOID, lambda f: c.f(f).close())

    def b_panic(self, ln, args, _s):
        self._n(args, 1, 1, "panic", ln)
        e = self.conv(self.val(args[0]), ANY, ln)

        def go(f):
            raise GoPanic(e.f(f))
        return E(VOID, go)

    def b_recover(self, ln, args, _s):
        def go(f):
            box = getattr(self.tl, "panic", None)
            if not box or box[0] is None:
                return None
            p, box[0] = box[0], None
            if p.runtime:
                return Iface(ERR_T, ErrVal(self.panic_text(p)))
            return p.value
        return E(ANY, go)

    def _minmax(self, ln, args, fn):
        es = [self.val(a) for a in args]
        t = next((e.t for e in es if not untyped(e.t)), None)
        if t is None:
            return self.const(max((e.t for e in es), key=lambda q: q is U_FLOAT), fn(e.c for e in es))
        fs = [self.conv(e, t, ln).f for e in es]
        return E(t, lambda f: fn(q(f) for q in fs))

    def b_min(self, ln, args, _s):
        return self._minmax(ln, args, min)

    def b_max(self, ln, args, _s):
        return self._minmax(ln, args, max)

    def b_println(self, ln, args, _s):
        fs = [self.conv(self.val(a), ANY, ln).f for a in args]
        return E(VOID, lambda f: self.s.write(self.fmt.sprint([q(f) for q in fs], True)))

    b_print = b_println

    # -- sync
    def _embedded_sync(self, e: E, name) -> E | None:
        """c.Lock() у структуры со встроенным sync.Mutex."""
        for n in ("Mutex", "RWMutex", "WaitGroup"):
            fld = self.field(e, n)
            if fld is not None and fld.t.kind == "sync" and name in SYNC_METHODS[f"sync.{n}"]:
                return fld
        return None

    def sync_call(self, e: E, name, args, ln) -> E:
        ptr = e.t.kind == "ptr"
        st = e.t.elem if ptr else e.t
        if name not in SYNC_METHODS[st.name]:
            self.err(ln, f"{st.name} has no method {name}")
        fn = e.f
        fs = [self.val(a) for a in args]
        if name in ("Add",):
            fs = [self.conv(fs[0], INT, ln)]
        sched = self.s

        def go(f):
            o: SyncObj = fn(f).get() if ptr else fn(f)
            if name == "Add" or name == "Done":
                o.n += fs[0].f(f) if name == "Add" else -1
                if o.n < 0:
                    raise GoPanic("sync: negative WaitGroup counter", runtime="plain")
                if o.n == 0:
                    sched.ready.extend(o.waiters)
                    o.waiters = []
            elif name == "Go":
                o.n += 1
                task = fs[0].f(f)

                def body():
                    task.run([])
                    o.n -= 1
                    if o.n == 0:
                        sched.ready.extend(o.waiters)
                        o.waiters = []
                sched.spawn(body)
            elif name == "Wait":
                while o.n > 0:
                    o.waiters.append(sched.cur)
                    sched.park()
            elif name == "Do":
                if not o.locked:
                    o.locked = True
                    fs[0].f(f).run([])
            elif name == "Lock":
                while o.locked or o.readers:
                    o.waiters.append(sched.cur)
                    sched.park()
                o.locked = True
            elif name == "RLock":
                while o.locked:
                    o.waiters.append(sched.cur)
                    sched.park()
                o.readers += 1
            else:
                if name == "RUnlock":
                    o.readers -= 1
                else:
                    if not o.locked:
                        raise GoPanic("sync: unlock of unlocked mutex", runtime="fatal")
                    o.locked = False
                sched.ready.extend(o.waiters)
                o.waiters = []
        return E(VOID, go)

    # ═══ операторы ═══
    def block_code(self, body, scope=True):
        if scope:
            self.scopes.append({})
        codes = [self.stmt(s) for s in body]
        if scope:
            self.scopes.pop()
        if len(codes) == 1:
            return codes[0]

        def run(f):
            for c in codes:
                r = c(f)
                if r:
                    return r
        return run

    def stmt(self, s):
        return getattr(self, "s_" + s[0])(s)

    def s_block(self, s):
        return self.block_code(s[2])

    def s_expr(self, s):
        x = s[2]
        while x[0] == "paren":
            x = x[2]
        if x[0] not in ("call", "recv"):
            self.err(s[1], "выражение вычислено, но не использовано (is not used)")
        e = self.expr(x)
        if x[0] == "call" and x[2][0] == "name" and x[2][2] in ("append", "len", "cap", "make", "new") \
                and self.lookup(x[2][2]) is None:
            self.err(s[1], f"{x[2][2]}(...) (value) is not used: присвой результат")
        fn = e.f

        def go(f):
            fn(f)
        return go

    def s_decl(self, s):
        codes = [c for d in s[2] if (c := self.local_decl(d))]

        def go(f):
            for c in codes:
                c(f)
        return go

    def local_decl(self, d):
        if d[0] == "type":
            self.type_decl(d)
            self.type_fill(d)
            return None
        if d[0] == "const":
            self.const_decl(d)
            return None
        _, ln, names, typ_, vals = d
        t = self.typ(typ_) if typ_ else None
        if vals is None:
            out = []
            for n in names:
                i = self.declare(n, t, ln).idx
                out.append(i)

            def go(f):
                for i in out:
                    f[i] = Cell(zero(t))
            return go
        return self.bind_new(names, vals, ln, t, [True] * len(names))

    def const_decl(self, d):
        _, ln, names, typ_, vals, iota = d
        t = self.typ(typ_) if typ_ else None
        if len(vals) < len(names):
            self.err(ln, "missing init expr for const declaration")
        got = []
        self.iota = iota
        for x in vals[:len(names)]:
            e = self.val(x)
            if t is not None:
                e = self.conv(e, t, ln)
            if e.c is NOVAL:
                self.err(ln, "значение константы должно быть известно при компиляции (is not constant)")
            got.append(e)
        self.iota = None
        for n, e in zip(names, got):
            if n == "_":
                continue
            if n in self.scopes[-1]:
                self.err(ln, f"{n} redeclared in this block")
            self.scopes[-1][n] = Var(n, e.t, -1, ln, self.ctx, e.c, True)

    def spread_vals(self, vals, n, ln, types=None):
        """Правая часть присваивания: n выражений, одна функция на n значений или «v, ok»."""
        if len(vals) == 1 and n > 1:
            e = self.val(vals[0])
            if e.t.kind == "tuple" and len(e.t.fields) == n:
                return e.t.fields, e.f
            if n == 2 and e.ok is not None:
                return [e.t, U_BOOL], e.ok
            have = len(e.t.fields) if e.t.kind == "tuple" else 1
            self.err(ln, f"assignment mismatch: {n} variables but {have} value{'s' if have != 1 else ''}")
        if len(vals) != n:
            self.err(ln, f"assignment mismatch: {n} variable{'s' if n != 1 else ''} but {len(vals)} value{'s' if len(vals) != 1 else ''}")
        return None, None

    def bind_new(self, names, vals, ln, t, fresh):
        """var/:= — объявить новые и присвоить существующие."""
        n = len(names)
        types, multi = self.spread_vals(vals, n, ln)
        es = None
        if multi is None:
            es = [self.val(v) for v in vals]
            types = [e.t for e in es]
            for tt in types:
                if tt.kind == "tuple":
                    self.err(ln, f"assignment mismatch: {n} variable{'s' if n > 1 else ''} but функция возвращает {len(tt.fields)} знач.")
        plan = []
        news = []
        for i, name in enumerate(names):
            old = None if fresh[i] else self.scopes[-1].get(name)
            if name == "_":
                want = None if types[i].kind == "nil" else default(types[i])
            else:
                want = t or (old.t if old else default(types[i]))
                if types[i].kind == "nil" and t is None and old is None:
                    self.err(ln, "use of untyped nil in variable declaration")
            src = es[i] if es else E(types[i], lambda f, i=i: f[0][i])
            fn = self.conv(src, want, ln).f if want is not None else src.f
            plan.append((name, want, old, fn))
        for name, want, old, fn in plan:
            if name == "_":
                news.append((None, fn))
            elif old is not None:
                news.append((self.cell(old), fn))
            else:
                news.append((self.declare(name, want, ln).idx, fn))

        def store(f, dst, v):
            if dst is None:
                return
            if type(dst) is int:
                f[dst] = Cell(v)
            else:
                c = dst(f)
                if type(c.v) is Struct:
                    c.v.f = v.f
                else:
                    c.v = v
        if multi is not None:
            def go(f):
                keep, f[0] = f[0], multi(f)
                for dst, fn in news:
                    store(f, dst, copy_val(fn(f)))
                f[0] = keep
            return go
        if n == 1:
            dst, fn = news[0]
            if type(dst) is int:
                def one(f):
                    f[dst] = Cell(copy_val(fn(f)))
                return one

        def many(f):
            got = [copy_val(fn(f)) for _, fn in news]
            for (dst, _), v in zip(news, got):
                store(f, dst, v)
        return many

    def s_define(self, s):
        _, ln, names, vals = s
        fresh = [n == "_" or n not in self.scopes[-1] for n in names]
        if not any(f and n != "_" for f, n in zip(fresh, names)):
            self.err(ln, "no new variables on left side of := (используй =)")
        if len(set(n for n in names if n != "_")) != len([n for n in names if n != "_"]):
            self.err(ln, "имя повторяется слева от :=")
        return self.bind_new(names, vals, ln, None, fresh)

    def lval(self, x):
        """Левая часть: (тип, frame → put)."""
        while x[0] == "paren":
            x = x[2]
        if x[0] == "name":
            if x[2] == "_":
                return None, lambda f: (lambda v: None)
            v = self.lookup(x[2])
            if isinstance(v, Var):
                if v.c is not NOVAL:
                    self.err(x[1], f"cannot assign to {x[2]} (константа)")
                used = v.used
                e = self.expr(x)
                v.used = used               # присваивание — не использование
                cell = self.cell(v)

                def put(f):
                    c = cell(f)

                    def go(val):
                        if type(c.v) is Struct:
                            c.v.f = val.f
                        else:
                            c.v = val
                    return go
                return e.t, put
        e = self.val(x)
        hit = self.map_refs.get(id(e))
        ref = hit[1] if hit and hit[0] is e else e.ref
        if ref is None:
            if x[0] == "sel" and x[2][0] == "index":
                self.err(x[1], "cannot assign to struct field in map: возьми значение, измени и положи обратно")
            self.err(x[1], "cannot assign: слева должна быть переменная, поле или элемент")
        return e.t, lambda f: ref(f)[1]

    def s_assign(self, s):
        _, ln, left, vals = s
        n = len(left)
        types, multi = self.spread_vals(vals, n, ln)
        targets = [self.lval(x) for x in left]
        if multi is not None:
            conv = [self.conv(E(t, lambda f, i=i: f[0][i]), lt or default(t), ln).f
                    for i, (t, (lt, _)) in enumerate(zip(types, targets))]

            def go(f):
                puts = [p(f) for _, p in targets]
                keep, f[0] = f[0], multi(f)
                got = [copy_val(c(f)) for c in conv]
                f[0] = keep
                for p, v in zip(puts, got):
                    p(v)
            return go
        fs = []
        for v, (lt, _) in zip(vals, targets):
            e = self.val(v)
            fs.append(self.conv(e, lt or default(e.t), ln).f)
        if n == 1:
            put, fn = targets[0][1], fs[0]

            def one(f):
                p = put(f)
                p(copy_val(fn(f)))
            return one

        def many(f):
            puts = [p(f) for _, p in targets]
            got = [copy_val(fn(f)) for fn in fs]
            for p, v in zip(puts, got):
                p(v)
        return many

    def s_opassign(self, s):
        _, ln, op, lx, rx = s
        lt, put = self.lval(lx)
        used = self.lookup(lx[2]).used if lx[0] == "name" and isinstance(self.lookup(lx[2]), Var) else None
        val = self.binary(op, self.val(lx), self.val(rx), ln)
        if used is not None:
            self.lookup(lx[2]).used = used
        fn = self.conv(val, lt, ln).f

        def go(f):
            put(f)(fn(f))
        return go

    def s_send(self, s):
        ch = self.val(s[2])
        if ch.t.kind != "chan" or ch.t.dir == "recv":
            self.err(s[1], f"invalid operation: cannot send to {ch.t}")
        v = self.conv(self.val(s[3]), ch.t.elem, s[1]).f
        fc = ch.f

        def go(f):
            c = fc(f)
            if c is None:
                self.s.park()
            c.send(copy_val(v(f)))
        return go

    def s_return(self, s):
        ln, vals = s[1], s[2]
        ctx = self.ctx
        want = ctx.results
        named = ctx.named
        if not vals:
            if want and not named:
                self.err(ln, f"not enough return values: нужно {len(want)}")

            def bare(f):
                return RET
            return bare
        if len(vals) == 1 and len(want) > 1:
            e = self.val(vals[0])
            if e.t.kind == "tuple" and len(e.t.fields) == len(want):
                box = [None]
                cs = [self.conv(E(t, lambda f, i=i: box[0][i]), w, ln).f
                      for i, (t, w) in enumerate(zip(e.t.fields, want))]

                def fwd(f):
                    box[0] = e.f(f)
                    out = tuple(c(f) for c in cs)
                    for i, v in zip(named, out):
                        f[i].v = v
                    f[0] = out
                    return RET
                return fwd
        if len(vals) != len(want):
            self.err(ln, f"{'too many' if len(vals) > len(want) else 'not enough'} return values: "
                         f"есть {len(vals)}, нужно {len(want)}")
        fs = [self.rval(v, t, "результат").f for v, t in zip(vals, want)]
        if len(fs) == 1 and not named:
            fn = fs[0]

            def one(f):
                f[0] = fn(f)
                return RET
            return one

        def many(f):
            out = tuple(fn(f) for fn in fs)
            for i, v in zip(named, out):
                f[i].v = v
            f[0] = out if len(out) > 1 else out[0]
            return RET
        return many

    def cond(self, x):
        e = self.val(x)
        if not is_bool(e.t):
            self.err(x[1], f"условие должно быть bool, а здесь {e.t}")
        return e.f

    def s_if(self, s):
        _, _ln, init, cx, body, other = s
        self.scopes.append({})
        ini = self.stmt(init) if init else None
        c = self.cond(cx)
        a = self.block_code(body)
        b = self.block_code(other) if other else None
        self.scopes.pop()

        def go(f):
            if ini:
                ini(f)
            if c(f):
                return a(f)
            if b:
                return b(f)
        return go

    def s_for(self, s):
        _, _ln, init, cx, post, body = s
        self.scopes.append({})
        ini = self.stmt(init) if init else None
        loopvars = [v.idx for v in self.scopes[-1].values()]
        c = self.cond(cx) if cx else None
        step = self.stmt(post) if post else None
        code = self.block_code(body)
        self.scopes.pop()
        tick = self.s.tick

        def go(f):
            if ini:
                ini(f)
            while c is None or c(f):
                tick()
                r = code(f)
                if r:
                    if r == BRK:
                        break
                    if r == RET:
                        return r
                for i in loopvars:               # Go 1.22: у каждого шага своя переменная
                    f[i] = Cell(f[i].v)
                if step:
                    step(f)
        return go

    def s_forrange(self, s):
        _, ln, left, define, src, body = s
        e = self.val(src)
        t = default(e.t)
        if t.kind == "ptr" and t.elem.kind == "array":
            t = t.elem
        k = t.kind
        i32 = BASIC["int32"]
        kinds = {"slice": (INT, t.elem), "array": (INT, t.elem), "string": (INT, i32), "map": (t.key, t.elem),
                 "chan": (t.elem, None)}
        if is_int(t):
            types = (t, None)
        elif k in kinds:
            types = kinds[k]
        else:
            self.err(ln, f"cannot range over (type {t})")
        if len(left) > (1 if types[1] is None else 2):
            self.err(ln, f"range over {t} permits only one iteration variable")
        fn = self.conv(e, t, ln).f if untyped(e.t) else e.f
        self.scopes.append({})
        slots: list = [None, None]
        puts: list = [None, None]
        if define:
            for i, x in enumerate(left):
                if x[0] != "name":
                    self.err(ln, "слева от := должны быть имена")
                if x[2] != "_":
                    slots[i] = self.declare(x[2], types[i], ln).idx
        else:
            for i, x in enumerate(left):
                puts[i] = self.lval(x)[1]
        code = self.block_code(body)
        self.scopes.pop()
        tick = self.s.tick
        s0, s1 = slots

        def pairs(f):
            v = fn(f)
            if is_int(t):
                yield from ((i, None) for i in range(v))
            elif k == "slice":
                if v:
                    for i in range(v.len):
                        yield i, v.arr[v.off + i]
            elif k == "array":
                yield from enumerate(copy_val(v) if type(v) is list else v.get())
            elif k == "string":
                pos = 0
                for ch in v:
                    yield pos, ord(ch)
                    pos += len(ch.encode())
            elif k == "map":
                for mk in list(v or ()):
                    if mk in v:
                        yield v[mk]
            else:
                while True:
                    x, ok = v.recv()
                    if not ok:
                        return
                    yield x, None

        def go(f):
            for a, b in pairs(f):
                tick()
                if s0 is not None:
                    f[s0] = Cell(a)
                elif puts[0]:
                    puts[0](f)(a)
                if s1 is not None:
                    f[s1] = Cell(copy_val(b))
                elif puts[1]:
                    puts[1](f)(copy_val(b))
                r = code(f)
                if r:
                    if r == BRK:
                        break
                    if r == RET:
                        return r
        return go

    def s_break(self, _s):
        return lambda f: BRK

    def s_continue(self, _s):
        return lambda f: CNT

    def s_fallthrough(self, _s):
        return lambda f: FALL

    def s_switch(self, s):
        _, ln, init, tag, cases = s
        self.scopes.append({})
        ini = self.stmt(init) if init else None
        te = self.val(tag) if tag else None
        if te is not None and untyped(te.t):
            te = self.conv(te, default(te.t), ln)
        slot = self.ctx.slot() if te else 0
        plan, dflt = [], None
        for i, (cl, vals, body) in enumerate(cases):
            tests = []
            for v in vals or []:
                if te is None:
                    tests.append(self.cond(v))
                else:
                    tests.append(self.binary("==", E(te.t, lambda f: f[slot]), self.val(v), cl).f)
            if vals is None:
                dflt = i
            plan.append((tests, self.block_code(body)))
        self.scopes.pop()

        def go(f):
            if ini:
                ini(f)
            if te:
                f[slot] = te.f(f)
            hit = next((i for i, (ts, _) in enumerate(plan) if any(q(f) for q in ts)), dflt)
            while hit is not None:
                r = plan[hit][1](f)
                if r == FALL:
                    hit += 1
                    continue
                return None if r == BRK else r
        return go

    def s_typeswitch(self, s):
        _, ln, init, name, src, cases = s
        self.scopes.append({})
        ini = self.stmt(init) if init else None
        e = self.val(src)
        if e.t.kind != "iface":
            self.err(ln, f"{e.t} is not an interface: type switch работает с интерфейсами")
        plan, dflt = [], None
        used = False
        for i, (cl, types, body) in enumerate(cases):
            ts = [None if x is None else self.typ(x) for x in types or []]
            for x in ts:
                if x is not None and x.kind != "iface" and self.implements(x, e.t):
                    self.err(cl, f"impossible type switch case: {x} does not implement {e.t}")
            self.scopes.append({})
            slot, unbox = None, False
            if name:
                one = ts[0] if len(ts) == 1 else None
                vt = one or e.t
                var = self.declare(name, vt, cl)
                self.vars.remove(var)
                slot, unbox = var.idx, bool(one) and one.kind != "iface"
            code = self.block_code(body)
            if name:
                used = used or var.used
            self.scopes.pop()
            if types is None:
                dflt = i
            plan.append(([self.type_test(x) for x in ts], slot, unbox, code))
        if name and not used:
            self.err(ln, f"declared and not used: {name}")
        self.scopes.pop()
        fn = e.f

        def go(f):
            if ini:
                ini(f)
            v = fn(f)
            hit = next((i for i, p in enumerate(plan) if any(q(v) for q in p[0])), dflt)
            if hit is None:
                return None
            _, slot, unbox, code = plan[hit]
            if slot is not None:
                f[slot] = Cell(copy_val(v.v) if unbox else v)
            r = code(f)
            return None if r == BRK else r
        return go

    def s_go(self, s):
        fn = self.deferred(s[2])

        def go(f):
            self.s.spawn(fn(f))
        return go

    def s_defer(self, s):
        fn = self.deferred(s[2])

        def go(f):
            if f[1] is None:
                f[1] = []
            f[1].append(fn(f))
        return go

    def deferred(self, call):
        """Аргументы go/defer вычисляются сразу, тело — потом."""
        _, ln, fx, args, spread = call
        slots, exprs, new = [], [], []
        self.scopes.append({})
        builtin = fx[0] == "name" and self.lookup(fx[2]) is None and fx[2] in ("panic", "recover", "close", "delete", "print", "println")
        for i, a in enumerate(args):
            e = self.val(a)
            if e.t.kind in ("nil", "tuple") or e.c is not NOVAL or a[0] == "complit":
                new.append(a)
                continue
            v = self.declare(f"·{i}", default(e.t), ln)
            v.used = True
            slots.append(v.idx)
            exprs.append(self.conv(e, default(e.t), ln).f)
            new.append(("name", ln, f"·{i}"))
        # получатель метода/сама функция — тоже сразу
        if not builtin and fx[0] == "sel" and not (fx[2][0] == "name" and isinstance(self.lookup(fx[2][2]), str)):
            e = self.val(fx[2])
            if e.t.kind == "ptr" and e.t.elem.kind != "sync":
                v = self.declare("·r", e.t, ln)
                v.used = True
                slots.append(v.idx)
                exprs.append(e.f)
                fx = ("sel", fx[1], ("name", ln, "·r"), fx[3])
        elif fx[0] == "funclit":
            e = self.val(fx)
            v = self.declare("·f", e.t, ln)
            v.used = True
            slots.append(v.idx)
            exprs.append(e.f)
            fx = ("name", ln, "·f")
        run = self.expr(("call", ln, fx, new, spread)).f
        self.scopes.pop()

        def go(f):
            vals = [Cell(copy_val(x(f))) for x in exprs]
            snap = list(f)                       # свой кадр: следующий defer не затрёт аргументы
            for i, v in zip(slots, vals):
                snap[i] = v
            return lambda: run(snap)
        return go

    def s_select(self, s):
        cases = []
        dflt = None
        for i, (cl, comm, body) in enumerate(s[2]):
            self.scopes.append({})
            if comm is None:
                dflt = i
                cases.append(("default", None, None, None, self.block_code(body)))
            elif comm[0] == "send":
                ch = self.val(comm[2])
                if ch.t.kind != "chan":
                    self.err(cl, f"cannot send to {ch.t}")
                cases.append(("send", ch.f, self.conv(self.val(comm[3]), ch.t.elem, cl).f, None, self.block_code(body)))
            else:
                src = comm[2] if comm[0] == "expr" else comm[3][0]
                if src[0] != "recv":
                    self.err(cl, "в case нужен приём <-ch или отправка ch <- v")
                ch = self.val(src[2])
                if ch.t.kind != "chan":
                    self.err(cl, f"cannot receive from {ch.t}")
                elem = ch.t.elem
                put = None
                if comm[0] == "define":
                    idx = [None if n == "_" else self.declare(n, [elem, BOOL][j], cl).idx for j, n in enumerate(comm[2])]

                    def put(f, v, ok, idx=idx):
                        for i2, x in zip(idx, (v, ok)):
                            if i2 is not None:
                                f[i2] = Cell(x)
                elif comm[0] == "assign":
                    ps = [self.lval(x)[1] for x in comm[2]]

                    def put(f, v, ok, ps=ps):
                        for p, x in zip(ps, (v, ok)):
                            p(f)(x)
                cases.append(("recv", ch.f, elem, put, self.block_code(body)))
            self.scopes.pop()
        sched = self.s

        def go(f):
            sched.tick()
            ops = [(k, c(f) if c else None, x(f) if k == "send" else x, p, b) for k, c, x, p, b in cases]
            hit, val, ok = None, None, False
            for i, (k, ch, x, _, _) in enumerate(ops):
                if ch is None:
                    continue
                if k == "send" and ch.try_send(x):
                    hit = i
                    break
                if k == "recv":
                    got, val, ok = ch.try_recv()
                    if got:
                        hit = i
                        break
            if hit is None and dflt is not None:
                r = ops[dflt][4](f)
                sched.yield_()                   # опрос в цикле не должен морить остальных
                return None if r == BRK else r
            if hit is None:
                tok, box = {"done": False}, {}
                for i, (k, ch, x, _, _) in enumerate(ops):
                    if ch is None:
                        continue
                    if k == "send":
                        ch.sendq.append([sched.cur, x, tok, i])
                    else:
                        ch.recvq.append([sched.cur, box, tok, i])
                sched.park()
                hit = box.get("who", tok.get("who"))
                val, ok = box.get("v"), box.get("ok", False)
            k, _, x, put, body = ops[hit]
            if put:
                put(f, val if ok else zero(x), ok)
            r = body(f)
            return None if r == BRK else r
        return go

    # ═══ программа ═══
    def type_decl(self, d):
        _, ln, name, x, alias = d
        if name in self.scopes[-1]:
            self.err(ln, f"{name} redeclared in this block")
        self.scopes[-1][name] = self.typ(x) if alias else T("pending", name, methods={})

    def type_fill(self, d):
        _, ln, name, x, alias = d
        if alias:
            return
        t = self.lookup(name)
        u = self.typ(x)
        if u.kind == "pending":
            self.type_order(u, ln)
        t.kind = u.kind
        for s in ("elem", "key", "n", "fields", "params", "results", "variadic", "dir", "imeth"):
            setattr(t, s, getattr(u, s))
        if u.kind == "struct" and any(ft is t for _, ft, _ in u.fields):
            self.err(ln, f"invalid recursive type {name}: используй указатель *{name}")

    def type_order(self, u, ln):
        d = self.pending.get(u.name)
        if d is None:
            self.err(ln, f"undefined: {u.name}")
        self.type_fill(d)

    def compile(self, tree) -> None:
        self.map_refs: dict = {}
        self.used_pkgs: set = set()
        top = self.scopes[0]
        for path, ln in tree["imports"]:
            if path not in PACKAGES:
                self.err(ln, f'пакета "{path}" в тренажёре нет. Есть: {", ".join(sorted(PACKAGES))}')
            top[path.split("/")[-1]] = path
        types = [d for d in tree["decls"] if d[0] == "type"]
        self.pending = {d[2]: d for d in types}
        for d in types:
            self.type_decl(d)
        # Константы могут ждать типов (type Level int), а типы — констант ([N]int)
        later = []
        for d in tree["decls"]:
            if d[0] == "const":
                try:
                    self.const_decl(d)
                except GoError:
                    later.append(d)
        for d in types:
            self.type_fill(d)
        for d in later:
            self.const_decl(d)
        funcs = []
        for d in tree["decls"]:
            if d[0] != "func":
                continue
            _, ln, name, recv, sig, body, end = d
            t = self.sig(sig)
            hold = Func(None, name)
            if recv:
                rt = self.typ(recv[1])
                base = rt.elem if rt.kind == "ptr" else rt
                if base.methods is None or not base.name or base.name in BASIC or "." in base.name:
                    self.err(ln, f"cannot define new methods on {base}")
                if name in base.methods:
                    self.err(ln, f"method {base}.{name} already declared")
                base.methods[name] = (hold, rt.kind == "ptr", t)
                funcs.append((hold, sig, t, body, end, (recv[0], rt), name))
            elif name == "init" or name == "main" and (sig[0] or sig[2]):
                self.err(ln, "func main/init: без аргументов и результатов (init в тренажёре не поддержан)")
            else:
                v = self.declare(name, t, ln)
                self.globals[v.idx].v = hold
                funcs.append((hold, sig, t, body, end, None, name))
        inits = []
        ctx = Ctx(None, [])
        for d in tree["decls"]:
            if d[0] == "var":
                _, ln, names, typ_, vals = d
                t = self.typ(typ_) if typ_ else None
                if vals is None:
                    for n in names:
                        self.globals[self.declare(n, t, ln).idx].v = zero(t)
                    continue
                if len(names) != len(vals):
                    self.err(ln, "в тренажёре у глобальных переменных нужно по значению на имя")
                for n, vx in zip(names, vals):
                    self.ctx = ctx
                    e = self.val(vx)
                    e = self.conv(e, t or default(e.t), ln)
                    self.ctx = None
                    inits.append((self.globals[self.declare(n, e.t, ln).idx], e.f))
        for hold, sig, t, body, end, recv, name in funcs:
            hold.run = self.func_body(sig, t, body, end, recv, name)([None] * 2).run
        main = top.get("main")
        if not isinstance(main, Var) or main.t.kind != "func":
            raise GoError("function main is undeclared in the main package (нужна func main)")
        for v in self.vars:
            if not v.used and not v.name.startswith("·"):
                self.err(v.line, f"declared and not used: {v.name} (переменная объявлена, но не используется)")
        for path, ln in tree["imports"]:
            if path.split("/")[-1] not in self.used_pkgs:
                self.err(ln, f'"{path}" imported and not used (пакет импортирован, но не используется)')
        self.inits, self.isize = inits, ctx.n
        self.main = self.globals[main.idx].v

    def panic_text(self, p: GoPanic) -> str:
        if p.runtime:
            return ("runtime error: " if p.runtime is True else "") + str(p.value)
        v = p.value
        if v is None:
            return "panic called with nil argument"
        s = self.fmt.text(v, ANY)
        if v.t.kind == "string" and v.t.name != "string":
            return f"main.{v.t}({G._quote(v.v)})"
        if v.t.kind in INTS or v.t.kind.startswith("float"):
            return f"{v.t}({s})"
        return s

    def run(self) -> tuple[str, str]:
        """(вывод, ошибка времени выполнения)."""
        s = self.s

        def body():
            fr = [None] * (self.isize + 1)
            for c, fn in self.inits:
                c.v = copy_val(fn(fr))
            self.main.run([])
            s.stop(G._Exit(0))
        if sys.getrecursionlimit() < 12000:
            sys.setrecursionlimit(12000)
        with _STACK_LOCK:                        # размер стека — настройка на весь процесс
            old = threading.stack_size()
            try:
                threading.stack_size(64 * 1024 * 1024)
                s.spawn(body)
            finally:
                threading.stack_size(old)
        s.ready.pop(0).set()
        finished = s.main_done.wait(G.TIME_LIMIT + 4)
        if not finished:
            s.stop(GoPanic("программа работает слишком долго", runtime=True))
        out = "".join(s.out)
        exc = s.failure
        if isinstance(exc, G._Exit):
            code = exc.args[0]
            return out, f"exit status {code}" if code else ""
        if isinstance(exc, GoPanic):
            if exc.runtime == "fatal":
                return out, f"fatal error: {exc.value}"
            return out, f"panic: {self.panic_text(exc)}\nexit status 2"
        if isinstance(exc, RecursionError):
            return out, "runtime: goroutine stack exceeds 1000000000-byte limit\nfatal error: stack overflow"
        return out, f"внутренняя ошибка тренажёра: {type(exc).__name__}: {exc}"


# ═══ стандартная библиотека ═══════════════════════════════════════════════════

BUILTINS = {"len", "cap", "append", "copy", "make", "new", "delete", "clear", "close", "panic", "recover",
            "min", "max", "print", "println"}
PACKAGES = {"fmt", "strings", "strconv", "errors", "sort", "math", "sync", "time", "os", "unicode"}
SYNC_METHODS = {"sync.WaitGroup": {"Add", "Done", "Wait", "Go"}, "sync.Mutex": {"Lock", "Unlock"},
                "sync.RWMutex": {"Lock", "Unlock", "RLock", "RUnlock"}, "sync.Once": {"Do"}}
_MS = 10**6
PKG_CONST = {
    "math.Pi": (U_FLOAT, math.pi), "math.E": (U_FLOAT, math.e), "math.MaxInt": (U_INT, 2**63 - 1),
    "math.MinInt": (U_INT, -2**63), "math.MaxInt64": (U_INT, 2**63 - 1), "math.MinInt64": (U_INT, -2**63),
    "math.MaxInt32": (U_INT, 2**31 - 1), "math.MinInt32": (U_INT, -2**31), "math.MaxFloat64": (U_FLOAT, sys.float_info.max),
    "math.MaxInt8": (U_INT, 127), "math.MaxUint8": (U_INT, 255), "math.Sqrt2": (U_FLOAT, math.sqrt(2)),
    "time.Nanosecond": (DURATION, 1), "time.Microsecond": (DURATION, 1000), "time.Millisecond": (DURATION, _MS),
    "time.Second": (DURATION, 1000 * _MS), "time.Minute": (DURATION, 60000 * _MS), "time.Hour": (DURATION, 3600000 * _MS),
}


def _f(params, results, variadic=False) -> T:
    return T("func", params=params, results=results, variadic=variadic)


_STRS = T("slice", elem=STRING)
_ANYS = T("slice", elem=ANY)
_I32 = BASIC["int32"]


def _args(s):
    return s.items() if s else []


def _errorf(p, fmt, args):
    a = _args(args)
    wraps = tuple(x for x in a if x is not None and (x.t is ERR_T or p.implements(x.t, ERROR) is None)) if "%w" in fmt else ()
    return Iface(ERR_T, ErrVal(p.fmt.sprintf(fmt, a), wraps))


def _chain(p, err):
    """Ошибка и всё, что в неё обёрнуто (%w или метод Unwrap)."""
    stack = [err]
    while stack:
        e = stack.pop(0)
        if e is None:
            continue
        yield e
        if type(e.v) is ErrVal:
            stack.extend(e.v.wraps)
        elif p.find_method(e.t, "Unwrap"):
            stack.append(p.call_method(e.v, e.t, "Unwrap", []))


def _is(p, err, target):
    return target is None and err is None or any(go_eq(e, target) for e in _chain(p, err))


def _errors_as(p, ln, args):
    if len(args) != 2:
        p.err(ln, "errors.As(err, &target)")
    err, tgt = p.conv(p.val(args[0]), ERROR, ln), p.val(args[1])
    if tgt.t.kind != "ptr":
        p.err(ln, "errors.As: вторым аргументом нужен указатель на переменную: &target")
    want = tgt.t.elem
    if want.kind != "iface" and p.implements(want, ERROR):
        p.err(ln, f"second argument to errors.As must be a pointer to a type implementing error: {want}")
    test = p.type_test(want)

    def go(f):
        for e in _chain(p, err.f(f)):
            if test(e):
                tgt.f(f).set(e if want.kind == "iface" else e.v)
                return True
        return False
    return E(BOOL, go)


def _sort_slice(p, ln, args):
    if len(args) != 2:
        p.err(ln, "sort.Slice(срез, func(i, j int) bool)")
    s = p.val(args[0])
    if s.t.kind != "slice":
        p.err(ln, "sort.Slice: первым аргументом нужен срез")
    less = p.conv(p.val(args[1]), _f([INT, INT], [BOOL]), ln, "функция сравнения").f

    def go(f):
        sl, fn = s.f(f), less(f)
        if sl is None:
            return
        # less смотрит в сам срез по индексам: сортируем вставками с настоящими обменами
        a, o = sl.arr, sl.off
        for i in range(1, sl.len):
            j = i
            while j > 0 and fn.run([j, j - 1]):
                a[o + j], a[o + j - 1] = a[o + j - 1], a[o + j]
                j -= 1
    return E(VOID, go)


def _sort_plain(_p, s):
    if s:
        s.arr[s.off:s.off + s.len] = sorted(s.items())


def _num_err(fn, s, why):
    return Iface(ERR_T, ErrVal(f"strconv.{fn}: parsing {G._quote(s)}: {why}"))


def _atoi(_p, s):
    import re
    if not re.fullmatch(r"[+-]?\d+", s, re.A):
        return 0, _num_err("Atoi", s, "invalid syntax")
    v = int(s)
    if wrap_int(v, "int") != v:
        return (2**63 - 1 if v > 0 else -2**63), _num_err("Atoi", s, "value out of range")
    return v, None


def _parse_float(_p, s, _bits):
    try:
        if "_" in s or s != s.strip():
            raise ValueError
        return float(s), None
    except ValueError:
        return 0.0, _num_err("ParseFloat", s, "invalid syntax")


def _parse_bool(_p, s):
    if s in ("1", "t", "T", "true", "TRUE", "True"):
        return True, None
    if s in ("0", "f", "F", "false", "FALSE", "False"):
        return False, None
    return False, _num_err("ParseBool", s, "invalid syntax")


def _after(p, d):
    ch = Chan(p.s, 1)

    def wake():
        ch.try_send(None)
    p.s.sleeping.append((p.s.now + d, wake))
    return ch


def _exit(_p, code):
    raise G._Exit(code)


def _split(_p, s, sep):
    return Slice(list(s) if sep == "" else s.split(sep))


def _map_runes(p, fn, s):
    return "".join(chr(r) for c in s if (r := fn.run([ord(c)])) >= 0)


def _grow(p, s, a, b, n):
    p.s.alloc((len(s) + 1) * (len(b) + 1) if len(b) > len(a) else len(s))
    return s.replace(a, b, n)


def _m1(fn):
    def go(_p, x):
        try:
            return float(fn(x))
        except (ValueError, OverflowError):
            return math.nan
    return (_f([FLOAT], [FLOAT]), go)


def _pow(_p, a, b):
    try:
        r = a ** b
        return math.nan if isinstance(r, complex) else float(r)
    except OverflowError:
        return math.inf
    except ZeroDivisionError:
        return math.inf


_SS_B, _SS_I = _f([STRING, STRING], [BOOL]), _f([STRING, STRING], [INT])
_S_S, _SS_S = _f([STRING], [STRING]), _f([STRING, STRING], [STRING])
_R_B = _f([_I32], [BOOL])
PKG_FUNCS = {
    "fmt.Println": (_f([_ANYS], [], True), lambda p, a: p.s.write(p.fmt.sprint(_args(a), True))),
    "fmt.Print": (_f([_ANYS], [], True), lambda p, a: p.s.write(p.fmt.sprint(_args(a), False))),
    "fmt.Printf": (_f([STRING, _ANYS], [], True), lambda p, s, a: p.s.write(p.fmt.sprintf(s, _args(a)))),
    "fmt.Sprintf": (_f([STRING, _ANYS], [STRING], True), lambda p, s, a: p.fmt.sprintf(s, _args(a))),
    "fmt.Sprint": (_f([_ANYS], [STRING], True), lambda p, a: p.fmt.sprint(_args(a), False)),
    "fmt.Sprintln": (_f([_ANYS], [STRING], True), lambda p, a: p.fmt.sprint(_args(a), True)),
    "fmt.Errorf": (_f([STRING, _ANYS], [ERROR], True), _errorf),
    "errors.New": (_f([STRING], [ERROR]), lambda p, s: Iface(ERR_T, ErrVal(s))),
    "errors.Is": (_f([ERROR, ERROR], [BOOL]), _is),
    "errors.Unwrap": (_f([ERROR], [ERROR]), lambda p, e: next(iter(list(_chain(p, e))[1:]), None)),
    "errors.As": (None, _errors_as),
    "strings.Contains": (_SS_B, lambda p, s, x: x in s),
    "strings.HasPrefix": (_SS_B, lambda p, s, x: s.startswith(x)),
    "strings.HasSuffix": (_SS_B, lambda p, s, x: s.endswith(x)),
    "strings.EqualFold": (_SS_B, lambda p, s, x: s.lower() == x.lower()),
    "strings.Index": (_SS_I, lambda p, s, x: s.encode().find(x.encode())),
    "strings.LastIndex": (_SS_I, lambda p, s, x: s.encode().rfind(x.encode())),
    "strings.Count": (_SS_I, lambda p, s, x: s.count(x)),
    "strings.ToUpper": (_S_S, lambda p, s: s.upper()),
    "strings.ToLower": (_S_S, lambda p, s: s.lower()),
    "strings.TrimSpace": (_S_S, lambda p, s: s.strip()),
    "strings.Trim": (_SS_S, lambda p, s, x: s.strip(x) if x else s),
    "strings.TrimLeft": (_SS_S, lambda p, s, x: s.lstrip(x) if x else s),
    "strings.TrimRight": (_SS_S, lambda p, s, x: s.rstrip(x) if x else s),
    "strings.TrimPrefix": (_SS_S, lambda p, s, x: s.removeprefix(x)),
    "strings.TrimSuffix": (_SS_S, lambda p, s, x: s.removesuffix(x)),
    "strings.Repeat": (_f([STRING, INT], [STRING]), lambda p, s, n: (p.s.alloc(len(s) * max(n, 0)), s * max(n, 0))[1]),
    "strings.Replace": (_f([STRING, STRING, STRING, INT], [STRING]), lambda p, s, a, b, n: _grow(p, s, a, b, n)),
    "strings.ReplaceAll": (_f([STRING, STRING, STRING], [STRING]), lambda p, s, a, b: _grow(p, s, a, b, -1)),
    "strings.Split": (_f([STRING, STRING], [_STRS]), _split),
    "strings.Fields": (_f([STRING], [_STRS]), lambda p, s: Slice(s.split())),
    "strings.Join": (_f([_STRS, STRING], [STRING]), lambda p, a, s: (p.s.alloc(sum(map(len, _args(a))) + len(s) * len(_args(a))), s.join(_args(a)))[1]),
    "strings.Map": (_f([_f([_I32], [_I32]), STRING], [STRING]), _map_runes),
    "strconv.Itoa": (_f([INT], [STRING]), lambda p, n: str(n)),
    "strconv.Atoi": (_f([STRING], [INT, ERROR]), _atoi),
    "strconv.ParseFloat": (_f([STRING, INT], [FLOAT, ERROR]), _parse_float),
    "strconv.ParseBool": (_f([STRING], [BOOL, ERROR]), _parse_bool),
    "strconv.Quote": (_f([STRING], [STRING]), lambda p, s: G._quote(s)),
    "strconv.FormatBool": (_f([BOOL], [STRING]), lambda p, b: "true" if b else "false"),
    "sort.Ints": (_f([T("slice", elem=INT)], []), _sort_plain),
    "sort.Float64s": (_f([T("slice", elem=FLOAT)], []), _sort_plain),
    "sort.Strings": (_f([_STRS], []), lambda p, s: s and s.arr.__setitem__(slice(s.off, s.off + s.len), sorted(s.items(), key=str.encode))),
    "sort.Slice": (None, _sort_slice),
    "sort.SliceStable": (None, _sort_slice),
    "math.Sqrt": _m1(math.sqrt), "math.Abs": _m1(abs), "math.Floor": _m1(math.floor), "math.Ceil": _m1(math.ceil),
    "math.Trunc": _m1(math.trunc), "math.Exp": _m1(math.exp), "math.Sin": _m1(math.sin), "math.Cos": _m1(math.cos),
    "math.Log": _m1(lambda x: math.log(x) if x else -math.inf), "math.Log2": _m1(math.log2), "math.Log10": _m1(math.log10),
    "math.Round": _m1(lambda x: math.copysign(math.floor(abs(x) + 0.5), x)),
    "math.Pow": (_f([FLOAT, FLOAT], [FLOAT]), _pow),
    "math.Hypot": (_f([FLOAT, FLOAT], [FLOAT]), lambda p, a, b: math.hypot(a, b)),
    "math.Mod": (_f([FLOAT, FLOAT], [FLOAT]), lambda p, a, b: math.fmod(a, b) if b else math.nan),
    "math.Max": (_f([FLOAT, FLOAT], [FLOAT]), lambda p, a, b: max(a, b)),
    "math.Min": (_f([FLOAT, FLOAT], [FLOAT]), lambda p, a, b: min(a, b)),
    "math.Inf": (_f([INT], [FLOAT]), lambda p, s: math.inf if s >= 0 else -math.inf),
    "math.IsNaN": (_f([FLOAT], [BOOL]), lambda p, x: x != x),
    "time.Sleep": (_f([DURATION], []), lambda p, d: p.s.sleep(d)),
    "time.After": (_f([DURATION], [T("chan", dir="recv", elem=T("struct", fields=[]))]), _after),
    "os.Exit": (_f([INT], []), _exit),
    "unicode.IsUpper": (_R_B, lambda p, r: chr(r).isupper()),
    "unicode.IsLower": (_R_B, lambda p, r: chr(r).islower()),
    "unicode.IsLetter": (_R_B, lambda p, r: chr(r).isalpha()),
    "unicode.IsDigit": (_R_B, lambda p, r: chr(r).isdigit()),
    "unicode.IsSpace": (_R_B, lambda p, r: chr(r).isspace()),
    "unicode.ToUpper": (_f([_I32], [_I32]), lambda p, r: ord(chr(r).upper()) if len(chr(r).upper()) == 1 else r),
    "unicode.ToLower": (_f([_I32], [_I32]), lambda p, r: ord(chr(r).lower()) if len(chr(r).lower()) == 1 else r),
}


def execute(src: str) -> tuple[str, str]:
    """(вывод, ошибка). Ошибка компиляции — без вывода."""
    try:
        prog = Program(src)
    except GoError as exc:
        return "", str(exc)
    except RecursionError:
        return "", "программа слишком глубоко вложена"
    return prog.run()


def run(code: str, task: dict | None = None) -> dict:
    out, err = execute(code)
    res = {"output": out, "error": err, "ok": False, "message": "", "image": ""}
    if task is None or err:
        return res
    want, _ = execute(task["solution"])

    def norm(s):
        return "\n".join(x.rstrip() for x in s.strip().splitlines())
    if task.get("check"):
        want = task["check"]
    if norm(out) == norm(want):
        res["ok"] = True
    else:
        res["message"] = "Вывод отличается. Ожидается:\n" + norm(want)[:1500]
    return res
