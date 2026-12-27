"""Агент по подписке: официальные программы сервисов на этом компьютере.

Подписка ChatGPT или Claude не даёт ключа API, зато работает в программе самого
сервиса — Codex CLI и Claude Code. Корабль запускает эту программу, как её запустил бы
пилот в терминале: вход пилот делает в окне сервиса, паролей и токенов корабль не видит
и не хранит. OpenCode — третий вариант: у него есть бесплатные модели.

Модуль без tkinter: найти программу, поставить, войти, спросить. Окно — ``agent_wizard``.
Агент ``kind="cli"`` хранит в профиле поле ``cli``: ``codex`` или ``claude``;
OpenCode остаётся прежним видом ``opencode``.
"""
from __future__ import annotations

import json
import os
import re
import shutil
import subprocess
import sys
import tempfile
import threading
import time
from dataclasses import dataclass
from pathlib import Path

_NO_WINDOW = getattr(subprocess, "CREATE_NO_WINDOW", 0)
CHECK_PROMPT = "Проверка связи. Ответь одним словом: OK"


@dataclass(frozen=True)
class Tool:
    id: str
    title: str
    names: tuple[str, ...]      # как называется команда
    package: str                # пакет npm
    login: tuple[str, ...]      # команда входа
    status: tuple[str, ...]     # команда «вошёл ли» (пусто — вход не обязателен)
    page: str                   # страница установки
    winget: str = ""            # ставится без Node.js


TOOLS = {
    "codex": Tool("codex", "ChatGPT · Codex", ("codex",), "@openai/codex",
                  ("login",), ("login", "status"), "https://developers.openai.com/codex/cli"),
    "claude": Tool("claude", "Claude Code", ("claude",), "@anthropic-ai/claude-code",
                   ("auth", "login"), ("auth", "status"),
                   "https://code.claude.com/docs/en/setup", "Anthropic.ClaudeCode"),
    "opencode": Tool("opencode", "OpenCode", ("opencode",), "opencode-ai",
                     ("auth", "login"), (), "https://opencode.ai/docs/"),
}


# ----------------------------------------------------------------- найти и поставить
def _places() -> list[Path]:
    """Папки, где программа окажется сразу после установки: PATH корабля ещё старый."""
    home = Path.home()
    out = [home / ".local" / "bin", home / ".opencode" / "bin"]
    if sys.platform == "win32":
        env = os.environ.get
        if env("APPDATA"):
            out.append(Path(env("APPDATA")) / "npm")
        if env("LOCALAPPDATA"):
            out.append(Path(env("LOCALAPPDATA")) / "Microsoft" / "WinGet" / "Links")
        out.append(Path(env("ProgramFiles") or r"C:\Program Files") / "nodejs")
    else:
        out += [Path("/usr/local/bin"), home / ".npm-global" / "bin"]
    return out


def _which(name: str) -> str:
    found = shutil.which(name)
    if found:
        return found
    for folder in _places():
        for ext in ((".exe", ".cmd") if sys.platform == "win32" else ("",)):
            path = folder / (name + ext)
            if path.is_file():
                return str(path)
    return ""


def find(tool: str) -> str:
    """Путь к программе сервиса. Пусто — не установлена."""
    if tool == "opencode":
        from stamina import orion
        return orion.find_cli() or _which("opencode")
    return next((p for p in map(_which, TOOLS[tool].names) if p), "")


def install_command(tool: str) -> str:
    """Команда установки для этого компьютера. Пусто — поставить можно только вручную."""
    spec = TOOLS[tool]
    if sys.platform != "win32":
        return f"npm install -g {spec.package}@latest" if _which("npm") else ""
    agree = "--accept-package-agreements --accept-source-agreements"
    if spec.winget and _which("winget"):
        return f"winget install -e --id {spec.winget} {agree}"
    npm = _which("npm")
    if npm:
        return f'"{npm}" install -g {spec.package}@latest'
    if _which("winget"):
        node = Path(os.environ.get("ProgramFiles") or r"C:\Program Files") / "nodejs" / "npm.cmd"
        return (f"winget install -e --id OpenJS.NodeJS.LTS {agree} "
                f'&& "{node}" install -g {spec.package}@latest')
    return ""


