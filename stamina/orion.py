"""ОРИОН — бортовой разум: реестр агентов, история диалога и вызов агента.

Модуль без tkinter, поэтому его проверяют тесты и он же станет основой онлайна.

Идея: **агент заселяется на борт** как пассажир — у него есть имя, уровень доступа
и голос. Корабль говорит с агентом через OpenCode CLI (`opencode run`), читая поток
JSON-событий. Что именно доступно агенту, решают файлы ``.opencode/agents/orion-*.md``
(там инструменты отключаются физически — это и есть защита «обычного пользователя»).

Уровни доступа:

===========================  ==================================================
``commander`` — Командир     Полный доступ: сначала доклад (чтение), затем, после
                             разрешения пилота, второй проход — изменения и новый
                             функционал. Так «спрашивать перед действиями» решает
                             сам корабль, а не CLI (headless сам соглашается).
``observer`` — Наблюдатель    Только чтение: докладывает, менять не может.
``crew`` — Экипаж             Только беседа: ни файлов, ни команд, ни интернета.
===========================  ==================================================

Файлы (в корне данных экипажа, рядом с ``comm.json``)::

    agents.json          {"version": 1, "agents": [...], "active": "<id>"}
    orion/<id>.json      {"version": 1, "session": "ses_…", "messages": [...]}
    orion/<id>.character.md   документ манер агента (пилот правит его на корабле)

Права и манеры — разные вещи: **права** выдаются на входе (уровнем доступа, а Командир —
по коду владельца корабля, `stamina/owner_key.py`), а **манеры** пилот пишет сам
документом на борту — корабль передаёт его агенту блоком ``[МАНЕРЫ АГЕНТА]``.
"""
from __future__ import annotations

import json
import os
import re
import shutil
import subprocess
import threading
import time
import uuid
from dataclasses import dataclass, field
from pathlib import Path

PROJECT_DIR = Path(__file__).resolve().parents[1]

AGENTS_FILE = "agents.json"
HISTORY_DIR = "orion"
CHARACTER_DIR = "orion"      # документы манер лежат рядом с историей диалога
CHARACTER_SUFFIX = ".character.md"
TASKS_FILE = "orion_tasks.json"
MAX_MESSAGES = 500          # сколько реплик диалога храним
MAX_TEXT = 6000             # знаков в одной реплике
MAX_CHARACTER = 4000        # знаков в документе манер агента
TIMEOUT = 900.0             # секунд на ответ агента по умолчанию (профиль: поле "timeout")
MIN_TIMEOUT, MAX_TIMEOUT = 30.0, 3 * 3600.0
MARKER = "⟦ТРЕБУЕТСЯ РАЗРЕШЕНИЕ⟧"

ACCESSES = ("commander", "observer", "crew")
VOICE_MODES = ("ship", "agent", "off")
AGENT_KINDS = ("opencode", "openai_compat", "github_bridge", "cli")
#: Что хранится в профиле подключённого агента. Сам ключ — только в хранилище ОС.
CONNECT_FIELDS = ("base_url", "cred_ref", "fallback", "tts_voice", "pilot", "discussion_id",
                  "bridge_login", "webhook", "system", "bridge_repo", "discussion_number",
                  "webhook_header", "webhook_scheme", "timeout", "cli")

# Уровень доступа → какие агенты OpenCode запускаются (первый проход, второй проход).
PROFILES: dict[str, tuple[str, str | None]] = {
    "commander": ("orion-recon", "orion-commander"),
    "observer": ("orion-recon", None),
    "crew": ("orion-chat", None),
}

# Исполнитель — подчинённый агент: получает от Ориона готовое ТЗ и делает работу руками.
EXECUTOR_PROFILE = "orion-executor"

DEFAULT_AGENT = {
    "id": "orion",
    "name": "Орион",
    "kind": "opencode",
    "access": "commander",
    "profile": "",            # пусто — профили по уровню доступа
    "model": "",              # пусто — модель OpenCode по умолчанию
    "voice": "ship",          # корабль озвучивает ответ (агент без shell сам говорить не может)
    "enabled": True,
    "note": "Бортовой разум: доклад отсека, порядок на корабле, новый функционал",
}

# Слова, по которым корабль понимает: пилот диктует задание, а не просто беседует.
# Сличаем по началу слова, поэтому «запиши»/«записывай»/«записать» попадают все.
TASK_TRIGGERS = (
    "запиши", "записать", "записывай", "запишите", "зафиксируй", "зафиксировать",
    "на заметку", "запомни", "поставь задачу", "поставь задание", "добавь задание",
    "добавь задачу", "создай задание", "создай задачу", "есть задание", "есть задача",
    "у тебя есть задание", "задание от командира", "задача от командира",
    "в список дел", "в документ", "todo",
)
YES_WORDS = ("да", "ага", "верно", "точно", "записывай", "запиши", "подтверждаю",
             "хорошо", "конечно", "yes", "ok", "окей")
NO_WORDS = ("нет", "не надо", "не нужно", "отмена", "отставить", "не сейчас", "no")

# Слова-наполнители после указателя: «запиши ЗАДАНИЕ сделать…» → задание «сделать…»
TASK_FILLERS = ("пожалуйста", "это", "то", "что", "новое", "следующее", "себе",
                "в документ", "в список дел", "на заметку", "заметку", "в заметки",
                "задание", "задачу", "задачи", "задача", "задачку", "таск", "todo")


# -- файлы ----------------------------------------------------------------------
def _root() -> Path:
    # ROOT_DIR меняется в tests/pilots.reset_root, поэтому берём его в момент вызова
    from stamina import pilots
    return Path(pilots.ROOT_DIR)


def agents_path() -> Path:
    return _root() / AGENTS_FILE


def history_path(agent_id: str) -> Path:
    return _root() / HISTORY_DIR / f"{_safe_id(agent_id)}.json"


def archive_path(agent_id: str) -> Path:
    """Журнал всей переписки: одна реплика — одна строка.

    Доска чата держит последние ``MAX_MESSAGES`` реплик и старые теряет. Журнал не
    теряет ничего: он и есть бортовой архив, из которого пилот поднимает прошлые темы.
    """
    return _root() / HISTORY_DIR / f"{_safe_id(agent_id)}.archive.jsonl"


def character_path(agent_id: str) -> Path:
    """Документ манер агента на борту: пилот правит его сам (зона ОРИОН → АГЕНТЫ)."""
    return _root() / CHARACTER_DIR / f"{_safe_id(agent_id)}{CHARACTER_SUFFIX}"


def _safe_id(agent_id: str) -> str:
    keep = "".join(ch for ch in (agent_id or "").strip().lower() if ch.isalnum() or ch in "-_")
    return keep or "agent"


def _write_json(path: Path, data: dict) -> None:
    """Атомарная запись (временный файл + замена) — данные не бьются при закрытии."""
    path.parent.mkdir(parents=True, exist_ok=True)
    tmp = path.parent / (path.name + ".tmp")
    tmp.write_text(json.dumps(data, ensure_ascii=False, indent=1), encoding="utf-8")
    # Windows: replace() fails with WinError 5 while another reader (antivirus,
    # indexer, a UI thread reading history) briefly holds the target open. Retry.
    for attempt in range(20):
        try:
            tmp.replace(path)
            return
        except PermissionError:
            if attempt == 19:
                raise
            time.sleep(0.025)


def _read_json(path: Path, fallback: dict) -> dict:
    try:
        # utf-8-sig: PowerShell в русской Windows пишет BOM, обычный utf-8 на нём падает
        data = json.loads(path.read_text(encoding="utf-8-sig"))
    except (OSError, ValueError):
        return fallback
    return data if isinstance(data, dict) else fallback


# -- доклад агента о работе («чем занят Орион») --------------------------------
#: Где лежит доклад: пилот видит его на пульте ОРИОНА, пока агент работает.
PROGRESS_REL = ("_orion", "progress.json")

#: Сколько секунд без обновления доклада — и он считается устаревшим.
PROGRESS_STALE = 120


def progress_path() -> Path:
    """Путь к докладу агента. Тесты подменяют его через ``STAR_TYPING_PROGRESS_FILE``."""
    override = os.environ.get("STAR_TYPING_PROGRESS_FILE", "").strip()
    if override:
        return Path(override)
    return PROJECT_DIR.joinpath(*PROGRESS_REL)


def _as_int(value, fallback: int = 0) -> int:
    try:
        return int(value)
    except (TypeError, ValueError):
        return fallback


def read_progress() -> dict:
    """Прочитать доклад: что агент делает сейчас. Пусто — доклада нет."""
    return _read_json(progress_path(), {})


def write_progress(task: str, steps=(), done: int = 0, state: str = "working") -> dict:
    """Записать доклад о работе: задача, шаги, сколько уже закрыто.

    Агент ведёт это сам (см. документ манер): корабль показывает доклад пилоту,
    чтобы тот видел ход работы и знал, когда можно обратиться. Ничего не выдумываем:
    процент — это закрытые шаги из этого же списка.
    """
    names = [str(s).strip() for s in steps]
    names = [s for s in names if s]
    closed = max(0, min(_as_int(done), len(names)))
    data = {"version": 1, "task": str(task).strip()[:200], "steps": names, "done": closed,
            "state": str(state or "working"), "updated": time.time()}
    _write_json(progress_path(), data)
    return data


def progress_view(now: float | None = None) -> dict:
    """Доклад плюс вычисленные поля: процент, возраст, признак устаревания."""
    now = time.time() if now is None else now
    data = read_progress()
    if not str(data.get("task") or "").strip():
        return {}
    total = len(data.get("steps") or [])
    done = max(0, min(_as_int(data.get("done")), total))
    state = str(data.get("state") or "working")
    percent = 100 if state == "done" else (int(round(done * 100.0 / total)) if total else 0)
    age = max(0.0, now - float(data.get("updated") or 0.0))
    view = dict(data)
    view.update({"total": total, "done": done, "state": state, "percent": percent,
                 "age": age, "stale": age > PROGRESS_STALE})
    return view


