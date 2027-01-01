"""Голосовой вызов агента с мостика: кнопка «ОРИОН» / клавиша Home.

Пилот говорит → тишина отправляет вопрос → сразу звучит короткая фраза-заглушка
голосом агента (готовый WAV из кэша) → приходит настоящий ответ и озвучивается.
Вопрос и ответ пишутся в общую историю Ориона — их видно в кабине.

Повторное нажатие или Esc — отмена. Потоки не трогают виджеты: всё через
очередь и after().
"""
from __future__ import annotations


import json
import os
import queue
import random
import threading
import time
import wave

FILLERS: dict[str, list[str]] = {
    "ru": [
        "Принял, капитан, анализирую.", "Секунду, капитан, сверяюсь с данными.",
        "Вас понял. Обрабатываю запрос.", "Есть, капитан. Думаю.", "Принято. Запускаю анализ.",
        "Минуту, капитан, прокладываю курс к ответу.", "Слышу вас. Собираю информацию.",
        "Понял задачу. Работаю.", "Запрос принят, ищу ответ.", "Так точно. Сканирую базы.",
        "Капитан, дайте мне пару секунд.", "Обрабатываю. Не отключайтесь.",
        "Принял. Подключаю вычислительные модули.", "Хороший вопрос, капитан. Анализирую.",
        "Сигнал получен. Расшифровываю.", "Есть контакт. Готовлю ответ.",
        "Понял вас. Сверяю звёздные карты.", "Минутку. Запрашиваю бортовой компьютер.",
        "Принято к исполнению. Думаю.", "Капитан, уже работаю над этим.",
        "Слушаю и анализирую.", "Запрос в обработке, капитан.", "Принял. Считаю варианты.",
        "Ясно. Прогоняю через анализатор.", "Секунду, формулирую ответ.",
        "Понял. Связываюсь с центром данных.", "Есть, капитан. Изучаю вопрос.",
        "Принято. Включаю дальний радар.", "Капитан, ответ уже в пути.",
        "Так. Собираю данные по вашему запросу.", "Понял. Ещё мгновение.",
        "Вас слышу. Обрабатываю сигнал.",
    ],
    "uk": [
        "Прийняв, капітане, аналізую.", "Секунду, капітане, звіряюся з даними.",
        "Вас зрозумів. Обробляю запит.", "Є, капітане. Думаю.", "Прийнято. Запускаю аналіз.",
        "Хвилинку, капітане, прокладаю курс до відповіді.", "Чую вас. Збираю інформацію.",
        "Зрозумів завдання. Працюю.", "Запит прийнято, шукаю відповідь.", "Так точно. Сканую бази.",
        "Капітане, дайте мені кілька секунд.", "Обробляю. Не відключайтеся.",
        "Прийняв. Підключаю обчислювальні модулі.", "Гарне питання, капітане. Аналізую.",
        "Сигнал отримано. Розшифровую.", "Є контакт. Готую відповідь.",
        "Зрозумів вас. Звіряю зоряні мапи.", "Хвилинку. Запитую бортовий комп'ютер.",
        "Прийнято до виконання. Думаю.", "Капітане, вже працюю над цим.",
        "Слухаю та аналізую.", "Запит в обробці, капітане.", "Прийняв. Рахую варіанти.",
        "Ясно. Проганяю через аналізатор.", "Секунду, формулюю відповідь.",
        "Зрозумів. Зв'язуюся з центром даних.", "Є, капітане. Вивчаю питання.",
        "Прийнято. Вмикаю далекий радар.", "Капітане, відповідь уже в дорозі.",
        "Так. Збираю дані за вашим запитом.", "Зрозумів. Ще мить.",
        "Чую вас. Обробляю сигнал.",
    ],
    "en": [
        "Copy that, captain, analyzing.", "One moment, captain, checking the data.",
        "Understood. Processing your request.", "Aye, captain. Thinking.", "Roger. Starting analysis.",
        "Stand by, captain, plotting a course to the answer.", "I hear you. Gathering information.",
        "Task received. Working on it.", "Request accepted, searching for an answer.",
        "Affirmative. Scanning the databases.", "Captain, give me a few seconds.",
        "Processing. Stay on the line.", "Copy. Bringing the compute modules online.",
        "Good question, captain. Analyzing.", "Signal received. Decoding.",
        "Contact established. Preparing a reply.", "Understood. Checking the star charts.",
        "Just a moment. Querying the ship's computer.", "Acknowledged. Thinking it through.",
        "Captain, I'm already on it.", "Listening and analyzing.", "Request in progress, captain.",
        "Copy. Weighing the options.", "Clear. Running it through the analyzer.",
        "One second, putting the answer together.", "Understood. Contacting the data center.",
        "Aye, captain. Looking into it.", "Roger. Switching on long-range radar.",
        "Captain, the answer is on its way.", "Right. Collecting data on your request.",
        "Got it. Just a moment more.", "I read you. Processing the signal.",
    ],
    "de": [
        "Verstanden, Kapitän, ich analysiere.", "Einen Moment, Kapitän, ich prüfe die Daten.",
        "Verstanden. Ich bearbeite die Anfrage.", "Jawohl, Kapitän. Ich denke nach.",
        "Empfangen. Analyse läuft.", "Moment, Kapitän, ich setze Kurs auf die Antwort.",
        "Ich höre Sie. Sammle Informationen.", "Aufgabe verstanden. Ich arbeite daran.",
        "Anfrage angenommen, suche die Antwort.", "Jawohl. Durchsuche die Datenbanken.",
        "Kapitän, geben Sie mir ein paar Sekunden.", "In Bearbeitung. Bleiben Sie dran.",
        "Verstanden. Schalte die Rechenmodule zu.", "Gute Frage, Kapitän. Ich analysiere.",
        "Signal empfangen. Entschlüssele.", "Kontakt hergestellt. Bereite die Antwort vor.",
        "Verstanden. Prüfe die Sternkarten.", "Einen Augenblick. Frage den Bordcomputer.",
        "Bestätigt. Ich denke nach.", "Kapitän, ich bin schon dabei.",
        "Ich höre zu und analysiere.", "Anfrage wird bearbeitet, Kapitän.",
        "Verstanden. Wäge die Optionen ab.", "Klar. Schicke es durch den Analysator.",
        "Eine Sekunde, ich formuliere die Antwort.", "Verstanden. Kontaktiere das Datenzentrum.",
        "Jawohl, Kapitän. Ich prüfe die Frage.", "Empfangen. Schalte das Fernradar ein.",
        "Kapitän, die Antwort ist unterwegs.", "Gut. Sammle Daten zu Ihrer Anfrage.",
        "Verstanden. Noch einen Moment.", "Ich höre Sie. Verarbeite das Signal.",
    ],
}

