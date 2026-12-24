"""Экран «Словообразование»: аффиксация, конверсия, словосложение, семейства слов.

Данные — stamina/english/data/word_formation.json.
Паттерн UI как у фразовых глаголов: слева категории/фильтры, справа карточки.
"""
from __future__ import annotations

import os
import tkinter as tk

from stamina import zen_mode
from stamina.hud import HudButton, HudPanel
from stamina.i18n import t as _t
from stamina.theme import AMBER, BG, BG2, CYAN, GREEN, LINE, MUTED, PANEL, RED, TEXT, px

from . import glossing, word_formation
from .check import HoldGrab, SpeechCheck
from .speech_std import is_hint_key, is_mic_key, passed
from .ui import L, ScrollFrame, entry

LEVELS = ("A1", "A2", "B1", "B2", "C1", "C2")
REP_TARGETS = (5, 10, 15, 20)
REP_THRESHOLD = 80
DATA_PATH = os.path.join(os.path.dirname(__file__), "data", "word_formation.json")
PAGE_SIZE = 30

CAT_TITLES = {
    "affix": _t("Аффиксация"),
    "conversion": _t("Конверсия"),
    "compound": _t("Словосложение"),
    "family": _t("Семейства слов"),
}
SUBKIND_TITLES = {
    "prefix": _t("Префиксы"),
    "suffix": _t("Суффиксы"),
    "zero-derivation": _t("Смена части речи"),
    "root": _t("Корень"),
    "derived": _t("Производные"),
    "related": _t("Связанные"),
    "base": _t("База"),
}


def _subkind_title(cat: str, subkind: str) -> str:
    if subkind in SUBKIND_TITLES:
        return SUBKIND_TITLES[subkind]
    return subkind.replace("+", " + ").replace("noun", "noun").replace("adjective", "adj").replace("verb", "verb")


