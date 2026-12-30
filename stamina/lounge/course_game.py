"""Экран учебных курсов: уроки слева, теория и задания справа, запуск кода.

Содержание и проверка живут в ``lounge/courses`` (без Tk, общие с вебом). Здесь —
только окно: список уроков, шаги урока (теория → задания), редактор и вывод.
"""
from __future__ import annotations

import queue
import re
import subprocess
import threading
import tkinter as tk
import tkinter.font as tkfont
from pathlib import Path

from stamina import theme
from stamina.adapt import make_vscroll
from stamina.hud import HudButton
from stamina.i18n import t as _t
from stamina.theme import AMBER, BG, BG2, CYAN, GREEN, MUTED, PANEL, PURPLE, RED, TEXT, blend, px

from . import store
from .base import GameShell
from .courses import checker, loader, progress, py_run, web_run
from .ref_list import ScrollList

LANG_NAMES = {"sql": "SQL · SQLite", "mongo": "mongosh", "go": "Go", "python": "Python",
              "html": "HTML", "css": "CSS", "js": "JavaScript", "net": _t("учебная сеть")}
_WORDS = {
    "python": "and as assert async await break class continue def del elif else except finally for from global if "
              "import in is lambda None nonlocal not or pass raise return True False try while with yield",
    "go": "break case chan const continue default defer else fallthrough for func go if import interface map package "
          "range return select struct switch type var nil true false",
    "sql": "select from where group by having order limit offset join left inner on as and or not null is in like "
           "between case when then else end distinct union all insert into values update set delete create table "
           "primary key references unique check default index view with recursive over partition begin commit "
           "rollback exists explain query plan asc desc",
    "mongo": "db true false null find findOne aggregate insertOne insertMany updateOne updateMany deleteOne "
             "deleteMany countDocuments distinct createIndex sort limit skip explain",
    "html": "DOCTYPE doctype html head body main nav header footer article section div span form input label button "
            "select option table thead tbody tr th td ul ol li dl dt dd a p img figure",
    "css": "media container layer keyframes supports root hover focus not has nth-child before after var calc min max clamp",
    "js": "async await break case catch class const continue default delete do else export extends false finally for from "
          "function get if import in instanceof let new null of return set static super switch this throw true try typeof "
          "undefined while yield",
    "net": "ip ping traceroute dig curl nc ss systemctl iptables sysctl dhclient tcpdump ipcalc bridge cat echo addr route link "
           "neigh add del set via dev default up down start stop",
}
_COMMENT = {"python": r"#[^\n]*", "sql": r"--[^\n]*", "html": r"<!--[\s\S]*?-->", "css": r"/\*[\s\S]*?\*/",
            "net": r"#[^\n]*", "js": r"/\*[\s\S]*?\*/|//[^\n]*"}


def highlight_rules(lang: str) -> list[tuple[str, re.Pattern]]:
    words = "|".join(_WORDS[lang].split())
    return [
        ("num", re.compile(r"\b\d+(?:\.\d+)?\b")),
        ("kw", re.compile(rf"\b(?:{words})\b", re.I if lang == "sql" else 0)),
        ("op", re.compile(r"\$\w+")),
        ("str", re.compile(r"\"(?:\\.|[^\"\\\n])*\"|'(?:\\.|[^'\\\n])*'|`[^`]*`")),
        ("com", re.compile(_COMMENT.get(lang, r"//[^\n]*"))),
    ]


def missing_libs(item: dict) -> list[str]:
    return py_run.missing(item.get("need", ""), libs_dir())


def libs_dir() -> str:
    """Общая для пилотов папка библиотек тренажёра — отдельно от окружения приложения."""
    from stamina import pilots
    return str(Path(pilots.ROOT_DIR) / "course_libs")


