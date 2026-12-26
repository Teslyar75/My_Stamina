"""Экран «ЗАДАНИЯ»: доска ученика, выполнение, свои группы. Кабинет учителя — teacher_page.py."""
from __future__ import annotations

import datetime as dt
import tkinter as tk
from pathlib import Path
from types import SimpleNamespace

from stamina import homework, pilots
from stamina.english.ui import Bar, Flow, L, ScrollFrame, entry
from stamina.hud import HudButton, HudPanel
from stamina.i18n import t as _t
from stamina.mobile_module import service
from stamina.progress_mark import ProgressMark
from stamina.theme import AMBER, BG, CYAN, GREEN, LINE, MUTED, PANEL, RED, TEXT, px

LANGS = {"en": _t("Английский"), "de": _t("Немецкий"), "fr": _t("Французский"), "es": _t("Испанский"),
         "it": _t("Итальянский")}
STATES = {"new": (_t("Не начато"), MUTED), "progress": (_t("В работе"), CYAN), "overdue": (_t("Просрочено"), RED),
          "returned": (_t("Возвращено"), AMBER), "done": (_t("Сдано"), GREEN), "accepted": (_t("Принято"), GREEN)}
ASK = {"word": _t("Напишите это слово по переводу"), "sentence": _t("Напишите это предложение по переводу"),
       "verb": _t("Напишите вторую и третью формы глагола"), "lesson": _t("Ответьте на все вопросы урока"),
       "say": _t("Этот пункт выполняют вслух")}
ERRORS = {"bad_code": _t("Код не подходит или уже истёк. Возьмите на сайте новый."),
          "own_group": _t("Это ваша собственная группа."), "no_students": _t("В группе некому выдать задание."),
          "not_done": _t("Ученик ещё не сдал это задание."), "sign_in": _t("Войдите в аккаунт: Настройки → «Экипаж».")}


def why(exc: Exception) -> str:
    return ERRORS.get(getattr(exc, "code", ""), _t("Не получилось. Проверьте связь и повторите."))


def day(text: str) -> str:
    """«2026-05-01» или время сервера → «01.05» по местному времени."""
    try:
        if len(text) == 10:
            return dt.date.fromisoformat(text).strftime("%d.%m")
        return dt.datetime.fromisoformat(text.replace("Z", "+00:00")).astimezone().strftime("%d.%m %H:%M")
    except ValueError:
        return text


class Desk(tk.Frame):
    """Страница, которая берёт данные у сервера. Ответ приходит — рисует, если её ещё не закрыли."""

    def __init__(self, master, app) -> None:
        super().__init__(master, bg=BG)
        self.app, self.net = app, service.SyncService(app)
        self._turn = 0                         # каждый новый вид: ответы прежнего уже не нужны
        self.sf = ScrollFrame(self, bg=BG)
        self.sf.pack(fill=tk.BOTH, expand=True)
        self.box = self.sf.inner

    # -- сеть
    def call(self, work, done, fail=None) -> None:
        """`work(call)` — в фоне; `done(ответ)` — на экране, пока он тот же."""
        cur, turn = self.net.pilot(), self._turn
        if cur is None:
            return
        pilot, folder = cur

        def ready(res, exc) -> None:
            if turn != self._turn or not self.winfo_exists():
                return
            if exc is None:
                done(res)
            else:
                (fail or self.failed)(exc)

        service.run(self.app, lambda: work(
            lambda method, body, path: self.net.call(pilot, folder, method, body, path)), ready)

    def api(self, method: str, path: str, body: dict | None, done, fail=None) -> None:
        self.call(lambda call: call(method, body, path), done, fail)

    def failed(self, exc: Exception) -> None:
        self.say(why(exc), RED)

    # -- вид
    def clear(self) -> None:
        self._turn += 1
        for w in self.box.winfo_children():
            w.destroy()
        self.msg = L(self.box, "", size=10, bg=BG, bold=True, anchor="w")
        self.sf.top()

    def say(self, text: str, color: str | None = None) -> None:
        self.msg.configure(text=text, fg=color or GREEN)
        if text and not self.msg.winfo_manager():
            first = next((w for w in self.box.winfo_children() if w is not self.msg and w.winfo_manager()), None)
            self.msg.pack(fill=tk.X, padx=px(10), pady=px(4), **({"before": first} if first else {}))
        elif not text:
            self.msg.pack_forget()
        if color in (RED, AMBER):
            self.sf.top()                      # строка наверху, а форма длинная

    def loading(self) -> None:
        self.clear()
        self.say(_t("Загрузка…"), MUTED)

    def head(self, title: str, back=None, sub: str = "") -> Flow:
        row = Flow(self.box, gap=8, bg=BG)
        row.pack(fill=tk.X, padx=px(6), pady=px(4))
        if back is not None:
            row.add(HudButton(row, "← " + _t("НАЗАД"), back, height=32))
        row.add(L(row, title, size=14, bold=True, bg=BG))
        if sub:
            row.add(L(row, sub, fg=MUTED, size=10, bg=BG))
        return row

    def panel(self, title: str, accent: str | None = None) -> tk.Misc:
        p = HudPanel(self.box, title.upper(), accent=accent)
        p.pack(fill=tk.X, padx=px(4), pady=px(4))
        return p.body


