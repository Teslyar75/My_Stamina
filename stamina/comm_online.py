"""Экран общего чата, комнат и личных диалогов «Эфира» (данные — `stamina/comm_net.py`).

Сеть живёт в двух фоновых потоках: один ведёт переписку по порядку, другой носит картинки.
Окно только раздаёт им работу и раз в 150 мс забирает готовое.
"""
from __future__ import annotations

import io
import queue
import re
import threading
import time
import tkinter as tk
import webbrowser
from pathlib import Path

from stamina import comm_net, compose, i18n, shots, theme
from stamina.adapt import make_vscroll
from stamina.hud import HudButton, HudPanel
from stamina.i18n import t as _t
from stamina.pilot_screens import Modal
from stamina.prompt_box import PromptBox, hud_colors
from stamina.theme import AMBER, BG, BG2, CYAN, MUTED, PANEL, TEXT, px
from stamina.voice.mic import MicControl

ACCENTS = ("cyan", "amber", "green", "red", "purple")
MODES = ("general", "rooms", "dm", "moderation")
POLL, POLL_FAST, POLL_MAX = 3.0, 1.0, 30.0
THUMB = 150
MAX_FILES = 4
#: Та же разметка, что в вебе: ссылка, `код`, **жирный**, *курсив*.
TOKEN = re.compile(r"(https?://[^\s<>\"]+)|`([^`\n]+)`|\*\*([^*\n]+)\*\*|\*([^*\s][^*\n]*)\*")
LANGS = ("ru", "uk", "en", "de", "es", "fr", "it")


def _label(master, text="", *, fg=None, size=9, bold=False, bg=None, **kw):
    return tk.Label(master, text=text, fg=TEXT if fg is None else fg, bg=BG if bg is None else bg,
                    font=theme.font(size, bold), **kw)


class Worker:
    """Очередь работ в одном потоке. Поток появляется с первой работой."""

    def __init__(self, name: str, results: queue.SimpleQueue) -> None:
        self.name, self.results = name, results
        self.jobs: queue.SimpleQueue = queue.SimpleQueue()
        self.thread: threading.Thread | None = None

    def put(self, work, done) -> None:
        self.jobs.put((work, done))
        if self.thread is None:
            self.thread = threading.Thread(target=self._run, name=self.name, daemon=True)
            self.thread.start()

    def stop(self) -> None:
        self.jobs.put(None)

    def _run(self) -> None:
        while (job := self.jobs.get()) is not None:
            work, done = job
            try:
                self.results.put((done, work(), None))
            except Exception as exc:  # noqa: BLE001 — причину показывает экран
                self.results.put((done, None, exc))


class Ask(Modal):
    """Вопрос с «да» и «отмена»; с `field` — ещё и строка ответа. Итог: текст или None."""

    def __init__(self, master, text: str, yes: str, field: str = "") -> None:
        super().__init__(master, _t("ЭФИР"))
        _label(self.body, text, size=10, bg=PANEL, wraplength=px(420), justify="left").pack(anchor="w")
        self.value = tk.StringVar(self)
        if field:
            _label(self.body, field, fg=MUTED, bg=PANEL).pack(anchor="w", pady=(px(8), 0))
            entry = tk.Entry(self.body, textvariable=self.value, bg=BG2, fg=TEXT, insertbackground=TEXT,
                             font=theme.font(10), relief=tk.FLAT)
            entry.pack(fill=tk.X, pady=px(4), ipady=px(3))
            entry.focus_set()
        row = tk.Frame(self.body, bg=PANEL)
        row.pack(anchor="e", pady=(px(10), 0))
        HudButton(row, yes.upper(), self._yes, height=32, color=AMBER).pack(side=tk.LEFT, padx=(0, px(8)))
        HudButton(row, _t("Отмена").upper(), self.cancel, height=32).pack(side=tk.LEFT)
        self.bind("<Return>", lambda _e: self._yes())

    def _yes(self) -> None:
        self.result = self.value.get().strip()
        self.destroy()


