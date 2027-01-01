"""Экзаменационный лист: части экзамена A1. Голос и Орион — от капсулы, задания — planet_exam.py.

Экзамен — беседа пилота с поселенцами на корабле, прямо в игре; помогает и оценивает Орион (замысел Сергея, 01.01.2027). Терраформер с сущностью
в это время на планете: его видно во вкладке «Планета», верные ответы для него — топливо. Темы беседы на планету не
попадают: людей, домов и вещей там быть не может.
"""
from __future__ import annotations

from stamina.i18n import t as _t
from stamina.i18n import LANGS, language

import time
from tkinter.font import Font as theme_font

from stamina import planet_exam as px_, planet_model as pm, planet_story as story, planet_talk, theme
from stamina.theme import AMBER, CYAN, GREEN, MUTED, RED, TEXT, px

from stamina.planet_frames import speaker

from .planet_capsule import Capsule
from .planet_comic import INK, draw_face

PANEL, LINE = "#0B1320", "#1E3A52"     # цвета «живой линии» Ориона

GLAD = 2.4                      # столько секунд герой радуется верному ответу
LONG = 1200                 # знаков в рассказе или письме


def part_name(part: str) -> str:
    return {"interview": _t("Собеседование"), "words": _t("Слова темы"), "rule": _t("Правило темы"), "listen": _t("Слушание"),
            "read": _t("Чтение"), "scene": _t("Вопросы и сценка"), "story": _t("Рассказ"), "letter": _t("Анкета и письмо"),
            "test": _t("Проверка темы")}[part]


def theme_name(theme: str) -> str:
    """Тема экзамена A1; те, что не в planet_exam.THEMES, ещё впереди."""
    return {"family": _t("человек и семья"), "food": _t("еда и покупки"), "home": _t("жильё"), "travel": _t("поездки"), "study": _t("учёба"),
            "leisure": _t("досуг"), "nature": _t("природа и погода"), "work": _t("работа"), "service": _t("здоровье и услуги"),
            "final": _t("пробный экзамен")}[theme]


def theme_title(theme: str) -> str:
    return {"family": _t("Тема 1 из 10: человек и семья"), "food": _t("Тема 2 из 10: еда и покупки"),
            "home": _t("Тема 3 из 10: жильё"), "travel": _t("Тема 4 из 10: поездки"),
            "service": _t("Тема 5 из 10: здоровье и услуги"),
            "study": _t("Тема 6 из 10: учёба"), "leisure": _t("Тема 7 из 10: досуг"),
            "nature": _t("Тема 8 из 10: природа и погода"), "work": _t("Тема 9 из 10: работа")}[theme]


def prompts() -> dict[str, str]:
    return {"reply": _t("Ответьте полным предложением по карточке."), "spell": _t("Продиктуйте имя по буквам: наберите буквы через пробел."),
            "digits": _t("Назовите номер по цифрам."), "listen": _t("Послушайте. Что сказали?"), "true": _t("верно"), "false": _t("неверно"),
            "self": _t("Расскажите о себе по карточке. Скажите обо всех пунктах."), "family": _t("Расскажите о семье. Скажите обо всех пунктах."),
            "letter": _t("Напишите другу письмо о семье."), "form": _t("Заполните поле анкеты")}


