"""Разбор курсов из ``content/<id>.md``.

Формат рассчитан на авторов: теория — обычный текст, задания — рядом с ней.

    === Модуль
    == lesson_id | Название урока
    теория: абзацы, «- пункты», ``## подзаголовки``, блоки ```кода```
    ? вопрос с вариантами
    ( ) неверный
    (*) верный
    ! разбор ответа
    ?= вопрос с ответом строкой
    = допустимый ответ
    ! разбор
    >> Название задания | xp
    условие
    %%start / %%solution / %%check / %%hint / %%require / %%forbid / %%need / %%page / %%after

``%%page`` — готовая страница для курсов CSS и JavaScript или схема сети (``net_lab.js``), она видна в условии.
Шаги большого проекта («Мастерская», см. ``project.py``):

    +> путь | xp        файл ученик пишет сам; через «;» — несколько, «путь @ stages/1» — другой образец
    <+ путь | xp        файлы выдаются готовыми, путь может быть маской
    $> Название | xp    сделать руками: %%run — команды, %%expect / %%gone — что должно появиться или
                        исчезнуть, %%auto — проверка, которую запускает программа

``%%hint``, ``%%require``, ``%%forbid`` можно повторять. id заданий — ``урок.номер``.
"""
from __future__ import annotations

from functools import lru_cache
from pathlib import Path

DIR = Path(__file__).resolve().parent / "content"

#: Порядок карточек в лобби. lang — чем исполняется код курса.
COURSES = (
    ("sql", "sql"),
    ("mongo", "mongo"),
    ("python", "python"),
    ("golang", "go"),
    ("datascience", "python"),
    ("ml", "python"),
    ("pytorch", "python"),
    ("neural", "python"),
    ("algorithms", "python"),
    ("patterns", "python"),
    ("architecture", "python"),
    ("html", "html"),
    ("css", "css"),
    ("javascript", "js"),
    ("networks", "net"),
)
COURSE_IDS = tuple(c for c, _ in COURSES)
#: Большие проекты «Мастерской»: код живёт в папке ученика.
PROJECTS = (("player", "project"),)
LANG = dict(COURSES + PROJECTS)
#: Исполняются в браузере: в вебе — у ученика, на десктопе — Edge/Chrome без окна.
WEB = ("html", "css", "js", "net")
MULTI = ("hint", "require", "forbid")
SECTIONS = ("start", "solution", "check", "need", "page", "after", *MULTI)
STEP_SECTIONS = ("run", "expect", "gone", "auto", "own", "after")
STEPS = ("file", "take", "do")


class CourseError(ValueError):
    """Ошибка в тексте курса: файл, строка и причина."""


def _strip(lines: list[str]) -> str:
    while lines and not lines[0].strip():
        lines.pop(0)
    while lines and not lines[-1].strip():
        lines.pop()
    return "\n".join(lines)


