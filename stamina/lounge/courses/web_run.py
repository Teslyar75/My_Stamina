"""Запуск HTML, CSS и JavaScript на десктопе: Edge или Chrome без окна.

Страница собирается из ``web_harness.js`` и задания, браузер один раз её выполняет и
печатает готовый документ; заодно делает снимок для просмотра. Сеть браузеру закрыта.
Веб эту часть не использует: там та же обвязка работает в рамке на странице курса.
"""
from __future__ import annotations

import atexit
import base64
import json
import os
import re
import shutil
import subprocess
import tempfile
import threading
import urllib.parse
from pathlib import Path

HARNESS = Path(__file__).with_name("web_harness.js")
TIMEOUT = 20
SIZE = (640, 380)
_NO_WINDOW = getattr(subprocess, "CREATE_NO_WINDOW", 0)
_NAMES = ("msedge", "google-chrome", "google-chrome-stable", "chromium", "chromium-browser", "chrome", "microsoft-edge")
_PLACES = ("Microsoft/Edge/Application/msedge.exe", "Google/Chrome/Application/chrome.exe",
           "Chromium/Application/chrome.exe")
_MAC = ("/Applications/Google Chrome.app/Contents/MacOS/Google Chrome",
        "/Applications/Microsoft Edge.app/Contents/MacOS/Microsoft Edge")
_lock = threading.Lock()                 # один профиль — один запуск
_profile = ""


def browser() -> str:
    """Путь к Edge/Chrome или ''."""
    roots = [os.environ.get(k, "") for k in ("ProgramFiles(x86)", "ProgramFiles", "LOCALAPPDATA")]
    for path in [*(Path(r) / p for r in roots if r for p in _PLACES), *map(Path, _MAC)]:
        if path.is_file():
            return str(path)
    return next(filter(None, map(shutil.which, _NAMES)), "")


def page(jobs: list[dict]) -> str:
    """Документ с обвязкой и заданиями. ``</`` экранируется, чтобы код ученика не закрыл script."""
    data = json.dumps(jobs, ensure_ascii=True).replace("</", "<\\/")
    harness = HARNESS.read_text(encoding="utf-8").replace("</", "<\\/")
    return (f'<!doctype html><html lang="ru"><head><meta charset="utf-8"><title>Курс</title><script>{harness}</script></head>'
            f"<body></body><script>(async () => {{ const r = []; for (const j of {data}) r.push(await runWebJob(j)); return r; }})()"
            ".then((r) => { const s = document.createElement('script');"
            "s.type = 'text/plain'; s.id = 'course-result'; s.textContent = encodeURIComponent(JSON.stringify(r));"
            "document.head.append(s); });</script></html>")


def _profile_dir() -> str:
    global _profile
    if not _profile:
        _profile = tempfile.mkdtemp(prefix="stamina_course_browser_")
        atexit.register(shutil.rmtree, _profile, ignore_errors=True)
    return _profile


def _kill(p: subprocess.Popen) -> None:
    if os.name == "nt":
        subprocess.run(["taskkill", "/PID", str(p.pid), "/T", "/F"], capture_output=True, creationflags=_NO_WINDOW)
    p.kill()


def run_job(job: dict, timeout: float = TIMEOUT) -> dict:
    return run_jobs([job], timeout)[0]


def run_jobs(jobs: list[dict], timeout: float = TIMEOUT) -> list[dict]:
    """Несколько заданий за один запуск браузера; снимок — после последнего."""
    bad = {"output": "", "error": "", "ok": False, "message": "", "image": ""}
    exe = browser()
    if not exe:
        return len(jobs) * [{**bad, "error": "Для этого курса нужен Microsoft Edge, Google Chrome или Chromium."}]
    with _lock, tempfile.TemporaryDirectory(prefix="stamina_course_", ignore_cleanup_errors=True) as tmp:
        src, shot = Path(tmp) / "page.html", Path(tmp) / "shot.png"
        src.write_text(page(jobs), encoding="utf-8")
        args = [exe, "--headless=new", "--disable-gpu", "--no-first-run", "--no-default-browser-check", "--mute-audio",
                "--disable-extensions", "--disable-background-networking", "--disable-sync", "--hide-scrollbars",
                "--host-resolver-rules=MAP * ~NOTFOUND", f"--user-data-dir={_profile_dir()}",
                f"--window-size={SIZE[0]},{SIZE[1]}", f"--virtual-time-budget={9000 * len(jobs)}", f"--screenshot={shot}",
                "--dump-dom", src.as_uri()]
        try:
            p = subprocess.Popen(args, stdout=subprocess.PIPE, stderr=subprocess.DEVNULL, stdin=subprocess.DEVNULL,
                                 cwd=tmp, creationflags=_NO_WINDOW)
        except OSError as exc:
            return len(jobs) * [{**bad, "error": f"Не удалось запустить браузер: {exc}"}]
        try:
            out = p.communicate(timeout=timeout)[0].decode("utf-8", "replace")
        except subprocess.TimeoutExpired:
            _kill(p)
            p.communicate()
            return len(jobs) * [{**bad, "error": f"Программа не закончилась за {timeout:.0f} с — возможно, бесконечный цикл."}]
        m = re.search(r'id="course-result">([^<]*)<', out)
        if not m:
            return len(jobs) * [{**bad, "error": "Браузер не вернул результат: код ушёл со страницы или не завершился."}]
        out = [{**bad, **r} for r in json.loads(urllib.parse.unquote(m[1]))]
        if (jobs[-1]["lang"] != "js" or jobs[-1].get("page")) and shot.exists():
            out[-1]["image"] = base64.b64encode(shot.read_bytes()).decode("ascii")
        return out
