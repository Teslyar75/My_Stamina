"""«Эфир» на сервере: общий чат, комнаты, личные диалоги. Без Tk — проверяется тестами.

Вход тот же, что у обмена прогрессом (`SyncService.call`): аккаунт пилота, а без него — сервер на этом
же компьютере по билету. На диске лежат только последние сообщения общих комнат и неотправленное туда
же; личная переписка и её картинки остаются в памяти.
"""
from __future__ import annotations

import datetime as dt
import io
import os
import re
import threading
import time
import uuid
from pathlib import Path
from urllib.parse import urlencode

from stamina import storage
from stamina.i18n import t
from stamina.mobile_module.service import SyncError, SyncService

CACHE = "comm_cache.json"
OUTBOX = "comm_outbox.json"
KEEP = 100                      # сообщений комнаты в кэше
TIMEOUT = 20
ASK_AGAIN = 20.0                # перевод не пришёл — спросить снова
MAX_BYTES = 8 * 1024 * 1024
MAX_OUTBOX = 50
ROOM_NAMES = {"en": "English", "de": "Deutsch", "es": "Español", "fr": "Français", "it": "Italiano"}
LETTER = re.compile(r"[^\W\d_]")


def room_name(slug: str) -> str:
    return ROOM_NAMES.get(slug) or {"general": t("Общий чат"), "help": t("Вопросы и помощь")}.get(slug, slug)


def error_text(exc: Exception) -> str:
    """Причина отказа словами пилота."""
    if not isinstance(exc, SyncError) or exc.status == 0:
        return t("Нет связи с сервером. Пробуем снова…")
    text = {
        "too_many": t("Слишком часто. Подождите немного."),
        "muted": t("Вам временно запрещено писать до {0}."),
        "dm_closed": t("Этому пилоту нельзя написать лично."),
        "wait_answer": t("Сначала пилот должен принять ваш запрос."),
        "accept_first": t("Сначала примите запрос."),
        "no_pilot": t("Такого позывного нет."),
        "self": t("Это ваш позывной."),
        "text_long": t("Сообщение длиннее {0} знаков."),
        "image_bad": t("Это не картинка (PNG, JPEG, WebP, GIF)."),
        "image_big": t("Картинка слишком большая: до 8 МБ."),
        "files_day": t("На сегодня картинок достаточно: не больше {0} в день."),
        "files_full": t("Место для картинок закончилось. Удалите старые сообщения с картинками."),
        "no_images": t("Картинки на этом сервере пока не работают."),
        "dm_day": t("Не больше {0} новых диалогов в день."),
    }.get(exc.code) or t("Не получилось. Попробуйте ещё раз.")
    value = exc.info.get("limit", "")
    if exc.info.get("until"):
        value = dt.datetime.fromtimestamp(float(exc.info["until"])).strftime("%d.%m.%Y %H:%M")
    return text.replace("{0}", str(value))


# ------------------------------------------------------------------- лента (чистые функции)
def merge(items: list[dict], news: list[dict], gone=(), at_end: bool = True) -> list[dict]:
    """Влить пришедшее в открытую страницу. Новое дописываем, только если открыт конец ленты."""
    by = {m["id"]: m for m in items}
    first, last = (items[0]["id"], items[-1]["id"]) if items else (0, 0)
    for m in news:
        if m["id"] in by or (at_end if m["id"] > last else m["id"] > first):
            by[m["id"]] = m
    for mid in gone:
        by.pop(mid, None)
    return [by[k] for k in sorted(by)]


def wants_translation(m: dict, lang: str) -> bool:
    return not (m["mine"] or m["deleted"] or m["hidden"] or m["tr"] or m["lang"] == lang) and bool(LETTER.search(m["text"]))


def picture_bytes(source) -> bytes:
    """Файл или картинка PIL → байты для сервера. Слишком большое и редкие форматы пережимаем здесь."""
    from PIL import Image, ImageOps

    raw = b""
    if not isinstance(source, Image.Image):
        raw = Path(source).read_bytes()
        source = Image.open(io.BytesIO(raw))
        if source.format in ("PNG", "JPEG", "WEBP", "GIF") and len(raw) <= MAX_BYTES:
            return raw
    im = ImageOps.exif_transpose(source).convert("RGB")
    out = io.BytesIO()
    if not raw:
        im.save(out, "PNG")
    if raw or out.tell() > MAX_BYTES:
        out = io.BytesIO()
        im.thumbnail((3200, 3200))
        im.save(out, "JPEG", quality=88)
    return out.getvalue()


