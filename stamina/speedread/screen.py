"""Вкладка «СКОРОЧТЕНИЕ»: обзор, гипердрайв, тренажёры, библиотека, журнал, настройки."""
from __future__ import annotations

from stamina.i18n import t as _t
from stamina import monitors

import threading
import time
import tkinter as tk
import traceback
from tkinter import filedialog, messagebox

from stamina import theme
from stamina.adapt import bind_wraplength
from stamina.hud import Readouts, RingGauge
from stamina.progress_mark import ProgressMark
from stamina.theme import (AMBER, BG, BG2, CYAN, GREEN, LINE_HI, MUTED, PANEL, RED,
                           TEXT, blend, px)

from stamina import library as libmod
from stamina.library import allows_edit, allows_print, book_badges, is_bilingual

from .book_reader import BookReaderPage
from . import drill_core, drills
from .exercises import CATALOG, SchulteEx, best_text
from .reader import ReaderPage
from .store import SpeedStore
from .ui import HudButton, HudPanel, L, ScrollFrame, Toggle, WpmChart, entry

_BADGE_COL = {"green": GREEN, "cyan": CYAN, "amber": AMBER, "red": RED, "muted": MUTED}

TABS = [("overview", _t("ОБЗОР")), ("reader", _t("ГИПЕРДРАЙВ")), ("book", _t("КНИГА")),
        ("exercises", _t("ТРЕНАЖЁРЫ")), ("library", _t("БИБЛИОТЕКА")), ("books", _t("ВСЕ КНИГИ")), ("journal", _t("ЖУРНАЛ")),
        ("settings", _t("НАСТРОЙКИ"))]

STATUS_RU = {"full": (_t("ОРИГИНАЛ"), GREEN), "recovered": (_t("ОРИГИНАЛ ВОССТАНОВЛЕН"), CYAN),
             "missing": (_t("НЕТ ОРИГИНАЛА"), AMBER)}


def _log(text: str) -> None:
    try:
        from stamina.storage import DATA_DIR
        with open(DATA_DIR / "speedread_error.log", "a", encoding="utf-8") as f:
            f.write(f"--- {time.strftime('%Y-%m-%d %H:%M:%S')}\n{text}\n")
    except Exception:  # noqa: BLE001
        pass


def pct(a: int, b: int) -> str:
    return f"{a / b * 100:.0f}%" if b else "0%"



def _on_app_monitor(dlg, master) -> None:
    """Диалог — по центру окна программы, на ЕГО мониторе (окно могли перетащить)."""
    try:
        dlg.update_idletasks()
        dlg.geometry(monitors.center_geometry(master, dlg.winfo_reqwidth(), dlg.winfo_reqheight()))
    except Exception:
        pass

class SpeedReadScreen(tk.Frame):
    def page_help_key(self) -> str:
        sub = self.current or "overview"
        return f"speedread.{sub}"

    def __init__(self, master, app) -> None:
        super().__init__(master, bg=BG)
        self.app = app
        self.sstore = SpeedStore(app=app)
        self.lib = libmod.Library()
        self.current = None
        self.migration_report: dict | None = None
        self.bar = tk.Frame(self, bg=BG)
        self.bar.pack(fill=tk.X, padx=px(14), pady=(px(8), px(6)))
        L(self.bar, _t("СКОРОЧТЕНИЕ"), fg=AMBER, size=11, bold=True, bg=BG).pack(side=tk.LEFT, padx=(0, px(10)))
        # справка в своей рамке: иначе alt-шапка считает её вкладкой («?» в списке ОБЗОР)
        hbox = tk.Frame(self.bar, bg=BG)
        hbox.pack(side=tk.RIGHT)
        HudButton(hbox, "?", lambda: self.app.open_help(), height=28, font_size=10,
                  width=32, color=AMBER).pack(side=tk.RIGHT)
        self.lbl_info = L(self.bar, "", fg=MUTED, size=8, bold=True, bg=BG, anchor="w")
        self.tab_btns: dict[str, HudButton] = {}
        for key, title in TABS:
            if key == "book":
                # вкладка «КНИГА» = та же книга, что в гипердрайве (не «чужой» tid в читалке)
                b = HudButton(self.bar, title, self.open_current_book, height=30, font_size=9)
            else:
                b = HudButton(self.bar, title, lambda k=key: self.show(k), height=30, font_size=9)
            b.pack(side=tk.LEFT, padx=px(2))
            self.tab_btns[key] = b
        self.lbl_info.pack(side=tk.RIGHT, padx=px(8))      # после вкладок: в тесном окне место — им
        self.body = tk.Frame(self, bg=BG)
        self.body.pack(fill=tk.BOTH, expand=True)
        self.body.grid_rowconfigure(0, weight=1)
        self.body.grid_columnconfigure(0, weight=1)
        self.pages = {
            "overview": OverviewPage(self.body, self),
            "reader": ReaderPage(self.body, self),
            "book": BookReaderPage(self.body, self),
            "exercises": ExercisesPage(self.body, self),
            "library": LibraryPage(self.body, self),
            "books": BooksPage(self.body, self),
            "journal": JournalPage(self.body, self),
            "settings": SettingsPage(self.body, self),
        }
        for p in self.pages.values():
            p.grid(row=0, column=0, sticky="nsew")
        self._start_migration()
        self.show("overview")

    def module_row(self, parent) -> dict:
        """«Мобильная читалка» и «На телефон» — справа в ряду; видны в любом скине и виде."""
        def reader() -> None:
            from stamina.languages.screen import open_mobile_module
            open_mobile_module(self.app, "reader")

        def to_phone() -> None:
            from stamina.mobile_module import phone
            phone.open_dialog(self.app, "reader")
        box = tk.Frame(parent, bg=parent["bg"])
        box.pack(side=tk.RIGHT, fill=tk.X, expand=True)
        out = {}
        for key, title, color, go in (("phone", _t("📲 НА ТЕЛЕФОН"), CYAN, to_phone),
                                      ("reader", _t("📖 МОБИЛЬНАЯ ЧИТАЛКА"), AMBER, reader)):
            out[key] = b = HudButton(box, title, go, height=26, font_size=8, color=color)
            b.pack(side=tk.RIGHT, padx=(px(6), 0))
        return out

    # -- миграция в фоне ---------------------------------------------------------------
    def _start_migration(self) -> None:
        if self.lib.index.get("migrated"):
            return
        self.lbl_info.configure(text=_t("БИБЛИОТЕКА: перенос текста…"), fg=AMBER)
        box: dict = {}

        def work():
            try:
                box["r"] = libmod.migrate(self.lib, self.app.store)
            except Exception:  # noqa: BLE001
                box["err"] = traceback.format_exc()
        th = threading.Thread(target=work, daemon=True)
        th.start()

        def poll():
            if th.is_alive():
                self.after(200, poll)
                return
            if "err" in box:
                _log(box["err"])
                self.lbl_info.configure(text=_t("БИБЛИОТЕКА: ошибка переноса (см. speedread_error.log)"), fg=RED)
                return
            self.migration_report = box.get("r")
            r = self.migration_report or {}
            msg = {"full": _t("текст перенесён с оригиналом"), "recovered": _t("оригинал найден и привязан"),
                   "missing": _t("текст перенесён, оригинал не найден")}.get(r.get("original", ""), _t("готово"))
            self.lbl_info.configure(text=_t("БИБЛИОТЕКА: {0}").format(msg), fg=GREEN)
            self.changed()
        self.after(200, poll)

    # Читалка и гипердрайв — рабочие страницы: занимают окно целиком, их кнопки не сворачиваются
    # в «ещё» (правило «глубинных окон» alt_ui; классика метод не вызывает).
    def alt_working(self):
        return (self.pages[self.current], 4000) if self.current in ("reader", "book", "library") else None

    # -- интерфейс для страниц -------------------------------------------------------------
    def show(self, name: str) -> None:
        if self.current == "reader" and name != "reader":
            rd: ReaderPage = self.pages["reader"]
            if rd.state == "run":
                rd.pause()
        if self.current == "book" and name != "book":
            bk = self.pages["book"]
            if getattr(bk, "_fullscreen", False):
                bk.exit_fullscreen()
            bk.save_pos()
        if name == "reader":
            rd = self.pages["reader"]
            if rd.tid is None:
                tid = self.lib.index.get("active_reading") or (self.lib.ids() or [None])[0]
                if tid is None:
                    self.app.set_status(_t("БИБЛИОТЕКА ПУСТА — добавьте текст"), AMBER)
                    name = "library"
                else:
                    rd.open(tid)
        if name == "book":
            bk: BookReaderPage = self.pages["book"]
            if bk.tid is None:
                # явный read_book() уже выставил tid; иначе — гипердрайв / active
                rd = self.pages["reader"]
                tid = rd.tid or self.lib.index.get("active_reading") or (self.lib.ids() or [None])[0]
                if tid is None:
                    self.app.set_status(_t("БИБЛИОТЕКА ПУСТА — добавьте текст"), AMBER)
                    name = "library"
                else:
                    word = rd.pos if rd.tid == tid else None
                    bk.open(tid, word=word)
        if name == "exercises":
            self.pages["exercises"].show_catalog()
        self.current = name
        page = self.pages[name]
        if hasattr(page, "refresh"):
            page.refresh()
        page.tkraise()
        for k, b in self.tab_btns.items():
            b.set_active(k == name)
        if name == "book":
            self.pages["book"].focus_set()
        else:
            self.app.focus_set()
        hook = getattr(self.app, "_alt_page_hook", None)   # только в alt-оболочке
        if hook is not None:
            hook()
        from stamina.nav_back import notify
        notify(self.app)

    def snapshot_place(self):
        from stamina import speedread_hook
        from stamina.nav_back import Place

        return Place(screen=speedread_hook.KEY, sub=self.current or "overview")

    def restore_place(self, place) -> None:
        if place.sub:
            self.show(place.sub)

    def handle_back(self) -> bool:
        page = self.pages.get(self.current)
        if getattr(page, "_fullscreen", False) and hasattr(page, "exit_fullscreen"):
            page.exit_fullscreen()
            return True
        if page is not None and getattr(page, "active", None) is not None and hasattr(page, "show_catalog"):
            page.show_catalog()
            return True
        if self.current in ("reader", "book"):
            self.show("library")
            return True
        return False

    def read(self, tid: str, word: int | None = None) -> None:
        """Открыть в гипердрайве (RSVP)."""
        self.pages["reader"].open(tid, word=word)
        self.show("reader")

    def read_book(self, tid: str, word: int | None = None) -> None:
        """Открыть конкретный текст в обычной читалке «КНИГА»."""
        self.pages["book"].open(tid, word=word)
        self.show("book")

    def open_current_book(self) -> None:
        """Читалка «КНИГА» для книги, над которой работа в гипердрайве (позиция та же)."""
        rd: ReaderPage = self.pages["reader"]
        if self.current == "reader" and rd.state == "run":
            rd.pause()
        tid = rd.tid or self.lib.index.get("active_reading") or (self.lib.ids() or [None])[0]
        if tid is None:
            self.app.set_status(_t("БИБЛИОТЕКА ПУСТА — добавьте текст"), AMBER)
            self.show("library")
            return
        word = None
        if rd.tid == tid:
            try:
                rd._save_pos()
            except Exception:
                pass
            word = int(getattr(rd, "pos", 0) or 0)
        self.read_book(tid, word=word)
        m = self.lib.meta(tid) or {}
        title = (m.get("title") or tid)[:48]
        self.app.set_status(_t("Книга из гипердрайва: {0}").format(title), GREEN)

    def set_focus_mode(self, on: bool) -> None:
        if on:
            self.bar.pack_forget()
        elif not self.bar.winfo_ismapped():
            self.bar.pack(fill=tk.X, padx=px(14), pady=(px(8), px(6)), before=self.body)

    def changed(self) -> None:
        for name in ("overview", "library", "journal"):
            if self.current == name:
                self.pages[name].refresh()

    def refresh(self) -> None:
        if self.current in self.pages and hasattr(self.pages[self.current], "refresh"):
            self.pages[self.current].refresh()

    def on_key(self, e) -> None:
        w = e.widget
        if isinstance(w, tk.Entry) and e.keysym != "Escape":
            return
        if isinstance(w, tk.Text) and str(w.cget("state")) == "normal" and e.keysym != "Escape":
            return
        page = self.pages.get(self.current)
        # Сначала страница, если ей есть что сказать; иначе — общая прокрутка.
        if page is not None and hasattr(page, "on_key"):
            page.on_key(e)
            return
        if page is not None:
            _scroll_keys(page, e)

    def on_leave(self) -> None:
        rd: ReaderPage = self.pages["reader"]
        if rd.state == "run":
            rd.pause()
        try:
            bk = self.pages["book"]
            if getattr(bk, "_fullscreen", False):
                bk.exit_fullscreen()
            bk.save_pos()
        except Exception:
            pass

    def close(self) -> None:
        try:
            self.pages["reader"].stop_session(save=True)
            bk = self.pages["book"]
            if getattr(bk, "_fullscreen", False):
                bk.exit_fullscreen()
            bk.save_pos()
            self.pages["exercises"].stop()
        finally:
            self.sstore.save()


