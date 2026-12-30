"""Большой проект «Мастерской»: образцы файлов, выдача готового, проверка папки ученика. Без Tk.

Всё лежит в ``projects/<id>``: ``files`` — готовое приложение, ``stages/<n>`` — временные экраны, которые
ученик пишет по пути и потом заменяет, ``extra`` — то, чего в исходном приложении нет. Уроки
(``content/<id>.md``) код не повторяют, а вырезают из этих файлов: ``{{путь}}`` или ``{{путь:10-40}}``.
"""
from __future__ import annotations

import os
import re
import shutil
import subprocess
from pathlib import Path

DIR = Path(__file__).resolve().parent / "projects"
BINARY = (".png", ".jpg", ".webp")
TIMEOUT = 600
_SLICE = re.compile(r"^\{\{(?P<path>[^}:]+?)(?::(?P<a>\d+)-(?P<b>\d+))?\}\}$", re.M)


def root(course: str) -> Path:
    return DIR / course


def split_ref(ref: str) -> tuple[str, str]:
    """«app/index.tsx @ stages/2» → (путь в проекте, папка с образцом)."""
    path, _, base = ref.partition("@")
    return path.strip(), base.strip() or "files"


def sources(course: str, ref: str) -> list[tuple[str, Path]]:
    """(путь в проекте, образец) — один файл или все, что подошли под маску с «*»."""
    path, base = split_ref(ref)
    folder = root(course) / base
    if "*" in path:
        found = [p for p in sorted(folder.glob(path)) if p.is_file()]
        return [(p.relative_to(folder).as_posix(), p) for p in found]
    return [(path, folder / path)]


def expand(course: str, text: str) -> str:
    """Подставить куски кода вместо {{…}}."""
    def put(m: re.Match) -> str:
        path, src = sources(course, m["path"])[0]
        lines = src.read_text(encoding="utf-8").splitlines()
        note = path
        if m["a"]:
            a, b = int(m["a"]), int(m["b"])
            if not 1 <= a <= b <= len(lines):
                raise ValueError(f"{course}: нет строк {a}–{b} в {path}")
            lines, note = lines[a - 1:b], f"{path}, строки {a}–{b}"
        return "```\n// " + note + "\n" + "\n".join(lines) + "\n```"
    return _SLICE.sub(put, text)


def _norm(text: str) -> list[str]:
    """Строки без отступов, пустых строк и комментариев: важен код, а не оформление."""
    out = []
    for line in text.replace("\r\n", "\n").split("\n"):
        line = " ".join(line.split())
        if line and not line.startswith(("//", "/*", "*", "#")):
            out.append(line)
    return out


def compare(mine: str, sample: str) -> tuple[bool, str]:
    """Совпадает ли по сути; если нет — первое отличие словами."""
    a, b = _norm(mine), _norm(sample)
    if a == b:
        return True, ""
    if "".join(a).replace(" ", "") == "".join(b).replace(" ", ""):
        return True, ""
    n = next((i for i, (x, y) in enumerate(zip(a, b)) if x != y), min(len(a), len(b)))
    if n >= len(a):
        return False, f"Не хватает продолжения. Дальше в образце: {b[n]}"
    if n >= len(b):
        return False, f"Лишнее в конце файла: {a[n]}"
    return False, f"Первое отличие.\nУ вас:      {a[n]}\nВ образце:  {b[n]}"


def valid_folder(folder: str) -> bool:
    return bool(folder) and Path(folder).is_dir()


def check(course: str, item: dict, folder: str) -> tuple[bool, str]:
    """Сделан ли шаг в папке ученика: (да, пояснение)."""
    if not valid_folder(folder):
        return False, "Сначала выберите папку проекта — кнопка сверху."
    base = Path(folder)
    for ref in item.get("paths", ()):
        for path, src in sources(course, ref):
            mine = base / path
            if not mine.is_file():
                return False, f"Нет файла {path}"
            if src.suffix in BINARY:
                continue
            same, why = compare(mine.read_text(encoding="utf-8", errors="replace"), src.read_text(encoding="utf-8"))
            if not same and not item.get("own"):
                return False, f"{path}\n{why}"
    for name in item.get("expect", "").split():
        if not any(base.glob(name)):
            return False, f"В проекте пока нет: {name}"
    for name in item.get("gone", "").split():
        if (base / name).exists():
            return False, f"Ещё не удалено: {name}"
    if item.get("auto"):
        return run(item["auto"], folder)
    return True, ""


def deliver(course: str, item: dict, folder: str) -> list[str]:
    """Положить готовые файлы шага в проект. Своё отличающееся не теряется: уходит в «имя.мой»."""
    if not valid_folder(folder):
        raise FileNotFoundError("Сначала выберите папку проекта — кнопка сверху.")
    base = Path(folder).resolve()
    done = []
    for ref in item["paths"]:
        for path, src in sources(course, ref):
            out = base / path
            if out.is_file():
                if out.read_bytes() == src.read_bytes():
                    continue
                if src.suffix not in BINARY and not compare(out.read_text(encoding="utf-8", errors="replace"),
                                                            src.read_text(encoding="utf-8"))[0]:
                    shutil.copy2(out, out.with_name(out.name + ".мой"))
            out.parent.mkdir(parents=True, exist_ok=True)
            shutil.copyfile(src, out)
            done.append(path)
    return done


def run(command: str, folder: str, timeout: float = TIMEOUT) -> tuple[bool, str]:
    """Выполнить проверку в папке проекта. Команды берутся только из текста курса."""
    words = command.split()
    exe = shutil.which(words[0])
    if not exe:
        return False, f"Не найдена программа {words[0]}. Установите Node.js — это первый урок."
    try:
        p = subprocess.run([exe, *words[1:]], cwd=folder, capture_output=True, text=True, encoding="utf-8",
                           errors="replace", timeout=timeout, env={**os.environ, "CI": "1", "NO_COLOR": "1"},
                           stdin=subprocess.DEVNULL, creationflags=getattr(subprocess, "CREATE_NO_WINDOW", 0))
    except subprocess.TimeoutExpired:
        return False, f"«{command}» не закончила работу за {int(timeout // 60)} мин."
    out = (p.stdout + "\n" + p.stderr).strip()
    return p.returncode == 0, out[-4000:]
