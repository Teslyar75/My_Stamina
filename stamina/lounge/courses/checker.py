"""Проверка ответов: тест, короткий ответ и код на любом языке курсов."""
from __future__ import annotations

import re
from pathlib import Path

from . import loader

_COMMENTS = {"python": r"#[^\n]*", "sql": r"--[^\n]*", "html": r"<!--.*?-->", "css": r"/\*.*?\*/",
             "net": r"#[^\n]*", "js": r"/\*.*?\*/|(?<![:\"'`])//[^\n]*"}
EMPTY = {"output": "", "error": "", "ok": False, "message": "", "image": ""}


def norm_answer(text: str) -> str:
    """Короткий ответ: пробелы и вид кавычек значения не имеют."""
    text = text.strip().rstrip(";").replace("'", '"').replace("“", '"').replace("”", '"')
    return re.sub(r"\s+", "", text).lower()


def check_answer(item: dict, value) -> bool:
    if item["kind"] == "quiz":
        return value == item["right"]
    return norm_answer(str(value)) in {norm_answer(a) for a in item["accept"]}


def _bare(code: str, lang: str) -> str:
    """Код без комментариев и строк: требования ищем в самом решении."""
    return re.sub(_COMMENTS.get(lang, r"//[^\n]*"), "", code, flags=re.S)


def rules(item: dict, code: str, lang: str) -> str:
    """``%%require``/``%%forbid``: «шаблон :: пояснение». Возвращает замечание или ''."""
    bare = _bare(code, lang)
    flags = re.S | (re.I if lang == "sql" else 0)
    for kind in ("require", "forbid"):
        for rule in item[kind]:
            rx, _, why = rule.partition(" :: ")
            if bool(re.search(rx.strip(), bare, flags)) != (kind == "require"):
                return why.strip() or ("В решении нужно: " if kind == "require" else "Здесь нельзя: ") + rx
    return ""


def python_job(item: dict | None, code: str) -> dict:
    """Задание для py_harness (десктоп — процесс, веб — Pyodide)."""
    if item is None:
        return {"code": code, "mode": "run"}
    return {"code": code, "mode": "check", "check": item["check"], "solution": item["solution"]}


def web_harness() -> str:
    """Обвязка браузера: HTML, CSS, JavaScript и учебная сеть."""
    here = Path(__file__).parent
    return "\n".join((here / name).read_text(encoding="utf-8") for name in ("web_harness.js", "net_lab.js"))


def web_job(lang: str, item: dict | None, code: str) -> dict:
    """Задание для web_harness.js (десктоп — браузер без окна, веб — рамка на странице)."""
    page = {"lang": lang, "code": code, "page": item["page"] if item else ""}
    if item is None:
        return {**page, "mode": "run"}
    return {**page, "mode": "check", "check": item["check"], "solution": item["solution"]}


def run_code(course: str, code: str, item: dict | None = None, *, python=None, web=None, page: str = "") -> dict:
    """Выполнить код курса. ``item`` — проверить как решение, без него — просто запустить.

    ``python(job)`` и ``web(job)`` исполняют Python и HTML/CSS/JS; на сервере веба их нет —
    там этот код выполняется в браузере ученика. ``page`` — страница задания для простого запуска.
    """
    lang = loader.LANG[course]
    if not code.strip():
        return {**EMPTY, "message": "Напиши код в редакторе."}
    if len(code) > 20000:
        return {**EMPTY, "error": "Слишком длинный код (до 20 000 символов)."}
    if lang == "sql":
        from . import sql_run
        res = sql_run.run(code, item)
    elif lang == "mongo":
        from . import mongo_sim
        res = mongo_sim.run(code, item)
    elif lang == "go":
        from . import go_run
        res = go_run.run(code, item)
    elif lang in loader.WEB:
        if web is None:
            raise RuntimeError("Код страниц выполняет клиент")
        job = web_job(lang, item, code)
        res = web({**job, "page": job["page"] or page})
    else:
        if python is None:
            raise RuntimeError("Python-задания выполняет клиент")
        res = python(python_job(item, code))
    if item is not None and res["ok"]:
        why = rules(item, code, lang)
        if why:
            res = {**res, "ok": False, "message": why}
    return res