class OnlineChat(tk.Frame):
    """Одна открытая комната: список слева (комнаты или диалоги), лента, поле ввода."""

    def __init__(self, master, app, on_change=lambda: None, compact: bool = False) -> None:
        """`compact` — небольшое окно: вместо двух колонок видно либо список, либо диалог."""
        super().__init__(master, bg=BG)
        self.compact = compact
        self.app, self.on_change = app, on_change
        self.client = comm_net.Client(app)
        self.chat: comm_net.Chat | None = None
        self.key: tuple = ()
        self.mode = "general"
        self.last: dict[str, int] = {}              # последняя комната вкладки
        self.reply: dict | None = None
        self.editing: dict | None = None
        self.files: list[tuple[bytes, object]] = []  # картинки к сообщению: только в памяти
        self.flips: dict[int, bool] = {}            # пилот сам выбрал: перевод или оригинал
        self.photos: dict[int, object] = {}
        self._loading: set[int] = set()
        self._tags: list[str] = []
        self._draft_key = ""
        self._mod: dict | None = None
        self._force = True                          # показать конец ленты при следующей отрисовке
        self._at_end = True
        self._drawn = False
        self._jump_to = 0
        self._polling = False
        self._next, self._pause = 0.0, POLL
        self._busy = 0
        self._rows: list[dict] = []
        self._results: queue.SimpleQueue = queue.SimpleQueue()
        self._talk = Worker("comm-talk", self._results)
        self._pics = Worker("comm-pics", self._results)
        self._build()
        self._timer = self.after(150, self._tick)

    # -- разметка
    def _build(self) -> None:
        self.side = tk.Frame(self, bg=BG, width=px(210))
        self.side.pack_propagate(False)
        self.dm_row = tk.Frame(self.side, bg=BG)
        edge = {"bg": BG2, "fg": TEXT, "insertbackground": TEXT, "font": theme.font(10), "relief": tk.FLAT,
                "highlightthickness": 1, "highlightbackground": theme.LINE, "highlightcolor": CYAN}
        self.dm_name = tk.Entry(self.dm_row, **edge)
        self.dm_name.pack(side=tk.LEFT, fill=tk.X, expand=True, ipady=px(4))
        self.dm_name.bind("<Return>", lambda _e: self._open_dm())
        HudButton(self.dm_row, "＋", self._open_dm, width=34, height=30, color=AMBER).pack(side=tk.LEFT, padx=(px(4), 0))
        self.dm_hint = _label(self.side, _t("Позывной пилота"), fg=MUTED, size=8)
        self.list = tk.Listbox(self.side, bg=PANEL, fg=TEXT, font=theme.font(10), relief=tk.FLAT, bd=0,
                               highlightthickness=1, highlightbackground=BG2, highlightcolor=CYAN,
                               selectbackground=BG2, selectforeground=AMBER, activestyle="none", exportselection=False, height=3)
        self.list.pack(side=tk.BOTTOM, fill=tk.BOTH, expand=True, pady=(px(4), 0))
        self.list.bind("<<ListboxSelect>>", lambda _e: self._pick())
        self.blocked = HudButton(self.side, _t("Заблокированные").upper(), self._blocked_menu, height=28, font_size=8, color=MUTED)

        self.main = tk.Frame(self, bg=BG)
        self.main.pack(side=tk.RIGHT, fill=tk.BOTH, expand=True)
        # Ввод — к низу и до ленты, иначе на низком окне лента вытеснит его за край.
        self.foot = tk.Frame(self.main, bg=BG)
        self.foot.pack(side=tk.BOTTOM, fill=tk.X, pady=(px(4), 0))
        self.about = _label(self.foot, "", fg=CYAN, anchor="w", cursor="hand2")
        self.about.bind("<Button-1>", lambda _e: self._cancel_about())
        self.tray = tk.Frame(self.foot, bg=BG)
        self.note = _label(self.foot, "", fg=AMBER, anchor="w", justify="left", wraplength=px(320 if self.compact else 820))
        self.input_row = tk.Frame(self.foot, bg=BG)
        self.entry = PromptBox(self.input_row, on_send=self._send, font=theme.font(11), colors=hud_colors())
        for seq in ("<Control-v>", "<Control-V>"):
            self.entry.bind_text(seq, self._paste)
        for seq in ("<Control-Shift-S>", "<Control-Shift-s>"):
            self.entry.bind_text(seq, self._window_shot)
        store = getattr(self.app, "store", None)
        self.mic = MicControl(self.input_row, on_text=lambda s: s and self.entry.insert_text(s),
                              on_status=lambda s, color=None: self._say(s, color or MUTED), label=_t("ГОЛОС"), height=36,
                              font_size=10, settings=getattr(store, "settings", None),
                              save=getattr(store, "save_settings", None))
        self.send_btn = HudButton(self.input_row, "➤" if self.compact else _t("ОТПРАВИТЬ"), self._send, height=36,
                                  width=36 if self.compact else None, font_size=11)
        self.attach_btn = HudButton(self.input_row, "📎", self._pick_files, height=36, width=36, font_size=11)
        if not self.compact:
            self.mic.hold_button.pack(side=tk.RIGHT, padx=(px(6), 0))
            self.mic.button.pack(side=tk.RIGHT)
        self.send_btn.pack(side=tk.RIGHT, padx=(0, px(8)))
        self.attach_btn.pack(side=tk.RIGHT, padx=(0, px(8)))
        self.entry.pack(side=tk.LEFT, fill=tk.BOTH, expand=True, padx=(0, px(8)))

        self.tools = tk.Frame(self.main, bg=BG)
        if not self.compact:
            self.tools.pack(side=tk.TOP, fill=tk.X)
        self.find = tk.Entry(self.tools, width=22, **edge)
        self.find.pack(side=tk.LEFT, ipady=px(4))
        self.find.bind("<Return>", lambda _e: self._search())
        self.find.bind("<Escape>", lambda _e: (self.find.delete(0, tk.END), self._to_end()) and None)
        HudButton(self.tools, "🔍", self._search, width=34, height=30).pack(side=tk.LEFT, padx=px(4))
        _label(self.tools, _t("Поиск в этом чате"), fg=MUTED, size=8).pack(side=tk.LEFT)
        self.auto_btn = HudButton(self.tools, "⇄ " + _t("Автоперевод").upper(), self._toggle_auto, height=30, font_size=9)
        self.pop_btn = HudButton(self.tools, "↗ " + _t("В окне").upper(), self._pop, height=30, font_size=9)
        self.end_btn = HudButton(self.tools, _t("К новым сообщениям").upper() + " ↓", self._to_end, height=30, font_size=9, color=AMBER)
        self.bar = tk.Frame(self.main, bg=BG)
        self.panel = HudPanel(self.main, title=" ")
        self.panel.pack(side=tk.TOP, fill=tk.BOTH, expand=True, pady=(px(4), 0))
        sb = make_vscroll(self.panel.body)
        sb.pack(side=tk.RIGHT, fill=tk.Y)
        self.text = tk.Text(self.panel.body, wrap=tk.WORD, bg=PANEL, fg=TEXT, relief=tk.FLAT, font=theme.font(10),
                            padx=px(8), pady=px(6), cursor="arrow", height=6, state=tk.DISABLED, highlightthickness=0, bd=0,
                            yscrollcommand=sb.set)
        self.text.pack(fill=tk.BOTH, expand=True)
        sb.configure(command=self.text.yview)
        self.text.bind("<Configure>", lambda _e: self._at_end and self.text.see(tk.END))

    # -- работа в фоне
    def _run(self, work, done=None, quiet: bool = False) -> None:
        """Сеть — в фоне; ошибку говорим строкой у поля ввода."""
        self._busy += 1

        def ready(value, exc) -> None:
            self._busy -= 1
            if exc is not None and not quiet:
                self._say(comm_net.error_text(exc), AMBER)
            if done is not None:
                done(value, exc)
            self.render()

        self._talk.put(work, ready)

    def _tick(self) -> None:
        self._timer = self.after(150, self._tick)
        while True:
            try:
                done, value, exc = self._results.get_nowait()
            except queue.Empty:
                break
            done(value, exc)
        try:
            self.mic.poll()
        except Exception:  # noqa: BLE001
            pass
        if self.winfo_ismapped() and self.chat and self.mode != "moderation" and not self._polling and time.monotonic() >= self._next:
            self._poll()

    def _poll(self) -> None:
        self._polling = True
        chat = self.chat

        def done(changed, exc) -> None:
            self._polling = False
            if chat is not self.chat:
                return
            if exc is None:
                self._pause = POLL
                if chat.room is None:
                    self._choose()
            else:
                was, chat.online = chat.online, False
                self._pause = min(POLL_MAX, self._pause * 2)
                changed = was is not False
                if isinstance(exc, comm_net.SyncError) and exc.status == 404 and chat.state:
                    chat.state = None               # диалог исчез: пилота стёрли
            self._next = time.monotonic() + (POLL_FAST if chat.waiting() else self._pause)
            if changed:
                self.render()

        self._talk.put(chat.poll, done)

    # -- какая комната открыта
    def show(self, mode: str) -> None:
        """Вкладка общего чата, комнат, личных или модерации."""
        cur = self.client.pilot()
        key = (cur[0]["id"], self.client.server()) if cur else ()
        if key != self.key or self.chat is None and cur:
            if self.chat:
                self.chat.close()
            if self.key:                        # другой пилот или сервер: номера комнат там свои
                self.last = {}
            self.key = key
            lang = i18n.language()
            self.chat = comm_net.Chat(self.client, cur[1], lang if lang in LANGS else "en") if cur else None
            self.photos.clear()
            self._reset_input()
        if mode != self.mode:
            self._reset_input()
        self.mode = mode
        self._next = 0.0
        if not self.compact:
            self.side.pack_forget()
        if mode in ("rooms", "dm") and not self.compact:
            self.side.pack(side=tk.LEFT, fill=tk.Y, padx=(0, px(8)), before=self.main)
        for w in (self.dm_hint, self.dm_row, self.blocked):
            w.pack_forget()
        if mode == "dm":
            # до списка: на низком окне он занял бы всю высоту
            self.dm_hint.pack(side=tk.TOP, anchor="w", before=self.list)
            self.dm_row.pack(side=tk.TOP, fill=tk.X, before=self.list)
        if mode == "moderation":
            self._mod = None
            if self.chat:
                self._moderate(self.chat.moderation)
        self._choose()

    def _choose(self) -> None:
        """Комната вкладки: прежняя, а если её нет — первая."""
        if self.chat is None or self.mode == "moderation":
            if self.chat:
                self.chat.enter(None)
            return self.render()
        if self.mode == "dm":
            rows = [{"id": d["id"], "dm": True} for d in self.chat.dms]
        else:
            rows = [r for r in self.chat.rooms if (r["slug"] == "general") == (self.mode == "general")]
        want = self.last.get(self.mode)
        room = next((r for r in rows if r["id"] == want), None if self.mode == "dm" else rows[0] if rows else None)
        self._enter(room)

    def _enter(self, room: dict | None) -> None:
        chat = self.chat
        now = chat.room
        if room and now and room["id"] == now["id"]:
            return self.render()
        self._reset_input()
        self._force = True
        chat.enter({k: room[k] for k in ("id", "slug", "dm") if k in room} if room else None)
        if room:
            self.last[self.mode] = room["id"]
            if chat.state:
                self._run(chat.load, quiet=True)
        self.render()

    def _pick(self) -> None:
        sel = self.list.curselection()
        if sel and sel[0] < len(self._rows):
            self._enter(self._rows[sel[0]])
            self.focus_input()

    # -- отрисовка
    def render(self) -> None:
        if not self.winfo_exists():
            return
        self._draw_list()
        self._draw_bar()
        self._draw_foot()
        chat = self.chat
        titled = ""
        if chat and chat.room:
            d = chat.dm()
            titled = comm_net.room_name(chat.room["slug"]) if chat.room.get("slug") else d["pilot"]["callsign"] if d else ""
        self.panel.title = titled.upper() or " "
        self.panel._request_draw()
        self.auto_btn.pack_forget()
        self.end_btn.pack_forget()
        self.pop_btn.pack_forget()
        if chat and chat.dm():
            self.pop_btn.pack(side=tk.RIGHT)
        if self.compact:
            self._one_column(bool(chat and chat.room))
        if chat and chat.room and chat.room.get("slug") in ("general", "help"):
            self.auto_btn.set_color(AMBER if chat.auto else CYAN)
            self.auto_btn.pack(side=tk.RIGHT)
        if chat and (chat.found is not None or chat.newer):
            self.end_btn.pack(side=tk.RIGHT, padx=(0, px(6)))
        self._draw_feed()
        if chat and chat.state and chat.room and self.winfo_ismapped() and chat.items and not chat.newer \
                and chat.items[-1]["id"] > chat._read:
            self._talk.put(chat.mark_read, lambda _v, _e: self.on_change())
        self.on_change()

    def _one_column(self, talk: bool) -> None:
        shown, hidden = (self.main, self.side) if talk else (self.side, self.main)
        if not shown.winfo_manager() or hidden.winfo_manager():
            hidden.pack_forget()
            shown.pack(side=tk.RIGHT, fill=tk.BOTH, expand=True)

    def back(self) -> None:
        """Небольшое окно: из диалога к списку."""
        self.last.pop("dm", None)
        if self.chat:
            self._enter(None)

    def open_room(self, room: int) -> None:
        self.last["dm"] = room
        self.show("dm")

    def _pop(self) -> None:
        self.app.open_mini_chat(self.chat.room["id"])

    def _draw_list(self) -> None:
        chat = self.chat
        if chat is None or self.mode not in ("rooms", "dm"):
            return
        if self.mode == "rooms":
            rows = [r for r in chat.rooms if r["slug"] != "general"]
            names = [comm_net.room_name(r["slug"]) + (f"  ({r['unread']})" if r["unread"] else "") for r in rows]
        else:
            rows = [{**d, "dm": True} for d in chat.dms]
            names = [("✉ " if d["status"] == "request" else "") + d["pilot"]["callsign"]
                     + (f"  ({d['unread']})" if d["unread"] and not d["blocked"] else "") for d in chat.dms]
            if chat.state and chat.state["blocked"]:
                self.blocked.pack(side=tk.BOTTOM, fill=tk.X, pady=(px(4), 0), before=self.list)
            else:
                self.blocked.pack_forget()
        self._rows = rows
        if list(self.list.get(0, tk.END)) != names:
            self.list.delete(0, tk.END)
            self.list.insert(tk.END, *names)
        self.list.selection_clear(0, tk.END)
        for i, r in enumerate(rows):
            if chat.room and r["id"] == chat.room["id"]:
                self.list.selection_set(i)

    def _draw_bar(self) -> None:
        """Состояние личного диалога: запрос, ожидание, согласие на перевод."""
        for w in self.bar.winfo_children():
            w.destroy()
        self.bar.pack_forget()
        d = self.chat.dm() if self.chat else None
        if d is None or d["blocked"]:
            return
        name, buttons = d["pilot"]["callsign"], []
        if d["status"] == "request":
            text = _t("{0} хочет написать вам. Ответить и обменяться картинками можно после согласия.")
            buttons = [(_t("Принять"), lambda: self._run(lambda c=self.chat: c.answer(True), lambda *_: self.focus_input()), AMBER),
                       (_t("Отклонить"), lambda: self._run(lambda c=self.chat: c.answer(False), lambda *_: self._choose()), CYAN)]
        elif d["status"] == "sent":
            text = _t("Ждём, когда пилот {0} примет запрос.") if d["last_ts"] else \
                _t("Напишите первое сообщение: пилот {0} получит его как запрос на переписку.")
        else:
            text = {(True, True): _t("Перевод включён: тексты этого диалога уходят в Google."),
                    (True, False): _t("Вы разрешили перевод. Ждём согласия пилота {0}."),
                    (False, True): _t("{0} предлагает включить перевод. Тексты этого диалога будут уходить в Google."),
                    (False, False): _t("Перевод выключен. Он заработает, если согласятся оба: тексты будут уходить в Google."),
                    }[d["tr_mine"], d["tr_other"]]
            buttons = [(_t("Запретить перевод") if d["tr_mine"] else _t("Разрешить перевод"),
                        lambda on=not d["tr_mine"]: self._run(lambda c=self.chat: c.allow_translation(on)), CYAN)]
        self.bar.pack(side=tk.TOP, fill=tk.X, pady=(px(4), 0), before=self.panel)
        for label, cmd, color in reversed(buttons):
            HudButton(self.bar, label.upper(), cmd, height=28, font_size=8, color=color).pack(side=tk.RIGHT, padx=(px(6), 0))
        _label(self.bar, text.replace("{0}", name), fg=MUTED, anchor="w", justify="left",
               wraplength=px(210 if self.compact else 560)).pack(side=tk.LEFT, fill=tk.X, expand=True)

    def _draw_foot(self) -> None:
        chat = self.chat
        write = bool(chat and self.mode != "moderation" and chat.can_write())
        for w in (self.about, self.tray, self.note, self.input_row):
            w.pack_forget()
        if write:
            self.input_row.pack(side=tk.BOTTOM, fill=tk.X)
            d = chat.dm()
            if d and d["status"] == "sent" or self.editing:
                self.attach_btn.pack_forget()
            elif not self.attach_btn.winfo_manager():
                self.attach_btn.pack(side=tk.RIGHT, padx=(0, px(8)), after=self.send_btn)
            if self.files:
                self.tray.pack(side=tk.BOTTOM, fill=tk.X, pady=px(3))
            about = self.editing or self.reply
            if about:
                head = _t("Изменить") if self.editing else f"{_t('Ответить')}: {about['callsign']}"
                self.about.configure(text=f"✕  {head} — {about['text'][:70] or '🖼'}")
                self.about.pack(side=tk.BOTTOM, fill=tk.X)
        if self.note.cget("text"):
            self.note.pack(side=tk.BOTTOM, fill=tk.X)

    def _say(self, text: str, color=None) -> None:
        self.note.configure(text=text, fg=AMBER if color is None else color)
        if text and not self.note.winfo_manager():
            self.note.pack(side=tk.BOTTOM, fill=tk.X)

    def _act(self, label: str, cmd, *tags) -> None:
        """Слово-кнопка внутри ленты."""
        tag = f"a{len(self._tags)}"
        self._tags.append(tag)
        self.text.insert(tk.END, label, ("act", tag, *tags))
        self.text.tag_bind(tag, "<Button-1>", lambda _e: (cmd(), "break")[1])
        self.text.tag_bind(tag, "<Enter>", lambda _e: self.text.configure(cursor="hand2"))
        self.text.tag_bind(tag, "<Leave>", lambda _e: self.text.configure(cursor="arrow"))

    def _start(self) -> None:
        tx = self.text
        tx.configure(state=tk.NORMAL)
        tx.delete("1.0", tk.END)
        for tag in [x for x in tx.tag_names() if x != "sel"]:
            tx.tag_delete(tag)
        self._tags.clear()
        tx.tag_configure("time", foreground=theme.MUTED, font=theme.font(8))
        tx.tag_configure("hint", foreground=theme.MUTED, font=theme.font(10))
        tx.tag_configure("quote", foreground=theme.MUTED, font=theme.font(9), lmargin1=px(14), lmargin2=px(14))
        tx.tag_configure("body", foreground=theme.TEXT, font=theme.font(10))
        tx.tag_configure("act", foreground=theme.CYAN, font=theme.font(9, True))
        tx.tag_configure("mark", background=theme.BG2)
        tx.tag_configure("bold", foreground=theme.TEXT, font=theme.font(10, True))
        tx.tag_configure("italic", foreground=theme.TEXT, underline=False, font=(*theme.font(10)[:2], "italic"))
        tx.tag_configure("code", foreground=theme.TEXT, background=theme.BG2)
        tx.tag_raise("quote")
        for name in ACCENTS:
            tx.tag_configure(f"acc_{name}", foreground=getattr(theme, name.upper(), theme.CYAN), font=theme.font(10, True))

    def _draw_feed(self) -> None:
        tx, chat = self.text, self.chat
        if self.mode == "moderation":
            return self._draw_moderation()
        # Внизу держимся внизу; пилот ушёл вверх читать — остаёмся на том же сообщении.
        self._at_end = self._force or not self._drawn or tx.yview()[1] >= 0.999
        self._force = False
        anchor = next((g for g in tx.tag_names("@0,0") if g[0] == "m" and g[1:].isdigit()), None)
        self._start()
        if chat is None:
            tx.insert(tk.END, _t("Войдите в кабину пилота — тогда можно писать в эфир.") + "\n", "hint")
        elif chat.online is False:
            tx.insert(tk.END, (_t("Нет связи. Показаны последние сохранённые сообщения.") if chat.items else _t(
                "Чтобы открыть общий чат, войдите в аккаунт или запустите сайт Star Typing на этом компьютере.")) + "\n\n", "hint")
        rows = [] if chat is None else chat.items if chat.found is None else chat.found
        if chat and chat.state and not rows and not self._busy and not (chat.room and chat.queued_here()):
            tx.insert(tk.END, (_t("Ничего не найдено") if chat.found is not None else
                               _t("Здесь пока нет сообщений. Напишите первым.") if chat.room else
                               _t("Введите точный позывной или нажмите ⋯ у сообщения в общем чате и выберите «Написать лично».")
                               if chat.me.get("dm", True) else _t("Личные сообщения для этого аккаунта отключены.")) + "\n", "hint")
        if chat and chat.older and chat.found is None:
            self._act(_t("Показать более ранние") + "\n\n", self._older)
        for m in rows:
            self._draw_message(m)
        if chat and chat.found is None and not chat.newer:
            for r in chat.queued_here():
                tx.insert(tk.END, str((self.client.pilot() or ({},))[0].get("callsign", "")), "acc_cyan")
                tx.insert(tk.END, " ▸  " + (r.get("error") or _t("Отправится, когда появится связь")) + "   ", "time")
                self._act("✕", lambda c=r["client_id"]: (chat.drop_queued(c), self.render()))
                tx.insert(tk.END, "\n" + r["text"] + "\n\n", "hint")
        tx.configure(state=tk.DISABLED)
        self._drawn = bool(rows)
        if self._at_end:
            tx.see(tk.END)
        elif anchor and tx.tag_ranges(anchor):
            tx.yview(f"{anchor}.first")
        jump, self._jump_to = self._jump_to, 0
        if jump and tx.tag_ranges(f"m{jump}"):
            tx.tag_add("mark", f"m{jump}.first", f"m{jump}.last")
            tx.yview(f"m{jump}.first")

    def _draw_message(self, m: dict) -> None:
        tx, chat, tag = self.text, self.chat, f"m{m['id']}"
        live = not m["deleted"] and (not m["hidden"] or m["mine"])
        accent = m["accent"] if m["accent"] in ACCENTS else "cyan"
        tx.insert(tk.END, m["callsign"], (f"acc_{accent}", tag))
        when = time.strftime("%d.%m %H:%M", time.localtime(m["ts"]))
        tx.insert(tk.END, (" ▸" if m["mine"] else "") + f"  {when}" + (f" · {_t('изменено')}" if m["edited"] and live else "") + "   ",
                  ("time", tag))
        done = m["tr"]["text"] if m["tr"] and m["tr"]["state"] == "ok" and chat.can_translate() else ""
        want = self.flips.get(m["id"], chat.auto_here())
        if live and not m["hidden"]:
            if chat.can_translate() and (done or m["tr"] and m["tr"]["state"] == "fail" or comm_net.wants_translation(m, chat.lang)):
                self._act("⇄ " + (_t("Оригинал") if want and done else _t("Перевести")), lambda: self._flip(m, not (want and done)), tag)
                tx.insert(tk.END, "   ", tag)
            if chat.can_write():
                self._act("↩", lambda: self._about(reply=m), tag)
                tx.insert(tk.END, "   ", tag)
            self._act("⋯", lambda: self._menu(m, done if want and done else m["text"]), tag)
        tx.insert(tk.END, "\n", tag)
        if not live or m["hidden"]:
            tx.insert(tk.END, (_t("Сообщение удалено") if m["deleted"] else _t("Скрыто до решения модератора")) + "\n", ("hint", tag))
        if live:
            r = m["reply"]
            if r and r["gone"]:
                tx.insert(tk.END, "│ " + _t("Сообщение удалено") + "\n", ("quote", tag))
            elif r:
                self._act(f"│ {r['callsign']}: {' '.join(r['text'].split()) or '🖼'}\n", lambda: self._jump(r["id"]), "quote", tag)
            text = done if want and done else m["text"]
            if text:
                self._rich(text, tag)
            if want and m["tr"] and m["tr"]["state"] == "fail":
                tx.insert(tk.END, _t("Перевод недоступен") + "\n", ("time", tag))
            for f in m["files"]:
                self._draw_picture(f["id"], tag)
            if m["files"]:
                tx.insert(tk.END, "\n", tag)
            for x in m["reactions"]:
                self._act(f"{x['e']} {x['n']}{'·' if x['mine'] else ''}   ", lambda e=x["e"]: self._react(m, e), tag)
            if m["reactions"]:
                tx.insert(tk.END, "\n", tag)
        tx.insert(tk.END, "\n", tag)
        tx.tag_bind(tag, "<Button-3>", lambda _e: self._menu(m, done if want and done else m["text"]) if live and not m["hidden"] else None)

    def _rich(self, text: str, tag: str) -> None:
        at = 0
        for m in TOKEN.finditer(text):
            self.text.insert(tk.END, text[at:m.start()], ("body", tag))
            at = m.end()
            if m[1]:
                url = m[1].rstrip(".,;:!?)]")
                at = m.start() + len(url)
                self._act(url, lambda u=url: webbrowser.open(u), tag)
            else:
                self.text.insert(tk.END, m[2] or m[3] or m[4], ("code" if m[2] else "bold" if m[3] else "italic", tag))
        self.text.insert(tk.END, text[at:] + "\n", ("body", tag))

    # -- картинки ленты
    def _draw_picture(self, fid: int, tag: str) -> None:
        photo = self.photos.get(fid)
        if photo is None:
            self.text.insert(tk.END, "🖼 …  ", ("time", tag))
            self._fetch(fid)
            return
        if photo == "":
            self.text.insert(tk.END, "🖼 ✕  ", ("time", tag))
            return
        name = self.text.image_create(tk.END, image=photo, padx=px(3), pady=px(3))
        mine = f"p{fid}"
        self.text.tag_add(mine, f"{name}")
        self.text.tag_add(tag, f"{name}")
        self.text.tag_bind(mine, "<Button-1>", lambda _e: self._open(fid))

    def _fetch(self, fid: int) -> None:
        if fid in self._loading or self.chat is None:
            return
        self._loading.add(fid)
        chat = self.chat

        def done(raw, exc) -> None:
            self._loading.discard(fid)
            if isinstance(exc, comm_net.SyncError) and exc.status != 404:
                return                              # связь моргнула — спросим при следующей перерисовке
            if len(self.photos) > 300:
                self.photos.clear()
            self.photos[fid] = self._photo(raw, THUMB) if raw else ""
            if not self._loading:
                self.render()

        self._pics.put(lambda: chat.picture(fid, "thumb"), done)

    def _photo(self, raw: bytes, size: int):
        try:
            from PIL import Image, ImageTk
            im = Image.open(io.BytesIO(raw))
            im.thumbnail((px(size), px(size)))
            return ImageTk.PhotoImage(im, master=self.text)
        except Exception:  # noqa: BLE001 — нет Pillow или картинка не читается
            return ""

    def _open(self, fid: int) -> None:
        chat = self.chat

        def done(raw, exc) -> None:
            if exc is not None:
                return self._say(comm_net.error_text(exc))
            from PIL import Image

            from stamina import image_viewer
            im = Image.open(io.BytesIO(raw))
            im.load()
            image_viewer.show_image(self, Path(_t("Картинка")), im)

        self._pics.put(lambda: chat.picture(fid, "image"), done)

    # -- действия с сообщением
    def _flip(self, m: dict, on: bool) -> None:
        self.flips[m["id"]] = on
        if on and not (m["tr"] and m["tr"]["state"] == "ok"):
            self._run(lambda c=self.chat: c.translate([m["id"]]))
            self._next = time.monotonic() + POLL_FAST
        self.render()

    def _menu(self, m: dict, text: str) -> None:
        chat = self.chat
        menu = tk.Menu(self, tearoff=0, bg=PANEL, fg=TEXT, activebackground=BG2, activeforeground=AMBER, font=theme.font(10), bd=0)
        if chat.can_write():
            menu.add_command(label="↩  " + _t("Ответить"), command=lambda: self._about(reply=m))
            sub = tk.Menu(menu, tearoff=0, bg=PANEL, fg=TEXT, activebackground=BG2, font=theme.font(12), bd=0)
            for e in chat.state["limits"]["reactions"] if chat.state else ():
                sub.add_command(label=e, command=lambda e=e: self._react(m, e))
            menu.add_cascade(label="☺  " + _t("Реакция"), menu=sub)
        if text:
            menu.add_command(label=_t("Копировать"), command=lambda: (self.clipboard_clear(), self.clipboard_append(text)))
        if m["mine"]:
            menu.add_command(label=_t("Изменить"), command=lambda: self._about(edit=m))
            menu.add_command(label=_t("Удалить"), command=lambda: self._remove(m))
        else:
            if self.mode != "dm" and chat.me.get("dm"):
                menu.add_command(label=_t("Написать лично"), command=lambda: self._open_dm(m["author"]))
            menu.add_command(label=_t("Пожаловаться"), command=lambda: self._report(m))
            menu.add_command(label=_t("Заблокировать"), command=lambda: self._block(m))
            if self.mode != "dm" and chat.me.get("moderator"):
                menu.add_command(label="⚑  " + _t("Удалить"), command=lambda: self._run(lambda: chat.decide(m["id"], "delete")))
        try:
            menu.tk_popup(self.winfo_pointerx(), self.winfo_pointery())
        finally:
            menu.grab_release()

    def _react(self, m: dict, emoji: str) -> None:
        self._run(lambda c=self.chat: c.react(m["id"], emoji))

    def _remove(self, m: dict) -> None:
        if Ask(self, _t("Удалить сообщение?"), _t("Удалить")).run() is not None:
            self._run(lambda c=self.chat: c.remove(m))

    def _report(self, m: dict) -> None:
        text = _t("Пожаловаться на сообщение пилота {0}? Модератор увидит его текст и картинки.").replace("{0}", m["callsign"])
        why = Ask(self, text, _t("Пожаловаться"), _t("Что не так? (необязательно)")).run()
        if why is not None:
            self._run(lambda c=self.chat: c.report(m["id"], why[:300]),
                      lambda _v, exc: exc is None and self._say(_t("Жалоба отправлена модераторам."), CYAN))

    def _block(self, m: dict) -> None:
        text = _t("Заблокировать пилота {0}? Вы не увидите друг друга в личных, а его сообщения в общих чатах скроются.")
        if Ask(self, text.replace("{0}", m["callsign"]), _t("Заблокировать")).run() is not None:
            self._run(lambda c=self.chat: c.block(m["author"], True))

    def _blocked_menu(self) -> None:
        menu = tk.Menu(self, tearoff=0, bg=PANEL, fg=TEXT, activebackground=BG2, activeforeground=AMBER, font=theme.font(10), bd=0)
        for b in self.chat.state["blocked"]:
            menu.add_command(label=f"{_t('Разблокировать')}: {b['callsign']}",
                             command=lambda i=b["id"]: self._run(lambda c=self.chat: c.block(i, False)))
        try:
            menu.tk_popup(self.blocked.winfo_rootx(), self.blocked.winfo_rooty())
        finally:
            menu.grab_release()

    def _jump(self, mid: int) -> None:
        self._jump_to = mid
        self._run(lambda c=self.chat: c.load(around=mid))

    def _older(self) -> None:
        chat = self.chat
        if chat and chat.items:
            self._run(lambda: chat.load(before=chat.items[0]["id"]), quiet=True)

    def _to_end(self) -> None:
        self.find.delete(0, tk.END)
        self._force = True
        if self.chat and self.chat.room:
            self._run(self.chat.load)

    def _search(self) -> None:
        text = self.find.get().strip()
        if len(text) < 2 or not self.chat or not self.chat.room:
            return self._to_end()
        self._force = True
        self._run(lambda c=self.chat: c.search(text))

    def _toggle_auto(self) -> None:
        self.chat.auto = not self.chat.auto
        self.flips.clear()
        self.render()
        self._next = 0.0

    def _open_dm(self, pilot_id: int = 0) -> None:
        name = "" if pilot_id else self.dm_name.get().strip()
        if not self.chat or not (name or pilot_id):
            return

        def done(rid, exc) -> None:
            if exc is None:
                self.dm_name.delete(0, tk.END)
                self.last["dm"] = rid
                self.event_generate("<<CommDm>>") if self.mode != "dm" else self._choose()
                self.focus_input()

        self._run(lambda c=self.chat: c.open_dm(name, pilot_id), done)

    # -- ввод
    def _about(self, reply: dict | None = None, edit: dict | None = None) -> None:
        self.reply, self.editing = reply, edit
        if edit:
            self.entry.set(edit["text"])
        self._draw_foot()
        self.focus_input()

    def _cancel_about(self) -> None:
        if self.editing:
            self.entry.clear()
        self.reply = self.editing = None
        self._draw_foot()

    def _reset_input(self) -> None:
        self.entry.clear()
        self.reply = self.editing = None
        self.files.clear()
        self._draft_key = ""
        self._draw_tray()
        self.note.configure(text="")

    def focus_input(self) -> None:
        if self.input_row.winfo_manager() and self.entry.state() != "disabled":
            self.entry.focus_set()

    def _send(self) -> None:
        chat, text = self.chat, self.entry.get().strip()
        if not chat or not chat.can_write() or self.send_btn._enabled is False or not (text or self.files):
            return
        files, reply, edit = [raw for raw, _p in self.files], self.reply, self.editing
        if files and chat.online is False:
            return self._say(_t("Нет связи. Картинки можно отправить, когда она появится."))
        self._say("")
        self.send_btn.set_enabled(False)
        # повтор после обрыва идёт с тем же ключом: второго сообщения не будет
        self._draft_key = self._draft_key or comm_net.uuid.uuid4().hex
        key = self._draft_key
        room = chat.room

        def work():
            if edit:
                return chat.edit(edit["id"], text)
            return chat.send(text, files, reply["id"] if reply else 0, key)

        def done(_v, exc) -> None:
            self.send_btn.set_enabled(True)
            if exc is not None:                      # текст и картинки остаются в поле
                offline = not isinstance(exc, comm_net.SyncError) or exc.status == 0
                if not offline:
                    self._draft_key = ""
                elif room.get("dm"):
                    self._say(_t("Нет связи. Личное сообщение не отправлено, текст остался в поле."))
                return
            if chat.room is room:
                self._reset_input()
                if not edit:
                    self._force = True

        self._run(work, done)

    def _pick_files(self) -> None:
        for name in compose.pick_image_files(self, _t("Приложить картинки")) or ():
            self.attach(name)

    def attach(self, source) -> bool:
        """Картинка к сообщению: путь к файлу или снимок из буфера."""
        if self.editing or not shots.available():
            return False
        if len(self.files) >= MAX_FILES:
            self._say(_t("Картинок в сообщении — не больше {0}.").replace("{0}", str(MAX_FILES)))
            return False
        try:
            raw = comm_net.picture_bytes(source)
        except Exception:  # noqa: BLE001 — не картинка или файл не читается
            self._say(_t("Это не картинка (PNG, JPEG, WebP, GIF)."))
            return False
        self.files.append((raw, self._photo(raw, 60)))
        self._draw_tray()
        self._draw_foot()
        return True

    def _draw_tray(self) -> None:
        for w in self.tray.winfo_children():
            w.destroy()
        for i, (_raw, photo) in enumerate(self.files):
            cell = tk.Label(self.tray, image=photo or "", text="" if photo else "🖼", bg=BG, fg=TEXT, cursor="hand2")
            cell.pack(side=tk.LEFT)
            x = tk.Label(self.tray, text="✕", bg=BG, fg=MUTED, font=theme.font(9, True), cursor="hand2")
            x.pack(side=tk.LEFT, anchor="n", padx=(0, px(8)))
            for w in (cell, x):
                w.bind("<Button-1>", lambda _e, i=i: (self.files.pop(i), self._draw_tray(), self._draw_foot()))

    def _paste(self, _e=None) -> str:
        image = compose.clipboard_image() if shots.available() else None
        if image is not None and not self.editing:
            self.attach(image)
        else:
            text = compose.clipboard_text(self)
            if text:
                self.entry.paste(text)
        return "break"

    def _window_shot(self, _e=None) -> str:
        image = compose.window_image() if shots.available() else None
        if image is not None:
            self.attach(image)
        return "break"

    # -- модерация
    def _moderate(self, work) -> None:
        def done(got, exc) -> None:
            if exc is None:
                self._mod = got

        self._run(work, done)

    def _draw_moderation(self) -> None:
        self._start()
        tx, chat, d = self.text, self.chat, self._mod
        if d:
            if not d["reports"]:
                tx.insert(tk.END, _t("Жалоб нет") + "\n\n", "hint")
            for r in d["reports"]:
                tx.insert(tk.END, r["callsign"], "acc_cyan")
                where = _t("личный диалог") if r["room"] == "dm" else comm_net.room_name(r["room"])
                tx.insert(tk.END, f"  {time.strftime('%d.%m %H:%M', time.localtime(r['ts']))} · {where} · "
                          + _t("Жалоб: {0}").replace("{0}", str(r["count"])) + "\n", "time")
                tx.insert(tk.END, (r["text"] or "") + "\n", "body")
                for f in r["files"]:
                    self._draw_picture(f["id"], f"m{r['id']}")
                if r["reasons"]:
                    tx.insert(tk.END, "«" + "», «".join(r["reasons"]) + "»\n", "time")
                for label, work in ((_t("Оставить"), lambda i=r["id"]: chat.decide(i, "keep")),
                                    (_t("Удалить"), lambda i=r["id"]: chat.decide(i, "delete")),
                                    (_t("Запретить писать на сутки"), lambda p=r["author"]: chat.mute(p, 24)),
                                    (_t("Запретить писать на неделю"), lambda p=r["author"]: chat.mute(p, 168))):
                    self._act(f"[{label}]", lambda w=work: self._moderate(w))
                    tx.insert(tk.END, "  ")
                tx.insert(tk.END, "\n\n")
            if d["mutes"]:
                tx.insert(tk.END, _t("Не могут писать") + "\n", "acc_amber")
            for x in d["mutes"]:
                tx.insert(tk.END, f"{x['callsign']} — {time.strftime('%d.%m.%Y %H:%M', time.localtime(x['until']))}   ", "body")
                self._act(f"[{_t('Разрешить писать')}]\n", lambda p=x["id"]: self._moderate(lambda: chat.mute(p, 0)))
            if d["admin"]:
                tx.insert(tk.END, "\n" + _t("Модераторы") + "\n", "acc_amber")
                for x in d["moderators"]:
                    tx.insert(tk.END, x["callsign"] + "   ", "body")
                    self._act(f"[{_t('Снять')}]\n", lambda c=x["callsign"]: self._moderate(lambda: chat.appoint(c, False)))
                self._act(f"[{_t('Назначить модератором')}]\n", self._appoint)
        tx.configure(state=tk.DISABLED)

    def _appoint(self) -> None:
        name = Ask(self, _t("Назначить модератором"), _t("Назначить модератором"), _t("Позывной пилота")).run()
        if name:
            self._moderate(lambda: self.chat.appoint(name, True))

    # -- общее
    def restart(self) -> None:
        """Обновить вручную или после смены аккаунта."""
        self.key = ()
        self._pause = POLL
        self.show(self.mode)

    def destroy(self) -> None:
        self.after_cancel(self._timer)
        self._talk.stop()
        self._pics.stop()
        if self.chat:
            self.chat.close()
        super().destroy()