_last: dict[str, str] = {}


def pick_filler(lang: str, last: str | None = None, rng: random.Random | None = None) -> str:
    """Случайная фраза-заглушка языка lang, никогда не та же, что в прошлый раз."""
    pool = FILLERS.get(lang) or FILLERS["en"]
    prev = _last.get(lang) if last is None else last
    choices = [p for p in pool if p != prev] or pool
    phrase = (rng or random).choice(choices)
    _last[lang] = phrase
    return phrase


def wav_seconds(path) -> float:
    """Длина готовой фразы: WAV — по заголовку, mp3 живого голоса — по размеру (ровно 48 кбит/с)."""
    try:
        if str(path).endswith(".mp3"):
            return os.path.getsize(path) / 6000
        with wave.open(str(path), "rb") as w:
            return w.getnframes() / float(w.getframerate() or 1)
    except (OSError, wave.Error, EOFError):
        return 0.0


def ui_lang() -> str:
    try:
        from stamina import i18n
        lang = i18n.language()
    except Exception:  # noqa: BLE001
        lang = "ru"
    return lang if lang in FILLERS else "en"


def pick_agent() -> dict:
    """Тот же агент, что открыт в чате «Ориона»: вопрос и ответ пилот должен видеть там."""
    from stamina import orion
    return orion.active()