def text(master, value: str, **kw) -> tk.Label:
    """Подпись, которая переносится по ширине окна."""
    w = L(master, value, anchor="w", justify="left", **kw)
    w.pack(fill=tk.X, pady=px(1))
    w.bind("<Configure>", lambda e: w.configure(wraplength=max(px(80), e.width - px(4))), add="+")
    return w


def line(master, left: str, right: str = "", command=None, color: str | None = None) -> tk.Frame:
    """Строка списка: слева название (нажимается), справа — как дела."""
    f = tk.Frame(master, bg=PANEL)
    f.pack(fill=tk.X, pady=px(1))
    if right:
        L(f, right, fg=color or MUTED, size=9).pack(side=tk.RIGHT, padx=(px(8), 0))
    if command is None:
        text(f, left, size=10)
    else:
        HudButton(f, left, command, height=26, font_size=9).pack(side=tk.LEFT)
    tk.Frame(master, bg=LINE, height=1).pack(fill=tk.X)
    return f


def state(master, task: dict) -> tk.Label:
    name, color = STATES.get(task["state"], (task["state"], MUTED))
    return L(master, name + (", " + _t("позже срока") if task.get("late") else ""), fg=color, size=10, bold=True)


# ----------------------------------------------------------------- доска ученика
class Board(Desk):
    def __init__(self, master, app, on_change=None) -> None:
        super().__init__(master, app)
        self.on_change = on_change or (lambda **_kw: None)
        self.task: dict | None = None

    @property
    def folder(self) -> Path:
        return Path(pilots.active_dir())

    def refresh(self) -> None:
        """Сразу — копия с диска, затем свежее с сервера."""
        self.task = None
        self.draw()
        folder = self.folder

        def work(call):
            homework.exchange(folder, call)
            mine = call("GET", None, "/api/teacher/mine")["groups"]
            try:
                call("GET", None, "/api/teacher/groups")
                return mine, True
            except service.SyncError as exc:
                if exc.status != 403:
                    raise
                return mine, False

        def done(res) -> None:
            self.draw(res[0])
            self.on_change(teacher=res[1])

        self.call(work, done, self._offline)

    def _offline(self, exc: Exception) -> None:
        if getattr(exc, "status", 0) in (401, 403) or getattr(exc, "code", "") == "sign_in":
            self.say(ERRORS["sign_in"], AMBER)
        elif not homework.load(self.folder)["at"]:
            self.say(_t("Чтобы получать задания, войдите в аккаунт и вступите в группу по коду учителя."), MUTED)
        else:
            self.say(_t("Нет связи с сервером. Можно работать: ответы уйдут, когда она появится."), AMBER)

    def draw(self, groups: list[dict] | None = None) -> None:
        self.clear()
        rows = homework.tasks(self.folder)
        todo = [t for t in rows if t["state"] not in homework.CLOSED]
        rank = {"overdue": 0, "returned": 1}
        todo.sort(key=lambda t: (rank.get(t["state"], 2), t["deadline"] or "9999"))
        n = homework.waiting(self.folder)
        p = self.panel(_t("Нужно сделать"), AMBER if todo else None)
        if n:
            text(p, _t("Ждут отправки: {0}. Отправим, когда появится связь.").format(n), fg=AMBER, size=9)
        for t in todo:
            self._card(p, t)
        if not todo:
            text(p, _t("Заданий пока нет. Когда учитель выдаст задание, оно появится здесь."), fg=MUTED)
        closed = [t for t in rows if t["state"] in homework.CLOSED]
        if closed:
            p = self.panel(_t("Сданные"))
            for t in closed:
                self._card(p, t)
        if groups is not None:
            self._groups(groups)
        self.on_change()

    def _card(self, p, t: dict) -> None:
        f = tk.Frame(p, bg=PANEL)
        f.pack(fill=tk.X, pady=px(3))
        if t["state"] not in homework.CLOSED and t.get("exercises") and not all(i["ready"] for i in t["items"]):
            begun = any(i["attempts"] or i["waiting"] for i in t["items"])
            HudButton(f, _t("ПРОДОЛЖИТЬ") if begun else _t("НАЧАТЬ"), lambda: self.open(t), color=AMBER,
                      height=32).pack(side=tk.RIGHT, padx=(px(8), 0))
        text(f, t["title"], size=11, bold=True)
        exam = t.get("kind") == "check"
        who = _t("Своё задание") if t["role"] == "own" else t.get("teacher") or ""
        text(f, " · ".join(x for x in (_t("Срез") if exam else "", LANGS.get(t["lang"], t["lang"]), who, t.get("group") or "") if x), fg=MUTED, size=9)
        if t.get("note"):
            text(f, t["note"], size=10)
        if t.get("review_note"):
            text(f, _t("Замечание учителя: {0}").format(t["review_note"]), fg=AMBER)
        row = tk.Frame(f, bg=PANEL)
        row.pack(fill=tk.X)
        state(row, t).pack(side=tk.LEFT)
        ready = sum(1 for i in t["items"] if i["ready"])
        info = _t("Сделано {0} из {1}").format(max(ready, t["done_items"]), len(t["items"]))
        if exam and t["state"] in homework.CLOSED:
            info += " · " + _t("Результат {0}%").format(t.get("result") or 0)
        if t.get("deadline"):
            info += " · " + _t("Срок: {0}").format(day(t["deadline"]))
        L(row, " · " + info, size=10).pack(side=tk.LEFT)
        if t["items"]:
            mark = ProgressMark(row, short=True, width=110)
            mark.set(max(ready, t["done_items"]), len(t["items"]))
            mark.pack(side=tk.LEFT, padx=px(8))
        tk.Frame(p, bg=LINE, height=1).pack(fill=tk.X)

    # -- группы, где я ученик
    def _groups(self, groups: list[dict]) -> None:
        p = self.panel(_t("Мои группы"))
        for g in groups:
            f = tk.Frame(p, bg=PANEL)
            f.pack(fill=tk.X, pady=px(2))
            HudButton(f, _t("ВЫЙТИ ИЗ ГРУППЫ"), lambda g=g: self._act(f"groups/{g['id']}/leave"), color=MUTED,
                      height=26, font_size=8).pack(side=tk.RIGHT)
            L(f, g["name"], size=11, bold=True).pack(side=tk.LEFT)
            L(f, "  " + _t("Учитель") + ": " + g["teacher"], fg=MUTED, size=10).pack(side=tk.LEFT)
            on = bool(g.get("share_activity"))
            HudButton(p, ("☑ " if on else "☐ ") + _t("Показывать учителю мои занятия вне заданий"),
                      lambda g=g, on=on: self._act(f"groups/{g['id']}/share", {"on": not on}),
                      color=GREEN if on else MUTED, height=28, font_size=9).pack(anchor="w", pady=px(2))
        if groups:
            text(p, _t("Учитель увидит разделы, число ответов и время. Тексты, книги, фотографии и переписку он не "
                       "видит никогда."), fg=MUTED, size=9)
        row = tk.Frame(p, bg=PANEL)
        row.pack(anchor="w", pady=px(4))
        L(row, _t("Код группы"), fg=MUTED, size=10).pack(side=tk.LEFT)
        self.code = entry(row, width=14, size=12, mono=True)
        self.code.pack(side=tk.LEFT, padx=px(8))
        self.code.bind("<Return>", lambda _e: self._look() or "break")
        HudButton(row, _t("ВСТУПИТЬ"), self._look, height=30).pack(side=tk.LEFT)
        self.ask = tk.Frame(p, bg=PANEL)

    def _act(self, path: str, body: dict | None = None) -> None:
        self.api("POST", "/api/teacher/" + path, body or {}, lambda _r: self.refresh())

    def _look(self) -> None:
        code = self.code.get().strip()
        if code:
            self.api("POST", "/api/teacher/join", {"code": code}, lambda g: self._agree(code, g))

    def _agree(self, code: str, g: dict) -> None:
        self.say("")
        for w in self.ask.winfo_children():
            w.destroy()
        self.ask.pack(fill=tk.X)
        text(self.ask, _t("Группа «{0}», учитель {1}. Учитель сможет давать вам задания и видеть, как вы их выполнили. "
                          "Ваши тексты, книги, фотографии и переписку он не увидит.").format(g["name"], g["teacher"]))
        HudButton(self.ask, _t("ВСТУПИТЬ"), lambda: self._act("join", {"code": code, "agree": True}), color=AMBER,
                  height=32).pack(anchor="w")

    # -- выполнение
    def open(self, task: dict) -> None:
        self.task, self.at = task, homework.next_item(task["items"], -1)
        self.show_item()

    def show_item(self) -> None:
        self.clear()
        t = self.task
        self.fields, self.ex, self.result, self.sending = {}, None, None, False
        self.head(t["title"], self.refresh, _t("Сделано {0} из {1}").format(
            sum(1 for i in t["items"] if i["ready"]), len(t["items"])))
        bar = Bar(self.box, color=GREEN, height=6)
        bar.pack(fill=tk.X, padx=px(8))
        bar.set(sum(1 for i in t["items"] if i["ready"]) / max(1, len(t["items"])))
        if self.at < 0:
            if any(i["waiting"] for i in t["items"]):
                self.say(_t("Всё сделано. Ответы уйдут учителю, когда появится связь."), AMBER)
            else:
                self.say(_t("Задание выполнено.") if t["role"] == "own"
                         else _t("Задание сдано. Учитель увидит его в своём кабинете."))
            return
        item = t["items"][self.at]
        ex = self.ex = next(x for x in t["exercises"] if x["key"] == item["key"])
        kind = ex["kind"]
        p = self.form = self.panel(ASK[kind])
        prompt = (ex["translation"] or ex["label"]) if kind in ("word", "sentence") else ex["label"]
        text(p, prompt, size=16, bold=True)
        if kind in ("verb", "say") and ex["translation"]:
            text(p, ex["translation"], fg=MUTED)
        self.hint = tk.Frame(p, bg=PANEL)
        self.hint.pack(fill=tk.X)
        if kind == "lesson":
            for n, d in enumerate(ex["drills"], 1):
                self._field(p, d["id"], f"{n}. {d['q']}", d["options"])
        elif kind == "verb":
            self._field(p, "v2", _t("Вторая форма"))
            self._field(p, "v3", _t("Третья форма"))
        elif kind != "say":
            self._field(p, "text", _t("Ваш ответ"))
        self.verdict = tk.Frame(p, bg=PANEL)
        self.verdict.pack(fill=tk.X)
        self.row = tk.Frame(p, bg=PANEL)
        self.row.pack(fill=tk.X, pady=px(6))
        if kind != "say":
            HudButton(self.row, _t("ПРОВЕРИТЬ"), self.submit, color=AMBER, height=36).pack(side=tk.LEFT)
        if kind not in ("lesson", "say") and not ex.get("exam"):
            HudButton(self.row, _t("ПОКАЗАТЬ ОТВЕТ"), self.show_hint, height=36).pack(side=tk.LEFT, padx=px(6))
        if kind == "say" or (kind != "lesson" and not ex.get("exam")):
            self._mic(ex)
        first = next((w for w in self.fields.values() if isinstance(w, tk.Entry)), None)
        if first is not None:
            first.focus_set()

    def _field(self, p, name: str, label: str, options: list[str] | None = None) -> None:
        text(p, label, size=11)
        if options:
            var = tk.StringVar(self, "")
            row = Flow(p, gap=4, bg=PANEL)
            row.pack(fill=tk.X)
            buttons: list[HudButton] = []

            def choose(value: str) -> None:
                if self.result is None:
                    var.set(value)
                    for b, o in zip(buttons, options):
                        b.set_active(o == value)

            for o in options:
                buttons.append(HudButton(row, o, lambda o=o: choose(o), height=30))
                row.add(buttons[-1])
            self.fields[name] = var
            return
        e = entry(p, width=44, size=13)
        e.pack(anchor="w", pady=(0, px(4)), ipady=px(3))
        e.bind("<Return>", lambda _e: self._enter() or "break")
        e.bind("<Tab>", lambda _e: self._step(e) or "break")
        self.fields[name] = e

    def _step(self, cur) -> None:
        """Tab — к следующему полю урока, а не в главное меню."""
        rows = [w for w in self.fields.values() if isinstance(w, tk.Entry)]
        rows[(rows.index(cur) + 1) % len(rows)].focus_set()

    def _enter(self) -> None:
        empty = next((w for w in self.fields.values() if isinstance(w, tk.Entry) and not w.get().strip()), None)
        empty.focus_set() if empty is not None else self.submit()

    def show_hint(self) -> None:
        if self.hint.winfo_children() or self.result is not None:
            return
        ex = self.ex
        title = f"{ex['label']} — {ex['v2']} — {ex['v3']}" if ex["kind"] == "verb" else ex["label"]
        text(self.hint, f"{title}   {ex.get('ipa') or ''}".strip(), fg=AMBER, size=13, bold=True)
        for s in ex.get("sentences") or []:
            text(self.hint, f"{s['en']}   {s['ru']}", fg=MUTED, size=9)
        self._ctx().audio_button(self.hint, "🔊 " + _t("ПОСЛУШАТЬ"), lambda: ex["label"], height=28,
                                 font_size=9).pack(anchor="w")

    def submit(self) -> None:
        answers = {k: w.get().strip() for k, w in self.fields.items()}
        if self.result is not None or self.sending or not answers or not all(answers.values()):
            return
        verdict = homework.check(self.ex, answers)
        self._send(verdict, answers=answers, ok=verdict[0] if verdict else None)

    def _send(self, verdict, **answer) -> None:
        self.sending = True
        folder, task, key = self.folder, self.task, self.ex["key"]
        try:
            eid = homework.put(folder, task["id"], key, **answer)
        except OSError:
            self.sending = False
            self.say(_t("Ответ не записался: проверьте место на диске."), RED)
            return
        self.call(lambda call: homework.flush(folder, call).get(eid) or {}, self._answered,
                  lambda _exc: self._answered({"parts": verdict[1] if verdict else [], "kept": True,
                                               "counted": answer.get("ok")}))

    def _answered(self, r: dict) -> None:
        self.sending, self.result = False, r
        fresh = next((t for t in homework.tasks(self.folder) if t["id"] == self.task["id"]), None)
        if fresh is not None:
            self.task = {**fresh, "exercises": fresh.get("exercises") or self.task["exercises"]}
        for w in self.fields.values():
            if isinstance(w, tk.Entry):
                w.configure(state="disabled", disabledbackground=PANEL, disabledforeground=TEXT)
        exam = bool(self.ex.get("exam"))        # срез: верно или нет, ученик узнаёт в конце
        v, parts = self.verdict, [] if exam else r.get("parts") or []
        names = {d["id"]: n for n, d in enumerate(self.ex.get("drills") or [], 1)}
        for part in parts:
            n = f"{names[part['id']]}. " if part["id"] in names else ""
            if part["ok"]:
                if len(parts) < 3:
                    text(v, _t("Верно"), fg=GREEN, bold=True)
                continue
            text(v, n + _t("Неверно. Правильный ответ: {0}").format(part["answer"]) + (
                f"  ({part['why']})" if part.get("why") else ""), fg=RED)
        if len(parts) > 2:
            text(v, _t("Верно {0} из {1}. Для зачёта нужно 80%.").format(sum(p["ok"] for p in parts), len(parts)),
                 fg=GREEN if r.get("counted") else RED, bold=True)
        if not r:
            text(v, _t("Этого пункта в задании больше нет: учитель изменил или удалил его."), fg=AMBER)
        elif r.get("kept"):
            text(v, _t("Ответ записан и уйдёт, когда появится связь.") if parts or r["counted"] is not None
                 else _t("Ответ записан. Проверим, когда появится связь."), fg=AMBER)
        elif exam:
            text(v, _t("Ответ принят. Результат увидите в конце."), fg=MUTED)
        else:
            text(v, (f"{r['score']}% · " if not parts else "") + _t("Зачтено {0} из {1}").format(
                min(r["good"], r["goal"]), r["goal"]), fg=GREEN if r["counted"] else MUTED)
        for w in self.row.winfo_children():
            w.destroy()
        b = HudButton(self.row, _t("ДАЛЬШЕ"), self.go, color=AMBER, height=36)
        b.pack(side=tk.LEFT)
        b.focus_set()
        self.on_change()

    def go(self) -> None:
        self.at = homework.next_item(self.task["items"], self.at)
        self.show_item()

    # -- вслух
    def _ctx(self):
        """Озвучка и распознавание языка задания — те же, что в разделе «Языки»."""
        from stamina.languages.ctx import LangCtx
        lang = self.ex["lang"]
        return LangCtx(SimpleNamespace(settings={"asr": True, "self_assess": False}), self._asr(lang),
                       SimpleNamespace(status=self.app.set_status), lang,
                       lambda why: self.after(0, lambda: self.app.set_status(why, AMBER)))

    def _asr(self, lang: str):
        if lang != "en":
            from stamina.languages import speech
            return speech.asr_for(lang)
        ctx = getattr(self.app.screens.get("english"), "ctx", None)
        if ctx is not None:
            return ctx.asr                         # модель уже в памяти: вторую не грузим
        if not hasattr(self, "_en"):
            from stamina.english.asr import ASR
            self._en = ASR()
        return self._en

    def _mic(self, ex: dict) -> None:
        from stamina.english.mic import MicPanel
        if ex["kind"] != "say":
            text(self.form, _t("Или скажите вслух"), bold=True)

        def heard(alts, _self) -> None:
            if not alts or self.result is not None or self.sending:
                return
            from stamina.english.textutil import score_sentence, score_word
            many = " " in ex["label"].strip()
            score = max(score_sentence(ex["label"], a)[0] for a in alts) if many else score_word(ex["label"], alts)
            self._send(None, score=score, ok=score >= 80)

        self.mic = MicPanel(self.form, self._ctx(), heard, bg=PANEL, compact=True)
        self.mic.pack(anchor="w")
        text(self.form, _t("Произношение оценивает ваше устройство. Учитель увидит пометку об этом."), fg=MUTED, size=8)