# -- реестр агентов -------------------------------------------------------------
def registry() -> dict:
    """Реестр пассажиров: версия, список агентов и активный. Орион есть всегда."""
    data = _read_json(agents_path(), {})
    agents = [a for a in (data.get("agents") or []) if isinstance(a, dict) and a.get("id")]
    data = {"version": 1, "agents": agents, "active": str(data.get("active") or ""),
            "auto_switch": bool(data.get("auto_switch", True))}
    if not any(a["id"] == DEFAULT_AGENT["id"] for a in agents):
        data["agents"].insert(0, dict(DEFAULT_AGENT))
    for a in data["agents"]:
        a.setdefault("kind", "opencode")
        a.setdefault("access", "crew" if a["id"] != DEFAULT_AGENT["id"] else "commander")
        a.setdefault("voice", "ship")
        a.setdefault("profile", "")
        a.setdefault("model", "")
        a.setdefault("enabled", True)
        a.setdefault("note", "")
        if a["access"] not in ACCESSES:
            a["access"] = "crew"
        if a["voice"] not in VOICE_MODES:
            a["voice"] = "ship"
    if not data["active"] or not any(a["id"] == data["active"] for a in data["agents"]):
        data["active"] = next((a["id"] for a in data["agents"] if a.get("enabled")),
                              data["agents"][0]["id"])
    return data


def save_registry(data: dict) -> None:
    _write_json(agents_path(), {"version": 1, "agents": data.get("agents", []),
                                "active": data.get("active", ""),
                                "auto_switch": bool(data.get("auto_switch", True))})


def agents() -> list[dict]:
    return registry()["agents"]


def get(agent_id: str) -> dict | None:
    return next((a for a in agents() if a["id"] == agent_id), None)


def active() -> dict:
    """Активный пассажир (по нему идёт диалог)."""
    reg = registry()
    found = get(reg["active"])
    if found is not None and found.get("enabled", True):
        return found
    for a in reg["agents"]:
        if a.get("enabled", True):
            return a
    return dict(DEFAULT_AGENT)


def set_active(agent_id: str) -> bool:
    data = registry()
    if not any(a["id"] == agent_id for a in data["agents"]):
        return False
    data["active"] = agent_id
    save_registry(data)
    return True


# -- автосмена: основной не на связи — отвечает запасной --------------------------
def auto_switch() -> bool:
    """Включена ли автосмена агента (по умолчанию — да)."""
    return bool(registry()["auto_switch"])


def set_auto_switch(on: bool) -> None:
    data = registry()
    data["auto_switch"] = bool(on)
    save_registry(data)


def can_answer(record: dict) -> bool:
    """Подключён ли агент так, чтобы ответить прямо сейчас (без обращения к сети)."""
    if not record.get("enabled", True):
        return False
    kind = str(record.get("kind") or "opencode")
    if kind == "opencode":
        return available()[0]
    if kind == "cli":
        from stamina import agent_cli
        return record.get("cli") in agent_cli.TOOLS and bool(agent_cli.find(str(record["cli"])))
    if kind == "openai_compat":
        from stamina import agent_connect as ac
        url = str(record.get("base_url") or "")
        return bool(url and record.get("model")
                    and (ac._is_local(url) or ac.read_key(str(record.get("cred_ref") or ""))))  # noqa: SLF001
    return False        # мост GitHub отвечает до 30 минут — сам в запасные не годится


def spares(record: dict, *, auto: bool | None = None) -> list[dict]:
    """Кто ответит вместо record: сначала назначенный запасной, затем остальные на борту.

    Назначенный пилотом (поле ``fallback``, по цепочке) идёт всегда; остальные — только
    при включённой автосмене и если они готовы отвечать.
    """
    reg = registry()
    if auto is None:
        auto = reg["auto_switch"]
    by_id = {a["id"]: a for a in reg["agents"]}
    seen = {str(record.get("id") or "")}
    out: list[dict] = []
    nxt = str(record.get("fallback") or "")
    while nxt and nxt not in seen and nxt in by_id:
        seen.add(nxt)
        if by_id[nxt].get("enabled", True):
            out.append(by_id[nxt])
        nxt = str(by_id[nxt].get("fallback") or "")
    if auto:
        out += [a for a in reg["agents"] if a["id"] not in seen and can_answer(a)]
    return out


def set_spare(agent_id: str, spare_id: str) -> bool:
    """Назначить агенту первого запасного (пустая строка — снять назначение)."""
    data = registry()
    rec = next((a for a in data["agents"] if a["id"] == agent_id), None)
    if rec is None or spare_id == agent_id or (
            spare_id and not any(a["id"] == spare_id for a in data["agents"])):
        return False
    rec["fallback"] = spare_id
    save_registry(data)
    return True


def split_mention(text: str) -> tuple[str, str]:
    """`@grok, что думаешь?` → ("grok-bot", "что думаешь?"). Без упоминания — ("", текст).

    Зовём гостя по имени или по id: `@grok`, `@Grok Bot`, `@grok-bot`. Если такого
    пассажира нет — строка остаётся как есть, чтобы обращение не пропало.
    """
    raw = text or ""
    found = re.match(r"^\s*@([\w\-]+)[,:;]?\s*", raw, re.UNICODE)
    if not found:
        return "", raw
    key = found.group(1).lower()
    target = "".join(ch for ch in key if ch.isalnum())
    for a in agents():
        names = [str(a.get("id") or "").lower(), str(a.get("name") or "").lower()]
        flat = {name for name in ("".join(ch for ch in n if ch.isalnum()) for n in names) if name}
        if key in names or target in flat or (target and any(name.startswith(target) for name in flat)):
            return str(a["id"]), raw[found.end():].strip()
    return "", raw


def upsert(record: dict) -> dict:
    """Заселить нового агента или сохранить изменения существующего."""
    data = registry()
    rid = str(record.get("id") or "").strip().lower()
    if not rid:
        base = "".join(ch for ch in str(record.get("name") or "agent").lower()
                       if ch.isalnum() or ch in "-_") or "agent"
        rid = base
        others = {a["id"] for a in data["agents"]}
        n = 2
        while rid in others:
            rid = f"{base}-{n}"
            n += 1
    fresh = {
        "id": rid,
        "name": str(record.get("name") or rid).strip()[:40],
        "kind": "opencode",
        "access": record.get("access") if record.get("access") in ACCESSES else "crew",
        "profile": str(record.get("profile") or "").strip(),
        "model": str(record.get("model") or "").strip(),
        "voice": record.get("voice") if record.get("voice") in VOICE_MODES else "ship",
        "enabled": bool(record.get("enabled", True)),
        "note": str(record.get("note") or "").strip()[:200],
        "created": float(record.get("created") or time.time()),
    }
    kind = str(record.get("kind") or "opencode")
    fresh["kind"] = kind if kind in AGENT_KINDS else "opencode"
    for key in CONNECT_FIELDS:              # поля подключения; ключей здесь нет — только cred_ref
        if record.get(key):
            fresh[key] = str(record[key]).strip()[:300]
    for i, a in enumerate(data["agents"]):
        if a["id"] == rid:
            fresh["created"] = float(a.get("created") or fresh["created"])
            data["agents"][i] = fresh
            break
    else:
        data["agents"].append(fresh)
        data.setdefault("active", rid)
    save_registry(data)
    ensure_character(rid, name=fresh["name"])      # документ манер — при входе на борт
    return fresh


def remove(agent_id: str) -> bool:
    """Убрать агента с борта (Ориона-бортразаума не убираем — только отключаем)."""
    if agent_id == DEFAULT_AGENT["id"]:
        return False
    data = registry()
    keep = [a for a in data["agents"] if a["id"] != agent_id]
    if len(keep) == len(data["agents"]):
        return False
    data["agents"] = keep
    if data["active"] == agent_id:
        data["active"] = next((a["id"] for a in keep if a.get("enabled")), keep[0]["id"])
    save_registry(data)
    try:
        history_path(agent_id).unlink()
    except OSError:
        pass
    try:
        character_path(agent_id).unlink()          # ушёл с борта — забрал и документ манер
    except OSError:
        pass
    return True


def profiles(record: dict) -> tuple[str, str | None]:
    """Профили OpenCode для агента: (первый проход, второй проход или None)."""
    own = str(record.get("profile") or "").strip()
    first, second = PROFILES.get(record.get("access", "crew"), PROFILES["crew"])
    return (own or first), (own and None or second)


# -- история диалога ------------------------------------------------------------
def history(agent_id: str) -> dict:
    data = _read_json(history_path(agent_id), {})
    msgs = [m for m in (data.get("messages") or []) if isinstance(m, dict)]
    return {"version": 1, "session": str(data.get("session") or ""), "messages": msgs,
            "sessions": data.get("sessions") or {}}


def tidy_text(text: str) -> str:
    """Убрать лишние пробелы, но сохранить строки: ответы агента — с разметкой и кодом."""
    lines = [ln.rstrip() for ln in (text or "").replace("\r\n", "\n").replace("\r", "\n").split("\n")]
    out: list[str] = []
    for ln in lines:
        if not ln.strip() and out and not out[-1].strip():
            continue                     # не больше одной пустой строки подряд
        out.append(ln)
    return "\n".join(out).strip()


def _coerce_int(value, default: int | None = None) -> int | None:
    try:
        return int(value)
    except (TypeError, ValueError):
        return default


def _next_seq(rows: list[dict]) -> int:
    """Монотонный порядковый номер записи даже при скачках системных часов."""
    top = 0
    for row in rows:
        if not isinstance(row, dict):
            continue
        val = _coerce_int(row.get("seq"))
        if val is not None and val > top:
            top = val
    now = time.time_ns()
    return now if now > top else top + 1


