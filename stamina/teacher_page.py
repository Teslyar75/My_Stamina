"""Кабинет учителя: «Требуют внимания», группы, выдача, ученик, проверка. Всё считает сервер.

Веб-аналог — frontend/src/teacher/. Письма-сводки настраиваются на сайте.
"""
from __future__ import annotations

import datetime as dt
import tkinter as tk
from tkinter import messagebox
from urllib.parse import urlencode

from stamina.english.ui import Flow, L, entry
from stamina.homework_page import LANGS, STATES, Desk, day, line, state, text, why
from stamina.hud import HudButton
from stamina.i18n import t as _t
from stamina.theme import AMBER, BG, BG2, CYAN, GREEN, LINE, LINE_HI, MUTED, PANEL, RED, TEXT, font, px

API = "/api/teacher/"
KINDS = {"overdue": (_t("Просрочено"), RED), "soon": (_t("Срок сегодня или завтра"), AMBER),
         "stuck": (_t("Застряли"), AMBER), "idle": (_t("Не начато"), CYAN), "review": (_t("Ждут проверки"), GREEN)}
EVENTS = {"assigned": _t("Выдано"), "started": _t("Начато"), "completed": _t("Сдано"), "returned": _t("Возвращено"),
          "accepted": _t("Принято")}
SECTIONS = {"typing": _t("Набор текста"), "speaking": _t("Произношение"), "words": _t("Слова"),
            "grammar": _t("Грамматика"), "reading": _t("Чтение"), "drills": _t("Тренажёры"), "other": _t("Другое")}
SECTION_OF = {"typing": "typing", "speaking": "speaking", "speech": "speaking", "review": "words", "warehouse": "words",
              "practice": "words", "phrasal": "words", "formation": "words", "verbs": "words", "word": "words",
              "grammar": "grammar", "speedread": "reading", "reading": "reading", "book": "reading", "drills": "drills",
              "path": "drills", "dictation": "drills", "gender": "drills", "sounds": "drills", "meaning": "drills",
              "shadow": "speaking"}
LEVELS = ("", "A1", "A2", "B1", "B2", "C1", "C2")
WORKS = {"homework": _t("Домашнее задание"), "check": _t("Срез")}
COLUMNS = 5                          # столько заданий видно в таблице сразу


def parse_day(value: str) -> str:
    """«31.12.2026», «31.12» или «2026-12-31» → ISO. Пусто — без срока. Иначе ValueError."""
    value = value.strip()
    if not value:
        return ""
    if "-" in value:
        return dt.date.fromisoformat(value).isoformat()
    d, m, *y = value.strip(".").split(".")
    today = dt.date.today()
    if y:
        return dt.date(int(y[0]) + (2000 if len(y[0]) == 2 else 0), int(m), int(d)).isoformat()
    day_ = dt.date(today.year, int(m), int(d))
    return (day_ if day_ >= today else day_.replace(year=today.year + 1)).isoformat()


def in_days(n: int) -> str:
    return (dt.date.today() + dt.timedelta(days=n)).strftime("%d.%m.%Y")


def long_day(iso: str) -> str:
    return ".".join(reversed(iso.split("-"))) if iso else ""


def note_box(master, height: int = 2) -> tk.Text:
    return tk.Text(master, height=height, bg=BG2, fg=TEXT, insertbackground=CYAN, relief="flat", font=font(11),
                   highlightthickness=1, highlightbackground=LINE_HI, highlightcolor=AMBER, wrap="word")