def _voice_settings() -> dict:
    """Настройки микрофона пилота — общие с кнопкой «ГОЛОС» в отсеке."""
    try:
        from stamina.storage import SETTINGS_PATH
        data = json.loads(SETTINGS_PATH.read_text(encoding="utf-8"))
        return data if isinstance(data, dict) else {}
    except (OSError, ValueError):
        return {}


def context_line(where: str) -> str:
    """Короткая строка контекста для агента: где пилот и что у него открыто."""
    from stamina import i18n
    where = " ".join((where or "").split())[:300]
    if not where:
        return ""
    return i18n.t("Голосовой вопрос пилота; пилот сейчас: {0}. Отвечай коротко, ответ будет озвучен.").format(where)


def history_text(text: str, where: str) -> str:
    """Вопрос для истории чата: компактная метка места + сам вопрос."""
    where = " ".join((where or "").split())[:120]
    return f"🎙 [{where}] {text}" if where else f"🎙 {text}"


def ask_agent(rec: dict, text: str, context: str = ""):
    """Запрос агенту (блокирует — из потока). Возвращает Result orion.run_profile."""
    from stamina import orion
    profile = orion.profile_for(rec, "orion-recon")
    session = None
    try:
        session = orion.profile_session(rec["id"], profile)
    except Exception:  # noqa: BLE001
        session = None
    return orion.run_profile(rec, text, profile=profile, context=context, session=session)