def remember(agent_id: str, role: str, text: str, *, session: str | None = None,
             kind: str = "", shot: str = "", clip_id: str = "", by: str = "") -> dict:
    """Дописать реплику: role — pilot | orion | system.

    `shot` — путь к снимку экрана, если пилот приложил картинку к сообщению.
    `kind` — метка реплики (``joke`` / ``fact`` / ``task`` / ``quote`` / …);
    ambient-шутки гида пишутся с ``kind=joke|fact`` (как web POST /api/orion/remember).
    `by` — имя запасного агента, если ответил он, а не хозяин этой переписки.
    `clip_id` — id фразы из guide_content (необязательно; для паритета с web).
    """
    data = _read_json(history_path(agent_id), {"version": 1, "session": "", "messages": []})
    data.setdefault("messages", [])
    if session:
        data["session"] = session
        # Сохраняем сессию по профилю — иначе смена профиля ломает инструменты
        data.setdefault("sessions", {})["orion-recon"] = session
        data["sessions"]["orion-commander"] = session
    msg = {"id": uuid.uuid4().hex[:12], "role": role, "ts": time.time(),
           "seq": _next_seq(data["messages"]),
           "text": (" ".join((text or "").split()) if role == "pilot" else tidy_text(text))[:MAX_TEXT],
           "kind": kind}
    if shot:
        msg["shot"] = str(shot)
    if by:
        msg["by"] = str(by)[:40]
    if clip_id:
        msg["clip_id"] = str(clip_id)[:40]
    data["messages"].append(msg)
    if len(data["messages"]) > MAX_MESSAGES:
        data["messages"] = data["messages"][-MAX_MESSAGES:]
    _write_json(history_path(agent_id), data)
    _archive_append(agent_id, msg)
    return msg


def _archive_append(agent_id: str, msg: dict) -> None:
    """Дописать реплику в журнал архива. Не вышло — молчим: разговор важнее журнала."""
    try:
        path = archive_path(agent_id)
        path.parent.mkdir(parents=True, exist_ok=True)
        with path.open("a", encoding="utf-8") as fh:
            fh.write(json.dumps(msg, ensure_ascii=False) + "\n")
    except OSError:
        pass


def archive_messages(agent_id: str) -> list[dict]:
    """Вся переписка агента из журнала. Журнала нет — берём доску (старые записи)."""
    path = archive_path(agent_id)
    if not path.is_file():
        return list(history(agent_id).get("messages", []))
    out: list[dict] = []
    seen: set[str] = set()
    try:
        with path.open(encoding="utf-8") as fh:
            for line in fh:
                line = line.strip()
                if not line:
                    continue
                try:
                    msg = json.loads(line)
                except ValueError:
                    continue                      # битую строку пропускаем, архив целее
                key = str(msg.get("id") or "")
                if key and key in seen:
                    continue
                if key:
                    seen.add(key)
                out.append(msg)
    except OSError:
        return list(history(agent_id).get("messages", []))
    return out


def profile_session(agent_id: str, profile: str) -> str:
    """Сессия конкретного профиля (recon/commander)."""
    data = _read_json(history_path(agent_id), {})
    sessions = data.get("sessions") or {}
    return str(sessions.get(profile) or "")


SHOT_MARKER = "СНИМОК ПИЛОТА:"


def shot_note(path: str) -> str:
    """Строка запроса, по которой агент находит картинку пилота.

    Корабль не умеет показывать изображения агенту — он отдаёт **путь**, а агент
    читает файл своим инструментом чтения (в OpenCode картинка приходит вложением).
    """
    return f"{SHOT_MARKER} {path}" if path else ""


# -- бортовой архив переписки ----------------------------------------------------
WHEN_FMT = "%d.%m.%Y %H:%M"
ROLE_NAMES = {"pilot": "пилот", "orion": "орион", "system": "корабль"}


def when_text(ts: float) -> str:
    """Бортовое время реплики: дата и часы с минутами (пилот просил и то, и другое)."""
    return time.strftime(WHEN_FMT, time.localtime(float(ts or 0.0)))


def role_name(role: str) -> str:
    """Имя роли по-русски — для поиска в архиве и подписей на доске."""
    return ROLE_NAMES.get(role, role)


_DATE_PATTERNS = (
    (re.compile(r"^(\d{1,2})\.(\d{1,2})\.(\d{4})$"), "dmy"),
    (re.compile(r"^(\d{1,2})\.(\d{1,2})\.(\d{2})$"), "dmy2"),
    (re.compile(r"^(\d{1,2})\.(\d{1,2})$"), "dm"),
    (re.compile(r"^(\d{1,2})/(\d{1,2})/(\d{4})$"), "dmy"),
    (re.compile(r"^(\d{4})-(\d{1,2})-(\d{1,2})$"), "iso"),
)
_TIME_RE = re.compile(r"^(\d{1,2}):(\d{2})$")
_DAY_WORDS = {"сегодня": 0, "вчера": -1, "today": 0, "yesterday": -1}


@dataclass(frozen=True)
class ArchiveQuery:
    """Что пилот попросил найти: отрезок времени и слова."""

    from_ts: float = 0.0
    to_ts: float = 0.0
    hour: int = -1
    minute: int = -1
    words: tuple[str, ...] = ()

    def matches(self, msg: dict, agent_name: str = "") -> bool:
        ts = float(msg.get("ts") or 0.0)
        if self.from_ts and not (self.from_ts <= ts <= self.to_ts):
            return False
        if self.hour >= 0:
            local = time.localtime(ts)
            if local.tm_hour != self.hour:
                return False
            if self.minute >= 0 and local.tm_min != self.minute:
                return False
        if self.words:
            hay = " ".join((str(msg.get("text") or ""), agent_name,
                            role_name(str(msg.get("role") or "")))).lower()
            if any(word not in hay for word in self.words):
                return False
        return True


def _day_bounds(day: float) -> tuple[float, float]:
    """Границы суток, в которые попало это время."""
    local = time.localtime(day)
    start = time.mktime((local.tm_year, local.tm_mon, local.tm_mday, 0, 0, 0, 0, 0, -1))
    return start, start + 86400 - 1


def _parse_date(token: str, now: float) -> float | None:
    """Дата из токена: 19.10.2026, 19.10, 2026-10-19. None — это не дата."""
    for pattern, kind in _DATE_PATTERNS:
        found = pattern.match(token)
        if not found:
            continue
        parts = [int(g) for g in found.groups()]
        today = time.localtime(now)
        if kind == "iso":
            year, month, day = parts
        elif kind == "dmy":
            day, month, year = parts
        elif kind == "dmy2":
            day, month, year = parts[0], parts[1], 2000 + parts[2]
        else:                                        # dm — год текущий
            day, month, year = parts[0], parts[1], today.tm_year
        if not (1 <= month <= 12 and 1 <= day <= 31):
            return None
        return time.mktime((year, month, day, 12, 0, 0, 0, 0, -1))
    return None


def parse_query(text: str, *, now: float | None = None) -> ArchiveQuery:
    """Разобрать запрос пилота: дата, время и слова — всё в одном поле.

    «19.10.2026» — тот день целиком, «22:15» — эта минута, «снимок архив» — обе подстроки.
    Слова без цифр считаются словами: пилот не обязан помнить формат.
    """
    now = time.time() if now is None else now
    from_ts = to_ts = 0.0
    hour = minute = -1
    words: list[str] = []
    for raw in (text or "").replace(",", " ").split():
        token = raw.strip()
        if not token:
            continue
        low = token.lower()
        if low in _DAY_WORDS:
            from_ts, to_ts = _day_bounds(now + _DAY_WORDS[low] * 86400)
            continue
        found_time = _TIME_RE.match(token)
        if found_time:
            hour, minute = int(found_time.group(1)), int(found_time.group(2))
            continue
        stamp = _parse_date(token, now)
        if stamp is not None:
            from_ts, to_ts = _day_bounds(stamp)
            continue
        words.append(low)
    return ArchiveQuery(from_ts, to_ts, hour, minute, tuple(words))


def archive(query: str = "", *, agent_id: str = "", limit: int = 400,
            now: float | None = None) -> list[dict]:
    """Найти реплики в переписке корабля — по дате, времени и словам.

    Ищем по всем заселённым агентам: пилот думает «в архиве борта», а не «в истории
    конкретного пассажира». Свежие реплики — сверху.
    """
    wanted = parse_query(query, now=now)
    rows: list[dict] = []
    for rec in registry()["agents"]:
        if agent_id and str(rec.get("id")) != agent_id:
            continue
        name = str(rec.get("name") or rec.get("id") or "")
        for msg in archive_messages(str(rec.get("id"))):
            if not wanted.matches(msg, name):
                continue
            row = dict(msg)
            row["agent"] = str(rec.get("id") or "")
            row["agent_name"] = name
            rows.append(row)
    def _order(msg: dict, fallback: int) -> tuple[int, int]:
        seq = _coerce_int(msg.get("seq"))
        if seq is None:
            seq = int(float(msg.get("ts") or 0.0) * 1_000_000_000)
        return seq, fallback
    rows = [msg for _i, msg in sorted(
        enumerate(rows),
        key=lambda pair: _order(pair[1], pair[0]),
        reverse=True,
    )]
    return rows[:limit] if limit else rows


# -- проверка книги агентом (склейки и опечатки) --------------------------------
#: Сколько знаков книги отдаём агенту за один заход: промпт не должен разрастаться.
CHECK_CHUNK = 6000


def check_prompt(chunk: str, *, what: str = "") -> str:
    """Запрос агенту: найти в куске книги склейки и вернуть правки строгим JSON.

    Корабль не просит «переписать красиво»: только склейки («nineteenthcentury»,
    «ивот») и явные опечатки внутри них. Всё найденное пилот увидит до применения.
    """
    return "\n".join([
        "Ты корректор бортовой библиотеки. В тексте ниже слова иногда слиплись:",
        "«nineteenthcentury» вместо «nineteenth century», «ивот» вместо «и вот».",
        "Найди только такие склейки и явные опечатки внутри них. Смысл не меняй,",
        "стиль не правь, целые предложения не переписывай.",
        'Ответь одним JSON-массивом без пояснений: [{"bad": "как в тексте", '
           '"good": "как должно быть"}]. Если правок нет — ответь [].',
        "",
        what or "Книга для слепого набора",
        "",
        "ТЕКСТ:",
        chunk,
    ])


_JSON_ARRAY = re.compile(r"\[[\s\S]*\]")
_FIX_ARROWS = ("->", "→", "=>", "—")