def login_command(tool: str) -> str:
    exe = find(tool)
    return " ".join([f'"{exe}"', *TOOLS[tool].login]) if exe else ""


def open_console(command: str) -> bool:
    """Выполнить команду в отдельном видимом окне: пилот видит ход и отвечает на вопросы."""
    if not command:
        return False
    try:
        if sys.platform == "win32":
            # cmd /k снимает внешние кавычки сам; окно остаётся, чтобы ошибку можно было прочесть
            subprocess.Popen(f'cmd.exe /k "{command}"',
                             creationflags=getattr(subprocess, "CREATE_NEW_CONSOLE", 0))
            return True
        script = command + '; echo; read -r -p "Enter…" _'
        for term, flag in (("x-terminal-emulator", "-e"), ("gnome-terminal", "--"),
                           ("konsole", "-e"), ("xterm", "-e")):
            if shutil.which(term):
                subprocess.Popen([term, flag, "bash", "-c", script])
                return True
    except OSError:
        pass
    return False


def logged_in(tool: str) -> bool:
    """Вошёл ли пилот в сервис. Саму учётную запись корабль не читает — только да или нет."""
    exe, spec = find(tool), TOOLS[tool]
    if not exe:
        return False
    if not spec.status:
        return True
    try:
        res = subprocess.run([exe, *spec.status], capture_output=True, timeout=20,
                             stdin=subprocess.DEVNULL, env=_env(), creationflags=_NO_WINDOW)
    except (OSError, subprocess.TimeoutExpired):
        return False
    return res.returncode == 0


def opencode_models() -> list[str]:
    """Модели, доступные OpenCode сейчас: бесплатные первыми."""
    exe = find("opencode")
    if not exe:
        return []
    try:
        res = subprocess.run([exe, "models"], capture_output=True, timeout=40,
                             stdin=subprocess.DEVNULL, creationflags=_NO_WINDOW)
    except (OSError, subprocess.TimeoutExpired):
        return []
    rows = [line.strip() for line in res.stdout.decode("utf-8", "replace").splitlines()]
    rows = [r for r in rows if re.fullmatch(r"[\w.\-]+/\S+", r)]
    free = [r for r in rows if is_free(r)]
    # первой — модель, чей сервис обещает не хранить запросы и не учиться на них
    free.sort(key=lambda r: (not r.startswith("opencode/deepseek"), r))
    return free + [r for r in rows if r not in free]


def is_free(model: str) -> bool:
    return model.startswith("opencode/") and (model.endswith("-free") or model.endswith("/big-pickle"))


# ----------------------------------------------------------------- спросить
def _env() -> dict:
    env = dict(os.environ)
    env.pop("CLAUDECODE", None)      # корабль запущен из Claude Code — это не вложенный сеанс
    return env


_LEVEL = {"orion-chat": "crew", "orion-recon": "observer",
          "orion-commander": "commander", "orion-executor": "commander"}
_ORDER = ("crew", "observer", "commander")


def level_for(record: dict, profile: str) -> str:
    """Права запуска: что просит проход, но не выше выданных агенту."""
    own = record.get("access") if record.get("access") in _ORDER else "crew"
    want = _LEVEL.get(profile, own)
    return min(own, want, key=_ORDER.index)


def role_text(profile: str) -> str:
    """Роль агента — те же документы, что читает OpenCode (``.opencode/agents``)."""
    from stamina import orion
    try:
        text = (orion.PROJECT_DIR / ".opencode" / "agents" / f"{profile}.md").read_text("utf-8")
    except (OSError, ValueError):
        return ""
    return re.sub(r"\A---\n.*?\n---\n", "", text.replace("\r\n", "\n"), flags=re.S).strip()


