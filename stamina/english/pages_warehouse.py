"""Вкладка «СКЛАД КАРТОЧЕК»: список → карточка.

На карточке — русский текст; пользователь говорит английский.
ПОДСКАЗКА: удерживай — виден английский; отпустил — снова русский.
"""
from __future__ import annotations

from stamina.i18n import t as _t

import random
import tkinter as tk

from stamina.hud import HudButton, HudPanel
from stamina.theme import AMBER, BG, BG2, CYAN, GREEN, LINE, MUTED, PANEL, PANEL_HI, RED, TEXT, px

from .check import HoldGrab, SpeechCheck
from .mic import MicPanel
from .speech_std import is_hint_key, is_mic_key
from .textutil import score_sentence, score_word, verdict
from .ui import L, MatchReadout, ScrollFrame, Strip, target_missed
from . import langpack, quality
from . import warehouse as wh
from .vocab import POS_SHORT

VCOL = {"green": GREEN, "amber": AMBER, "red": RED}
WORD_KEY = wh.WORD_KEY


def _clear(frame) -> None:
    for c in frame.winfo_children():
        c.destroy()


class WarehousePage(tk.Frame):
    def __init__(self, master, ctx) -> None:
        super().__init__(master, bg=BG)
        self.ctx = ctx
        self.cards: list[dict] = []
        self.diff_filter: int | None = None
        self.list_mode = "shelf"  # shelf = на складе · away = возвращены в работу
        self.open_slug: str | None = None
        self.active_si = WORD_KEY
        self.mode = "C"   # C перевод · B чтение · D аудио (для предложений)
        self.scores: dict[int, int] = {}
        self._vars: list[tk.BooleanVar] = []
        # удержание подсказки: key → (label, ru, en, size)
        self._faces: dict[int, tuple[tk.Label, str, str, int]] = {}
        self._active_face: tk.Label | None = None
        self._active_ru = ""
        self._active_en = ""
        self._holding: int | None = None
        self._grab = HoldGrab()

        self.strip = Strip(self)
        self.strip.pack(fill=tk.X, padx=px(12), pady=(px(4), 0))

        self.filt = tk.Frame(self, bg=BG)
        self.filt.pack(fill=tk.X, padx=px(12), pady=(px(4), 0))
        self._mode_btns: dict[str, HudButton] = {}
        for mode, label in (("shelf", _t("НА СКЛАДЕ")), ("away", _t("В РАБОТЕ")),
                            ("done", _t("ОТРАБОТАНО")), ("today", _t("СЕГОДНЯ ПОВТОРИТЬ ({0})").format(0))):
            b = HudButton(self.filt, label, lambda m=mode: self.set_list_mode(m), height=28, font_size=9,
                          width=170 if mode == "today" else 120)
            b.pack(side=tk.LEFT, padx=px(2))
            self._mode_btns[mode] = b
        L(self.filt, _t("СЛОЖНОСТЬ"), fg=MUTED, size=8, bold=True, bg=BG).pack(side=tk.LEFT, padx=(px(12), px(6)))
        self._filt_btns: dict[int | None, HudButton] = {}
        for key, label in ((None, _t("ВСЕ")), (1, "★"), (2, "★★"), (3, "★★★")):
            b = HudButton(self.filt, label, lambda k=key: self.set_filter(k), height=28, font_size=9, width=70)
            b.pack(side=tk.LEFT, padx=px(2))
            self._filt_btns[key] = b

        self.panel = HudPanel(self, _t("СКЛАД КАРТОЧЕК"))
        self.panel.pack(fill=tk.BOTH, expand=True, padx=px(40), pady=px(8))
        self.body = self.panel.body

        self.btns = tk.Frame(self, bg=BG)
        self.btns.pack(pady=(0, px(12)))

        self.mic: MicPanel | None = None
        self.match: MatchReadout | None = None
        self.fb: tk.Label | None = None

    def _today_cards(self) -> list[dict]:
        """«Сегодня повторить»: начатые карточки (склад + в работе) с неисчерпанным дневным лимитом."""
        pr, vocab = self.ctx.progress, self.ctx.vocab
        pool = {c["slug"]: c for c in wh.collect_cards(pr, vocab, difficulty=None)}
        for c in wh.collect_away(pr, vocab):
            pool.setdefault(c["slug"], c)
        return [pool[s] for s in quality.due_today(pr, list(pool))]

    def _reload_cards(self) -> None:
        if self.list_mode == "today":
            self.cards = self._today_cards()
        elif self.list_mode == "away":
            self.cards = wh.collect_away(self.ctx.progress, self.ctx.vocab)
        elif self.list_mode == "done":
            self.cards = wh.collect_done(self.ctx.progress, self.ctx.vocab)
        else:
            self.cards = wh.collect_cards(self.ctx.progress, self.ctx.vocab, difficulty=None)
        if self.diff_filter is not None and self.list_mode != "done":
            self.cards = [c for c in self.cards if c["difficulty"] == self.diff_filter]
        elif self.diff_filter is not None and self.list_mode == "done":
            # в отработанном фильтр ★ = число заработанных звёзд
            self.cards = [c for c in self.cards if int(c.get("stars") or 0) == self.diff_filter]

    def refresh(self) -> None:
        self._reload_cards()
        self.open_slug = None
        self.scores = {}
        self.active_si = WORD_KEY
        self._holding = None
        for k, b in self._filt_btns.items():
            b.set_active(k == self.diff_filter)
        for m, b in self._mode_btns.items():
            b.set_active(m == self.list_mode)
        tb = self._mode_btns.get("today")
        if tb is not None:
            n = len(self.cards) if self.list_mode == "today" else len(self._today_cards())
            tb.set_text(_t("СЕГОДНЯ ПОВТОРИТЬ ({0})").format(n))
        self.render()
        self.ctx.changed()

    def set_list_mode(self, mode: str) -> None:
        self.list_mode = mode if mode in ("shelf", "away", "done", "today") else "shelf"
        self.refresh()

    def move_to_done_view(self) -> None:
        self.list_mode = "done"
        self.open_slug = None
        self.refresh()

    def reopen_done(self, slug: str) -> None:
        wh.reopen_on_shelf(self.ctx.progress, slug)
        self.ctx.status(_t("«{0}» снова на складе (прохождение сброшено)").format(slug), CYAN)
        self.ctx.sfx("click")
        self.set_list_mode("shelf")

    def set_filter(self, d: int | None) -> None:
        self.diff_filter = d
        self.refresh()

    def send_to_work(self, slug: str) -> None:
        wh.return_to_work(self.ctx.progress, slug)
        self.ctx.status(_t("«{0}» снято со склада → снова в работу (проверка систем)").format(slug), AMBER)
        self.ctx.sfx("click")
        self.ctx.changed()
        self.refresh()

    def restore_to_shelf(self, slug: str) -> None:
        wh.back_to_warehouse(self.ctx.progress, slug)
        self.ctx.status(_t("«{0}» снова на складе").format(slug), GREEN)
        self.ctx.sfx("click")
        self.ctx.changed()
        self.refresh()

    def return_to_set(self, slug: str) -> None:
        wh.return_to_set(self.ctx.progress, slug)
        self.ctx.status(_t("«{0}» возвращено в набор").format(slug), CYAN)
        self.ctx.sfx("click")
        self.ctx.changed()
        self.refresh()

    def open_card(self, slug: str) -> None:
        if not any(c["slug"] == slug for c in self.cards):
            return
        self.open_slug = slug
        card = next(c for c in self.cards if c["slug"] == slug)
        # текущий прогон (не lifetime best) — каждый проход нужно пройти заново
        self.scores = wh.load_current_scores(self.ctx.progress, slug)
        self.active_si = WORD_KEY
        self._holding = None
        self.render()

    def set_pass_goal(self, n: int) -> None:
        card = self._card()
        if not card or wh.is_done(self.ctx.progress, card["slug"]):
            return
        wh.set_run_goal(self.ctx.progress, card["slug"], n)
        self.ctx.status(_t("Нужно прогонов: {0} (каждый со ср. ≥ {1}%)").format(n, wh.PASS_QUALITY), CYAN)
        self.render()

    def close_card(self) -> None:
        self._hint_up(self._holding)
        self.open_slug = None
        self.scores = {}
        self.active_si = WORD_KEY
        self._reload_cards()
        self.render()

    def shuffle_list(self) -> None:
        if len(self.cards) > 1:
            random.shuffle(self.cards)
            self.render()

    def _card(self) -> dict | None:
        if not self.open_slug:
            return None
        return next((c for c in self.cards if c["slug"] == self.open_slug), None)

    def _sel(self) -> list[bool]:
        card = self._card()
        if not card:
            return []
        return wh.selection(self.ctx.progress, card["slug"], len(card["sentences"]))

    def _on_check(self) -> None:
        card = self._card()
        if not card or not self._vars:
            return
        sel = [v.get() for v in self._vars]
        wh.set_selection(self.ctx.progress, card["slug"], sel)
        if self.active_si >= 0 and (self.active_si >= len(sel) or not sel[self.active_si]):
            self.active_si = next((i for i, on in enumerate(sel) if on), WORD_KEY)
        self.render()

    def _pick_active(self, si: int) -> None:
        if self._holding is not None:
            return
        if si == WORD_KEY:
            self.active_si = WORD_KEY
            self.render()
            return
        sel = self._sel()
        if 0 <= si < len(sel) and sel[si]:
            self.active_si = si
            self.render()

    # -- подсказка: удержание ----------------------------------------------------
    def _bind_hint(self, btn: HudButton, key: int) -> None:
        self._grab.bind(btn, lambda b, k=key: self._hint_down(k, b), lambda k=key: self._hint_up(k))

    def _en_for(self, key: int) -> str:
        face = self._faces.get(key)
        return face[2] if face else ""

    def _speak_en(self, key: int) -> None:
        """Озвучить английский образец (не русский текст на экране)."""
        en = self._en_for(key)
        if not en:
            self.ctx.status(langpack.phrase(self.ctx, "Нет английского образца", "Нет образца ({2})"), AMBER)
            return
        self.ctx.say(en)
        self.ctx.status(langpack.phrase(self.ctx, "Образец (EN)", "Образец ({2})"), CYAN)

    def _side_controls(self, parent, key: int, bg: str) -> tk.Frame:
        """ПОДСКАЗКА (удерживай) + 🔊 EN рядом."""
        right = tk.Frame(parent, bg=bg)
        right.pack(side=tk.RIGHT, padx=px(6))
        hb = HudButton(right, _t("💡 ПОДСКАЗКА"), None, color=AMBER, height=28, font_size=8, width=110)
        hb.pack(pady=(px(2), 0))
        self._bind_hint(hb, key)
        self.ctx.audio_button(right, langpack.phrase(self.ctx, "🔊 EN", "🔊 {2}"), lambda k=key: self._en_for(k),
                              height=28, font_size=8, width=70).pack(pady=(px(2), 0))
        return right

    def _hint_down(self, key: int, btn: HudButton | None = None) -> None:
        face = self._faces.get(key)
        if not face:
            return
        lab, _ru, en, size = face
        if not en:
            self.ctx.status(langpack.phrase(self.ctx, "Нет английского образца", "Нет образца ({2})"), AMBER)
            return
        self._holding = key
        self._grab.take(btn)
        try:
            from stamina import theme
            lab.configure(text=en, fg=CYAN, font=theme.font(size, True))
        except tk.TclError:
            return
        if key == self.active_si and self._active_face is not None:
            try:
                self._active_face.configure(text=en, fg=CYAN, font=theme.font(16, True))
            except tk.TclError:
                pass
        self.ctx.status(langpack.phrase(self.ctx, "Подсказка (держи) · английский", "Подсказка (держи) · {1}"), AMBER)

    def _hint_up(self, key: int | None) -> None:
        if key is None or self._holding != key:
            return
        self._holding = None
        self._grab.release()
        face = self._faces.get(key)
        if not face:
            return
        lab, ru, _en, size = face
        try:
            from stamina import theme
            lab.configure(text=ru, fg=TEXT, font=theme.font(size, True))
        except tk.TclError:
            return
        if key == self.active_si and self._active_face is not None:
            try:
                self._active_face.configure(text=self._active_ru, fg=TEXT, font=theme.font(16, True))
            except tk.TclError:
                pass

    def render(self) -> None:
        self._grab.release()
        self._holding = None
        _clear(self.body)
        _clear(self.btns)
        self.mic = self.match = self.fb = None
        self._faces = {}
        self._active_face = None
        self._vars = []
        stats = wh.ensure_stats(self.ctx.progress)
        n = len(self.cards)
        if self.open_slug is None:
            self._render_list(stats, n)
        else:
            self._render_card(stats, n)

    def _render_list(self, stats: dict, n: int) -> None:
        away_n = len(wh.collect_away(self.ctx.progress, self.ctx.vocab))
        done_n = wh.count_done(self.ctx.progress, self.ctx.vocab)
        shelf_n = wh.count_cards(self.ctx.progress, self.ctx.vocab)
        if self.list_mode == "away":
            self.strip.set(
                _t("В РАБОТЕ · {0}").format(n),
                _t("Сняты со склада для повторения. Можно открыть или вернуть на склад."),
                (stats["ok"] / max(1, stats["flips"])) if stats["flips"] else 0.0,
                _t("склад {0} · отработано {1}").format(shelf_n, done_n),
            )
        elif self.list_mode == "done":
            self.strip.set(
                _t("ОТРАБОТАННЫЙ МАТЕРИАЛ · {0}").format(n),
                _t("Пройденные карточки со звёздами. Можно открыть снова или вернуть на склад."),
                1.0 if n else 0.0,
                _t("склад {0} · в работе {1}").format(shelf_n, away_n),
            )
        else:
            self.strip.set(
                _t("СКЛАД КАРТОЧЕК · {0}").format(n),
                _t("Качественные повторения: слово, чтение, перевод, аудио. Цель 20 — максимум, можно 5/10/15."),
                (stats["ok"] / max(1, stats["flips"])) if stats["flips"] else 0.0,
                _t("в работе {0} · отработано {1}").format(away_n, done_n),
            )
        if not self.cards:
            if self.list_mode == "away":
                L(self.body, _t("НЕТ КАРТОЧЕК «В РАБОТЕ»"), fg=AMBER, size=20, bold=True).pack(pady=(px(50), px(8)))
                L(self.body, _t("Сними слово со склада кнопкой «В РАБОТУ»."), fg=MUTED, size=11).pack()
            elif self.list_mode == "done":
                L(self.body, _t("ОТРАБОТАННЫХ КАРТОЧЕК ПОКА НЕТ"), fg=AMBER, size=20, bold=True).pack(
                    pady=(px(50), px(8)))
                L(self.body, _t("Пройди карточку на складе нужное число раз на хорошем уровне."),
                  fg=MUTED, size=11).pack()
            else:
                L(self.body, _t("СКЛАД ПОКА ПУСТ"), fg=AMBER, size=22, bold=True).pack(pady=(px(50), px(8)))
                L(self.body,
                  _t("Сюда попадают слова «знаю»/выученные с примерами.\nОтметь слово в СКАНЕРЕ и вернись сюда."),
                  fg=MUTED, size=11, justify="center").pack()
            HudButton(self.btns, _t("ОТКРЫТЬ СКАНЕР"), lambda: self.ctx.open_scanner(),
                      color=CYAN, height=36).pack(side=tk.LEFT, padx=px(4))
            if self.list_mode != "shelf":
                HudButton(self.btns, _t("К СКЛАДУ"), lambda: self.set_list_mode("shelf"),
                          color=GREEN, height=36).pack(side=tk.LEFT, padx=px(4))
            return

        sf = ScrollFrame(self.body, bg=PANEL)
        sf.pack(fill=tk.BOTH, expand=True)
        for card in self.cards:
            sel = wh.selection(self.ctx.progress, card["slug"], len(card["sentences"]))
            n_on = sum(1 for x in sel if x)
            row = tk.Frame(sf.inner, bg=PANEL, cursor="hand2",
                           highlightthickness=1, highlightbackground=LINE)
            row.pack(fill=tk.X, pady=px(3), padx=px(2))
            left = tk.Frame(row, bg=PANEL)
            left.pack(side=tk.LEFT, fill=tk.X, expand=True, padx=px(10), pady=px(8))
            L(left, card["ru"] or card["word"], fg=TEXT, size=14, bold=True, bg=PANEL,
              wraplength=px(480)).pack(anchor="w")
            meta = _t("#{0} · {1} · {2} · предложений: {3}").format(
                card["rank"], POS_SHORT.get(card["pos"], (card["pos"] or "").upper()),
                wh.difficulty_text(n_on or card["difficulty"]), len(card["sentences"]))
            if card.get("passed"):
                meta += _t(" · ПРОЙДЕНО · ср. {0}%").format(card.get("avg") or 0)
            elif self.list_mode != "done":
                qc = quality.counts(self.ctx.progress, card["slug"], n_sents=len(card["sentences"]))
                meta += _t(" · качество {0}/{1}").format(qc["filled"], qc["goal"])
            L(left, meta, fg=MUTED, size=8, mono=True, bg=PANEL).pack(anchor="w", pady=(px(2), 0))
            actions = tk.Frame(row, bg=PANEL)
            actions.pack(side=tk.RIGHT, padx=px(8))
            stars = int(card.get("stars") or 0)
            L(actions, wh.stars_glyph(stars) if stars or card.get("passed") else _t("не пройдено"),
              fg=AMBER if stars else MUTED, size=14 if stars else 8, bold=True, bg=PANEL).pack(pady=(0, px(2)))
            if self.list_mode == "away":
                HudButton(actions, _t("НА СКЛАД"), lambda s=card["slug"]: self.restore_to_shelf(s),
                          color=AMBER, height=30, font_size=8, width=120).pack(side=tk.TOP, pady=px(2))
            elif self.list_mode == "done":
                HudButton(actions, _t("НА СКЛАД"), lambda s=card["slug"]: self.reopen_done(s),
                          color=AMBER, height=30, font_size=8, width=120).pack(side=tk.TOP, pady=px(2))
            else:
                HudButton(actions, _t("В РАБОТУ"), lambda s=card["slug"]: self.send_to_work(s),
                          color=AMBER, height=30, font_size=8, width=120).pack(side=tk.TOP, pady=px(2))
            HudButton(actions, _t("В НАБОР"), lambda s=card["slug"]: self.return_to_set(s),
                      color=GREEN, height=30, font_size=8, width=120).pack(side=tk.TOP, pady=px(2))
            HudButton(actions, _t("ОТКРЫТЬ"), lambda s=card["slug"]: self.open_card(s),
                      color=CYAN, height=30, font_size=8, width=120).pack(side=tk.TOP, pady=px(2))
            for wdg in (left, *left.winfo_children()):
                wdg.bind("<Button-1>", lambda _e, s=card["slug"]: self.open_card(s))
                wdg.bind("<Enter>", lambda _e, r=row: self._hover(r, True))
                wdg.bind("<Leave>", lambda _e, r=row: self._hover(r, False))

        HudButton(self.btns, _t("ПЕРЕМЕШАТЬ СПИСОК"), self.shuffle_list, color=AMBER, height=36).pack(
            side=tk.LEFT, padx=px(4))
        if self.list_mode == "shelf":
            if away_n:
                HudButton(self.btns, _t("В РАБОТЕ ({0})").format(away_n), lambda: self.set_list_mode("away"),
                          height=36).pack(side=tk.LEFT, padx=px(4))
            if done_n:
                HudButton(self.btns, _t("ОТРАБОТАНО ({0})").format(done_n), lambda: self.set_list_mode("done"),
                          color=GREEN, height=36).pack(side=tk.LEFT, padx=px(4))

    def _hover(self, row: tk.Frame, on: bool) -> None:
        try:
            bg = PANEL_HI if on else PANEL
            row.configure(bg=bg, highlightbackground=CYAN if on else LINE)
            for c in row.winfo_children():
                if isinstance(c, tk.Frame):
                    c.configure(bg=bg)
                    for x in c.winfo_children():
                        if isinstance(x, tk.Label):
                            x.configure(bg=bg)
        except tk.TclError:
            pass

    def _render_card(self, stats: dict, n: int) -> None:
        card = self._card()
        if not card:
            self.open_slug = None
            self._render_list(stats, n)
            return
        sents = card["sentences"]
        sel = wh.selection(self.ctx.progress, card["slug"], len(sents))
        if self.active_si >= 0 and (self.active_si >= len(sents) or not sel[self.active_si]):
            self.active_si = WORD_KEY

        n_on = sum(1 for x in sel if x)
        n_ok = sum(1 for i, on in enumerate(sel) if on and self.scores.get(i, 0) >= wh.FLIP_OK)
        word_ok = self.scores.get(WORD_KEY, 0) >= wh.FLIP_OK

        def fit_wrap(lab, holder, reserve=0):
            """Держать перенос текста по реальной ширине колонки (окно может менять размер)."""
            def _fit(_e=None):
                try:
                    w = holder.winfo_width() - reserve
                    if w > px(140) and abs(int(lab.cget("wraplength")) - w) > 1:
                        lab.configure(wraplength=w)
                except tk.TclError:
                    pass
            holder.bind("<Configure>", _fit, add="+")
            return _fit

        qc = quality.counts(self.ctx.progress, card["slug"], n_sents=len(sents))
        self.strip.set(
            _t("КАРТОЧКА · КАЧЕСТВО"),
            _t("20 — максимум, цель можно уменьшить: 5 / 10 / 15 / 20. Слот загорается сам по баллу (≥ 80–90%)."),
            (qc["filled"] / max(1, qc["goal"])) if qc["goal"] else 0.0,
            _t("{0} / {1} · {2}").format(qc["filled"], qc["goal"],
                                        quality.hint(self.ctx.progress, card["slug"], n_sents=len(sents))),
        )

        top = tk.Frame(self.body, bg=PANEL)
        top.pack(fill=tk.X, pady=(px(4), px(2)))
        HudButton(top, _t("← К СПИСКУ"), self.close_card, height=30, font_size=9, width=120).pack(side=tk.LEFT)
        if self.list_mode == "done" or wh.is_done(self.ctx.progress, card["slug"]):
            HudButton(top, _t("НА СКЛАД"), lambda s=card["slug"]: self.reopen_done(s),
                      color=GREEN, height=30, font_size=9, width=110).pack(side=tk.LEFT, padx=px(4))
        elif self.list_mode == "away" or wh.is_away(self.ctx.progress, card["slug"]):
            HudButton(top, _t("НА СКЛАД"), lambda s=card["slug"]: self.restore_to_shelf(s),
                      color=CYAN, height=30, font_size=9, width=110).pack(side=tk.LEFT, padx=px(4))
        else:
            HudButton(top, _t("В РАБОТУ"), lambda s=card["slug"]: self.send_to_work(s),
                      color=AMBER, height=30, font_size=9, width=110).pack(side=tk.LEFT, padx=px(4))
        HudButton(top, _t("В НАБОР"), lambda s=card["slug"]: self.return_to_set(s),
                  color=GREEN, height=30, font_size=9, width=110).pack(side=tk.LEFT, padx=px(4))
        L(top, _t("#{0} · {1} · отмечено {2}").format(
            card["rank"], POS_SHORT.get(card["pos"], (card["pos"] or "").upper()),
            wh.difficulty_text(n_on)),
          fg=MUTED, size=8, bold=True, mono=True, bg=PANEL).pack(side=tk.LEFT, padx=px(12))

        if not (self.list_mode == "done" or wh.is_done(self.ctx.progress, card["slug"])):
            self._quality_row(card, len(sents))
            self._mode_row()

        done = wh.card_record(self.ctx.progress, card["slug"])
        qc2 = quality.counts(self.ctx.progress, card["slug"], n_sents=len(sents))
        goal_done = bool(qc2["goal"]) and qc2["filled"] >= qc2["goal"]

        # Две колонки: слева карточки для повторения, справа — блок проверки.
        work = tk.Frame(self.body, bg=PANEL)
        work.pack(fill=tk.BOTH, expand=True, pady=px(4))
        work.grid_columnconfigure(0, weight=3, uniform="cols")
        work.grid_columnconfigure(1, weight=2, uniform="cols")
        work.grid_rowconfigure(0, weight=1)
        lcol = tk.Frame(work, bg=PANEL)
        lcol.grid(row=0, column=0, sticky="nsew", padx=(0, px(8)))
        rcol = tk.Frame(work, bg=PANEL)
        rcol.grid(row=0, column=1, sticky="nsew")

        # статус — внизу слева, под карточками; карточки прокручиваются выше
        if done:
            banner = tk.Frame(lcol, bg=PANEL)
            banner.pack(side=tk.BOTTOM, fill=tk.X, pady=(px(4), 0))
            L(banner, _t("✓ В ОТРАБОТАННОМ МАТЕРИАЛЕ"), fg=GREEN, size=14, bold=True, bg=PANEL).pack()
            L(banner, wh.stars_glyph(int(done.get("stars") or 0)), fg=AMBER, size=28, bold=True, bg=PANEL).pack()
            L(banner, _t("средняя точность {0}% · качество {1}/{2} · ★≥60% · ★★≥80% · ★★★≥95%").format(
                done.get("avg", 0), qc2["filled"], qc2["goal"]),
              fg=MUTED, size=8, bg=PANEL).pack()
        else:
            L(lcol,
              _t("Осталось {0} из {1} качественных повторений · {2}. Слот загорается по баллу.").format(
                  max(0, qc2["goal"] - qc2["filled"]), qc2["goal"],
                  quality.hint(self.ctx.progress, card["slug"], n_sents=len(sents))),
              fg=MUTED, size=9, bg=PANEL).pack(side=tk.BOTTOM, fill=tk.X, pady=(px(4), 0))

        sf = ScrollFrame(lcol, bg=PANEL)
        sf.pack(fill=tk.BOTH, expand=True)

        # слово
        w_active = self.active_si == WORD_KEY
        w_bg = BG2 if w_active else PANEL
        wrow = tk.Frame(sf.inner, bg=w_bg, highlightthickness=1,
                        highlightbackground=CYAN if w_active else LINE, cursor="hand2")
        wrow.pack(fill=tk.X, pady=px(3), padx=px(2))
        mid_w = tk.Frame(wrow, bg=w_bg)
        mid_w.pack(side=tk.LEFT, fill=tk.X, expand=True, padx=px(10), pady=px(6))
        L(mid_w, langpack.phrase(self.ctx, "СЛОВО · скажи по-английски", "СЛОВО · скажи {0}"), fg=MUTED, size=8, bold=True, bg=w_bg).pack(anchor="w")
        ru_w = card["ru"] or _t("(нет перевода)")
        face_w = L(mid_w, ru_w, fg=TEXT, size=18, bold=True, bg=w_bg, wraplength=px(340))
        face_w.pack(anchor="w")
        fit_wrap(face_w, mid_w, px(4))
        self._faces[WORD_KEY] = (face_w, ru_w, card["word"], 18)
        # слово с переводом видно всегда — это опора карточки
        L(mid_w, card["word"], fg=GREEN if word_ok else CYAN, size=12, bold=True, mono=True,
          bg=w_bg).pack(anchor="w", pady=(px(2), 0))
        right_w = tk.Frame(wrow, bg=w_bg)
        right_w.pack(side=tk.RIGHT, padx=px(6))
        ws = self.scores.get(WORD_KEY)
        if ws is not None:
            col = GREEN if ws >= wh.FLIP_OK else (AMBER if ws >= 60 else RED)
            L(right_w, f"{ws}%", fg=col, size=11, bold=True, mono=True, bg=w_bg).pack()
        else:
            L(right_w, _t("проверка ↓"), fg=MUTED, size=8, bg=w_bg).pack()
        for wdg in (wrow, mid_w, face_w):
            wdg.bind("<Button-1>", lambda _e: self._pick_active(WORD_KEY))

        for si, s in enumerate(sents):
            on = sel[si]
            active = si == self.active_si and on
            score = self.scores.get(si)
            row_bg = BG2 if active else PANEL
            row = tk.Frame(sf.inner, bg=row_bg, highlightthickness=1,
                           highlightbackground=CYAN if active else LINE)
            row.pack(fill=tk.X, pady=px(3), padx=px(2))

            var = tk.BooleanVar(value=on)
            self._vars.append(var)
            tk.Checkbutton(row, variable=var, command=self._on_check, bg=row_bg, activebackground=row_bg,
                           selectcolor=BG, fg=TEXT, activeforeground=TEXT, highlightthickness=0, bd=0).pack(
                side=tk.LEFT, padx=(px(6), px(4)))

            mid = tk.Frame(row, bg=row_bg, cursor="hand2")
            mid.pack(side=tk.LEFT, fill=tk.X, expand=True, pady=px(4))
            ru = s.get("ru") or _t("(нет перевода)")
            face = L(mid, ru, fg=TEXT if on else MUTED, size=13, bold=active, bg=row_bg,
                     wraplength=px(340), justify="left")
            face.pack(anchor="w")
            fit_wrap(face, mid, px(4))
            self._faces[si] = (face, ru, s["en"], 13)
            if goal_done:
                # английский открывается только когда выполнена цель по качественным повторениям
                L(mid, s["en"], fg=GREEN if score is not None and score >= wh.FLIP_OK else MUTED,
                  size=10, mono=True, bg=row_bg, wraplength=px(340)).pack(anchor="w")
            elif self.mode == "B" and on:
                # режим ЧТЕНИЕ: английский виден сразу, читаем вслух
                L(mid, s["en"], fg=CYAN, size=10, mono=True, bg=row_bg, wraplength=px(340)).pack(anchor="w")

            right = tk.Frame(row, bg=row_bg)
            right.pack(side=tk.RIGHT, padx=px(6))
            if score is not None:
                col = GREEN if score >= wh.FLIP_OK else (AMBER if score >= 60 else RED)
                L(right, f"{score}%", fg=col, size=11, bold=True, mono=True, bg=row_bg).pack()
            elif on:
                L(right, _t("проверка ↓"), fg=MUTED, size=8, bg=row_bg).pack()
            else:
                L(right, _t("выкл"), fg=MUTED, size=8, bg=row_bg).pack()

            for wdg in (mid, face):
                wdg.bind("<Button-1>", lambda _e, i=si: self._pick_active(i))

        box = tk.Frame(rcol, bg=PANEL, highlightthickness=1, highlightbackground=LINE)
        box.pack(fill=tk.BOTH, expand=True)
        check_sf = ScrollFrame(box, bg=PANEL)
        check_sf.pack(fill=tk.BOTH, expand=True, padx=px(4), pady=px(2))
        panel = tk.Frame(check_sf.inner, bg=PANEL)
        panel.pack(fill=tk.BOTH, expand=True, padx=px(6), pady=px(4))

        en_target = ""
        if self.active_si == WORD_KEY:
            label = langpack.phrase(self.ctx, "АКТИВНО · скажи по-английски:", "АКТИВНО · скажи {0}:")
            show = card["ru"] or _t("(нет перевода)")
            en_target = card["word"]
        elif 0 <= self.active_si < len(sents) and sel[self.active_si]:
            label = langpack.phrase(self.ctx, "АКТИВНО · скажи по-английски:", "АКТИВНО · скажи {0}:")
            show = sents[self.active_si].get("ru") or _t("(нет перевода)")
            en_target = sents[self.active_si]["en"]
        else:
            label = _t("Выбери слово или отмеченное предложение")
            show = ""

        L(panel, label, fg=MUTED, size=8, bold=True, bg=PANEL).pack(anchor="w")
        self._active_ru = show
        self._active_en = en_target
        if show:
            self._active_face = L(panel, show, fg=TEXT, size=16, bold=True, bg=PANEL, wraplength=px(340))
            self._active_face.pack(anchor="w", pady=px(2))
        else:
            self._active_face = None

        if en_target:
            tools = tk.Frame(panel, bg=PANEL)
            tools.pack(anchor="w", pady=(px(2), 0))
            hb = HudButton(tools, _t("💡 ПОДСКАЗКА"), None, color=AMBER, height=30, font_size=9, width=120)
            hb.pack(side=tk.LEFT, padx=(0, px(4)))
            self._bind_hint(hb, self.active_si)
            self.ctx.audio_button(tools, langpack.phrase(self.ctx, "🔊 ОЗВУЧИТЬ EN", "🔊 ОЗВУЧИТЬ {2}"), lambda t=en_target: t,
                                  height=30, font_size=9, width=140).pack(side=tk.LEFT)

            self.check = SpeechCheck(panel, self.ctx, self.on_speech)
            self.check.pack(fill=tk.X, pady=(px(2), 0))
            self.mic, self.match = self.check.mic, self.check.match
            self.fb = L(panel, "", fg=MUTED, size=10, bg=PANEL)
            self.fb.pack(anchor="w")

        HudButton(self.btns, _t("← К СПИСКУ"), self.close_card, color=CYAN, height=36, width=140).pack(
            side=tk.LEFT, padx=px(4))
        HudButton(self.btns, _t("СЛЕДУЮЩАЯ В СПИСКЕ"), self._open_next, color=GREEN, height=36, width=180).pack(
            side=tk.LEFT, padx=px(4))

    def _maybe_complete(self, card: dict) -> None:
        if wh.is_done(self.ctx.progress, card["slug"]):
            return
        if not quality.is_complete(self.ctx.progress, card["slug"]):
            return
        avg = quality.average_score(self.ctx.progress, card["slug"])
        stars, avg2, xp, _improved = wh.clear_by_quality(self.ctx.progress, card["slug"], avg)
        self.scores = {}
        self.active_si = WORD_KEY
        self.ctx.sfx("bell")
        msg = _t("Цель набрана → ОТРАБОТАНО · {0} · ср. {1}%").format(wh.stars_glyph(stars), avg2)
        if xp:
            msg += f"  +{xp} XP"
        self.ctx.status(msg, GREEN)
        self.ctx.changed()
        self.list_mode = "done"
        self._reload_cards()
        self.open_slug = card["slug"]
        self.render()

    # -- качество: слоты -------------------------------------------------------
    def _quality_row(self, card: dict, n_sents: int) -> None:
        slug = card["slug"]
        quality.ensure(self.ctx.progress, slug, n_sents=n_sents)
        c = quality.counts(self.ctx.progress, slug, n_sents=n_sents)
        row = tk.Frame(self.body, bg=PANEL)
        row.pack(fill=tk.X, pady=(0, px(2)))
        L(row, _t("КАЧЕСТВЕННЫХ ПОВТОРЕНИЙ"), fg=MUTED, size=8, bold=True, bg=PANEL).pack(
            side=tk.LEFT, padx=(0, px(6)))
        for n in quality.GOAL_CHOICES:
            if n > c["total"]:
                continue
            HudButton(row, str(n), lambda k=n: self.set_quality_goal(k), height=26, font_size=9,
                      width=40, active=(n == c["goal"]), color=GREEN if n == c["goal"] else CYAN).pack(
                side=tk.LEFT, padx=px(2))
        L(row, f"{c['filled']} / {c['goal']}", fg=CYAN, size=11, bold=True, mono=True, bg=PANEL).pack(
            side=tk.LEFT, padx=px(8))
        legend = " · ".join(f"{quality.GROUP_TITLES[g]} {f}/{n}"
                            for g, (f, n) in c["by"].items() if n)
        L(row, legend, fg=MUTED, size=8, bg=PANEL).pack(side=tk.LEFT, padx=px(4))
        cv = tk.Canvas(self.body, bg=PANEL, height=px(20), highlightthickness=0, bd=0)
        cv.pack(fill=tk.X, pady=(0, px(2)))
        cv.bind("<Configure>", lambda _e, q=c: self._draw_slots(cv, q, slug))
        self._draw_slots(cv, c, slug)

    def _draw_slots(self, cv: tk.Canvas, c: dict, slug: str) -> None:
        cv.delete("all")
        w = cv.winfo_width()
        n = max(1, len(c["slots"]))
        if w < 40:
            return
        rec = quality.get(self.ctx.progress, slug) or {}
        raw = rec.get("slots") or {}
        gap = px(2)
        cell = (w - gap * (n - 1)) / n
        nxt = next((s["key"] for s in c["slots"] if s["key"] not in raw), None)
        for i, s in enumerate(c["slots"]):
            x = i * (cell + gap)
            v = raw.get(s["key"])
            if v is not None:
                col = CYAN if v[0] is None else GREEN
                cv.create_rectangle(x, px(2), x + cell, px(17), fill=col, outline=col)
            else:
                edge = AMBER if s["key"] == nxt else LINE
                cv.create_rectangle(x, px(2), x + cell, px(17), fill=BG2, outline=edge)

    def set_quality_goal(self, n: int) -> None:
        card = self._card()
        if not card:
            return
        g = quality.set_goal(self.ctx.progress, card["slug"], n, n_sents=len(card["sentences"]))
        self.ctx.status(_t("Цель: {0} качественных повторений").format(g), CYAN)
        self.render()

    def _mode_row(self) -> None:
        row = tk.Frame(self.body, bg=PANEL)
        row.pack(fill=tk.X, pady=(px(2), px(2)))
        L(row, _t("РЕЖИМ ПРЕДЛОЖЕНИЙ"), fg=MUTED, size=8, bold=True, bg=PANEL).pack(
            side=tk.LEFT, padx=(0, px(6)))
        for key, title in (("C", _t("ПЕРЕВОД")), ("B", _t("ЧТЕНИЕ")), ("D", _t("АУДИО"))):
            HudButton(row, title, lambda k=key: self.set_mode(k), height=26, font_size=8, width=96,
                      active=(self.mode == key)).pack(side=tk.LEFT, padx=px(2))
        L(row, {"C": langpack.phrase(self.ctx, "русский виден · английский скрыт", "русский виден · {1} скрыт"),
                "B": langpack.phrase(self.ctx, "английский виден · читай вслух", "{1} виден · читай вслух"),
                "D": _t("послушай 🔊, затем повтори")}.get(self.mode, ""),
          fg=MUTED, size=8, bg=PANEL).pack(side=tk.LEFT, padx=px(8))

    def set_mode(self, mode: str) -> None:
        self.mode = mode if mode in ("B", "C", "D") else "C"
        self.render()

    def _open_next(self) -> None:
        if not self.cards or not self.open_slug:
            return
        slugs = [c["slug"] for c in self.cards]
        try:
            i = slugs.index(self.open_slug)
        except ValueError:
            self.close_card()
            return
        self.open_card(slugs[(i + 1) % len(slugs)])

    def _record_quality(self, card: dict, group: str, score: int, si: int | None = None,
                        self_rated: bool = False) -> str:
        """Засчитать качественный слот (авто по баллу). Возвращает результат auto()."""
        slug = card["slug"]
        n = len(card["sentences"])
        res, key = quality.auto(self.ctx.progress, slug, group, score, si=si,
                                self_rated=self_rated, n_sents=n)
        if res in ("ok", "self"):
            c = quality.counts(self.ctx.progress, slug, n_sents=n)
            what = _t("самооценка") if res == "self" else _t("слот +1")
            self.ctx.status(_t("{0} · качество {1}/{2}").format(what, c["filled"], c["goal"]), GREEN)
        elif res == "low" and key:
            need = quality.slot_map("word", n)[key]["threshold"]
            if self.fb is not None:
                self.fb.configure(text=_t("Для следующего слота нужно ≥ {0}% (сейчас {1}%)").format(need, score),
                                  fg=AMBER)
        elif res == "cap":
            msg = _t("На сегодня хватит: {0} повторения карточки засчитаны — продолжим завтра").format(
                quality.daily_cap(self.ctx.progress))
            self.ctx.status(msg, AMBER)
            if self.fb is not None:
                self.fb.configure(text=msg, fg=AMBER)
        return res

    def on_speech(self, alts, self_score) -> None:
        card = self._card()
        if not card or self._holding is not None:
            return
        w = self.ctx.vocab.get(card["slug"]) or {}
        level = self.ctx.progress.settings.get("speech_strictness", "normal")
        marks = None
        heard = ""

        if self.active_si == WORD_KEY:
            if self_score is not None:
                score = self_score
            else:
                if not alts:
                    return
                score = score_word(card["word"], alts, w.get("sounds_like"), strictness=level)
                heard = alts[0]
            self.scores[WORD_KEY] = max(self.scores.get(WORD_KEY, 0), score)
            wh.save_current_scores(self.ctx.progress, card["slug"], self.scores)
            if self.match is not None:
                self.match.set(score, None, heard, False, self_rated=self_score is not None)
            ok = score >= wh.FLIP_OK
            xp = wh.record_sentence(self.ctx.progress, card["slug"], WORD_KEY, score, ok=ok)
            text, vk = verdict(score)
            if ok:
                self.ctx.sfx("click")
                msg = _t("Слово: {0}% · {1}").format(score, text)
                if xp:
                    msg += f"  +{xp} XP"
                self.ctx.status(msg, GREEN)
                self._record_quality(card, "A", score, self_rated=self_score is not None)
                sel = self._sel()
                for j, on in enumerate(sel):
                    if on and self.scores.get(j, 0) < wh.FLIP_OK:
                        self.active_si = j
                        break
                self._maybe_complete(card)
                self.render()
            else:
                self.ctx.sfx("error")
                if self.fb is not None:
                    self.fb.configure(text=_t("Совпадение {0}% · нужно ≥ {1}%").format(score, wh.FLIP_OK), fg=VCOL[vk])
            return

        sel = self._sel()
        si = self.active_si
        if si < 0 or si >= len(card["sentences"]) or not sel[si]:
            return
        s = card["sentences"][si]
        if self_score is not None:
            score = self_score
        else:
            if not alts:
                return
            res = [(score_sentence(s["en"], a, w.get("word"), strictness=level), a) for a in alts]
            (score, marks), heard = max(res, key=lambda r: r[0][0])
        self.scores[si] = max(self.scores.get(si, 0), score)
        wh.save_current_scores(self.ctx.progress, card["slug"], self.scores)
        if self.match is not None:
            self.match.set(score, marks, heard, bool(marks) and target_missed(marks, w.get("word") or ""),
                           self_rated=self_score is not None)
        ok = score >= wh.FLIP_OK
        xp = wh.record_sentence(self.ctx.progress, card["slug"], si, score, ok=ok)
        text, vk = verdict(score)
        if ok:
            self.ctx.sfx("click")
            msg = _t("Предложение {0}: {1}% · {2}").format(si + 1, score, text)
            if xp:
                msg += f"  +{xp} XP"
            self.ctx.status(msg, GREEN)
            grp = "B" if self.mode == "B" else ("D" if self.mode == "D" else "C")
            self._record_quality(card, grp, score, si=si if grp == "B" else None,
                                 self_rated=self_score is not None)
            for j, on in enumerate(sel):
                if on and self.scores.get(j, 0) < wh.FLIP_OK:
                    self.active_si = j
                    break
            self._maybe_complete(card)
            self.render()
        else:
            self.ctx.sfx("error")
            if self.fb is not None:
                self.fb.configure(text=_t("Совпадение {0}% · нужно ≥ {1}%").format(score, wh.FLIP_OK), fg=VCOL[vk])
            self.ctx.status(_t("Ещё раз: {0}%").format(score), VCOL[vk])

    def on_key(self, e) -> None:
        k = e.keysym.lower()
        if self.open_slug is None:
            if k == "r":
                self.shuffle_list()
            return
        if k in ("escape", "backspace"):
            self.close_card()
        elif is_mic_key(e) and self.mic is not None and self._holding is None:
            self.mic.toggle()
        elif is_hint_key(e) and self._holding is None:
            self._hint_down(self.active_si)     # T — держать, как кнопку 💡 ПОДСКАЗКА

    def on_key_up(self, e) -> None:
        if is_hint_key(e) and self._holding is not None:
            self._hint_up(self._holding)