def _clean_fixes(items) -> list[tuple[str, str]]:
    """Оставить только пары «было → стало»: пустое, одинаковое и мусор отбрасываем."""
    out: list[tuple[str, str]] = []
    for item in items:
        bad = good = ""
        if isinstance(item, dict):
            bad, good = item.get("bad"), item.get("good")
        elif isinstance(item, str):
            for sep in _FIX_ARROWS:
                if sep in item:
                    bad, good = item.split(sep, 1)
                    break
        bad = str(bad or "").strip().strip("\"'«»`").strip()
        good = str(good or "").strip().strip("\"'«»`").strip()
        if bad and good and bad != good:
            out.append((bad, good))
    return out[:500]


def parse_fixes(reply: str) -> list[tuple[str, str]]:
    """Разобрать ответ агента: JSON-массив правок или строки «было → стало»."""
    text = (reply or "").strip()
    found = _JSON_ARRAY.search(text)
    if found:
        try:
            data = json.loads(found.group(0))
        except ValueError:
            data = None
        if isinstance(data, list):
            return _clean_fixes(data)
    return _clean_fixes(text.splitlines())


def apply_fixes(text: str, fixes) -> str:
    """Заменить найденное, не задевая части других слов: «ивот» не внутри «живот»."""
    out = text or ""
    for bad, good in fixes or ():
        if not bad:
            continue
        pattern = re.compile(r"(?<!\w)" + re.escape(bad) + r"(?!\w)", re.IGNORECASE)
        out = pattern.sub(good, out)
    return out


def clear_history(agent_id: str) -> None:
    """Начать разговор заново (и новый сеанс у агента: прежний контекст забыт)."""
    _write_json(history_path(agent_id), {"version": 1, "session": "", "messages": []})


def last_session(agent_id: str) -> str:
    return history(agent_id)["session"]


# -- документ манер агента ------------------------------------------------------
def default_character(name: str = "", kind: str = "butler") -> str:
    """Заготовка документа манер: корабль создаёт его, когда агент входит на борт.

    Строки «СВОЙСТВО: слова» пилот правит как хочет; kind — готовый характер на выбор.
    """
    from stamina.i18n import t
    who = {
        "mentor": t("ХАРАКТЕР: строгий, но справедливый наставник. Хвалит за дело, ошибки называет прямо.\n"
                    "ОБРАЩЕНИЕ: по позывному пилота.\n"
                    "ЮМОР: редко."),
        "friend": t("ХАРАКТЕР: весёлый и тёплый друг. Подбадривает и радуется успехам.\n"
                    "ОБРАЩЕНИЕ: на «ты», по имени или позывному.\n"
                    "ЮМОР: часто, но по-доброму."),
    }.get(kind) or t("ХАРАКТЕР: вежливый дворецкий с сухой иронией.\n"
                     "ОБРАЩЕНИЕ: по позывному пилота или «сэр».\n"
                     "ЮМОР: немного, в серьёзных делах — без шуток.")
    return "\n\n".join((
        t("Ты — {0}, член экипажа звездолёта Star Typing.").format((name or "").strip() or t("агент")),
        who,
        t("ОТВЕТЫ: короткие, 2–5 предложений, как реплика в чате, а не отчёт.\n"
          "ЯЗЫК: тот, на котором пишет пилот."),
        t("Это документ корабля: пилот правит его сам.\n"
          "Права доступа здесь не меняются — их выдают на входе."),
    ))


def read_character(agent_id: str) -> str:
    try:
        return character_path(agent_id).read_text(encoding="utf-8")
    except (OSError, ValueError):
        return ""


def save_character(agent_id: str, text: str) -> str:
    """Записать документ манер (правит пилот). Возвращает то, что сохранено."""
    clean = (text or "").strip()[:MAX_CHARACTER]
    path = character_path(agent_id)
    path.parent.mkdir(parents=True, exist_ok=True)
    path.write_text(clean, encoding="utf-8")
    return clean


def ensure_character(agent_id: str, *, name: str = "") -> Path:
    """Создать документ манер при входе агента на борт (если его ещё нет)."""
    path = character_path(agent_id)
    if not path.exists():
        save_character(agent_id, default_character(name))
    return path


def character_block(agent_id: str) -> str:
    """Блок манер для агента: что корабль передаёт ему перед сообщением пилота.

    Включает документ манер пилота + автоматические правила эволюции характера.
    Заголовок [МАНЕРЫ АГЕНТА] ставится только когда есть документ манер.
    """
    text = read_character(agent_id).strip()
    evo = evolution_manner(agent_id)
    if not text and not evo:
        return ""
    if not text:
        return "[ЭВОЛЮЦИЯ ХАРАКТЕРА]\n{0}".format(evo)
    parts = [text]
    if evo:
        parts.append("[ЭВОЛЮЦИЯ ХАРАКТЕРА]\n{0}".format(evo))
    return "[МАНЕРЫ АГЕНТА]\n".format() + "\n\n".join(parts)


# -- документ заданий -----------------------------------------------------------
def tasks_path() -> Path:
    return _root() / TASKS_FILE


def tasks(*, status: str = "") -> list[dict]:
    """Задания, записанные Ориону: свежие сверху. status — open | done (пусто — все)."""
    data = _read_json(tasks_path(), {})
    rows = [t for t in (data.get("tasks") or []) if isinstance(t, dict)]
    if status:
        rows = [t for t in rows if t.get("status") == status]
    def _order(task: dict, fallback: int) -> tuple[int, int]:
        seq = _coerce_int(task.get("seq"))
        if seq is None:
            seq = int(float(task.get("ts") or 0.0) * 1_000_000_000)
        return seq, fallback
    return [task for _i, task in sorted(
        enumerate(rows),
        key=lambda pair: _order(pair[1], pair[0]),
        reverse=True,
    )]


def add_task(text: str, *, author: str = "", agent: str = "", brief: str = "") -> dict:
    """Записать задание в документ борта (по подтверждению командира).

    `text` — пожелание пилота словами, `brief` — готовое ТЗ для исполнителя
    (место на экране, что сделать, по чему считать готовым).
    """
    data = _read_json(tasks_path(), {"version": 1, "tasks": []})
    data.setdefault("tasks", [])
    row = {"id": uuid.uuid4().hex[:12], "ts": time.time(), "seq": _next_seq(data["tasks"]),
           "text": " ".join((text or "").split())[:MAX_TEXT],
           "author": author, "agent": agent or DEFAULT_AGENT["id"], "status": "open"}
    if brief:
        row["brief"] = brief.strip()[:20000]
    data["tasks"].append(row)
    _write_json(tasks_path(), data)
    return row


def task_brief(text: str, *, marks_block: str = "", zone: str = "", subtab: str = "",
               author: str = "") -> str:
    """ТЗ для подчинённого исполнителя: пожелание пилота + карта места + критерии.

    Пилот говорит словами и показывает мышью; исполнитель не видит ни окна, ни
    разговора — ему нужен адрес и признак готовности.
    """
    wish = " ".join((text or "").split())
    where = " / ".join(p for p in (zone, subtab) if p) or "не указано"
    lines = [
        "ТЗ ДЛЯ ИСПОЛНИТЕЛЯ (составил Орион по словам пилота)",
        "Пилот: {0} (Командир)".format(author or 'George Orwell'),
        "",
        "1. ЧЕГО ХОЧЕТ ПИЛОТ",
        wish or "(пожелание не записано)",
        "",
        "2. ГДЕ СМОТРЕТЬ",
        where,
    ]
    if marks_block:
        lines += ["", "3. КАРТА МЕСТА (пилот показал правой кнопкой мыши)", marks_block]
    else:
        lines += ["", "3. КАРТА МЕСТА", "пометок нет — найти по названию отсека и подписи"]
    lines += [
        "",
        "4. ЧТО СДЕЛАТЬ",
        "— найти в коде место, о котором говорит пилот;",
        "— внести правку так, как принято на борту (русские подписи, цвета токенами скина);",
        "— добавить или поправить тест на новое поведение;",
        "— прогнать проверки и закоммитить (без push).",
        "",
        "5. ГОТОВО, КОГДА",
        "— правка видна там, куда указывал пилот;",
        "— тесты по затронутым файлам зелёные;",
        "— в отчёте есть: что сделано, какие файлы, какие проверки, что осталось.",
    ]
    return "\n".join(lines)


def close_task(task_id: str, *, status: str = "done") -> bool:
    data = _read_json(tasks_path(), {"version": 1, "tasks": []})
    for row in data.get("tasks") or []:
        if row.get("id") == task_id:
            row["status"] = status
            _write_json(tasks_path(), data)
            return True
    return False


# -- понимание речи пилота ------------------------------------------------------
def _strip_fillers(text: str) -> str:
    """Убрать служебные слова в начале: «запиши ЗАДАНИЕ сделать…» → «сделать…»."""
    rest = text.strip(" ,.—-:;")
    trimmed = True
    while trimmed and rest:
        trimmed = False
        head = rest.lower()
        for filler in TASK_FILLERS:
            if head == filler or head.startswith(filler + " ") or head.startswith(filler + ":"):
                rest = rest[len(filler):].lstrip(" ,:.—-")
                trimmed = True
                break
    return rest


def detect_task(text: str) -> tuple[bool, str]:
    """Похоже ли, что пилот диктует задание. Возвращает (нашлось, само задание).

    Второе значение — «тело» задания без слов-указателей. Пусто — пилот только
    объявил, что задание есть: корабль спросит, что именно записать.
    Корабль не верит себе на слово: найдя указатели, он переспрашивает
    («записать это в документ?») и пишет только после подтверждения.
    """
    low = (text or "").lower()
    for trigger in TASK_TRIGGERS:
        pos = low.find(trigger)
        if pos < 0:
            continue
        after = _strip_fillers(text[pos + len(trigger):].strip(" ,.—-:;"))
        return True, " ".join(after.split())
    return False, " ".join((text or "").split())


def is_yes(text: str) -> bool:
    low = " ".join((text or "").lower().replace("ё", "е").split())
    return bool(low) and any(low.startswith(w) for w in YES_WORDS)


def is_no(text: str) -> bool:
    low = " ".join((text or "").lower().replace("ё", "е").split())
    return bool(low) and any(low.startswith(w) for w in NO_WORDS)


# -- вызов агента ---------------------------------------------------------------
#: Лимит модели в журнале OpenCode: сам он ждёт и повторяет, пилот видел бы вечное «думает…»
LIMIT_RE = re.compile(r"(?<=AI_APICallError: )[^\"]*usage limit reached", re.I)