def build_command(tool: str, exe: str, level: str, *, session: str = "", model: str = "",
                  cwd: str = "") -> list[str]:
    """Команда запуска; сам запрос идёт через stdin, поэтому обёртки .cmd его не обрежут."""
    if tool == "codex":
        cmd = [exe, "exec", "--json", "--skip-git-repo-check", "--sandbox",
               "workspace-write" if level == "commander" else "read-only"]
        if cwd:
            cmd += ["-C", cwd]
        if model:
            cmd += ["-m", model]
        return cmd + (["resume", session, "-"] if session else ["-"])
    cmd = [exe, "-p", "--output-format", "stream-json", "--verbose"]
    if level == "commander":
        cmd += ["--permission-mode", "acceptEdits", "--allowedTools",
                "Read,Grep,Glob,Edit,Write,Bash(python *),Bash(git status *),Bash(git diff *)"]
    elif level == "observer":
        cmd += ["--tools", "Read,Grep,Glob", "--allowedTools", "Read,Grep,Glob"]
    else:
        cmd += ["--tools", "", "--disallowedTools", "mcp__*"]
    if model:
        cmd += ["--model", model]
    if session:
        cmd += ["--resume", session]
    return cmd


def parse_event(tool: str, ev: dict) -> dict:
    """Событие потока → {session, text, final, status, tool, error}; лишнего не выдумывает."""
    out: dict = {}
    kind = ev.get("type")
    if tool == "codex":
        if kind == "thread.started":
            out["session"] = str(ev.get("thread_id") or "")
        elif kind in ("item.started", "item.completed"):
            item = ev.get("item") or {}
            what = str(item.get("type") or "")
            if what == "agent_message":
                if kind == "item.completed":
                    out["text"] = out["final"] = str(item.get("text") or "")
            elif what == "reasoning":
                out["status"] = "думает…"
            elif what and what != "error":
                out["tool"] = what
                out["status"] = f"использует инструмент {what}"
        elif kind == "turn.failed":
            out["error"] = _plain((ev.get("error") or {}).get("message"))
        elif kind == "error":
            out["error"] = _plain(ev.get("message"))
        return out
    if ev.get("session_id"):
        out["session"] = str(ev["session_id"])
    if kind == "assistant":
        for part in (ev.get("message") or {}).get("content") or []:
            if part.get("type") == "text":
                out["text"] = out.get("text", "") + str(part.get("text") or "")
            elif part.get("type") == "tool_use":
                out["tool"] = str(part.get("name") or "")
                out["status"] = f"использует инструмент {out['tool']}"
    elif kind == "result":
        body = str(ev.get("result") or "")
        out["error" if ev.get("is_error") else "final"] = body or str(ev.get("subtype") or "")
    return out


def _plain(message) -> str:
    """Codex кладёт в сообщение ответ сервера целиком: достаём из него человеческую фразу."""
    text = str(message or "")
    try:
        data = json.loads(text)
    except ValueError:
        return text[:300]
    if isinstance(data, dict):
        err = data.get("error")
        text = str((err or {}).get("message") if isinstance(err, dict) else data.get("detail") or text)
    return text[:300]


def error_code(text: str) -> str:
    """Код ошибки корабля по тексту сервиса."""
    low = text.lower()
    if "newer version" in low or "please upgrade" in low:
        return "cli_old"
    if "limit" in low or "quota" in low or "429" in low:
        return "rate"
    if any(s in low for s in ("log in", "login", "not logged", "unauthorized", "401",
                              "authenticat", "api key")):
        return "cli_login"
    if "model" in low and ("not supported" in low or "not found" in low or "not exist" in low):
        return "cli_model"
    return "provider"


