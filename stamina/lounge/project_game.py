"""Экран большого проекта «Мастерской»: теория и вопросы — как в курсах, а код живёт в папке ученика.

Шаги (``courses/project.py``): «файл» ученик пишет сам в своём редакторе, «готовое» программа кладёт в
проект, «сделать» — команды в терминале. «Проверить» смотрит в папку проекта, а не в окно программы.
"""
from __future__ import annotations

import threading
import tkinter as tk
from pathlib import Path
from tkinter import filedialog

from stamina.hud import HudButton
from stamina.i18n import t as _t
from stamina import theme
from stamina.theme import AMBER, BG, BG2, CYAN, GREEN, px

from .course_game import _COMMENT, _WORDS, LANG_NAMES, CourseGame
from .courses import loader, progress, project

_WORDS["project"] = _WORDS["js"] + " type interface string number boolean void keyof readonly as satisfies"
_COMMENT["project"] = _COMMENT["js"]
LANG_NAMES["project"] = "TypeScript · React Native"
NEVER = 3650 * 86400            # шаг проекта не повторяют: файл уже написан


class ProjectGame(CourseGame):
    """Проект по шагам. ``course`` — и текст уроков, и папка с образцами."""

    def _build_view(self) -> None:
        super()._build_view()
        self.file_no = 0
        self.files: list[tuple[str, Path]] = []
        self.step_box = tk.Frame(self.body, bg=BG)
        row = tk.Frame(self.step_box, bg=BG)
        row.pack(fill=tk.X, pady=(0, px(6)))

        def btn(text, cmd, width, color):
            b = HudButton(row, text, cmd, height=32, font_size=9, width=width, color=color)
            b.pack(side=tk.LEFT, padx=(0, px(6)))
            return b

        self.btn_step = btn(_t("✓ ПРОВЕРИТЬ  Ctrl+Enter"), self.check_step, 210, GREEN)
        self.btn_give = btn(_t("ЗАПИСАТЬ В ПРОЕКТ"), self.give, 180, AMBER)
        self.btn_copy = btn(_t("КОПИРОВАТЬ"), self.copy, 120, CYAN)
        self.btn_prev = btn("◀", lambda: self.show_file(self.file_no - 1), 34, CYAN)
        self.btn_next = btn("▶", lambda: self.show_file(self.file_no + 1), 34, CYAN)
        self.lbl_file = tk.Label(row, text="", bg=BG, fg=AMBER, font=theme.font(10, True, mono=True), anchor="w")
        self.lbl_file.pack(side=tk.LEFT, fill=tk.X, expand=True)
        self.report = self._text(self.step_box, state=tk.DISABLED, bg="#0D1117", fg="#D7E0EA", height=1, wrap="word",
                                 font=theme.font(11, mono=True))
        for tag, color in (("ok", "#5BE08B"), ("err", "#FF8A80"), ("note", "#FFD166")):
            self.report.tag_configure(tag, foreground=color)
        self.sample = self._text(self.step_box, state=tk.DISABLED, bg=BG2, wrap="none",
                                 height=6, font=theme.font(12, mono=True))
        for tag in ("num", "kw", "op", "str", "com"):
            self.sample.tag_configure(tag, foreground=self.editor.tag_cget(tag, "foreground"))
        self.sample.box.pack(fill=tk.BOTH, expand=True)
        self.set_hint(_t("Ctrl+Enter — проверить · F1 — справка"))

    def build_tools(self) -> None:
        super().build_tools()
        self.btn_folder = HudButton(self.tools, _t("ПАПКА ПРОЕКТА"), self.pick_folder, height=30, font_size=9,
                                    width=150, color=AMBER)
        self.btn_folder.pack(side=tk.LEFT, padx=(0, px(8)), before=self.lbl_course)

    # -- папка ---------------------------------------------------------------
    @property
    def folder(self) -> str:
        return str(self.state.get("folder") or "")

    def pick_folder(self) -> None:
        got = filedialog.askdirectory(parent=self, title=_t("Папка вашего проекта"),
                                      initialdir=self.folder or str(Path.home()))
        if got:
            self.set_folder(got)

    def set_folder(self, folder: str) -> None:
        self.state["folder"] = str(folder)
        self.save_progress()
        self._labels()

    def _labels(self) -> None:
        super()._labels()
        due = self._due()
        self.btn_review.set_text(_t("ПОВТОРЕНИЕ · {0}").format(len(due)) if due else _t("ПОВТОРЕНИЕ"))
        done, total = len(progress.done_ids(self.state)), loader.item_count(self.course)
        where = Path(self.folder).name if project.valid_folder(self.folder) else _t("не выбрана")
        self.lbl_course.configure(text=_t("Шаги: {0} из {1} · папка: {2}").format(done, total, where))

    def _due(self) -> list[str]:
        """Повторяют вопросы, а не файлы."""
        out = []
        for item_id in progress.due(self.state):
            try:
                if loader.find_item(self.course, item_id)[1]["kind"] not in loader.STEPS:
                    out.append(item_id)
            except KeyError:
                continue
        return out

    # -- шаг -----------------------------------------------------------------
    def _is_step(self) -> bool:
        return self.item is not None and self.item["kind"] in loader.STEPS

    def _show(self) -> None:
        self.step_box.pack_forget()
        if not self._is_step():
            super()._show()
            if self.item is None and self.lesson_idx == 0:
                self._show_goal()
            return
        for w in (self.page.box, self.choices, self.work):
            w.pack_forget()
        it = self.item
        kind = it["kind"]
        self.files = [row for ref in it["paths"] for row in project.sources(self.course, ref)]
        title = {"file": _t("Напишите файл"), "take": _t("Возьмите готовое")}.get(kind) or it["title"]
        if len(self.files) == 1:
            title += " · " + self.files[0][0]
        self._write([("h1", title), ("md", it["prompt"])])
        lines = sum(1 + len(ln) // 95 for ln in it["prompt"].splitlines())
        self.page.configure(height=max(3, min(6, lines + 2)))       # место нужнее образцу
        self.page.box.pack(fill=tk.X)
        self.step_box.pack(fill=tk.BOTH, expand=True, pady=(px(6), 0))
        for b, on in ((self.btn_give, kind == "take"), (self.btn_prev, len(self.files) > 1),
                      (self.btn_next, len(self.files) > 1)):
            b.set_enabled(on)
        self._report([])
        if kind == "do":
            self.lbl_file.configure(text=_t("команды для терминала") if it["run"] else "")
            self._sample(it["run"])
        else:
            self.show_file(0)

    def _show_goal(self) -> None:
        """Первый урок открывается картинкой: вот что получится в конце."""
        shot = project.root(self.course) / "shot.png"
        try:
            image = self._goal = tk.PhotoImage(file=str(shot), master=self)
        except tk.TclError:
            return
        while image.width() > max(self.page.winfo_width() - px(40), px(420)):
            image = self._goal = image.subsample(2)
        self.page.configure(state=tk.NORMAL)
        self.page.insert("2.0", "\n")
        self.page.image_create("2.0", image=image)
        self.page.configure(state=tk.DISABLED)

    def show_file(self, no: int) -> None:
        if not self.files:
            return
        self.file_no = no % len(self.files)
        path, src = self.files[self.file_no]
        many = f"{self.file_no + 1}/{len(self.files)}  " if len(self.files) > 1 else ""
        self.lbl_file.configure(text=many + path)
        self._sample(_t("Картинка: {0}").format(path) if src.suffix in project.BINARY else src.read_text(encoding="utf-8"))

    def _sample(self, text: str) -> None:
        w = self.sample
        w.configure(state=tk.NORMAL)
        w.delete("1.0", tk.END)
        w.insert("1.0", text)
        for tag, rx in self._rules:
            for m in rx.finditer(text):
                w.tag_add(tag, f"1.0+{m.start()}c", f"1.0+{m.end()}c")
        w.configure(state=tk.DISABLED)
        w.yview_moveto(0)

    def _report(self, parts: list[tuple[str, str]]) -> None:
        w = self.report
        lines = sum(1 + len(ln) // 90 for _tag, text in parts for ln in text.splitlines())
        if lines:
            w.configure(height=max(1, min(6, lines)))
            w.box.pack(side=tk.BOTTOM, fill=tk.X, pady=(px(6), 0), before=self.sample.box)
        else:
            w.box.pack_forget()                 # нечего сказать — место образцу
        w.configure(state=tk.NORMAL)
        w.delete("1.0", tk.END)
        for tag, text in parts:
            if text:
                w.insert(tk.END, text.rstrip() + "\n", tag)
        w.configure(state=tk.DISABLED)

    def copy(self) -> None:
        text = self.sample.get("1.0", "end-1c")
        self.clipboard_clear()
        self.clipboard_append(text)
        self._report([("ok", _t("Скопировано."))])

    def give(self) -> None:
        """Положить готовые файлы в проект и сразу проверить шаг."""
        it = self.item
        if it is None or it["kind"] != "take" or self.busy:
            return
        try:
            done = project.deliver(self.course, it, self.folder)
        except OSError as exc:
            self._report([("err", str(exc))])
            return
        self.check_step(_t("Записано файлов: {0}").format(len(done)))

    def check_step(self, before: str = "") -> None:
        it = self.item
        if not self._is_step() or self.busy:
            return
        self.busy = True
        self._report([("ok", before), ("note", _t("Проверяю…"))])
        folder, item_id, out = self.folder, it["id"], self._queue

        def work() -> None:
            try:
                ok, why = project.check(self.course, it, folder)
            except Exception as exc:  # noqa: BLE001 — сбой проверки не должен вешать кнопку
                ok, why = False, f"{type(exc).__name__}: {exc}"
            out.put(("step", item_id, before, ok, why))
        threading.Thread(target=work, daemon=True).start()
        self._poll_step()

    def _poll_step(self) -> None:
        if not self.winfo_exists():
            return
        if self._queue.empty():
            self.after(80, self._poll_step)
            return
        _kind, item_id, before, ok, why = self._queue.get_nowait()
        self.busy = False
        _les, it = loader.find_item(self.course, item_id)
        gained = progress.record(self.state, item_id, ok, it["xp"])
        if ok:
            progress.entry(self.state, item_id)["due"] = progress.time.time() + NEVER
        self.save_progress()
        self._refresh_marks()
        if self.item is None or self.item["id"] != item_id:
            return                              # ученик уже на другом шаге — засчитано молча
        if ok:
            self._report([("ok", before), ("ok", _t("✓ Готово!") + (f" +{gained} XP" if gained else "")),
                          ("note", it["after"]), ("", why)])
        else:
            self._report([("ok", before), ("err", "✗ " + _t("Пока не сходится.")), ("", why)])

    # -- клавиши и справка ----------------------------------------------------
    def run_check(self) -> None:
        self.check_step() if self._is_step() else super().run_check()

    def run_free(self) -> None:
        if not self._is_step():
            super().run_free()

    def start_review(self) -> None:
        self.review = self._due()
        if self.review:
            self._next_review()
            return
        self.step = 0
        self._refresh(menu=False)
        self._write([("h1", _t("Повторять пока нечего")),
                     ("md", _t("Вопросы возвращаются через 1, 3, 7, 21 и 60 дней."))])

    def on_help(self) -> bool:
        self.open_step(0)
        self._write([("h1", _t("Как устроен проект")), ("md", _t(
            "- Код вы пишете в своём редакторе, в своей папке. Выберите её кнопкой «ПАПКА ПРОЕКТА».\n"
            "- «Напишите файл»: ниже образец. Отступы, пустые строки и комментарии при проверке не важны.\n"
            "- «Возьмите готовое»: программа кладёт файлы сама. Если у вас уже есть такой файл с другим "
            "содержимым, он сохранится рядом с окончанием «.мой».\n"
            "- Команды выполняйте в терминале, открытом в папке проекта.\n"
            "- «Проверить» читает вашу папку и ничего в ней не меняет, кроме папок, которые создают сами проверки "
            "(например, dist)."))])
        return True


class PlayerProject(ProjectGame):
    course = "player"
    game_id = "project_player"
    title = _t("СВОЙ ПРОИГРЫВАТЕЛЬ")