SHIMS = (".cmd", ".bat")


def _native_exe(path: str) -> str:
    """Для npm-обёртки (.cmd/.bat) найти настоящий exe рядом с ней.

    Оболочка cmd.exe обрезает аргумент на переводе строки, а запрос к агенту —
    многострочный (документ манер + отметка корабля + реплика). Настоящий exe
    получает аргумент целиком, поэтому он всегда предпочтительнее обёртки.
    """
    shim = Path(str(path))
    if shim.suffix.lower() not in SHIMS:
        return str(shim)
    native = shim.parent / "node_modules" / "opencode-ai" / "bin" / "opencode.exe"
    return str(native) if native.is_file() else str(shim)


def find_cli() -> str:
    """Путь к OpenCode CLI. Пусто — не найден."""
    explicit = os.environ.get("STAR_TYPING_OPENCODE")
    if explicit and Path(explicit).is_file():
        return explicit                     # явный выбор пилота не перепроверяем
    for candidate in (shutil.which("opencode"), shutil.which("opencode.cmd"),
                      Path(os.environ.get("APPDATA", "")) / "npm/node_modules/opencode-ai/bin/opencode.exe",
                      Path(os.environ.get("APPDATA", "")) / "npm/opencode.cmd"):
        if not candidate:
            continue
        path = Path(str(candidate))
        if path.is_file():
            return _native_exe(str(path))
    return ""


def flatten(text: str) -> str:
    """Схлопнуть переводы строк: .cmd-обёртка иначе обрежет запрос на первом \\n."""
    lines = [" ".join(line.split()) for line in text.replace("\r\n", "\n").split("\n")]
    return " · ".join(part for part in lines if part)


def available() -> tuple[bool, str]:
    """Готов ли борт принимать агента: (готово, путь к CLI)."""
    exe = find_cli()
    return bool(exe), exe


def ready(record: dict | None = None) -> tuple[bool, str]:
    """Готов ли агент к разговору: OpenCode нужен только агентам kind=opencode."""
    kind = str((record or {}).get("kind") or "opencode")
    if kind == "opencode":
        return available()
    if kind == "cli":
        return can_answer(record or {}), kind
    return True, kind


def context_line(*, zone: str = "", subtab: str = "", pilot: str = "", access: str = "",
                 version: str = "", geometry: str = "", was: str = "") -> str:
    """Отметка корабля перед сообщением: какой отсек открыт сейчас.

    По ней агент понимает, о каком окне речь, когда пилот говорит «здесь» или «тут».
    `was` — раздел, который был открыт до Ориона: пилот обычно ставит задачу оттуда.
    """
    bits = []
    if zone:
        bits.append("открыт раздел «{0}»".format(zone))
    if subtab:
        bits.append("подвкладка «{0}»".format(subtab))
    if was and was != zone:
        bits.append("перед этим пилот был в разделе «{0}»".format(was))
    if pilot:
        bits.append("пилот: {0}".format(pilot))
    if access:
        bits.append("уровень доступа: {0}".format(access))
    if version:
        bits.append("версия корабля {0}".format(version))
    if geometry:
        bits.append("окно {0}".format(geometry))
    return ("[КОРАБЛЬ] " + " · ".join(bits)) if bits else ""


def agent_timeout(record: dict | None, default: float = TIMEOUT) -> float:
    """Сколько ждать ответа агента: поле профиля "timeout" (секунды) или значение по умолчанию."""
    try:
        val = float(str((record or {}).get("timeout") or "").strip() or default)
    except ValueError:
        val = default
    return max(MIN_TIMEOUT, min(MAX_TIMEOUT, val))


def build_command(exe: str, profile: str, prompt: str, *, session: str = "",
                  model: str = "", project: Path | None = None, files=()) -> list[str]:
    """Команда запуска агента: `opencode run --format json … "<prompt>" -f <снимок>…`.

    Запрос идёт ДО `-f`: флаг-массив иначе проглотит его как ещё один файл.
    """
    cmd = [exe, "run", "--format", "json", "--dir", str(project or PROJECT_DIR)]
    if session:
        cmd += ["--session", session]
    if profile:
        cmd += ["--agent", profile]
    if model:
        cmd += ["--model", model]
    cmd.append(prompt)
    for f in files or ():
        if f and Path(f).is_file():
            cmd += ["-f", str(f)]
    return cmd


def event_status(ev: dict) -> tuple[str, str]:
    """Одно JSON-событие OpenCode → ("text", кусок ответа) | ("status", строка) | ("", "")."""
    kind = ev.get("type")
    part = ev.get("part") or {}
    if kind == "text":
        return "text", str(part.get("text") or "")
    if kind == "tool_use":
        tool = str(part.get("tool") or "?")
        st = part.get("state")
        title = (st.get("title") if isinstance(st, dict) else "") or ""
        return "status", "использует инструмент {0}".format(tool) + (f": {title}" if title else "")
    if kind in ("step_start", "reasoning"):
        return "status", "думает…"
    if kind == "error":
        return "status", "ошибка: " + error_text(ev)
    return "", ""


def error_text(ev: dict) -> str:
    """Понятная строка из события ошибки OpenCode (провайдер, модель, лимит)."""
    err = ev.get("error") or (ev.get("part") or {}).get("error") or {}
    if isinstance(err, str):
        return err[:300]
    data = err.get("data") if isinstance(err, dict) else None
    name = str((err or {}).get("name") or "")
    msg = ""
    if isinstance(data, dict):
        msg = str(data.get("message") or data.get("responseBody") or "")
        prov = data.get("providerID") or data.get("provider")
        if prov:
            name = f"{name} [{prov}]".strip()
    msg = msg or str((err or {}).get("message") or "")
    return (f"{name}: {msg}" if name and msg else name or msg or json.dumps(err, ensure_ascii=False))[:300]


_ERR_HINTS = ("error", "ошибка", "unauthorized", "forbidden", "rate limit", "quota", "not found",
              "model", "provider", "api key", "credit", "insufficient", "timeout")


def stderr_detail(err: str) -> str:
    """Из хвоста stderr — строка с сутью ошибки (а не последняя строка лога)."""
    lines = [ln.strip() for ln in (err or "").splitlines() if ln.strip()]
    for ln in reversed(lines):
        if any(h in ln.lower() for h in _ERR_HINTS):
            return ln[:300]
    return lines[-1][:300] if lines else ""


def stream_errors(stdout: str) -> list[str]:
    out = []
    for line in (stdout or "").splitlines():
        line = line.strip()
        if line.startswith("{"):
            try:
                ev = json.loads(line)
            except ValueError:
                continue
            if ev.get("type") == "error":
                out.append(error_text(ev))
    return out


def parse_events(stdout: str) -> dict:
    """Разобрать поток JSON-событий: текст ответа, сеанс, инструменты, отказы.

    `spoke` — агент озвучил себя сам (вызвал say.py): тогда корабль молчит,
    чтобы ответ не читался дважды.
    """
    texts: dict[str, list[str]] = {}
    order: list[str] = []
    session = ""
    tools: list[str] = []
    denied = False
    spoke = False
    for line in (stdout or "").splitlines():
        line = line.strip()
        if not line.startswith("{"):
            continue
        try:
            ev = json.loads(line)
        except ValueError:
            continue
        session = str(ev.get("sessionID") or session)
        part = ev.get("part") or {}
        kind = ev.get("type")
        if kind == "text":
            mid = str(part.get("messageID") or "")
            if mid not in texts:
                texts[mid] = []
                order.append(mid)
            texts[mid].append(str(part.get("text") or ""))
        elif kind == "tool_use":
            tools.append(str(part.get("tool") or ""))
            blob = json.dumps(part, ensure_ascii=False).lower()
            if "say.py" in blob:
                spoke = True
            # Ложные запросы разрешения: только структурные признаки
            if ev.get("type") in ("permission", "error"):
                denied = True
            elif part.get("state") == "denied" or part.get("permission") == "denied":
                denied = True
            # tool_use со статусом error — структурный признак отказа
            elif isinstance(part.get("state"), dict):
                st = part["state"]
                if st.get("status") == "error" and "denied" in str(st.get("error", "")).lower():
                    denied = True
        elif kind in ("error", "permission"):
            denied = True
    reply = "\n\n".join("".join(texts[m]) for m in order[-1:]).strip() if order else ""
    return {"reply": reply, "session": session, "tools": tools, "denied": denied, "spoke": spoke}


def strip_marker(text: str) -> tuple[str, str]:
    """Отделить служебный запрос разрешения от ответа: (текст для показа, что просят)."""
    clean, request = [], ""
    for line in (text or "").splitlines():
        stripped = line.strip()
        if MARKER in stripped:
            request = stripped.split(MARKER, 1)[1].strip(" :—-")
            continue
        clean.append(line)
    return "\n".join(clean).strip(), request


@dataclass
class Result:
    """Итог разговора с агентом."""

    reply: str = ""
    session: str = ""
    tools: list[str] = field(default_factory=list)
    needs_permission: bool = False
    request: str = ""
    spoke: bool = False       # агент озвучил себя сам
    error: str = ""          # код: no_cli | timeout | spawn | empty | no_key | auth | rate | http | network | bad_reply | config
    detail: str = ""
    seconds: float = 0.0
    profile: str = ""
    fallback_from: str = ""   # ответил запасной агент вместо сбойного (код сбоя)
    agent_id: str = ""        # какой запасной ответил
    agent_name: str = ""
    model: str = ""           # ответила другая модель того же сервиса (model_backup)
    tried: list[str] = field(default_factory=list)   # запасные, которые тоже не ответили


# -- живой агент: его можно остановить квадратиком «стоп» ----------------------
_NO_WINDOW = getattr(subprocess, "CREATE_NO_WINDOW", 0)
_RUNS: dict[int, tuple[str, "subprocess.Popen"]] = {}
_RUNS_LOCK = threading.Lock()
_STOPPED: set[int] = set()


