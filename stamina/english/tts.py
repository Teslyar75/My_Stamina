"""Озвучка без интернета: голос Windows (System.Speech, например Microsoft Zira) через один
фоновый процесс PowerShell. Без дополнительных библиотек.
Linux: espeak-ng / espeak (или spd-say из speech-dispatcher), по процессу на фразу.

Протокол (по строкам, UTF-8, конец строки только \\n):
  Python → PS:  SAY|<id>|<rate>|<base64 text>      STOP
  PS → Python:  VOICE|<name>   START|<id>   DONE|<id>|<ms>   CANCEL|<id>   ERR|<id>|<текст>
События для интерфейса кладутся в очередь self.events и забираются из главного потока (poll()).

ВАЖНО (причина «немого» голоса в прошлой версии): stdin открывался в текстовом режиме, и Windows
превращала «\\r\\n» в «\\r\\r\\n». PowerShell читал лишнюю пустую строку, а на каждую строку
скрипт делал SpeakAsyncCancelAll() — то есть фраза отменялась через миллисекунды после старта.
Теперь канал двоичный, пустые строки игнорируются, а конец фразы подтверждается событием DONE.
"""
from __future__ import annotations

from stamina.i18n import t

import base64
import itertools
import queue
import shutil
import subprocess
import time
import sys
import threading

from stamina import tts_edge

_PS = r"""
$ErrorActionPreference = 'Stop'
[Console]::OutputEncoding = New-Object System.Text.UTF8Encoding($false)
function Out([string]$m) { [Console]::Out.WriteLine($m); [Console]::Out.Flush() }
try {
  Add-Type -AssemblyName System.Speech
  $s = New-Object System.Speech.Synthesis.SpeechSynthesizer
  $v = $s.GetInstalledVoices() | Where-Object { $_.Enabled -and $_.VoiceInfo.Culture.Name -like 'en-*' } | Select-Object -First 1
  if ($v) { $s.SelectVoice($v.VoiceInfo.Name); Out ('VOICE|' + $v.VoiceInfo.Name) } else { Out 'VOICE|' }
  $s.SetOutputToDefaultAudioDevice()
} catch { Out ('FATAL|' + $_.Exception.Message); exit 1 }
# Не [Console]::In: его ReadLineAsync на деле синхронный и блокирует цикл (не было бы DONE)
$in = New-Object System.IO.StreamReader([Console]::OpenStandardInput(), (New-Object System.Text.UTF8Encoding($false)))
$task = $in.ReadLineAsync()
$cur = $null; $curId = ''; $sw = $null
while ($true) {
  if ($cur -ne $null -and $cur.IsCompleted) {
    Out ('DONE|' + $curId + '|' + $sw.ElapsedMilliseconds); $cur = $null; $curId = ''
  }
  if ($task.IsCompleted) {
    $line = $task.Result
    if ($line -eq $null) { break }
    $task = $in.ReadLineAsync()
    $line = $line.Trim()
    if ($line -eq '') { continue }
    $p = $line.Split('|', 5)
    if ($p[0] -eq 'STOP') {
      if ($cur -ne $null) { $s.SpeakAsyncCancelAll(); Out ('CANCEL|' + $curId); $cur = $null; $curId = '' }
      continue
    }
    if ($p[0] -eq 'SAY' -and ($p.Length -eq 4 -or $p.Length -eq 5)) {
      try {
        if ($cur -ne $null) { $s.SpeakAsyncCancelAll(); Out ('CANCEL|' + $curId); $cur = $null }
        if ($s.State -eq 'Ready') { try { $s.SetOutputToDefaultAudioDevice() } catch { } }  # если сменили устройство вывода
        $s.Rate = [Math]::Max(-10, [Math]::Min(10, [int]$p[2]))
        $t = [Text.Encoding]::UTF8.GetString([Convert]::FromBase64String($p[3]))
        # Пятое поле — культура (de-*, es-*). Без него: кириллица ru-*, иначе en-*.
        if ($p.Length -eq 5 -and $p[4] -ne '') { $want = $p[4] }
        elseif ($t -match '[\u0400-\u04FF]') { $want = 'ru-*' } else { $want = 'en-*' }
        $nv = $s.GetInstalledVoices() | Where-Object { $_.Enabled -and $_.VoiceInfo.Culture.Name -like $want } | Select-Object -First 1
        if (-not $nv -and $want -eq 'ru-*') {
          Out ('ERR|' + $p[1] + '|нет русского голоса Windows (Параметры → Время и язык → Речь)')
          continue
        }
        if (-not $nv -and $p.Length -eq 5 -and $p[4] -ne '') {
          Out ('ERR|' + $p[1] + '|нет голоса Windows ' + $want + ' (Параметры → Время и язык → Речь)')
          continue
        }
        if ($nv) { $s.SelectVoice($nv.VoiceInfo.Name) }
        $curId = $p[1]; $sw = [Diagnostics.Stopwatch]::StartNew()
        $cur = $s.SpeakAsync($t)
        Out ('START|' + $curId)
      } catch { Out ('ERR|' + $p[1] + '|' + $_.Exception.Message); $cur = $null; $curId = '' }
    }
    continue
  }
  Start-Sleep -Milliseconds 30
}
"""