class CourseGame(GameShell):
    """Курс: ``course`` задаёт содержание, всё остальное общее."""

    course = ""
    tools_row = True

    def __init__(self, master, **kw) -> None:
        self.lessons = loader.lessons(self.course)
        self.lang = loader.LANG[self.course]
        self.state = progress.empty()
        self.lesson_idx = 0
        self.step = 0                   # 0 — теория, 1.. — задания
        self.busy = False
        self.hint_level = 0
        self.review: list[str] = []     # очередь повторения (id заданий)
        self.reviewing = False
        self._queue: queue.Queue = queue.Queue()
        self._image = None
        self._rules = highlight_rules(self.lang)
        super().__init__(master, **kw)
        self.btn_pause.pack_forget()    # курс не идёт по времени — паузе нечего останавливать
        self._build_view()
        self.load_progress()
        self.open_lesson(self._start_lesson())

    # -- прогресс ------------------------------------------------------------
    def load_progress(self) -> None:
        saved = (store.load().get("courses") or {}).get(self.course)
        if isinstance(saved, dict):
            self.state = {**progress.empty(), **saved}
        self.set_score(progress.score(self.state))

    def save_progress(self) -> None:
        data = store.load()
        data.setdefault("courses", {})[self.course] = self.state
        store.save(data)

    def _start_lesson(self) -> int:
        """Последний открытый урок, иначе первый непройденный."""
        ids = [les["id"] for les in self.lessons]
        if self.state.get("lesson") in ids:
            return ids.index(self.state["lesson"])
        done = progress.done_ids(self.state)
        return next((i for i, les in enumerate(self.lessons)
                     if any(it["id"] not in done for it in les["items"])), 0)

    # -- сборка --------------------------------------------------------------
    def build_tools(self) -> None:
        self.btn_review = HudButton(self.tools, _t("ПОВТОРЕНИЕ"), self.start_review, height=30,
                                    font_size=9, width=170, color=PURPLE)
        self.btn_review.pack(side=tk.LEFT, padx=(0, px(8)))
        self.btn_libs = HudButton(self.tools, _t("УСТАНОВИТЬ БИБЛИОТЕКИ"), self.install_libs, height=30,
                                  font_size=9, width=230, color=AMBER)
        self.lbl_course = tk.Label(self.tools, text="", bg=BG, fg=MUTED, font=theme.font(10))
        self.lbl_course.pack(side=tk.LEFT)

    def _text(self, master, **kw) -> tk.Text:
        opts = dict(bg=PANEL, fg=TEXT, insertbackground=AMBER, relief=tk.FLAT, wrap="word", bd=0,
                    highlightthickness=0, padx=px(12), pady=px(8), font=theme.font(12),
                    selectbackground=blend(PANEL, CYAN, 0.4))
        opts.update(kw)
        box = tk.Frame(master, bg=opts["bg"])
        txt = tk.Text(box, **opts)
        bar = make_vscroll(box)
        bar.pack(side=tk.RIGHT, fill=tk.Y)
        txt.configure(yscrollcommand=bar.set)
        bar.configure(command=txt.yview)
        txt.pack(side=tk.LEFT, fill=tk.BOTH, expand=True)
        txt.box = box
        return txt

    def _build_view(self) -> None:
        self.view = tk.Frame(self.canvas.master, bg=BG)
        self.view.place(relx=0, rely=0, relwidth=1, relheight=1)
        left = tk.Frame(self.view, bg=BG, width=px(230))
        left.pack(side=tk.LEFT, fill=tk.Y, padx=(0, px(8)))
        left.pack_propagate(False)
        self.menu = ScrollList(left)
        self.menu.pack(fill=tk.BOTH, expand=True)

        main = tk.Frame(self.view, bg=BG)
        main.pack(side=tk.LEFT, fill=tk.BOTH, expand=True)
        self.steps = tk.Frame(main, bg=BG)
        self.steps.pack(fill=tk.X, pady=(0, px(6)))
        self.body = tk.Frame(main, bg=BG)
        self.body.pack(fill=tk.BOTH, expand=True)

        # Теория, условие и тест — один читаемый холст текста
        self.page = self._text(self.body)
        self._page_tags(self.page)
        self.choices = tk.Frame(self.body, bg=BG)

        # Код: редактор, кнопки, вывод
        self.work = tk.Frame(self.body, bg=BG)
        self.editor = self._text(self.work, wrap="none", undo=True, bg=BG2, height=1,
                                 font=theme.font(12, mono=True))
        for tag, color in (("num", AMBER), ("kw", CYAN), ("op", PURPLE), ("str", GREEN), ("com", MUTED)):
            self.editor.tag_configure(tag, foreground=color)
        net = self.lang == "net"                        # рядом стоит схема: кнопкам меньше места
        row = tk.Frame(self.work, bg=BG)
        self.btn_run = HudButton(row, _t("▶ ВЫПОЛНИТЬ  F5"), self.run_free, height=32, font_size=9,
                                 width=150 if net else 185, color=CYAN)
        self.btn_check = HudButton(row, _t("✓ ПРОВЕРИТЬ  Ctrl+Enter"), self.run_check, height=32,
                                   font_size=9, width=180 if net else 210, color=GREEN)
        self.btn_hint = HudButton(row, _t("ПОДСКАЗКА  F3"), self.show_hint, height=32, font_size=9,
                                  width=138 if net else 140, color=AMBER)
        for b in (self.btn_run, self.btn_check, self.btn_hint):
            b.pack(side=tk.LEFT, padx=(0, px(6)))
        self.output = self._text(self.work, state=tk.DISABLED, bg="#0D1117", fg="#D7E0EA", height=1,
                                 wrap="none", font=theme.font(11, mono=True))
        for tag, color in (("ok", "#5BE08B"), ("err", "#FF8A80"), ("note", "#FFD166")):
            self.output.tag_configure(tag, foreground=color)
        # Высоту делят веса, а не желание виджетов: в невысоком окне вывод не уезжает за край.
        self.editor.box.grid(row=0, column=0, sticky="nsew")
        row.grid(row=1, column=0, sticky="ew", pady=px(6))
        self.output.box.grid(row=2, column=0, sticky="nsew")
        self.work.grid_columnconfigure(0, weight=1)
        self.work.grid_rowconfigure(0, weight=1)
        self.work.grid_rowconfigure(2, weight=2 if net else 1)
        # Схема сети — справа и целиком: читать команды и смотреть путь пакета нужно вместе.
        self.scheme = tk.Frame(self.work, bg="#0A1625", width=1)
        self.scheme.pack_propagate(False)
        self.scheme_img = tk.Label(self.scheme, bg="#0A1625", bd=0)
        self.scheme_img.pack(fill=tk.BOTH, expand=True)
        self._scheme_data, self._scheme_size = "", (0, 0)
        self.work.bind("<Configure>", lambda _e: self._fit_scheme())

        self.editor.bind("<KeyRelease>", lambda _e: self._highlight())
        self.editor.bind("<Tab>", self._on_tab)
        self.editor.bind("<Shift-Tab>", self._on_untab)
        self.editor.bind("<Return>", self._on_return)
        self.editor.bind("<Control-Return>", lambda _e: self._stop(self.run_check))
        self.set_hint(_t("F5 — выполнить · Ctrl+Enter — проверить · F3 — подсказка · F1 — справка"))

    @staticmethod
    def _stop(fn) -> str:
        fn()
        return "break"

    def _page_tags(self, txt: tk.Text) -> None:
        txt.configure(state=tk.DISABLED, spacing1=px(2), spacing3=px(4))
        txt.tag_configure("h1", font=theme.font(17, True), foreground=AMBER, spacing3=px(8))
        txt.tag_configure("h2", font=theme.font(13, True), foreground=CYAN, spacing1=px(8))
        txt.tag_configure("gap", font=theme.font(4), spacing1=0, spacing3=0)
        txt.tag_configure("b", font=theme.font(12, True))
        txt.tag_configure("code", font=theme.font(11, mono=True), foreground=GREEN)
        txt.tag_configure("pre", font=theme.font(11, mono=True), background=BG2, foreground=TEXT,
                          lmargin1=px(14), lmargin2=px(14), spacing1=0, spacing3=0)
        txt.tag_configure("li", lmargin1=px(10), lmargin2=px(24))
        txt.tag_configure("muted", foreground=MUTED)
        txt.tag_configure("ok", foreground=GREEN, font=theme.font(12, True))
        txt.tag_configure("bad", foreground=RED, font=theme.font(12, True))

    # -- разметка ------------------------------------------------------------
    def _write(self, blocks: list[tuple[str, str]]) -> None:
        """blocks: (вид, текст); вид md — с разметкой, иначе имя тега."""
        self.page.configure(state=tk.NORMAL)
        self.page.delete("1.0", tk.END)
        for kind, text in blocks:
            if kind == "md":
                self._markdown(text)
            else:
                self.page.insert(tk.END, text + "\n", kind)
        self.page.configure(state=tk.DISABLED)
        self.page.yview_moveto(0)

    def _markdown(self, text: str) -> None:
        pre = False
        for line in text.splitlines():
            if line.startswith("```"):
                pre = not pre
                continue
            if pre or line.startswith("|"):
                if line.startswith("|---"):
                    continue
                self.page.insert(tk.END, line + "\n", "pre")
            elif line.startswith("## "):
                self.page.insert(tk.END, line[3:] + "\n", "h2")
            elif not line.strip():
                self.page.insert(tk.END, "\n", "gap")
            else:
                item = line.startswith("- ")
                base = ("li",) if item else ()
                self._inline(("• " + line[2:]) if item else line, base)
                self.page.insert(tk.END, "\n", base)

    def _inline(self, text: str, base: tuple) -> None:
        for part in re.split(r"(\*\*.+?\*\*|`[^`]+`)", text):
            if part.startswith("**") and part.endswith("**") and len(part) > 4:
                self.page.insert(tk.END, part[2:-2], (*base, "b"))
            elif part.startswith("`") and part.endswith("`") and len(part) > 2:
                self.page.insert(tk.END, part[1:-1], (*base, "code"))
            else:
                self.page.insert(tk.END, part, base)

    # -- навигация -----------------------------------------------------------
    @property
    def lesson(self) -> dict:
        return self.lessons[self.lesson_idx]

    @property
    def item(self) -> dict | None:
        return self.lesson["items"][self.step - 1] if self.step else None

    def _fill_menu(self) -> None:
        done = progress.done_ids(self.state)
        self.menu.clear()
        module = None
        for i, les in enumerate(self.lessons):
            n = sum(it["id"] in done for it in les["items"])
            total = len(les["items"])
            note = f"{n}/{total}"
            if les["module"] != module:
                module = les["module"]
                note += f" · {module}"
            mark = "✓ " if n == total else ""
            self.menu.add(i, f"{mark}{i + 1}. {les['title']}", note, self.open_lesson,
                          color=GREEN if n == total else TEXT)
        self.menu.select(self.lesson_idx)

    def _fill_steps(self) -> None:
        for w in self.steps.winfo_children():
            w.destroy()
        done = progress.done_ids(self.state)
        names = [_t("ТЕОРИЯ")] + [("✓ " if it["id"] in done else "") + str(i)
                                  for i, it in enumerate(self.lesson["items"], 1)]
        for i, name in enumerate(names):
            color = AMBER if i == self.step else (GREEN if name.startswith("✓") else CYAN)
            HudButton(self.steps, name, lambda n=i: self.open_step(n), height=30, font_size=10,
                      width=110 if i == 0 else 56, color=color).pack(side=tk.LEFT, padx=(0, px(4)))
        HudButton(self.steps, _t("ДАЛЬШЕ →"), self.next_step, height=30, font_size=10, width=120,
                  color=GREEN).pack(side=tk.RIGHT)

    def open_lesson(self, idx: int) -> None:
        self._save_draft()
        self.reviewing = False
        self.lesson_idx = max(0, min(int(idx), len(self.lessons) - 1))
        self.state["lesson"] = self.lesson["id"]
        self.step = 0
        self._refresh()

    def open_step(self, step: int) -> None:
        self._save_draft()
        self.step = max(0, min(step, len(self.lesson["items"])))
        self._refresh(menu=False)

    def next_step(self) -> None:
        if self.reviewing:
            self._next_review()
        elif self.step < len(self.lesson["items"]):
            self.open_step(self.step + 1)
        elif self.lesson_idx + 1 < len(self.lessons):
            self.open_lesson(self.lesson_idx + 1)

    def _refresh(self, menu: bool = True) -> None:
        self.hint_level = 0
        if menu:
            self._fill_menu()
        self._fill_steps()
        self._labels()
        self._show()

    def _labels(self) -> None:
        done = len(progress.done_ids(self.state))
        total = loader.item_count(self.course)
        self.lbl_course.configure(text=_t("Задания: {0} из {1} · {2}").format(
            done, total, LANG_NAMES[self.lang]))
        due = len(progress.due(self.state))
        self.btn_review.set_text(_t("ПОВТОРЕНИЕ · {0}").format(due) if due else _t("ПОВТОРЕНИЕ"))
        self.set_score(progress.score(self.state))

    def _show(self) -> None:
        for w in (self.page.box, self.choices, self.work):
            w.pack_forget()
        for w in self.choices.winfo_children():
            w.destroy()
        it = self.item
        self.btn_libs.pack_forget()
        if it is None:
            self._write([("h1", self.lesson["title"]), ("md", self.lesson["theory"])])
            self.page.box.pack(fill=tk.BOTH, expand=True)
        elif it["kind"] == "code":
            blocks = [("h1", it["title"]), ("md", it["prompt"])]
            lost = missing_libs(it)
            if lost:
                blocks.append(("bad", _t("Нужны библиотеки: {0}. Их можно установить кнопкой сверху.").format(
                    ", ".join(lost))))
                self.btn_libs.pack(side=tk.LEFT, padx=(px(8), 0))
            self._write(blocks)
            lines = sum(1 + len(ln) // 95 for ln in it["prompt"].splitlines())
            row = tkfont.Font(font=theme.font(12)).metrics("linespace")
            room = int(self.body.winfo_height() * 0.36 / row) if self.body.winfo_height() > row * 8 else 10
            self.page.configure(height=max(4, min(10, room, lines + (4 if lost else 3))))
            self.page.box.pack(fill=tk.X)
            self.work.pack(fill=tk.BOTH, expand=True, pady=(px(6), 0))
            self._set_code("" if self.reviewing else self.state["drafts"].get(it["id"], ""), it)
            self._print([])
            self.editor.focus_set()
        else:
            self._write([("md", it["prompt"])])
            self.page.configure(height=6)
            self.page.box.pack(fill=tk.BOTH, expand=True)
            self.choices.pack(fill=tk.X, pady=(px(6), 0))
            self._build_question(it)

    # -- тест и короткий ответ -----------------------------------------------
    def _build_question(self, it: dict) -> None:
        if it["kind"] == "quiz":
            for i, option in enumerate(it["options"]):
                lbl = tk.Label(self.choices, text=f"{i + 1}.  {option}", bg=PANEL, fg=TEXT, anchor="w",
                               justify="left", padx=px(12), pady=px(8), cursor="hand2",
                               font=theme.font(12), wraplength=px(680), takefocus=1)
                lbl.pack(fill=tk.X, pady=px(2))
                lbl.bind("<Button-1>", lambda _e, n=i: self.answer(n))
            return
        self.entry = tk.Entry(self.choices, bg=BG2, fg=TEXT, insertbackground=AMBER, relief=tk.FLAT,
                              font=theme.font(13, mono=True))
        self.entry.pack(side=tk.LEFT, fill=tk.X, expand=True, ipady=px(6))
        self.entry.bind("<Return>", lambda _e: self._stop(lambda: self.answer(self.entry.get())))
        HudButton(self.choices, _t("ОТВЕТИТЬ"), lambda: self.answer(self.entry.get()), height=34,
                  font_size=10, width=120, color=GREEN).pack(side=tk.LEFT, padx=px(8))
        self.entry.focus_set()

    def answer(self, value) -> bool:
        """Ответ на тест: верный — разбор и XP, неверный — можно попробовать ещё."""
        it = self.item
        if it is None or it["kind"] == "code" or value == "":
            return False
        ok = checker.check_answer(it, value)
        gained = progress.record(self.state, it["id"], ok, it["xp"])
        self.save_progress()
        if ok:
            self.set_score(progress.score(self.state))
            self._write([("md", it["prompt"]), ("ok", _t("✓ Верно!") + (f" +{gained} XP" if gained else "")),
                         ("md", it["explain"])])
            self.after_idle(self._refresh_marks)
        else:
            self._write([("md", it["prompt"]), ("bad", _t("✗ Не совсем. Подумай ещё."))])
        if it["kind"] == "quiz":
            for i, w in enumerate(self.choices.winfo_children()):
                if i == value:
                    w.configure(bg=blend(PANEL, GREEN if ok else RED, 0.35))
        return ok

    def _refresh_marks(self) -> None:
        if self.winfo_exists():
            self._fill_steps()
            self._fill_menu()
            self._labels()

    # -- редактор ------------------------------------------------------------
    def _set_code(self, code: str, it: dict) -> None:
        self.editor.delete("1.0", tk.END)
        self.editor.insert("1.0", code or it["start"])
        self.editor.edit_reset()
        self._highlight()

    def code(self) -> str:
        return self.editor.get("1.0", "end-1c")

    def _save_draft(self) -> None:
        it = self.item if self.lessons else None
        if it is None or it["kind"] != "code" or self.reviewing:
            return
        code = self.code()
        if code.strip() and code.strip() != it["start"].strip():
            self.state["drafts"][it["id"]] = code
        else:
            self.state["drafts"].pop(it["id"], None)

    def _highlight(self) -> None:
        code = self.code()
        for tag, rx in self._rules:
            self.editor.tag_remove(tag, "1.0", tk.END)
            for m in rx.finditer(code):
                self.editor.tag_add(tag, f"1.0+{m.start()}c", f"1.0+{m.end()}c")

    def _indent(self) -> str:
        return "\t" if self.lang == "go" else "  " if self.lang in ("sql", "mongo", *loader.WEB) else "    "

    def _on_tab(self, _e) -> str:
        self.editor.insert(tk.INSERT, self._indent())
        return "break"

    def _on_untab(self, _e) -> str:
        start = self.editor.index("insert linestart")
        head = self.editor.get(start, f"{start}+4c")
        cut = 1 if head.startswith("\t") else len(head) - len(head.lstrip(" "))
        self.editor.delete(start, f"{start}+{cut}c")
        return "break"

    def _on_return(self, _e) -> str:
        """Новая строка с отступом предыдущей; после «:» и «{» — глубже."""
        line = self.editor.get("insert linestart", tk.INSERT)
        pad = line[:len(line) - len(line.lstrip())]
        if line.rstrip().endswith((":", "{", "(", "[")):
            pad += self._indent()
        self.editor.insert(tk.INSERT, "\n" + pad)
        self.editor.see(tk.INSERT)
        self._highlight()
        return "break"

    def _print(self, parts: list[tuple[str, str]], image: str = "") -> None:
        self.output.configure(state=tk.NORMAL)
        self.output.delete("1.0", tk.END)
        for tag, text in parts:
            if text:
                self.output.insert(tk.END, text.rstrip("\n") + "\n", tag)
        self._image = None
        self._scheme_data, self._scheme_size = (image if self.lang == "net" else ""), (0, 0)
        self._fit_scheme()
        if image and self.lang != "net":
            try:
                self._image = tk.PhotoImage(data=image, master=self)
                self.output.image_create(tk.END, image=self._image)
            except tk.TclError:
                pass
        self.output.configure(state=tk.DISABLED)

    def _fit_scheme(self) -> None:
        """Схема во всю высоту задания, но не шире 45 % ряда; без Pillow — в своём размере."""
        if not self._scheme_data:
            self.scheme.grid_forget()
            return
        room = (self.work.winfo_width() * 45 // 100, self.work.winfo_height())
        if room == self._scheme_size or min(room) < 40:
            return
        self._scheme_size = room
        try:
            import base64
            import io

            from PIL import Image, ImageTk
            img = Image.open(io.BytesIO(base64.b64decode(self._scheme_data)))
            k = min(room[0] / img.width, room[1] / img.height)
            photo = ImageTk.PhotoImage(img.resize((int(img.width * k), int(img.height * k)), Image.LANCZOS), master=self)
        except ImportError:
            photo = tk.PhotoImage(data=self._scheme_data, master=self)
        self._image = photo
        self.scheme_img.configure(image=photo)
        self.scheme.configure(width=photo.width())
        self.scheme.grid(row=0, column=1, rowspan=3, sticky="ns", padx=(px(6), 0))

    # -- запуск --------------------------------------------------------------
    def run_free(self) -> None:
        self._launch(check=False)

    def run_check(self) -> None:
        self._launch(check=True)

    def _launch(self, check: bool) -> None:
        it = self.item
        if it is None or it["kind"] != "code" or self.busy:
            return
        self._save_draft()
        self.save_progress()
        self.busy = True
        self._print([("note", _t("Выполняется…"))])
        code, item_id = self.code(), it["id"]
        libs = libs_dir()
        out = self._queue

        def work() -> None:
            try:
                res = checker.run_code(self.course, code, it if check else None,
                                       python=lambda job: py_run.run_job(job, libs),
                                       web=web_run.run_job, page=it["page"])
            except Exception as exc:  # noqa: BLE001 — сбой стенда не должен вешать кнопку
                res = {**checker.EMPTY, "error": f"{type(exc).__name__}: {exc}"}
            out.put(("run", item_id, check, res))
        threading.Thread(target=work, daemon=True).start()
        self._poll()

    def _poll(self) -> None:
        try:
            kind, *rest = self._queue.get_nowait()
        except queue.Empty:
            if self.busy:
                self.after(60, self._poll)
            return
        self.busy = False
        if kind == "libs":
            self._libs_done(*rest)
            return
        item_id, check, res = rest
        if self.item is None or self.item["id"] != item_id:
            if check and not res["error"]:       # ученик ушёл на другой шаг — результат всё равно засчитать
                _, it = loader.find_item(self.course, item_id)
                progress.record(self.state, item_id, res["ok"], it["xp"])
                self.save_progress()
                self._refresh_marks()
            return
        self.show_result(check, res)

    def show_result(self, check: bool, res: dict) -> None:
        it = self.item
        body = [("", res["output"]), ("err", res["error"])]
        parts: list[tuple[str, str]] = []           # вердикт — первым, чтобы не уходил под прокрутку
        if check and res["ok"]:
            gained = progress.record(self.state, it["id"], True, it["xp"])
            parts.append(("ok", _t("✓ Задание выполнено!") + (f" +{gained} XP" if gained else "")))
            parts.append(("note", it["after"]))
            self.hint_level = 0
            self._refresh_marks()
        elif check:
            progress.record(self.state, it["id"], False, it["xp"])
            parts.append(("note", ("✗ " + res["message"]) if res["message"] else ""))
        elif res["message"]:
            parts.append(("note", res["message"]))
        elif not res["output"] and not res["error"] and not res["image"]:
            parts.append(("note", _t("Код выполнен, вывода нет.")))
        self._print(parts + body, res["image"])
        self.save_progress()

    def show_hint(self) -> None:
        """Подсказки по одной; последней — решение. Каждая снижает награду."""
        it = self.item
        if it is None or it["kind"] != "code":
            return
        hints = it["hint"]
        self.hint_level += 1
        shown = [("note", _t("Подсказка {0} из {1}: {2}").format(i + 1, len(hints), h))
                 for i, h in enumerate(hints[:self.hint_level])]
        if self.hint_level > len(hints):
            shown += [("ok", _t("Решение (сравни со своим и повтори сам):")), ("", it["solution"])]
            progress.note_hint(self.state, it["id"], progress.SOLUTION)
        else:
            progress.note_hint(self.state, it["id"], self.hint_level)
            if self.hint_level == len(hints):
                shown.append(("", _t("Дальше F3 покажет решение: награда уменьшится, а задание вернётся на повторение.")))
        self._print(shown)
        self.save_progress()

    # -- повторение ----------------------------------------------------------
    def start_review(self) -> None:
        self._save_draft()
        self.review = progress.due(self.state)
        if not self.review:
            self.step = 0
            self._refresh(menu=False)
            self._write([("h1", _t("Повторять пока нечего")),
                         ("md", _t("Решённые задания возвращаются через 1, 3, 7, 21 и 60 дней. "
                                   "Решено с подсказкой — вернётся уже завтра."))])
            return
        self._next_review()

    def _next_review(self) -> None:
        while self.review:
            item_id = self.review.pop(0)
            try:
                les, it = loader.find_item(self.course, item_id)
            except KeyError:                    # задание убрали из курса
                continue
            self.lesson_idx = self.lessons.index(les)
            self.step = les["items"].index(it) + 1
            self.reviewing = True
            self._refresh()
            return
        self.reviewing = False
        self.start_review()

    # -- библиотеки ----------------------------------------------------------
    def install_libs(self) -> None:
        """pip в отдельную папку тренажёра — только по нажатию кнопки."""
        it = self.item
        lost = missing_libs(it) if it else []
        if not lost or self.busy:
            return
        self.busy = True
        libs = libs_dir()
        self._print([("note", _t("Устанавливаю {0} — это может занять несколько минут…").format(", ".join(lost)))])
        out = self._queue

        def work() -> None:
            try:
                p = subprocess.run(py_run.install_command(lost, libs), capture_output=True, text=True,
                                   encoding="utf-8", errors="replace", timeout=1800,
                                   creationflags=getattr(subprocess, "CREATE_NO_WINDOW", 0))
                out.put(("libs", p.returncode == 0, (p.stderr or p.stdout)[-1500:]))
            except (OSError, subprocess.SubprocessError) as exc:
                out.put(("libs", False, str(exc)))
        threading.Thread(target=work, daemon=True).start()
        self._poll()

    def _libs_done(self, ok: bool, log: str) -> None:
        if ok:
            self._show()
            self._print([("ok", _t("✓ Библиотеки установлены."))])
        else:
            self._print([("err", _t("Установить не удалось:")), ("", log)])

    # -- оболочка ------------------------------------------------------------
    def help_level_id(self) -> str | None:
        return None

    def on_help(self) -> bool:
        """F1: как устроен курс — прямо на странице урока."""
        self.open_step(0)
        self._write([("h1", _t("Как устроен курс")), ("md", _t(
            "- Урок — это теория и задания. Шаги урока — кнопками сверху, уроки — списком слева.\n"
            "- «Выполнить» просто запускает код, «Проверить» сверяет результат с ожидаемым.\n"
            "- Засчитывается любой верный способ, а не один-единственный текст.\n"
            "- Подсказки открываются по одной и снижают награду. Последней идёт решение.\n"
            "- Решённое возвращается в «Повторение» через 1, 3, 7, 21 и 60 дней.\n"
            "- Черновики сохраняются. «ЗАНОВО» возвращает исходный код текущего задания, прогресс не стирает."))])
        return True

    def restart(self) -> None:
        """«ЗАНОВО»: исходный код текущего задания. Прогресс курса не трогаем."""
        it = self.item
        if it is not None and it["kind"] == "code":
            self.state["drafts"].pop(it["id"], None)
            self._set_code("", it)
            self._print([])
        elif it is not None:
            self._show()

    def on_key(self, e: tk.Event) -> None:
        k = e.keysym
        if k == "F5":
            self.run_free()
        elif k == "F3":
            self.show_hint()
        elif k in ("Return", "KP_Enter") and (getattr(e, "state", 0) or 0) & 0x4:
            self.run_check()
        elif k.isdigit() and self.item is not None and self.item["kind"] == "quiz":
            n = int(k) - 1
            if 0 <= n < len(self.item["options"]):
                self.answer(n)

    def schedule_tick(self) -> None:
        """Курс рисуется виджетами: перерисовка по таймеру не нужна."""

    def stop(self) -> None:
        super().stop()
        self._save_draft()
        self.save_progress()


def _course(course_id: str, title: str) -> type[CourseGame]:
    return type(f"{course_id.title()}Course", (CourseGame,),
                {"course": course_id, "game_id": f"course_{course_id}", "title": title})


SqlCourse = _course("sql", _t("SQL · РЕЛЯЦИОННЫЕ БАЗЫ"))
MongoCourse = _course("mongo", _t("MONGODB · NOSQL"))
PythonCourse = _course("python", _t("PYTHON"))
GolangCourse = _course("golang", _t("GOLANG"))
DataScienceCourse = _course("datascience", _t("DATA SCIENCE · NUMPY, PANDAS, MATPLOTLIB"))
MlCourse = _course("ml", _t("МАШИННОЕ ОБУЧЕНИЕ"))
PytorchCourse = _course("pytorch", _t("PYTORCH"))
NeuralCourse = _course("neural", _t("НЕЙРОННЫЕ СЕТИ"))
AlgorithmsCourse = _course("algorithms", _t("АЛГОРИТМЫ И СТРУКТУРЫ ДАННЫХ"))
PatternsCourse = _course("patterns", _t("ПАТТЕРНЫ ПРОЕКТИРОВАНИЯ · SOLID"))
ArchitectureCourse = _course("architecture", _t("АРХИТЕКТУРА ПО"))
HtmlCourse = _course("html", _t("HTML"))
CssCourse = _course("css", _t("CSS"))
JavascriptCourse = _course("javascript", _t("JAVASCRIPT"))
NetworksCourse = _course("networks", _t("КОМПЬЮТЕРНЫЕ СЕТИ"))
