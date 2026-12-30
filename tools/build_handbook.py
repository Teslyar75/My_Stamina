"""Справочник по курсам для телефона: теория курсов и статьи ``handbook/*.md`` → один файл данных.

На телефоне только теория: заданий, вопросов и упоминаний учебных стендов здесь нет.

    python tools/build_handbook.py D:/My_Lab_Star_GO/courses/src/data/handbook.json
    python tools/build_handbook.py <файл> --check      # только сверить (код 1 — устарел)
"""
from __future__ import annotations

import hashlib
import json
import re
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT))

from stamina import nav  # noqa: E402
from stamina.lounge.courses import loader  # noqa: E402

HANDBOOK = ROOT / "stamina" / "lounge" / "courses" / "handbook"
LANGS = ("uk", "en", "de", "es", "fr", "it")
EXAMS = ("exam", "final")
#: Разделы и абзацы про упражнения: на телефоне их выполнять негде.
PRACTICE_HEADS = ("## Учебная база", "## Учебная сеть")
PRACTICE = re.compile(r"^(Это настоящий SQLite|Каждый запуск получает|Здесь работает учебный|Задания с кодом требуют"
                      r"|В этом курсе вместо сети|В этом курсе всё строится|В учебной сети порты названы)")
SWAPS = ((" В учебном движке горутины переключаются только на каналах, `sync` и `time.Sleep`, поэтому гонку здесь не "
          "увидеть — привыкай защищать общие данные сразу.", " Привыкай защищать общие данные сразу."),
         (" В тренажёре график появится под кодом сам, `plt.show()` не нужен.", " Показать окно с графиком — `plt.show()`."),
         (" — здесь она под редактором", ""), ("В этом курсе код на Python. Интерфейс здесь", "Примеры — на Python. Интерфейс здесь"),
         (" В учебной сети её запускают **до** нужной команды: дальше под каждым действием видны пакеты, прошедшие через узел.",
          " Запусти её в соседнем окне **до** нужной команды и смотри, какие пакеты проходят через узел."))


def theory(text: str) -> str:
    """Теория урока без строк про упражнения."""
    for old, new in SWAPS:
        text = text.replace(old, new)
    out, skip, fence = [], False, False
    for part in re.split(r"(\n\s*\n)", text):
        if not fence and part.startswith("## "):
            skip = part.startswith(PRACTICE_HEADS)
        drop = skip or (not fence and PRACTICE.match(part))
        fence ^= part.count("```") % 2 == 1
        if part.strip() and not drop:
            out.append(part.strip("\n"))
    return "\n\n".join(out)


def articles(course: str) -> tuple[list[dict], list[list[str]]]:
    """Статьи справочника и словарик курса."""
    rows, terms = [], []
    for chunk in re.split(r"^== ", (HANDBOOK / f"{course}.md").read_text(encoding="utf-8"), flags=re.M)[1:]:
        head, _, body = chunk.partition("\n")
        aid, _, title = (s.strip() for s in head.partition("|"))
        if aid == "terms":
            for line in body.strip().splitlines():
                m = re.fullmatch(r"- \*\*(.+?)\*\* — (.+)", line)
                if not m:
                    raise ValueError(f"{course}.terms: нужно «- **термин** — смысл»: {line}")
                terms.append([m[1], m[2]])
        else:
            rows.append({"id": f"+{aid}", "title": title, "text": body.strip()})
    return rows, terms


def titles(course: str) -> dict[str, str]:
    ru = nav.LOUNGE_TITLES[f"course_{course}"]
    return {"ru": ru, **{lang: _dict(lang).get(ru, ru) for lang in LANGS}}


def _dict(lang: str, _cache: dict = {}) -> dict:  # noqa: B006
    if lang not in _cache:
        _cache[lang] = json.loads((ROOT / "stamina" / "i18n" / f"{lang}.json").read_text(encoding="utf-8"))
    return _cache[lang]


def build() -> dict:
    groups = []
    for title, ids in nav.COURSE_GROUPS:
        courses = []
        for cid in (i.removeprefix("course_") for i in ids):
            extra, terms = articles(cid)
            courses.append({
                "id": cid, "title": titles(cid), "terms": terms, "extra": extra,
                "lessons": [{"id": les["id"], "module": re.sub(r"^Модуль \d+\. ", "", les["module"]), "title": les["title"],
                             "text": theory(les["theory"])} for les in loader.lessons(cid) if les["id"] not in EXAMS]})
        groups.append({"title": {"ru": title, **{lang: _dict(lang).get(title, title) for lang in LANGS}}, "courses": courses})
    text = json.dumps(groups, ensure_ascii=False, sort_keys=True)
    return {"version": hashlib.sha256(text.encode()).hexdigest()[:16], "groups": groups}


def main() -> int:
    args = [a for a in sys.argv[1:] if not a.startswith("--")]
    if not args:
        print(__doc__)
        return 2
    path = Path(args[0])
    text = json.dumps(build(), ensure_ascii=False, separators=(",", ":")) + "\n"
    same = path.exists() and path.read_text(encoding="utf-8") == text
    if "--check" not in sys.argv and not same:
        path.parent.mkdir(parents=True, exist_ok=True)
        path.write_text(text, encoding="utf-8", newline="\n")
    print("совпадает" if same else "устарел" if "--check" in sys.argv else f"записан: {len(text) // 1024} КБ знаков")
    return 1 if "--check" in sys.argv and not same else 0


if __name__ == "__main__":
    raise SystemExit(main())