def parse(text: str, name: str = "?") -> list[dict]:
    """Текст курса → список уроков."""
    lessons: list[dict] = []
    module = ""
    lesson: dict | None = None
    item: dict | None = None
    buf: list[str] = []          # куда идут строки «как есть»
    fence = False                # внутри ```кода``` разметка не действует
    section = ""

    def fail(no: int, why: str):
        raise CourseError(f"{name}:{no}: {why}")

    def flush() -> None:
        nonlocal buf
        body, buf = _strip(buf), []
        if lesson is None:
            return
        if item is None:
            lesson["theory"] = body
        elif item["kind"] == "code" or item["kind"] in STEPS:
            if not section:
                item["prompt"] = body
            elif section in MULTI:
                item[section].append(body)
            else:
                item[section] = body

    def new_item(kind: str, **kw) -> dict:
        it = {"id": f"{lesson['id']}.{len(lesson['items']) + 1}", "kind": kind, **kw}
        lesson["items"].append(it)
        return it

    for no, line in enumerate(text.splitlines(), 1):
        if line.startswith("```") and (item is None or not section):
            fence = not fence
            buf.append(line)
            continue
        if fence:
            buf.append(line)
            continue
        if line.startswith("=== "):
            flush()
            module, lesson, item, section = line[4:].strip(), None, None, ""
        elif line.startswith("== "):
            flush()
            lid, _, title = line[3:].partition("|")
            if not title.strip():
                fail(no, "у урока нужен вид «== id | Название»")
            lesson = {"id": lid.strip(), "title": title.strip(), "module": module,
                      "theory": "", "items": []}
            lessons.append(lesson)
            item, section = None, ""
        elif lesson is None:
            if line.strip():
                fail(no, "текст вне урока")
        elif line.startswith("?= "):
            flush()
            item, section = new_item("answer", prompt=line[3:].strip(), accept=[], explain="", xp=5), ""
        elif line.startswith("? "):
            flush()
            item, section = new_item("quiz", prompt=line[2:].strip(), options=[], right=-1,
                                     explain="", xp=5), ""
        elif line.startswith(">> "):
            flush()
            title, _, xp = line[3:].partition("|")
            item, section = new_item("code", title=title.strip(), xp=int(xp or 20), prompt="", start="",
                                     solution="", check="", need="", page="", after="",
                                     hint=[], require=[], forbid=[]), ""
        elif line.startswith(("+> ", "<+ ", "$> ")):
            flush()
            name, _, xp = line[3:].partition("|")
            kind = {"+>": "file", "<+": "take", "$>": "do"}[line[:2]]
            paths = [p.strip() for p in name.split(";")] if kind != "do" else []
            item, section = new_item(kind, title=name.strip() if kind == "do" else "", paths=paths,
                                     xp=int(xp or 10), prompt="", run="", expect="", gone="", auto="", own="",
                                     after=""), ""
        elif item is not None and (item["kind"] == "code" or item["kind"] in STEPS) and line.startswith("%%"):
            flush()
            head, _, rest = line[2:].strip().partition(" ")
            if head not in (SECTIONS if item["kind"] == "code" else STEP_SECTIONS):
                fail(no, f"неизвестный раздел %%{head}")
            section = head
            if rest:
                buf.append(rest)
        elif item is not None and item["kind"] in ("quiz", "answer"):
            if line.startswith(("( ) ", "(*) ")) and item["kind"] == "quiz":
                if line[1] == "*":
                    item["right"] = len(item["options"])
                item["options"].append(line[4:].strip())
            elif line.startswith("= ") and item["kind"] == "answer":
                item["accept"].append(line[2:].strip())
            elif line.startswith("! "):
                item["explain"] = line[2:].strip()
            elif line.strip():
                key = "explain" if item["explain"] else "prompt"
                item[key] += "\n" + line.rstrip()
        else:
            buf.append(line.rstrip())
    flush()
    for it in (it for les in lessons for it in les["items"] if it.get("page")):
        it["prompt"] += f"\n\n{'Страница' if '<' in it['page'] else 'Сеть'}:\n```\n{it['page']}\n```"
    _validate(lessons, name)
    return lessons


def _validate(lessons: list[dict], name: str) -> None:
    seen: set[str] = set()
    for les in lessons:
        if les["id"] in seen:
            raise CourseError(f"{name}: повторяется урок {les['id']}")
        seen.add(les["id"])
        if not les["theory"] or not les["items"]:
            raise CourseError(f"{name}.{les['id']}: нужны теория и задания")
        for it in les["items"]:
            if it["kind"] == "quiz" and (it["right"] < 0 or len(it["options"]) < 2):
                raise CourseError(f"{name}.{it['id']}: нет верного варианта")
            if it["kind"] == "answer" and not it["accept"]:
                raise CourseError(f"{name}.{it['id']}: нет ответа")
            if it["kind"] in STEPS:
                if not it["prompt"]:
                    raise CourseError(f"{name}.{it['id']}: нужно условие")
                continue
            if it["kind"] != "code" and not it["explain"]:
                raise CourseError(f"{name}.{it['id']}: нет разбора")
            if it["kind"] == "code" and not (it["solution"] and it["prompt"] and it["hint"]):
                raise CourseError(f"{name}.{it['id']}: нужны условие, решение и подсказка")


@lru_cache(maxsize=None)
def lessons(course: str) -> tuple[dict, ...]:
    if course not in LANG:
        raise KeyError(course)
    text = (DIR / f"{course}.md").read_text(encoding="utf-8")
    if LANG[course] == "project":
        from . import project
        text = project.expand(course, text)
    return tuple(parse(text, course))


def find_item(course: str, item_id: str) -> tuple[dict, dict]:
    """(урок, задание) по id задания."""
    for les in lessons(course):
        for it in les["items"]:
            if it["id"] == item_id:
                return les, it
    raise KeyError(item_id)


def item_count(course: str) -> int:
    return sum(len(les["items"]) for les in lessons(course))