class ExamFlight(Capsule):
    """Одна часть листа."""

    def __init__(self, game, part: str) -> None:
        super().__init__(game, "a1-1")
        ui = language()
        self.ui = "ru" if ui == self.lang else ui
        self.part, self.sector_id = part, "exam"
        self.theme = game.theme
        self.row = px_.sheet(game.state, self.lang, self.theme)
        self.flight = px_.Paper(px_.paper(part, self.lang, self.ui, prompts(), self.row["flown"], self.theme))
        self.who = speaker(self.theme, part)               # кто из поселенцев говорит с пилотом
        self.name = story.name(self.who, language())
        self.orion = _t("На связи {0}. Часть экзамена: {1}.").format(self.name, part_name(part))
        self.chat: list[tuple[str, str]] = []   # беседа: (кто и что сказал, ответ пилота)
        self.next_at = 0.0                      # когда прочитать следующее задание
        self.waiting = None                     # рассказ, который читает ИИ: (задание, текст, оценка кодом)

    # -- задание -----------------------------------------------------------------------
    @property
    def level_now(self) -> int:
        task = self.flight.task
        return task.lesson if task else 1

    def set_level(self, step: int) -> None: ...

    def task(self) -> str:
        task = self.flight.task
        return task.prompt if task else ""

    def asked(self) -> str:
        """Что говорит Орион: реплика на изучаемом языке, просьба или «Как сказать…»."""
        task = self.flight.task
        if task is None:
            return ""
        if task.line:
            return task.line
        plain = task.kind == "say" and not task.text and task.lesson == 1
        return _t("Как сказать: «{0}»").format(task.prompt) if plain else task.prompt

    def _voice(self, task, text: str) -> str:
        """Реплика с именем: люди говорят на своём языке, просьбы переводит Орион."""
        return f"{self.name}: {text}" if task.line else _t("ОРИОН: {0}").format(text)

    def phrase(self, level: int | None = None) -> str:
        task = self.flight.task
        if task is None or task.kind == "open":
            return ""
        out = " ".join(task.answer) if task.kind == "spell" else task.answer
        return out[:1].upper() + out[1:]

    def hint(self) -> str:
        task = self.flight.task
        shown = max(self.helped, min(2, self.flight.tries))
        if not shown or task is None or task.kind == "open" or task.kind == "choice" and self.helped < 2 and self.flight.tries < 2:
            return ""
        words = self.phrase().split()
        return self.phrase() if shown >= 2 or len(words) < 3 else " ".join(words[:max(1, len(words) // 2)]) + " …"

    def give_task(self) -> None:
        """Собеседник говорит на изучаемом языке; без него задание читает Орион."""
        task = self.flight.task
        if task is None:
            return
        if task.line:
            self.game.say(task.line)
        elif task.kind != "choice":
            self.game.say_orion(self.asked())

    # -- ответ -------------------------------------------------------------------------
    def submit(self, text: str) -> bool:
        task = self.flight.task
        if task is None or self.waiting or not text.strip():
            return False
        if task.kind == "open":
            self._told(text)
            return True
        ok = task.right(text, self.lang)
        if ok:
            why = ""
        elif task.kind == "choice":
            why = _t("Неверно")
        elif task.kind in ("spell", "digits"):
            why = task.prompt
        else:
            from stamina.planet_phrases import wrong_word
            wrong = wrong_word(px_.closest(task.answers, text, self.lang), text)
            why = _t("Проверьте слово «{0}»").format(wrong) if wrong else _t("Фраза не закончена")
        self._answered(int(ok), why, said_by=text.strip())
        return ok

    def heard(self, alternatives: list[str]) -> bool:
        task = self.flight.task
        if task is None or self.waiting:
            return False
        if not alternatives:
            self.msg, self.color = _t("Ничего не слышно. Скажите ещё раз"), AMBER
            self.game.redraw()
            return False
        if task.kind == "open":                 # рассказ складывается из фраз, пилот правит и отправляет
            self.buf = (self.buf.rstrip(" .") + ". " if self.buf.strip() else "") + alternatives[0]
            self.msg = ""
            self.game.redraw()
            return True
        if task.kind == "say":
            best = max(alternatives, key=lambda a: px_.quality(task.answers, a, self.lang))
            q = px_.quality(task.answers, best, self.lang)
            ok = q >= px_.HEARD_OK
        else:
            best = next((a for a in alternatives if task.right(a, self.lang)), alternatives[0])
            ok, q = task.right(best, self.lang), 0
        self._answered(int(ok), _t("Услышано: «{0}»").format(best), q, best)
        return ok

    def _answered(self, level: int, why: str, quality: int = 0, said_by: str = "") -> None:
        g, f, task = self.game, self.flight, self.flight.task
        shown = 2 if self.hint() == self.phrase() else max(self.helped, min(2, f.tries))
        self.log.append((task.prompt + (f" ({task.line})" if task.line else ""), self.phrase(), said_by, bool(level), shown == 2))
        if not level:
            self.rejected = {"said": said_by, "tries": f.tries, "at": f.i} if task.kind == "say" else None
            f.miss()
            self.mood = "bad"
            self.msg, self.color = why, RED
            if self.rejected and self.talk.connected():
                self.msg += " · " + _t("F6 — пусть решит Орион")
            g.redraw()
            return
        self._pass(max(0, task.worth - shown), _t("речь {0} %").format(quality) if quality else "", self.phrase())

    def _pass(self, got: int, note: str, said: str) -> None:
        """Задание принято: в бак пошло топливо, лист идёт дальше."""
        g, f, task = self.game, self.flight, self.flight.task
        if task.kind != "open":
            self.chat.append((self._voice(task, self.asked()), said or task.answer))
        f.accept(got)
        self.helped, self.buf, self.rejected = 0, "", None
        self.msg, self.color = " · ".join(x for x in (f"+{got}", note, said if task.kind != "choice" else "") if x), GREEN
        self.lit = time.perf_counter()
        self.mood = "good" if 2 * got >= task.worth or task.kind != "open" else "bad"
        self.orion = _t("Принято. Топливо уходит терраформеру.")
        if f.task and f.task.kind == "say" and f.task.line and not (f.task.text or task.line):
            self.orion = _t("Теперь сценка: {0} играет собеседника, вы отвечаете.").format(self.name)
        self.next_at = 0.0 if f.over else self.lit + (2.4 if task.kind == "say" else .9)
        if task.kind == "say":
            g.say(said)
        if f.over:
            self._finish()
        g.save()
        g.redraw()

    # -- рассказ и письмо ----------------------------------------------------------------
    def _told(self, text: str) -> None:
        task = self.flight.task
        mark = px_.judge(task, text)
        self.waiting = (task, text, mark)
        if not self.talk.connected():
            self._marked(None)
            return
        self.msg, self.color = _t("Орион читает ответ… Enter — не ждать"), CYAN
        self.game.redraw()
        prompt = px_.grade_prompt(task, text, planet_talk.STUDY[self.lang], LANGS[self.ui])
        self.ask_orion(prompt, lambda reply, key=self.waiting: self.waiting is key and self._marked(px_.read_grade(reply)))

    def _marked(self, grade: tuple[int, str] | None) -> None:
        """Оценка рассказа: код — содержание и объём, ИИ — язык."""
        task, text, mark = self.waiting
        self.waiting = None
        if grade:
            mark.language, mark.comment = grade
        self.log.append((task.prompt, "", text[:400], None, False))
        missing = [label for (label, _w), ok in zip(task.points, mark.points) if not ok]
        note = _t("пунктов {0} из {1}, слов {2}").format(sum(mark.points), len(mark.points), mark.words)
        if mark.language is not None:
            note += ", " + _t("язык {0} из 3").format(mark.language)
        self._pass(mark.score(), note, "")
        said = " ".join(x for x in (_t("Не хватило: {0}.").format("; ".join(missing)) if missing else "", mark.comment) if x)
        if said:
            self.orion = said
            self.verdict = said
            self.game.say_orion(said)
        if self.flight.over and said:
            self.orion += " " + self.result
        self.game.redraw()

    # -- апелляция: свободную фразу решает ИИ ---------------------------------------------
    def appeal_facts(self) -> tuple[str, str]:
        task = self.flight.task
        card = px_.card_text(task.text[5:], self.ui) if task.text.startswith("card:") else ""
        return "\n".join(x for x in (task.prompt, f"Собеседник: «{task.line}»" if task.line else "", f"Карточка: {card}" if card else "") if x), task.answer

    def appeal_won(self, said: str) -> None:
        f = self.flight
        f.misses, f.tries = max(0, f.misses - 1), self.rejected["tries"]
        self._pass(max(0, f.task.worth - max(self.helped, min(2, f.tries))), _t("решил Орион"), said)

    # -- ход листа ----------------------------------------------------------------------
    result = ""
    mood = ""                                   # как собеседник принял ответ: good, bad

    def _finish(self) -> None:
        g, f = self.game, self.flight
        self.stars, pct = f.stars(), f.percent()
        fuelled = px_.record(self.row, self.part, pct)
        self.result = (_t("Часть сдана: {0} %.") if self.stars else _t("Пока не сдано: {0} %. Можно повторить.")).format(pct)
        if fuelled and g.state["energy"] < pm.ENERGY_CAP:
            g.state["energy"] += 1
            self.result += " " + _t("{0} заправлен: плюс одна вылазка на планету.").format(g.name)
        if self.part == "test" and self.stars:
            self.result += " " + (_t("Тема закрыта!") if px_.closed(self.row) else _t("Следующая проверка: {0}.").format(self.row["due"]))
            self.result += " " + _t("Баллы предварительные: сертификат выдаёт только экзаменационный центр.")
        g.show_score()
        self.say_orion(self.result)

    def on_key(self, e) -> None:
        k, task = e.keysym, self.flight.task
        if self.waiting:
            if k in ("Return", "KP_Enter"):
                self._marked(None)
            return
        self.next_at = 0.0                      # пилот уже отвечает: задание вслух не нужно
        if task is not None:
            if task.kind == "choice" and (e.char or "") in tuple("123"[:len(task.options)]):
                self.submit(e.char)
                return
            if k == "Tab":                      # повторить реплику
                self.give_task()
                return
        super().on_key(e)

    def limit(self) -> int:
        return LONG if self.flight.task and self.flight.task.kind == "open" else super().limit()

    # -- рисунок ------------------------------------------------------------------------
    def title(self) -> str:
        topic = theme_name(self.theme)
        return f"{topic[0].upper()}{topic[1:]} · {part_name(self.part)}"

    def draw(self, w: int, h: int) -> None:
        """Корабль: беседа с Орионом; сверху справа — топливо, которое уходит терраформеру."""
        if self.mood == "good" and time.perf_counter() > self.lit + GLAD:
            self.mood = ""
        c, f = self.game.canvas, self.flight
        m, q, wide = px(14), px(6), px(230)
        c.create_rectangle(0, 0, w, h, fill="#060A12", outline="")
        # бак: доля набранных баллов, риска — порог сдачи
        x1, x2, y = w - m - wide, w - m, m + px(18)
        full = f.points / max(1, f.full)
        c.create_text(x1, m, text=_t("ТОПЛИВО {0} %").format(round(100 * full)), fill=CYAN, font=theme.font(10, True), anchor="nw")
        c.create_text(x2, m, text=f"{self.lang.upper()} · " + _t("задание {0} из {1}").format(min(f.i + 1, f.size), f.size), fill=MUTED, font=theme.font(10), anchor="ne")
        c.create_rectangle(x1, y, x2, y + px(14), fill="#0C0E12", outline=LINE)
        if full:
            c.create_rectangle(x1, y, x1 + wide * full, y + px(14), fill=GREEN if f.percent() >= px_.PASS else AMBER, outline="")
        gate = x1 + wide * px_.PASS / 100
        c.create_line(gate, y - px(3), gate, y + px(17), fill="#FFFFFF", width=px(2))
        # живая линия с Орионом
        face = px(54)
        text = m + face + px(12) if draw_face(c, "orion", m, m, face) else m + px(24)
        spot = (m + face, m + face) if text > m + face else (m + px(8), m + px(12))
        self._being_at = (*spot, 0)
        c.create_oval(spot[0] - q, spot[1] - q, spot[0] + q, spot[1] + q, fill=GREEN, outline=INK, tags="level")
        c.create_text(text, m, text=self.title(), fill="#FFFFFF", font=theme.font(16, True), anchor="nw")
        said = c.create_text(text, m + px(32), text=_t("ОРИОН: {0}").format(self.orion), fill="#BFF4FA", font=theme.font(11), anchor="nw", width=x1 - text - px(20))
        box = c.bbox(said)
        top = max(box[3], y + px(18), m + face) + px(10)
        c.create_rectangle(m, top, w - m, h - m, fill=PANEL, outline=LINE, width=px(1))
        pic = min(int(w * .27), int((h - top - m) * .8))       # с кем разговор
        at = draw_face(c, self.who, m, top, pic, self.mood)
        if at:
            c.create_rectangle(*at, outline=INK, width=px(3))
        c.create_text(m + pic / 2, top + pic + px(8), text=self.name, fill=AMBER, font=theme.font(13, True), anchor="n")
        c.create_text(m + pic / 2, top + pic + px(30), text=story.about(self.who, language()), fill=TEXT, font=theme.font(10), anchor="n", width=pic, justify="center")
        self.body(m + pic + px(10), w - m, top, h - m, [(*box, self.talk.toggle)])
        self.animate()

    def animate(self) -> None:
        self._poll()
        if self._being_at is None:
            return
        c, now = self.game.canvas, time.perf_counter()
        if self.mood == "good" and now > self.lit + GLAD:
            self.game.redraw()                  # порадовался — и дальше слушает
            return
        if self.next_at and now >= self.next_at:
            self.next_at = 0.0
            if not (self.asr and self.asr.listening):
                self.give_task()
        x, y, _ = self._being_at                # огонёк линии растёт, когда микрофон слышит пилота
        q = px(6) + px(10) * min(1.0, self.level)
        c.coords("level", x - q, y - q, x + q, y + q)
        c.itemconfigure("level", fill=CYAN if self.asr and self.asr.listening else GREEN)

    def body(self, left: int, right: int, top: int, bottom: int, chips: list) -> None:
        """Задание и ответ."""
        c, g, task = self.game.canvas, self.game, self.flight.task
        cx, room = (left + right) / 2, right - left - px(40)

        def text(y, s, fill=TEXT, pt=11, bold=False, x=cx, anchor="n", **kw):
            it = c.create_text(x, y, text=s, fill=fill, font=theme.font(pt, bold), anchor=anchor, width=kw.pop("width", room), **kw)
            return c.bbox(it)[3]

        def fit(s: str, big: int) -> int:
            while big > 8 and theme_font(root=c, font=theme.font(big, True)).measure(s) > room:
                big -= 1
            return big
        if task is None:
            y = text(top + (bottom - top) * .28, "★" * self.stars + "☆" * (3 - self.stars), AMBER, 20, True)
            y = text(y, self.result, "#FFFFFF" if self.stars else AMBER, 13, True, justify="center")
            text(y + px(4), _t("Enter — к теме") + " · " + _t("F4 — разобрать с Орионом"), MUTED, 10)
            g.spots.append((left, top, right, bottom, g.after_flight))
            g.spots += chips
            return
        y = top + px(16)
        if task.text.startswith("card:"):
            y = text(y, px_.card_text(task.text[5:], self.ui), "#C9B27A", 11, justify="center") + px(14)
        elif task.text:
            y = text(y, task.text, "#F4EBDD", 13, justify="center") + px(16)
        if task.line:
            shown = f"{self.name}: 🔊 " + _t("Tab — послушать ещё раз") if task.hidden and self.flight.tries < 2 else self._voice(task, task.line)
            y = text(y, shown, CYAN, fit(shown, 16), True) + px(10)
        said = task.prompt if task.line else _t("ОРИОН: {0}").format(self.asked()) if task.kind != "choice" else task.prompt
        y = text(y, said, "#FFFFFF" if task.line or task.kind == "choice" else CYAN, fit(said, 16), True) + px(12)
        if task.kind == "choice":
            for i, option in enumerate(task.options):
                y0 = y
                y = text(y, f"{i + 1}. {option}", GREEN if self.hint() == option else TEXT, fit(option, 14), justify="center") + px(8)
                chips.append((cx - room / 2, y0, cx + room / 2, y, lambda n=i: self.submit(str(n + 1))))
            line = self.msg or _t("Нажмите цифру ответа")
        elif task.kind == "open":
            low = " · ".join(label for label, _w in task.points)
            y = text(y, low, "#C9B27A", 10, justify="center") + px(6)
            n = len(px_.plain_words(self.buf))
            text(y, (self.buf or "") + "▏", AMBER, 11 if len(self.buf) < 260 else 9, x=cx - room / 2, anchor="nw")
            line = self.msg or _t("слов {0} из {1} · F2 — диктовать фразами · Enter — сдать").format(n, task.minimum)
        else:
            hint = self.hint()
            body = f"{self.buf}▏" if self.buf else hint or _t("Ответьте на изучаемом языке: {0}").format(self.lang.upper())
            y = text(y, body, AMBER if self.buf else CYAN if hint else MUTED, fit(body, 16) if self.buf or hint else 11, True)
            line = self.msg or _t("Пробел — сказать · буквы — набрать · F3 — подсказка · Tab — повторить · F4 — Орион")
            g.spots.append((cx - room / 2, top, cx + room / 2, bottom, self.listen))
        if task.kind != "open":                 # что уже сказано: снизу вверх, сколько поместится
            low = bottom - px(36)
            for orion, pilot in reversed(self.chat):
                it = c.create_text(left + px(16), low, text=orion + "\n" + _t("ПИЛОТ: {0}").format(pilot), fill=MUTED, font=theme.font(10),
                                   anchor="sw", width=right - left - px(32))
                if c.bbox(it)[1] < y + px(14):
                    c.delete(it)
                    break
                low = c.bbox(it)[1] - px(6)
        c.create_text(cx, bottom - px(8), text=line, fill=self.color if self.msg else MUTED, font=theme.font(10), anchor="s", width=room, justify="center")
        if self.msg and self.rejected and self.talk.connected():
            chips.append((cx - room / 2, bottom - px(28), cx + room / 2, bottom, self.appeal))
        g.spots += chips
