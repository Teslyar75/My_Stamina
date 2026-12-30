"""Живой голос бортового ИИ: те же нейросетевые голоса, что читают книги (`edge_engine.py`).

Реплика режется на фразы: первая звучит, как только готова, следующие готовятся тем временем.
Не ответил сервер или нет интернета — остаток договаривает голос компьютера (`tts._speak_local`).
Выбор: имя живого голоса или пусто — живой; ``Windows`` или имя голоса Windows — голос компьютера.
"""
from __future__ import annotations

import threading
from pathlib import Path
from typing import Callable

from . import edge_engine as ee
from .engine import guess_lang
from .reader_tts import split_segments

COMPUTER = "Windows"          # выбор «без интернета» в поле голоса агента

_lock = threading.Lock()
_engine: ee.EdgeEngine | None = None
_gen = 0                      # номер реплики: новая обрывает прежнюю
_busy = 0                     # какая реплика ещё звучит
_player = None


def engine() -> ee.EdgeEngine:
    global _engine
    with _lock:
        if _engine is None:
            _engine = ee.EdgeEngine()
        return _engine


def wants(voice: str, lang: str) -> bool:
    """Читать ли живым голосом: он есть для языка, и пилот не выбрал голос компьютера."""
    return (not voice or voice in ee.NAMES) and bool(ee.voices_for(lang)) and ee.tts_edge.ready()


def start(text: str, voice: str, rate: int, lang: str, local: Callable[[str], bool]) -> bool:
    """Начать реплику в фоне. ``local`` договорит остаток голосом компьютера."""
    global _gen, _busy
    stop()
    with _lock:
        _gen += 1
        gen = _busy = _gen
    threading.Thread(target=_talk, args=(gen, text, voice, rate, lang or guess_lang(text), local), daemon=True).start()
    return True


def _talk(gen: int, text: str, voice: str, rate: int, lang: str, local) -> None:
    global _player, _busy
    eng = engine()
    parts = [s.text for s in split_segments(text)]
    name = eng.voice_for(text, lang, voice)
    try:
        for i, part in enumerate(parts):
            job = eng.job(part, name, rate, now=True)
            eng.prepare(parts[i:i + 4], rate, lang, name)
            try:
                path = job.result()
                with _lock:
                    if gen != _gen:
                        return
                    player = _player = ee.make_player()
                if not player.play(path):
                    return
            except Exception:  # noqa: BLE001 — сеть, голос, звук: реплика всё равно должна прозвучать
                if gen == _gen:
                    local(" ".join(parts[i:]))
                return
    finally:
        with _lock:
            if _busy == gen:
                _busy = 0


def stop() -> None:
    global _gen, _busy, _player
    with _lock:
        _gen += 1
        _busy = 0
        player, _player = _player, None
    if player is not None:
        player.stop()


def speaking() -> bool:
    return bool(_busy)


def file_of(text: str, voice: str, lang: str) -> Path:
    """Где лежит (или ляжет) короткая фраза, подготовленная заранее."""
    eng = engine()
    return eng.path_of(text, eng.voice_for(text, lang, voice), 0)


def render(text: str, voice: str, lang: str) -> Path | None:
    """Подготовить короткую фразу (блокирует). None — не вышло."""
    eng = engine()
    try:
        path = eng.synth(text, eng.voice_for(text, lang, voice), 0)
    except Exception:  # noqa: BLE001
        return None
    return path if path == file_of(text, voice, lang) else None


def voice_names() -> list[str]:
    return [n for rows in ee.VOICES.values() for n, _c, _g in rows] if ee.tts_edge.ready() else []


def other_voice(lang: str, taken: str) -> str:
    """Живой голос другого агента: не тот, которым говорит Орион."""
    names = [n for n, _c, _g in ee.voices_for(lang)]
    busy = taken if taken in names else (names[0] if names else "")
    return next((n for n in names if n != busy), "")
