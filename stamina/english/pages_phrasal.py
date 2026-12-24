"""Вкладка «ФРАЗОВЫЕ ГЛАГОЛЫ»: слева базовые глаголы (бургер ☰), справа карточки связок.

Данные — общая база stamina/english/data/phrasal_verbs.json (её же отдаёт веб
через GET /api/english/phrasal-verbs, мобильный читает этот API).
Кнопка ⛶ рядом с заголовком — тот же зенид (zen_mode), что у «Грамматики».
Карточка: сверху английский фразовый глагол + резервная строка перевода,
снизу пример на языке интерфейса + резервная строка английского оригинала.
Удержание 💡 временно открывает скрытые строки без скачка высоты и без смены чекбокса.
"""
from __future__ import annotations

import os
import tkinter as tk

from stamina import zen_mode
from stamina.hud import HudButton, HudPanel
from stamina.i18n import t as _t
from stamina.theme import AMBER, BG, BG2, CYAN, GREEN, LINE, MUTED, PANEL, RED, TEXT, px

from . import glossing, phrasal
from .check import HoldGrab, SpeechCheck
from .speech_std import is_hint_key, is_mic_key, passed
from .ui import L, ScrollFrame, entry

LEVELS = ("A1", "A2", "B1", "B2", "C1", "C2")
REP_TARGETS = (5, 10, 15, 20)
REP_THRESHOLD = 80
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
        self._holding_id: str | None = None
        self._grab = HoldGrab()
        self._scores: dict[str, int] = {}
        self._known_ids: set[str] = self._load_known()
        self._reps: dict[str, int] = self._load_reps()
        self._rep_target: int = self._load_rep_target()
        self.rep_target_buttons: dict[int, HudButton] = {}
        self._card_widgets: dict[str, dict] = {}
        self.verb_buttons: dict[str, HudButton] = {}
        self.level_buttons: dict[str | None, HudButton] = {}
        self._build()
        self._refresh_verb_buttons()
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
            command=self._sync_all_visibility,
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
        rep_box = tk.Frame(top, bg=BG)
        rep_box.pack(side=tk.RIGHT, padx=(px(8), px(4)))
        L(rep_box, _t("Повторы:"), fg=MUTED, size=8, bg=BG).pack(side=tk.LEFT, padx=(0, px(4)))
        for target_val in REP_TARGETS:
            rb = HudButton(
                rep_box,
                str(target_val),
                lambda tv=target_val: self.set_rep_target(tv),
                height=22,
                font_size=7,
                width=28,
                active=target_val == self._rep_target,
                color=AMBER,
            )
            rb.pack(side=tk.LEFT, padx=px(1))
            self.rep_target_buttons[target_val] = rb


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
            b = HudButton(self.verb_sf.inner, self._verb_button_label(verb, ru, count),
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

    # -- отметка «Знаю» (сохраняется в ctx.progress) --------------------------
    def _load_known(self) -> set[str]:
        prog = getattr(self.ctx, "progress", None)
        data = getattr(prog, "data", None)
        if isinstance(data, dict):
            raw = data.get("phrasal_known")
            if isinstance(raw, list):
                return {str(x) for x in raw if x}
        return set()

    def _save_known(self) -> None:
        prog = getattr(self.ctx, "progress", None)
        data = getattr(prog, "data", None)
        if isinstance(data, dict):
            data["phrasal_known"] = sorted(self._known_ids)
            if hasattr(prog, "save"):
                prog.save()

    def is_known(self, entry_id: str) -> bool:
        return entry_id in self._known_ids

    def set_known(self, entry_id: str, known: bool) -> None:
        if known:
            self._known_ids.add(entry_id)
        else:
            self._known_ids.discard(entry_id)
        self._save_known()
        self._sync_card_border(entry_id)
        self._refresh_verb_buttons()

    def toggle_known(self, entry_id: str) -> None:
        self.set_known(entry_id, entry_id not in self._known_ids)

    def verb_known_counts(self, verb: str) -> tuple[int, int]:
        entries = self.db.by_verb(verb)
        known = sum(1 for e in entries if e["id"] in self._known_ids)
        return known, len(entries)

    def _verb_button_label(self, verb: str, ru: str, total: int) -> str:
        known, cnt = self.verb_known_counts(verb)
        if known > 0:
            mark = "✓ " if known >= cnt else "• "
            return f"{mark}{verb} · {ru}  {known}/{cnt}"
        return f"{verb} · {ru}  {total}"

    def _refresh_verb_buttons(self) -> None:
        for verb, ru, count in self.db.verbs():
            btn = self.verb_buttons.get(verb)
            if btn is None:
                continue
            known, cnt = self.verb_known_counts(verb)
            lbl = self._verb_button_label(verb, ru, count)
            try:
                btn.text = lbl
                if known >= cnt and cnt > 0:
                    btn.color = GREEN
                elif known > 0:
                    btn.color = AMBER
                else:
                    btn.color = CYAN
                btn._draw()
            except Exception:  # noqa: BLE001
                pass

    def _card_border_color(self, entry_id: str) -> str:
        if entry_id in self._known_ids:
            return GREEN
        if entry_id == self.active_entry_id:
            return CYAN
        return LINE

    def _sync_card_border(self, entry_id: str) -> None:
        info = self._card_widgets.get(entry_id)
        if not info:
            return
        known = entry_id in self._known_ids
        info["card"].configure(
            highlightbackground=self._card_border_color(entry_id),
            highlightthickness=2 if known else 1,
        )
        var = info.get("known_var")
        if var is not None and bool(var.get()) != known:
            var.set(known)
        cb = info.get("cb_known")
        if cb is not None:
            cb.configure(fg=GREEN if known else TEXT)

    # -- качественные повторения (5 / 10 / 15 / 20, порог строго > 80%) -------
    def _load_reps(self) -> dict[str, int]:
        prog = getattr(self.ctx, "progress", None)
        data = getattr(prog, "data", None)
        if isinstance(data, dict):
            raw = data.get("phrasal_reps")
            if isinstance(raw, dict):
                return {str(k): max(0, int(v)) for k, v in raw.items() if isinstance(v, (int, float))}
        return {}

    def _load_rep_target(self) -> int:
        prog = getattr(self.ctx, "progress", None)
        data = getattr(prog, "data", None)
        if isinstance(data, dict):
            raw = data.get("phrasal_rep_target")
            if isinstance(raw, int) and raw in REP_TARGETS:
                return raw
        return 5

    def _save_reps(self) -> None:
        prog = getattr(self.ctx, "progress", None)
        data = getattr(prog, "data", None)
        if isinstance(data, dict):
            data["phrasal_reps"] = dict(self._reps)
            data["phrasal_rep_target"] = self._rep_target
            if hasattr(prog, "save"):
                prog.save()

    def rep_count(self, entry_id: str) -> int:
        return int(self._reps.get(entry_id, 0))

    def rep_target(self) -> int:
        return self._rep_target

    def is_rep_completed(self, entry_id: str) -> bool:
        return self.rep_count(entry_id) >= self._rep_target

    def set_rep_target(self, target: int) -> None:
        if target not in REP_TARGETS:
            return
        self._rep_target = target
        for tv, btn in self.rep_target_buttons.items():
            btn.set_active(tv == target)
        self._save_reps()
        self._sync_all_rep_badges()

    def record_rep(self, entry_id: str, score: int) -> bool:
        """Засчитать качественное повторение строго при score > 80."""
        log = getattr(getattr(self.ctx, "progress", None), "log_spoken", None)
        if log is not None:
            log("phrasal", f"pv:{entry_id}", int(score), int(score) > REP_THRESHOLD)
        if int(score) <= REP_THRESHOLD:
            return False
        self._reps[entry_id] = self.rep_count(entry_id) + 1
        self._save_reps()
        self._sync_rep_badge(entry_id)
        return True

    def _rep_badge_text_and_color(self, entry_id: str) -> tuple[str, str]:
        cnt = self.rep_count(entry_id)
        done = cnt >= self._rep_target
        if done:
            return f"✓ {cnt}/{self._rep_target}", GREEN
        return f"{cnt}/{self._rep_target}", (AMBER if cnt > 0 else MUTED)

    def _sync_rep_badge(self, entry_id: str) -> None:
        info = self._card_widgets.get(entry_id)
        if not info or "rep_lbl" not in info:
            return
        txt, col = self._rep_badge_text_and_color(entry_id)
        info["rep_lbl"].configure(text=txt, fg=col)

    def _sync_all_rep_badges(self) -> None:
        for eid in list(self._card_widgets.keys()):
            self._sync_rep_badge(eid)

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
        self._grab.release()
        self.current_verb = verb
        self._holding_id = None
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
        self._sync_all_visibility()

    def is_hint_revealed(self, entry_id: str) -> bool:
        """Открыты ли скрытые строки (перевод фразы + английский оригинал примера)."""
        return (not self.hide_ru.get()) or (self._holding_id == entry_id)

    def is_translation_visible(self, entry_id: str) -> bool:
        """Совместимость: видимость скрытых строк для карточки."""
        return self.is_hint_revealed(entry_id)

    def hint_down(self, entry_id: str, btn=None) -> None:
        """Удержание 💡: показать перевод фразы и английский оригинал примера без смены чекбокса."""
        prev = self._holding_id
        self._holding_id = entry_id
        self.active_entry_id = entry_id
        if btn is not None:
            self._grab.take(btn)
        if prev and prev != entry_id:
            self._sync_card_visibility(prev)
        self._sync_card_visibility(entry_id)

    def hint_up(self, entry_id: str | None = None) -> None:
        """Отпускание 💡: вернуть карточку в исходный вид без изменения чекбокса."""
        self._grab.release()
        prev = self._holding_id
        if entry_id is not None and prev != entry_id:
            return
        self._holding_id = None
        if prev:
            self._sync_card_visibility(prev)

    def _sync_card_visibility(self, entry_id: str) -> None:
        """Обновить видимость скрытых строк на месте — без пересоздания виджетов и скачков высоты."""
        info = self._card_widgets.get(entry_id)
        if not info:
            return
        revealed = self.is_hint_revealed(entry_id)
        holding = self._holding_id == entry_id
        e = info["entry"]
        info["ru_lbl"].configure(
            text=self._meaning_text(e) if revealed else "",
            fg=AMBER if holding else TEXT,
        )
        for lbl, ex in info["ex_en_pairs"]:
            lbl.configure(text=ex["en"] if revealed else "", fg=AMBER if holding else CYAN)
        info["btn_hint"].set_active(holding)

    def _sync_all_visibility(self) -> None:
        for eid in list(self._card_widgets.keys()):
            self._sync_card_visibility(eid)

    def select_entry(self, entry_id: str) -> None:
        self.active_entry_id = entry_id
        e = self._active_entry()
        if e is not None:
            target = self._target_text(e)
            self.status.configure(text=_t("Произнесите: {0}").format(target))
        for eid, info in self._card_widgets.items():
            active = eid == self.active_entry_id
            info["card"].configure(highlightbackground=self._card_border_color(eid))
            info["btn_mic"].set_active(active)

    def start_mic(self, entry_data: dict) -> None:
        """Выбрать карточку и запустить/остановить сканер произношения (проверяет example.en)."""
        self.select_entry(entry_data["id"])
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
    def _meaning_text(e: dict) -> str:
        return glossing.tr(e.get("meaning_ru", ""))

    @staticmethod
    def _example_ui_text(ex: dict) -> str:
        return glossing.tr(ex.get("ru", ""))

    @staticmethod
    def _target_text(e: dict) -> str:
        """Ожидаемый текст для микрофона: английский оригинал нижнего примера (example.en)."""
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
        self.record_rep(e["id"], score)
        if self.ctx is not None:
            self.check.judge(score, self._advance_entry, lambda eid=e["id"]: self.active_entry_id == eid)
        elif passed(score):
            self.status.configure(text=_t("Отлично ({0}%)!").format(score))
        self.render()

    def on_key(self, event) -> str | None:
        """Единые хоткеи сканера: M — микрофон, T (держать) — подсказка для активной карточки."""
        if self.focus_get() == self.ent_search:
            return None
        if is_mic_key(event):
            self.check.toggle()
            return "break"
        if is_hint_key(event):
            e = self._active_entry()
            if e is not None:
                self.hint_down(e["id"])
                self.check.hint_down(f"{e['phrase']} — {self._meaning_text(e)}")
            return "break"
        return None

    def on_key_release(self, event) -> None:
        if is_hint_key(event):
            self.hint_up()
            self.check.hint_up()

    def render(self) -> None:
        self._grab.release()
        self._holding_id = None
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
        revealed = self.is_hint_revealed(eid)

        is_known = eid in self._known_ids
        card = tk.Frame(
            self.cards.inner,
            bg=BG2,
            highlightthickness=2 if is_known else 1,
            highlightbackground=self._card_border_color(eid),
        )
        card.pack(fill=tk.X, padx=px(8), pady=px(5))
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

        # 💡 — кнопка удержания (press-and-hold через HoldGrab)
        btn_hint = HudButton(
            head,
            "💡",
            None,
            height=22,
            font_size=8,
            width=36,
            active=False,
            color=AMBER,
        )
        btn_hint.pack(side=tk.RIGHT, padx=(px(2), 0))
        self._grab.bind(
            btn_hint,
            lambda b, entry_id=eid: self.hint_down(entry_id, b),
            lambda entry_id=eid: self.hint_up(entry_id),
        )
        btn_hint.bind("<Leave>", lambda _ev, entry_id=eid: self.hint_up(entry_id) if self._grab.btn is None else None, add="+")

        rep_txt, rep_col = self._rep_badge_text_and_color(eid)
        rep_lbl = L(head, rep_txt, fg=rep_col, size=9, bold=True, mono=True, bg=PANEL)
        rep_lbl.pack(side=tk.RIGHT, padx=(px(4), px(4)))

        known_var = tk.BooleanVar(master=card, value=is_known)
        cb_known = tk.Checkbutton(
            head,
            text=_t("Знаю"),
            variable=known_var,
            command=lambda entry_id=eid, v=known_var: self.set_known(entry_id, bool(v.get())),
            bg=BG2,
            fg=GREEN if is_known else TEXT,
            selectcolor=PANEL,
            activebackground=BG2,
            activeforeground=GREEN,
            highlightthickness=0,
            bd=0,
            cursor="hand2",
        )
        cb_known.pack(side=tk.RIGHT, padx=(px(4), px(4)))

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

        # Зарезервированная строка под фразовым глаголом: перевод на языке интерфейса
        ru_slot = tk.Frame(card, bg=BG2, height=px(26))
        ru_slot.pack(fill=tk.X, padx=px(8), pady=(px(2), px(2)))
        ru_slot.pack_propagate(False)
        ru_lbl = L(ru_slot, self._meaning_text(e) if revealed else "", fg=TEXT, size=10, bg=BG2,
                   justify=tk.LEFT, wraplength=px(640))
        ru_lbl.pack(anchor="w")

        # Нижняя часть: пример на языке интерфейса (всегда виден) + резервная строка EN оригинала
        ex_ru_labels = []
        ex_en_pairs = []
        for ex in e.get("examples", []):
            row = tk.Frame(card, bg=BG2)
            row.pack(fill=tk.X, padx=px(8), pady=(px(2), px(6)))
            txt = tk.Frame(row, bg=BG2)
            txt.pack(side=tk.LEFT, fill=tk.X, expand=True)
            ui_ex = self._example_ui_text(ex)
            ru_ex_lbl = L(txt, ui_ex, fg=TEXT, size=10, bg=BG2, justify=tk.LEFT,
                          wraplength=px(620))
            ru_ex_lbl.pack(anchor="w")
            ex_ru_labels.append(ru_ex_lbl)

            en_slot = tk.Frame(txt, bg=BG2, height=px(36))
            en_slot.pack(fill=tk.X, pady=(px(2), 0))
            en_slot.pack_propagate(False)
            en_ex_lbl = L(en_slot, ex["en"] if revealed else "", fg=CYAN, size=10, bg=BG2,
                          justify=tk.LEFT, wraplength=px(620))
            en_ex_lbl.pack(anchor="w")
            ex_en_pairs.append((en_ex_lbl, ex))

            if self.ctx is not None and hasattr(self.ctx, "audio_button"):
                self.ctx.audio_button(row, "🔊", lambda s=ex["en"]: s,
                                      height=22, font_size=8, width=36).pack(side=tk.RIGHT, anchor="n")

        for wdg in (card, head, ru_slot, ru_lbl):
            wdg.bind("<Button-1>", lambda _ev, entry_id=eid: self.select_entry(entry_id))

        self._card_widgets[eid] = {
            "entry": e,
            "card": card,
            "btn_mic": btn_mic,
            "btn_hint": btn_hint,
            "ru_lbl": ru_lbl,
            "ru_slot": ru_slot,
            "ex_ru_labels": ex_ru_labels,
            "ex_en_pairs": ex_en_pairs,
            "ex_en_labels": [lbl for lbl, _ in ex_en_pairs],
            "known_var": known_var,
            "cb_known": cb_known,
            "rep_lbl": rep_lbl,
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