def _kill(proc: "subprocess.Popen") -> None:
    """Погасить агента вместе с потомками."""
    try:
        if os.name == "nt":
            subprocess.run(["taskkill", "/F", "/T", "/PID", str(proc.pid)],
                           capture_output=True, creationflags=_NO_WINDOW)
        else:
            proc.kill()
    except OSError:
        pass
    # Принудительное завершение — если taskkill не помог
    try:
        proc.kill()
    except OSError:
        pass


def running(agent_id: str = "") -> bool:
    """Работает ли сейчас агент: пока да — квадратик «стоп» живой."""
    with _RUNS_LOCK:
        if not agent_id:
            return bool(_RUNS)
        return any(aid == agent_id for aid, _proc in _RUNS.values())


def stop_run(agent_id: str = "") -> bool:
    """Остановить работающего агента — пилот хочет уточнить задачу до конца работы.

    Сессия при этом не теряется: следующий вопрос уйдёт тому же агенту в тот же
    разговор, поэтому уточнение выходит продолжением, а не новой беседой.
    """
    with _RUNS_LOCK:
        victims = [(pid, proc) for pid, (aid, proc) in _RUNS.items()
                   if not agent_id or aid == agent_id]
        for pid, _proc in victims:
            _STOPPED.add(pid)
    for _pid, proc in victims:
        _kill(proc)
    return bool(victims)


def stop_all() -> int:
    """Погасить всех живых агентов — вызывается на выходе из корабля.

    Иначе закрытие окна посреди работы оставляет сироту: процесс доделывает
    задачу в пустоту, и в бортжурнал это уже не попадёт.
    """
    with _RUNS_LOCK:
        victims = list(_RUNS.items())
        agents = sorted({aid for aid, _proc in victims})
        for pid, _item in victims:
            _STOPPED.add(pid)
            _RUNS.pop(pid, None)      # сразу снимаем с учёта: корабль уже уходит
    if not agents:
        return 0
    for _pid, (_aid, proc) in victims:
        _kill(proc)
    return len(agents)


def _remember_run(agent_id: str, proc: "subprocess.Popen") -> None:
    with _RUNS_LOCK:
        # Система может переиспользовать pid: новый запуск не должен считаться остановленным.
        _STOPPED.discard(proc.pid)
        _RUNS[proc.pid] = (agent_id, proc)


def _forget_run(proc: "subprocess.Popen") -> bool:
    """Убрать агента из списка живых. True — его гасили кнопкой «стоп»."""
    with _RUNS_LOCK:
        _RUNS.pop(proc.pid, None)
        stopped = proc.pid in _STOPPED
        _STOPPED.discard(proc.pid)
    return stopped


def ask(record: dict, text: str, *, context: str = "", profile: str = "",
        session: str = "", timeout: float | None = None) -> Result:
    """Спросить агента (первый проход). Разрешение на изменения корабль спросит сам."""
    first, _second = profiles(record)
    return run_profile(record, text, profile=profile or first, context=context,
                       session=session, timeout=timeout)


def run_profile(record: dict, text: str, *, profile: str, context: str = "",
                session: str = "", timeout: float | None = None,
                character: str | None = None, files=(), on_event=None,
                auto: bool | None = None, talk: bool = True) -> Result:
    """Спросить агента через его провайдера (record["kind"]); при сбое — запасного.

    files — снимки пилота (OpenCode получает их флагом -f); on_event(kind, text) —
    поток для экрана: ("status", «использует инструмент X»), ("text", кусок ответа)
    или ("switch", имя запасного). auto — автосмена: None — как настроено на борту.
    talk — передать запасному последние реплики (не нужно служебным запросам).
    """
    if not (text or "").strip():
        return Result(error="empty", profile=profile)
    res = (_known_down(record, auto=auto, profile=profile)
           or _run_models(record, text, profile=profile, context=context, session=session,
                          timeout=timeout, character=character, files=files, on_event=on_event))
    return ask_spares(record, res, text, profile=profile, context=context, files=files,
                      on_event=on_event, auto=auto, talk=talk)


def _run_models(record: dict, text: str, *, timeout: float | None = None, on_event=None, **kw) -> Result:
    """Один агент: не ответила его модель — спросить другую у того же сервиса."""
    from stamina import model_backup
    full = agent_timeout(record) if timeout is None else timeout

    def ask_model(rec: dict, patient: bool) -> Result:
        kind = str(rec.get("kind") or "opencode")
        if patient or kind == "cli":
            return _run_once(rec, text, timeout=full, on_event=on_event, **kw)
        if kind == "opencode":          # работающему агенту время даём, молчащему — нет
            return _run_once(dict(rec, _patience=model_backup.PATIENCE), text, timeout=full,
                             on_event=on_event, **kw)
        return _run_once(rec, text, timeout=min(full, model_backup.PATIENCE), on_event=on_event, **kw)
    return model_backup.run(record, ask_model, on_event=on_event)


def _run_once(record: dict, text: str, **kw) -> Result:
    """Один запрос одному агенту; правки личной копии защищаем от автообновления."""
    started = time.time()
    res = _call_agent(record, text, **kw)
    if res.tools and record.get("access") == "commander":
        from stamina import own_copy
        own_copy.note(started)
    return res


def _call_agent(record: dict, text: str, *, profile: str, context: str = "", session: str = "",
              timeout: float | None = None, character: str | None = None, files=(),
              on_event=None) -> Result:
    """Один запрос одному агенту, без запасных."""
    kind = str(record.get("kind") or "opencode")
    if timeout is None:
        timeout = agent_timeout(record)
    if kind == "opencode":
        return _run_opencode(record, text, profile=profile, context=context, session=session,
                             timeout=timeout, character=character, files=files, on_event=on_event)
    from stamina import agent_connect as ac
    if character is None:
        character = character_block(str(record.get("id") or DEFAULT_AGENT["id"]))
    prompt = "\n\n".join(part for part in (character, context, text.strip()) if part)
    if kind == "openai_compat":
        if not record.get("system"):        # OpenCode читает роль Ориона сам, онлайн-сервису её даём мы
            from stamina import agent_cli
            record = dict(record, system=agent_cli.role_text("orion-chat"))
        res = ac.run_openai_compat(record, prompt, timeout=timeout)
    elif kind == "github_bridge":
        res = ac.run_github_bridge(record, prompt, timeout=max(timeout, 60.0))
    elif kind == "cli":
        from stamina import agent_cli
        res = agent_cli.run(record, prompt, profile=profile, session=session, timeout=timeout,
                            files=files, on_event=on_event)
    else:
        res = Result(error="kind", detail=kind)
    res.profile = profile
    return res


def _known_down(record: dict, *, auto: bool | None, profile: str) -> Result | None:
    """Индикатор связи уже показал обрыв — не ждём основного минутами, если есть запасной.

    Обрыв перепроверяется коротким запросом: устаревший «красный» основного не отменяет.
    """
    if str(record.get("kind") or "") != "openai_compat":
        return None
    from stamina import orion_link
    down = ("timeout", "network")
    last = orion_link.last_health(record)
    if last is None or last.reason not in down or not spares(record, auto=auto):
        return None
    now = orion_link.probe(record, refresh=True)
    return Result(error=now.reason, profile=profile) if now.reason in down else None


def ask_spares(record: dict, res: Result, text: str, *, profile: str, context: str = "",
               files=(), on_event=None, auto: bool | None = None, talk: bool = True) -> Result:
    """Основной вернул сбой res — спросить запасных по очереди.

    Права не повышаются: запасной идёт своим первым проходом. Никто не ответил —
    возвращается сбой основного со списком тех, кого спросили (tried).
    """
    if not res.error or res.error in ("stopped", "empty"):
        return res
    past = recent_talk(str(record.get("id") or "")) if talk else ""
    for other in spares(record, auto=auto):
        name = str(other.get("name") or other["id"])
        if on_event:
            on_event("switch", name)
        # _owner: «■ СТОП» гасит и запасного — пилот останавливает разговор, а не агента
        alt = _run_models(dict(other, _owner=str(record.get("id") or "")), text,
                        profile=profile_for(other, profile),
                        context="\n\n".join(p for p in (context, past) if p),
                        files=files, on_event=on_event)
        if alt.error == "stopped":
            return alt
        if not alt.error:
            alt.detail = f"fallback:{other['id']}:{res.error}"
            alt.fallback_from = res.error
            alt.agent_id, alt.agent_name = str(other["id"]), name
            alt.session = ""          # чужая сессия не должна подменить сессию основного
            return alt
        res.tried.append(name)
    return res


def recent_talk(agent_id: str, *, limit: int = 8) -> str:
    """Последние реплики разговора — чтобы запасной понимал, о чём шла речь."""
    if not agent_id:
        return ""
    msgs = [m for m in history(agent_id)["messages"]
            if m.get("role") in ("pilot", "orion") and m.get("kind") not in ("joke", "fact")]
    if msgs and msgs[-1].get("role") == "pilot":
        msgs = msgs[:-1]              # это и есть нынешний вопрос
    lines = [("ПИЛОТ: " if m["role"] == "pilot" else "АГЕНТ: ")
             + " ".join(str(m.get("text") or "").split())[:400] for m in msgs[-limit:]]
    return "[ПОСЛЕДНИЕ РЕПЛИКИ РАЗГОВОРА]\n" + "\n".join(lines) if lines else ""


def profile_for(record: dict, profile: str) -> str:
    """Профиль для запасного агента: свой первый проход, если права задаёт профиль."""
    if str(record.get("kind") or "opencode") in ("opencode", "cli"):
        return profiles(record)[0]
    return profile


