"""Синтаксический разбор учебного Go: лексемы → дерево из кортежей ``(вид, строка, …)``."""
from __future__ import annotations

from .go_interp import GoError, lex

BINARY = {"||": 1, "&&": 2, "==": 3, "!=": 3, "<": 3, "<=": 3, ">": 3, ">=": 3,
          "+": 4, "-": 4, "|": 4, "^": 4, "*": 5, "/": 5, "%": 5, "<<": 5, ">>": 5, "&": 5, "&^": 5}
ASSIGN = {"=", ":=", "+=", "-=", "*=", "/=", "%=", "&=", "|=", "^=", "<<=", ">>=", "&^="}


class Parser:
    def __init__(self, src: str) -> None:
        self.t = lex(src)
        self.i = 0
        self.lev = 0            # < 0 — в заголовке if/for/switch: «T {» там не литерал

    # -- лексемы
    @property
    def v(self):
        return self.t[self.i][1]

    @property
    def k(self):
        return self.t[self.i][0]

    @property
    def line(self):
        return self.t[self.i][2]

    def fail(self, want: str):
        tok = self.t[self.i]
        got = "конец строки" if len(tok) > 3 else tok[1]
        raise GoError(f"строка {tok[2]}: syntax error: ожидалось {want}, а встретилось «{got}»")

    def is_(self, *vals) -> bool:
        return self.k in ("op", "kw") and self.v in vals

    def accept(self, val) -> bool:
        if self.is_(val):
            self.i += 1
            return True
        return False

    def expect(self, val) -> None:
        if not self.accept(val):
            self.fail(f"«{val}»")

    def ident(self) -> str:
        if self.k != "id":
            self.fail("имя")
        self.i += 1
        return self.t[self.i - 1][1]

    def end(self) -> None:
        if self.is_(")", "}") or self.k == "eof":
            return
        self.expect(";")

    # -- файл
    def file(self) -> dict:
        self.expect("package")
        if self.ident() != "main":
            raise GoError("строка 1: в тренажёре программа должна быть package main")
        self.end()
        out = {"imports": [], "decls": []}
        while self.accept("import"):
            def one():
                if self.k == "id":
                    self.fail("путь пакета в кавычках")
                if self.k != "str":
                    self.fail("путь пакета в кавычках")
                out["imports"].append((self.v, self.line))
                self.i += 1
            self.group(one)
            self.end()
        while self.k != "eof":
            if self.accept(";"):
                continue
            ln = self.line
            if self.accept("func"):
                out["decls"].append(self.func_decl(ln))
            elif self.is_("var", "const", "type"):
                out["decls"].extend(self.decl())
            else:
                self.fail("объявление (func, var, const, type)")
            self.end()
        return out

    def group(self, one) -> None:
        if self.accept("("):
            while not self.accept(")"):
                one()
                self.end()
        else:
            one()

    def func_decl(self, ln):
        recv = None
        if self.is_("("):
            params, _ = self.params()
            if len(params) != 1:
                self.fail("один получатель метода")
            recv = params[0]
        name = self.ident()
        if self.is_("["):
            raise GoError(f"строка {self.line}: дженерики в тренажёре не поддерживаются — попробуй в настоящем Go")
        sig = self.signature()
        body = self.block()
        return ("func", ln, name, recv, sig, body, self.t[self.i - 1][2])

    def signature(self):
        params, variadic = self.params()
        results = []
        if self.is_("("):
            results, _ = self.params()
        elif not self.is_("{", ";", ")", ",", "}", "]", ":", "=", ":=") and self.k not in ("eof", "str"):
            results = [(None, self.type_())]
        return params, variadic, results

    def params(self):
        """Список параметров: имена могут быть опущены или сгруппированы (a, b int)."""
        self.expect("(")
        items, variadic = [], False
        while not self.accept(")"):
            if self.accept("..."):
                items.append((None, self.type_()))
                variadic = True
            else:
                first = self.type_()
                if self.is_(",", ")"):
                    items.append((None, first))
                else:
                    if first[0] != "tname" or "." in first[2]:
                        self.fail("имя параметра")
                    if self.accept("..."):
                        variadic = True
                    items.append((first[2], self.type_()))
            if not self.is_(")"):
                self.expect(",")
        if any(n for n, _ in items):          # a, b int → оба int
            out, typ = [], None
            for n, t in reversed(items):
                if n:
                    typ = t
                    out.append((n, t))
                else:
                    out.append((t[2], typ))
            items = out[::-1]
        if variadic:
            n, t = items[-1]
            items[-1] = (n, ("tslice", t[1], t))
        return items, variadic

    # -- типы
    def type_(self):
        ln = self.line
        if self.k == "id":
            name = self.ident()
            if self.accept("."):
                name += "." + self.ident()
            return ("tname", ln, name)
        if self.accept("*"):
            return ("tptr", ln, self.type_())
        if self.accept("("):
            t = self.type_()
            self.expect(")")
            return t
        if self.accept("["):
            if self.accept("]"):
                return ("tslice", ln, self.type_())
            if self.accept("..."):
                n = None
            else:
                self.lev += 1
                n = self.expr()
                self.lev -= 1
            self.expect("]")
            return ("tarray", ln, n, self.type_())
        if self.accept("map"):
            self.expect("[")
            key = self.type_()
            self.expect("]")
            return ("tmap", ln, key, self.type_())
        if self.accept("<-"):
            self.expect("chan")
            return ("tchan", ln, "recv", self.type_())
        if self.accept("chan"):
            d = "send" if self.accept("<-") else None
            return ("tchan", ln, d, self.type_())
        if self.accept("func"):
            return ("tfunc", ln, self.signature())
        if self.accept("struct"):
            self.expect("{")
            fields = []
            while not self.accept("}"):
                if self.accept("*"):
                    t = ("tptr", ln, self.type_())
                    fields.append((t[2][2].split(".")[-1], t, True))
                else:
                    names = [self.ident()]
                    if self.is_(";", "}", "."):
                        full = names[0] + ("." + self.ident() if self.accept(".") else "")
                        fields.append((full.split(".")[-1], ("tname", ln, full), True))
                    else:
                        while self.accept(","):
                            names.append(self.ident())
                        t = self.type_()
                        fields.extend((n, t, False) for n in names)
                if self.k == "str":            # тег поля
                    self.i += 1
                self.end()
            return ("tstruct", ln, fields)
        if self.accept("interface"):
            self.expect("{")
            meths, embeds = [], []
            while not self.accept("}"):
                name = self.ident()
                if self.is_("("):
                    meths.append((name, self.signature()))
                else:
                    embeds.append(("tname", ln, name))
                self.end()
            return ("tiface", ln, meths, embeds)
        self.fail("тип")

    # -- объявления
    def decl(self) -> list:
        out = []
        kind = self.v
        self.i += 1
        state = {"iota": 0, "last": None}

        def one():
            ln = self.line
            if kind == "type":
                name = self.ident()
                alias = self.accept("=")
                out.append(("type", ln, name, self.type_(), alias))
                return
            names = [self.ident()]
            while self.accept(","):
                names.append(self.ident())
            typ = None if self.is_("=", ";", ")") else self.type_()
            vals = self.expr_list() if self.accept("=") else None
            if kind == "const":
                if vals is None:
                    if state["last"] is None:
                        self.fail("значение константы")
                    typ, vals = state["last"]
                state["last"] = (typ, vals)
                out.append(("const", ln, names, typ, vals, state["iota"]))
                state["iota"] += 1
            else:
                out.append(("var", ln, names, typ, vals))
        self.group(one)
        return out

    # -- операторы
    def block(self) -> list:
        self.expect("{")
        lev, self.lev = self.lev, 0
        out = self.stmts()
        self.expect("}")
        self.lev = lev
        return out

    def stmts(self) -> list:
        out = []
        while not self.is_("}", "case", "default") and self.k != "eof":
            if self.accept(";"):
                continue
            out.append(self.stmt())
            self.end()
        return out

    def stmt(self):
        ln = self.line
        if self.k == "kw":
            w = self.v
            if w in ("var", "const", "type"):
                return ("decl", ln, self.decl())
            if w == "return":
                self.i += 1
                return ("return", ln, [] if self.is_(";", "}") else self.expr_list())
            if w == "if":
                return self.if_()
            if w == "for":
                return self.for_()
            if w == "switch":
                return self.switch()
            if w == "select":
                return self.select()
            if w in ("break", "continue", "fallthrough"):
                self.i += 1
                if self.k == "id":
                    raise GoError(f"строка {ln}: метки в тренажёре не поддерживаются")
                return (w, ln)
            if w in ("go", "defer"):
                self.i += 1
                call = self.expr()
                if call[0] != "call":
                    raise GoError(f"строка {ln}: expression in {w} must be function call")
                return (w, ln, call)
            if w == "goto":
                raise GoError(f"строка {ln}: goto в тренажёре нет")
        if self.is_("{"):
            return ("block", ln, self.block())
        return self.simple()

    def simple(self, rng=False):
        ln = self.line
        if rng and self.is_("range"):
            self.i += 1
            return ("range", ln, [], False, self.expr())
        left = self.expr_list()
        if self.k == "op" and self.v in ASSIGN:
            op = self.v
            self.i += 1
            if rng and self.accept("range"):
                return ("range", ln, left, op == ":=", self.expr())
            right = self.expr_list()
            if op == ":=":
                for x in left:
                    if x[0] != "name":
                        raise GoError(f"строка {ln}: слева от := должны быть имена")
                return ("define", ln, [x[2] for x in left], right)
            if op == "=":
                return ("assign", ln, left, right)
            return ("opassign", ln, op[:-1], left[0], right[0])
        if self.is_("++", "--"):
            op = self.v[0]
            self.i += 1
            return ("opassign", ln, op, left[0], ("int", ln, 1))
        if self.accept("<-"):
            return ("send", ln, left[0], self.expr())
        return ("expr", ln, left[0])

    def if_(self):
        ln = self.line
        self.expect("if")
        lev, self.lev = self.lev, -1
        init, cond = None, None
        if self.is_("{"):
            self.fail("условие")
        if not self.is_(";"):
            cond = self.simple()
        if self.accept(";"):
            init, cond = cond, self.simple()
        self.lev = lev
        if cond is None or cond[0] != "expr":
            raise GoError(f"строка {ln}: условие if должно быть выражением bool (сравнение — это ==)")
        body = self.block()
        other = None
        if self.accept("else"):
            other = [self.if_()] if self.is_("if") else self.block()
        return ("if", ln, init, cond[2], body, other)

    def for_(self):
        ln = self.line
        self.expect("for")
        lev, self.lev = self.lev, -1
        init = cond = post = None
        if not self.is_("{"):
            if not self.is_(";"):
                init = self.simple(rng=True)
            if init is not None and init[0] == "range":
                self.lev = lev
                return ("forrange", ln, *init[2:], self.block())
            if self.is_(";"):
                self.i += 1
                if not self.is_(";"):
                    cond = self.simple()
                self.expect(";")
                if not self.is_("{"):
                    post = self.simple()
            else:
                init, cond = None, init
        self.lev = lev
        if cond is not None and cond[0] != "expr":
            raise GoError(f"строка {ln}: условие for должно быть выражением bool")
        return ("for", ln, init, cond and cond[2], post, self.block())

    def switch(self):
        ln = self.line
        self.expect("switch")
        lev, self.lev = self.lev, -1
        init = tag = None
        if not self.is_("{"):
            if not self.is_(";"):
                tag = self.simple()
            if self.accept(";"):
                init, tag = tag, None
                if not self.is_("{"):
                    tag = self.simple()
        self.lev = lev
        tsw = None
        if tag is not None:
            if tag[0] == "define" and tag[3][0][0] == "typesw":
                tsw = (tag[2][0], tag[3][0][2])
            elif tag[0] == "expr" and tag[2][0] == "typesw":
                tsw = (None, tag[2][2])
            elif tag[0] != "expr":
                raise GoError(f"строка {ln}: неверный заголовок switch")
        self.expect("{")
        cases = []
        while not self.accept("}"):
            cl = self.line
            if self.accept("default"):
                vals = None
            else:
                self.expect("case")
                vals = [self.type_or_nil() if tsw else self.expr()]
                while self.accept(","):
                    vals.append(self.type_or_nil() if tsw else self.expr())
            self.expect(":")
            cases.append((cl, vals, self.stmts()))
        if tsw:
            return ("typeswitch", ln, init, tsw[0], tsw[1], cases)
        return ("switch", ln, init, tag and tag[2], cases)

    def type_or_nil(self):
        if self.k == "id" and self.v == "nil":
            self.i += 1
            return None
        return self.type_()

    def select(self):
        ln = self.line
        self.expect("select")
        self.expect("{")
        cases = []
        while not self.accept("}"):
            cl = self.line
            comm = None
            if not self.accept("default"):
                self.expect("case")
                comm = self.simple()
            self.expect(":")
            cases.append((cl, comm, self.stmts()))
        return ("select", ln, cases)

    # -- выражения
    def expr_list(self) -> list:
        out = [self.expr()]
        while self.accept(","):
            out.append(self.expr())
        return out

    def expr(self, prec=1):
        left = self.unary()
        while self.k == "op" and BINARY.get(self.v, 0) >= prec:
            op, ln = self.v, self.line
            self.i += 1
            left = ("bin", ln, op, left, self.expr(BINARY[op] + 1))
        return left

    def unary(self):
        ln = self.line
        if self.is_("-", "+", "!", "^", "&", "*", "<-"):
            op = self.v
            if op == "<-" and self.t[self.i + 1][1] == "chan":
                return self.primary()
            self.i += 1
            x = self.unary()
            return {"&": ("addr", ln, x), "*": ("deref", ln, x), "<-": ("recv", ln, x)}.get(op, ("un", ln, op, x))
        return self.primary()

    def primary(self):
        ln = self.line
        k, v = self.k, self.v
        if k in ("int", "float", "str", "rune"):
            self.i += 1
            x = (k, ln, v)
        elif k == "id":
            self.i += 1
            x = ("name", ln, v)
        elif self.is_("("):
            self.i += 1
            self.lev += 1
            x = ("paren", ln, self.expr())
            self.lev -= 1
            self.expect(")")
        elif self.is_("func"):
            self.i += 1
            sig = self.signature()
            if self.is_("{"):
                lev, self.lev = self.lev, 0
                x = ("funclit", ln, sig, self.block(), self.t[self.i - 1][2])
                self.lev = lev
            else:
                x = ("type", ln, ("tfunc", ln, sig))
        elif self.is_("[", "map", "chan", "struct", "interface", "*", "<-"):
            x = ("type", ln, self.type_())
            if self.is_("{"):
                x = self.composite(x[2])
        else:
            self.fail("выражение")
        while True:
            ln = self.line
            if self.accept("."):
                if self.accept("("):
                    if self.accept("type"):
                        self.expect(")")
                        x = ("typesw", ln, x)
                    else:
                        t = self.type_()
                        self.expect(")")
                        x = ("assert", ln, x, t)
                else:
                    x = ("sel", ln, x, self.ident())
            elif self.accept("("):
                self.lev += 1
                args, spread = [], False
                while not self.accept(")"):
                    args.append(self.expr())
                    if self.accept("..."):
                        spread = True
                    if not self.is_(")"):
                        self.expect(",")
                self.lev -= 1
                x = ("call", ln, x, args, spread)
            elif self.accept("["):
                self.lev += 1
                lo = None if self.is_(":") else self.expr()
                if self.accept(":"):
                    hi = None if self.is_("]", ":") else self.expr()
                    mx = self.expr() if self.accept(":") else None
                    x = ("slice", ln, x, lo, hi, mx)
                else:
                    x = ("index", ln, x, lo)
                self.lev -= 1
                self.expect("]")
            elif self.is_("{") and self.lev >= 0 and self._typeish(x):
                name = x[2] if x[0] == "name" else x[2][2] + "." + x[3]
                x = self.composite(("tname", x[1], name))
            else:
                return x

    @staticmethod
    def _typeish(x) -> bool:
        return x[0] == "name" or (x[0] == "sel" and x[2][0] == "name")

    def composite(self, typ):
        ln = self.line
        self.expect("{")
        lev, self.lev = self.lev, 0
        items = []

        def val():
            if self.is_("{"):
                return self.composite(None)
            return self.expr()
        while not self.accept("}"):
            x = val()
            key = None
            if self.accept(":"):
                key, x = x, val()
            items.append((key, x))
            if not self.is_("}"):
                if self.is_(";"):
                    raise GoError(f"строка {self.line}: syntax error: в многострочном литерале после последнего элемента нужна запятая")
                self.expect(",")
        self.lev = lev
        return ("complit", ln, typ, items)