# ------------------------------------------------------------------------ экран
class HomeworkScreen(tk.Frame):
    def __init__(self, master, app) -> None:
        super().__init__(master, bg=BG)
        self.app = app
        top = Flow(self, gap=8, bg=BG)
        top.pack(fill=tk.X, padx=px(14), pady=(px(10), px(4)))
        top.add(L(top, _t("ЗАДАНИЯ"), size=16, bold=True, bg=BG))
        self.tabs = {"board": HudButton(top, _t("МОИ ЗАДАНИЯ"), lambda: self.tab("board"), height=34),
                     "teach": HudButton(top, _t("УЧИТЕЛЬ"), lambda: self.tab("teach"), height=34)}
        for b in self.tabs.values():
            top.add(b)
        top.add(HudButton(top, _t("← НАЗАД  ESC"), self.back, height=34))
        self.top, self._teacher = top, False       # вкладка учителя — только учителю
        self._show_teach(False)
        self.board = Board(self, app, self.count)
        self.teach = None
        self.page = ""

    def _show_teach(self, on: bool) -> None:
        self.tabs["teach"]._flow_shown = on
        self.top.relayout(self.top.winfo_width(), force=True)

    def tab(self, name: str) -> None:
        self.page = name
        if name == "teach" and self.teach is None:
            from stamina.teacher_page import Cabinet
            self.teach = Cabinet(self, self.app)
        for n, w in (("board", self.board), ("teach", self.teach)):
            self.tabs[n].set_active(n == name)
            if w is not None:
                w.pack_forget()
        now = self.board if name == "board" else self.teach
        now.pack(fill=tk.BOTH, expand=True, padx=px(10), pady=(px(4), px(10)))
        now.refresh()

    def count(self, teacher: bool | None = None) -> None:
        if teacher is not None and teacher != self._teacher:
            self._teacher = teacher
            self._show_teach(teacher)
        n = homework.open_count(Path(pilots.active_dir()))
        self.tabs["board"].set_text(_t("МОИ ЗАДАНИЯ") + (f" ({n})" if n else ""))

    def refresh(self) -> None:
        self.tab(self.page or "board")

    def news(self) -> None:
        """Пришло новое задание, а доска открыта: показать, не прерывая начатого."""
        if self.page == "board" and self.board.task is None:
            self.board.refresh()

    def back(self) -> None:
        self.app.show("log")

    def on_key(self, e) -> None:
        if e.keysym != "Escape":
            return
        if self.page == "board" and self.board.task is not None:
            self.board.refresh()
        elif not (self.page == "teach" and self.teach.step_back()):
            self.back()
