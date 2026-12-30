"""Живые голоса книги: нейросетевые голоса Microsoft (edge-tts) для чтения вслух.

Тот же узкий интерфейс, что у остальных движков (`stamina/voice/engine.py`), плюс `prepare` —
следующие фразы синтезируются заранее, поэтому между ними нет пауз. Сервер иногда не отдаёт звук
(русская Светлана — чаще других), поэтому порядок такой: повтор, второй голос того же языка, голос
Windows. Без интернета сразу читает Windows, а через минуту движок пробует сеть снова.

Звук хранится на диске: повторное чтение и подготовленная глава интернета не требуют.
Текст фраз уходит на сервер Microsoft, поэтому личные документы этим движком не читаются.
"""
from __future__ import annotations

import asyncio
import concurrent.futures as cf
import ctypes
import hashlib
import os
import subprocess
import sys
import threading
import time
from pathlib import Path

from stamina import tts_edge
from stamina.i18n import t as _t

from .engine import Engine, guess_lang

#: Голоса чтеца по языкам; первый — по умолчанию. (имя, страна, пол). Проверены синтезом 30.12.2026.
VOICES: dict[str, tuple[tuple[str, str, str], ...]] = {
    "ru": (("ru-RU-DmitryNeural", "RU", "m"), ("ru-RU-SvetlanaNeural", "RU", "f")),
    "en": (("en-US-AvaNeural", "US", "f"), ("en-US-BrianNeural", "US", "m"), ("en-US-EmmaNeural", "US", "f"),
           ("en-US-ChristopherNeural", "US", "m"), ("en-US-AriaNeural", "US", "f"), ("en-US-GuyNeural", "US", "m"),
           ("en-US-JennyNeural", "US", "f"), ("en-GB-SoniaNeural", "GB", "f"), ("en-GB-RyanNeural", "GB", "m")),
    "uk": (("uk-UA-OstapNeural", "UA", "m"), ("uk-UA-PolinaNeural", "UA", "f")),
    "de": (("de-DE-KatjaNeural", "DE", "f"), ("de-DE-ConradNeural", "DE", "m"), ("de-DE-AmalaNeural", "DE", "f"),
           ("de-DE-TanjaNeural", "DE", "f"), ("de-DE-ChristophNeural", "DE", "m")),
    "es": (("es-ES-ElviraNeural", "ES", "f"), ("es-ES-AlvaroNeural", "ES", "m")),
    "fr": (("fr-FR-DeniseNeural", "FR", "f"), ("fr-FR-HenriNeural", "FR", "m")),
    "it": (("it-IT-ElsaNeural", "IT", "f"), ("it-IT-DiegoNeural", "IT", "m"), ("it-IT-IsabellaNeural", "IT", "f")),
}
NAMES = {name for row in VOICES.values() for name, _c, _g in row}

CACHE_LIMIT = 600 * 1024 * 1024      # около 25 часов речи
ATTEMPT_S = 15.0                     # одна попытка синтеза
OFFLINE_S = 60.0                     # сколько не трогать сеть после обрыва
WORKERS = 3


def short(name: str) -> str:
    """`ru-RU-DmitryNeural` → `Dmitry`."""
    return name.rsplit("-", 1)[-1].removesuffix("Neural")


def percent(rate: int) -> str:
    """Шаг скорости читалки — 15 %, как и подпись «×1,15»."""
    return f"{max(-50, min(100, int(rate) * 15)):+d}%"


def voices_for(lang: str) -> tuple[tuple[str, str, str], ...]:
    return VOICES.get((lang or "").split("-")[0].lower(), ())


def cache_dir() -> Path:
    from stamina import pilots
    return Path(pilots.ROOT_DIR) / "voice_cache"


def _is_offline(exc: BaseException) -> bool:
    """Нет сети (а не каприз голоса): дальше стучаться бессмысленно."""
    return isinstance(exc, OSError) or type(exc).__name__.startswith("Client")


class _Mci:
    """Проигрывание mp3 средствами Windows (winmm) — без отдельного процесса и без щелчков."""

    _n = 0

    def __init__(self) -> None:
        self._stop = threading.Event()

    def stop(self) -> None:
        self._stop.set()

    def play(self, path: Path) -> bool:
        """Проиграть до конца; False — оборвали. Устройство MCI живёт в потоке, где открыто."""
        send = ctypes.windll.winmm.mciSendStringW
        buf = ctypes.create_unicode_buffer(128)
        _Mci._n += 1
        name = f"stbook{_Mci._n}"
        if send(f'open "{path}" type mpegvideo alias {name}', None, 0, None):
            raise RuntimeError(_t("не удалось открыть звук"))
        try:
            if send(f"play {name}", None, 0, None):
                raise RuntimeError(_t("не удалось проиграть звук"))
            while not self._stop.wait(0.03):
                send(f"status {name} mode", buf, 127, None)
                if buf.value != "playing":
                    return True
            return False
        finally:
            send(f"close {name}", None, 0, None)


