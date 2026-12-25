"""Служба обмена с общим сервером: вход без повторного PIN или в аккаунт (account.py), сеть, копии, запись.

Потоки: сеть — в фоне, всё, что трогает прогресс и Tk, — в потоке Tk (таймер
`after`). Перед каждой записью прогресса файлы пилота копируются в
`pilots/<id>/backups/web-sync/<метка>/`; не получилось скопировать — не пишем.
"""
from __future__ import annotations

import copy
import hashlib
import json
import queue
import secrets
import shutil
import threading
import time
import urllib.error
import urllib.request
from pathlib import Path

from stamina import i18n, pilots, storage
from stamina.languages import path_data
from stamina.mobile_module import sync

SERVER = "http://127.0.0.1:8000"
TICKET_FILE = "web_ticket.json"      # читает backend/app/api_integration.py веб-версии
BASE_FILE = "web_sync.json"          # снимок прошлого обмена
KEEP_BACKUPS = 10
TICKET_TTL = 60
_ticket_lock = threading.Lock()        # билет просят и поток сети, и окно модуля


class SyncError(Exception):
    def __init__(self, status: int, text: str = "", code: str = "", info: dict | None = None) -> None:
        super().__init__(f"HTTP {status} {code} {text}".strip())
        self.status, self.code = status, code       # code — причина словами сервера: bad_credentials, bad_code…
        self.info = info or {}                      # подробности: предел, срок


# ----------------------------------------------------------------------- билет
def issue_ticket(pilot_dir: Path) -> str:
    """Одноразовый пропуск: сам секрет остаётся в памяти, на диск — только его хеш."""
    ticket = secrets.token_urlsafe(32)
    path = pilot_dir / TICKET_FILE
    now = time.time()
    with _ticket_lock:
        rows = [r for r in (storage._read_json(path) or {}).get("tickets") or []
                if isinstance(r, dict) and now - float(r.get("created") or 0) < TICKET_TTL]
        rows.append({"sha256": hashlib.sha256(ticket.encode()).hexdigest(), "created": now})
        storage.write_json(path, {"tickets": rows})
    return ticket


# ------------------------------------------------------------------------ сеть
class _SameHost(urllib.request.HTTPRedirectHandler):
    """Переадресация на другой адрес унесла бы туда пароль или токен: не идём."""

    def redirect_request(self, req, fp, code, msg, headers, newurl):
        return None


def _request(method: str, path: str, body: dict | bytes | None = None, token: str | None = None,
             timeout: float = 60, base: str = "", raw: bool = False) -> dict | bytes:
    """`body` из байтов уходит как файл; `raw` — вернуть тело ответа как есть."""
    headers = {"User-Agent": "StarTyping-MobileModule", "X-UI-Lang": i18n.language()}
    data = None
    if isinstance(body, bytes):
        headers["Content-Type"] = "application/octet-stream"
        data = body
    elif body is not None:
        headers["Content-Type"] = "application/json"
        data = json.dumps(body, ensure_ascii=False).encode()
    if token:
        headers["Authorization"] = f"Bearer {token}"
    base = base or SERVER
    req = urllib.request.Request(base + path, data=data, headers=headers, method=method)
    # Локальный адрес: системный прокси здесь только мешает. Для сервера в сети он может быть нужен.
    opener = urllib.request.build_opener(_SameHost, *([urllib.request.ProxyHandler({})]
                                                      if base.startswith("http://") else []))
    try:
        with opener.open(req, timeout=timeout) as resp:
            got = resp.read()
            return got if raw else json.loads(got.decode("utf-8"))
    except urllib.error.HTTPError as exc:
        try:
            detail = json.loads(exc.read(4000).decode("utf-8")).get("detail")
        except (ValueError, OSError, AttributeError):
            detail = None
        info = detail if isinstance(detail, dict) else {}
        raise SyncError(exc.code, code=str(info.get("code") or ""), info=info) from exc
    except (OSError, ValueError) as exc:
        raise SyncError(0, str(exc)) from exc


# ----------------------------------------------------------------------- копии
def backup_pilot(pilot_dir: Path, keep: int = KEEP_BACKUPS) -> Path:
    """Копия файлов прогресса. Ошибка копирования пробрасывается: без копии писать нельзя."""
    root = pilot_dir / "backups" / "web-sync"
    stamp = time.strftime("%Y-%m-%d-%H%M%S")
    dest = root / stamp
    n = 1
    while dest.exists():
        n += 1
        dest = root / f"{stamp}-{n:02d}"
    dest.mkdir(parents=True)
    names = ["english.json", "stats.json", path_data.FILE, BASE_FILE] + [f"lang_{c}.json" for c in sync.LANGS]
    for name in names:
        src = pilot_dir / name
        if src.is_file():
            shutil.copy2(src, dest / name)
    for old in sorted(p for p in root.iterdir() if p.is_dir())[:-keep]:
        shutil.rmtree(old, ignore_errors=True)
    return dest


