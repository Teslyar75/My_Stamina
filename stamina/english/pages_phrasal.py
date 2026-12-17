"""Вкладка «ФРАЗОВЫЕ ГЛАГОЛЫ»: слева базовые глаголы (бургер ☰), справа карточки связок.

Данные — общая база stamina/english/data/phrasal_verbs.json (её же отдаёт веб
через GET /api/english/phrasal-verbs, мобильный читает этот API).
Кнопка ⛶ рядом с заголовком — тот же зенид (zen_mode), что у «Грамматики».
Карточки поддерживают практику произношения (единый SpeechCheck / MicPanel),
чекбокс «Скрыть перевод» (включён по умолчанию) и временную подсказку 💡.
"""
from __future__ import annotations

import os
import tkinter as tk

from stamina import zen_mode
from stamina.hud import HudButton, HudPanel
from stamina.i18n import t as _t
from stamina.theme import AMBER, BG, BG2, CYAN, GREEN, LINE, MUTED, PANEL, RED, TEXT, px

from . import phrasal
from .check import SpeechCheck
from .speech_std import is_hint_key, is_mic_key, passed
from .ui import L, ScrollFrame, entry

LEVELS = ("A1", "A2", "B1", "B2", "C1", "C2")
DATA_PATH = os.path.join(os.path.dirname(__file__), "data", "phrasal_verbs.json")


