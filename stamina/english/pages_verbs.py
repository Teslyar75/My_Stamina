"""Вкладка ГЛАГОЛЫ: слева ☰ все глаголы карточками, справа один глагол и 12 времён с проверкой речи."""
from __future__ import annotations

import tkinter as tk

from stamina import zen_mode
from stamina.hud import HudButton
from stamina.i18n import t as _t
from stamina.theme import AMBER, BG, BG2, CYAN, GREEN, LINE, MUTED, PANEL, RED, TEXT, px

from stamina.languages import lesson_path as lp
from stamina.languages.path_data import VerbDeck
from stamina.languages.path_page import MIC_W, MODE, STATUS, wrap

from . import conjugation, quality, verbs
from .check import SpeechCheck
from .speech_std import is_hint_key, is_mic_key, passed
from .ui import Flow, L, ScrollFrame, Strip
from .verbs_list import VerbList
from .verbs_portal import VerbsPortal, is_portal_key

VCOL = {"green": GREEN, "amber": AMBER, "red": RED}
VERB_SWIPE_THRESHOLD = 72


class VerbsTab(tk.Frame):
    """active_si — что проверяет микрофон: номер времени или −1, сам глагол."""

    def __init__(self, master, ctx) -> None:
        super().__init__(master, bg=BG)
        self.ctx = ctx
        self.slug = verbs.entries()[0]["slug"]
        self.active_si = 0
        # как в сканере: исходно по настройке «Сразу показывать перевод», кнопка ПЕРЕВОД — показать/скрыть
        self.show_ru = bool(ctx.progress.settings.get("show_tr"))
        self._scores: dict[str, int] = {}
        self.deck = VerbDeck(ctx.progress)
        self._swipe_origin: tuple[int, int] | None = None
        self._build()
        self.refresh()

    # -- сборка ---------------------------------------------------------------
    def _build(self) -> None:
        self.strip = Strip(self)       # заголовок виден только в справочнике: времена важнее
        body = tk.Frame(self, bg=BG)
        body.pack(fill=tk.BOTH, expand=True)
        self.body = body
        self.reference = None  # Справочник (pages_reference) создаём по первому открытию
        self.portal = None     # Портал спряжения (verbs_portal) — тоже по первому открытию
        self.after_idle(self._bind_reference_key)

        self.list = VerbList(body, self.ctx, self.deck, self.select_verb, self.sort_verb)
        self.list.pack(side=tk.LEFT, fill=tk.Y, padx=(px(12), px(6)), pady=px(6))
        right = tk.Frame(body, bg=BG)
        right.pack(side=tk.LEFT, fill=tk.BOTH, expand=True, padx=(px(6), px(12)), pady=px(6))
        self.right = right

        head = tk.Frame(right, bg=PANEL, highlightthickness=1, highlightbackground=LINE)
        head.pack(fill=tk.X)
        self.head = head
        head_top = tk.Frame(head, bg=PANEL)
        head_top.pack(fill=tk.X, padx=px(12), pady=(px(5), 0))
        self.word_lbl = L(head_top, "", fg=CYAN, size=20, bold=True, mono=True, bg=PANEL)
        self.word_lbl.pack(side=tk.LEFT, anchor="w")
        self.btn_menu = HudButton(head_top, "☰", self.toggle_menu, height=24, font_size=11, width=32, active=True)
        self.btn_menu.pack(side=tk.RIGHT)
        self.btn_focus = HudButton(head_top, _t("⛶ ФОКУС"), self.toggle_focus, height=24, font_size=8, color=AMBER)
        self.btn_focus.pack(side=tk.RIGHT, padx=px(4))
        self.swipe_badge = L(head_top, "", fg=MUTED, size=9, bold=True, mono=True, bg=PANEL)
        self.swipe_badge.pack(side=tk.RIGHT, anchor="e", padx=px(4))
        self.ru_lbl = wrap(L(head_top, "", fg=TEXT, size=11, bg=PANEL))
        self.ru_lbl.pack(side=tk.LEFT, fill=tk.X, expand=True, padx=(px(12), 0))
        self.forms_row = Flow(head, gap=4)          # формы: нажал — прозвучала
        self.forms_row.pack(fill=tk.X, padx=px(12), pady=px(3))

        tools = Flow(head, gap=4)
        tools.pack(fill=tk.X, padx=px(12), pady=(0, px(3)))
        self.tools = tools

        def tool(text, cmd, **kw) -> HudButton:
            return tools.add(HudButton(tools, text, cmd, height=24, font_size=8, **kw))
        self.known_btn = tool(_t("✓ ЗНАЮ"), lambda: self.toggle_mark("known"), color=GREEN)
        self.unknown_btn = tool(_t("✕ НЕ ЗНАЮ"), lambda: self.toggle_mark("unknown"), color=AMBER)
        self.back_btn = tool(_t("↩ В ОСНОВНОЙ"), lambda: self.mark_verb(""))
        tools.add(self.ctx.audio_button(tools, _t("🔊 СЛОВО"), lambda: self._verb()["word"],
                                        height=24, font_size=8))
        tools.add(self.ctx.audio_button(tools, _t("🔊 ПРИМЕР"), lambda: self._active_sent()["en"],
                                        height=24, font_size=8))
        self.word_btn = tool(_t("🎤 САМ ГЛАГОЛ"), lambda: self.select_row(-1))
        tool(_t("ПЕРЕВОД"), self.toggle_ru, active=self.show_ru)
        tool(_t("СЛУЧАЙНЫЙ"), self.random_verb, color=AMBER)
        tool(_t("СПРАВОЧНИК"), self.open_reference, color=GREEN)
        self.back_btn._flow_shown = False
        self.count_lbl = wrap(L(head, "", fg=MUTED, size=8, bg=PANEL))
        self.count_lbl.pack(fill=tk.X, padx=px(12), pady=(0, px(4)))

        for wdg in (head, head_top, self.word_lbl, self.swipe_badge, self.ru_lbl,
                    self.forms_row, self.count_lbl):
            wdg.bind("<ButtonPress-1>", self._on_swipe_start, add="+")
            wdg.bind("<B1-Motion>", self._on_swipe_move, add="+")
            wdg.bind("<ButtonRelease-1>", self._on_swipe_end, add="+")

        work = tk.Frame(right, bg=BG)
        work.pack(fill=tk.BOTH, expand=True, pady=(px(4), 0))
        box = tk.Frame(work, bg=PANEL, highlightthickness=1, highlightbackground=LINE)
        box.pack(side=tk.RIGHT, fill=tk.Y, padx=(px(4), 0))
        self.say_lbl = wrap(L(box, "", fg=TEXT, size=10, bg=PANEL))
        self.say_lbl.pack(fill=tk.X, padx=px(8), pady=(px(4), 0))
        # единый блок проверки — как в сканере (check.SpeechCheck)
        self.check = SpeechCheck(box, self.ctx, self.on_speech, bg=PANEL, compact=True)
        self.check.pack(fill=tk.X, padx=px(6), pady=(0, px(4)))
        self.check.as_column(box, MIC_W)
        self.rows_sf = ScrollFrame(work, bg=PANEL)
        self.rows_sf.autohide = True
        self.rows_sf.pack(side=tk.LEFT, fill=tk.BOTH, expand=True)
        self.mic = self.check.mic
        self.status = self.check.note
        self.status.configure(text=_t("Выберите пример и проверьте произношение."))

    # -- данные ---------------------------------------------------------------
    def _verb(self) -> dict:
        return verbs.find(self.slug) or verbs.entries()[0]

    def _sents(self) -> list[dict]:
        return verbs.sentences(self._verb())

    def _active_sent(self) -> dict:
        if self.active_si < 0:
            verb = self._verb()
            return {"en": verb["word"], "ru": verb["ru"]}
        return self._sents()[self.active_si]

    def _score_key(self, i: int) -> str:
        return f"{self.slug}:{i}"

    def _best(self, i: int) -> int | None:
        return verbs.best_score(self._scores, self.slug, i)

    # -- отрисовка ------------------------------------------------------------
    def refresh(self) -> None:
        self.list.apply(keep=True)
        self._show_verb()

    def _show_verb(self) -> None:
        """Правая часть: выбранный глагол целиком."""
        if verbs.find(self.slug) is None:
            self.slug = verbs.entries()[0]["slug"]
        self._scores = dict(self.ctx.progress.data.get("verb_scores") or {})
        verb = self._verb()
        self.card = self.deck.item(self.slug)
        self.list.select(self.slug)
        self.word_lbl.configure(text=verb["word"])
        self.ru_lbl.configure(text=verb["ru"])
        self._render_forms(verb)
        self._render_rows()
        self._render_counts()
        self._sync_mark_ui()
        if not self.status.cget("text"):
            self.status.configure(text=_t("Выберите пример и проверьте произношение."), fg=MUTED)

    def _render_forms(self, verb: dict) -> None:
        for w in self.forms_row.items:
            w.destroy()
        self.forms_row.items.clear()
        f, pack = verb["forms"], verb["pack"]
        irregular = self.card["irregular"]
        for name, form in (("V1", f["base"]), ("V2", pack.get("v2") or f["past"]), ("V3", pack.get("v3") or f["pp"]),
                           ("HE / SHE", pack.get("s") or conjugation.third_person(f["base"])), ("-ING", f["ing"])):
            say = form.replace("/", ", ")
            self.forms_row.add(self.ctx.audio_button(self.forms_row, f"{name}  {form}", lambda t=say: t,
                                                     height=24, font_size=8))
        rank = self.card["rank"]
        self.info_lbl = self.forms_row.add(L(self.forms_row, "", size=9, bg=PANEL))
        for text, color in ((_t("неправильный") if irregular else _t("правильный"), AMBER if irregular else GREEN),
                            (self.card["level"], CYAN), (f"#{rank}" if rank else "", MUTED)):
            if text:
                self.forms_row.add(L(self.forms_row, text.upper(), fg=color, size=8, bold=True, bg=PANEL))

    def _render_rows(self) -> None:
        top = self.rows_sf.canvas.yview()[0]
        for c in self.rows_sf.inner.winfo_children():
            c.destroy()
        sents = self._sents()
        for i, sent in enumerate(sents):
            active = i == self.active_si
            step = self.card["steps"][i]
            bg = BG2 if active else PANEL
            row = tk.Frame(self.rows_sf.inner, bg=bg, highlightthickness=1,
                           highlightbackground=CYAN if active else LINE, cursor="hand2")
            row.pack(fill=tk.X, pady=px(3), padx=px(2))
            tk.Frame(row, bg=STATUS[step["status"]][0], width=px(4)).pack(side=tk.LEFT, fill=tk.Y)

            right = tk.Frame(row, bg=bg)
            right.pack(side=tk.RIGHT, padx=px(6), pady=px(4))
            best = self._best(i)
            if best is not None:
                col = GREEN if best >= 80 else (AMBER if best >= 60 else RED)
                L(right, f"{best}%", fg=col, size=10, bold=True, mono=True, bg=bg).pack()
            else:
                L(right, "—", fg=MUTED, size=9, bg=bg).pack()
            self.ctx.audio_button(right, _t("🔊"), lambda t=sent["en"]: t, height=24,
                                  font_size=8, width=34).pack(pady=(px(2), 0))
            marks = tk.Frame(right, bg=bg)
            marks.pack(pady=(px(3), 0))
            for text, mark, status, color in (("✓", "known", lp.MASTERED, GREEN), ("↻", "review", lp.NEEDS_REVIEW, AMBER)):
                on = step["status"] == status
                b = L(marks, text, fg=BG if on else color, size=10, bold=True, bg=color if on else bg, cursor="hand2")
                b.pack(side=tk.LEFT, padx=px(2), ipadx=px(4))
                b.bind("<Button-1>", lambda _e, n=i, m=mark: self.mark_tense(n, m))

            mid = tk.Frame(row, bg=bg)
            mid.pack(side=tk.LEFT, fill=tk.X, expand=True, padx=(px(8), px(4)), pady=px(5))
            tense = wrap(L(mid, f"{i + 1:02d} · {sent['tense']}", fg=CYAN if active else TEXT, size=9, bold=True, bg=bg))
            tense.pack(fill=tk.X)
            hint = wrap(L(mid, f"{sent['tense_ru']} · {sent['hint']}", fg=MUTED, size=8, bg=bg))
            hint.pack(fill=tk.X)
            en = L(mid, sent["en"], fg=TEXT if active else TEXT, size=11, bold=active, bg=bg)
            wrap(en).pack(fill=tk.X)
            if self.show_ru:
                wrap(L(mid, sent["ru"], fg=MUTED, size=9, bg=bg)).pack(fill=tk.X, pady=(px(1), 0))
            if active:
                self._render_forms_table(mid, sent["key"], bg)

            for wdg in (row, mid, tense, hint, en):
                wdg.bind("<Button-1>", lambda _e, n=i: self.select_row(n))
            row.bind("<Enter>", lambda _e, w=row, b=bg: self._hover(w, True, b))
            row.bind("<Leave>", lambda _e, w=row, b=bg: self._hover(w, False, b))
        self.rows_sf.canvas.yview_moveto(top)

    def _render_forms_table(self, parent, tense: str, bg: str) -> None:
        """Утверждение, отрицание и вопрос по лицам; нажал на форму — она прозвучала."""
        pack = self._verb()["pack"]
        speak = getattr(self.ctx, "say", None)
        for mode in ("affirmative", "negative", "question"):
            cells = conjugation.table(self.slug, mode=mode, v2=pack.get("v2"), v3=pack.get("v3"))[tense]
            line = Flow(parent, gap=1, bg=bg)
            line.pack(fill=tk.X, pady=(px(2), 0))
            line.add(L(line, MODE[mode] + ":", fg=MUTED, size=8, bg=bg))
            for text in dict.fromkeys(cells.values()):
                cell = line.add(L(line, text, fg=CYAN, size=9, bg=bg, cursor="hand2", padx=px(4)))
                if speak is not None:
                    cell.bind("<Button-1>", lambda _e, t=text: speak(t))

    @staticmethod
    def _hover(row, on: bool, bg: str) -> None:
        try:
            row.configure(highlightbackground=CYAN if on else LINE) if bg == PANEL else None
        except tk.TclError:
            pass

    def _render_counts(self) -> None:
        c = quality.counts(self.ctx.progress, "verb:" + self.slug, "verb", 12)
        done = sum(1 for i in range(12) if (self._best(i) or 0) >= 80)
        steps = self.card["steps"]
        self.count_lbl.configure(text=_t("Проверено примеров: {0}/12 · качество: {1}/{2}").format(
            done, c["filled"], c["goal"]) + "  ·  " + _t("Изучено времён: {0}/12").format(
            sum(x["status"] == lp.MASTERED for x in steps)))
        info = self.card["info"]
        color, name = STATUS[info["status"]]
        self.info_lbl.configure(text=f"{self.card['ipa']}  {name} · {int(info['pct'])}%".strip(), fg=color)
        self.word_btn.set_active(self.active_si < 0)
        self.say_lbl.configure(text=_t("Произнесите: {0}").format(self._active_sent()["en"]))

    # -- справочник -----------------------------------------------------------
    def open_reference(self) -> None:
        """Справочник неправильных и частых глаголов вместо 12 примеров."""
        from .pages_reference import ReferencePanel
        if self.reference is None:
            self.reference = ReferencePanel(self, self.ctx, on_back=self.close_reference)
        self.body.pack_forget()
        self.strip.pack(fill=tk.X, padx=px(12), pady=(px(6), 0))
        self.reference.pack(fill=tk.BOTH, expand=True)
        self.strip.set(_t("ГЛАГОЛЫ · СПРАВОЧНИК"),
                       _t("Начните вводить глагол — список фильтруется сразу. Enter открывает, ←/→ — время, ↑/↓ — лицо, Ctrl+Enter — «→ в карточку», F2 — назад."))
        self.reference.search.focus_set()

    def _bind_reference_key(self) -> None:
        """F2 — открыть/закрыть справочник, пока вкладка ГЛАГОЛЫ на экране."""
        def on_f2(_e):
            try:
                if not self.winfo_ismapped():
                    return None
            except tk.TclError:
                return None
            if self.portal_open():
                return "break"          # портал на весь экран — сначала выйти из него
            if self.reference is not None and self.reference.winfo_ismapped():
                self.close_reference()
            else:
                self.open_reference()
            return "break"
        try:
            self.winfo_toplevel().bind("<F2>", on_f2, add="+")
        except tk.TclError:
            pass

    def close_reference(self) -> None:
        if self.reference is not None:
            self.reference.pack_forget()
            self.strip.pack_forget()
        self.body.pack(fill=tk.BOTH, expand=True)
        self.refresh()

    # -- меню ☰ и «Фокус» ⛶ -----------------------------------------------------
    def toggle_menu(self) -> None:
        """Список глаголов: показать или убрать, чтобы времена заняли всю ширину."""
        if self.list.winfo_manager():
            self.list.pack_forget()
        else:
            self.list.pack(side=tk.LEFT, fill=tk.Y, padx=(px(12), px(6)), pady=px(6), before=self.right)
        self.btn_menu.set_active(bool(self.list.winfo_manager()))

    def _zen(self):
        """Фокус держит весь хаб «Наборы»: прячутся его вкладки и всё, что выше."""
        node = self.master
        while node is not None and not getattr(node, "zen_hub", False):
            node = getattr(node, "master", None)
        return node or self

    def in_focus(self) -> bool:
        return zen_mode.is_active(self._zen())

    def toggle_focus(self, on: bool | None = None, **_kw) -> None:
        host = self._zen()
        active = zen_mode.is_active(host)
        on = (not active) if on is None else on
        if on and not active:
            zen_mode.enter(host)
        elif not on and active:
            zen_mode.exit_zen(host)

    def after_zen_toggle(self, on: bool) -> None:
        self.btn_focus.set_active(on)

    # -- портал спряжения -----------------------------------------------------
    def portal_open(self) -> bool:
        """Портал на весь экран сейчас открыт?"""
        try:
            return self.portal is not None and bool(self.portal.winfo_ismapped())
        except tk.TclError:
            return False

    def open_portal(self) -> None:
        """O / Ctrl+O — портал: 12 времён на одном экране, каждая плитка с озвучкой и проверкой."""
        if self.portal is None:
            self.portal = VerbsPortal(self.winfo_toplevel(), self.ctx, on_close=self.close_portal)
        if self.mic is not None:
            try:
                self.mic.reset()
            except Exception:  # noqa: BLE001
                pass
        self.portal.show(self.slug)

    def close_portal(self) -> None:
        """Вернуться из портала на вкладку: тот же глагол и оценки портала видны сразу."""
        slug = self.portal.slug if self.portal is not None else ""
        if slug and slug != self.slug:
            self.select_verb(slug)
        else:
            self.refresh()
        try:
            self.focus_set()
        except tk.TclError:
            pass

    def destroy(self):
        if self.portal is not None:
            try:
                self.portal.destroy()
            except tk.TclError:
                pass
            self.portal = None
        super().destroy()

    # -- действия -------------------------------------------------------------
    def select_verb(self, slug: str) -> None:
        if slug == self.slug:
            return
        if self.mic is not None:
            try:
                self.mic.reset()
            except Exception:  # noqa: BLE001
                pass
        self.slug = slug
        self.active_si = 0
        self.check.clear()
        self.status.configure(text=_t("Выберите пример и проверьте произношение."), fg=MUTED)
        self.rows_sf.canvas.yview_moveto(0)
        self._show_verb()

    def select_row(self, i: int) -> None:
        """Время, которое проверяет микрофон; −1 — сам глагол."""
        if i != self.active_si:
            self.check.clear()
        self.active_si = i
        self._scores = dict(self.ctx.progress.data.get("verb_scores") or {})
        self._render_rows()
        self._render_counts()

    def verb_mark(self, slug: str | None = None) -> str:
        return self.ctx.progress.verb_mark(slug or self.slug)

    def _sync_mark_ui(self, drag_dx: int = 0) -> None:
        mark = self.verb_mark()
        if abs(drag_dx) > 20 and self.list.f["view"] != "main":
            self.head.configure(highlightbackground=CYAN)
            self.swipe_badge.configure(text=_t("↩ В ОСНОВНОЙ"), fg=CYAN)
        elif drag_dx > 20:
            self.head.configure(highlightbackground=GREEN)
            self.swipe_badge.configure(text=f"→ {_t('ЗНАЮ')}", fg=GREEN)
        elif drag_dx < -20:
            self.head.configure(highlightbackground=RED)
            self.swipe_badge.configure(text=f"← {_t('НЕ ЗНАЮ')}", fg=RED)
        elif mark == "known":
            self.head.configure(highlightbackground=GREEN)
            self.swipe_badge.configure(text=f"✓ {_t('ЗНАЮ')}", fg=GREEN)
        elif mark == "unknown":
            self.head.configure(highlightbackground=AMBER)
            self.swipe_badge.configure(text=f"× {_t('НЕ ЗНАЮ')}", fg=AMBER)
        else:
            self.head.configure(highlightbackground=LINE)
            self.swipe_badge.configure(text="", fg=MUTED)
        self.known_btn.set_active(mark == "known")
        self.unknown_btn.set_active(mark == "unknown")
        if self.back_btn._flow_shown != bool(mark):
            self.back_btn._flow_shown = bool(mark)
            self.tools.relayout(self.tools.winfo_width(), force=True)

    def sort_verb(self, slug: str, mark: str) -> None:
        """Переложить глагол в раздел; возвращённый встаёт в конец основного списка."""
        near = self.list.neighbour(slug)
        self.deck.sort(slug, mark)
        self.list.moved(slug, mark)
        if slug == self.slug:
            self.select_verb(near)

    def mark_verb(self, mark: str, *, advance: bool = False) -> None:
        """Отметить открытый глагол; advance — сразу показать следующий."""
        if advance:
            self.sort_verb(self.slug, mark)
            return
        self.deck.sort(self.slug, mark)
        self.list.moved(self.slug, mark)
        self._show_verb()

    def mark_tense(self, i: int, mark: str) -> None:
        """«Знаю» / «Повторить» у одного времени; повторное нажатие снимает отметку."""
        want = {"known": lp.MASTERED, "review": lp.NEEDS_REVIEW}[mark]
        self.deck.record(self.slug, i, mark="" if self.card["steps"][i]["status"] == want else mark)
        self._after_tense()
        if mark == "known" and i == self.active_si:
            self.select_row(self._next_tense(i))

    def _after_tense(self) -> None:
        self.card = self.deck.item(self.slug)
        self.list.apply(keep=True)
        self._render_rows()
        self._render_counts()

    def _next_tense(self, i: int) -> int:
        """Следующее неизученное время после i; все следующие изучены — просто следующее."""
        steps = self.card["steps"]
        return next((n for n in range(i + 1, len(steps)) if steps[n]["status"] != lp.MASTERED),
                    min(i + 1, len(steps) - 1))

    def toggle_mark(self, mark: str) -> None:
        self.mark_verb("" if self.verb_mark() == mark else mark, advance=False)

    def _on_swipe_start(self, e) -> None:
        self._swipe_origin = (int(getattr(e, "x_root", 0)), int(getattr(e, "y_root", 0)))

    def _on_swipe_move(self, e) -> None:
        if self._swipe_origin is None:
            return
        dx = int(getattr(e, "x_root", 0)) - self._swipe_origin[0]
        dy = int(getattr(e, "y_root", 0)) - self._swipe_origin[1]
        if abs(dx) > 10 and abs(dx) > abs(dy):
            self._sync_mark_ui(drag_dx=dx)

    def _on_swipe_end(self, e) -> None:
        origin = self._swipe_origin
        self._swipe_origin = None
        if origin is None:
            return
        dx = int(getattr(e, "x_root", 0)) - origin[0]
        dy = int(getattr(e, "y_root", 0)) - origin[1]
        if abs(dx) > abs(dy):
            if abs(dx) > VERB_SWIPE_THRESHOLD:
                side = self.list.f["view"] != "main"        # из «Знаю» и «Не знаю» — обратно в основной
                self.mark_verb("" if side else "known" if dx > 0 else "unknown", advance=True)
                return
        self._sync_mark_ui()

    def toggle_ru(self) -> None:
        self.show_ru = not self.show_ru
        self._render_rows()

    def random_verb(self) -> None:
        import random
        choices = [x["source_id"] for x in self.list.items if x["source_id"] != self.slug]
        if choices:
            self.select_verb(random.choice(choices))

    def on_speech(self, alts, self_score) -> None:
        sent = self._active_sent()
        verb = self._verb()
        res = self.check.evaluate(sent["en"], alts, self_score, verb["word"])
        if res is None:
            return
        score = res[0]
        self.deck.record(self.slug, self.active_si, score=score)
        if self.active_si < 0:
            self.status.configure(text=f"{self.slug}: {score}%", fg=GREEN if passed(score) else MUTED)
            self._after_tense()
            self.check.judge(score, lambda: self.select_row(0), lambda s=self.slug: (self.slug, self.active_si) == (s, -1))
            return
        key = self._score_key(self.active_si)
        self._scores[key] = max(self._scores.get(key, 0), score)
        self.ctx.progress.data.setdefault("verb_scores", {})[key] = self._scores[key]
        self.ctx.progress.save()
        if passed(score):
            quality.auto(self.ctx.progress, "verb:" + self.slug, "B", score,
                         si=self.active_si, kind="verb", n_sents=12)
        self.status.configure(text=_t("Пример {0}: {1}%").format(self.active_si + 1, score),
                              fg=GREEN if passed(score) else MUTED)
        self._after_tense()
        here = (self.slug, self.active_si)
        self.check.judge(score, self.next_item, lambda: (self.slug, self.active_si) == here)
        self._scroll_to_active()

    def _hint_text(self) -> str:
        s = self._active_sent()
        return f"{s.get('ru') or ''}  ·  {s.get('tense_ru') or ''}: {s.get('hint') or ''}"

    def next_item(self) -> None:
        if self.active_si < len(self._sents()) - 1:
            self.select_row(self._next_tense(self.active_si))
        else:
            self.select_verb(self.list.neighbour(self.slug))
        self._scroll_to_active()

    def on_key(self, e) -> None:
        """M — микрофон (как во всех режимах), ↑/↓ — строка времени. O — портал, Пробел не занят."""
        if self.portal_open():
            self.portal.on_key(e)
            return
        if self.reference is not None and self.reference.winfo_ismapped():
            self.reference.on_key(e)
            return
        k = (e.keysym or "").lower()
        if is_mic_key(e):
            self.check.toggle()
        elif is_hint_key(e):
            self.check.hint_down(self._hint_text())   # T — держать, как во всех проверках
        elif k == "down":
            self.select_row(min(self.active_si + 1, len(self._sents()) - 1))
            self._scroll_to_active()
        elif k == "up":
            self.select_row(max(self.active_si - 1, 0))
            self._scroll_to_active()
        elif k == "end":
            self.list.to_end()
        elif k == "home":
            self.list.to_start()
        elif is_portal_key(e):
            self.open_portal()

    def on_key_up(self, e) -> None:
        if self.portal_open():
            self.portal.on_key_up(e)
            return
        if self.reference is not None and self.reference.winfo_ismapped():
            self.reference.on_key_up(e)
        elif is_hint_key(e):
            self.check.hint_up()

    def _scroll_to_active(self) -> None:
        try:
            self.rows_sf.canvas.yview_moveto(
                max(0.0, min(1.0, self.rows_sf.inner.winfo_height() and
                              (self.rows_sf.inner.winfo_children()[self.active_si].winfo_y() /
                               max(1, self.rows_sf.inner.winfo_height())))))
        except (IndexError, tk.TclError, ZeroDivisionError):
            pass