def run(record: dict, prompt: str, *, profile: str = "orion-chat", session: str = "",
        timeout: float = 900.0, files=(), on_event=None):
    """Спросить агента по подписке. Возвращает orion.Result."""
    from stamina import orion
    tool = str(record.get("cli") or "")
    if tool not in ("codex", "claude"):
        return orion.Result(error="config", detail="cli", profile=profile)
    exe = find(tool)
    if not exe:
        return orion.Result(error="cli_missing", detail=TOOLS[tool].title, profile=profile)
    level = level_for(record, profile)
    # Экипажу файлы корабля не нужны: агент работает из пустой папки
    cwd = str(orion.PROJECT_DIR) if level != "crew" else tempfile.mkdtemp(prefix="st-agent-")
    shots = [str(p) for p in files or () if p and Path(p).is_file()]
    text = "\n\n".join(p for p in (role_text(profile), prompt, *shots) if p)
    cmd = build_command(tool, exe, level, session=session, model=str(record.get("model") or ""),
                        cwd=cwd)
    try:
        res = _stream(tool, cmd, text, cwd, timeout, on_event,
                      owner=str(record.get("_owner") or record.get("id") or tool))
    finally:
        if level == "crew":
            shutil.rmtree(cwd, ignore_errors=True)
    if session and res.error in ("provider", "spawn") and re.search(
            r"session|conversation|thread|rollout", res.detail, re.I):
        return run(record, prompt, profile=profile, timeout=timeout, files=files, on_event=on_event)
    res.profile = profile
    return res


def _stream(tool: str, cmd: list[str], text: str, cwd: str, timeout: float, on_event, *, owner: str):
    from stamina import orion
    started = time.time()
    try:
        proc = subprocess.Popen(cmd, stdin=subprocess.PIPE, stdout=subprocess.PIPE,
                                stderr=subprocess.PIPE, cwd=cwd, env=_env(),
                                creationflags=_NO_WINDOW)
    except OSError as exc:
        return orion.Result(error="spawn", detail=str(exc))
    orion._remember_run(owner, proc)  # noqa: SLF001 — «■ СТОП» гасит и этого агента
    got = {"session": "", "final": "", "error": "", "tools": [], "err": []}

    def feed() -> None:
        try:
            proc.stdin.write(text.encode("utf-8"))
            proc.stdin.close()
        except OSError:
            pass

    def read_out() -> None:
        for raw in iter(proc.stdout.readline, b""):
            try:
                ev = json.loads(raw.decode("utf-8", "replace"))
            except ValueError:
                continue
            if not isinstance(ev, dict):
                continue
            part = parse_event(tool, ev)
            got["session"] = part.get("session") or got["session"]
            got["final"] = part.get("final") or got["final"]
            got["error"] = part.get("error") or got["error"]
            if part.get("tool"):
                got["tools"].append(part["tool"])
            for name in ("status", "text"):
                if on_event and part.get(name):
                    try:
                        on_event(name, part[name])
                    except Exception:  # noqa: BLE001 — экран не должен ронять агента
                        pass

    def read_err() -> None:
        for raw in iter(proc.stderr.readline, b""):
            got["err"].append(raw.decode("utf-8", "replace").strip())
            del got["err"][:-50]

    threads = [threading.Thread(target=f, daemon=True) for f in (feed, read_out, read_err)]
    for th in threads:
        th.start()
    late = False
    try:
        proc.wait(timeout=timeout)
    except subprocess.TimeoutExpired:
        late = True
        orion._kill(proc)  # noqa: SLF001
    for th in threads:
        th.join(timeout=5)
    stopped = orion._forget_run(proc)  # noqa: SLF001
    reply, request = orion.strip_marker(got["final"])
    res = orion.Result(reply=reply, session=got["session"], tools=got["tools"], request=request,
                       needs_permission=bool(request), seconds=time.time() - started)
    if stopped:
        res.error = "stopped"
    elif late:
        res.error, res.detail = "timeout", f"{int(timeout)} s"
    elif not reply:
        res.detail = got["error"] or next((e for e in reversed(got["err"]) if e), "")[:300]
        res.error = error_code(res.detail) if res.detail else "spawn"
    return res


def check(record: dict, *, timeout: float = 90.0):
    """«Проверить и заселить»: один короткий вопрос агенту без доступа к файлам."""
    from stamina import orion
    if str(record.get("kind")) == "opencode":
        return orion._run_opencode(record, CHECK_PROMPT, profile="orion-chat",  # noqa: SLF001
                                   timeout=timeout, character="")
    return run(record, CHECK_PROMPT, profile="orion-chat", timeout=timeout)