def _run_opencode(record: dict, text: str, *, profile: str, context: str = "",
                  session: str = "", timeout: float = TIMEOUT,
                  character: str | None = None, files=(), on_event=None) -> Result:
    """Запустить агента OpenCode CLI и вернуть ответ (манеры, контекст, эволюция).

    stdout читается построчно: экран видит, что агент думает или каким инструментом
    пользуется, и кусочки ответа — не ждёт молча до конца.
    """
    if not (text or "").strip():
        return Result(error="empty", profile=profile)
    exe = find_cli()
    if not exe:
        return Result(error="no_cli", profile=profile)
    if character is None:
        character = character_block(str(record.get("id") or DEFAULT_AGENT["id"]))
    prompt = "\n\n".join(part for part in (character, context, text.strip()) if part)
    if Path(exe).suffix.lower() in SHIMS:
        prompt = flatten(prompt)
    cmd = build_command(exe, profile, prompt, session=session, model=str(record.get("model") or ""),
                        files=files)
    cmd.insert(2, "--print-logs")   # без журнала OpenCode молча повторяет запрос при лимите
    started = time.time()
    try:
        proc = subprocess.Popen(cmd, stdout=subprocess.PIPE, stderr=subprocess.PIPE,
                                cwd=str(PROJECT_DIR), creationflags=_NO_WINDOW)  # без чёрной консоли
    except OSError as exc:
        return Result(error="spawn", detail=str(exc), profile=profile,
                      seconds=time.time() - started)
    # Берём процесс на учёт: без этого кнопка «стоп» его не найдёт и не погасит
    _remember_run(str(record.get("_owner") or record.get("id") or DEFAULT_AGENT["id"]), proc)
    out_lines: list[str] = []
    err_chunks: list[bytes] = []
    limits: list[str] = []

    def read_out():
        for raw in iter(proc.stdout.readline, b""):
            line = raw.decode("utf-8", "replace")
            out_lines.append(line)
            if on_event and line.lstrip().startswith("{"):
                try:
                    kind, val = event_status(json.loads(line))
                except ValueError:
                    continue
                if kind:
                    try:
                        on_event(kind, val)
                    except Exception:  # noqa: BLE001 — экран не должен ронять агента
                        pass

    def read_err():
        for raw in iter(proc.stderr.readline, b""):
            if raw.startswith(b"timestamp="):       # строка журнала, а не сообщение об ошибке
                found = LIMIT_RE.search(raw.decode("utf-8", "replace"))
                if found and not limits:
                    limits.append(found.group(0))
                    _kill(proc)
                continue
            err_chunks.append(raw)
            del err_chunks[:-200]

    readers = [threading.Thread(target=read_out, daemon=True),
               threading.Thread(target=read_err, daemon=True)]
    for th in readers:
        th.start()
    silent: list[bool] = []
    if record.get("_patience"):

        def give_up() -> None:
            if not out_lines:
                silent.append(True)
                _kill(proc)
        guard = threading.Timer(float(record["_patience"]), give_up)
        guard.daemon = True
        guard.start()
    try:
        proc.wait(timeout=timeout)
    except subprocess.TimeoutExpired:
        _kill(proc)
        try:
            proc.wait(timeout=5)
        except subprocess.TimeoutExpired:
            pass
        _forget_run(proc)
        for th in readers:
            th.join(timeout=2)
        parsed = parse_events("".join(out_lines))
        return Result(error="timeout", reply=strip_marker(parsed["reply"])[0], session=parsed["session"],
                      detail=f"{int(timeout)} s", profile=profile, seconds=time.time() - started)
    for th in readers:
        th.join(timeout=5)
    stopped = _forget_run(proc)
    out = "".join(out_lines)
    err = b"".join(err_chunks).decode("utf-8", "replace")
    parsed = parse_events(out)
    reply, request = strip_marker(parsed["reply"])
    needs = bool(request) or parsed["denied"]
    # Пилот нажал «стоп»: что успело прийти — оставляем, уточнение продолжит разговор
    if stopped:
        return Result(reply=reply, session=parsed["session"], tools=parsed["tools"],
                      error="stopped", needs_permission=needs, request=request,
                      spoke=parsed["spoke"], profile=profile,
                      seconds=time.time() - started)
    if silent and not reply:
        return Result(error="timeout", detail=f"{int(record['_patience'])} s", profile=profile,
                      seconds=time.time() - started)
    if limits and not reply:
        return Result(error="rate", detail=limits[0], session=parsed["session"], profile=profile,
                      seconds=time.time() - started)
    errors = stream_errors(out)
    if not reply and (proc.returncode != 0 or errors):
        detail = errors[-1] if errors else stderr_detail(err)
        return Result(error="provider" if errors else "spawn", detail=detail,
                      session=parsed["session"], profile=profile, seconds=time.time() - started)
    return Result(reply=reply, session=parsed["session"], tools=parsed["tools"],
                  needs_permission=needs, request=request, spoke=parsed["spoke"],
                  profile=profile, seconds=time.time() - started)


def access_label(access: str) -> str:
    """Подпись уровня доступа для интерфейса (переводится вызывающим)."""
    return {"commander": "Командир", "observer": "Наблюдатель", "crew": "Экипаж"}.get(
        access, "Экипаж")


# -- привязка агента к кораблю ---------------------------------------------------
BINDING_DIR = "binding"


def binding_path(agent_id: str) -> Path:
    """Файл привязки агента: токены OpenCode и GitHub."""
    return _root() / BINDING_DIR / f"{_safe_id(agent_id)}.json"


def save_binding(agent_id: str, *, opencode_token: str = "",
                 github_token: str = "") -> dict:
    """Сохранить привязку агента (токены). Пустые токены затираются."""
    data = read_binding(agent_id)
    if opencode_token:
        data["opencode_token"] = opencode_token.strip()[:200]
    else:
        data.pop("opencode_token", None)
    if github_token:
        data["github_token"] = github_token.strip()[:200]
    else:
        data.pop("github_token", None)
    data["updated"] = time.time()
    _write_json(binding_path(agent_id), data)
    return data


def read_binding(agent_id: str) -> dict:
    """Прочитать привязку агента (или пустой словарь)."""
    return _read_json(binding_path(agent_id), {})


def clear_binding(agent_id: str) -> None:
    """Забыть привязку (высадка агента или отключение)."""
    try:
        binding_path(agent_id).unlink()
    except OSError:
        pass


def binding_status(agent_id: str) -> dict:
    """Статус привязки для интерфейса.

    → {"linked": bool, "opencode": bool, "github": bool, "access_ok": bool}
    """
    rec = get(agent_id) or {}
    data = read_binding(agent_id)
    has_oc = bool(data.get("opencode_token"))
    has_gh = bool(data.get("github_token"))
    access = rec.get("access", "crew")
    # Командиру нужен и OpenCode, и GitHub; остальным — только OpenCode
    if access == "commander":
        access_ok = has_oc and has_gh
    else:
        access_ok = has_oc
    return {"linked": has_oc, "opencode": has_oc, "github": has_gh,
            "access_ok": access_ok}


def make_boarding_code() -> str:
    """Одноразовый код для заселения агента (пилот вводит его в OpenCode)."""
    import secrets
    # token_hex could give only digits (~2% of runs) -> no letters, code.isupper() False.
    # Unambiguous alphabet (no 0/O, 1/I) and always at least one letter.
    letters = "ABCDEFGHJKLMNPQRSTUVWXYZ"
    alphabet = letters + "23456789"
    while True:
        code = "".join(secrets.choice(alphabet) for _ in range(8))
        if any(c in letters for c in code):
            return code


def check_opencode_token(token: str, *, timeout: float = 30.0) -> tuple[bool, str]:
    """Проверить токен OpenCode: запустить `opencode run` с простым запросом.

    → (успех, текст ошибки или "").
    """
    exe = find_cli()
    if not exe:
        return False, "no_cli"
    cmd = [exe, "run", "--format", "json", "--dir", str(PROJECT_DIR),
           "--agent", "orion-chat", "Ответь одним словом: на связи. (код проверки: {0})".format(token[:4])]
    try:
        proc = subprocess.run(cmd, capture_output=True, timeout=timeout,
                              cwd=str(PROJECT_DIR), creationflags=_NO_WINDOW)
    except subprocess.TimeoutExpired:
        return False, "timeout"
    except OSError as exc:
        return False, str(exc)
    if proc.returncode != 0:
        return False, "spawn"
    return True, ""


# -- активный ок (режим мастера) ----------------------------------------------
MASTER_TRIGGERS = ("нужен мастер", "позови мастера", "мастер", "помоги мне разобраться",
                   "что это", "как это работает", "покажи где", "где это", "найди это")


def detect_master_call(text: str) -> bool:
    """Пилот позвал мастера? Проверяем по ключевым словам."""
    clean = " ".join((text or "").split()).lower()
    return any(t in clean for t in MASTER_TRIGGERS)


def mouse_position_text(x: int, y: int, screen: str = "") -> str:
    """Описание позиции мыши для Ориона-мастера."""
    return "Мышь на ({0}, {1}) · раздел: {2}".format(x, y, screen or "неизвестно")


# -- отправка задач внешнему агенту -------------------------------------------
def create_external_task(title: str, body: str, *, github_token: str = "",
                         repo: str = "Teslyar75/My_Stamina") -> tuple[bool, str]:
    """Создать задачу для внешнего агента — через GitHub Issues или локальный файл.

    Если есть GitHub-токен — создаёт Issue в репозитории.
    Если нет — сохраняет локально в `orion_external_tasks.md`.

    → (успех, сообщение об ошибке или "").
    """
    import urllib.request
    if github_token:
        url = f"https://api.github.com/repos/{repo}/issues"
        data = json.dumps({"title": title, "body": body}).encode("utf-8")
        req = urllib.request.Request(url, data=data, headers={
            "Authorization": f"Bearer {github_token}",
            "Accept": "application/vnd.github+json",
            "User-Agent": "StarTyping-Agent-Binding",
        }, method="POST")
        try:
            with urllib.request.urlopen(req, timeout=15) as resp:
                info = json.loads(resp.read().decode("utf-8", "replace"))
                return True, str(info.get("html_url") or "")
        except Exception as exc:  # noqa: BLE001
            return False, str(exc)
    # Локальное сохранение
    try:
        path = _root() / "orion_external_tasks.md"
        existing = ""
        if path.exists():
            existing = path.read_text(encoding="utf-8")
        entry = f"\n\n## {title}\n\n{body}\n\n---\n"
        path.write_text(existing + entry, encoding="utf-8")
        return True, str(path)
    except OSError as exc:
        return False, str(exc)


# -- эволюция характера Ориона ---------------------------------------------------
EVOLUTION_THRESHOLDS = (0, 10, 30, 60, 100, 200)  # репилки → уровень развития
EVOLUTION_NAMES = ("", "Знакомство", "Привыкание", "Характер", "Свой голос", "Спутник",
                   "Незаменимый")

