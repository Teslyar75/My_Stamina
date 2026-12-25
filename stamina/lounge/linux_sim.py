"""Учебный Bash с живым состоянием: файлы, конвейеры, перенаправления, службы.

В отличие от прежних заглушек, команда здесь действительно меняет стенд: ``kill``
убирает процесс, ``>`` создаёт файл, ``chmod`` закрывает доступ, а ``grep`` и ``sort``
работают с настоящим вводом. Состояние целиком принадлежит экземпляру — на веб-сервере
пользователи не видят файлов друг друга. Реальных файлов и процессов стенд не трогает.
"""
from __future__ import annotations

import fnmatch
import re

from .safe_regex import MAX_LINE, RegexError, compile_safe
from .terminal_sim import FILE_CONTENTS, FakeTerminalSimulator

MAX_FILE = 100_000
MAX_STEPS = 3000                 # команд за одну строку: вложенные циклы растут быстро
MAX_NODES = 400
HOME = "/home/orion"
GROUPS = ("ship", "adm", "sudo", "docker")

ACCESS_LOG = """10.0.0.5 GET /health 200
10.0.0.9 POST /login 401
10.0.0.9 POST /login 401
10.0.0.7 GET /ships 200
10.0.0.9 POST /login 401
10.0.0.5 GET /ships 200
10.0.0.8 GET /map 500
10.0.0.9 POST /login 403
10.0.0.7 GET /map 500
10.0.0.5 GET /health 200
"""
CREW_CSV = "name,role,salary\nAda,captain,9500\nBoris,engineer,6200\nChen,pilot,7100\nHana,captain,8600\n"
DEPLOY_SH = "#!/bin/bash\necho \"deploy started\"\necho \"deploy finished\"\n"


class ShellError(Exception):
    def __init__(self, text: str, code: int = 1) -> None:
        super().__init__(text)
        self.text, self.code = text, code


def _node(text: str | None, mode: int, owner: str = "orion", group: str = "ship") -> dict:
    """text is None — каталог."""
    return {"text": text, "mode": mode, "owner": owner, "group": group}


def _bits(node: dict) -> str:
    out = "d" if node["text"] is None else "-"
    for shift in (6, 3, 0):
        n = node["mode"] >> shift & 7
        out += ("r" if n & 4 else "-") + ("w" if n & 2 else "-") + ("x" if n & 1 else "-")
    return out


def _seed_fs() -> dict[str, dict]:
    fs = {p: _node(None, 0o755, "root", "root") for p in
          ("/", "/home", "/var", "/var/log", "/etc", "/etc/systemd", "/etc/systemd/system", "/usr", "/usr/local",
           "/usr/local/bin", "/opt")}
    fs["/tmp"] = _node(None, 0o777, "root", "root")
    for p in (HOME, HOME + "/ship", HOME + "/ship/data", HOME + "/ship/logs"):
        fs[p] = _node(None, 0o755)
    for path, lines in FILE_CONTENTS.items():
        if path in ("/var/log/syslog", "/var/log/auth.log"):
            fs[path] = _node("\n".join(lines) + "\n", 0o640, "root", "adm")
        elif path.startswith("/home/orion") or path == "/var/log/app.log":
            fs[path] = _node("\n".join(lines) + "\n", 0o644)
        elif path.startswith(("/etc", "/var")):
            fs[path] = _node("\n".join(lines) + "\n", 0o644, "root", "root")
    fs["/var/log/bootstrap.log"] = _node("", 0o644, "root", "root")
    fs["/etc/shadow"] = _node("root:!:20000::::::\norion:$y$j9T$secret:20000::::::\n", 0o640, "root", "shadow")
    fs["/etc/hosts"] = _node("127.0.0.1 localhost\n10.0.0.5 orion\n10.0.0.6 vega\n", 0o644, "root", "root")
    fs["/tmp/logs.tar.gz"] = _node("", 0o644)
    fs[HOME + "/notes.md"] = _node("# Заметки\n- проверить радио\n- TODO: обновить карту\n- TODO: бэкап\n", 0o644)
    fs[HOME + "/ship/access.log"] = _node(ACCESS_LOG, 0o644)
    fs[HOME + "/ship/crew.csv"] = _node(CREW_CSV, 0o644)
    fs[HOME + "/ship/deploy.sh"] = _node(DEPLOY_SH, 0o644)
    fs[HOME + "/ship/config.yml"] = _node("name: orion\nport: 8080\nlog_level: info\n", 0o644)
    for name, text in (("radio.log", "ok\nERROR timeout\nok\n"), ("lab.log", "ok\nok\n"),
                       ("base.log", "ERROR disk\nERROR disk\nok\n")):
        fs[f"{HOME}/ship/logs/{name}"] = _node(text, 0o644)
    return fs


def _seed_procs() -> dict[int, list[str]]:
    return {1: ["root", "0.0", "0.1", "/sbin/init"], 412: ["root", "0.1", "0.2", "/usr/bin/dockerd"],
            812: ["root", "0.0", "0.1", "sshd"], 1234: ["orion", "0.3", "0.4", "bash"],
            2048: ["orion", "1.2", "2.1", "python -m stamina"],
            3777: ["orion", "97.5", "8.4", "./runaway --loop"]}


