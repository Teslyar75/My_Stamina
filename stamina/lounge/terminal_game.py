"""Общий терминальный тренажёр: Docker, Linux и PowerShell отличаются только данными.

Порядок работы с миссией: задание без готового ответа → попытки → подсказки по одной
(F3) → разбор. Прогресс и текущая миссия переживают выход; «ЗАНОВО» и Esc их не стирают.
"""
from __future__ import annotations

import tkinter as tk

from stamina import theme
from stamina.hud import HudButton
from stamina.i18n import t as _t
from stamina.theme import AMBER, BG, BG2, CYAN, GREEN, MUTED, PANEL, TEXT, px

from . import store
from . import terminal_missions as tm
from .base import GameShell
from .docker_ref_panel import DockerReferencePanel


def mission_key() -> str:
    return _t("F3 — подсказка · Tab — дописать · ↑/↓ — история · F2 — учебник · F1 — помощь · Esc — пауза")


def typed_char(event) -> str:
    """Символ для командной строки — из ``event.char``, а не из ``keysym``.

    У пробела и знаков keysym многословный («space», «minus», «slash», «colon»),
    поэтому проверка «len(keysym) == 1» съедала ровно то, без чего не набрать ни
    ``docker run -d ship/radio``, ни ``-p 9000:9000``. ``char`` даёт готовый
    символ с учётом Shift, раскладки и AltGr; служебные клавиши (Return, Tab,
    стрелки) отсекаются: их char непечатаемый.
    """
    char = getattr(event, "char", "") or ""
    if len(char) != 1 or not char.isprintable():
        return ""
    return char