class VoiceCall:
    """Состояния: idle → listening → thinking → speaking → idle.

    on_state(state, text) — показать статус (кнопка ОРИОН в шапке). Кроме состояний приходят
    «ready» — микрофон включился, «level» — громкость, «partial» — что слышно на лету.
    Нажатие во время записи отправляет сказанное, второе нажатие и Esc — отменяют.
    Зависимости подменяются в тестах: listener_factory, ask, tts, remember.
    """

    POLL_MS = 120

    def __init__(self, root, on_state=None, *, listener_factory=None, ask=None,
                 tts=None, remember=None, agent=None, lang=None, where=None):
        self.root = root
        self.on_state = on_state or (lambda s, t="": None)
        self._listener_factory = listener_factory
        self._ask = ask or ask_agent
        self._tts = tts
        self._remember = remember
        self._agent = agent or pick_agent
        self._lang = lang or ui_lang
        self._where = where or (lambda: "")
        self.where = ""
        self.state = "idle"
        self.listener = None
        self._ready = False           # микрофон действительно включился
        self._closing = False         # пилот сам закончил фразу
        self.rec: dict | None = None
        self._gen = 0                 # номер вызова: ответ отменённого вызова молча в историю
        self._q: queue.Queue = queue.Queue()
        self._filler_until = 0.0
        self._next_filler: dict[tuple, str] = {}

    # --- зависимости по умолчанию ---
    def _tts_mod(self):
        if self._tts is None:
            from stamina.voice import tts
            self._tts = tts
        return self._tts

    def _save(self, role: str, text: str, session=None, **extra) -> None:
        try:
            if self._remember is not None:
                self._remember(self.rec["id"], role, text, session=session, **extra)
            else:
                from stamina import orion
                orion.remember(self.rec["id"], role, text, session=session, kind="voice", **extra)
        except Exception:  # noqa: BLE001
            pass

    def _set(self, state: str, text: str = "") -> None:
        self.state = state
        try:
            self.on_state(state, text)
        except Exception:  # noqa: BLE001
            pass

    def _show(self, what: str, text: str = "") -> None:
        """Показать ход записи, не меняя состояния вызова."""
        try:
            self.on_state(what, text)
        except Exception:  # noqa: BLE001
            pass

    def active(self) -> bool:
        return self.state != "idle"

    # --- управление ---
    def toggle(self) -> None:
        """Кнопка ОРИОН / Home: начать вызов, закончить фразу и отправить, дальше — отменить."""
        if self.state in ("idle", "error"):
            self.start()
        elif self.state == "listening" and self.listener is not None and self._ready and not self._closing:
            self._closing = True
            self.listener.stop()                 # распознанное придёт событием final
        else:
            self.cancel()

    def start(self) -> bool:
        from stamina import i18n
        tr = i18n.t
        self.rec = self._agent()
        try:
            self.where = str(self._where() or "")   # место — в момент нажатия
        except Exception:  # noqa: BLE001
            self.where = ""
        self._gen += 1
        self._ready = self._closing = False
        try:
            self.listener = self._make_listener()
            ok = self.listener.start() if self.listener is not None else False
        except Exception:  # noqa: BLE001
            ok = False
        if not ok:
            self.listener = None
            self._set("idle")
            self._error(tr("Микрофон недоступен: нет модели распознавания речи"))
            return False
        self._set("listening")
        self._prepare_filler()
        self.root.after(self.POLL_MS, self._poll_mic, self._gen)
        return True

    def write(self, text: str) -> None:
        """Вопрос, набранный на клавиатуре: ответ приходит и звучит так же."""
        if self.active():
            self.cancel()
        self.rec = self._agent()
        self.where = ""
        self._gen += 1
        self._send(text)

    def _make_listener(self):
        if self._listener_factory is not None:
            return self._listener_factory(self._lang())
        from stamina.voice import stt
        model = stt.find_model(prefer=self._lang())
        if not model:
            return None
        cfg = _voice_settings()

        def sec(key: str, default: float) -> float:
            try:
                return max(0.5, float(cfg.get(key) or default))
            except (TypeError, ValueError):
                return default
        return stt.Listener(model_path=model, silence_sec=sec("voice_silence_sec", 2.0),
                            max_sec=min(60.0, sec("voice_max_sec", 60.0)), idle_sec=sec("voice_idle_sec", 12.0))

    def cancel(self) -> None:
        """Отмена: слушает — выкинуть фразу; думает — ответ уйдёт только в историю; говорит — замолчать."""
        self._gen += 1
        if self.listener is not None:
            try:
                self.listener.stop()
            except Exception:  # noqa: BLE001
                pass
            self.listener = None
        try:
            self._tts_mod().stop()
        except Exception:  # noqa: BLE001
            pass
        self._set("idle")

    # --- микрофон ---
    def _poll_mic(self, gen: int) -> None:
        if gen != self._gen or self.listener is None:
            return
        text, finished, err = "", False, ""
        try:
            events = self.listener.poll()
        except Exception:  # noqa: BLE001
            events, finished = [], True
        for ev in events:
            kind, val = (ev[0], ev[1]) if isinstance(ev, tuple) else (ev, "")
            if kind == "status" and val == "listening":
                self._ready = True
                self._show("ready")
            elif kind == "level":
                self._show("level", f"{float(val or 0):.4f}")
            elif kind == "partial" and val:
                self._show("partial", str(val))
            val = str(val or "") if kind in ("final", "error") else ""
            if kind == "final":
                text = (text + " " + val).strip()
                finished = True       # одна фраза на вызов: тишина её закрыла
            elif kind == "error":
                err = val or "mic"
                finished = True
            elif kind == "done":
                finished = True
        if text or finished:
            try:
                self.listener.stop()
            except Exception:  # noqa: BLE001
                pass
            self.listener = None
            if text:
                self._send(text)
            else:
                from stamina import i18n
                note = i18n.t("Не расслышал вопрос") if not err else i18n.t("Ошибка микрофона") + f": {err}"
                self._save("system", "🎙 " + note)     # в чате видно, что вызов был и чем кончился
                self._set("idle")
                self._error(note)
            return
        self.root.after(self.POLL_MS, self._poll_mic, gen)

    # --- заглушка ---
    def _voice(self) -> str:
        """Голос агента: свой или автоматический, отличный от голоса Ориона."""
        own = str((self.rec or {}).get("tts_voice") or "")
        if own or not self.rec:
            return own
        try:
            from stamina import orion
            from stamina.voice import agent_voice
            return agent_voice.voice_for(self.rec, self._lang(), orion.get(agent_voice.ORION_ID))
        except Exception:  # noqa: BLE001 — без списка голосов говорим голосом по умолчанию
            return ""

    def _prepare_filler(self) -> None:
        """Пока пилот говорит — заранее отрисовать следующую фразу в WAV (в потоке)."""
        lang, voice = self._lang(), self._voice()
        key = (lang, voice)
        if key in self._next_filler:
            return
        phrase = pick_filler(lang)
        self._next_filler[key] = phrase
        tts = self._tts_mod()
        if hasattr(tts, "render"):
            threading.Thread(target=lambda: tts.render(phrase, voice=voice, lang=lang, role="dev"),
                             daemon=True).start()

    def _play_filler(self) -> None:
        lang, voice = self._lang(), self._voice()
        phrase = self._next_filler.pop((lang, voice), None) or pick_filler(lang)
        tts = self._tts_mod()
        self._filler_until = 0.0
        played = False
        if hasattr(tts, "play_cached"):
            try:
                played = tts.play_cached(phrase, voice=voice, lang=lang, role="dev")
            except Exception:  # noqa: BLE001
                played = False
        if played and hasattr(tts, "cache_path"):
            self._filler_until = time.monotonic() + wav_seconds(
                tts.cache_path(phrase, voice=voice, lang=lang, role="dev"))
        elif not played:
            try:
                tts.speak(phrase, voice=voice, lang=lang, role="dev")
            except Exception:  # noqa: BLE001
                pass
        self._prepare_filler()   # следующая фраза — уже другая, рисуем впрок

    # --- агент ---
    def _send(self, text: str) -> None:
        gen = self._gen
        self._save("pilot", history_text(text, self.where))
        ctx = context_line(self.where)
        self._set("thinking", text)
        self._play_filler()
        rec = self.rec

        def work():
            try:
                res = self._ask(rec, text, ctx)
            except Exception as exc:  # noqa: BLE001
                res = exc
            self._q.put((gen, res))

        threading.Thread(target=work, daemon=True).start()
        self.root.after(self.POLL_MS, self._poll_answer)

    def _poll_answer(self) -> None:
        try:
            gen, res = self._q.get_nowait()
        except queue.Empty:
            self.root.after(self.POLL_MS, self._poll_answer)
            return
        self._on_answer(gen, res)

    def _on_answer(self, gen: int, res) -> None:
        reply = "" if isinstance(res, Exception) else str(getattr(res, "reply", "") or "").strip()
        if reply:
            by = str(getattr(res, "agent_name", "") or "")      # ответил запасной агент
            self._save("orion", reply, session=getattr(res, "session", None),
                       **({"by": by} if by else {}))
        else:
            err = self._error_text(res)
            self._save("system", err)
        if gen != self._gen:
            return                    # вызов отменён: ответ лишь в истории
        if not reply:
            self._set("idle")
            self._error(err)
            return
        wait = max(0.0, self._filler_until - time.monotonic())
        self._set("speaking", reply)
        self.root.after(int(wait * 1000) + 50, self._speak_reply, gen, reply)

    def _speak_reply(self, gen: int, reply: str) -> None:
        if gen != self._gen:
            return
        try:
            self._tts_mod().speak(reply, voice=self._voice(), role="dev")
        except Exception:  # noqa: BLE001
            self._set("idle")
            return
        self.root.after(600, self._poll_speaking, gen)

    def _poll_speaking(self, gen: int) -> None:
        if gen != self._gen:
            return
        try:
            busy = self._tts_mod().speaking()
        except Exception:  # noqa: BLE001
            busy = False
        if busy:
            self.root.after(300, self._poll_speaking, gen)
        else:
            self._set("idle")

    # --- ошибки ---
    @staticmethod
    def _error_text(res) -> str:
        from stamina import i18n
        if isinstance(res, Exception):
            return i18n.t("Агент не ответил: ошибка запуска")
        try:
            from stamina.orion_screen import OrionScreen
            txt = OrionScreen._error_text(None, res)
            if txt:
                return txt
        except Exception:  # noqa: BLE001
            pass
        return i18n.t("Агент не ответил")

    def _error(self, text: str) -> None:
        self._set("error", text)
        try:
            self._tts_mod().speak(text, voice=self._voice(), role="dev")
        except Exception:  # noqa: BLE001
            pass
        gen = self._gen
        self.root.after(3500, lambda: self.state == "error" and gen == self._gen and self._set("idle"))