class LinuxSimulator(FakeTerminalSimulator):
    """Bash: своё состояние поверх общего разбора старых команд."""

    def __init__(self) -> None:
        super().__init__()
        self.fs = _seed_fs()
        self.procs = _seed_procs()
        self.units = {"orion": ["active", "enabled"], "base": ["active", "enabled"],
                      "radio": ["inactive", "disabled"], "sshd": ["active", "enabled"]}
        self.env = {"HOME": HOME, "USER": "orion", "PATH": "/usr/local/bin:/usr/bin:/bin",
                    "SHIP_MODE": "patrol", "LOG_LEVEL": "info"}
        self.exported = set(self.env)
        self.status = 0
        self.root = False
        self._depth = 0

    # ═══ вход ═══
    def execute(self, cmd: str) -> tuple[str, int]:
        line = cmd.strip()
        self.calls.append(line)
        self._steps = 0
        try:
            out, code = self._list(line, "")
        except ShellError as exc:
            out, code = exc.text, exc.code
        except RegexError as exc:
            out, code = f"{exc}\n", 2
        except RecursionError:
            out, code = "bash: слишком глубокая вложенность\n", 2
        finally:
            self.root, self._depth = False, 0
        self.status = code
        self.last_output = out
        return out[:20000], code

    # ═══ разбор ═══
    @staticmethod
    def _split(line: str, ops: tuple[str, ...]) -> list[tuple[str, str]]:
        """[(команда, оператор после неё)] с учётом кавычек и $( )."""
        parts, buf, quote, depth, i = [], "", "", 0, 0
        while i < len(line):
            ch = line[i]
            if ch == "\\" and quote != "'" and i + 1 < len(line):
                buf += line[i:i + 2]
                i += 2
                continue
            if quote:
                quote = "" if ch == quote else quote
            elif ch in "\"'":
                quote = ch
            elif line.startswith("$(", i):
                depth += 1
            elif ch == ")" and depth:
                depth -= 1
            elif not depth:
                op = next((o for o in ops if line.startswith(o, i)), "")
                if op == "&" and (line[i - 1:i] in (">", "&") or line[i + 1:i + 2] == ">"):
                    op = ""
                if op:
                    parts.append((buf.strip(), op))
                    buf = ""
                    i += len(op)
                    continue
            buf += ch
            i += 1
        if quote:
            raise ShellError(f"bash: не закрыта кавычка {quote}\n", 2)
        parts.append((buf.strip(), ""))
        return parts

    def _list(self, line: str, stdin: str) -> tuple[str, int]:
        self._depth += 1
        if self._depth > 20:
            raise RecursionError
        loop = re.fullmatch(r"for\s+(\w+)\s+in\s+(.+?)\s*;\s*do\s+(.+?)\s*;?\s*done\s*(\|.*)?", line, re.S)
        if loop:
            out, code = "", 0
            for word in self._words(loop[2])[:100]:
                self.env[loop[1]] = word
                text, code = self._list(loop[3], "")
                out += text
            if loop[4]:
                return self._pipeline(loop[4][1:].strip(), out, fed=True)
            return out, code
        cond = re.fullmatch(r"if\s+(.+?)\s*;\s*then\s+(.+?)\s*;?\s*(?:else\s+(.+?)\s*;?\s*)?fi", line, re.S)
        if cond:
            text, code = self._list(cond[1], "")
            branch = cond[2] if code == 0 else cond[3]
            more = self._list(branch, "") if branch else ("", 0)
            return text + more[0], more[1]
        out, code, skip = "", 0, False
        for cmd, op in self._split(line, ("&&", "||", ";", "&")):
            if cmd and not skip:
                text, code = self._pipeline(cmd, stdin)
                self.status = code
                out += text
            elif not cmd and op in ("&&", "||"):
                raise ShellError(f"bash: syntax error near unexpected token `{op}'\n", 2)
            skip = (op == "&&" and code != 0) or (op == "||" and code == 0)
        self._depth -= 1
        return out, code

    def _pipeline(self, line: str, stdin: str, fed: bool = False) -> tuple[str, int]:
        err_all, code = "", 0
        stages = self._split(line, ("|",))
        for i, (cmd, op) in enumerate(stages):
            if not cmd:
                raise ShellError("bash: syntax error near unexpected token `|'\n", 2)
            stdin, err, code = self._simple(cmd, stdin, piped=bool(op), fed=fed or i > 0)
            err_all += err
        return err_all + stdin, code

    def _simple(self, cmd: str, stdin: str, piped: bool, fed: bool = False) -> tuple[str, str, int]:
        """Одна команда с перенаправлениями → (stdout, stderr, код)."""
        self._steps = getattr(self, "_steps", 0) + 1
        if self._steps > MAX_STEPS:
            raise ShellError("bash: слишком много команд за раз — похоже на бесконечный цикл\n", 2)
        stdin = stdin[:MAX_FILE * 2]
        words = self._words(cmd)
        redirects, args, i = [], [], 0
        raw_ops = self._ops
        while i < len(words):
            if i in raw_ops:
                op = words[i]
                if op == "2>&1":
                    redirects.append((op, ""))
                    i += 1
                    continue
                if i + 1 >= len(words):
                    raise ShellError("bash: syntax error near unexpected token `newline'\n", 2)
                redirects.append((op, words[i + 1]))
                i += 2
                continue
            args.append(words[i])
            i += 1
        for op, path in redirects:
            if op == "<":
                stdin, fed = self._read(path, "bash"), True
        name = args[0] if args else ""
        if args and re.fullmatch(r"\w+=.*", name, re.S) and len(args) == 1:
            key, _, val = name.partition("=")
            self.env[key] = val
            return "", "", 0
        was_root = self.root
        err, code = "", 0
        try:
            out, code = self._call(args, stdin, fed) if args else ("", 0)
        except ShellError as exc:
            out, err, code = getattr(exc, "partial", ""), exc.text, exc.code
        finally:
            self.root = was_root
        for op, path in redirects:
            if op == "2>&1":
                out, err = out + err, ""
            elif op in (">", ">>"):
                self._write(path, out, append=op == ">>", who="bash")
                out = ""
            elif op in ("2>", "2>>"):
                if path != "/dev/null":
                    self._write(path, err, append=op == "2>>", who="bash")
                err = ""
            elif op == "&>":
                self._write(path, out + err, append=False, who="bash")
                out = err = ""
        return out, err, code

    def _words(self, cmd: str) -> list[str]:
        """Слова с раскрытием переменных, $( ), ~ и масок. ``self._ops`` — номера операторов."""
        self_ops: set[int] = set()
        out: list[str] = []
        i, n = 0, len(cmd)
        while i < n:
            if cmd[i].isspace():
                i += 1
                continue
            if cmd[i] == "#":
                break
            op = re.match(r"2>&1|2>>|2>|&>|>>|>|<", cmd[i:])
            if op:
                self_ops.add(len(out))
                out.append(op[0])
                i += len(op[0])
                continue
            word, quoted, glob = "", False, False
            splits: list[str] | None = None
            while i < n and not cmd[i].isspace():
                ch = cmd[i]
                if ch == "'":
                    end = cmd.index("'", i + 1)
                    word += cmd[i + 1:end]
                    quoted, i = True, end + 1
                elif ch == '"':
                    i += 1
                    quoted = True
                    while cmd[i] != '"':
                        if cmd[i] == "\\" and cmd[i + 1] in '"\\$`':
                            word += cmd[i + 1]
                            i += 2
                        elif cmd[i] == "$":
                            val, i = self._dollar(cmd, i)
                            word += val
                        else:
                            word += cmd[i]
                            i += 1
                    i += 1
                elif ch == "\\" and i + 1 < n:
                    word += cmd[i + 1]
                    i += 2
                elif ch == "$":
                    val, i = self._dollar(cmd, i)
                    pieces = val.split()
                    if len(pieces) > 1 and not quoted:
                        splits = [word + pieces[0], *pieces[1:-1]]
                        word = pieces[-1]
                    else:
                        word += val.strip("\n") if not quoted else val
                elif ch in "<>" and not re.fullmatch(r"\w+=.*", word or " "):
                    break
                else:
                    glob = glob or ch in "*?["
                    word += ch
                    i += 1
            if splits:
                out.extend(splits)
            if word.startswith("~") and not quoted and (len(word) == 1 or word[1] == "/"):
                word = HOME + word[1:]
            if glob and not quoted:
                hits = self._glob(word)
                out.extend(hits or [word])
            elif word or quoted:
                brace = re.fullmatch(r"(.*)\{([^{}]*,[^{}]*)\}(.*)", word) if not quoted else None
                out.extend([brace[1] + x + brace[3] for x in brace[2].split(",")] if brace else [word[:MAX_FILE]])
        self._ops = self_ops
        return out

    def _dollar(self, s: str, i: int) -> tuple[str, int]:
        if s.startswith("$(", i):
            depth, j = 1, i + 2
            while j < len(s) and depth:
                depth += (s[j] == "(") - (s[j] == ")")
                j += 1
            keep = getattr(self, "_ops", set())
            text, _ = self._list(s[i + 2:j - 1], "")
            self._ops = keep
            return text.rstrip("\n"), j
        m = re.compile(r"\$(?:\{(\w+)\}|(\w+)|(\?))").match(s, i)
        if not m:
            return "$", i + 1
        if len(self.env.get(m[1] or m[2] or "", "")) > MAX_FILE // 10:
            raise ShellError("bash: значение переменной слишком длинное для тренажёра\n", 2)
        if m[3]:
            return str(self.status), m.end()
        return self.env.get(m[1] or m[2], ""), m.end()

    def _glob(self, pattern: str) -> list[str]:
        head, _, tail = pattern.rpartition("/")
        base = self._resolve(head or ("/" if pattern.startswith("/") else "."))
        names = [n for n in self._children(base) if fnmatch.fnmatchcase(n, tail)
                 and (not n.startswith(".") or tail.startswith("."))]
        return [f"{head}/{n}" if "/" in pattern else n for n in names]

    # ═══ файлы ═══
    def _children(self, path: str) -> list[str]:
        pre = path.rstrip("/") + "/"
        return sorted(p[len(pre):] for p in self.fs if p.startswith(pre) and p != path and "/" not in p[len(pre):])

    def _can(self, node: dict, bit: int) -> bool:
        if self.root:
            return True
        if node["owner"] == "orion":
            shift = 6
        else:
            shift = 3 if node["group"] in GROUPS else 0
        return bool(node["mode"] >> shift & bit)

    def _get(self, path: str, who: str) -> tuple[str, dict]:
        full = self._resolve(path)
        node = self.fs.get(full)
        if node is None:
            raise ShellError(f"{who}: {path}: No such file or directory\n")
        return full, node

    def _read(self, path: str, who: str) -> str:
        if path == "/dev/null":
            return ""
        _, node = self._get(path, who)
        if node["text"] is None:
            raise ShellError(f"{who}: {path}: Is a directory\n")
        if not self._can(node, 4):
            raise ShellError(f"{who}: {path}: Permission denied\n")
        return node["text"]

    def _parent(self, full: str, shown: str, who: str) -> None:
        up = full.rsplit("/", 1)[0] or "/"
        node = self.fs.get(up)
        if node is None or node["text"] is not None:
            raise ShellError(f"{who}: {shown}: No such file or directory\n")
        if not self._can(node, 2):
            raise ShellError(f"{who}: {shown}: Permission denied\n")

    def _put(self, full: str, node: dict) -> None:
        if len(self.fs) >= MAX_NODES and full not in self.fs:
            raise ShellError("bash: No space left on device (в учебной системе слишком много файлов)\n")
        self.fs[full] = node

    def _write(self, path: str, text: str, append: bool, who: str) -> None:
        if path == "/dev/null":
            return
        full = self._resolve(path)
        node = self.fs.get(full)
        if node is None:
            self._parent(full, path, who)
            self._put(full, node := _node("", 0o644, *(("root", "root") if self.root else ())))
        elif node["text"] is None:
            raise ShellError(f"{who}: {path}: Is a directory\n")
        elif not self._can(node, 2):
            raise ShellError(f"{who}: {path}: Permission denied\n")
        node["text"] = ((node["text"] if append else "") + text)[:MAX_FILE]

    # ═══ вызов ═══
    def _call(self, args: list[str], stdin: str, fed: bool) -> tuple[str, int]:
        name, rest = args[0], args[1:]
        if "/" in name:
            return self._script(name)
        fn = getattr(self, "c_" + name.replace("-", "_"), None)
        if fn is not None:
            res = fn(rest, stdin if fed else None)
            return res if isinstance(res, tuple) else (res or "", 0)
        known = {"whoami", "hostname", "groups", "uname", "uptime", "top", "free", "netstat", "ping", "curl",
                 "wget", "service", "gzip", "gunzip", "ssh", "scp", "rsync", "ssh-keygen", "apt", "apt-get", "dnf",
                 "yum", "pacman", "nano", "vim", "vi", "clear", "sleep", "ip", "ifconfig", "dig", "nslookup", "host",
                 "nice", "date", "less", "more", "bat", "ss", "df"}
        if name in ("less", "more", "bat"):
            return self._call(["cat", *rest], stdin, fed)
        if name in known:
            if name == "ping" and "-c" in rest:
                rest = [a for i, a in enumerate(rest) if a != "-c" and (i == 0 or rest[i - 1] != "-c")]
            text = "root\n" if name == "whoami" and self.root else self._linux(name, rest, " ".join(args))
            return text, 0
        raise ShellError(f"bash: {name}: command not found\n", 127)

    def _script(self, path: str) -> tuple[str, int]:
        _, node = self._get(path, "bash")
        if node["text"] is None:
            raise ShellError(f"bash: {path}: Is a directory\n", 126)
        if not (node["mode"] & 0o111):
            raise ShellError(f"bash: {path}: Permission denied\n", 126)
        return self._run_text(node["text"])

    def _run_text(self, text: str) -> tuple[str, int]:
        out, code = "", 0
        for line in text.splitlines()[:200]:
            if line.strip() and not line.lstrip().startswith("#"):
                piece, code = self._list(line.strip(), "")
                out += piece
        return out, code

    @staticmethod
    def _opts(args: list[str], with_value: str = "") -> tuple[set[str], dict[str, str], list[str]]:
        """Короткие ключи вразбивку и вместе (-la), ключи со значением (-n 5, -n5)."""
        flags, vals, rest = set(), {}, []
        i = 0
        while i < len(args):
            a = args[i]
            if a == "--":
                rest += args[i + 1:]
                break
            if a.startswith("--"):
                flags.add(a)
            elif a.startswith("-") and len(a) > 1:
                j = 1
                while j < len(a):
                    c = a[j]
                    if c in with_value:
                        if a[j + 1:]:
                            vals[c] = a[j + 1:]
                        else:
                            i += 1
                            if i >= len(args):
                                raise ShellError(f"option requires an argument -- '{c}'\n", 2)
                            vals[c] = args[i]
                        break
                    flags.add(c)
                    j += 1
            else:
                rest.append(a)
            i += 1
        return flags, vals, rest

    def _input(self, paths: list[str], stdin: str | None, who: str) -> str:
        if paths:
            return "".join(self._read(p, who) if p != "-" else stdin or "" for p in paths)
        if stdin is None:
            raise ShellError(f"{who}: ждёт ввод с клавиатуры — укажи файл или подай данные через |\n")
        return stdin

    # ═══ команды ═══
    def c_pwd(self, _a, _i):
        return self.cwd + "\n"

    def c_id(self, _a, _i):
        if self.root:
            return "uid=0(root) gid=0(root) groups=0(root)\n"
        return "uid=1000(orion) gid=1000(ship) groups=1000(ship),4(adm),27(sudo),999(docker)\n"

    def c_groups(self, _a, _i):
        return "ship adm sudo docker\n"

    def c_true(self, _a, _i):
        return "", 0

    def c_false(self, _a, _i):
        return "", 1

    def c_cd(self, a, _i):
        target = self._resolve(a[0] if a and a[0] != "-" else (self.env.get("OLDPWD", HOME) if a else HOME))
        node = self.fs.get(target)
        shown = a[0] if a else target
        if node is None:
            raise ShellError(f"bash: cd: {shown}: No such file or directory\n")
        if node["text"] is not None:
            raise ShellError(f"bash: cd: {shown}: Not a directory\n")
        self.env["OLDPWD"], self.cwd = self.cwd, target

    def c_ls(self, a, _i):
        flags, _, paths = self._opts(a)
        out, many = [], len(paths) > 1
        err = ""

        def row(name, node):
            if "l" not in flags:
                return name
            size = 4096 if node["text"] is None else len(node["text"].encode())
            human = f"{size / 1024:.1f}K" if "h" in flags and size >= 1024 else str(size)
            return f"{_bits(node)} 1 {node['owner']} {node['group']:<5} {human:>6} Nov 21 10:00 {name}"
        for p in paths or ["."]:
            full = self._resolve(p)
            node = self.fs.get(full)
            if node is None:
                err += f"ls: cannot access '{p}': No such file or directory\n"
                continue
            if node["text"] is not None or "d" in flags:
                out.append(row(p, node))
                continue
            if many:
                out.append(f"{p}:")
            names = [n for n in self._children(full) if "a" in flags or not n.startswith(".")]
            if "S" in flags:
                names.sort(key=lambda n: -len(self.fs[full.rstrip("/") + "/" + n]["text"] or ""))
            if "l" in flags:
                out.append(f"total {4 * len(names)}")
            out += [row(n, self.fs[full.rstrip("/") + "/" + n]) for n in names]
        text = "\n".join(out) + ("\n" if out else "")
        return self._partial(text, err) if err else text

    @staticmethod
    def _partial(text: str, err: str, code: int = 1):
        exc = ShellError(err, code)
        exc.partial = text
        raise exc

    def c_cat(self, a, i):
        flags, _, paths = self._opts(a)
        text = self._input(paths, i, "cat")
        if "n" in flags:
            return "".join(f"{n:>6}\t{ln}\n" for n, ln in enumerate(text.splitlines(), 1))
        return text

    def _headtail(self, a, i, who):
        a = [f"-n{x[1:]}" if re.fullmatch(r"-\d+", x) else x for x in a]
        _, vals, paths = self._opts(a, "nc")
        lines = self._input(paths, i, who).splitlines(keepends=True)
        n = vals.get("n", "10")
        if not re.fullmatch(r"[+-]?\d+", n):
            raise ShellError(f"{who}: invalid number of lines: '{n}'\n")
        k = int(n)
        if who == "head":
            return "".join(lines[:k] if k >= 0 else lines[:k])
        return "".join(lines[k - 1:] if n.startswith("+") else (lines[-abs(k):] if k else []))

    def c_head(self, a, i):
        return self._headtail(a, i, "head")

    def c_tail(self, a, i):
        return self._headtail([x for x in a if x != "-f"], i, "tail")

    def c_grep(self, a, i):
        flags, vals, rest = self._opts(a, "eAB")
        if "e" in vals:
            rest = [vals["e"], *rest]
        if not rest:
            raise ShellError("usage: grep [-ivnclroE] ШАБЛОН [ФАЙЛ...]\n", 2)
        pat, paths = rest[0], rest[1:]
        if "F" in flags:
            pat = re.escape(pat)
        elif not flags & {"E", "P"}:          # в базовом grep + ? | ( ) { } — обычные символы
            pat = re.sub(r"(?<!\\)([+?|(){}])", r"\\\1", pat).replace("\\\\", "\\") if re.search(r"[+?|(){}]", pat) \
                and "\\" not in pat else re.sub(r"\\([|+?(){}])", r"\1", pat)
        rx = compile_safe(rf"\b(?:{pat})\b" if "w" in flags else pat, re.I if "i" in flags else 0)
        files, err = [], ""
        rec = bool(flags & {"r", "R"})
        for p in paths or (["."] if rec else []):
            full = self._resolve(p)
            node = self.fs.get(full)
            if node is not None and node["text"] is None:
                if not rec:
                    err += f"grep: {p}: Is a directory\n"
                    continue
                pre = full.rstrip("/") + "/"
                files += [(p.rstrip("/") + "/" + f[len(pre):], f) for f in sorted(self.fs)
                          if f.startswith(pre) and self.fs[f]["text"] is not None]
            else:
                files.append((p, p))
        sources = []
        for shown, f in files:
            try:
                sources.append((shown, self._read(f, "grep")))
            except ShellError as exc:
                err += exc.text
        if not paths and not rec:
            sources = [("(standard input)", self._input([], i, "grep"))]
        label = (len(sources) > 1 or rec) and "h" not in flags
        out, found = [], False
        after, before = int(vals.get("A", 0)), int(vals.get("B", 0))
        for shown, text in sources:
            lines = text.splitlines()
            hits = [n for n, ln in enumerate(lines) if bool(rx.search(ln[:MAX_LINE])) != ("v" in flags)]
            found = found or bool(hits)
            pre = f"{shown}:" if label else ""
            if "l" in flags:
                out += [shown] if hits else []
            elif "c" in flags:
                out.append(f"{pre}{len(hits)}")
            elif "o" in flags:
                out += [pre + m[0] for n in hits for m in rx.finditer(lines[n][:MAX_LINE]) if m[0]]
            else:
                show = sorted({k for n in hits for k in range(max(0, n - before), min(len(lines), n + after + 1))})
                out += [pre + (f"{n + 1}:" if "n" in flags else "") + lines[n] for n in show]
        text = "\n".join(out) + ("\n" if out else "")
        if "q" in flags:
            text = ""
        return self._partial(text, err, 2) if err else (text, 0 if found else 1)

    def c_find(self, a, _i):
        start = a[0] if a and not a[0].startswith("-") else "."
        full, _ = self._get(start, "find")
        tests, k = a[1:] if a and not a[0].startswith("-") else a, 0
        checks, delete, exe = [], False, None
        while k < len(tests):
            t, v = tests[k], tests[k + 1] if k + 1 < len(tests) else ""
            k += 2
            if t in ("-name", "-iname"):
                low = t == "-iname"
                checks.append(lambda p, n, v=v, low=low: fnmatch.fnmatchcase(
                    p.rsplit("/", 1)[-1].lower() if low else p.rsplit("/", 1)[-1], v.lower() if low else v))
            elif t == "-type":
                checks.append(lambda p, n, v=v: (n["text"] is None) == (v == "d"))
            elif t == "-size":
                m = re.fullmatch(r"([+-]?)(\d+)([ckM]?)", v)
                if not m:
                    raise ShellError(f"find: invalid -size type `{v}'\n")
                lim = int(m[2]) * {"c": 1, "k": 1024, "M": 1 << 20, "": 512}[m[3]]
                checks.append(lambda p, n, s=m[1], lim=lim: (lambda z: z > lim if s == "+" else z < lim if s == "-"
                                                             else z == lim)(len((n["text"] or "").encode())))
            elif t == "-empty":
                k -= 1
                checks.append(lambda p, n: n["text"] == "" or n["text"] is None and not self._children(p))
            elif t == "-perm":
                checks.append(lambda p, n, v=v: n["mode"] == int(v, 8))
            elif t == "-maxdepth":
                checks.append(lambda p, n, v=int(v or 0): p[len(full.rstrip("/")):].count("/") <= v)
            elif t == "-delete":
                k -= 1
                delete = True
            elif t == "-exec":
                end = next((j for j in range(k - 1, len(tests)) if tests[j] in (";", "+")), len(tests))
                exe, k = tests[k - 1:end], end + 1
            else:
                raise ShellError(f"find: unknown predicate `{t}'\n")
        pre = full.rstrip("/") + "/"
        hits = [p for p in sorted(self.fs) if (p == full or p.startswith(pre)) and all(c(p, self.fs[p]) for c in checks)]
        shown = [start.rstrip("/") + p[len(full.rstrip("/")):] if p != full else start for p in hits]
        if delete:
            self.c_rm(["-r", *hits], None) if hits else None
            return ""
        if exe:
            return "".join(self._call([p if w == "{}" else w for w in exe], "", False)[0] for p in shown)
        return "\n".join(shown) + ("\n" if shown else "")

    def c_wc(self, a, i):
        flags, _, paths = self._opts(a)
        rows = []
        for p in paths or [None]:
            text = self._input([p] if p else [], i, "wc")
            nums = {"l": text.count("\n"), "w": len(text.split()), "c": len(text.encode())}
            rows.append(([nums[f] for f in "lwc" if f in flags or not flags], p))
        if len(rows) > 1:
            rows.append(([sum(r[0][j] for r in rows) for j in range(len(rows[0][0]))], "total"))
        out = ""
        for nums, p in rows:
            out += (" ".join(f"{n}" for n in nums) if len(nums) == 1 else " ".join(f"{n:>3}" for n in nums))
            out += f" {p}\n" if p else "\n"
        return out

    def c_sort(self, a, i):
        flags, vals, paths = self._opts(a, "kto")
        lines = self._input(paths, i, "sort").splitlines()
        num = "n" in flags or "h" in flags
        field = re.match(r"(\d+)(?:,\d+)?([nr]*)", vals.get("k", ""))
        rev = "r" in flags or bool(field and "r" in field[2])
        num = num or bool(field and "n" in field[2])

        def key(ln):
            if field:
                parts = ln.split(vals["t"]) if "t" in vals else ln.split()
                ln = parts[int(field[1]) - 1] if len(parts) >= int(field[1]) else ""
            if num:
                m = re.match(r"\s*(-?\d+(?:\.\d+)?)", ln)
                return float(m[1]) if m else 0.0
            return ln
        lines.sort(key=key, reverse=rev)
        if "u" in flags:
            lines = list(dict.fromkeys(lines))
        return "\n".join(lines) + ("\n" if lines else "")

    def c_uniq(self, a, i):
        flags, _, paths = self._opts(a)
        groups: list[list] = []
        for ln in self._input(paths, i, "uniq").splitlines():
            if groups and groups[-1][1] == ln:
                groups[-1][0] += 1
            else:
                groups.append([1, ln])
        if "d" in flags:
            groups = [g for g in groups if g[0] > 1]
        return "".join((f"{n:>7} {ln}\n" if "c" in flags else ln + "\n") for n, ln in groups)

    def c_cut(self, a, i):
        _, vals, paths = self._opts(a, "dfc")
        spec = vals.get("f") or vals.get("c")
        if not spec:
            raise ShellError("cut: you must specify a list of bytes, characters, or fields\n")
        want = []
        for part in spec.split(","):
            m = re.fullmatch(r"(\d*)-?(\d*)", part)
            if not m or part in ("", "-"):
                raise ShellError(f"cut: invalid field value '{part}'\n")
            lo = int(m[1] or 1)
            want.append((lo, int(m[2] or 10**6) if "-" in part else lo))
        d = vals.get("d", "\t")
        out = ""
        for ln in self._input(paths, i, "cut").splitlines():
            cells = list(ln) if "c" in vals else ln.split(d)
            if "c" not in vals and d not in ln:
                out += ln + "\n"
                continue
            pick = [c for n, c in enumerate(cells, 1) if any(lo <= n <= hi for lo, hi in want)]
            out += ("" if "c" in vals else d).join(pick) + "\n"
        return out

    def c_tr(self, a, i):
        flags, _, sets = self._opts(a)
        text = self._input([], i, "tr")

        def expand(s):
            s = s.replace("[:lower:]", "a-z").replace("[:upper:]", "A-Z").replace("[:space:]", " \\n\\t")
            s = s.replace("\\n", "\n").replace("\\t", "\t")
            return re.sub(r"(.)-(.)", lambda m: "".join(map(chr, range(ord(m[1]), ord(m[2]) + 1))), s)
        if not sets:
            raise ShellError("tr: missing operand\n")
        src = expand(sets[0])
        if "d" in flags:
            return "".join(c for c in text if c not in src)
        if "s" in flags and len(sets) == 1:
            return re.sub("([" + re.escape(src) + r"])\1+", r"\1", text)
        if len(sets) < 2:
            raise ShellError("tr: missing operand after '" + sets[0] + "'\n")
        dst = expand(sets[1])
        dst += dst[-1:] * (len(src) - len(dst))
        return text.translate(str.maketrans(src, dst[:len(src)]))

    def c_sed(self, a, i):
        flags, vals, rest = self._opts(a, "e")
        if "i" in flags and "e" not in vals and not rest:
            raise ShellError("sed: no script\n")
        prog = vals.get("e") or rest.pop(0)
        steps = []
        for cmd in prog.split(";") if not prog.startswith("s") else [prog]:
            m = re.fullmatch(r"\s*(?:(\d+)(?:,(\d+|\$))?|/((?:\\.|[^/])*)/)?\s*(?:s(.)(.*?)(?<!\\)\4(.*?)(?<!\\)\4([gI]*)|([pd]))\s*", cmd)
            if not m:
                raise ShellError(f"sed: непонятная команда: {cmd} (в тренажёре: s/что/чем/g, 2d, /шаблон/d, -n '1,3p')\n")
            steps.append(m)
        targets = rest if "i" in flags else [None]
        out_all = ""
        for path in targets:
            text = self._input([path] if path else rest, i, "sed")
            lines, out = text.splitlines(), []
            for n, ln in enumerate(lines, 1):
                keep = "n" not in flags
                dead = False
                for m in steps:
                    lo, hi, rx = m[1], m[2], m[3]
                    if rx is not None and not compile_safe(rx).search(ln[:MAX_LINE]):
                        continue
                    if lo and not int(lo) <= n <= (len(lines) if hi == "$" else int(hi or lo)):
                        continue
                    if m[8] == "d":
                        dead = True
                        break
                    if m[8] == "p":
                        out.append(ln)
                    elif m[4]:
                        repl = re.sub(r"(?<!\\)&", r"\\g<0>", m[6]).replace("\\/", "/")
                        try:
                            src = m[5].replace("\\/", "/") if "E" in flags else re.sub(r"\\([(){}+?|])", r"\1", m[5])
                            what = compile_safe(src, re.I if "I" in m[7] else 0)
                            ln = what.sub(repl, ln[:MAX_LINE], count=0 if "g" in m[7] else 1)[:MAX_FILE] + ln[MAX_LINE:]
                        except (re.error, IndexError) as exc:
                            raise ShellError(f"sed: {exc}\n") from exc
                if keep and not dead:
                    out.append(ln)
            body = "\n".join(out) + ("\n" if out else "")
            if "i" in flags:
                self._write(path, body, append=False, who="sed")
            else:
                out_all += body
        return out_all

    def c_awk(self, a, i):
        """Подмножество awk: 'условие { print $1, $3 }', NR/NF, суммы в END."""
        _, vals, rest = self._opts(a, "F")
        if not rest:
            raise ShellError("usage: awk [-F разделитель] 'условие { print $1 }' файл\n", 2)
        prog, paths = rest[0].strip(), rest[1:]
        rows = self._input(paths, i, "awk").splitlines()
        blocks = re.findall(r"([^{}]*)\{([^{}]*)\}", prog) or [(prog, "print $0")]
        env: dict[str, float | str] = {}
        out: list[str] = []

        def num(v):
            m = re.match(r"\s*-?\d+(?:\.\d+)?", str(v))
            return float(m[0]) if m else 0.0

        def show(v):
            return str(int(v)) if isinstance(v, float) and v == int(v) else (f"{v:.6g}" if isinstance(v, float) else str(v))

        def atom(tok, cells, n, line):
            tok = tok.strip()
            if tok.startswith('"'):
                return tok[1:-1]
            if tok == "$0":
                return line
            if tok == "$NF":
                return cells[-1] if cells else ""
            if tok.startswith("$"):
                k = int(tok[1:])
                return cells[k - 1] if k <= len(cells) else ""
            if tok == "NR":
                return float(n)
            if tok == "NF":
                return float(len(cells))
            if re.fullmatch(r"\d+(\.\d+)?", tok):
                return float(tok)
            if re.fullmatch(r"\w+", tok):
                return env.get(tok, 0.0)
            m = re.fullmatch(r"(.+?)\s*([*/+-])\s*(.+)", tok)
            if not m:
                raise ShellError(f"awk: в тренажёре не поддерживается: {tok}\n", 2)
            x, y = num(atom(m[1], cells, n, line)), num(atom(m[3], cells, n, line))
            if m[2] == "/" and y == 0:
                raise ShellError("awk: division by zero\n", 2)
            return {"*": x * y, "+": x + y, "-": x - y, "/": x / y if y else 0}[m[2]]

        def true(cond, cells, n, line):
            for part in cond.split("&&"):
                part = part.strip()
                if part.startswith("/"):
                    if not compile_safe(part.strip("/")).search(line[:MAX_LINE]):
                        return False
                    continue
                m = re.fullmatch(r"(.+?)\s*(==|!=|>=|<=|>|<|~)\s*(.+)", part)
                if not m:
                    raise ShellError(f"awk: непонятное условие: {part}\n", 2)
                x = atom(m[1], cells, n, line)
                if m[2] == "~":
                    ok = bool(compile_safe(m[3].strip("/\"")).search(str(x)[:MAX_LINE]))
                else:
                    y = atom(m[3], cells, n, line)
                    if not m[3].startswith('"'):
                        x, y = num(x), num(y)
                    ok = {"==": x == y, "!=": x != y, ">": x > y, "<": x < y, ">=": x >= y, "<=": x <= y}[m[2]]
                if not ok:
                    return False
            return True

        def act(body, cells, n, line):
            for st in filter(None, map(str.strip, body.split(";"))):
                if st.startswith("print"):
                    args = re.findall(r'(?:"[^"]*"|[^,"])+', st[5:]) or ["$0"]
                    row = []
                    for arg in args:
                        bits = re.findall(r'"[^"]*"|[^\s"]+(?:\s*[*/+-]\s*[^\s"]+)*', arg)
                        row.append("".join(show(atom(b, cells, n, line)) for b in bits))
                    out.append(" ".join(row))
                    continue
                m = re.fullmatch(r"(\w+)\s*(\+=|=|\+\+)\s*(.*)", st)
                if not m:
                    raise ShellError(f"awk: в тренажёре не поддерживается: {st}\n", 2)
                old = num(env.get(m[1], 0.0))
                env[m[1]] = old + 1 if m[2] == "++" else (old + num(atom(m[3], cells, n, line)) if m[2] == "+="
                                                          else atom(m[3], cells, n, line))
        cells, n, line = [], 0, ""
        for cond, body in blocks:
            if cond.strip() == "BEGIN":
                act(body, [], 0, "")
        for n, line in enumerate(rows, 1):
            cells = line.split(vals["F"]) if "F" in vals else line.split()
            for cond, body in blocks:
                if cond.strip() not in ("BEGIN", "END") and (not cond.strip() or true(cond.strip(), cells, n, line)):
                    act(body, cells, n, line)
        for cond, body in blocks:
            if cond.strip() == "END":
                act(body, cells, n, line)
        return "\n".join(out) + ("\n" if out else "")

    def c_tee(self, a, i):
        flags, _, paths = self._opts(a)
        text = self._input([], i, "tee")
        for p in paths:
            self._write(p, text, append="a" in flags, who="tee")
        return text

    def c_xargs(self, a, i):
        words = self._input([], i, "xargs").split()
        return self._call([*(a or ["echo"]), *words], "", False)

    def c_echo(self, a, _i):
        end, esc = "\n", False
        while a and a[0] in ("-n", "-e", "-ne", "-en"):
            end, esc = ("" if "n" in a[0] else end), esc or "e" in a[0]
            a = a[1:]
        text = " ".join(a)
        return (text.replace("\\n", "\n").replace("\\t", "\t") if esc else text) + end

    def c_printf(self, a, _i):
        text = (a[0] if a else "").replace("\\n", "\n").replace("\\t", "\t")
        for v in a[1:]:
            text = re.sub(r"%[sd]", lambda _m, v=v: v, text, count=1)
        return text

    def c_mkdir(self, a, _i):
        flags, _, paths = self._opts(a)
        if not paths:
            raise ShellError("mkdir: missing operand\n")
        for p in paths:
            full = self._resolve(p)
            if full in self.fs:
                if "p" in flags and self.fs[full]["text"] is None:
                    continue
                raise ShellError(f"mkdir: cannot create directory '{p}': File exists\n")
            chain = [full]
            while "p" in flags and (up := chain[0].rsplit("/", 1)[0]) and up not in self.fs:
                chain.insert(0, up)
            for d in chain:
                self._parent(d, p, "mkdir")
                self._put(d, _node(None, 0o755, *(("root", "root") if self.root else ())))

    def c_rmdir(self, a, _i):
        for p in a:
            full, node = self._get(p, "rmdir")
            if node["text"] is not None:
                raise ShellError(f"rmdir: failed to remove '{p}': Not a directory\n")
            if self._children(full):
                raise ShellError(f"rmdir: failed to remove '{p}': Directory not empty\n")
            self._parent(full, p, "rmdir")
            del self.fs[full]

    def c_touch(self, a, _i):
        for p in a:
            if self._resolve(p) not in self.fs:
                self._write(p, "", append=True, who="touch")

    def _target(self, src: str, dst: str) -> str:
        full = self._resolve(dst)
        node = self.fs.get(full)
        return full.rstrip("/") + "/" + src.rstrip("/").rsplit("/", 1)[-1] if node and node["text"] is None else full

    def _copy(self, who: str, a: list[str], recursive: bool, move: bool) -> None:
        if len(a) < 2:
            raise ShellError(f"{who}: missing destination file operand\n")
        *srcs, dst = a
        if len(srcs) > 1 and (self.fs.get(self._resolve(dst)) or {}).get("text", "") is not None:
            raise ShellError(f"{who}: target '{dst}': No such file or directory\n")
        for p in srcs:
            full, node = self._get(p, who)
            if node["text"] is None and not recursive:
                raise ShellError(f"{who}: -r not specified; omitting directory '{p}'\n")
            if node["text"] is not None and not self._can(node, 4):
                raise ShellError(f"{who}: cannot open '{p}' for reading: Permission denied\n")
            to = self._target(full, dst)
            if to == full or to.startswith(full + "/"):
                raise ShellError(f"{who}: '{p}' and '{dst}' are the same file\n")
            self._parent(to, dst, who)
            if to in self.fs and not self._can(self.fs[to], 2):
                raise ShellError(f"{who}: cannot create regular file '{dst}': Permission denied\n")
            if move:
                self._parent(full, p, who)
            for f in [f for f in self.fs if f == full or f.startswith(full + "/")]:
                new = dict(self.fs[f])
                if not move:
                    new["owner"], new["group"] = ("root", "root") if self.root else ("orion", "ship")
                self._put(to + f[len(full):], new)
                if move:
                    del self.fs[f]

    def c_cp(self, a, _i):
        flags, _, paths = self._opts(a)
        self._copy("cp", paths, bool(flags & {"r", "R", "a"}), False)

    def c_mv(self, a, _i):
        self._copy("mv", self._opts(a)[2], True, True)

    def c_rm(self, a, _i):
        flags, _, paths = self._opts(a)
        if not paths and "f" not in flags:
            raise ShellError("rm: missing operand\n")
        for p in paths:
            full = self._resolve(p)
            node = self.fs.get(full)
            if node is None:
                if "f" in flags:
                    continue
                raise ShellError(f"rm: cannot remove '{p}': No such file or directory\n")
            if full == "/":
                raise ShellError("rm: it is dangerous to operate recursively on '/'\n")
            if node["text"] is None and not flags & {"r", "R"}:
                raise ShellError(f"rm: cannot remove '{p}': Is a directory\n")
            self._parent(full, p, "rm")
            for f in [f for f in self.fs if f == full or f.startswith(full + "/")]:
                del self.fs[f]

    def c_stat(self, a, _i):
        full, node = self._get(a[-1] if a else "", "stat")
        return (f"  File: {full}\n  Size: {len(node['text'] or '')}\n"
                f"Access: ({node['mode']:04o}/{_bits(node)})  Uid: {node['owner']}  Gid: {node['group']}\n")

    def c_chmod(self, a, _i):
        paths = [x for x in a if x != "-R"]
        if len(paths) < 2:
            raise ShellError("chmod: missing operand\n")
        mode, *files = paths
        for p in files:
            full, node = self._get(p, "chmod")
            if node["owner"] != "orion" and not self.root:
                raise ShellError(f"chmod: changing permissions of '{p}': Operation not permitted\n")
            for f in [f for f in self.fs if f == full or "-R" in a and f.startswith(full + "/")]:
                cur = self.fs[f]
                if re.fullmatch(r"[0-7]{3,4}", mode):
                    cur["mode"] = int(mode[-3:], 8)
                    continue
                for part in mode.split(","):
                    m = re.fullmatch(r"([ugoa]*)([+=-])([rwx]*)", part)
                    if not m:
                        raise ShellError(f"chmod: invalid mode: '{mode}'\n")
                    bits = sum({"r": 4, "w": 2, "x": 1}[c] for c in m[3])
                    who = "ugo" if not m[1] or "a" in m[1] else m[1]
                    for w in who:
                        sh = {"u": 6, "g": 3, "o": 0}[w]
                        old = cur["mode"] >> sh & 7
                        new = old | bits if m[2] == "+" else old & ~bits if m[2] == "-" else bits
                        cur["mode"] = cur["mode"] & ~(7 << sh) | new << sh

    def c_chown(self, a, _i):
        paths = [x for x in a if x != "-R"]
        if len(paths) < 2:
            raise ShellError("chown: missing operand\n")
        for p in paths[1:]:
            full, node = self._get(p, "chown")
            if not self.root:
                raise ShellError(f"chown: changing ownership of '{p}': Operation not permitted\n")
            owner, _, group = paths[0].partition(":")
            for f in [f for f in self.fs if f == full or "-R" in a and f.startswith(full + "/")]:
                self.fs[f]["owner"] = owner or self.fs[f]["owner"]
                self.fs[f]["group"] = group or self.fs[f]["group"]

    # -- процессы и службы
    def c_ps(self, a, _i):
        full = any("aux" in x or "ef" in x or "e" in x.strip("-") for x in a)
        rows = [f"{u:<8} {pid:>5} {cpu:>5} {mem:>5}  {cmd}" for pid, (u, cpu, mem, cmd) in sorted(self.procs.items())
                if full or u == "orion" and pid == 1234]
        return "USER       PID  %CPU  %MEM  COMMAND\n" + "\n".join(rows) + "\n"

    def c_pgrep(self, a, _i):
        flags, _, pat = self._opts(a)
        hits = [(p, r) for p, r in sorted(self.procs.items()) if pat and compile_safe(pat[0]).search(r[3])]
        text = "".join(f"{p} {r[3]}\n" if flags & {"a", "l"} else f"{p}\n" for p, r in hits)
        return text, 0 if hits else 1

    def c_kill(self, a, _i):
        pids = [x for x in a if x.isdigit() and not (a.index(x) and a[a.index(x) - 1] == "-s")]
        if not pids:
            raise ShellError("kill: usage: kill [-s sigspec | -n signum | -sigspec] pid ...\n")
        for p in map(int, pids):
            if p not in self.procs:
                raise ShellError(f"bash: kill: ({p}) - No such process\n")
            if self.procs[p][0] != "orion" and not self.root:
                raise ShellError(f"bash: kill: ({p}) - Operation not permitted\n")
            stubborn = "runaway" in self.procs[p][3] and not {"-9", "-KILL", "-SIGKILL"} & set(a)
            if not stubborn:
                del self.procs[p]

    def c_pkill(self, a, _i):
        flags = [x for x in a if x.startswith("-") and x != "-f"]
        pat = [x for x in a if not x.startswith("-")]
        hits = [str(p) for p, r in self.procs.items() if pat and r[0] == "orion" and compile_safe(pat[0]).search(r[3])]
        if not hits:
            return "", 1
        self.c_kill([*flags, *hits], None)

    def c_systemctl(self, a, _i):
        words = [x for x in a if not x.startswith("-")]
        verb = words[0] if words else ""
        if verb == "list-units" or not verb:
            return ("UNIT              LOAD   ACTIVE   SUB\n" + "".join(
                f"{n + '.service':<17} loaded {s[0]:<8} {'running' if s[0] == 'active' else 'dead'}\n"
                for n, s in self.units.items()))
        if len(words) < 2 and verb != "daemon-reload":
            raise ShellError("Too few arguments.\n")
        if verb == "daemon-reload":
            return ""
        unit = words[1].removesuffix(".service")
        st = self.units.get(unit)
        if st is None:
            raise ShellError(f"Unit {unit}.service could not be found.\n", 4)
        if verb == "status":
            live = st[0] == "active"
            text = (f"{'●' if live else '○'} {unit}.service - Stamina {unit} module\n"
                    f"     Loaded: loaded (/etc/systemd/system/{unit}.service; {st[1]})\n"
                    f"     Active: {'active (running)' if live else 'inactive (dead)'}\n")
            return text, 0 if live else 3
        if verb in ("is-active", "is-enabled"):
            val = st[verb == "is-enabled"]
            return val + "\n", 0 if val in ("active", "enabled") else 3
        if verb not in ("start", "stop", "restart", "reload", "enable", "disable"):
            raise ShellError(f"Unknown command verb {verb}.\n")
        if not self.root:
            raise ShellError(f"Failed to {verb} {unit}.service: Access denied (нужны права root: sudo)\n")
        if verb in ("start", "restart", "reload") or verb == "enable" and "--now" in a:
            st[0] = "active"
        if verb == "stop" or verb == "disable" and "--now" in a:
            st[0] = "inactive"
        if verb in ("enable", "disable"):
            st[1] = verb + "d"

    def c_journalctl(self, a, _i):
        return self._journalctl(a)

    def c_crontab(self, a, i):
        if a and a[0] == "-":
            self.crontab = [x for x in (i or "").splitlines() if x.strip()]
            for x in self.crontab:
                if not x.startswith("#") and len(x.split()) < 6:
                    self.crontab = []
                    raise ShellError(f"crontab: ошибка в строке «{x}»: нужно пять полей времени и команда\n")
            return ""
        return self._crontab(a)

    # -- окружение и прочее
    def c_export(self, a, _i):
        for w in a:
            key, eq, val = w.partition("=")
            if eq:
                self.env[key] = val
            self.exported.add(key)

    def c_unset(self, a, _i):
        for w in a:
            self.env.pop(w, None)

    def c_env(self, _a, _i):
        return "".join(f"{k}={v}\n" for k, v in self.env.items() if k in self.exported)

    c_printenv = c_env

    def c_which(self, a, _i):
        ok = [w for w in a if hasattr(self, "c_" + w) or w in ("ssh", "curl", "vim", "ping")]
        return "".join(f"/usr/bin/{w}\n" for w in ok), 0 if len(ok) == len(a) else 1

    def c_history(self, _a, _i):
        return "".join(f"{n:>5}  {c}\n" for n, c in enumerate(self.calls[-30:], 1))

    def c_man(self, a, _i):
        return self._linux("man", a, "")

    def c_sudo(self, a, i):
        a = [x for x in a if x not in ("-i", "-s")] if len(a) > 1 else a
        if not a:
            raise ShellError("usage: sudo command\n")
        self.root = True
        return self._call(a, i or "", i is not None)

    def c_bash(self, a, i):
        if a and a[0] == "-c":
            return self._list(a[1], "")
        if a:
            return self._run_text(self._read(a[0], "bash"))
        return self._run_text(i or "")

    c_sh = c_bash

    def c_source(self, a, _i):
        return self._run_text(self._read(a[0], "bash"))

    def c_test(self, a, _i):
        if len(a) == 2 and a[0] in ("-f", "-d", "-e", "-z", "-n", "-x"):
            node = self.fs.get(self._resolve(a[1]))
            ok = {"-f": bool(node and node["text"] is not None), "-d": bool(node and node["text"] is None),
                  "-e": node is not None, "-z": not a[1], "-n": bool(a[1]),
                  "-x": bool(node and node["mode"] & 0o111)}[a[0]]
        elif len(a) == 3:
            x, op, y = a
            try:
                ok = {"=": x == y, "==": x == y, "!=": x != y}[op] if op in ("=", "==", "!=") else \
                    {"-eq": int(x) == int(y), "-ne": int(x) != int(y), "-gt": int(x) > int(y), "-lt": int(x) < int(y),
                     "-ge": int(x) >= int(y), "-le": int(x) <= int(y)}[op]
            except (KeyError, ValueError):
                raise ShellError(f"bash: [: {x} {op} {y}: неверное сравнение\n", 2) from None
        else:
            ok = len(a) == 1 and bool(a[0])
        return "", 0 if ok else 1

    def _call_bracket(self, a):
        return self.c_test(a[:-1], None)

    def c_du(self, a, _i):
        flags, _, paths = self._opts(a)
        out = ""
        for p in paths or ["."]:
            full, _ = self._get(p, "du")
            size = sum(len((n["text"] or "").encode()) + 4096 for f, n in self.fs.items()
                       if f == full or f.startswith(full.rstrip("/") + "/"))
            out += (f"{size / 1024:.0f}K" if "h" in flags else str(size // 1024)) + f"\t{p}\n"
        return out

    def c_diff(self, a, _i):
        x, y = (self._read(p, "diff").splitlines() for p in self._opts(a)[2][:2])
        out = "".join(f"< {ln}\n" for ln in x if ln not in y) + "".join(f"> {ln}\n" for ln in y if ln not in x)
        return out, 1 if x != y else 0

    def c_tar(self, a, _i):
        if a and not a[0].startswith("-"):
            a = ["-" + a[0], *a[1:]]
        flags, vals, rest = self._opts(a, "fC")
        name = vals.get("f")
        if not name or not flags & {"c", "x", "t"}:
            raise ShellError("tar: нужен режим (-c создать, -x распаковать, -t показать) и имя архива -f\n", 2)
        full = self._resolve(name)
        if "c" in flags:
            if not rest:
                raise ShellError("tar: Cowardly refusing to create an empty archive\n", 2)
            files: dict[str, dict] = {}
            for p in rest:
                src, _ = self._get(p, "tar")
                base = src if p.startswith("/") else src[len(self._resolve(vals.get("C", ".")).rstrip("/")) + 1:]
                for f in sorted(self.fs):
                    if f == src or f.startswith(src + "/"):
                        files[(base + f[len(src):]).lstrip("/")] = dict(self.fs[f])
            self._write(name, "", append=False, who="tar")
            self.archives[full] = files
            return "".join(f + "\n" for f in files) if "v" in flags else ""
        self._get(name, "tar")
        files = self.archives.get(full) or {}
        if "t" in flags:
            return "".join(f + "\n" for f in files)
        base = self._resolve(vals.get("C", "."))
        if base not in self.fs:
            raise ShellError(f"tar: {vals.get('C')}: Cannot open: No such file or directory\n", 2)
        for f, node in files.items():
            parts = f.split("/")
            for k in range(1, len(parts)):
                self.fs.setdefault(base.rstrip("/") + "/" + "/".join(parts[:k]), _node(None, 0o755))
            self._put(base.rstrip("/") + "/" + f, dict(node))
        return "".join(f + "\n" for f in files) if "v" in flags else ""

    # ═══ сохранение ═══
    def to_dict(self) -> dict:
        return {**super().to_dict(), "sim": "linux", "fs": self.fs, "units": self.units,
                "procs": {str(k): v for k, v in self.procs.items()}, "exported": sorted(self.exported)}

    @classmethod
    def from_dict(cls, data: dict) -> "LinuxSimulator":
        sim = cls()
        if data.get("sim") != "linux":            # песочница прежней версии: берём, что совпадает по смыслу
            sim.crontab = list(data.get("crontab") or [])
            return sim
        sim.cwd = data.get("cwd", sim.cwd)
        sim.fs = {k: dict(v) for k, v in data["fs"].items()}
        sim.units = {k: list(v) for k, v in data["units"].items()}
        sim.procs = {int(k): list(v) for k, v in data["procs"].items()}
        sim.archives = dict(data.get("archives") or {})
        sim.crontab = list(data.get("crontab") or [])
        sim.env = dict(data.get("env") or sim.env)
        sim.exported = set(data.get("exported") or sim.env)
        return sim


setattr(LinuxSimulator, "c_[", lambda self, a, _i: self._call_bracket(a))