class TerminalTrainerGame(GameShell):
    """Терминал с миссиями, учебником и песочницей. Подклассы задают данные."""

    text_input = True      # в панели появляется галка «⌫ Backspace — стирать»
    tools_row = True       # вторая строка: учебник, навигация, песочница
    missions: list[dict] = []
    reference = None
    simulator: type = object
    #: Прежние сохранения хранили номера миссий: номер → id нынешней миссии на ту же тему.
    legacy: tuple[int, ...] = ()
    words: tuple[str, ...] = ()          # что ещё дописывает Tab, кроме учебника

    def __init__(self, master, **kw) -> None:
        super().__init__(master, **kw)
        self.sim = self.simulator()
        self.mission_idx = 0
        self.completed_missions: set[int] = set()
        self.earned: dict[str, int] = {}      # id миссии → полученный XP
        self.log: list[str] = []              # успешные команды текущей миссии
        self.tips_used = 0
        self.history: list[str] = []
        self.history_pos = -1
        self._buffer, self.cursor = "", 0
        self.output_lines: list[tuple[str, str]] = []  # (text, color)
        self.output_scroll = 0        # 0 = bottom, >0 = lines scrolled up
        self.sandbox_mode = False
        self.ref_panel = None         # панель-учебник создаётся по F2
        self.load_progress()
        self.set_hint(mission_key())
        self.welcome()
        self._load_mission(self.mission_idx)
        self.canvas.bind("<MouseWheel>", self._on_mousewheel)
        self.canvas.bind("<Button-4>", lambda e: self._on_mousewheel_up())
        self.canvas.bind("<Button-5>", lambda e: self._on_mousewheel_down())
        self.canvas.bind("<Button-1>", self._on_click)

    def welcome(self) -> None:
        """Первые строки терминала."""

    def prompt(self) -> str:
        return "$"

    # -- строка ввода --------------------------------------------------------
    @property
    def command_buffer(self) -> str:
        return self._buffer

    @command_buffer.setter
    def command_buffer(self, text: str) -> None:
        self._buffer, self.cursor = text, len(text)

    def _insert(self, text: str) -> None:
        self._buffer = self._buffer[:self.cursor] + text + self._buffer[self.cursor:]
        self.cursor += len(text)
        self.redraw()

    # -- вторая строка панели ------------------------------------------------
    def build_tools(self) -> None:
        for text, cmd, width, color in (
            (_t("УЧЕБНИК  F2"), self.toggle_reference, 130, AMBER),
            (_t("ПОДСКАЗКА  F3"), self.show_tip, 140, CYAN),
            ("◀", self.prev_mission, 40, CYAN), ("▶", self.next_mission, 40, CYAN),
        ):
            HudButton(self.tools, text, cmd, height=30, font_size=9, width=width, color=color).pack(
                side=tk.LEFT, padx=(0, px(6)))
        self.var_sandbox = tk.BooleanVar(value=False)
        tk.Checkbutton(
            self.tools, text=_t("Песочница · без миссий"),
            variable=self.var_sandbox, command=self._on_sandbox_toggle,
            bg=BG, fg=MUTED, activebackground=BG, activeforeground=TEXT,
            selectcolor=PANEL, highlightthickness=0, bd=0, takefocus=0,
            font=theme.font(9),
        ).pack(side=tk.LEFT)

    def _on_sandbox_toggle(self) -> None:
        """Галка песочницы: заниматься без миссий можно с любого места."""
        self.sandbox_mode = bool(self.var_sandbox.get())
        if self.sandbox_mode:
            self._add_output(_t("Свободный режим: миссии не проверяются, "
                                "пробуй любые команды из учебника (F2)."), CYAN)
        else:
            self._load_mission(self.mission_idx)
        self.save_progress()
        self.redraw()
        self.focus_set()

    def _sync_sandbox_var(self) -> None:
        var = getattr(self, "var_sandbox", None)
        if var is not None:
            var.set(bool(self.sandbox_mode))

    # -- учебник команд ------------------------------------------------------

    # -- учебник команд ------------------------------------------------------
    def reference_open(self) -> bool:
        return self.ref_panel is not None and self.ref_panel.winfo_ismapped()

    def toggle_reference(self) -> None:
        if self.reference_open():
            self.close_reference()
            return
        if self.ref_panel is None:
            self.ref_panel = DockerReferencePanel(
                self.canvas.master, on_insert=self.insert_from_reference,
                on_run=self.run_from_reference, on_close=self.close_reference,
                ref_source=self.reference,
            )
        self.ref_panel.place(relx=0, rely=0, relwidth=1, relheight=1)
        self.ref_panel.lift()
        self.set_hint(_t("Учебник открыт: тема → команда → «в строку» или «выполнить» · F2 — закрыть"))

    def close_reference(self) -> None:
        if self.ref_panel is not None:
            self.ref_panel.place_forget()
        self.set_hint(mission_key())
        self.focus_set()
        self.redraw()

    def insert_from_reference(self, cmd: str) -> None:
        """Команда из учебника — в строку ввода, без выполнения."""
        self.close_reference()
        self.command_buffer = cmd
        self.history_pos = len(self.history)
        self._add_output(_t("Из учебника в строку: {0}").format(cmd), MUTED)
        self.redraw()

    def run_from_reference(self, cmd: str) -> None:
        """Команда из учебника — сразу в терминал, как будто набрана руками."""
        self.close_reference()
        self.command_buffer = cmd
        self._execute_command()

    # -- прогресс ------------------------------------------------------------
    def _index(self, mission_id: str) -> int | None:
        return next((i for i, m in enumerate(self.missions) if m["id"] == mission_id), None)

    def load_progress(self) -> None:
        data = store.load().get(self.game_id) or {}
        if "earned" in data:
            self.earned = {k: int(v) for k, v in data["earned"].items() if self._index(k) is not None}
        else:
            for i in data.get("completed", []):
                if isinstance(i, int) and 0 <= i < len(self.legacy) and self.legacy[i]:
                    m = self.missions[self.legacy[i] - 1]
                    self.earned[m["id"]] = int(m["xp"])
        self.completed_missions = {self._index(k) for k in self.earned}
        idx = self._index(data["mission"]) if data.get("mission") else None
        if idx is None:
            idx = next((i for i in range(len(self.missions)) if i not in self.completed_missions), 0)
        self.mission_idx = idx
        state = data.get("sandbox_state")
        if state:
            try:
                self.sim = self.simulator.from_dict(state)
            except Exception:  # noqa: BLE001 — старый формат песочницы: начинаем с чистого стенда
                self.sim = self.simulator()
            self.sandbox_mode = True
        self._sync_sandbox_var()
        self.set_score(sum(self.earned.values()))

    def save_progress(self) -> None:
        data = store.load()
        data[self.game_id] = {
            "earned": self.earned,
            "mission": self.missions[self.mission_idx]["id"],
            "sandbox_state": self.sim.to_dict() if self.sandbox_mode else None,
        }
        store.save(data)

    # -- миссии --------------------------------------------------------------
    @property
    def mission(self) -> dict:
        return self.missions[self.mission_idx]

    def _load_mission(self, idx: int) -> None:
        if not 0 <= idx < len(self.missions):
            return
        self.mission_idx = idx
        self.log, self.tips_used = [], 0
        m = self.mission
        if not self.sandbox_mode:
            tm.prepare(m, self.sim)
        self.title = m["title"]
        self.lbl_title.configure(text=self.title)
        self._add_output("", TEXT)
        self._add_output(f"=== {m['title']} ===", AMBER)
        self._add_output(m["desc"], TEXT)
        self._add_output("", TEXT)
        self._add_output(f"> {m['hint']}", CYAN)
        self._add_output("", TEXT)

    def go_mission(self, idx: int) -> None:
        """Перейти к любой миссии: стенд для неё подготовит ``setup``."""
        if 0 <= idx < len(self.missions):
            if self.sandbox_mode:
                self.sandbox_mode = False
                self._sync_sandbox_var()
            self._load_mission(idx)
            self.save_progress()
            self.redraw()
        self.focus_set()

    def prev_mission(self) -> None:
        self.go_mission(self.mission_idx - 1)

    def next_mission(self) -> None:
        self.go_mission(self.mission_idx + 1)

    def show_tip(self) -> None:
        """F3: подсказки по одной, после них — решение."""
        if self.sandbox_mode or not self.mission["expected"]:
            self._add_output(_t("В песочнице подсказок нет — открой учебник (F2)."), MUTED)
        else:
            tips = self.mission["tips"]
            if self.tips_used < len(tips):
                self.tips_used += 1
                self._add_output(_t("Подсказка {0} из {1}: {2}").format(
                    self.tips_used, len(tips), tips[self.tips_used - 1]), AMBER)
            else:
                self.tips_used = tm.SOLUTION
                self._add_output(_t("Решение (сравни со своим и повтори сам):"), AMBER)
                for cmd in self.mission["expected"]:
                    self._add_output("  " + cmd, AMBER)
        self.redraw()
        self.focus_set()

    def _complete_mission(self) -> None:
        m = self.mission
        first = self.mission_idx not in self.completed_missions
        if first:
            xp = tm.reward(m, self.tips_used)
            self.completed_missions.add(self.mission_idx)
            self.earned[m["id"]] = xp
            self.add_score(xp)
            self._add_output("", TEXT)
            self._add_output(_t("✓ Миссия выполнена! +{0} XP").format(xp), GREEN)
        else:
            self._add_output(_t("✓ Миссия выполнена ещё раз."), GREEN)
        if m["after"]:
            self._add_output(_t("Разбор: {0}").format(m["after"]), TEXT)
        if self.mission_idx + 1 < len(self.missions):
            self._load_mission(self.mission_idx + 1)
        else:
            self._add_output("", TEXT)
            self._add_output(_t("🎉 Все миссии пройдены! Режим песочницы разблокирован."), GREEN)
            self.sandbox_mode = True
            self._sync_sandbox_var()
        self.save_progress()

    # -- оболочка ------------------------------------------------------------
    def tick_ms(self) -> int:
        return 500

    def reset(self) -> None:
        """«ЗАНОВО»: чистый стенд и та же миссия. Пройденное остаётся."""
        self.close_reference()
        self.sim = self.simulator()
        self.history.clear()
        self.history_pos = -1
        self.output_lines.clear()
        self.output_scroll = 0
        self.command_buffer = ""
        self.sandbox_mode = False
        self._sync_sandbox_var()
        self._load_mission(self.mission_idx)
        self.set_score(sum(self.earned.values()))
        self.save_progress()

    def stop(self) -> None:
        super().stop()
        self.save_progress()

    def help_level_id(self) -> str | None:
        return "sandbox" if self.sandbox_mode else self.mission["id"]

    def on_key(self, e: tk.Event) -> None:
        k = e.keysym
        # Учебник открыт — клавиатура принадлежит ему: Esc/F2 закрывают,
        # остальное не должно печататься в скрытый терминал.
        if self.reference_open():
            if k in ("Escape", "F2"):
                self.close_reference()
            return
        if k == "F2":
            self.toggle_reference()
            return
        if self.handle_help_keys(e):
            return
        if k == "Escape":
            self.toggle_pause()        # второй Esc продолжает, а не стирает прогресс
            return
        if self.paused:
            return
        ctrl = bool((getattr(e, "state", 0) or 0) & 0x4)
        keys = {"Return": self._execute_command, "KP_Enter": self._execute_command, "Up": self._history_up,
                "Down": self._history_down, "Tab": self._autocomplete, "F3": self.show_tip}
        if k in keys:
            keys[k]()
        elif k == "BackSpace":
            if self.cursor:
                self._buffer = self._buffer[:self.cursor - 1] + self._buffer[self.cursor:]
                self.cursor -= 1
            self.redraw()
        elif k == "Delete":
            self._buffer = self._buffer[:self.cursor] + self._buffer[self.cursor + 1:]
            self.redraw()
        elif k in ("Left", "Right", "Home", "End"):
            self.cursor = {"Left": max(0, self.cursor - 1), "Right": min(len(self._buffer), self.cursor + 1),
                           "Home": 0, "End": len(self._buffer)}[k]
            self.redraw()
        elif ctrl and k.lower() == "l":
            self._clear_screen()
        elif ctrl and k.lower() == "c":
            self.command_buffer = ""
            self._add_output("^C", MUTED)
            self.redraw()
        elif ctrl and k.lower() == "v":
            try:
                self._insert(" ".join(self.clipboard_get().split("\n")).strip()[:500])
            except tk.TclError:
                pass
        elif not ctrl and (char := typed_char(e)):
            self._insert(char)

    def _execute_command(self) -> None:
        cmd = self.command_buffer.strip()
        self.output_scroll = 0
        if not cmd:
            self.redraw()
            return
        self._add_output(f"{self.prompt()} {cmd}", AMBER)
        if not self.history or self.history[-1] != cmd:
            self.history.append(cmd)
        self.history_pos = len(self.history)
        self.command_buffer = ""
        if cmd in ("clear", "cls", "Clear-Host"):
            self._clear_screen()
            return
        out, code = self.sim.execute(cmd)
        for line in out.rstrip("\n").split("\n") if out else ():
            self._add_output(line, GREEN if code == 0 else AMBER)
        if not self.sandbox_mode:
            if code == 0:
                self.log.append(cmd)
            if tm.solved(self.mission, self.sim, out, self.log):
                self._complete_mission()
            elif note := tm.progress_note(self.mission, self.log):
                self._add_output(note, MUTED)
        self.redraw()

    def _history_up(self) -> None:
        if self.history and self.history_pos > 0:
            self.history_pos -= 1
            self.command_buffer = self.history[self.history_pos]
        self.redraw()

    def _history_down(self) -> None:
        if self.history_pos < len(self.history) - 1:
            self.history_pos += 1
            self.command_buffer = self.history[self.history_pos]
        else:
            self.history_pos = len(self.history)
            self.command_buffer = ""
        self.redraw()

    def _autocomplete(self) -> None:
        """Tab: дописать команду. Список — из учебника, чтобы не расходился с ним."""
        head, _, word = self.command_buffer.rpartition(" ")
        if not self.command_buffer.strip():
            return
        pool = [c for c in self.reference.completions() if c.lower().startswith(self.command_buffer.lower())]
        if pool:                              # совпала вся строка: «docker ne» → «docker network …»
            head, word = "", self.command_buffer
        else:
            pool = [w for w in self.words if w.lower().startswith(word.lower())] if word else []
        pool = list(dict.fromkeys(pool))
        if len(pool) == 1:
            self.command_buffer = (head + " " if head else "") + pool[0] + " "
        elif pool:
            self._add_output("  " + "  ".join(pool[:24]), MUTED)
        self.redraw()

    def _clear_screen(self) -> None:
        self.output_lines.clear()
        self.output_scroll = 0
        self.redraw()

    def _on_mousewheel(self, e: tk.Event) -> None:
        # Scroll up/down in terminal output
        if e.delta > 0:
            self._on_mousewheel_up()
        else:
            self._on_mousewheel_down()

    def _on_mousewheel_up(self) -> None:
        max_scroll = max(0, len(self.output_lines) - 1)
        if self.output_scroll < max_scroll:
            self.output_scroll += 1
            self.redraw()

    def _on_mousewheel_down(self) -> None:
        if self.output_scroll > 0:
            self.output_scroll -= 1
            self.redraw()
        # If we scroll to bottom, auto-follow new output
        elif self.output_scroll == 0:
            self.redraw()

    def _add_output(self, text: str, color: str) -> None:
        self.output_lines.append((text, color))
        # Auto-scroll to bottom if user was at bottom
        if self.output_scroll == 0:
            self.output_scroll = 0
        # Limit history
        if len(self.output_lines) > 500:
            self.output_lines = self.output_lines[-400:]
            # Adjust scroll if we trimmed lines before the viewport
            if self.output_scroll > len(self.output_lines):
                self.output_scroll = len(self.output_lines)

    # -- отрисовка -----------------------------------------------------------
    def _input_box(self, h: int) -> tuple[int, int, int]:
        """Границы строки ввода: (верх, низ, низ терминала).

        Строка ввода — три строки моноширинного текста (было полторы): длинные
        команды и примеры из учебника переносятся, а не уезжают за край.
        """
        status_y = h - px(30)
        in_bot = status_y - px(6)
        in_h = max(px(58), px(19) * 3)
        in_top = in_bot - in_h
        return in_top, in_bot, in_top - px(6)

    def _dots(self, w: int) -> list[tuple[int, int]]:
        """(номер миссии, x) точек прогресса в строке состояния."""
        step = min(px(20), max(px(12), (w - px(420)) // max(1, len(self.missions))))
        return [(i, w - px(14) - (len(self.missions) - i) * step) for i in range(len(self.missions))]

    def _on_click(self, e: tk.Event) -> None:
        """Клик по точке — перейти к миссии."""
        w, h = self.canvas.winfo_width(), self.canvas.winfo_height()
        if e.y > h - px(30):
            for i, x in self._dots(w):
                if x - px(3) <= e.x <= x + px(13):
                    self.go_mission(i)
                    return
        self.focus_set()

    def redraw(self) -> None:
        c = self.canvas
        c.delete("all")
        w, h = max(c.winfo_width(), 10), max(c.winfo_height(), 10)
        c.create_rectangle(0, 0, w, h, fill=BG, outline="")
        in_top, in_bot, term_h = self._input_box(h)
        c.create_rectangle(px(8), px(8), w - px(8), term_h, fill="#0D1117", outline=MUTED, width=1)

        font = theme.font(11, mono=True)
        line_h = px(18)
        max_lines = max(1, (term_h - px(16)) // line_h)
        # output_scroll = 0 — конец вывода, > 0 — прокручено вверх
        end_idx = len(self.output_lines) - self.output_scroll
        y = term_h - px(8)
        for text, color in reversed(self.output_lines[max(0, end_idx - max_lines):end_idx]):
            if y < px(16):
                break
            if text:
                tid = c.create_text(px(16), y, text=text, fill=color, anchor="sw", font=font, width=w - px(32))
                bb = c.bbox(tid)
                if bb and bb[1] < px(8):       # не помещается целиком — не рисуем поверх рамки
                    c.delete(tid)
                    break
                y = (bb[1] if bb else y - line_h) - px(1)
            else:
                y -= line_h // 2
        if self.output_scroll > 0:
            c.create_text(w - px(16), px(16), text=f"▲ {self.output_scroll}", fill=MUTED, anchor="ne",
                          font=theme.font(9, mono=True))

        # Строка ввода: приглашение, набранное, курсор между символами
        c.create_rectangle(px(8), in_top, w - px(8), in_bot, fill="#0D1117", outline=AMBER, width=1)
        in_font = theme.font(14, mono=True)
        pid = c.create_text(px(16), in_top + px(10), text=self.prompt(), fill=AMBER, anchor="nw", font=in_font)
        x = c.bbox(pid)[2] + px(8)
        cur = min(self.cursor, len(self._buffer))
        c.create_text(x, in_top + px(10), text=self._buffer[:cur] + "▏" + self._buffer[cur:], fill=TEXT,
                      anchor="nw", font=in_font, width=max(px(80), w - x - px(16)))

        # Строка состояния: номер, XP и точки миссий (кликабельные)
        top = h - px(30)
        c.create_rectangle(0, top, w, h, fill=BG2, outline=MUTED)
        label = _t("ПЕСОЧНИЦА") if self.sandbox_mode else _t("Миссия {0}/{1}").format(
            self.mission_idx + 1, len(self.missions))
        c.create_text(px(10), top + px(15), text=label, fill=GREEN if self.sandbox_mode else CYAN, anchor="w",
                      font=theme.font(10, True))
        c.create_text(px(200), top + px(15), text=f"XP: {self.score}", fill=AMBER, anchor="w",
                      font=theme.font(10, True))
        for i, dx in self._dots(w):
            now = i == self.mission_idx and not self.sandbox_mode
            c.create_oval(dx, top + px(10), dx + px(10), top + px(20), outline=TEXT if now else "",
                          fill=GREEN if i in self.completed_missions else (AMBER if now else MUTED))
        if self.paused:
            self.draw_overlay(_t("ПАУЗА"))