class Cabinet(Desk):
    def __init__(self, master, app) -> None:
        super().__init__(master, app)
        self._back: list = []                  # куда вернуться: вид за видом
        self._view = self.attention

    # -- переходы
    def refresh(self) -> None:
        self._back.clear()
        self.attention()

    def go(self, view, *args) -> None:
        self._back.append(self._view)
        self._open(lambda: view(*args))

    def _open(self, view) -> None:
        self._view = view
        view()

    def step_back(self) -> bool:
        if not self._back:
            return False
        self._open(self._back.pop())
        return True

    def reload(self) -> None:
        self._view()

    def _tabs(self, active: str) -> None:
        row = Flow(self.box, gap=6, bg=BG)
        row.pack(fill=tk.X, padx=px(6), pady=px(4))
        for key, title, view in (("attention", _t("ТРЕБУЮТ ВНИМАНИЯ"), self.attention), ("groups", _t("ГРУППЫ"), self.groups)):
            row.add(HudButton(row, title, lambda v=view: (self._back.clear(), self._open(v)), height=32, active=key == active))

    def failed(self, exc: Exception) -> None:
        if getattr(exc, "status", 0) == 403:
            self.say(_t("Кабинет открыт учителям. Права выдаёт владелец сервера."), AMBER)
        else:
            self.say(why(exc), RED)

    # -- «Требуют внимания»
    def attention(self) -> None:
        self.loading()
        self._view = self.attention
        self.call(lambda call: (call("GET", None, API + "attention"), call("GET", None, API + "groups")["groups"]),
                  lambda r: self._attention(*r))

    def _attention(self, data: dict, groups: list[dict]) -> None:
        self.clear()
        self._tabs("attention")
        shown = [k for k in KINDS if data["counts"].get(k)]
        if not shown:
            self.say(_t("Никому не нужна помощь: всё идёт по плану.") if groups
                     else _t("Создайте группу и дайте ученикам её код."))
        for kind in shown:
            title, color = KINDS[kind]
            p = self.panel(f"{title}: {data['counts'][kind]}", color)
            for s in (x for x in data["signals"] if x["kind"] == kind):
                right = (_t("«{0}», попыток: {1}").format(s["item"], s["attempts"]) if s["item"]
                         else _t("Срок: {0}").format(day(s["task"]["deadline"])) if s["task"]["deadline"] else "")
                f = line(p, s["student"]["name"], right, lambda s=s: self.go(self.student, s["student"]["id"]))
                HudButton(f, s["task"]["title"], lambda s=s: self.go(self.task, s["task"]["id"]), height=26,
                          font_size=9, color=color).pack(side=tk.LEFT, padx=px(6))

    # -- группы
    def groups(self) -> None:
        self.loading()
        self._view = self.groups
        self.api("GET", API + "groups", None, lambda r: self._groups(r["groups"]))

    def _groups(self, rows: list[dict]) -> None:
        self.clear()
        self._tabs("groups")
        p = self.panel(_t("Группы"))
        for g in rows:
            f = line(p, g["name"], _t("Учеников: {0}").format(g["student_count"]), lambda g=g: self.go(self.group, g["id"]))
            L(f, g.get("join_code") or "", fg=AMBER, size=12, bold=True, mono=True).pack(side=tk.LEFT, padx=px(12))
        text(p, _t("Ученик вводит код в разделе «Аккаунт» на сайте или в «Мои задания» в программе и сам соглашается "
                   "вступить."), fg=MUTED, size=9)
        row = tk.Frame(p, bg=PANEL)
        row.pack(anchor="w", pady=px(6))
        L(row, _t("Название новой группы"), fg=MUTED, size=10).pack(side=tk.LEFT)
        name = entry(row, width=24, size=12)
        name.pack(side=tk.LEFT, padx=px(8))

        def create() -> None:
            title = name.get().strip()[:128]
            if title:
                self.call(lambda call: self._made(call, title), lambda gid: self.go(self.group, gid))

        name.bind("<Return>", lambda _e: create() or "break")
        HudButton(row, _t("СОЗДАТЬ"), create, height=32).pack(side=tk.LEFT)

    @staticmethod
    def _made(call, title: str) -> int:
        gid = call("POST", {"name": title}, API + "groups")["id"]
        call("POST", {}, f"{API}groups/{gid}/code")
        return gid

    def group(self, gid: int, note: str = "") -> None:
        self.loading()
        self.api("GET", f"{API}groups/{gid}/table", None, lambda t: self._group(t, note))
        self._view = lambda: self.group(gid)

    def _group(self, t: dict, note: str = "", first: int = 0) -> None:
        self.clear()
        gid = t["id"]
        row = self.head(t["name"], self.step_back)
        code = L(row, t["join_code"], fg=AMBER, size=14, bold=True, mono=True, bg=BG)
        row.add(code)
        row.add(HudButton(row, _t("НОВЫЙ КОД"), lambda: self.api("POST", f"{API}groups/{gid}/code", {},
                                                                 lambda _r: self.reload()), height=30, font_size=9))
        row.add(HudButton(row, _t("ПЕРЕИМЕНОВАТЬ"), lambda: self._rename(t), height=30, font_size=9))
        row.add(HudButton(row, _t("УДАЛИТЬ ГРУППУ"), lambda: self._delete_group(t), height=30, font_size=9, color=RED))
        self.edit = tk.Frame(self.box, bg=BG)
        self.edit.pack(fill=tk.X, padx=px(6))
        if note:
            self.say(note)
        if not t["students"]:
            text(self.box, _t("В группе пока никого нет. Дайте ученикам код группы."), fg=MUTED, bg=BG)
            return
        b = HudButton(self.box, _t("ВЫДАТЬ ЗАДАНИЕ"), lambda: self.go(self.assign, t), color=AMBER, height=36)
        b.pack(anchor="w", padx=px(6), pady=px(4))
        if not t["columns"]:
            text(self.box, _t("Группе ещё ничего не задано."), fg=MUTED, bg=BG)
        cols = t["columns"][first:first + COLUMNS]
        if len(t["columns"]) > COLUMNS:
            nav = tk.Frame(self.box, bg=BG)
            nav.pack(anchor="w", padx=px(6))
            for sign, to in (("◂", first - COLUMNS), ("▸", first + COLUMNS)):
                if 0 <= to < len(t["columns"]):
                    HudButton(nav, sign, lambda to=to: self._group(t, "", to), height=28, width=36).pack(side=tk.LEFT)
            L(nav, f"{first + 1}–{first + len(cols)} / {len(t['columns'])}", fg=MUTED, bg=BG).pack(side=tk.LEFT, padx=px(6))
        self._table(t, cols)

    def _table(self, t: dict, cols: list[dict]) -> None:
        g = tk.Frame(self.box, bg=LINE)
        g.pack(anchor="w", padx=px(6), pady=px(4))
        personal = any(s["personal"] for s in t["students"])

        def cell(r: int, c: int) -> tk.Frame:
            f = tk.Frame(g, bg=PANEL, padx=px(8), pady=px(4))
            f.grid(row=r, column=c, sticky="nsew", padx=(0, 1), pady=(0, 1))
            return f

        L(cell(0, 0), _t("Ученик"), fg=MUTED, bold=True).pack(anchor="w")
        today = dt.date.today().isoformat()
        for n, c in enumerate(cols, 1):
            f = cell(0, n)
            HudButton(f, _short(c["title"]), lambda c=c: self._edit_batch(c), height=26, font_size=9).pack(anchor="w")
            if c.get("kind") == "check":
                L(f, WORKS["check"], fg=AMBER, size=8).pack(anchor="w")
            if c["deadline"]:
                L(f, _t("Срок: {0}").format(day(c["deadline"])), fg=RED if c["deadline"] < today else MUTED,
                  size=8).pack(anchor="w")
        if personal:
            L(cell(0, len(cols) + 1), _t("Личные задания"), fg=MUTED, bold=True).pack(anchor="w")
        cell(0, len(cols) + 2)
        for r, s in enumerate(t["students"], 1):
            HudButton(cell(r, 0), s["name"], lambda s=s: self.go(self.student, s["id"]), height=28).pack(anchor="w")
            for n, c in enumerate(cols, 1):
                f, x = cell(r, n), s["cells"].get(c["batch"])
                if x:
                    self._cell(f, x)
                else:
                    L(f, "—", fg=MUTED).pack()
            if personal:
                f = cell(r, len(cols) + 1)
                for x in s["personal"][-3:]:
                    self._cell(f, x, title=True)
            HudButton(cell(r, len(cols) + 2), "✕", lambda s=s: self._kick(t["id"], s), height=26, width=30,
                      color=MUTED).pack()

    def _cell(self, f, x: dict, title: bool = False) -> None:
        name, color = STATES[x["state"]]
        label = (_short(x["title"]) + ": " if title else "") + name
        if x["state"] not in ("done", "accepted"):
            label += f" {x['done_items']}/{x['total_items']}"
        if x.get("kind") == "check" and x["attempts"]:
            label += f" · {x['result']}%"
        HudButton(f, label, lambda: self.go(self.task, x["task_id"]), height=26, font_size=9, color=color).pack(anchor="w")
        extra = [_t("позже срока")] if x["late"] else []
        extra += [_t("оценка с устройства")] if x["device"] else []
        if extra:
            L(f, ", ".join(extra), fg=MUTED, size=8).pack(anchor="w")

    def _form(self) -> tk.Frame:
        for w in self.edit.winfo_children():
            w.destroy()
        f = tk.Frame(self.edit, bg=PANEL, padx=px(10), pady=px(8))
        f.pack(fill=tk.X, pady=px(4))
        return f

    def _rename(self, t: dict) -> None:
        f = self._form()
        L(f, _t("Название группы"), fg=MUTED).pack(side=tk.LEFT)
        e = entry(f, width=28, size=12)
        e.insert(0, t["name"])
        e.pack(side=tk.LEFT, padx=px(8))
        e.focus_set()

        def save() -> None:
            if e.get().strip():
                self.api("PATCH", f"{API}groups/{t['id']}", {"name": e.get().strip()[:128]}, lambda _r: self.reload())

        e.bind("<Return>", lambda _e: save() or "break")
        HudButton(f, _t("СОХРАНИТЬ"), save, height=32, color=AMBER).pack(side=tk.LEFT)

    def _sure(self, question: str) -> bool:
        return bool(messagebox.askyesno(_t("Учитель"), question, parent=self, default="no"))

    def _delete_group(self, t: dict) -> None:
        if self._sure(_t("Удалить группу «{0}»? Задания останутся у учеников, но вы их больше не увидите.").format(t["name"])):
            self.api("DELETE", f"{API}groups/{t['id']}", None, lambda _r: self.step_back())

    def _kick(self, gid: int, s: dict) -> None:
        if self._sure(_t("Исключить «{0}» из группы?").format(s["name"])):
            self.api("DELETE", f"{API}groups/{gid}/members/{s['id']}", None, lambda _r: self.reload())

    def _edit_batch(self, c: dict) -> None:
        f = self._form()
        title, deadline, note = self._basics(f, c["title"], long_day(c["deadline"]), c["note"])

        def save() -> None:
            body = self._checked(title, deadline, note)
            if body:
                self.api("PATCH", f"{API}batches/{c['batch']}", body, lambda _r: self.reload())

        def delete() -> None:
            if self._sure(_t("Удалить задание «{0}» у всей группы вместе с результатами?").format(c["title"])):
                self.api("DELETE", f"{API}batches/{c['batch']}", None, lambda _r: self.reload())

        row = tk.Frame(f, bg=PANEL)
        row.pack(anchor="w", pady=(px(6), 0))
        HudButton(row, _t("СОХРАНИТЬ"), save, height=32, color=AMBER).pack(side=tk.LEFT)
        HudButton(row, _t("УДАЛИТЬ"), delete, height=32, color=RED).pack(side=tk.LEFT, padx=px(6))
        HudButton(row, _t("ОТМЕНА"), f.destroy, height=32, color=MUTED).pack(side=tk.LEFT)

    # -- общие поля задания
    def _basics(self, f, title: str, deadline: str, note: str | None):
        row = tk.Frame(f, bg=PANEL)
        row.pack(fill=tk.X)
        L(row, _t("Название"), fg=MUTED).pack(side=tk.LEFT)
        e = entry(row, width=34, size=12)
        e.insert(0, title)
        e.pack(side=tk.LEFT, padx=px(8))
        L(row, _t("Срок (день.месяц.год)"), fg=MUTED).pack(side=tk.LEFT)
        d = entry(row, width=11, size=12)
        d.insert(0, deadline)
        d.pack(side=tk.LEFT, padx=px(8))
        box = None
        if note is not None:
            text(f, _t("Пояснение для ученика"), fg=MUTED)
            box = note_box(f)
            box.insert("1.0", note)
            box.pack(fill=tk.X)
        return e, d, box

    def _checked(self, title, deadline, note=None) -> dict | None:
        if not title.get().strip():
            title.focus_set()
            self.say(_t("Напишите название задания."), AMBER)
            return None
        try:
            iso = parse_day(deadline.get())
        except (ValueError, OverflowError):
            deadline.focus_set()
            self.say(_t("Такой даты нет. Пример: {0}").format(in_days(7)), AMBER)
            return None
        body = {"title": title.get().strip()[:120], "deadline": iso}
        if note is not None:
            body["note"] = note.get("1.0", "end").strip()[:400]
        return body

    # -- новое задание
    def assign(self, table: dict) -> None:
        self.clear()
        self.head(_t("Новое задание"), self.step_back, table["name"])
        self.chosen: list[dict] = []
        self.lang, self.kind, self.level = "en", "word", ""
        self.who: set[int] = set()
        f = self.panel(_t("Задание"))
        self.basics = self._basics(f, "", in_days(7), "")
        self.works = self._switch(f, WORKS, "homework", self._set_work)
        self.work_note = L(f, _t("На каждый пункт один ответ, без подсказок. Итог — в процентах."), fg=MUTED, size=9)
        self.work_note.configure(anchor="w")
        row = self.goal_row = Flow(f, gap=4, bg=PANEL)
        row.pack(fill=tk.X, pady=px(4))
        row.add(L(row, _t("Сколько раз выполнить каждый пункт"), fg=MUTED))
        self.goal = tk.Spinbox(row, from_=1, to=20, width=4, bg=BG2, fg=TEXT, buttonbackground=PANEL, relief="flat",
                               font=font(12, True), insertbackground=CYAN)
        self.goal.delete(0, "end")
        self.goal.insert(0, "2")
        row.add(self.goal)
        self.lang_btns = self._switch(f, LANGS, self.lang, self._set_lang)
        self._set_work("homework")
        self.kinds = tk.Frame(f, bg=PANEL)
        self.kinds.pack(fill=tk.X)
        self.pick = tk.Frame(f, bg=PANEL)
        self.pick.pack(fill=tk.X)
        self.picked = self.panel(_t("В задании"), AMBER)
        p = self.panel(_t("Кому"))
        self.who_btns = {0: HudButton(p, _t("ВСЕЙ ГРУППЕ"), lambda: self._whom(0), height=30, active=True)}
        self.who_btns[0].pack(anchor="w")
        names = Flow(p, gap=4, bg=PANEL)
        names.pack(fill=tk.X, pady=px(4))
        for s in table["students"]:
            self.who_btns[s["id"]] = HudButton(names, s["name"], lambda s=s: self._whom(s["id"]), height=28, font_size=9)
            names.add(self.who_btns[s["id"]])
        text(p, _t("Кто вступит в группу позже, получит это задание сам, пока срок не вышел."), fg=MUTED, size=9)
        HudButton(self.box, _t("ВЫДАТЬ"), lambda: self._give(table), color=AMBER, height=40).pack(
            anchor="w", padx=px(6), pady=px(8))
        self._set_lang("en")
        self._draw_chosen()
        self.basics[0].focus_set()

    def _switch(self, master, names: dict, active: str, command) -> dict:
        row = Flow(master, gap=4, bg=PANEL)
        row.pack(fill=tk.X, pady=px(3))
        out = {}
        for key, title in names.items():
            out[key] = HudButton(row, title, lambda k=key: command(k), height=28, font_size=9, active=key == active)
            row.add(out[key])
        return out

    def _set_work(self, work: str) -> None:
        """Срез отвечают один раз: число повторов ему не нужно."""
        self.work = work
        for k, b in self.works.items():
            b.set_active(k == work)
        shown, hidden = (self.work_note, self.goal_row) if work == "check" else (self.goal_row, self.work_note)
        hidden.pack_forget()
        shown.pack(fill=tk.X, pady=px(4), after=next(iter(self.works.values())).master)

    def _set_lang(self, code: str) -> None:
        if code != self.lang:
            self.chosen.clear()                    # слова другого языка в этом задании не нужны
            self._draw_chosen()
        self.lang = code
        for k, b in self.lang_btns.items():
            b.set_active(k == code)
        for w in self.kinds.winfo_children():
            w.destroy()
        names = {"word": _t("Слова"), "grammar": _t("Уроки грамматики"), "verb": _t("Глаголы"), "list": _t("Свой список")}
        if code != "en":
            names.pop("verb")
        if self.kind not in names:
            self.kind = "word"
        self.kind_btns = self._switch(self.kinds, names, self.kind, self._set_kind)
        self._set_kind(self.kind)

    def _set_kind(self, kind: str) -> None:
        self.kind = kind
        for k, b in self.kind_btns.items():
            b.set_active(k == kind)
        for w in self.pick.winfo_children():
            w.destroy()
        if kind == "list":
            text(self.pick, _t("Каждое слово с новой строки"), fg=MUTED)
            box = note_box(self.pick, 5)
            box.pack(fill=tk.X)
            self.missing = text(self.pick, "", fg=RED)
            HudButton(self.pick, _t("ДОБАВИТЬ СЛОВА"), lambda: self._add_list(box), height=30).pack(anchor="w")
            return
        row = tk.Frame(self.pick, bg=PANEL)
        row.pack(fill=tk.X, pady=px(3))
        L(row, _t("Поиск"), fg=MUTED).pack(side=tk.LEFT)
        self.q = entry(row, width=26, size=12)
        self.q.pack(side=tk.LEFT, padx=px(8))
        self.q.bind("<KeyRelease>", lambda _e: self._later())
        self.level_btns = {}
        for lv in LEVELS:
            b = self.level_btns[lv] = HudButton(row, lv or _t("Любой"), lambda lv=lv: self._set_level(lv), height=26,
                                                font_size=9, active=lv == self.level)
            b.pack(side=tk.LEFT, padx=px(1))
        self.found = Flow(self.pick, gap=3, bg=PANEL)
        self.found.pack(fill=tk.X, pady=px(3))
        self.more = tk.Frame(self.pick, bg=PANEL)
        self.more.pack(fill=tk.X)
        self._search()

    def _set_level(self, lv: str) -> None:
        self.level = lv
        for k, b in self.level_btns.items():
            b.set_active(k == lv)
        self._search()

    def _later(self) -> None:
        self._typing = getattr(self, "_typing", 0) + 1
        n = self._typing
        self.after(350, lambda: n == self._typing and self.found.winfo_exists() and self._search())

    def _search(self, offset: int = 0) -> None:
        ask = (self.lang, self.kind, self.level, self.q.get().strip()[:64])
        path = API + "pick?" + urlencode({"lang": ask[0], "kind": ask[1], "level": ask[2], "q": ask[3], "offset": offset})

        def show(r: dict) -> None:
            if not self.found.winfo_exists() or ask != (self.lang, self.kind, self.level, self.q.get().strip()[:64]):
                return                             # пока ждали, спросили другое
            if not offset:
                for w in self.found.winfo_children():
                    w.destroy()
                self.found.items.clear()
            for x in r["items"]:
                label = _short(x["label"], 40) + (f" — {_short(x['translation'], 34)}" if x["translation"] else "")
                b = HudButton(self.found, label, None, height=26, font_size=9, active=self._index(x) >= 0)
                b.command = lambda x=x, b=b: self._toggle(x, b)
                self.found.add(b)
            for w in self.more.winfo_children():
                w.destroy()
            shown = offset + len(r["items"])
            if shown < r["total"]:
                HudButton(self.more, _t("ПОКАЗАТЬ ЕЩЁ"), lambda: self._search(shown), height=28, font_size=9).pack(anchor="w")
            elif not shown:
                text(self.more, _t("Ничего не нашлось."), fg=MUTED)

        self.api("GET", path, None, show)

    def _index(self, x: dict) -> int:
        key = (x["type"], x["word_id"] or x["source_id"])
        return next((n for n, y in enumerate(self.chosen) if (y["type"], y["word_id"] or y["source_id"]) == key), -1)

    def _toggle(self, x: dict, button: HudButton | None = None) -> None:
        n = self._index(x)
        if n >= 0:
            self.chosen.pop(n)
        elif len(self.chosen) < 50:
            self.chosen.append(x)
        if button is not None:
            button.set_active(self._index(x) >= 0)
        self._draw_chosen()

    def _add_list(self, box: tk.Text) -> None:
        words = [w.strip() for w in box.get("1.0", "end").replace(",", "\n").replace(";", "\n").splitlines() if w.strip()]
        if not words:
            return

        def add(r: dict) -> None:
            for x in r["items"]:
                if self._index(x) < 0:
                    self._toggle(x)
            box.delete("1.0", "end")
            box.insert("1.0", "\n".join(r["missing"]))
            self.missing.configure(text=_t("Нет в словаре: {0}").format(", ".join(r["missing"])) if r["missing"] else "")

        self.api("POST", API + "pick", {"lang": self.lang, "words": words[:100]}, add)

    def _draw_chosen(self) -> None:
        for w in self.picked.winfo_children():
            w.destroy()
        if not self.chosen:
            text(self.picked, _t("Добавьте слова, уроки или глаголы."), fg=MUTED)
            return
        row = Flow(self.picked, gap=3, bg=PANEL)
        row.pack(fill=tk.X)
        for x in list(self.chosen):
            row.add(HudButton(row, _short(x["label"], 40) + "  ✕", lambda x=x: self._remove(x), height=26, font_size=9,
                              color=AMBER))

    def _remove(self, x: dict) -> None:
        self._toggle(x)
        if self.kind != "list":
            self._search()

    def _whom(self, sid: int) -> None:
        self.who = set() if not sid else self.who ^ {sid}
        for k, b in self.who_btns.items():
            b.set_active(k in self.who or (not k and not self.who))

    def _give(self, table: dict) -> None:
        body = self._checked(*self.basics)
        if body is None:
            return
        if not self.chosen:
            self.say(_t("Добавьте слова, уроки или глаголы."), AMBER)
            return
        try:
            goal = max(1, min(20, int(self.goal.get())))
        except ValueError:
            goal = 2
        items = [{**{k: v for k, v in x.items() if k != "translation"}, "detail": x["translation"]} for x in self.chosen]
        body.update(lang=self.lang, goal=goal, kind=self.work, student_ids=sorted(self.who), items=items)

        def given(r: dict) -> None:
            self._back.pop()
            self._open(lambda: self.group(table["id"], _t("Задание выдано. Учеников: {0}.").format(r["tasks"])))

        self.api("POST", f"{API}groups/{table['id']}/assign", body, given)

    # -- ученик
    def student(self, sid: int, note: str = "") -> None:
        self.loading()
        self.api("GET", f"{API}students/{sid}/report", None, lambda r: self._student(r, note))
        self._view = lambda: self.student(sid)

    def _student(self, r: dict, note: str) -> None:
        self.clear()
        sid = r["student"]["id"]
        self.head(r["student"]["name"], self.step_back, ", ".join(r["student"]["groups"]))
        if note:
            self.say(note)
        p = self.panel(_t("Задания"))
        if not r["tasks"]:
            text(p, _t("Группе ещё ничего не задано."), fg=MUTED)
        for x in r["tasks"]:
            name, color = STATES[x["state"]]
            right = f"{name} · " + _t("Сделано {0} из {1}").format(x["done_items"], x["total_items"])
            if x.get("kind") == "check" and x["attempts"]:
                right += " · " + _t("Результат {0}%").format(x["result"])
            right += " · " + _t("оценка с устройства") if x["device"] else ""
            line(p, x["title"], right, lambda x=x: self.go(self.task, x["task_id"]), color)
        p = self.panel(_t("По неделям"))
        weeks = [w for w in reversed(r["weeks"]) if w["items"]]
        if weeks:
            self._numbers(p, [(_t("Неделя с {0}").format(day(w["week"])), w) for w in weeks])
            if r["totals"]["checked"] < r["totals"]["items"]:
                text(p, _t("Сервер проверил {0} из {1}, остальное оценило устройство ученика.").format(
                    r["totals"]["checked"], r["totals"]["items"]), fg=MUTED, size=9)
        else:
            text(p, _t("Работы по заданиям пока нет."), fg=MUTED)
        self._hard(r, sid)
        p = self.panel(_t("Занятия вне заданий"))
        if not r["shares_activity"]:
            text(p, _t("Ученик не открыл занятия вне заданий. Включить это может только он сам."), fg=MUTED)
        elif not r["outside"]:
            text(p, _t("За последние недели вне заданий ничего не было."), fg=MUTED)
        else:
            total: dict[str, dict] = {}
            for o in r["outside"]:
                name = " · ".join(x for x in (SECTIONS[SECTION_OF.get(o["section"], "other")], LANGS.get(o["lang"], "")) if x)
                row = total.setdefault(name, {"items": 0, "good": 0, "seconds": 0})
                for k in row:
                    row[k] += o[k]
            self._numbers(p, list(total.items()))

    def _numbers(self, master, rows: list[tuple[str, dict]]) -> None:
        g = tk.Frame(master, bg=PANEL)
        g.pack(anchor="w")
        for c, name in enumerate((_t("Ответов"), _t("Верно"), _t("Время")), 1):
            L(g, name, fg=MUTED, size=9, bold=True).grid(row=0, column=c, sticky="e", padx=px(12))
        for n, (name, x) in enumerate(rows, 1):
            L(g, name, bold=True).grid(row=n, column=0, sticky="w", pady=px(1))
            values = (x["items"], f"{round(100 * x['good'] / x['items'])}%", _t("{0} мин").format(round(x["seconds"] / 60)))
            for c, v in enumerate(values, 1):
                L(g, str(v), mono=True).grid(row=n, column=c, sticky="e", padx=px(12))

    def _hard(self, r: dict, sid: int) -> None:
        p = self.panel(_t("Трудное"), AMBER if r["hard"] else None)
        if not r["hard"]:
            text(p, _t("Ошибок пока нет."), fg=MUTED)
            return
        rows, picked = tk.Frame(p, bg=PANEL), {h["key"] for h in r["hard"]}
        rows.pack(fill=tk.X)

        def flip(key: str, button: HudButton) -> None:
            picked.symmetric_difference_update({key})
            button.set_active(key in picked)

        for h in r["hard"]:
            f = tk.Frame(rows, bg=PANEL)
            f.pack(fill=tk.X, pady=px(1))
            L(f, _t("Ошибок: {0} из {1}").format(h["misses"], h["attempts"]), fg=MUTED, size=9).pack(side=tk.RIGHT)
            b = HudButton(f, _short(h["label"], 50), None, height=26, font_size=9, active=True)
            b.command = lambda h=h, b=b: flip(h["key"], b)
            b.pack(side=tk.LEFT)
            L(f, _short(h["detail"], 60), fg=MUTED, size=9).pack(side=tk.LEFT, padx=px(8))
        text(p, _t("Отметьте, что повторить"), fg=MUTED, size=9)
        title, deadline, _n = self._basics(p, _t("Работа над ошибками"), in_days(7), None)

        def give() -> None:
            body = self._checked(title, deadline)
            if body and picked:
                self.api("POST", f"{API}students/{sid}/extra", {**body, "keys": sorted(picked)},
                         lambda _r: self.student(sid, _t("Задание выдано. Учеников: {0}.").format(1)))

        HudButton(p, _t("ВЫДАТЬ ЗАДАНИЕ ПО ОШИБКАМ"), give, color=AMBER, height=32).pack(anchor="w", pady=px(6))
        if r["topics"]:
            text(p, _t("Трудные темы"), bold=True)
            for x in r["topics"]:
                line(p, x["title"], _t("Ошибок: {0} из {1}").format(x["misses"], x["answers"]))

    # -- одно задание ученика
    def task(self, tid: int) -> None:
        self.loading()
        self.api("GET", f"{API}tasks/{tid}", None, self._task)
        self._view = lambda: self.task(tid)

    def _task(self, t: dict) -> None:
        self.clear()
        self.head(f"{t['student']['name']}: {t['title']}", self.step_back)
        p = self.panel(_t("Задание"))
        row = tk.Frame(p, bg=PANEL)
        row.pack(fill=tk.X)
        state(row, t).pack(side=tk.LEFT)
        info = _t("Сделано {0} из {1}").format(t["done_items"], t["total_items"])
        if t["deadline"]:
            info += " · " + _t("Срок: {0}").format(day(t["deadline"]))
        if t["done_at"]:
            info += " · " + _t("Сделано {0}").format(day(t["done_at"]))
            if _far(t["done_at"], t["received_at"]):
                info += ". " + _t("Получено {0}").format(day(t["received_at"]))
        exam = t.get("kind") == "check"
        if exam and t["done_items"]:
            info += " · " + _t("Результат {0}%").format(t["result"])
        L(row, " · " + (WORKS["check"] + " · " if exam else "") + info).pack(side=tk.LEFT)
        for i in t["items"]:
            right = _t("Зачтено {0} из {1}").format(min(i["good"], t["goal"]), t["goal"])
            if exam:
                right = f"{i['last_score']}%" if i["attempts"] else _t("не отвечал")
            if i["misses"] and not exam:
                right += " · " + _t("Ошибок: {0} из {1}").format(i["misses"], i["attempts"])
            if i["good"] > i["checked"]:
                right += " · " + _t("оценка с устройства")
            line(p, i["label"] + (f" — {i['detail']}" if i.get("detail") else ""), right)
        if t["state"] == "done":
            row = tk.Frame(p, bg=PANEL)
            row.pack(anchor="w", pady=px(6))
            HudButton(row, _t("ПРИНЯТЬ"), lambda: self._review(t["id"], {"action": "accept"}), color=GREEN,
                      height=36).pack(side=tk.LEFT)
            HudButton(row, _t("ВЕРНУТЬ"), lambda p=p, row=row: self._return(p, row, t["id"]), color=AMBER, height=36).pack(
                side=tk.LEFT, padx=px(6))
        p = self.panel(_t("История"))
        for e in t["events"]:
            line(p, EVENTS.get(e["kind"], e["kind"]) + (f": {e['detail']}" if e["detail"] else ""), day(e["at"]))

    def _return(self, p, row, tid: int) -> None:
        row.destroy()
        text(p, _t("Что исправить"), fg=MUTED)
        note = note_box(p, 3)
        note.pack(fill=tk.X)
        note.focus_set()
        f = tk.Frame(p, bg=PANEL)
        f.pack(anchor="w", pady=px(6))
        L(f, _t("Новый срок (день.месяц.год)"), fg=MUTED).pack(side=tk.LEFT)
        deadline = entry(f, width=11, size=12)
        deadline.pack(side=tk.LEFT, padx=px(8))

        def send() -> None:
            words = note.get("1.0", "end").strip()[:400]
            if not words:
                note.focus_set()
                self.say(_t("Напишите, что исправить."), AMBER)
                return
            try:
                iso = parse_day(deadline.get())
            except (ValueError, OverflowError):
                self.say(_t("Такой даты нет. Пример: {0}").format(in_days(7)), AMBER)
                return
            self._review(tid, {"action": "return", "note": words, "deadline": iso})

        HudButton(f, _t("ВЕРНУТЬ"), send, color=AMBER, height=34).pack(side=tk.LEFT)
        HudButton(f, _t("ОТМЕНА"), self.reload, color=MUTED, height=34).pack(side=tk.LEFT, padx=px(6))
        text(p, _t("Ученик выполнит задание заново. Прежние попытки сохранятся."), fg=MUTED, size=9)

    def _review(self, tid: int, body: dict) -> None:
        self.api("POST", f"{API}tasks/{tid}/review", body, lambda _r: self.reload())


def _short(value: str, n: int = 24) -> str:
    return value if len(value) <= n else value[:n - 1].rstrip() + "…"


def _far(a: str, b: str) -> bool:
    try:
        x, y = (dt.datetime.fromisoformat(v.replace("Z", "+00:00")) for v in (a, b))
        return abs((y - x).total_seconds()) > 600
    except (ValueError, TypeError):
        return False