class PhrasalPage(tk.Frame):
    """Слева — 20 базовых глаголов (сворачиваются по ☰), справа — карточки с микрофоном и подсказкой."""

    def __init__(self, master, ctx=None) -> None:
        super().__init__(master, bg=BG)
        self.ctx = ctx
        self.db = phrasal.PhrasalDB(DATA_PATH)
        self.current_verb: str | None = None
        self.level: str | None = None
        self.menu_open = True
        self._focus = None
        self.hide_ru = tk.BooleanVar(master=self, value=True)
        self.active_entry_id: str | None = None
        self._peeked_ids: set[str] = set()
        self._scores: dict[str, int] = {}
        self._card_widgets: dict[str, dict] = {}
        self.verb_buttons: dict[str, HudButton] = {}
        self.level_buttons: dict[str | None, HudButton] = {}
        self._build()
        first = self.db.verbs()
        self.select_verb(first[0][0] if first else None)

    # -- сборка ---------------------------------------------------------------
    def _build(self) -> None:
        top = tk.Frame(self, bg=BG)
        top.pack(fill=tk.X, padx=px(12), pady=(px(6), 0))
        self.top = top
        self.btn_menu = HudButton(top, _t("☰ ГЛАГОЛЫ"), self.toggle_menu, height=24,
                                  font_size=8, active=True)
        self.btn_menu.pack(side=tk.LEFT)
        self._title_lbl = L(top, _t("ФРАЗОВЫЕ ГЛАГОЛЫ"), fg=AMBER, size=14, bold=True)
        self._title_lbl.pack(side=tk.LEFT, padx=(px(10), 0))
        self.btn_focus = HudButton(top, "⛶", self.toggle_focus, height=22, font_size=11,
                                   color=AMBER, width=28)
        self.btn_focus.pack(side=tk.LEFT, padx=(px(4), 0))
        self.verb_title = L(top, "", fg=CYAN, size=12, bold=True)
        self.verb_title.pack(side=tk.LEFT, padx=(px(10), 0))

        self.cb_hide_ru = tk.Checkbutton(
            top,
            text=_t("Скрыть перевод"),
            variable=self.hide_ru,
            command=self.render,
            bg=BG,
            fg=TEXT,
            selectcolor=BG2,
            activebackground=BG,
            activeforeground=CYAN,
            highlightthickness=0,
            bd=0,
            cursor="hand2",
        )
        self.cb_hide_ru.pack(side=tk.RIGHT, padx=(px(8), 0))

        row2 = tk.Frame(self, bg=BG)
        row2.pack(fill=tk.X, padx=px(12), pady=(px(4), 0))
        self.var_search = tk.StringVar(master=self)
        self.ent_search = entry(row2, width=40)
        self.ent_search.configure(textvariable=self.var_search)
        self.ent_search.pack(side=tk.LEFT, fill=tk.X, expand=True)
        self.var_search.trace_add("write", lambda *_a: self.render())
        lv = tk.Frame(row2, bg=BG)
        lv.pack(side=tk.LEFT, padx=(px(8), 0))
        for code in (None, *LEVELS):
            b = HudButton(lv, code or _t("ВСЕ"), lambda c=code: self.set_level(c),
                          height=22, font_size=7, active=code is None)
            b.pack(side=tk.LEFT, padx=px(1))
            self.level_buttons[code] = b

        body = tk.Frame(self, bg=BG)
        body.pack(fill=tk.BOTH, expand=True)
        self.left = tk.Frame(body, bg=BG, width=px(250))
        self.left.pack_propagate(False)
        lp = HudPanel(self.left, _t("БАЗОВЫЕ ГЛАГОЛЫ") + f" ({len(self.db.verbs())})")
        lp.pack(fill=tk.BOTH, expand=True)
        self.verb_sf = ScrollFrame(lp.body, bg=PANEL)
        self.verb_sf.pack(fill=tk.BOTH, expand=True)
        for verb, ru, count in self.db.verbs():
            b = HudButton(self.verb_sf.inner, f"{verb} · {ru}  {count}",
                          lambda v=verb: self.select_verb(v), height=26, font_size=8)
            b.pack(fill=tk.X, padx=px(4), pady=px(1))
            self.verb_buttons[verb] = b

        self.right = tk.Frame(body, bg=BG)
        self.right.pack(side=tk.RIGHT, fill=tk.BOTH, expand=True, padx=(px(6), px(12)), pady=px(6))
        self._pack_left()
        head = tk.Frame(self.right, bg=PANEL, highlightthickness=1, highlightbackground=LINE)
        head.pack(fill=tk.X)
        self.word_lbl = L(head, "", fg=CYAN, size=22, bold=True, mono=True, bg=PANEL)
        self.word_lbl.pack(anchor="w", padx=px(12), pady=(px(8), 0))
        self.count_lbl = L(head, "", fg=MUTED, size=9, bg=PANEL)
        self.count_lbl.pack(anchor="w", padx=px(12), pady=(0, px(8)))
        self.cards = ScrollFrame(self.right, bg=PANEL)
        self.cards.pack(fill=tk.BOTH, expand=True, pady=(px(4), 0))

        # Единый блок проверки произношения — как в «Глаголах · 12 времён» и Сканере
        bottom = tk.Frame(self.right, bg=PANEL, highlightthickness=1, highlightbackground=LINE)
        bottom.pack(fill=tk.X, pady=(px(4), 0))
        self.check = SpeechCheck(bottom, self.ctx, self.on_speech, bg=PANEL)
        self.check.pack(fill=tk.X, padx=px(10), pady=px(6))
        self.mic = self.check.mic
        self.status = self.check.note
        self.status.configure(text=_t("Выберите карточку и проверьте произношение."))

    def _pack_left(self) -> None:
        self.left.pack(side=tk.LEFT, fill=tk.Y, padx=(px(12), px(6)), pady=px(6), before=self.right)

    # -- действия -------------------------------------------------------------
    def toggle_menu(self) -> None:
        """☰: свернуть или развернуть список базовых глаголов."""
        self.menu_open = not self.menu_open
        if self.menu_open:
            self._pack_left()
        else:
            self.left.pack_forget()
        self.btn_menu.set_active(self.menu_open)

    def select_verb(self, verb: str | None) -> None:
        self.current_verb = verb
        self._peeked_ids.clear()
        self.active_entry_id = None
        for v, b in self.verb_buttons.items():
            b.set_active(v == verb)
        self.check.clear()
        self.render()

    def set_level(self, level: str | None) -> None:
        self.level = level
        for code, b in self.level_buttons.items():
            b.set_active(code == level)
        self.render()

    def set_hide_translation(self, hidden: bool) -> None:
        self.hide_ru.set(bool(hidden))
        self.render()

    def is_translation_visible(self, entry_id: str) -> bool:
        """Показываем ли перевод для конкретной карточки (учитывая временную подсказку)."""
        return (not self.hide_ru.get()) or (entry_id in self._peeked_ids)

    def toggle_hint(self, entry_id: str) -> None:
        """💡 Подсказка: временно показать английскую фразу/пример и перевод, не меняя чекбокс."""
        if entry_id in self._peeked_ids:
            self._peeked_ids.remove(entry_id)
        else:
            self._peeked_ids.add(entry_id)
        self.active_entry_id = entry_id
        self.render()

    def select_entry(self, entry_id: str) -> None:
        self.active_entry_id = entry_id
        e = self._active_entry()
        if e is not None:
            target = self._target_text(e)
            self.status.configure(text=_t("Произнесите: {0}").format(target))
        self.render()

    def start_mic(self, entry_data: dict) -> None:
        """Выбрать карточку и запустить/остановить сканер произношения."""
        self.active_entry_id = entry_data["id"]
        target = self._target_text(entry_data)
        self.status.configure(text=_t("Произнесите: {0}").format(target))
        self.render()
        self.check.toggle()

    def visible_entries(self) -> list:
        """Поиск — по всем записям; без поиска — записи выбранного глагола; плюс фильтр уровня."""
        q = self.var_search.get().strip()
        if q:
            items = self.db.search(q)
        elif self.current_verb:
            items = self.db.by_verb(self.current_verb)
        else:
            items = self.db.get_all()
        if self.level:
            items = [e for e in items if e.get("level") == self.level]
        return list(items)

    def _active_entry(self) -> dict | None:
        items = self.visible_entries()
        if not items:
            return None
        for e in items:
            if e["id"] == self.active_entry_id:
                return e
        self.active_entry_id = items[0]["id"]
        return items[0]

    @staticmethod
    def _target_text(e: dict) -> str:
        examples = e.get("examples") or []
        if examples and examples[0].get("en"):
            return examples[0]["en"]
        return e["phrase"].split(" / ")[0]

    def _advance_entry(self) -> None:
        items = self.visible_entries()
        if not items:
            return
        ids = [e["id"] for e in items]
        if self.active_entry_id in ids:
            idx = ids.index(self.active_entry_id)
            if idx + 1 < len(ids):
                self.select_entry(ids[idx + 1])

    # -- проверка произношения -----------------------------------------------
    def on_speech(self, alts, self_score) -> None:
        e = self._active_entry()
        if e is None:
            return
        target = self._target_text(e)
        keyword = e["phrase"].split(" / ")[0]
        if self.ctx is None and self_score is None:
            from .textutil import score_sentence
            if not alts:
                return
            res = [(score_sentence(target, a, keyword), a) for a in alts]
            (score, marks), heard = max(res, key=lambda r: r[0][0])
            self.check.match.set(score, marks, heard, False, self_rated=False)
        else:
            out = self.check.evaluate(target, alts, self_score, keyword)
            if out is None:
                return
            score, _marks, _heard = out
        prev = self._scores.get(e["id"], 0)
        if score > prev:
            self._scores[e["id"]] = score
        if self.ctx is not None:
            self.check.judge(score, self._advance_entry, lambda eid=e["id"]: self.active_entry_id == eid)
        elif passed(score):
            self.status.configure(text=_t("Отлично ({0}%)!").format(score))
        self.render()

    def on_key(self, event) -> str | None:
        """Единые хоткеи сканера: M — микрофон, T — временная подсказка."""
        if self.focus_get() == self.ent_search:
            return None
        if is_mic_key(event):
            self.check.toggle()
            return "break"
        if is_hint_key(event):
            e = self._active_entry()
            if e is not None:
                self.check.hint_down(f"{e['phrase']} — {e['meaning_ru']}")
            return "break"
        return None

    def on_key_release(self, event) -> None:
        if is_hint_key(event):
            self.check.hint_up()

    def render(self) -> None:
        info = next((v for v in self.db.verbs() if v[0] == self.current_verb), None)
        q = self.var_search.get().strip()
        items = self.visible_entries()
        if items and not any(e["id"] == self.active_entry_id for e in items):
            self.active_entry_id = items[0]["id"]
        elif not items:
            self.active_entry_id = None
        if q:
            self.word_lbl.configure(text=f"«{q}»")
            self.verb_title.configure(text="")
        elif info:
            self.word_lbl.configure(text=f"{info[0]} — {info[1]}")
            self.verb_title.configure(text=f"· {info[0].upper()} — {info[1]}")
        self.count_lbl.configure(text=_t("Связок: {0}").format(len(items)))
        for w in self.cards.inner.winfo_children():
            w.destroy()
        self._card_widgets.clear()
        if not items:
            L(self.cards.inner, _t("Ничего не найдено"), fg=MUTED, bg=PANEL).pack(pady=px(20))
            return
        for e in items:
            self._card(e)

    def _card(self, e: dict) -> None:
        eid = e["id"]
        is_active = eid == self.active_entry_id
        is_peeked = eid in self._peeked_ids
        show_ru = self.is_translation_visible(eid)

        card = tk.Frame(
            self.cards.inner,
            bg=BG2,
            highlightthickness=1,
            highlightbackground=CYAN if is_active else LINE,
        )
        card.pack(fill=tk.X, padx=px(8), pady=px(4))
        head = tk.Frame(card, bg=BG2)
        head.pack(fill=tk.X, padx=px(8), pady=(px(6), 0))
        parts = set(e.get("particles", []))
        for i, word in enumerate(e["phrase"].split(" ")):
            L(head, word, fg=AMBER if word in parts else CYAN, size=12, bold=True,
              mono=True, bg=BG2).pack(side=tk.LEFT, padx=(0 if i == 0 else px(3), 0))
        L(head, e["level"], fg=MUTED, size=8, mono=True, bg=PANEL).pack(side=tk.LEFT, padx=(px(8), 0))

        best = self._scores.get(eid)
        if best is not None:
            col = GREEN if best >= 80 else (AMBER if best >= 60 else RED)
            L(head, f"{best}%", fg=col, size=9, bold=True, mono=True, bg=BG2).pack(side=tk.LEFT, padx=(px(8), 0))

        say = e["phrase"].split(" / ")[0]
        if self.ctx is not None and hasattr(self.ctx, "audio_button"):
            self.ctx.audio_button(head, "🔊", lambda p=say: p,
                                  height=22, font_size=8, width=36).pack(side=tk.RIGHT, padx=(px(2), 0))

        btn_hint = HudButton(
            head,
            "💡",
            lambda entry_id=eid: self.toggle_hint(entry_id),
            height=22,
            font_size=8,
            width=36,
            active=is_peeked,
            color=AMBER,
        )
        btn_hint.pack(side=tk.RIGHT, padx=(px(2), 0))

        btn_mic = HudButton(
            head,
            "🎤",
            lambda entry_data=e: self.start_mic(entry_data),
            height=22,
            font_size=8,
            width=36,
            active=is_active,
            color=CYAN,
        )
        btn_mic.pack(side=tk.RIGHT, padx=(px(2), 0))

        hint_lbl = None
        if is_peeked:
            hint_box = tk.Frame(card, bg=PANEL, highlightthickness=1, highlightbackground=AMBER)
            hint_box.pack(fill=tk.X, padx=px(8), pady=(px(4), px(2)))
            first_ex = (e.get("examples") or [{}])[0].get("en", "")
            hint_text = f"💡 {e['phrase']}" + (f" · {first_ex}" if first_ex else "")
            hint_lbl = L(hint_box, hint_text, fg=AMBER, size=9, bg=PANEL, justify=tk.LEFT, wraplength=px(620))
            hint_lbl.pack(anchor="w", padx=px(6), pady=(px(3), px(1)))

        ru_lbl = None
        if show_ru:
            ru_lbl = L(card, e["meaning_ru"], fg=TEXT, size=10, bg=BG2)
            ru_lbl.pack(anchor="w", padx=px(8))

        ex_ru_labels = []
        for ex in e.get("examples", []):
            row = tk.Frame(card, bg=BG2)
            row.pack(fill=tk.X, padx=px(8), pady=(px(2), px(4)))
            txt = tk.Frame(row, bg=BG2)
            txt.pack(side=tk.LEFT, fill=tk.X, expand=True)
            L(txt, ex["en"], fg=CYAN, size=10, bg=BG2, justify=tk.LEFT,
              wraplength=px(620)).pack(anchor="w")
            if show_ru and ex.get("ru"):
                xl = L(txt, ex["ru"], fg=MUTED, size=9, bg=BG2, justify=tk.LEFT,
                       wraplength=px(620))
                xl.pack(anchor="w")
                ex_ru_labels.append(xl)
            if self.ctx is not None and hasattr(self.ctx, "audio_button"):
                self.ctx.audio_button(row, "🔊", lambda s=ex["en"]: s,
                                      height=22, font_size=8, width=36).pack(side=tk.RIGHT, anchor="n")

        for wdg in (card, head):
            wdg.bind("<Button-1>", lambda _ev, entry_id=eid: self.select_entry(entry_id))

        self._card_widgets[eid] = {
            "card": card,
            "btn_mic": btn_mic,
            "btn_hint": btn_hint,
            "ru_lbl": ru_lbl,
            "hint_lbl": hint_lbl,
            "ex_ru_labels": ex_ru_labels,
        }

    # -- зенид ⛶ (как у «Грамматики») ----------------------------------------
    def in_focus(self) -> bool:
        return zen_mode.is_active(self)

    def toggle_focus(self, on: bool | None = None, **_kw) -> None:
        active = zen_mode.is_active(self)
        on = (not active) if on is None else on
        if on and not active:
            zen_mode.enter(self)
        elif not on and active:
            zen_mode.exit_zen(self)
        self._sync_focus_button()

    def after_zen_toggle(self, on: bool) -> None:
        self._focus = zen_mode.mode_of(self) if on else None
        self._sync_focus_button()

    def _sync_focus_button(self) -> None:
        try:
            self.btn_focus.set_active(zen_mode.is_active(self))
        except tk.TclError:
            pass