# ======================================================================================
class OverviewPage(tk.Frame):
    def __init__(self, master, ctx: SpeedReadScreen) -> None:
        super().__init__(master, bg=BG)
        self.ctx = ctx
        sf = ScrollFrame(self)
        sf.pack(fill=tk.BOTH, expand=True, padx=px(14), pady=(0, px(10)))
        self.sf = sf                  # клавиши прокручивают обзор
        root = sf.inner
        mods = tk.Frame(root, bg=BG)          # первой строкой: ниже панелей в alt-виде её не видно
        mods.pack(fill=tk.X, pady=(0, px(6)))
        self.module_btns = ctx.module_row(mods)
        top = tk.Frame(root, bg=BG)
        top.pack(fill=tk.X)
        top.grid_columnconfigure(1, weight=1)
        launch = HudPanel(top, _t("СТАРТ ГИПЕРДРАЙВА"), accent=AMBER)
        launch.grid(row=0, column=0, sticky="nsew")
        launch.configure(width=px(360), height=px(250))
        launch.grid_propagate(False)
        launch.pack_propagate(False)
        b = launch.body
        self.lbl_title = L(b, "", fg=TEXT, size=13, bold=True, wraplength=px(320), justify="left", anchor="w")
        self.lbl_title.pack(anchor="w")
        self.lbl_status = L(b, "", fg=MUTED, size=8, bold=True)
        self.lbl_status.pack(anchor="w", pady=(px(2), px(6)))
        self.lbl_pos = L(b, "", fg=TEXT, size=9, mono=True, justify="left", anchor="w")
        self.lbl_pos.pack(anchor="w")
        row = tk.Frame(b, bg=PANEL)
        row.pack(side=tk.BOTTOM, fill=tk.X, pady=(px(6), 0))
        self.btn_go = HudButton(row, _t("▶ ГИПЕРДРАЙВ"), lambda: self.ctx.show("reader"), color=AMBER, height=40)
        self.btn_go.pack(side=tk.LEFT, fill=tk.X, expand=True)
        HudButton(row, _t("📖 КНИГА"), lambda: self.ctx.open_current_book(), color=GREEN, height=40,
                  width=100).pack(side=tk.LEFT, padx=(px(6), 0))
        HudButton(row, _t("БИБЛИОТЕКА"), lambda: self.ctx.show("library"), height=40, width=120).pack(
            side=tk.LEFT, padx=(px(6), 0))
        chart = HudPanel(top, _t("СКОРОСТЬ ПО СЕССИЯМ · СЛОВ/МИН (ЦИАН) · С ПОНИМАНИЕМ (ЗЕЛЁНЫЙ)"))
        chart.grid(row=0, column=1, sticky="nsew", padx=px(10))
        chart.configure(height=px(250))
        chart.pack_propagate(False)
        self.chart = WpmChart(chart.body, height=190)
        self.chart.pack(fill=tk.BOTH, expand=True)
        rg = HudPanel(top, _t("ПОНИМАНИЕ"))
        rg.grid(row=0, column=2, sticky="nsew")
        rg.configure(width=px(190), height=px(250))
        rg.pack_propagate(False)
        self.ring = RingGauge(rg.body, title=_t("ТЕСТЫ"))
        self.ring.pack(fill=tk.BOTH, expand=True)
        rp = HudPanel(top, _t("ТЕЛЕМЕТРИЯ"), accent=LINE_HI)
        rp.grid(row=0, column=3, sticky="nsew", padx=(px(10), 0))
        rp.configure(width=px(240), height=px(250))
        rp.pack_propagate(False)
        self.readouts = Readouts(rp.body, rows=4)
        self.readouts.pack(fill=tk.BOTH, expand=True)
        L(root, _t("ТРЕНАЖЁРЫ ОБЗОРА"), fg=AMBER, size=10, bold=True, bg=BG).pack(anchor="w", pady=(px(12), px(4)))
        self.cards = tk.Frame(root, bg=BG)
        self.cards.pack(fill=tk.X)

    def refresh(self) -> None:
        lib, st = self.ctx.lib, self.ctx.sstore
        tid = lib.index.get("active_reading") or (lib.ids() or [None])[0]
        m = lib.meta(tid) if tid else None
        if m:
            self.lbl_title.configure(text=m["title"] + (f"\n{m['author']}" if m.get("author") else ""))
            s, col = STATUS_RU.get(m["original"]["status"], ("", MUTED))
            self.lbl_status.configure(text=f"● {s} · {m['lang'].upper()}", fg=col)
            words = m["original"]["words"] or len(lib.prepared(tid).split())
            rw = m["positions"]["reading"].get("word", 0)
            tw = lib.typing_word(tid)
            last = st.data.get("last_wpm", {}).get(tid) or st.settings["wpm_start"]
            self.lbl_pos.configure(text=_t("ЧТЕНИЕ  слово {0:,} / {1:,} · {2}\nПЕЧАТЬ  ").format(rw, words, pct(rw, words)) + (_t("слово {0:,} · {1}").format(tw, pct(tw, words)) if tw else "—") +
                                        _t("\nСКОРОСТЬ СТАРТА  {0} сл/мин").format(last).replace(",", " "))
            self.btn_go.set_enabled(True)
        else:
            self.lbl_title.configure(text=_t("Библиотека пуста"))
            self.lbl_status.configure(text=_t("Добавьте текст в «Библиотеке» или «Своём тексте»"), fg=AMBER)
            self.lbl_pos.configure(text="")
            self.btn_go.set_enabled(False)
        self.chart.set(st.last_sessions(30), int(st.settings["wpm_target"]))
        comp = st.avg_comp()
        self.ring.set(comp * 100 if comp is not None else None, _t("средн. 20 сессий") if comp is not None else _t("нет тестов"))
        sess = st.data["sessions"]
        eff = [s["eff_wpm"] for s in sess if s.get("eff_wpm")]
        self.readouts.set([
            (_t("РЕКОРД, СЛ/МИН"), f"{st.best_wpm() or '—'}", CYAN),
            (_t("ЭФФЕКТ., СЛ/МИН"), f"{eff[-1]}" if eff else "—", GREEN),
            (_t("СЕРИЯ, ДНЕЙ"), f"{st.streak()}", AMBER),
            (_t("XP В ЗВАНИЕ"), f"{st.data['xp'].get('total', 0)}", AMBER),
        ])
        for w in self.cards.winfo_children():
            w.destroy()
        day = drill_core.today(st.exercise_last())
        for i, (code, title, desc, _ready) in enumerate(CATALOG[1:]):
            card = ExerciseCard(self.cards, code, title, desc, best_text(code, st.exercise_best(code)),
                                lambda c=code: self.ctx.pages["exercises"].launch(c), today=code in day)
            card.grid(row=i // 4, column=i % 4, sticky="nsew", padx=px(3), pady=px(3))
        for c in range(4):
            # равные столбцы: иначе ширина зависела от переноса текста, а перенос от ширины,
            # и при некоторых размерах окна раздел зависал
            self.cards.grid_columnconfigure(c, weight=1, uniform="ex")


def _scroll_keys(page, e) -> bool:
    """Прокрутка страниц скорочтения: PgUp/PgDn, Home/End, ↑ ↓."""
    ks = getattr(e, "keysym", "")
    sf = getattr(page, "sf", None)
    if sf is None:
        return False
    canvas = getattr(sf, "canvas", None)
    if canvas is None:
        return False
    try:
        if ks == "Next":
            canvas.yview_scroll(1, "pages")
        elif ks == "Prior":
            canvas.yview_scroll(-1, "pages")
        elif ks == "Down":
            canvas.yview_scroll(2, "units")
        elif ks == "Up":
            canvas.yview_scroll(-2, "units")
        elif ks == "Home":
            canvas.yview_moveto(0.0)
        elif ks == "End":
            canvas.yview_moveto(1.0)
        else:
            return False
    except Exception:  # noqa: BLE001 — лента может быть без прокрутки
        return False
    return True


class ExerciseCard(tk.Frame):
    def __init__(self, master, code, title, desc, best, command, today: bool = False) -> None:
        super().__init__(master, bg=blend(AMBER if today else CYAN, BG, 0.2 if today else 0.5), padx=1, pady=1, cursor="hand2")
        inner = tk.Frame(self, bg=PANEL, padx=px(10), pady=px(8))
        inner.pack(fill=tk.BOTH, expand=True)
        minutes = next((d[3] for d in drill_core.DRILLS if d[0] == code), 2)
        note = _t("{0} мин").format(minutes) + (" · " + _t("СЕГОДНЯ") if today else "")
        a = L(inner, note, fg=AMBER if today else MUTED, size=8, bold=True)
        a.pack(anchor="w")
        b = L(inner, _t(title), fg=TEXT, size=13, bold=True)
        b.pack(anchor="w")
        c = L(inner, _t(desc), fg=MUTED, size=9, wraplength=px(260), justify="left")
        c.pack(anchor="w")
        bind_wraplength(c, inner, margin=22)       # карточка бывает уже 260: текст резался с обеих сторон
        d = L(inner, _t("ЛУЧШЕЕ: ") + best, fg=GREEN, size=8, bold=True)
        d.pack(anchor="w", pady=(px(4), 0))
        for w in (self, inner, a, b, c, d):
            w.bind("<Button-1>", lambda _e: command())


# ======================================================================================
class ExercisesPage(tk.Frame):
    def __init__(self, master, ctx: SpeedReadScreen) -> None:
        super().__init__(master, bg=BG)
        self.ctx = ctx
        self.grid_rowconfigure(0, weight=1)
        self.grid_columnconfigure(0, weight=1)
        self.sf = ScrollFrame(self)              # каталог длиннее окна ноутбука
        self.sf.grid(row=0, column=0, sticky="nsew")
        self.catalog = self.sf.inner
        self.active = None

    def refresh(self) -> None:
        if self.active is not None:
            return
        self.sf.clear()
        st = self.ctx.sstore
        day = drill_core.today(st.exercise_last())
        L(self.catalog, _t("Тренировка дня — карточки с пометкой «СЕГОДНЯ»: чтение, узнавание слов и поиск, около 7 минут. Раз в неделю делайте контрольный замер."),
          fg=TEXT, size=10, bg=BG, wraplength=px(1000), justify="left").pack(anchor="w", padx=px(14))
        for group, title, about in drill_core.GROUPS:
            L(self.catalog, _t(title), fg=AMBER, size=11, bold=True, bg=BG).pack(anchor="w", padx=px(14), pady=(px(10), 0))
            L(self.catalog, _t(about), fg=MUTED, size=9, bg=BG).pack(anchor="w", padx=px(14))
            grid = tk.Frame(self.catalog, bg=BG)
            grid.pack(fill=tk.X, padx=px(10), pady=(px(2), 0))
            rows = [d for d in drill_core.DRILLS if d[1] == group]
            for i, d in enumerate(rows):
                ExerciseCard(grid, d[0], d[4], d[5], best_text(d[0], st.exercise_best(d[0])),
                             lambda c=d[0]: self.launch(c), today=d[0] in day).grid(
                    row=0, column=i, sticky="nsew", padx=px(4), pady=px(3))
            for c in range(max(3, len(rows))):
                grid.grid_columnconfigure(c, weight=1, uniform="ex")

    def launch(self, code: str) -> None:
        self.stop()
        if code not in drill_core.KIND:
            return
        if self.ctx.current != "exercises":
            self.ctx.current = None
            self.ctx.show("exercises")
        if drill_core.KIND[code] == "grid":
            self.active = SchulteEx(self, self.ctx, self.show_catalog, gorbov=code == "E-GRB")
        else:
            self.active = drills.make_view(self, self.ctx, self.show_catalog, code)
        self.active.grid(row=0, column=0, sticky="nsew")
        self.active.tkraise()

    def stop(self) -> None:
        if self.active is not None:
            self.active.stop()
            self.active.destroy()
            self.active = None

    def show_catalog(self) -> None:
        self.stop()
        self.refresh()
        self.sf.tkraise()
        self.ctx.changed()

    def on_key(self, e) -> None:
        if self.active is not None:
            self.active.on_key(e)
        else:
            _scroll_keys(self, e)


# ======================================================================================
class LibraryPage(tk.Frame):
    @property
    def alt_fit(self) -> int:
        """По высоте окна: отсюда загружают книги, кнопки всегда на экране. В узком окне список и
        паспорт стоят друг под другом — тогда прокрутка, иначе списку книг не остаётся места."""
        stacked = int(self.detail.grid_info().get("row", 0) or 0) > 0
        return 820 if stacked else 300

    _alt_nocompact = True

    def __init__(self, master, ctx: SpeedReadScreen) -> None:
        super().__init__(master, bg=BG)
        self.ctx = ctx
        self.sel: str | None = None
        # список текстов шире и растёт вместе с окном (раньше - узкие 380 px)
        self.grid_columnconfigure(0, weight=1, minsize=px(440))
        self.grid_columnconfigure(1, weight=2)
        self.grid_rowconfigure(0, weight=1)
        left = HudPanel(self, _t("ТЕКСТЫ НА БОРТУ"))
        left.grid(row=0, column=0, sticky="nsew", padx=(px(14), px(6)), pady=(0, px(10)))
        left.configure(width=px(440))
        left.grid_propagate(False)
        left.pack_propagate(False)
        acts = tk.Frame(left.body, bg=PANEL)
        acts.pack(fill=tk.X, side=tk.BOTTOM, pady=(px(6), 0))
        bi_row = tk.Frame(left.body, bg=PANEL)
        bi_row.pack(fill=tk.X, side=tk.BOTTOM, pady=(px(4), 0))
        net = tk.Frame(left.body, bg=PANEL)
        net.pack(fill=tk.X, side=tk.BOTTOM, pady=(px(4), 0))
        HudButton(net, _t("★ СВОБОДНЫЕ КНИГИ"), self.open_free_catalog, color=AMBER, height=30,
                  font_size=8).pack(side=tk.LEFT, fill=tk.X, expand=True)
        HudButton(net, _t("🔍 ПОИСК"), self.open_book_search, color=CYAN, height=30, font_size=8).pack(
            side=tk.LEFT, fill=tk.X, expand=True, padx=(px(4), 0))
        HudButton(bi_row, _t("＋ 2 ЯЗЫКА"), self.bilingual_dialog, color=GREEN, height=30,
                  font_size=8).pack(side=tk.LEFT, fill=tk.X, expand=True)
        HudButton(acts, _t("＋ ОТКРЫТЬ .TXT"), self.open_file, height=32, font_size=8).pack(side=tk.LEFT, fill=tk.X, expand=True)
        HudButton(acts, _t("＋ ОТКРЫТЬ PDF"), self.open_pdf, height=32, font_size=8).pack(
            side=tk.LEFT, fill=tk.X, expand=True, padx=(px(4), 0))
        HudButton(acts, _t("＋ ВСТАВИТЬ"), self.paste_dialog, height=32, font_size=8).pack(
            side=tk.LEFT, fill=tk.X, expand=True, padx=(px(4), 0))
        mob = tk.Frame(left.body, bg=PANEL)
        mob.pack(fill=tk.X, side=tk.BOTTOM, pady=(px(4), 0))
        self.module_btns = ctx.module_row(mob)
        legend = L(left.body,
                   _t("Значки: 2ЯЗ — готовый перевод · ⌀ред. — без правки · ⌀печ. — не в набор · PD/MT — источник"),
                   fg=MUTED, size=8, bg=PANEL, wraplength=px(400), justify="left", anchor="w")
        legend.pack(fill=tk.X, pady=(px(4), px(2)))
        self.list = ScrollFrame(left.body, bg=PANEL)
        self.list.pack(fill=tk.BOTH, expand=True)
        self.detail = HudPanel(self, _t("ПАСПОРТ ТЕКСТА"), accent=AMBER)
        self.detail.grid(row=0, column=1, sticky="nsew", padx=(px(6), px(14)), pady=(0, px(10)))

    def refresh(self) -> None:
        self.list.clear()
        lib = self.ctx.lib
        metas = lib.all()
        if self.sel not in [m["id"] for m in metas]:
            self.sel = lib.index.get("active_reading") or (metas[0]["id"] if metas else None)
        for m in metas:
            on = m["id"] == self.sel
            row = tk.Frame(self.list.inner, bg=blend(CYAN, BG, 0.8) if on else PANEL, cursor="hand2")
            row.pack(fill=tk.X, pady=1)
            s, col = STATUS_RU.get(m["original"]["status"], ("", MUTED))
            title_fr = tk.Frame(row, bg=row["bg"])
            title_fr.pack(fill=tk.X, padx=px(8), pady=(px(4), 0))
            t = L(title_fr, m["title"], fg=TEXT, size=11, bold=True, bg=row["bg"], anchor="w")
            t.pack(side=tk.LEFT, fill=tk.X, expand=True)
            badge_fr = tk.Frame(title_fr, bg=row["bg"])
            badge_fr.pack(side=tk.RIGHT)
            clickable = [row, title_fr, t, badge_fr]
            for code, ck in book_badges(m):
                bc = _BADGE_COL.get(ck, MUTED)
                bl = L(badge_fr, f" {code} ", fg=bc, size=7, bold=True, bg=blend(bc, BG, 0.82))
                bl.pack(side=tk.LEFT, padx=px(1))
                clickable.append(bl)
            sub = _t("{0} · {1} · {2} сл.").format(m.get('author') or '—', m['lang'].upper(), m['original']['words'] or '?')
            a = L(row, sub, fg=MUTED, size=9, bg=row["bg"], anchor="w")
            a.pack(fill=tk.X, padx=px(8))
            c = L(row, "● " + s, fg=col, size=7, bold=True, bg=row["bg"], anchor="w")
            c.pack(fill=tk.X, padx=px(8), pady=(0, px(4)))
            clickable.extend([a, c])
            words = m["original"]["words"] or 0
            read = m["positions"]["reading"].get("word", 0)
            typed = m["positions"]["typing"].get("char", 0)
            chars = m["prepared"]["chars"] or 0
            if words or chars:              # что дальше ушло - чтение или печать
                far = max((read, words), (typed, chars), key=lambda x: x[0] / x[1] if x[1] else 0)
                mark = ProgressMark(row, short=True)
                mark.set(*far)
                mark.pack(fill=tk.X, padx=px(8), pady=(0, px(4)))
                clickable.append(mark)
            for w in clickable:
                w.bind("<Button-1>", lambda _e, i=m["id"]: self.select(i))
        if not metas:
            L(self.list.inner, _t("Пусто. Добавьте текст: «Открыть .txt» или «Вставить».\nТексты из «Своего текста» попадают сюда сами."), fg=MUTED, size=9,
              justify="left").pack(anchor="w", padx=px(8), pady=px(8))
        self._detail()

    def select(self, tid: str) -> None:
        self.sel = tid
        self.refresh()

    def select_and_show(self, tid: str) -> None:
        self.sel = tid
        self.ctx.show("library")

    def _detail(self) -> None:
        b = self.detail.body
        for w in b.winfo_children():
            w.destroy()
        lib = self.ctx.lib
        m = lib.meta(self.sel) if self.sel else None
        if not m:
            L(b, _t("Выберите текст слева."), fg=MUTED, size=10).pack(anchor="w")
            return
        tid = m["id"]
        from stamina.english.ui import Flow, ScrollFrame
        host, about = b, ScrollFrame(b, bg=PANEL)     # описание прокручивается, кнопки под ним — нет
        about.autohide = True
        about.canvas.configure(height=1)
        b = about.inner

        def wrap(e) -> None:                          # длинное название и пояснения — по ширине паспорта
            for w in about.inner.winfo_children():
                if isinstance(w, tk.Label) and e.width > px(80):
                    w.configure(wraplength=e.width - px(8), justify="left")
        about.inner.bind("<Configure>", wrap, add="+")
        L(b, m["title"], fg=TEXT, size=16, bold=True, anchor="w").pack(fill=tk.X)
        L(b, m.get("author") or _t("автор не указан"), fg=MUTED, size=10, anchor="w").pack(fill=tk.X)
        chips = tk.Frame(b, bg=PANEL)
        chips.pack(anchor="w", pady=px(8))
        s, col = STATUS_RU.get(m["original"]["status"], ("", MUTED))
        chip_items = [(s, col), (m["lang"].upper(), CYAN)]
        for code, ck in book_badges(m):
            chip_items.append((code, _BADGE_COL.get(ck, MUTED)))
        if allows_print(m):
            chip_items.append(
                (_t("ПЕЧАТЬ: ") + (_t("без заглавных") if m["prepared"]["opts"].get("lower") else _t("с заглавными")),
                 MUTED))
        else:
            chip_items.append((_t("ПЕЧАТЬ ЗАКРЫТА"), AMBER))
        for text, c in chip_items:
            if not text:
                continue
            L(chips, f" {text} ", fg=c, size=8, bold=True, bg=blend(c, BG, 0.82)).pack(
                side=tk.LEFT, padx=(0, px(6)))
        if is_bilingual(m):
            bi = m.get("bilingual") or {}
            la = (bi.get("lang_a") or "?").upper()
            lb = (bi.get("lang_b") or "?").upper()
            L(b, _t("Готовый перевод ({0}→{1}, {2}). Без правки текста, без печати, без UPLINK «2 ЯЗЫКА». "
                    "Гипердрайв — выбор языка потока, без перевода под словом.").format(
                        la, lb,
                        {"pd": "PD", "mt": "MT", "mixed": "PD+MT"}.get(bi.get("source"), "?")),
              fg=GREEN, size=9, wraplength=px(560), justify="left", anchor="w").pack(
                fill=tk.X, pady=(0, px(6)))
            if la == lb:
                L(b, _t("⚠ Оба потока помечены одним языком — похоже, скачались два текста на одном языке "
                        "(не перевод). Удалите книгу и скачайте снова с языком перевода DE/FR/…"),
                  fg=AMBER, size=9, wraplength=px(560), justify="left", anchor="w").pack(
                    fill=tk.X, pady=(0, px(6)))
        words = m["original"]["words"] or len(lib.prepared(tid).split())
        rw = m["positions"]["reading"].get("word", 0)
        tw = lib.typing_word(tid) if allows_print(m) else 0
        tp = lib.typing_position(tid) if allows_print(m) else 0
        if is_bilingual(m):
            tr_words = (m.get("bilingual") or {}).get("translation_words") or len(lib.translation(tid).split())
            info = (_t("ОРИГИНАЛ   {0:,} зн. · {1:,} слов\nПЕРЕВОД    {2:,} слов\nЧТЕНИЕ     слово {3:,} ({4})").format(
                m["original"]["chars"], words, tr_words, rw, pct(rw, words))).replace(",", " ")
        else:
            info = (_t("ВЕРСИЯ ДЛЯ ЧТЕНИЯ   {0:,} зн. · {1:,} слов\nВЕРСИЯ ДЛЯ ПЕЧАТИ   {2:,} зн.\nЧТЕНИЕ              слово {3:,} ({4})\nПЕЧАТЬ              знак {5:,} ({6})").format(m['original']['chars'], words, m['prepared']['chars'], rw, pct(rw, words), tp, pct(tp, m['prepared']['chars']))
                    + (_t(" ≈ слово {0:,}").format(tw) if tw else "")).replace(",", " ")
        # Кнопки занимают место раньше описания и переносятся на новую строку: при крупных
        # шрифтах скина нижний ряд («Переименовать», «Удалить») сплющивался и уходил за край.
        acts = Flow(host, gap=6)
        acts.pack(side=tk.BOTTOM, fill=tk.X, pady=(px(6), 0))
        acts.add(HudButton(acts, _t("▶ ГИПЕРДРАЙВ"), lambda: self.ctx.read(tid), color=AMBER, height=40))
        acts.add(HudButton(acts, _t("📖 КНИГА"), lambda: self.ctx.read_book(tid), color=GREEN, height=40))
        if tw and allows_print(m):
            acts.add(HudButton(acts, _t("ГИПЕРДРАЙВ С МЕСТА ПЕЧАТИ"), lambda: self.ctx.read(tid, tw), height=40))
        if allows_print(m):
            acts.add(HudButton(acts, _t("⌨ ПЕЧАТАТЬ"), lambda: self.type_text(tid), color=CYAN, height=40))
        if m["original"]["status"] == "missing" and allows_edit(m):
            acts.add(HudButton(acts, _t("ПРИВЯЗАТЬ ОРИГИНАЛ"), lambda: self.attach(tid), color=AMBER, height=40))
        if m["original"]["status"] != "missing" and allows_edit(m):
            acts.add(HudButton(acts, _t("✦ УБРАТЬ ЛИШНЕЕ"), lambda: self.trim(tid), color=AMBER, height=40))
        acts.add(HudButton(acts, _t("ПЕРЕИМЕНОВАТЬ"), lambda: self.rename(tid), height=40))
        acts.add(HudButton(acts, _t("✕ УДАЛИТЬ"), lambda: self.delete(tid), color=RED, height=40))
        about.pack(fill=tk.BOTH, expand=True)
        L(b, info, fg=TEXT, size=10, mono=True, justify="left", anchor="w").pack(fill=tk.X)
        if m["original"].get("note"):
            L(b, m["original"]["note"], fg=MUTED, size=8, anchor="w", wraplength=px(560),
              justify="left").pack(fill=tk.X, pady=(px(4), 0))
        if m["original"]["status"] == "missing" and allows_edit(m):
            L(b, _t("Оригинал не найден: гипердрайв покажет подготовленный текст (без заглавных и знаков). Привяжите файл с оригиналом — позиции сохранятся."), fg=AMBER, size=9,
              wraplength=px(560), justify="left", anchor="w").pack(fill=tk.X, pady=(px(6), 0))
        offer = m.get("full_source_offer")
        if offer and not offer.get("asked") and allows_edit(m):
            box = tk.Frame(b, bg=blend(GREEN, BG, 0.85), padx=px(10), pady=px(8))
            box.pack(fill=tk.X, pady=(px(10), 0))
            L(box, _t("Найден полный файл книги. Печатаете вы фрагмент — а читать можно всю книгу целиком (отдельной записью; печать не изменится)."), fg=TEXT, size=9, bg=box["bg"],
              wraplength=px(540), justify="left").pack(anchor="w")
            r = tk.Frame(box, bg=box["bg"])
            r.pack(anchor="w", pady=(px(6), 0))
            HudButton(r, _t("ДОБАВИТЬ ВСЮ КНИГУ"), lambda: self.add_full(tid), color=GREEN, height=30,
                      font_size=8).pack(side=tk.LEFT)
            HudButton(r, _t("НЕ НАДО"), lambda: self.dismiss_offer(tid), height=30, font_size=8).pack(
                side=tk.LEFT, padx=px(6))

    # -- действия -----------------------------------------------------------------------
    def _opts(self) -> dict:
        return dict(self.ctx.app.store.settings.get("cargo_opts") or {})

    def open_free_catalog(self) -> None:
        """Свободные книги Gutenberg — модальный каталог с загрузкой ленты."""
        from stamina.book_shelf import BookSearchDialog

        def added(tid: str) -> None:
            self.sel = tid
            self.refresh()

        try:
            BookSearchDialog(self, self.ctx.lib, opts=self._opts(), on_added=added)
        except Exception as exc:  # noqa: BLE001
            from tkinter import messagebox
            messagebox.showerror(_t("Библиотека"), _t("Не удалось открыть каталог:\n{0}").format(exc),
                                 parent=self)

    def open_book_search(self) -> None:
        self.open_free_catalog()

    def open_file(self) -> None:
        path = filedialog.askopenfilename(parent=self, title=_t("Текст для библиотеки"),
                                          filetypes=[(_t("Текст или PDF"), "*.txt *.pdf"), (_t("Текст"), "*.txt"),
                                                     ("PDF", "*.pdf"), (_t("Все файлы"), "*.*")])
        if not path:
            return
        if path.lower().endswith(".pdf"):
            self.open_pdf(path)
            return
        try:
            text, _enc = libmod.read_text_file(path)
        except (OSError, UnicodeDecodeError) as exc:
            messagebox.showerror(_t("Библиотека"), _t("Не удалось прочитать файл:\n{0}").format(exc), parent=self)
            return
        from pathlib import Path
        title, author = libmod.guess_title(text, Path(path).stem)
        m = self.ctx.lib.add(text, title=title, author=author, opts=self._opts(),
                             source={"kind": "file", "path": path, "filename": Path(path).name})
        self.sel = m["id"]
        self.refresh()

    def open_pdf(self, path: str | None = None) -> None:
        """PDF → предпросмотр очищенного текста → обычная книга библиотеки (оригинал + подготовленный)."""
        from pathlib import Path
        from stamina.pdf_dialog import import_pdf
        res = import_pdf(self, path)
        if not res:
            return
        text, path, (first, last) = res
        title, author = libmod.guess_title(text, Path(path).stem)
        m = self.ctx.lib.add(text, title=title, author=author, opts=self._opts(),
                             source={"kind": "pdf", "path": path, "filename": Path(path).name,
                                     "pages": [first, last]})
        self.sel = m["id"]
        self.refresh()

    def paste_dialog(self) -> None:
        dlg = tk.Toplevel(self, bg=BG)
        dlg.title(_t("Вставить текст"))
        dlg.transient(self.winfo_toplevel())
        dlg.after(1, lambda d=dlg: _on_app_monitor(d, self))
        L(dlg, _t("Название:"), fg=MUTED, size=9, bg=BG).pack(anchor="w", padx=px(10), pady=(px(10), 0))
        e = entry(dlg, width=50)
        e.pack(fill=tk.X, padx=px(10))
        t = tk.Text(dlg, width=80, height=18, bg=BG2, fg=TEXT, insertbackground=CYAN, relief="flat",
                    font=theme.font(10), wrap="word")
        t.pack(fill=tk.BOTH, expand=True, padx=px(10), pady=px(8))
        try:
            t.insert("1.0", self.clipboard_get())
        except tk.TclError:
            pass

        def ok():
            text = t.get("1.0", tk.END).strip()
            if text:
                m = self.ctx.lib.add(text, title=e.get().strip(), opts=self._opts(), source={"kind": "paste"})
                self.sel = m["id"]
            dlg.destroy()
            self.refresh()
        HudButton(dlg, _t("СОХРАНИТЬ В БИБЛИОТЕКУ"), ok, color=GREEN, height=36).pack(pady=(0, px(10)))
        e.focus_set()

    def bilingual_dialog(self) -> None:
        """Каталог свободных книг 2ЯЗ (как «Свободные книги») или ручной импорт."""
        from stamina.book_shelf import BookSearchDialog

        def added(tid: str) -> None:
            self.sel = tid
            self.refresh()
            m = self.ctx.lib.meta(tid) or {}
            self.ctx.app.set_status(
                _t("2ЯЗ: «{0}» — чтение и гипердрайв, печать закрыта").format(
                    m.get("title") or tid),
                GREEN)

        def manual() -> None:
            from stamina.bilingual_dialog import import_bilingual
            m = import_bilingual(self, self.ctx.lib)
            if not m:
                return
            added(m["id"])

        BookSearchDialog(self, self.ctx.lib, opts=self._opts(), on_added=added,
                         bilingual=True, on_manual=manual)

    def attach(self, tid: str) -> None:
        path = filedialog.askopenfilename(parent=self, title=_t("Файл с оригиналом"),
                                          filetypes=[(_t("Текст"), "*.txt"), (_t("Все файлы"), "*.*")])
        if not path:
            return
        try:
            text, _enc = libmod.read_text_file(path)
        except (OSError, UnicodeDecodeError) as exc:
            messagebox.showerror(_t("Библиотека"), str(exc), parent=self)
            return
        st = self.ctx.lib.attach_original(tid, text, {"path": path})
        if st:
            self.ctx.app.set_status(_t("ОРИГИНАЛ ПРИВЯЗАН — позиции чтения и печати сохранены"), GREEN)
        else:
            messagebox.showwarning(_t("Библиотека"), _t("Этот файл не совпадает с текстом для печати."), parent=self)
        self.refresh()

    def trim(self, tid: str) -> None:
        """Бортовой ИИ ищет предисловия, оглавление и прочее не от автора; что убрать, решает пилот."""
        from stamina import book_trim_dialog as dlg
        lib, app = self.ctx.lib, self.ctx.app
        m = lib.meta(tid)
        if not m:
            return
        if getattr(self, "_trimming", None):         # второе нажатие — не ждать ИИ
            self._trimming.skip()
            return
        app.set_status(_t("Орион просматривает книгу… Нажмите кнопку ещё раз, чтобы не ждать ИИ."), CYAN)

        def apply(ranges) -> None:
            new = lib.add_trimmed(tid, ranges)
            if new is None:
                return
            self.sel = new["id"]
            self.ctx.changed()
            self.refresh()
            app.set_status(_t("Готово: «{0}». Полная книга осталась на полке.").format(new["title"]), GREEN)

        def done(plan) -> None:
            self._trimming = None
            if not self.winfo_exists():
                return
            if not plan["items"]:
                app.set_status(_t("Лишнего не найдено — в книге только текст автора"), GREEN)
                return
            app.set_status("")
            self._trim_window = dlg.TrimWindow(app, plan, apply)

        self._trimming = dlg.Search(app, lib.original(tid), m["title"], done)

    def add_full(self, tid: str) -> None:
        lib = self.ctx.lib
        m = lib.meta(tid)
        path = m["full_source_offer"]["path"]
        try:
            text, _enc = libmod.read_text_file(path)
        except (OSError, UnicodeDecodeError) as exc:
            messagebox.showerror(_t("Библиотека"), _t("Файл недоступен:\n{0}").format(exc), parent=self)
            return
        nm = lib.add(text, title=m["title"] + _t(" (вся книга)"), author=m.get("author", ""),
                     opts=m["prepared"]["opts"], source={"kind": "file", "path": path})
        lib.set_position(nm["id"], "reading", m["positions"]["reading"].get("word", 0))
        self.dismiss_offer(tid)
        self.sel = nm["id"]
        self.refresh()

    def dismiss_offer(self, tid: str) -> None:
        lib = self.ctx.lib
        m = lib.meta(tid)
        if m and m.get("full_source_offer"):
            m["full_source_offer"]["asked"] = True
            lib.save_meta(m)
        self.refresh()

    def rename(self, tid: str) -> None:
        m = self.ctx.lib.meta(tid)
        dlg = tk.Toplevel(self, bg=BG)
        dlg.title(_t("Переименовать"))
        dlg.transient(self.winfo_toplevel())
        dlg.after(1, lambda d=dlg: _on_app_monitor(d, self))
        L(dlg, _t("Название:"), fg=MUTED, size=9, bg=BG).pack(anchor="w", padx=px(10), pady=(px(10), 0))
        e1 = entry(dlg, width=44)
        e1.insert(0, m["title"])
        e1.pack(padx=px(10))
        L(dlg, _t("Автор:"), fg=MUTED, size=9, bg=BG).pack(anchor="w", padx=px(10), pady=(px(6), 0))
        e2 = entry(dlg, width=44)
        e2.insert(0, m.get("author", ""))
        e2.pack(padx=px(10))

        def ok():
            self.ctx.lib.rename(tid, e1.get(), e2.get())
            dlg.destroy()
            self.refresh()
        HudButton(dlg, _t("СОХРАНИТЬ"), ok, color=GREEN, height=34).pack(pady=px(10))

    def delete(self, tid: str) -> None:
        m = self.ctx.lib.meta(tid)
        if not messagebox.askyesno(_t("Удалить текст"),
                                   _t("Убрать «{0}» из библиотеки?\nФайлы будут перенесены в backups\\deleted-texts (не стираются).").format(m['title']),
                                   parent=self):
            return
        rd = self.ctx.pages["reader"]
        if rd.tid == tid:
            rd.stop_session(save=False)
            rd.tid = None
        self.ctx.lib.delete(tid)
        self.sel = None
        self.refresh()

    def type_text(self, tid: str) -> None:
        """Отправить текст в «Свой текст» с сохранённой позицией печати."""
        m = self.ctx.lib.meta(tid)
        if not allows_print(m):
            messagebox.showinfo(
                _t("Печать"),
                _t("Эта книга с готовым переводом — в набор не отдаётся.\nОткройте её в «Книга» или гипердрайве."),
                parent=self)
            return
        from stamina.book_shelf import start_typing_from_library
        start_typing_from_library(self.ctx.app, self.ctx.lib, tid, parent=self)


# ======================================================================================
class JournalPage(tk.Frame):
    def __init__(self, master, ctx: SpeedReadScreen) -> None:
        super().__init__(master, bg=BG)
        self.ctx = ctx
        p = HudPanel(self, _t("ЖУРНАЛ ПОЛЁТОВ · ЧТЕНИЕ И ТРЕНАЖЁРЫ"))
        p.pack(fill=tk.BOTH, expand=True, padx=px(14), pady=(0, px(10)))
        self.chart = WpmChart(p.body, height=150)
        self.chart.pack(fill=tk.X)
        self.list = ScrollFrame(p.body, bg=PANEL)
        self.list.pack(fill=tk.BOTH, expand=True, pady=(px(8), 0))

    def refresh(self) -> None:
        st = self.ctx.sstore
        self.chart.set(st.last_sessions(60), int(st.settings["wpm_target"]))
        self.list.clear()
        rows = []
        for s in st.data["sessions"]:
            comp = f"{s['comp'] * 100:.0f}%" if s.get("comp") is not None else "—"
            rows.append((s["ts"], _t("ЧТЕНИЕ   {0:<34} {1:>6} сл  {2:>4} сл/мин  max {3:>4}  понимание {4:>4}  {5:<3} +{6} XP").format(s.get('title', '')[:34], s['words'], s['avg_wpm'], s.get('max_wpm', 0), comp, '★' * s.get('stars', 0), s.get('xp', 0)), CYAN))
        names = {c: t for c, t, _d, _r in CATALOG}
        for code, ex in st.data["exercises"].items():
            for variant, rec in ex.items():
                for r in rec["runs"]:
                    rows.append((r["ts"], _t("ТРЕНАЖЁР {0:<20} {1:<10} результат {2}  {3}").format(_t(names.get(code, code))[:20], "" if variant == drills.VARIANT else variant, r['result'], '★' * r.get('stars', 0)), AMBER))
        rows.sort(key=lambda x: -x[0])
        for ts, text, col in rows[:300]:
            r = tk.Frame(self.list.inner, bg=PANEL)
            r.pack(fill=tk.X)
            L(r, time.strftime("%d.%m %H:%M", time.localtime(ts)), fg=MUTED, size=9, mono=True).pack(side=tk.LEFT)
            L(r, "  " + text, fg=col if col == AMBER else TEXT, size=9, mono=True, anchor="w").pack(side=tk.LEFT)
        if not rows:
            L(self.list.inner, _t("Пока пусто — первый полёт впереди."), fg=MUTED, size=10).pack(anchor="w")


# ======================================================================================
class SettingsPage(tk.Frame):
    def __init__(self, master, ctx: SpeedReadScreen) -> None:
        super().__init__(master, bg=BG)
        self.ctx = ctx
        sf = ScrollFrame(self)
        sf.pack(fill=tk.BOTH, expand=True, padx=px(14), pady=(0, px(10)))
        self.sf = sf                  # клавиши прокручивают настройки
        self.root = sf.inner
        self.built = False

    def refresh(self) -> None:
        for w in self.root.winfo_children():
            w.destroy()
        st = self.ctx.sstore.settings
        cols = tk.Frame(self.root, bg=BG)
        cols.pack(fill=tk.X)
        cols.grid_columnconfigure(0, weight=1)
        cols.grid_columnconfigure(1, weight=1)
        a = HudPanel(cols, _t("СКОРОСТЬ И РАЗГОН"))
        a.grid(row=0, column=0, sticky="nsew", padx=(0, px(6)))
        b = HudPanel(cols, _t("ПОКАЗ И ПРОВЕРКА"), accent=AMBER)
        b.grid(row=0, column=1, sticky="nsew", padx=(px(6), 0))

        def stepper(parent, label, key, step, lo, hi, unit=""):
            r = tk.Frame(parent, bg=PANEL)
            r.pack(fill=tk.X, pady=px(3))
            L(r, label, fg=MUTED, size=9, bold=True, width=30, anchor="w").pack(side=tk.LEFT)
            val = L(r, f"{st[key]} {unit}", fg=CYAN, size=11, bold=True, mono=True, width=10)

            def ch(d):
                st[key] = max(lo, min(hi, st[key] + d))
                val.configure(text=f"{st[key]} {unit}")
                self.ctx.sstore.save()
            HudButton(r, "▼", lambda: ch(-step), height=26, width=34, font_size=9).pack(side=tk.LEFT)
            val.pack(side=tk.LEFT)
            HudButton(r, "▲", lambda: ch(step), height=26, width=34, font_size=9).pack(side=tk.LEFT)

        def choice(parent, label, key, options):
            r = tk.Frame(parent, bg=PANEL)
            r.pack(fill=tk.X, pady=px(3))
            L(r, label, fg=MUTED, size=9, bold=True, width=30, anchor="w").pack(side=tk.LEFT)
            btns = {}

            def pick(v):
                st[key] = v
                self.ctx.sstore.save()
                for k, bb in btns.items():
                    bb.set_active(k == v)
            for v, t in options:
                bb = HudButton(r, t, lambda v=v: pick(v), height=26, font_size=8)
                bb.pack(side=tk.LEFT, padx=1)
                bb.set_active(st[key] == v)
                btns[v] = bb

        def toggle(parent, label, key):
            r = tk.Frame(parent, bg=PANEL)
            r.pack(fill=tk.X, pady=px(3))
            L(r, label, fg=MUTED, size=9, bold=True, width=30, anchor="w").pack(side=tk.LEFT)

            def cb(v):
                st[key] = v
                self.ctx.sstore.save()
            Toggle(r, st[key], cb).pack(side=tk.LEFT)

        stepper(a.body, _t("СТАРТОВАЯ СКОРОСТЬ"), "wpm_start", 25, 100, 1500, _t("сл/мин"))
        stepper(a.body, _t("ЦЕЛЕВАЯ СКОРОСТЬ"), "wpm_target", 25, 150, 2000, _t("сл/мин"))
        choice(a.body, _t("РАЗГОН"), "ramp", [("smooth", _t("ПЛАВНЫЙ")), ("steps", _t("СТУПЕНИ")), ("off", _t("ВЫКЛ"))])
        stepper(a.body, _t("ШАГ ПЛАВНОГО РАЗГОНА"), "ramp_step", 5, 5, 100, _t("сл/мин"))
        stepper(a.body, _t("КАЖДЫЕ"), "ramp_every_s", 10, 10, 300, _t("с"))
        toggle(a.body, _t("ПАУЗЫ НА ЗНАКАХ"), "punct_pauses")
        stepper(b.body, _t("СЛОВ В КАДРЕ"), "chunk", 1, 1, 5)
        stepper(b.body, _t("МАКС. ДЛИНА КАДРА"), "chunk_max_chars", 2, 12, 40, _t("зн."))
        stepper(b.body, _t("РАЗМЕР ШРИФТА"), "font_pt", 4, 24, 120, "pt")
        toggle(b.body, _t("КРАСНАЯ БУКВА (ORP)"), "orp")
        toggle(b.body, _t("НАПРАВЛЯЮЩИЕ"), "guides")
        toggle(b.body, _t("ПЕРЕВОД ПОД СЛОВОМ"), "rsvp_translate")
        choice(b.body, _t("ТЕСТ ПОНИМАНИЯ"), "quiz", [("always", _t("ВСЕГДА")), ("ask", _t("СПРОСИТЬ")), ("never", _t("НЕТ"))])
        stepper(b.body, _t("ТЕСТ КАЖДЫЕ"), "quiz_words", 250, 250, 5000, _t("слов"))
        choice(b.body, _t("СИНХРОНИЗАЦИЯ С ПЕЧАТЬЮ"), "sync", [("ask", _t("ПОДСКАЗКА")), ("off", _t("НЕТ"))])

        c = HudPanel(self.root, _t("ЧИТАЛКА «КНИГА»"), accent=GREEN)
        c.pack(fill=tk.X, pady=(px(10), 0))
        stepper(c.body, _t("РАЗМЕР ШРИФТА КНИГИ"), "book_font_pt", 1, 11, 36, "pt")
        choice(c.body, _t("ВИД КНИГИ"), "book_mode",
               [("page", _t("1 СТР")), ("spread", _t("РАЗВОРОТ")),
                ("bilingual", _t("2 ЯЗЫКА")), ("scroll", _t("ПРОКРУТКА"))])
        choice(c.body, _t("ТЕМА КНИГИ"), "book_theme",
               [("paper", _t("БУМАГА")), ("night", _t("НОЧЬ")), ("sepia", _t("СЕПИЯ"))])
        L(self.root, _t("Гипердрайв — RSVP; опция «перевод под словом». «Книга» — страницы; режим «2 ЯЗЫКА» — оригинал слева, перевод справа. Позиция общая. Данные: %APPDATA%\\Stamina\\speedread.json и library\\."), fg=MUTED, size=8, bg=BG).pack(
            anchor="w", pady=px(8))



# ======================================================================================
class BooksPage(tk.Frame):
    """Вкладка «Все книги»: весь перечень текстов таблицей - поиск, сортировка, открытие."""

    COLS = ("title", "author", "lang", "words", "progress", "tags")

    def __init__(self, master, ctx: SpeedReadScreen) -> None:
        super().__init__(master, bg=BG)
        from tkinter import ttk
        self.ctx = ctx
        self._sort = ("title", False)
        panel = HudPanel(self, _t("Все книги на борту"))
        panel.pack(fill=tk.BOTH, expand=True, padx=px(14), pady=(0, px(10)))
        body = panel.body
        top = tk.Frame(body, bg=PANEL)
        top.pack(fill=tk.X, pady=(0, px(6)))
        L(top, _t("Поиск:"), fg=MUTED, size=10, bold=True, bg=PANEL).pack(side=tk.LEFT)
        self.q = tk.StringVar()
        e = entry(top, width=36)
        e.configure(textvariable=self.q)
        e.pack(side=tk.LEFT, padx=px(6))
        self.q.trace_add("write", lambda *_a: self.refresh())
        self.lbl_n = L(top, "", fg=MUTED, size=9, bg=PANEL)
        self.lbl_n.pack(side=tk.LEFT, padx=px(8))
        HudButton(top, _t("В библиотеку"), self._to_lib, height=30, font_size=9).pack(side=tk.RIGHT)
        HudButton(top, _t("Печатать"), self._type, color=CYAN, height=30, font_size=9).pack(
            side=tk.RIGHT, padx=(0, px(4)))
        HudButton(top, _t("Книга"), self._book, color=GREEN, height=30, font_size=9).pack(
            side=tk.RIGHT, padx=(0, px(4)))
        HudButton(top, _t("Читать"), self._read, color=AMBER, height=30, font_size=9).pack(
            side=tk.RIGHT, padx=(0, px(4)))
        st = ttk.Style(self)
        sty = "SpeedBooks.Treeview"
        try:
            st.configure(sty, background=PANEL, fieldbackground=PANEL, foreground=TEXT,
                         rowheight=px(26), font=theme.font(10), borderwidth=0)
            st.configure(sty + ".Heading", background=BG2, foreground=AMBER, font=theme.font(9, True))
            st.map(sty, background=[("selected", blend(CYAN, BG, 0.55))], foreground=[("selected", TEXT)])
        except tk.TclError:
            pass
        wrap = tk.Frame(body, bg=PANEL)
        wrap.pack(fill=tk.BOTH, expand=True, pady=(0, px(4)))
        self.tree = ttk.Treeview(wrap, columns=self.COLS, show="headings", style=sty, selectmode="browse")
        heads = {"title": _t("Название"), "author": _t("Автор"), "lang": _t("Язык"),
                 "words": _t("Слов"), "progress": _t("Прочитано"), "tags": _t("Метки")}
        widths = {"title": 420, "author": 220, "lang": 60, "words": 90, "progress": 90, "tags": 140}
        for c in self.COLS:
            self.tree.heading(c, text=heads[c], command=lambda c=c: self._sort_by(c))
            self.tree.column(c, width=px(widths[c]), stretch=c in ("title", "author"),
                             anchor="w" if c in ("title", "author", "tags") else "center")
        from stamina.adapt import make_vscroll
        sb = make_vscroll(wrap, command=self.tree.yview)
        self.tree.configure(yscrollcommand=sb.set)
        self.tree.pack(side=tk.LEFT, fill=tk.BOTH, expand=True)
        sb.pack(side=tk.RIGHT, fill=tk.Y)
        self.tree.bind("<Double-1>", lambda _e: self._read())
        L(body, _t("Двойной щелчок или Enter - читать; щелчок по заголовку - сортировка."),
          fg=MUTED, size=8, bg=PANEL).pack(anchor="w")

    def _rows(self) -> list[tuple]:
        out = []
        for m in self.ctx.lib.all():
            words = (m.get("original") or {}).get("words") or 0
            rw = ((m.get("positions") or {}).get("reading") or {}).get("word", 0)
            prog = rw / words * 100 if words else 0
            tags = " ".join(code for code, _ck in book_badges(m))
            out.append((m["id"], m.get("title") or "", m.get("author") or "",
                        (m.get("lang") or "").upper(), words, prog, tags))
        return out

    def refresh(self) -> None:
        q = self.q.get().strip().lower()
        rows = [r for r in self._rows() if not q or q in (r[1] + " " + r[2]).lower()]
        key, rev = self._sort
        i = self.COLS.index(key) + 1
        rows.sort(key=lambda r: (r[i].lower() if isinstance(r[i], str) else r[i]), reverse=rev)
        sel = self.tree.selection()
        self.tree.delete(*self.tree.get_children())
        for tid, title, author, lang, words, prog, tags in rows:
            self.tree.insert("", tk.END, iid=tid, values=(
                title, author or "-", lang, f"{words:,}".replace(",", " ") if words else "?",
                f"{prog:.0f}%", tags))
        active = (sel[0] if sel else None) or self.ctx.lib.index.get("active_reading")
        if active and self.tree.exists(active):
            self.tree.selection_set(active)
            self.tree.see(active)
        self.lbl_n.configure(text=_t("книг: {0}").format(len(rows)))

    def _sort_by(self, col: str) -> None:
        k, rev = self._sort
        self._sort = (col, (not rev) if k == col else col in ("words", "progress"))
        self.refresh()

    def _cur(self) -> str | None:
        s = self.tree.selection()
        return s[0] if s else None

    def _read(self) -> None:
        tid = self._cur()
        if tid:
            self.ctx.read(tid)

    def _book(self) -> None:
        tid = self._cur()
        if tid:
            self.ctx.read_book(tid)

    def _type(self) -> None:
        tid = self._cur()
        if tid:
            self.ctx.pages["library"].type_text(tid)

    def _to_lib(self) -> None:
        tid = self._cur()
        if tid:
            self.ctx.pages["library"].select_and_show(tid)
        else:
            self.ctx.show("library")

    def on_key(self, e) -> None:
        if e.keysym == "Return":
            self._read()