# --------------------------------------------------------------------------- связь
class Client(SyncService):
    """Запросы «Эфира». Зовут из фоновых потоков; входит всегда только один из них."""

    def __init__(self, app) -> None:
        super().__init__(app)
        self._login_lock = threading.RLock()

    def _login(self, pilot: dict, folder: Path) -> str:
        with self._login_lock:
            return super()._login(pilot, folder)

    def ask(self, method: str, path: str, body=None, raw: bool = False):
        cur = self.pilot()
        if cur is None or os.environ.get("STAR_TYPING_NO_COMM_NET"):
            raise SyncError(0, "off")
        return self.call(*cur, method, body, "/api/comm" + path, timeout=TIMEOUT, raw=raw)


def unread_online(client: Client) -> tuple[int, int]:
    """(всего непрочитанного, из него личного)."""
    got = client.ask("GET", "/unread")
    return int(got.get("unread") or 0), int(got.get("dm") or 0)


def used_before(folder: Path) -> bool:
    """Пилот уже открывал общий чат: только тогда программа спрашивает о новом в фоне."""
    return (Path(folder) / CACHE).is_file()


class Chat:
    """Открытая комната и списки. Каждый метод с сетью — для фонового потока, по одному за раз."""

    def __init__(self, client: Client, folder: Path, lang: str) -> None:
        self.client, self.folder, self.lang = client, Path(folder), lang
        self.url = client.server()
        self.state: dict | None = None
        self.room: dict | None = None            # {"id", "slug"} или {"id", "dm": True}
        self.items: list[dict] = []
        self.older = self.newer = False
        self.found: list[dict] | None = None
        self.cursor = -1
        self.online: bool | None = None
        self.auto = True                          # автоперевод общего чата
        self._asked: dict[int, float] = {}
        self._read = 0
        self._cache = storage._read_json(self.folder / CACHE) or {}
        if self._cache.get("url") != self.url:
            self._cache = {"url": self.url, "rooms": [], "feeds": {}}
        self._saved = 0.0
        box = storage._read_json(self.folder / OUTBOX) or {}
        self.outbox: list[dict] = box.get("items", []) if box.get("url") == self.url else []

    # -- списки
    @property
    def rooms(self) -> list[dict]:
        return self.state["rooms"] if self.state else self._cache["rooms"]

    @property
    def dms(self) -> list[dict]:
        return self.state["dms"] if self.state else []

    @property
    def me(self) -> dict:
        return self.state["me"] if self.state else {}

    @property
    def unread(self) -> int:
        return int(self.state["unread"]) if self.state else 0

    @property
    def dm_unread(self) -> int:
        return sum(d["unread"] for d in self.dms if not d["blocked"])

    def dm(self) -> dict | None:
        return next((d for d in self.dms if self.room and self.room.get("dm") and d["id"] == self.room["id"]), None)

    def _lists(self, got: dict) -> None:
        if self.state and "rooms" in got:
            self.state.update({k: got[k] for k in ("rooms", "dms", "unread")})

    def can_write(self) -> bool:
        d = self.dm()
        if not self.room:
            return False
        if not self.room.get("dm"):
            return True
        return bool(d) and not d["blocked"] and (d["status"] == "ok" or d["status"] == "sent" and not self.items)

    def can_translate(self) -> bool:
        d = self.dm()
        return bool(d and d["tr_mine"] and d["tr_other"]) if self.room and self.room.get("dm") else True

    def auto_here(self) -> bool:
        """В языковых комнатах практикуются, в личных решают двое: сам перевод включается только в общих."""
        return self.auto and bool(self.room) and self.room.get("slug") in ("general", "help")

    # -- сеть
    def connect(self) -> None:
        self.state = self.client.ask("GET", "/state")
        self.cursor = self.state["cursor"]
        self.online = True
        self._cache["rooms"] = [{"id": r["id"], "slug": r["slug"], "unread": 0} for r in self.state["rooms"]]
        self._save(force=True)

    def enter(self, room: dict | None) -> None:
        """Сменить комнату: сразу видно сохранённое, свежее придёт с `load()`."""
        self.room, self.items, self.found = room, [], None
        self.older = self.newer = False
        self._asked.clear()
        self._read = 0
        if room and room.get("slug"):
            self.items = list(self._cache["feeds"].get(room["slug"], []))

    def load(self, **at) -> None:
        """Последняя страница, старее `before`, новее `after` или вокруг `around`."""
        room = self.room
        if room is None:
            return
        got = self.client.ask("GET", f"/rooms/{room['id']}/messages?" + urlencode({**at, "lang": self.lang}))
        if room is not self.room:
            return
        if "before" in at or "after" in at:
            by = {m["id"]: m for m in self.items + got["items"]}
            self.items = [by[k] for k in sorted(by)]
        else:
            self.items = got["items"]
            self.found = None
        if "after" not in at:
            self.older = got["older"]
        if "before" not in at:
            self.newer = got["newer"]
        self._after_change(force=not at)

    def poll(self) -> bool:
        """Что нового. True — экран пора перерисовать."""
        if self.state is None:
            self.connect()
            self.load()
            self.flush()
            return True
        room = self.room
        got = self.client.ask("GET", "/updates?" + urlencode(
            {"after": self.cursor, "room": room["id"] if room else 0, "lang": self.lang}))
        was, self.online = self.online, True
        if room is not self.room:
            return False                          # комнату сменили: этот отрезок спросим для новой
        self.cursor = got["cursor"]
        self._lists(got)
        if got.get("reset"):
            self.load()
        elif "messages" in got:
            self.items = merge(self.items, got["messages"], got["gone"], not self.newer)
            self._after_change()
        sent = self.flush()
        asked = self._translate_visible()
        return sent or asked or not was or len(got) > 1

    def _after_change(self, force: bool = False) -> None:
        self._translate_visible()
        slug = self.room.get("slug") if self.room else None
        if slug and not self.newer and self.items != self._cache["feeds"].get(slug):
            self._cache["feeds"][slug] = self.items[-KEEP:]
            self._save(force)

    def mark_read(self) -> None:
        last = self.items[-1]["id"] if self.items else 0
        if self.room is None or self.newer or last <= self._read or self.state is None:
            return
        self._read = last
        self.state["unread"] = self.client.ask("POST", f"/rooms/{self.room['id']}/read", {"id": last})["unread"]
        for r in self.rooms + self.dms:
            if r["id"] == self.room["id"]:
                r["unread"] = 0

    def _put(self, m: dict) -> None:
        if self.room is None or m["room"] != self.room["id"]:
            return                                # пока сервер отвечал, открыли другую комнату
        self.items = merge(self.items, [m])
        if self.found is not None:
            self.found = [m if x["id"] == m["id"] else x for x in self.found]
        self._after_change()

    def send(self, text: str, files: list[bytes] = (), reply_to: int = 0, client_id: str = "") -> str:
        """«sent» или «queued» — в общую комнату без связи. Личное без связи не откладываем: на диск его писать нельзя."""
        room = self.room
        body = {"text": text, "reply_to": reply_to, "client_id": client_id or uuid.uuid4().hex}
        try:
            ids = [self.client.ask("POST", f"/rooms/{room['id']}/files", raw)["id"] for raw in files]
            m = self.client.ask("POST", f"/rooms/{room['id']}/messages", {**body, "files": ids})
        except SyncError as exc:
            if exc.status == 0:
                self.online = False
                if room.get("slug") and not files:
                    self.outbox = (self.outbox + [{**body, "slug": room["slug"], "ts": time.time()}])[-MAX_OUTBOX:]
                    self._save_outbox()
                    return "queued"
            raise
        if room is self.room:
            if self.newer or self.found is not None:
                self.load()
            else:
                self._put(m)
        return "sent"

    def flush(self) -> bool:
        """Отправить отложенное. Отказ сервера остаётся в списке с причиной, второй раз не пробуем."""
        ids = {r["slug"]: r["id"] for r in self.rooms}
        done = False
        for row in [r for r in self.outbox if not r.get("error") and r["slug"] in ids]:
            body = {k: row[k] for k in ("text", "reply_to", "client_id")}
            try:
                m = self.client.ask("POST", f"/rooms/{ids[row['slug']]}/messages", body)
            except SyncError as exc:
                if exc.status in (0, 401, 429) or exc.status >= 500:
                    break
                row["error"] = error_text(exc)
            else:
                self.outbox = [r for r in self.outbox if r is not row]
                if self.room and self.room["id"] == m["room"] and not self.newer:
                    self._put(m)
            done = True
            self._save_outbox()
        return done

    def drop_queued(self, client_id: str) -> None:
        self.outbox = [r for r in self.outbox if r["client_id"] != client_id]
        self._save_outbox()

    def queued_here(self) -> list[dict]:
        slug = self.room.get("slug") if self.room else None
        return [r for r in self.outbox if r["slug"] == slug] if slug else []

    # -- действия с сообщением
    def edit(self, mid: int, text: str) -> None:
        self._put(self.client.ask("PATCH", f"/messages/{mid}", {"text": text}))

    def remove(self, m: dict) -> None:
        self.client.ask("DELETE", f"/messages/{m['id']}")
        self._put({**m, "deleted": True, "text": "", "files": [], "images": [], "reactions": [], "reply": None, "tr": None})

    def react(self, mid: int, emoji: str) -> None:
        self._put(self.client.ask("POST", f"/messages/{mid}/react", {"emoji": emoji}))

    def report(self, mid: int, reason: str) -> None:
        self.client.ask("POST", f"/messages/{mid}/report", {"reason": reason})

    def search(self, text: str) -> None:
        self.found = self.client.ask("GET", f"/rooms/{self.room['id']}/search?" + urlencode(
            {"q": text, "lang": self.lang}))["items"][::-1]

    def translate(self, ids: list[int]) -> None:
        if not ids or not self.room:
            return
        now = time.monotonic()
        self._asked.update({i: now for i in ids})
        got = self.client.ask("POST", f"/rooms/{self.room['id']}/translate", {"ids": ids, "lang": self.lang})["tr"]
        for name in ("items", "found"):
            rows = getattr(self, name)
            if got and rows:
                setattr(self, name, [{**m, "tr": got[str(m["id"])]} if str(m["id"]) in got else m for m in rows])

    def _translate_visible(self) -> bool:
        if not self.auto_here():
            return False
        old = time.monotonic() - ASK_AGAIN
        ids = [m["id"] for m in self.items if wants_translation(m, self.lang) and self._asked.get(m["id"], old) <= old]
        self.translate(ids[-50:])
        return bool(ids)

    def waiting(self) -> bool:
        """Ждём перевод: спрашивать о новом стоит чаще."""
        fresh = time.monotonic() - 8
        return any(self._asked.get(m["id"], 0) > fresh and not m["tr"] for m in self.items)

    # -- личные
    def open_dm(self, callsign: str = "", pilot_id: int = 0) -> int:
        got = self.client.ask("POST", "/dm", {"callsign": callsign, "pilot_id": pilot_id})
        self._lists(got)
        return got["id"]

    def answer(self, yes: bool) -> None:
        self._lists(self.client.ask("POST", f"/rooms/{self.room['id']}/answer", {"on": yes}))

    def allow_translation(self, on: bool) -> None:
        self._lists(self.client.ask("POST", f"/rooms/{self.room['id']}/translation", {"on": on}))
        self.load()

    def block(self, pid: int, on: bool) -> None:
        self.state = self.client.ask("POST" if on else "DELETE", f"/blocks/{pid}")
        if self.room:
            self.load()

    # -- картинки и порядок
    def picture(self, fid: int, kind: str) -> bytes:
        return self.client.ask("GET", f"/files/{fid}/{kind}", raw=True)

    def moderation(self) -> dict:
        return self.client.ask("GET", "/moderation")

    def decide(self, mid: int, action: str) -> dict:
        return self.client.ask("POST", f"/moderation/messages/{mid}", {"action": action})

    def mute(self, pid: int, hours: int) -> dict:
        return self.client.ask("POST", "/moderation/mute", {"pilot_id": pid, "hours": hours})

    def appoint(self, callsign: str, on: bool) -> dict:
        return self.client.ask("POST", "/moderation/moderators", {"callsign": callsign, "on": on})

    # -- файлы
    def _save(self, force: bool = False) -> None:
        if not force and time.monotonic() - self._saved < 10:
            return
        self._saved = time.monotonic()
        self.close()

    def close(self) -> None:
        """Последнее из общих комнат — на диск, чтобы было что показать без сети."""
        if not self._cache["rooms"]:
            return
        try:
            storage.write_json(self.folder / CACHE, self._cache)
        except OSError:
            pass                                  # папку пилота убрали, пока экран закрывался

    def _save_outbox(self) -> None:
        storage.write_json(self.folder / OUTBOX, {"url": self.url, "items": self.outbox})