def linux_engine() -> list[str] | None:
    """Команда озвучки на Linux: espeak-ng → espeak → spd-say; None — нет ни одной."""
    for exe, args in (("espeak-ng", ["-v", "en-us"]), ("espeak", ["-v", "en-us"]), ("spd-say", ["-w", "-l", "en"])):
        path = shutil.which(exe)
        if path:
            return [path, *args]
    return None


#: Голос espeak по коду языка (spd-say берёт сам код).
ESPEAK_VOICES = {"en": "en-us", "de": "de", "es": "es", "fr": "fr", "it": "it", "ru": "ru", "uk": "uk"}


def linux_command(engine: list[str], text: str, rate: int, lang: str = "en") -> list[str]:
    """Команда озвучки фразы голосом нужного языка."""
    exe = engine[0]
    if "spd-say" in exe:
        return [exe, "-w", "-l", lang, "-r", str(max(-100, min(100, rate * 10))), "--", text]
    return [exe, "-v", ESPEAK_VOICES.get(lang, lang), "-s", str(max(80, min(400, 160 + rate * 15))), "--", text]


LINUX_HINT = "sudo apt install espeak-ng   (Fedora: sudo dnf install espeak-ng · Arch: sudo pacman -S espeak-ng)"


class TTS:
    def __init__(self) -> None:
        self.proc: subprocess.Popen | None = None
        self.voice = ""
        self.last_error = ""
        self.linux = None if sys.platform == "win32" else linux_engine()
        self.available = sys.platform == "win32" or self.linux is not None
        self._lproc: subprocess.Popen | None = None
        self.events: queue.Queue = queue.Queue()   # (kind, id, extra)
        self._ids = itertools.count(1)
        self._lock = threading.RLock()    # отмена ждущей фразы приходит из этого же потока

    def why_unavailable(self) -> str:
        if sys.platform != "win32":
            if self.linux is None:
                return t("нет программы озвучки. Установите: ") + LINUX_HINT
            return self.last_error or t("процесс озвучки завершился")
        return self.last_error or t("голос Windows не запустился")

    def _reader(self, proc: subprocess.Popen) -> None:
        try:
            for raw in proc.stdout:  # type: ignore[union-attr]
                line = raw.decode("utf-8", "replace").strip()
                kind, _, rest = line.partition("|")
                if kind == "VOICE":
                    self.voice = rest
                    if not rest:
                        self.last_error = t("в Windows нет английского голоса (нужен Microsoft Zira / David)")
                elif kind == "FATAL":
                    self.last_error = rest
                    self.events.put(("error", 0, rest))
                elif kind in ("START", "DONE", "CANCEL"):
                    sid = rest.split("|")[0]
                    self.events.put((kind.lower(), int(sid) if sid.isdigit() else 0, ""))
                elif kind == "ERR":
                    sid, _, msg = rest.partition("|")
                    self.last_error = msg
                    self.events.put(("error", int(sid) if sid.isdigit() else 0, msg))
        except Exception:
            pass
        finally:
            if self.proc is proc:
                self.events.put(("dead", 0, self.last_error or t("процесс озвучки завершился")))

    def _install(self, sid: int, text: str, rate: int, lang: str) -> bool:
        """Нет программы озвучки: поставить её и сказать фразу. → False — поставить нельзя."""
        if sys.platform == "win32" or self.linux is not None:
            return False
        from stamina import auto_install

        def then(ok: bool) -> None:
            with self._lock:
                if ok and self._ensure():
                    self.last_error = ""
                    self._speak_linux(sid, text, rate, lang)
                else:
                    self.events.put(("cancel", sid, ""))      # причину показала строка статуса
        if not auto_install.start("tts", then):
            return False
        self.last_error = t("Ставлю голос — это займёт около минуты")
        return True

    def _ensure(self) -> bool:
        if sys.platform != "win32" and self.linux is None:
            self.linux = linux_engine()            # могли поставить, пока программа открыта
            self.available = self.linux is not None
        if not self.available:
            return False
        if self.linux is not None:
            return True
        if self.proc and self.proc.poll() is None:
            return True
        try:
            flags = getattr(subprocess, "CREATE_NO_WINDOW", 0)
            self.proc = subprocess.Popen(
                ["powershell", "-NoProfile", "-NonInteractive", "-ExecutionPolicy", "Bypass",
                 "-EncodedCommand", base64.b64encode(_PS.encode("utf-16-le")).decode("ascii")],
                stdin=subprocess.PIPE, stdout=subprocess.PIPE, stderr=subprocess.DEVNULL,
                creationflags=flags)  # двоичный режим: никаких «\r\r\n»
            threading.Thread(target=self._reader, args=(self.proc,), daemon=True).start()
            return True
        except Exception as exc:  # noqa: BLE001
            self.last_error = t("не удалось запустить PowerShell: {0}").format(exc)
            self.available = False
            return False

    def _speak_linux(self, sid: int, text: str, rate: int, lang: str = "en") -> None:
        cmd = linux_command(self.linux, text, rate, lang)
        if self._lproc and self._lproc.poll() is None:
            self._lproc.terminate()
        try:
            t0 = time.monotonic()
            proc = subprocess.Popen(cmd, stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL)
        except OSError as exc:
            self.last_error = t("не удалось запустить озвучку: {0}").format(exc)
            self.events.put(("error", sid, self.last_error))
            return
        self._lproc = proc
        self.events.put(("start", sid, ""))

        def wait():
            code = proc.wait()
            if code == 0:
                self.events.put(("done", sid, str(int((time.monotonic() - t0) * 1000))))
            else:
                self.events.put(("cancel", sid, ""))
        threading.Thread(target=wait, daemon=True).start()

    def warm_up(self) -> None:
        threading.Thread(target=self._ensure, daemon=True).start()

    def _send(self, line: str) -> bool:
        try:
            self.proc.stdin.write((line + "\n").encode("utf-8"))  # type: ignore[union-attr]
            self.proc.stdin.flush()  # type: ignore[union-attr]
            return True
        except Exception as exc:  # noqa: BLE001
            self.last_error = t("канал озвучки оборвался: {0}").format(exc)
            self.proc = None
            return False

    def speak(self, text: str, rate: int = 0, culture: str = "", network: bool = False,
              lang: str = "en", voice: str = "") -> int:
        """rate: −10…10 (0 — обычная, −4 — медленно). Возвращает id фразы (0 — не отправлено,
        причина в событии ('error', 0, текст)).

        network=True — сначала живой голос Microsoft из сети (edge-tts), а если сети
        или пакета нет, та же фраза уходит в голос Windows. lang — язык голоса (en, de, es, it, fr),
        culture — культура голоса Windows (de-* …), voice — определённый диктор edge-tts."""
        if not text:
            return 0
        try:
            from stamina.radio.engine import get_engine
            get_engine().duck(10)
        except Exception:  # noqa: BLE001
            pass
        if network and tts_edge.ready() and tts_edge.voice_for(lang, culture):
            with self._lock:
                sid = next(self._ids)
            threading.Thread(target=self._edge_worker, args=(sid, text, int(rate), culture, lang, voice),
                             daemon=True).start()
            return sid
        with self._lock:
            if not self._ensure():
                sid = next(self._ids)
                if self._install(sid, text, rate, culture[:2].lower() or lang):
                    return sid
                self.events.put(("error", 0, self.why_unavailable()))
                return 0
            sid = next(self._ids)
            if self.linux is not None:
                self._speak_linux(sid, text, rate, culture[:2].lower() or lang)
                return sid
            data = base64.b64encode(text.encode("utf-8")).decode("ascii")
            tail = f"|{culture}" if culture else ""
            if not self._send(f"SAY|{sid}|{int(rate)}|{data}{tail}"):
                # одна попытка перезапуска процесса
                if not (self._ensure() and self._send(f"SAY|{sid}|{int(rate)}|{data}{tail}")):
                    self.events.put(("error", sid, self.why_unavailable()))
            return sid

    def _edge_worker(self, sid: int, text: str, rate: int, culture: str, lang: str = "en",
                     voice: str = "") -> None:
        """Сетевой голос; при отказе — та же фраза голосом Windows под тем же id."""
        try:
            voice = voice or tts_edge.voice_for(lang, culture)
            path = tts_edge.synth(text, voice, rate=rate)
            proc = tts_edge.play(path)
            self.events.put(("start", sid, ""))
            code = proc.wait()
            if code > 0 and sys.platform != "win32":     # остановка — код < 0, здесь файл не проигрался
                raise RuntimeError(f"{proc.args[0]}: {code}")
            self.events.put(("done" if code == 0 else "cancel", sid, ""))
            return
        except Exception as exc:  # noqa: BLE001
            self.last_error = str(exc)
        if sys.platform != "win32":          # PowerShell здесь нет: запасной голос — espeak-ng
            with self._lock:
                if self._ensure():
                    self._speak_linux(sid, text, rate, culture[:2].lower() or lang)
                elif not self._install(sid, text, rate, culture[:2].lower() or lang):
                    self.events.put(("error", sid, self.why_unavailable()))
            return
        with self._lock:
            retry = self._ensure()
            data = base64.b64encode(text.encode("utf-8")).decode("ascii")
            tail = f"|{culture}" if culture else ""
            ok = retry and self._send(f"SAY|{sid}|{int(rate)}|{data}{tail}")
            if not ok:
                ok = self._ensure() and self._send(f"SAY|{sid}|{int(rate)}|{data}{tail}")
        if ok:
            self.events.put(("start", sid, ""))
        else:
            self.events.put(("error", sid, self.last_error or self.why_unavailable()))

    def poll(self) -> list[tuple]:
        out = []
        while True:
            try:
                out.append(self.events.get_nowait())
            except queue.Empty:
                break
        if any(ev[0] in ("done", "cancel", "error", "dead") for ev in out):
            try:
                from stamina.radio.engine import get_engine
                get_engine().unduck()
            except Exception:  # noqa: BLE001
                pass
        return out

    def stop(self) -> None:
        tts_edge.stop()
        if self._lproc and self._lproc.poll() is None:
            self._lproc.terminate()
        with self._lock:
            if self.proc and self.proc.poll() is None:
                self._send("STOP")
        try:
            from stamina.radio.engine import get_engine
            get_engine().unduck()
        except Exception:  # noqa: BLE001
            pass

    def close(self) -> None:
        if self._lproc and self._lproc.poll() is None:
            self._lproc.terminate()
        if self.proc and self.proc.poll() is None:
            try:
                self.proc.stdin.close()  # type: ignore[union-attr]
                self.proc.terminate()
            except Exception:
                pass
