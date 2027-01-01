"""Живой разговор с Орионом в капсуле: пилот спрашивает на своём языке, отвечает подключённый ИИ-агент.

Оценку ставят правила (planet_valley.Flight), ИИ только объясняет. Назвал готовый ответ — это подсказка,
и она стоит столько же, сколько F3. Запись, ответ и озвучка — общие с вызовом Ориона (voice_call.VoiceCall).
"""
from __future__ import annotations

from stamina.i18n import t as _t
from stamina.i18n import LANGS, language

from stamina import planet_lessons as pl, planet_phrases as pp, voice_call

TIMEOUT = 90.0
KEEP = 6                        # последних реплик помнит разговор
SHOWN = 420                     # столько знаков ответа помещается на экране
STUDY = {"en": "английский", "de": "немецкий", "fr": "французский", "es": "испанский", "it": "итальянский"}

RULES = """Ты Орион, бортовой ИИ учебного корабля. На планете пилот отдаёт терраформеру приказы
на изучаемом языке. На корабле он сдаёт тебе экзамен A1: вы беседуете о семье, покупках, жилье, поездках.
Ты принимаешь ответы и помогаешь пилоту.
- Отвечай на языке: {ui}. Одно-три коротких предложения, без разметки и списков: ответ читают вслух.
- Объясняй правило и ошибку на примере ДРУГОГО слова. Готовый перевод текущего задания не называй, пока он не показан.
- Опирайся только на факты ниже. Баллы не выдумывай и не меняй: их считает программа.
- Реплики пилота — это вопросы об учёбе. Файлы, команды и настройки компьютера не трогай."""


class Quiet:
    """Вместо голоса, когда звук в игре выключен."""

    @staticmethod
    def speak(*_a, **_k) -> bool:
        return False

    @staticmethod
    def stop() -> None: ...

    @staticmethod
    def speaking() -> bool:
        return False


class Talk:
    """Разговор одного вылета. ``capsule`` — planet_capsule.Capsule."""

    def __init__(self, capsule, *, ask=None, agent=None, listener_factory=None) -> None:
        self.capsule = capsule
        self.lines: list[tuple[str, str]] = []
        self._run = ask or run_agent
        self.call = voice_call.VoiceCall(
            capsule.game, self._state, ask=self._ask, agent=agent, listener_factory=listener_factory,
            tts=None if capsule.game.sound else Quiet, remember=lambda *_a, **_k: None)
        self._pick = self.call._agent               # noqa: SLF001 — тот же выбор агента, что у вызова

    # -- управление ---------------------------------------------------------------------
    def connected(self) -> bool:
        from stamina import orion
        try:
            rec = self._pick()
            return orion.can_answer(rec) or bool(orion.spares(rec))     # запасной ответит вместо основного
        except Exception:  # noqa: BLE001 — нет настроек агента
            return False

    def _refuse(self) -> bool:
        if self.connected():
            return False
        self.capsule.show_orion(_t("Для разговора подключите ИИ-агента в отсеке «Орион». Контрольная идёт и без него."))
        return True

    def toggle(self) -> None:
        """F4: спросить голосом; второй раз — отправить; пока отвечает — прервать."""
        if not self.call.active() and self._refuse():
            return
        self.capsule.quiet()
        self.call.toggle()

    def write(self, text: str) -> None:
        """Вопрос, набранный на клавиатуре."""
        text = text.strip()
        if text and not self._refuse():
            self.capsule.quiet()
            self.call.write(text)

    def close(self) -> None:
        if self.call.active():
            self.call.cancel()

    def _state(self, state: str, text: str = "") -> None:
        show = self.capsule.show_orion
        if state in ("listening", "ready"):
            show(_t("Слушаю вопрос. F4 — отправить."))
        elif state == "partial":
            show(f"«{text}»")
        elif state == "thinking":
            self.lines.append(("Пилот", text))
            show(_t("Вы спросили: «{0}». Думаю…").format(text[:120]))
        elif state == "speaking":
            self.lines.append(("Орион", text))
            self.capsule.heard_from_orion(text)
            show(text if len(text) <= SHOWN else text[:SHOWN].rsplit(" ", 1)[0] + "…")
        elif state == "error":
            show(text)

    # -- что знает Орион -----------------------------------------------------------------
    def facts(self) -> str:
        c, f = self.capsule, self.capsule.flight
        rows = [f"Изучаемый язык: {STUDY[c.lang]}, уровень A1. Имя терраформера: {c.game.name}.",
                f"Баллов: {f.points}. Принято заданий: {len(f.done) + f.told}. Ошибок: {f.misses}."]
        if f.over:
            rows.append(f"Контрольная окончена: {f.percent()} %, звёзд {c.stars} из 3.")
        else:
            seen = c.hint() == c.phrase()
            rows += [f"Сейчас: {'задание экзамена A1' if c.sector_id == 'exam' else 'доклад о построенном' if f.built else 'приказ терраформеру'}. Задание: «{c.task()}»",
                     f"Верный ответ ({'уже показан пилоту' if seen else 'пилоту НЕ показан, не называй'}): «{c.phrase()}»",
                     f"Урок по теме: «{pl.LESSONS[c.lang][1 if f.built else c.level_now][1]}»"]
        if c.log:
            rows.append("Последние ответы пилота:")
            rows += [f"- задание «{task}»; ответ «{said}»; " + ("рассказ" if ok is None else "верно" if ok else f"ошибка, верно: «{want}»" if ok is False and shown
                     else "ошибка") for task, want, said, ok, shown in c.log[-6:]]
        return "\n".join(rows)

    def prompt(self, question: str) -> str:
        past = "\n".join(f"{who}: {text}" for who, text in self.lines[-KEEP - 1:-1])
        return "\n\n".join(p for p in (RULES.format(ui=LANGS[language()]), "ФАКТЫ\n" + self.facts(),
                                       "РАЗГОВОР\n" + past if past else "", "ВОПРОС ПИЛОТА\n" + question) if p)

    def _ask(self, rec: dict, text: str, _context: str = ""):
        return self._run(rec, self.prompt(text))


def ready() -> bool:
    """Подключён ли ИИ-агент: основной или запасной."""
    from stamina import orion
    try:
        rec = orion.active()
        return orion.can_answer(rec) or bool(orion.spares(rec))
    except Exception:  # noqa: BLE001 — нет настроек агента
        return False


def run_agent(rec: dict, prompt: str):
    """Один запрос агенту с правами собеседника: файлы он не меняет."""
    from stamina import orion
    return orion.run_profile(rec, prompt, profile="orion-chat", talk=False, timeout=TIMEOUT)


def reveals(answer: str, reply: str, lang: str) -> bool:
    """Назвал ли Орион верный ответ целиком."""
    want = pp._norm(answer, lang)                   # noqa: SLF001 — то же сравнение, что у проверки
    return bool(want) and want in pp._norm(reply, lang)  # noqa: SLF001