class _Process:
    """Проигрывание внешней программой (Linux: mpv, ffplay…)."""

    def __init__(self) -> None:
        self._stopped = False
        self._proc: subprocess.Popen | None = None

    def stop(self) -> None:
        self._stopped = True
        if self._proc is not None and self._proc.poll() is None:
            self._proc.kill()

    def play(self, path: Path) -> bool:
        player = tts_edge.linux_player()
        if player is None:
            raise RuntimeError(_t("нет проигрывателя mp3"))
        self._proc = subprocess.Popen([*player, str(path)], stdin=subprocess.DEVNULL,
                                      stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL)
        if self._stopped:
            self._proc.kill()
        self._proc.wait()
        return not self._stopped


def make_player() -> _Mci | _Process:
    return _Mci() if sys.platform == "win32" else _Process()


class EdgeEngine(Engine):
    """Живой голос с упреждающим синтезом и запасным движком."""

    name = "edge"

    def __init__(self, fallback: Engine | None = None, folder: Path | None = None) -> None:
        super().__init__()
        self._fallback = fallback
        self.folder = Path(folder) if folder else cache_dir()
        self.available = tts_edge.ready()
        self.notice = ""                       # чем читаем прямо сейчас, если не выбранным голосом
        self._offline_until = 0.0
        self._cur = 0
        self._player: _Mci | _Process | None = None
        self._local = False                    # текущую фразу читает запасной движок
        self._jobs: dict[Path, cf.Future] = {}
        self._mix = threading.Lock()
        self._pool = cf.ThreadPoolExecutor(WORKERS, thread_name_prefix="book-voice")
        self._closed = False

    @property
    def fallback(self) -> Engine | None:
        if self._fallback is None:
            from .engine import make_engine
            self._fallback = make_engine("auto")
        return self._fallback

    def why_unavailable(self) -> str:
        return self.last_error or _t("для живых голосов нужен пакет edge-tts")

    # -- файлы -------------------------------------------------------------------------
    def path_of(self, text: str, voice: str, rate: int) -> Path:
        key = hashlib.sha1(f"{voice}|{percent(rate)}|{text}".encode()).hexdigest()[:24]
        return self.folder / key[:2] / f"{key}.mp3"

    @staticmethod
    def _have(path: Path) -> bool:
        try:
            return path.stat().st_size > 200
        except OSError:
            return False

    def trim_cache(self) -> None:
        """Держать папку в пределах лимита: дольше всех не звучавшие файлы уходят первыми."""
        rows = []
        for p in self.folder.glob("*/*.mp3"):
            try:
                s = p.stat()
            except OSError:
                continue
            rows.append((s.st_mtime, s.st_size, p))
        total = sum(r[1] for r in rows)
        for _m, size, p in sorted(rows, key=lambda r: r[0]):
            if total <= CACHE_LIMIT:
                break
            p.unlink(missing_ok=True)
            total -= size

    # -- синтез ------------------------------------------------------------------------
    def _fetch(self, text: str, voice: str, rate: int, path: Path) -> None:
        """Одна попытка: пишем во временный файл, готовое — переименованием."""
        import edge_tts

        async def go() -> bytes:
            data = bytearray()
            async with asyncio.timeout(ATTEMPT_S):
                async for part in edge_tts.Communicate(text, voice, rate=percent(rate)).stream():
                    if part["type"] == "audio":
                        data += part["data"]
            return bytes(data)

        data = asyncio.run(go())
        if len(data) <= 200:
            raise RuntimeError(_t("голос не ответил"))
        path.parent.mkdir(parents=True, exist_ok=True)
        tmp = path.with_suffix(f".{threading.get_ident()}.tmp")
        tmp.write_bytes(data)
        os.replace(tmp, path)

    def synth(self, text: str, voice: str, rate: int) -> Path:
        """Файл фразы: из запаса, иначе повтор и второй голос языка. Исключение — не вышло."""
        lang = voice.split("-")[0]
        spare = next((n for n, _c, _g in voices_for(lang) if n != voice), "")
        last: Exception = RuntimeError(_t("голос не ответил"))
        for name in (voice, voice, spare):
            if not name or self._closed:
                continue
            path = self.path_of(text, name, rate)
            if self._have(path):
                os.utime(path)
                return path
            if time.monotonic() < self._offline_until:
                raise ConnectionError(_t("нет интернета"))
            try:
                self._fetch(text, name, rate, path)
                return path
            except Exception as exc:  # noqa: BLE001
                last = exc
                if _is_offline(exc) and not isinstance(exc, TimeoutError):
                    self._offline_until = time.monotonic() + OFFLINE_S
                    break
        raise last

    def job(self, text: str, voice: str, rate: int, *, now: bool = False) -> cf.Future:
        """Синтез фразы — один на всех, кто её ждёт. `now` — звучит сейчас, мимо очереди запаса."""
        key = self.path_of(text, voice, rate)
        with self._mix:
            job = self._jobs.get(key)
            if job is None or job.cancelled() or (job.done() and (job.exception() or not self._have(job.result()))):
                job = self._jobs[key] = cf.Future() if now else self._pool.submit(self.synth, text, voice, rate)
                if now:
                    job.set_running_or_notify_cancel()
                    threading.Thread(target=self._run, args=(job, text, voice, rate), daemon=True).start()
            return job

    def _run(self, job: cf.Future, text: str, voice: str, rate: int) -> None:
        try:
            job.set_result(self.synth(text, voice, rate))
        except Exception as exc:  # noqa: BLE001
            job.set_exception(exc)

    def voice_for(self, text: str, lang: str, voice: str) -> str:
        """Выбранный голос, если он знает язык текста, иначе первый голос этого языка."""
        rows = voices_for(lang or guess_lang(text))
        names = [n for n, _c, _g in rows]
        if voice in names or (voice and not names):
            return voice
        return names[0] if names else ""

    def prepare(self, texts: list[str], rate: int = 0, lang: str = "", voice: str = "") -> None:
        """Синтезировать следующие фразы заранее; ненужные из прошлого запаса — отменить."""
        if not self.available or self._closed:
            return
        want = []
        for text in texts:
            name = self.voice_for(text, lang, voice)
            if name:
                want.append((text, name, int(rate)))
        keep = {self.path_of(*w) for w in want}
        with self._mix:
            for key, job in list(self._jobs.items()):
                if key not in keep and (job.done() or job.cancel()):
                    del self._jobs[key]
        for w in want:
            self.job(*w)

    def save_all(self, texts: list[str], rate: int, lang: str, voice: str, progress, cancelled) -> int:
        """Подготовить звук целиком (глава). → сколько фраз не удалось. Зовётся в фоновом потоке."""
        bad = 0
        rows = [(t, self.voice_for(t, lang, voice)) for t in texts]
        with cf.ThreadPoolExecutor(WORKERS, thread_name_prefix="book-save") as pool:
            jobs = [pool.submit(self.synth, t, v, int(rate)) for t, v in rows if v]
            for i, job in enumerate(cf.as_completed(jobs), 1):
                if cancelled() or self._closed:
                    for j in jobs:
                        j.cancel()
                    return bad
                bad += job.exception() is not None
                progress(i, len(jobs))
        self.trim_cache()
        return bad + sum(not v for _text, v in rows)

    # -- речь --------------------------------------------------------------------------
    def _start(self, sid: int, text: str, rate: int, lang: str, voice: str = "") -> None:
        self._silence()
        name = self.voice_for(text, lang, voice)
        self._cur = sid
        if not name:
            threading.Thread(target=self._to_fallback, args=(sid, text, rate, lang), daemon=True).start()
            return
        job = self.job(text, name, rate, now=True)
        threading.Thread(target=self._say, args=(sid, job, text, name, rate, lang), daemon=True).start()

    def _say(self, sid: int, job: cf.Future, text: str, name: str, rate: int, lang: str) -> None:
        try:
            path = job.result()
        except (Exception, cf.CancelledError) as exc:  # noqa: BLE001
            self.last_error = str(exc) or type(exc).__name__
            self._to_fallback(sid, text, rate, lang)
            return
        with self._lock:
            if self._cur != sid:
                return
            self.notice = "" if path == self.path_of(text, name, rate) else _t("второй голос")
            player = self._player = make_player()
        self.events.put(("start", sid, ""))
        t0 = time.monotonic()
        try:
            whole = player.play(path)
        except Exception as exc:  # noqa: BLE001
            path.unlink(missing_ok=True)            # битый файл не должен мешать и завтра
            self.events.put(("error", sid, str(exc)))
            return
        ms = str(int((time.monotonic() - t0) * 1000))
        self.events.put(("done", sid, ms) if whole else ("cancel", sid, ""))

    def _to_fallback(self, sid: int, text: str, rate: int, lang: str) -> None:
        """Прочитать голосом Windows. Первый запуск долгий, поэтому только в фоне и без замка."""
        spare = self.fallback
        with self._lock:
            if self._cur != sid:
                return
            if spare is None or not spare.available:
                self.events.put(("error", sid, self.last_error or _t("голос не ответил")))
                return
            self.notice = _t("голос Windows") if sys.platform == "win32" else _t("запасной голос")
            self._local = True
        spare._start(sid, text, rate, lang or guess_lang(text), "")
        if self._cur != sid:                       # остановили, пока он запускался
            spare._cancel()

    def _silence(self) -> None:
        self._cur = 0
        if self._player is not None:
            self._player.stop()
            self._player = None
        if self._local:
            self._local = False
            self.fallback._cancel()

    def _cancel(self) -> None:
        self._silence()

    def poll(self) -> list[tuple]:
        out = super().poll()
        if self._fallback is not None:
            out += self._fallback.poll()
        return out

    def close(self) -> None:
        self._closed = True
        self.stop()
        self._pool.shutdown(wait=False, cancel_futures=True)
        if self._fallback is not None:
            self._fallback.close()

