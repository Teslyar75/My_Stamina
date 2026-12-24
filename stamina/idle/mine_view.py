"""Настройки → СЛАЙДЫ: добавить свои фотографии и править их список."""
from __future__ import annotations

import queue
import threading
import tkinter as tk
from pathlib import Path
from tkinter import filedialog, messagebox

from stamina import theme
from stamina.hud import HudButton, px
from stamina.i18n import t as _t
from stamina.idle import mine

COLS, ROWS = 4, 2
PAGE = COLS * ROWS


class MineView(tk.Frame):
    def __init__(self, master, app) -> None:
        super().__init__(master, bg=theme.PANEL)
        self.app = app
        self.page = 0
        self.busy = False
        self._pics: list = []
        self._names: dict[str, tuple] = {}
        self._notes: list[str] = []
        head = tk.Frame(self, bg=theme.PANEL)
        head.pack(fill=tk.X, pady=(px(6), px(4)))
        self.btn_add = HudButton(head, _t("＋ ДОБАВИТЬ ФОТО"), self.pick, height=30, font_size=9, color=theme.AMBER)
        self.btn_add.pack(side=tk.LEFT)
        self.info = tk.Label(head, bg=theme.PANEL, fg=theme.MUTED, font=theme.font(9), anchor="w", justify="left")
        self.info.pack(side=tk.LEFT, padx=px(10))
        self.btn_next = HudButton(head, "▶", lambda: self.turn(1), width=34, height=30, font_size=9)
        self.btn_next.pack(side=tk.RIGHT)
        self.pages = tk.Label(head, bg=theme.PANEL, fg=theme.TEXT, font=theme.font(9))
        self.pages.pack(side=tk.RIGHT, padx=px(6))
        self.btn_prev = HudButton(head, "◀", lambda: self.turn(-1), width=34, height=30, font_size=9)
        self.btn_prev.pack(side=tk.RIGHT)
        self.note = tk.Label(self, bg=theme.PANEL, fg=theme.AMBER, font=theme.font(9), anchor="w", justify="left",
                             wraplength=px(900))
        self.grid_box = tk.Frame(self, bg=theme.PANEL)
        self.grid_box.pack(fill=tk.X)
        for c in range(COLS):
            self.grid_box.columnconfigure(c, weight=1, uniform="slides")
        self.draw()

    # -- добавление ------------------------------------------------------------
    def pick(self) -> None:
        if self.busy:
            return
        if mine.Image is None:
            messagebox.showinfo(_t("Мои фотографии"), _t("Для своих фотографий нужна библиотека Pillow."), parent=self)
            return
        files = filedialog.askopenfilenames(parent=self, title=_t("Фотографии для слайдов"),
                                            filetypes=[(_t("Картинки"), mine.EXTS), (_t("Все"), "*.*")])
        if files:
            self.add_files(list(files))

    def add_files(self, files: list[str]) -> None:
        """Копии готовит поток, список меняет только окно."""
        self.busy = True
        self._notes = []
        self.btn_add.set_enabled(False)
        q: queue.Queue = queue.Queue()
        d = mine.folder()

        def work() -> None:
            for f in files:
                try:
                    q.put((f, mine.prepare(f, d)))
                except Exception:  # noqa: BLE001 — битый или чужой формат: назовём файл и пойдём дальше
                    q.put((f, None))
            q.put(None)

        threading.Thread(target=work, daemon=True).start()
        self._poll(q, len(files), {"new": 0, "dup": 0, "over": 0, "bad": [], "seen": 0})

    def _poll(self, q, total: int, st: dict) -> None:
        if not self.winfo_exists():
            return
        try:
            while True:
                got = q.get_nowait()
                if got is None:
                    self._added(st)
                    return
                st["seen"] += 1
                f, item = got
                if item is None:
                    st["bad"].append(Path(f).name)
                elif any(i["id"] == item["id"] for i in mine.load()):
                    st["dup"] += 1
                elif len(mine.load()) >= mine.LIMIT:
                    st["over"] += 1
                    for p in (item["path"], item["thumb"]):
                        Path(p).unlink(missing_ok=True)
                else:
                    mine.add(item)
                    st["new"] += 1
        except queue.Empty:
            pass
        self.info.configure(text=_t("Добавляю: {0} из {1}").format(st["seen"], total))
        self.after(80, lambda: self._poll(q, total, st))

    def _added(self, st: dict) -> None:
        self.busy = False
        self.btn_add.set_enabled(True)
        self._notes = [_t("Добавлено: {0}").format(st["new"])]
        if st["dup"]:
            self._notes.append(_t("уже были в списке: {0}").format(st["dup"]))
        if st["over"]:
            self._notes.append(_t("не поместились: {0} (не больше {1})").format(st["over"], mine.LIMIT))
        if st["bad"]:
            names = ", ".join(st["bad"][:3]) + (" …" if len(st["bad"]) > 3 else "")
            self._notes.append(_t("не удалось прочитать: {0}").format(names))
        self.page = 10 ** 6 if st["new"] else self.page      # новые — в конце, туда и ведём
        self.draw()

    # -- список ------------------------------------------------------------------
    def turn(self, delta: int) -> None:
        self.page += delta
        self.draw()

    def draw(self) -> None:
        self.commit_names()
        for w in self.grid_box.winfo_children():
            w.destroy()
        self._pics, self._names = [], {}
        items = mine.load()
        last = max(0, (len(items) - 1) // PAGE)
        self.page = max(0, min(self.page, last))
        shown = sum(i["on"] for i in items)
        self.info.configure(text=_t("В списке: {0} · показываются: {1}").format(len(items), shown) if items else
                            _t("Пока пусто. Добавьте одну или сразу несколько фотографий с компьютера."))
        if self._notes:
            self.note.configure(text=" · ".join(self._notes))
            self.note.pack(fill=tk.X, before=self.grid_box)
        else:
            self.note.pack_forget()
        self.pages.configure(text=f"{self.page + 1} / {last + 1}" if last else "")
        self.btn_prev.set_enabled(self.page > 0)
        self.btn_next.set_enabled(self.page < last)
        first = self.page * PAGE
        for n, it in enumerate(items[first:first + PAGE]):
            self._card(n, first + n, len(items), it)

    def _card(self, n: int, pos: int, total: int, it: dict) -> None:
        card = tk.Frame(self.grid_box, bg=theme.PANEL, highlightthickness=1, highlightbackground=theme.LINE)
        card.grid(row=n // COLS, column=n % COLS, sticky="nsew", padx=px(3), pady=px(3))
        try:
            from PIL import ImageTk
            with mine.Image.open(it["thumb"]) as im:
                im = im.convert("RGB").resize((px(160), px(90)))
            if not it["on"]:
                im = im.point(lambda v: int(v * 0.35))
            pic = ImageTk.PhotoImage(im, master=self)
            self._pics.append(pic)
            tk.Label(card, image=pic, bg=theme.PANEL, bd=0).pack(pady=(px(4), px(2)))
        except Exception:  # noqa: BLE001 — нет миниатюры: карточка остаётся рабочей
            tk.Label(card, text="▧", bg=theme.PANEL, fg=theme.MUTED, font=theme.font(28)).pack(pady=px(4))
        var = tk.StringVar(value=it["name"])
        ent = tk.Entry(card, textvariable=var, bg=theme.BG, fg=theme.TEXT, insertbackground=theme.TEXT, bd=0,
                       font=theme.font(9), justify="center", highlightthickness=1,
                       highlightbackground=theme.LINE, highlightcolor=theme.CYAN)
        ent.pack(fill=tk.X, padx=px(6), ipady=px(2))
        ent.bind("<Return>", lambda _e: (self.commit_names(), self.focus_set(), "break")[2])
        ent.bind("<FocusOut>", lambda _e: self.commit_names())
        self._names[it["id"]] = (var, it["name"])
        row = tk.Frame(card, bg=theme.PANEL)
        row.pack(pady=px(4))
        pid = it["id"]
        for text, cmd, on in (("◀", lambda: self.act(mine.move, pid, -1), pos > 0),
                              ("▶", lambda: self.act(mine.move, pid, 1), pos < total - 1)):
            b = HudButton(row, text, cmd, width=28, height=26, font_size=8)
            b.set_enabled(on)
            b.pack(side=tk.LEFT, padx=px(1))
        b = HudButton(row, _t("● ПОКАЗ") if it["on"] else _t("○ СКРЫТО"),
                      lambda: self.act(mine.update, pid, on=not it["on"]), width=84, height=26, font_size=8)
        b.set_active(it["on"])
        b.pack(side=tk.LEFT, padx=px(1))
        HudButton(row, "✕", lambda: self.ask_remove(it), width=28, height=26, font_size=8,
                  color=theme.RED).pack(side=tk.LEFT, padx=px(1))

    def act(self, fn, *args, **kw) -> None:
        self.commit_names()
        self._notes = []
        fn(*args, **kw)
        self.draw()

    def commit_names(self) -> None:
        """Сохранить исправленные подписи (Enter, уход из поля, любая другая кнопка)."""
        for pid, (var, old) in list(self._names.items()):
            new = var.get()
            if new != old:
                self._names[pid] = (var, new)
                mine.update(pid, name=new)

    def ask_remove(self, it: dict) -> None:
        if messagebox.askyesno(_t("Мои фотографии"),
                               _t("Убрать «{0}» из слайдов?\nИсходный файл на компьютере останется.").format(it["name"]),
                               parent=self):
            self.act(mine.remove, it["id"])