class WordFormationPage(tk.Frame):
    def __init__(self, master, ctx=None) -> None:
        super().__init__(master, bg=BG)
        self.ctx = ctx
        self.db = word_formation.WordFormationDB(DATA_PATH)
        self.category: str = "affix"
        self.subkind: str | None = None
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
        self.cat_buttons: dict[str, HudButton] = {}
        self.level_buttons: dict[str | None, HudButton] = {}
        self.subkind_buttons: dict[str | None, HudButton] = {}
        self._render_limit: int = PAGE_SIZE
        self._build()
        self._refresh_cat_counts()
        self.select_category("affix")

    # -- build ----------------------------------------------------------------
    def _build(self) -> None:
        top = tk.Frame(self, bg=BG)
        top.pack(fill=tk.X, padx=px(12), pady=(px(6), 0))
        self.top = top
        self.btn_menu = HudButton(top, _t("☰ Категории"), self.toggle_menu, height=24, font_size=8, active=True)
        self.btn_menu.pack(side=tk.LEFT)
        self._title_lbl = L(top, _t("Словообразование"), fg=AMBER, size=14, bold=True)
        self._title_lbl.pack(side=tk.LEFT, padx=(px(10), 0))
        self.btn_focus = HudButton(top, "▣", self.toggle_focus, height=22, font_size=11, color=AMBER, width=28)
        self.btn_focus.pack(side=tk.LEFT, padx=(px(4), 0))
        self.cat_title = L(top, "", fg=CYAN, size=12, bold=True)
        self.cat_title.pack(side=tk.LEFT, padx=(px(10), 0))

        self.cb_hide_ru = tk.Checkbutton(
            top, text=_t("Скрыть перевод"), variable=self.hide_ru, command=self._sync_all_visibility,
            bg=BG, fg=TEXT, selectcolor=BG2, activebackground=BG, activeforeground=CYAN,
            highlightthickness=0, bd=0, cursor="hand2",
        )
        self.cb_hide_ru.pack(side=tk.RIGHT, padx=(px(8), 0))
        rep_box = tk.Frame(top, bg=BG)
        rep_box.pack(side=tk.RIGHT, padx=(px(8), px(4)))
        L(rep_box, _t("Повторы:"), fg=MUTED, size=8, bg=BG).pack(side=tk.LEFT, padx=(0, px(4)))
        for target_val in REP_TARGETS:
            rb = HudButton(rep_box, str(target_val), lambda tv=target_val: self.set_rep_target(tv),
                           height=22, font_size=7, width=28, active=target_val == self._rep_target, color=AMBER)
            rb.pack(side=tk.LEFT, padx=px(1))
            self.rep_target_buttons[target_val] = rb

        row2 = tk.Frame(self, bg=BG)
        row2.pack(fill=tk.X, padx=px(12), pady=(px(4), 0))
        self.var_search = tk.StringVar(master=self)
        self.ent_search = entry(row2, width=40)
        self.ent_search.configure(textvariable=self.var_search)
        self.ent_search.pack(side=tk.LEFT, fill=tk.X, expand=True)
        self.var_search.trace_add("write", lambda *_a: self._on_search_change())
        lv = tk.Frame(row2, bg=BG)
        lv.pack(side=tk.LEFT, padx=(px(8), 0))
        for code in (None, *LEVELS):
            b = HudButton(lv, code or _t("Все"), lambda c=code: self.set_level(c), height=22, font_size=7, active=code is None)
            b.pack(side=tk.LEFT, padx=px(1))
            self.level_buttons[code] = b

        body = tk.Frame(self, bg=BG)
        body.pack(fill=tk.BOTH, expand=True)
        self.left = tk.Frame(body, bg=BG, width=px(260))
        self.left.pack_propagate(False)
        lp = HudPanel(self.left, _t("Категории"))
        lp.pack(fill=tk.BOTH, expand=True)
        self.cat_sf = ScrollFrame(lp.body, bg=PANEL)
        self.cat_sf.pack(fill=tk.BOTH, expand=True)
        for cat in ("affix", "conversion", "compound", "family"):
            b = HudButton(self.cat_sf.inner, CAT_TITLES.get(cat, cat), lambda c=cat: self.select_category(c), height=30, font_size=9)
            b.pack(fill=tk.X, padx=px(4), pady=px(2))
            self.cat_buttons[cat] = b
        self.subkind_title = L(self.cat_sf.inner, _t("Подтип:"), fg=MUTED, size=8, bg=PANEL)
        self.subkind_title.pack(anchor="w", padx=px(6), pady=(px(10), px(2)))
        self.subkind_box = tk.Frame(self.cat_sf.inner, bg=PANEL)
        self.subkind_box.pack(fill=tk.X, padx=px(4), pady=(0, px(4)))

        self.right = tk.Frame(body, bg=BG)
        self.right.pack(side=tk.RIGHT, fill=tk.BOTH, expand=True, padx=(px(6), px(12)), pady=px(6))
        self._pack_left()
        head = tk.Frame(self.right, bg=PANEL, highlightthickness=1, highlightbackground=LINE)
        head.pack(fill=tk.X)
        self.head_title = L(head, "", fg=CYAN, size=18, bold=True, mono=False, bg=PANEL)
        self.head_title.pack(anchor="w", padx=px(12), pady=(px(8), 0))
        self.count_lbl = L(head, "", fg=MUTED, size=9, bg=PANEL)
        self.count_lbl.pack(anchor="w", padx=px(12), pady=(0, px(2)))
        self.rule_lbl = L(head, "", fg=TEXT, size=10, bg=PANEL, justify=tk.LEFT, wraplength=px(900))
        self.rule_lbl.pack(anchor="w", padx=px(12), pady=(0, px(8)))
        self.cards = ScrollFrame(self.right, bg=PANEL)
        self.cards.pack(fill=tk.BOTH, expand=True, pady=(px(4), 0))

        bottom = tk.Frame(self.right, bg=PANEL, highlightthickness=1, highlightbackground=LINE)
        bottom.pack(fill=tk.X, pady=(px(4), 0))
        self.check = SpeechCheck(bottom, self.ctx, self.on_speech, bg=PANEL)
        self.check.pack(fill=tk.X, padx=px(10), pady=px(6))
        self.status = self.check.note
        self.status.configure(text=_t("Выберите карточку и потренируйте произношение производного слова."))

    def _pack_left(self) -> None:
        self.left.pack(side=tk.LEFT, fill=tk.Y, padx=(px(12), px(6)), pady=px(6), before=self.right)

    # -- known/reps persistence ------------------------------------------------
    def _load_known(self) -> set[str]:
        prog = getattr(self.ctx, "progress", None)
        data = getattr(prog, "data", None)
        if isinstance(data, dict):
            raw = data.get("wf_known")
            if isinstance(raw, list):
                return {str(x) for x in raw if x}
        return set()

    def _save_known(self) -> None:
        prog = getattr(self.ctx, "progress", None)
        data = getattr(prog, "data", None)
        if isinstance(data, dict):
            data["wf_known"] = sorted(self._known_ids)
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
        self._refresh_cat_counts()

    def _load_reps(self) -> dict[str, int]:
        prog = getattr(self.ctx, "progress", None)
        data = getattr(prog, "data", None)
        if isinstance(data, dict):
            raw = data.get("wf_reps")
            if isinstance(raw, dict):
                return {str(k): max(0, int(v)) for k, v in raw.items() if isinstance(v, (int, float))}
        return {}

    def _load_rep_target(self) -> int:
        prog = getattr(self.ctx, "progress", None)
        data = getattr(prog, "data", None)
        if isinstance(data, dict):
            raw = data.get("wf_rep_target")
            if isinstance(raw, int) and raw in REP_TARGETS:
                return raw
        return 5

    def _save_reps(self) -> None:
        prog = getattr(self.ctx, "progress", None)
        data = getattr(prog, "data", None)
        if isinstance(data, dict):
            data["wf_reps"] = dict(self._reps)
            data["wf_rep_target"] = self._rep_target
            if hasattr(prog, "save"):
                prog.save()

    def rep_count(self, entry_id: str) -> int:
        return int(self._reps.get(entry_id, 0))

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
        log = getattr(getattr(self.ctx, "progress", None), "log_spoken", None)
        if log is not None:
            log("formation", f"wf:{entry_id}", int(score), int(score) > REP_THRESHOLD)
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

    def _on_search_change(self) -> None:
        self._render_limit = PAGE_SIZE
        self.render()

    # -- navigation ------------------------------------------------------------
    def toggle_menu(self) -> None:
        self.menu_open = not self.menu_open
        if self.menu_open:
            self._pack_left()
        else:
            self.left.pack_forget()
        self.btn_menu.set_active(self.menu_open)

    def select_category(self, cat: str) -> None:
        self._grab.release()
        self.category = cat
        self.subkind = None
        self.active_entry_id = None
        self._render_limit = PAGE_SIZE
        for c, b in self.cat_buttons.items():
            b.set_active(c == cat)
        self._rebuild_subkind_buttons()
        self._refresh_cat_counts()
        self.check.clear()
        self.render()

    def select_subkind(self, subkind: str | None) -> None:
        self._grab.release()
        self.subkind = subkind
        self.active_entry_id = None
        self._render_limit = PAGE_SIZE
        for s, b in self.subkind_buttons.items():
            b.set_active(s == subkind)
        self.render()

    def set_level(self, level: str | None) -> None:
        self.level = level
        self._render_limit = PAGE_SIZE
        for code, b in self.level_buttons.items():
            b.set_active(code == level)
        self.render()

    def _rebuild_subkind_buttons(self) -> None:
        for w in self.subkind_box.winfo_children():
            w.destroy()
        self.subkind_buttons.clear()
        items = self.db.subkinds(self.category)
        all_btn = HudButton(self.subkind_box, _t("Все"), lambda: self.select_subkind(None), height=24, font_size=8, active=True)
        all_btn.pack(fill=tk.X, pady=px(1))
        self.subkind_buttons[None] = all_btn
        for sub, count in items:
            label = f"{_subkind_title(self.category, sub)}  {count}"
            b = HudButton(self.subkind_box, label, lambda s=sub: self.select_subkind(s), height=24, font_size=8)
            b.pack(fill=tk.X, pady=px(1))
            self.subkind_buttons[sub] = b

    def _refresh_cat_counts(self) -> None:
        for cat, btn in self.cat_buttons.items():
            entries = self.db.by_category(cat)
            known = sum(1 for e in entries if e.get("id") in self._known_ids)
            total = len(entries)
            title = CAT_TITLES.get(cat, cat)
            btn.text = f"{title}  {known}/{total}" if total else title
            if known and known >= total:
                btn.color = GREEN
            elif known:
                btn.color = AMBER
            else:
                btn.color = CYAN
            btn._draw()
    # -- selection / visibility ------------------------------------------------
    def visible_entries(self) -> list[dict]:
        q = self.var_search.get().strip()
        if q:
            items = self.db.search(q)
        elif self.subkind:
            items = self.db.by_subkind(self.category, self.subkind)
        else:
            items = self.db.by_category(self.category)
        if q and self.category and not self.subkind:
            # keep search global, but when category chosen and no subkind this is fine
            pass
        if self.level:
            items = [e for e in items if e.get("level") == self.level]
        return list(items)

    def _active_entry(self) -> dict | None:
        items = self.visible_entries()
        if not items:
            return None
        for e in items:
            if e.get("id") == self.active_entry_id:
                return e
        self.active_entry_id = items[0].get("id")
        return items[0]

    def select_entry(self, entry_id: str) -> None:
        self.active_entry_id = entry_id
        e = self._active_entry()
        if e is not None:
            self.status.configure(text=_t("Произнесите: {0}").format(self._target_text(e)))
        for eid, info in self._card_widgets.items():
            info["card"].configure(highlightbackground=self._card_border_color(eid))
            info["btn_mic"].set_active(eid == self.active_entry_id)

    def set_hide_translation(self, hidden: bool) -> None:
        self.hide_ru.set(bool(hidden))
        self._sync_all_visibility()

    def is_hint_revealed(self, entry_id: str) -> bool:
        return (not self.hide_ru.get()) or (self._holding_id == entry_id)

    def hint_down(self, entry_id: str, btn=None) -> None:
        prev = self._holding_id
        self._holding_id = entry_id
        self.active_entry_id = entry_id
        if btn is not None:
            self._grab.take(btn)
        if prev and prev != entry_id:
            self._sync_card_visibility(prev)
        self._sync_card_visibility(entry_id)

    def hint_up(self, entry_id: str | None = None) -> None:
        self._grab.release()
        prev = self._holding_id
        if entry_id is not None and prev != entry_id:
            return
        self._holding_id = None
        if prev:
            self._sync_card_visibility(prev)

    def _sync_card_visibility(self, entry_id: str) -> None:
        info = self._card_widgets.get(entry_id)
        if not info:
            return
        revealed = self.is_hint_revealed(entry_id)
        holding = self._holding_id == entry_id
        e = info["entry"]
        info["ru_lbl"].configure(text=self._meaning_text(e) if revealed else "", fg=AMBER if holding else TEXT)
        info["ex_en_lbl"].configure(text=(e.get("example_en") or "") if revealed else "", fg=AMBER if holding else CYAN)
        info["btn_hint"].set_active(holding)

    def _sync_all_visibility(self) -> None:
        for eid in list(self._card_widgets.keys()):
            self._sync_card_visibility(eid)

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
        info["card"].configure(highlightbackground=self._card_border_color(entry_id), highlightthickness=2 if known else 1)
        var = info.get("known_var")
        if var is not None and bool(var.get()) != known:
            var.set(known)
        cb = info.get("cb_known")
        if cb is not None:
            cb.configure(fg=GREEN if known else TEXT)

    # -- speech ----------------------------------------------------------------
    @staticmethod
    def _meaning_text(e: dict) -> str:
        base_ru = glossing.tr(e.get("base_ru"))
        meaning = glossing.tr(e.get("meaning_ru"))
        if base_ru and meaning and base_ru.lower() != meaning.lower():
            return f"{base_ru} → {meaning}"
        return meaning or base_ru

    @staticmethod
    def _target_text(e: dict) -> str:
        # Train pronunciation of derived/result form; for conversion use the same word.
        return str(e.get("derived") or e.get("base") or "").strip()

    def start_mic(self, entry_data: dict) -> None:
        self.select_entry(entry_data["id"])
        self.check.toggle()

    def on_speech(self, alts, self_score) -> None:
        e = self._active_entry()
        if e is None:
            return
        target = self._target_text(e)
        keyword = target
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

    def _advance_entry(self) -> None:
        items = self.visible_entries()
        if not items:
            return
        ids = [e.get("id") for e in items]
        if self.active_entry_id in ids:
            idx = ids.index(self.active_entry_id)
            if idx + 1 < len(ids):
                self.select_entry(ids[idx + 1])

    def on_key(self, event) -> str | None:
        if self.focus_get() == self.ent_search:
            return None
        if is_mic_key(event):
            self.check.toggle()
            return "break"
        if is_hint_key(event):
            e = self._active_entry()
            if e is not None:
                self.hint_down(e["id"])
                self.check.hint_down(f"{self._target_text(e)} — {self._meaning_text(e)}")
            return "break"
        return None

    def on_key_release(self, event) -> None:
        if is_hint_key(event):
            self.hint_up()
            self.check.hint_up()

    def on_key_up(self, e) -> None:
        # screen.py forwards key release as on_key_up
        self.on_key_release(e)

    # -- render ----------------------------------------------------------------
    def _show_more(self) -> None:
        self._render_limit += PAGE_SIZE
        self.render()

    def render(self) -> None:
        self._grab.release()
        self._holding_id = None
        q = self.var_search.get().strip()
        items = self.visible_entries()
        if items and not any(e.get("id") == self.active_entry_id for e in items):
            self.active_entry_id = items[0].get("id")
        elif not items:
            self.active_entry_id = None

        cat_name = CAT_TITLES.get(self.category, self.category)
        sub_name = _subkind_title(self.category, self.subkind) if self.subkind else _t("Все подтипы")
        if q:
            self.head_title.configure(text=f"{_t('Поиск')}: {q}")
            self.rule_lbl.configure(text=_t("Поиск по базе, производному слову, переводу, правилу и примерам."))
            self.cat_title.configure(text="")
        else:
            self.head_title.configure(text=f"{cat_name} — {sub_name}")
            self.cat_title.configure(text=cat_name)
            # rule hint from first visible item
            rule = ""
            for e in items[:1]:
                rule = e.get("rule") or ""
            self.rule_lbl.configure(text=rule)

        total = len(items)
        shown = min(total, self._render_limit)
        self.count_lbl.configure(text=_t("Показано: {0} из {1}").format(shown, total))

        for w in self.cards.inner.winfo_children():
            w.destroy()
        self._card_widgets.clear()
        if not items:
            L(self.cards.inner, _t("Ничего не найдено"), fg=MUTED, bg=PANEL).pack(pady=px(20))
            return
        for e in items[:shown]:
            self._card(e)
        if shown < total:
            more = tk.Frame(self.cards.inner, bg=PANEL)
            more.pack(fill=tk.X, padx=px(8), pady=(px(4), px(12)))
            HudButton(more, _t("Показать ещё ({0})").format(min(PAGE_SIZE, total - shown)),
                      self._show_more, height=30, font_size=9, color=CYAN).pack(anchor="center")

    def _card(self, e: dict) -> None:
        eid = str(e.get("id"))
        is_active = eid == self.active_entry_id
        revealed = self.is_hint_revealed(eid)
        is_known = eid in self._known_ids

        card = tk.Frame(self.cards.inner, bg=BG2, highlightthickness=2 if is_known else 1,
                        highlightbackground=self._card_border_color(eid))
        card.pack(fill=tk.X, padx=px(8), pady=px(5))

        head = tk.Frame(card, bg=BG2)
        head.pack(fill=tk.X, padx=px(8), pady=(px(6), 0))

        base = str(e.get("base") or "")
        derived = str(e.get("derived") or "")
        affix = str(e.get("affix") or "")
        pos_base = str(e.get("pos_base") or "")
        pos_derived = str(e.get("pos_derived") or "")

        # main line: base + affix -> derived
        if e.get("category") == "conversion":
            main = f"{derived}  [{pos_base} → {pos_derived}]"
            L(head, derived, fg=CYAN, size=13, bold=True, mono=True, bg=BG2).pack(side=tk.LEFT)
            L(head, f"  {pos_base} → {pos_derived}", fg=AMBER, size=9, bold=True, bg=BG2).pack(side=tk.LEFT)
        elif e.get("category") == "compound":
            L(head, base, fg=TEXT, size=12, bold=True, mono=True, bg=BG2).pack(side=tk.LEFT)
            L(head, f" + {affix.replace('+ ','')}", fg=AMBER, size=12, bold=True, mono=True, bg=BG2).pack(side=tk.LEFT)
            L(head, f" → {derived}", fg=CYAN, size=12, bold=True, mono=True, bg=BG2).pack(side=tk.LEFT)
        elif e.get("category") == "family":
            L(head, derived, fg=CYAN, size=13, bold=True, mono=True, bg=BG2).pack(side=tk.LEFT)
            if affix and affix != "(root)":
                L(head, f"  ({affix})", fg=AMBER, size=9, bg=BG2).pack(side=tk.LEFT)
        else:
            # affix
            if str(e.get("subkind")) == "prefix":
                L(head, affix, fg=AMBER, size=12, bold=True, mono=True, bg=BG2).pack(side=tk.LEFT)
                L(head, base, fg=TEXT, size=12, bold=True, mono=True, bg=BG2).pack(side=tk.LEFT)
                L(head, f" → {derived}", fg=CYAN, size=12, bold=True, mono=True, bg=BG2).pack(side=tk.LEFT)
            else:
                L(head, base, fg=TEXT, size=12, bold=True, mono=True, bg=BG2).pack(side=tk.LEFT)
                L(head, affix.replace('-', ''), fg=AMBER, size=12, bold=True, mono=True, bg=BG2).pack(side=tk.LEFT)
                L(head, f" → {derived}", fg=CYAN, size=12, bold=True, mono=True, bg=BG2).pack(side=tk.LEFT)

        L(head, str(e.get("level") or ""), fg=MUTED, size=8, mono=True, bg=PANEL).pack(side=tk.LEFT, padx=(px(8), 0))
        ipa = str(e.get("ipa") or "")
        if ipa:
            L(head, f"/{ipa.strip('/')}/", fg=MUTED, size=9, mono=True, bg=PANEL).pack(side=tk.LEFT, padx=(px(8), 0))

        best = self._scores.get(eid)
        if best is not None:
            col = GREEN if best >= 80 else (AMBER if best >= 60 else RED)
            L(head, f"{best}%", fg=col, size=9, bold=True, mono=True, bg=BG2).pack(side=tk.LEFT, padx=(px(8), 0))

        phrase = self._target_text(e)
        if self.ctx is not None and hasattr(self.ctx, "audio_button"):
            self.ctx.audio_button(head, "▶", lambda p=phrase: p,
                                  height=22, font_size=8, width=36).pack(side=tk.RIGHT, padx=(px(2), 0))

        btn_hint = HudButton(head, "👁", None, height=22, font_size=8, width=36, active=False, color=AMBER)
        btn_hint.pack(side=tk.RIGHT, padx=(px(2), 0))
        self._grab.bind(btn_hint,
                        lambda b, entry_id=eid: self.hint_down(entry_id, b),
                        lambda entry_id=eid: self.hint_up(entry_id))
        btn_hint.bind("<Leave>", lambda _ev, entry_id=eid: self.hint_up(entry_id) if self._grab.btn is None else None, add="+")

        rep_txt, rep_col = self._rep_badge_text_and_color(eid)
        rep_lbl = L(head, rep_txt, fg=rep_col, size=9, bold=True, mono=True, bg=PANEL)
        rep_lbl.pack(side=tk.RIGHT, padx=(px(4), px(4)))

        known_var = tk.BooleanVar(master=card, value=is_known)
        cb_known = tk.Checkbutton(
            head, text=_t("Знаю"), variable=known_var,
            command=lambda entry_id=eid, v=known_var: self.set_known(entry_id, bool(v.get())),
            bg=BG2, fg=GREEN if is_known else TEXT, selectcolor=PANEL,
            activebackground=BG2, activeforeground=GREEN, highlightthickness=0, bd=0, cursor="hand2",
        )
        cb_known.pack(side=tk.RIGHT, padx=(px(4), px(4)))

        btn_mic = HudButton(head, "🎤", lambda entry_data=e: self.start_mic(entry_data),
                            height=22, font_size=8, width=36, active=is_active, color=CYAN)
        btn_mic.pack(side=tk.RIGHT, padx=(px(2), 0))

        # translation / meaning
        ru_slot = tk.Frame(card, bg=BG2, height=px(26))
        ru_slot.pack(fill=tk.X, padx=px(8), pady=(px(2), px(2)))
        ru_slot.pack_propagate(False)
        ru_lbl = L(ru_slot, self._meaning_text(e) if revealed else "", fg=TEXT, size=10, bg=BG2,
                   justify=tk.LEFT, wraplength=px(860))
        ru_lbl.pack(anchor="w")

        # rule line
        rule = str(e.get("rule") or "")
        if rule:
            L(card, rule, fg=MUTED, size=9, bg=BG2, justify=tk.LEFT, wraplength=px(860)).pack(anchor="w", padx=px(8), pady=(0, px(2)))

        # example
        ex_en = str(e.get("example_en") or "")
        ex_ru = glossing.tr(str(e.get("example_ru") or ""))
        ex_en_lbl = None
        ex_ru_lbl = None
        if ex_en or ex_ru:
            row = tk.Frame(card, bg=BG2)
            row.pack(fill=tk.X, padx=px(8), pady=(px(2), px(6)))
            txt = tk.Frame(row, bg=BG2)
            txt.pack(side=tk.LEFT, fill=tk.X, expand=True)
            ex_ru_lbl = L(txt, ex_ru, fg=TEXT, size=10, bg=BG2, justify=tk.LEFT, wraplength=px(820))
            ex_ru_lbl.pack(anchor="w")
            en_slot = tk.Frame(txt, bg=BG2, height=px(24))
            en_slot.pack(fill=tk.X, pady=(px(2), 0))
            en_slot.pack_propagate(False)
            ex_en_lbl = L(en_slot, ex_en if revealed else "", fg=CYAN, size=10, bg=BG2, justify=tk.LEFT, wraplength=px(820))
            ex_en_lbl.pack(anchor="w")
            if self.ctx is not None and hasattr(self.ctx, "audio_button") and ex_en:
                self.ctx.audio_button(row, "▶", lambda s=ex_en: s, height=22, font_size=8, width=36).pack(side=tk.RIGHT, anchor="n")

        for wdg in (card, head, ru_slot, ru_lbl):
            wdg.bind("<Button-1>", lambda _ev, entry_id=eid: self.select_entry(entry_id))

        self._card_widgets[eid] = {
            "entry": e,
            "card": card,
            "btn_mic": btn_mic,
            "btn_hint": btn_hint,
            "ru_lbl": ru_lbl,
            "ex_en_lbl": ex_en_lbl,
            "ex_ru_lbl": ex_ru_lbl,
            "known_var": known_var,
            "cb_known": cb_known,
            "rep_lbl": rep_lbl,
        }

    # -- focus mode ------------------------------------------------------------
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