# ---------------------------------------------------------- прогресс на десктопе
def _live(app, lang: str):
    """Экран английского или языка, который уже держит прогресс в памяти."""
    screens = getattr(app, "screens", None) or {}
    if lang == "en":
        scr = screens.get("english")
    else:
        scr = getattr(screens.get("languages"), "lang_screen", None)
    prog = getattr(scr, "progress", None)
    if prog is not None and getattr(prog, "lang_code", "en") == lang:
        return scr, prog
    return None, None


def _load(app, pilot_dir: Path, lang: str):
    """(экран | None, прогресс | None). None — на десктопе этого языка ещё нет."""
    scr, prog = _live(app, lang)
    if prog is not None:
        return scr, prog
    if lang == "en":
        from stamina.english.progress import Progress
        return None, Progress(path=pilot_dir / "english.json")
    try:
        from stamina.english import langpack
        prog = langpack.get(lang).make_progress(None)
    except KeyError:
        return None, None
    return None, prog


def _refresh_screen(scr) -> None:
    """Показать новые данные, не прерывая занятие."""
    for page in list((getattr(scr, "pages", None) or {}).values()):
        for attr, load in (("_known_ids", "_load_known"), ("_reps", "_load_reps")):
            if hasattr(page, attr) and hasattr(page, load):
                setattr(page, attr, getattr(page, load)())
    try:
        if getattr(scr, "_built", True) and scr.winfo_ismapped() and scr.alt_working() is None:
            scr.refresh()
    except Exception:  # noqa: BLE001 — данные уже сохранены, экран обновится при открытии
        pass


def run(app, work, done) -> None:
    """`work()` в фоне, затем `done(результат, ошибка)` в потоке Tk."""
    box: list = []

    def job() -> None:
        try:
            box.append((work(), None))
        except Exception as exc:  # noqa: BLE001 — ошибку показывает тот, кто просил
            box.append((None, exc))

    def look() -> None:
        if box:
            done(*box[0])
        else:
            app.after(120, look)

    threading.Thread(target=job, name="web-call", daemon=True).start()
    app.after(120, look)


