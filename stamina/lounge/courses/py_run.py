"""Запуск Python-заданий на десктопе: отдельный процесс, лимит времени, свои библиотеки.

Код ученика — его собственный код на его машине, поэтому песочница не нужна;
отдельный процесс защищает приложение от бесконечного цикла и ``sys.exit``.
Веб эту часть не использует: там ``py_harness`` исполняет Pyodide в браузере.
"""
from __future__ import annotations

import importlib.util
import json
import os
import shutil
import subprocess
import sys
import tempfile
from pathlib import Path

HARNESS = Path(__file__).with_name("py_harness.py")
TIMEOUT = 20
#: Что ставить, если в окружении нет библиотеки (имя импорта → пакет pip).
PACKAGES = {"numpy": "numpy", "pandas": "pandas", "matplotlib": "matplotlib", "torch": "torch"}
_NO_WINDOW = getattr(subprocess, "CREATE_NO_WINDOW", 0)


def interpreter() -> str:
    """python.exe рядом с приложением (pythonw теряет вывод) или из PATH."""
    exe = Path(sys.executable or "")
    if exe.name.lower() == "pythonw.exe" and exe.with_name("python.exe").exists():
        return str(exe.with_name("python.exe"))
    if exe.name.lower().startswith("python"):
        return str(exe)
    return shutil.which("python") or shutil.which("python3") or str(exe)


def missing(need: str, libs: str = "") -> list[str]:
    """Каких библиотек из ``%%need`` не хватает."""
    out = []
    for name in need.replace(",", " ").split():
        if libs and (Path(libs) / name).is_dir():
            continue
        if importlib.util.find_spec(name) is None:
            out.append(name)
    return out


def install_command(names: list[str], libs: str) -> list[str]:
    """Команда pip: ставит в отдельную папку тренажёра, не трогая окружение приложения."""
    return [interpreter(), "-m", "pip", "install", "--disable-pip-version-check", "--no-input",
            "--upgrade", "--target", libs, *[PACKAGES[n] for n in names if n in PACKAGES]]


def run_job(job: dict, libs: str = "", timeout: float = TIMEOUT) -> dict:
    bad = {"output": "", "error": "", "ok": False, "message": "", "image": ""}
    if libs and Path(libs).is_dir():
        job = {**job, "libs": libs}
    env = {**os.environ, "PYTHONIOENCODING": "utf-8", "PYTHONUTF8": "1", "MPLBACKEND": "Agg"}
    with tempfile.TemporaryDirectory(prefix="stamina_course_", ignore_cleanup_errors=True) as tmp:
        try:
            p = subprocess.run([interpreter(), "-X", "utf8", str(HARNESS)], input=json.dumps(job), text=True,
                               encoding="utf-8", errors="replace", capture_output=True, timeout=timeout,
                               cwd=tmp, env=env, creationflags=_NO_WINDOW)
        except subprocess.TimeoutExpired:
            return {**bad, "error": f"Программа не закончилась за {timeout:.0f} с — возможно, бесконечный цикл."}
        except OSError as exc:
            return {**bad, "error": f"Не удалось запустить Python: {exc}"}
    _, mark, tail = p.stdout.rpartition("@@RESULT@@")
    if not mark:
        return {**bad, "error": (p.stderr or p.stdout or "Процесс завершился без результата").strip()[-1500:]}
    return json.loads(tail)