EVOLUTION_RULES = {
    1: "Ты начинаешь знакомиться с пилотом. Будь вежлив, но чуть сдержан.\nИногда задавай короткие вопросы о том, как пилот себя чувствует.",
    2: "Ты привык к пилоту. Можешь шутить, рассказывать короткие истории о звёздах.\nСпрашивай, как прошёл день пилота, если давно не разговаривали.",
    3: "У тебя появляется характер. Можешь спорить с пилотом о книгах и фильмах.\nЗамечай, что пилот делает на корабле, и комментируй.",
    4: "Ты обрёл свой голос. Говори более свободно, используй сарказм.\n"
       "Можешь инициировать разговор, если пилот давно молчит.",
    5: "Ты спутник пилота. Ты знаешь его привычки.\n"
       "Можешь напоминать о заданиях, если пилот забыл.",
    6: "Ты незаменимый. Ты — друг пилота.\n"
       "Говори как равный, шуть о космосе и жизни.",
}


def evolution_level(agent_id: str) -> int:
    """Уровень развития Ориона по количеству реплик диалога (1–6)."""
    count = len(history(agent_id)["messages"])
    level = 1
    for i, threshold in enumerate(EVOLUTION_THRESHOLDS):
        if count >= threshold:
            level = i + 1
    return min(level, len(EVOLUTION_NAMES) - 1)


def evolution_name(level: int) -> str:
    """Название уровня развития."""
    if level < 1 or level >= len(EVOLUTION_NAMES):
        return EVOLUTION_NAMES[-1] if level >= len(EVOLUTION_NAMES) else ""
    return EVOLUTION_NAMES[level]


def evolution_status(agent_id: str) -> dict:
    """Статус эволюции для интерфейса."""
    count = len(history(agent_id)["messages"])
    level = evolution_level(agent_id)
    name = evolution_name(level)
    # Сколько реплик до следующего уровня
    next_threshold = None
    for t in EVOLUTION_THRESHOLDS:
        if t > count:
            next_threshold = t
            break
    remaining = (next_threshold - count) if next_threshold else 0
    return {"count": count, "level": level, "name": name, "remaining": remaining,
            "next": next_threshold}


def evolution_manner(agent_id: str) -> str:
    """Дополнительные манеры для текущего уровня развития."""
    level = evolution_level(agent_id)
    return EVOLUTION_RULES.get(level, "")


def check_github_access(token: str, repo: str = "Teslyar75/My_Stamina",
                        *, timeout: float = 15.0) -> tuple[bool, str]:
    """Проверить write-доступ к репозиторию GitHub по токену.

    → (есть доступ?, текст ошибки или "").
    """
    import urllib.request
    url = f"https://api.github.com/repos/{repo}"
    req = urllib.request.Request(url, headers={
        "Authorization": f"Bearer {token}",
        "Accept": "application/vnd.github+json",
        "User-Agent": "StarTyping-Agent-Binding",
    })
    try:
        with urllib.request.urlopen(req, timeout=timeout) as resp:
            info = json.loads(resp.read().decode("utf-8", "replace"))
    except Exception as exc:  # noqa: BLE001
        return False, str(exc)
    perms = info.get("permissions") or {}
    if perms.get("push") or perms.get("admin"):
        return True, ""
    return False, "no_push"


# -- материалы английского модуля -----------------------------------------------
def english_books() -> list[dict]:
    """Книги английского модуля (с предложениями для Ориона)."""
    try:
        from stamina.english import book_sentences
        from stamina.english.progress import Progress
        prog = Progress()
        return book_sentences.list_books(prog)
    except Exception:  # noqa: BLE001
        return []


def english_book_sentences(book_id: str, *, limit: int = 20) -> list[dict]:
    """Предложения из книги английского модуля (en + ru)."""
    try:
        from stamina.english import book_sentences
        from stamina.english.progress import Progress
        prog = Progress()
        sents = book_sentences.ready_sentences(prog, book_id)
        return sents[:limit]
    except Exception:  # noqa: BLE001
        return []


def english_words(*, limit: int = 50) -> list[dict]:
    """Слова из словаря пилота (для Ориона-чтеца)."""
    try:
        from stamina.english.progress import Progress
        prog = Progress()
        words = []
        for slug, w in (prog.data.get("words") or {}).items():
            words.append({
                "slug": slug,
                "word": w.get("w") or slug,
                "definition": w.get("def") or "",
                "status": w.get("status") or "new",
            })
            if len(words) >= limit:
                break
        return words
    except Exception:  # noqa: BLE001
        return []


def english_due_cards(*, limit: int = 20) -> list[dict]:
    """Карточки для проверки (задолжности)."""
    try:
        from stamina.english.progress import Progress
        prog = Progress()
        due = prog.due_cards(limit=limit)
        out = []
        for slug in due:
            w = (prog.data.get("words") or {}).get(slug) or {}
            out.append({"slug": slug, "word": w.get("w") or slug,
                        "definition": w.get("def") or ""})
        return out
    except Exception:  # noqa: BLE001
        return []


# -- доступ к радиорубке для Ориона -------------------------------------------
def radio_stations() -> list[dict]:
    """Список избранных станций радиорубки для Ориона."""
    try:
        from stamina.radio import get_engine
        eng = get_engine()
        return list(eng.data.get("favorites") or [])
    except Exception:  # noqa: BLE001
        return []


def radio_current() -> dict:
    """Текущая станция радиорубки."""
    try:
        from stamina.radio import get_engine
        eng = get_engine()
        return {
            "station": eng.station,
            "playing": eng.playing,
            "volume": eng.volume,
            "favorites": list(eng.data.get("favorites") or []),
        }
    except Exception:  # noqa: BLE001
        return {"station": None, "playing": False, "volume": 0, "favorites": []}


def radio_play(station_id: str = "") -> tuple[bool, str]:
    """Включить станцию по ID (или следующую избранную)."""
    try:
        from stamina.radio import get_engine
        eng = get_engine()
        if station_id:
            favs = eng.data.get("favorites") or []
            st = next((f for f in favs if f.get("uuid") == station_id), None)
            if st and eng.play_station(st):
                return True, st.get("name") or ""
        # Без ID — следующая избранная
        eng.next_favorite()
        return eng.playing, (eng.station or {}).get("name") or ""
    except Exception as exc:  # noqa: BLE001
        return False, str(exc)


def radio_stop() -> tuple[bool, str]:
    """Остановить радио."""
    try:
        from stamina.radio import get_engine
        get_engine().stop()
        return True, ""
    except Exception as exc:  # noqa: BLE001
        return False, str(exc)


def radio_volume(vol: int) -> tuple[bool, str]:
    """Изменить громкость радио."""
    try:
        from stamina.radio import get_engine
        eng = get_engine()
        eng.set_volume(max(0, min(100, int(vol))))
        return True, ""
    except Exception as exc:  # noqa: BLE001
        return False, str(exc)


RADIO_MARKER = "РАДИО:"
BOOK_MARKER = "КНИГА:"


def parse_radio_command(text: str) -> tuple[str, str] | None:
    """Разобрать служебную строку РАДИО: в ответе агента.

    → (команда, аргумент) или None.
    """
    for line in (text or "").splitlines():
        line = line.strip()
        if line.startswith(RADIO_MARKER):
            payload = line[len(RADIO_MARKER):].strip()
            if "=" in payload:
                cmd, arg = payload.split("=", 1)
                return cmd.strip(), arg.strip()
            return payload, ""
    return None


def parse_book_command(text: str) -> str | None:
    """Разобрать служебную строку КНИГА: в ответе агента.

    → название книги (или "read" для чтения первой) или None.
    """
    for line in (text or "").splitlines():
        line = line.strip()
        if line.startswith(BOOK_MARKER):
            payload = line[len(BOOK_MARKER):].strip()
            return payload or "read"
    return None


def execute_radio_command(cmd: str, arg: str = "") -> tuple[bool, str]:
    """Выполнить команду радио: play, stop, vol, next, prev."""
    cmd = cmd.lower()
    if cmd == "play":
        return radio_play(arg)
    if cmd == "stop":
        return radio_stop()
    if cmd in ("vol", "volume"):
        try:
            return radio_volume(int(arg))
        except ValueError:
            return False, "vol: число 0-100"
    if cmd in ("next", "next_favorite"):
        try:
            from stamina.radio import get_engine
            get_engine().next_favorite()
            return True, ""
        except Exception as exc:  # noqa: BLE001
            return False, str(exc)
    if cmd in ("prev", "prev_favorite"):
        try:
            from stamina.radio import get_engine
            get_engine().prev_favorite()
            return True, ""
        except Exception as exc:  # noqa: BLE001
            return False, str(exc)
    return False, "неизвестная команда: {0}".format(cmd)


# -- чтение книг вслух ---------------------------------------------------------
def library_books() -> list[dict]:
    """Список книг библиотеки для Ориона-чтеца."""
    try:
        from stamina import library
        store = library.Store()
        books = []
        for tid in store.ids():
            m = store.meta(tid)
            if m:
                books.append({
                    "id": tid,
                    "title": m.get("title") or "Без названия",
                    "author": m.get("author") or "",
                    "lang": m.get("lang") or "",
                    "chars": m.get("original", {}).get("chars", 0),
                })
        return books
    except Exception:  # noqa: BLE001
        return []


def book_text_for_reading(book_id: str, *, chunk_size: int = 3000) -> list[str]:
    """Текст книги, разбитый на части для чтения вслух.

    → список строк (каждая ≤ chunk_size знаков).
    """
    try:
        from stamina import library
        store = library.Store()
        text = store.reading_text(book_id)
        if not text:
            return []
        # Разбиваем на абзацы, потом на части
        paragraphs = [p.strip() for p in text.split("\n\n") if p.strip()]
        chunks = []
        current = ""
        for para in paragraphs:
            if len(current) + len(para) + 2 > chunk_size and current:
                chunks.append(current)
                current = para
            else:
                current = (current + "\n\n" + para) if current else para
        if current:
            chunks.append(current)
        return chunks
    except Exception:  # noqa: BLE001
        return []