class SyncService:
    """Один на программу. `request()` можно звать сколько угодно: обмены не накладываются."""

    def __init__(self, app, on_state=None) -> None:
        self.app = app
        self.on_state = on_state or (lambda _state: None)   # "run" | "ok" | "off"
        self._token: str | None = None
        self._token_for: tuple | None = None         # (пилот, сервер)
        self._busy = False
        self._again = False
        self._results: queue.SimpleQueue = queue.SimpleQueue()
        self._poll_job = None
        self._delay_job = None

    # -- пилот
    @staticmethod
    def pilot() -> tuple[dict, Path] | None:
        p = pilots.active()
        return (p, Path(pilots.active_dir())) if p else None

    @classmethod
    def server(cls) -> str:
        """Адрес, с которым обменивается этот пилот."""
        from stamina.mobile_module import account
        cur = cls.pilot()
        acc = account.load(cur[1]) if cur else None
        return acc["url"] if acc else SERVER

    def module_ticket(self, send) -> None:
        """Сообщение для модуля: войти тем же пилотом. Пропуск удалённого сервера ждём в фоне."""
        from stamina.mobile_module import account
        cur = self.pilot()
        if cur is None:
            return
        pilot, folder = cur
        if account.load(folder) is None:
            send({"type": "ticket", "callsign": pilot["callsign"], "ticket": issue_ticket(folder)})
            return
        run(self.app, lambda: self.call(pilot, folder, "POST", {}, "/api/v1/auth/ticket"),
            lambda res, exc: exc is None and send({"type": "ticket", **res}))

    # -- запуск
    def request(self, delay_ms: int = 0) -> None:
        if self._delay_job is not None:
            self.app.after_cancel(self._delay_job)
            self._delay_job = None
        if delay_ms:
            self._delay_job = self.app.after(delay_ms, self._start)
        else:
            self._start()

    def _start(self) -> None:
        self._delay_job = None
        cur = self.pilot()
        if cur is None:
            return
        if self._busy:
            self._again = True
            return
        self._busy = True
        self.on_state("run")
        pilot, folder = cur
        self._thread(lambda: self._pull(pilot, folder), lambda server: self._merge(pilot, folder, server))

    def _thread(self, work, done) -> None:
        def run():
            try:
                self._results.put((done, work(), None))
            except Exception as exc:  # noqa: BLE001 — ошибку показываем в потоке Tk
                self._results.put((done, None, exc))

        threading.Thread(target=run, name="web-sync", daemon=True).start()
        self._poll()

    def _poll(self) -> None:
        if self._poll_job is not None:
            return
        self._poll_job = self.app.after(120, self._drain)

    def _drain(self) -> None:
        self._poll_job = None
        try:
            done, value, exc = self._results.get_nowait()
        except queue.Empty:
            if self._busy:
                self._poll()
            return
        if exc is None:
            try:
                done(value)
                return
            except Exception as err:  # noqa: BLE001
                exc = err
        self._finish(exc)

    def _finish(self, exc: Exception | None = None) -> None:
        self._busy = False
        if exc is not None and not (isinstance(exc, SyncError) and exc.status in (0, 401, 404, 503)):
            pilots.log_error(f"web-sync: {type(exc).__name__}: {exc}", "web_sync_error.log")
        self.on_state("off" if exc else "ok")
        if self._again and exc is None:
            self._again = False
            self.request(1500)
        self._again = False

    # -- сеть (фоновый поток)
    def _login(self, pilot: dict, folder: Path) -> str:
        from stamina.mobile_module import account
        acc = account.load(folder)
        if acc is not None:
            token = account.token(folder)
            if not token:
                raise SyncError(401, code="sign_in")     # нужен пароль: спросит окно «Аккаунт»
            return token
        key = (pilot["id"], SERVER)
        if self._token and self._token_for == key:
            return self._token
        res = _request("POST", "/api/integration/desktop-ticket",
                       {"callsign": pilot["callsign"], "ticket": issue_ticket(folder)})
        self._token, self._token_for = res["token"], key
        return self._token

    def call(self, pilot: dict, folder: Path, method: str, body: dict | bytes | None = None,
             path: str = "/api/integration/sync", **more) -> dict:
        from stamina.mobile_module import account
        acc = account.load(folder)
        if acc is not None:
            return _request(method, path, body, self._login(pilot, folder), base=acc["url"], **more)
        try:
            return _request(method, path, body, self._login(pilot, folder), **more)
        except SyncError as exc:
            if exc.status != 401 or not self._token:
                raise
            self._token = None               # билет сервера истёк (72 часа) — входим заново
            return _request(method, path, body, self._login(pilot, folder), **more)

    def _pull(self, pilot: dict, folder: Path) -> dict:
        from stamina.mobile_module import account
        acc = account.load(folder)
        want = acc["callsign"] if acc else pilot["callsign"]     # на сервере пилота могут звать иначе
        doc = self.call(pilot, folder, "GET")
        if doc.get("v") != 1 or str(doc.get("callsign") or "").casefold() != want.casefold():
            raise SyncError(409, "callsign")
        return doc

    # -- слияние (поток Tk)
    def _merge(self, pilot: dict, folder: Path, server: dict) -> None:
        if (self.pilot() or ({}, None))[0].get("id") != pilot["id"]:
            self._finish()                   # пилота сменили, пока ждали сервер
            return
        base = storage._read_json(folder / BASE_FILE) or {}
        base_langs = base.get("langs") if isinstance(base.get("langs"), dict) else {}
        push: dict = {"callsign": server["callsign"], "langs": {}}
        snaps: dict = {}
        writes = []
        for lang in sync.LANGS:
            scr, prog = _load(self.app, folder, lang)
            if prog is None:
                continue
            data = copy.deepcopy(prog.data)
            changed, delta, snap = sync.merge_lang(lang, data, server["langs"].get(lang) or {},
                                                   base_langs.get(lang) or {})
            if delta:
                push["langs"][lang] = delta
            snaps[lang] = snap
            if changed:
                writes.append((scr, prog, data))
        stats = copy.deepcopy(self.app.store.stats)
        stats_changed, delta = sync.merge_stats(stats, server)
        push.update(delta)
        store = path_data.Store.of(folder)       # «Путь»: уроки одни на все три клиента
        path = {}
        if isinstance(server.get("path"), dict):  # старый сервер об уроках не знает
            path, push["path"] = sync.merge_path(store.progress, server["path"])
        if writes or stats_changed or path:
            backup_pilot(folder)
            if path:
                store.progress.update(path)
                store.save()
            for scr, prog, data in writes:
                prog.data.clear()            # тот же словарь: на него ссылаются страницы
                prog.data.update(data)
                prog.save()
                if scr is not None:
                    _refresh_screen(scr)
            if stats_changed:
                self.app.store.stats.clear()
                self.app.store.stats.update(stats)
                self.app.store.save_stats()
                self.app.update_rank()
            if path:
                for lang in sync.LANGS:
                    scr = _live(self.app, lang)[0]
                    if scr is not None and getattr(scr, "current", "") == "path":
                        _refresh_screen(scr)

        def saved(_reply) -> None:
            storage.write_json(folder / BASE_FILE, {"v": 1, "at": pilots.now_iso(), "langs": snaps})
            self._finish()

        if sync.is_empty(push, int(server.get("xp") or 0)):
            saved(None)
        else:
            self._thread(lambda: self.call(pilot, folder, "POST", push), saved)
