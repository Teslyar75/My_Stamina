"""Вкладка «АНГЛИЙСКИЙ» внутри Star Typing: подразделы, общий контекст, горячие клавиши."""
from __future__ import annotations

from stamina.i18n import t

import tkinter as tk
from tkinter import simpledialog

from stamina import theme
from stamina.hud import HudButton
import threading
import time
from tkinter import font as tkfont

from stamina.theme import AMBER, BG, BG2, CYAN, LINE_HI, MUTED, PANEL, RED, TEXT, px

from . import glossing, langpack, paths
from .tts import TTS
from .ui import L, entry

def subpages_for(lang_code: str) -> list[tuple[str, str]]:
    """Вернуть список подстраниц для заданного языка.

    Для неанглийских языков вкладка 'phrasal' исключается.
    """
    base = [("overview", t("ОБЗОР")), ("lessons", t("УРОКИ")), ("path", t("ПУТЬ")), ("drills", t("ТРЕНАЖЁРЫ")),
            ("sets", t("НАБОРЫ")),
            ("practice", t("МИССИИ")), ("review", t("ПРОВЕРКА СИСТЕМ")), ("warehouse", t("СКЛАД КАРТОЧЕК")),
            ("book", t("ИЗ КНИГИ")),
            ("grammar", t("ГРАММАТИКА")),
            ("lists", t("ОТСЕКИ")), ("log", t("ЖУРНАЛ")), ("settings", t("НАСТРОЙКИ"))]
    if lang_code == "en":
        # phrasal verbs только для английского
        phrasal_item = ("phrasal", t("ФРАЗОВЫЕ ГЛАГОЛЫ"))
        wf_item = ("word_formation", t("СЛОВООБРАЗОВАНИЕ"))
        # Вставляем после "book"
        idx = next(i for i, (name, _) in enumerate(base) if name == "book") + 1
        return base[:idx] + [phrasal_item, wf_item] + base[idx:]
    return base


SUBPAGES = subpages_for("en")

#: Строка вкладок: шесть групп, рядом — страницы открытой группы. «НАСТРОЙКИ» — значок ⚙ справа.
GROUPS = [
    ("today", t("СЕГОДНЯ"), ("overview", "lessons", "practice", "review")),
    ("path", t("ПУТЬ"), ("path",)),
    ("drills", t("ТРЕНАЖЁРЫ"), ("drills",)),
    ("words", t("СЛОВА"), ("sets", "warehouse", "lists", "book")),
    ("grammar", t("ГРАММАТИКА"), ("grammar", "phrasal", "word_formation")),
    ("log", t("ЖУРНАЛ"), ("log",)),
]


def group_of(page: str) -> str:
    return next((g for g, _title, pages in GROUPS if page in pages), "")


class EnglishScreen(tk.Frame):
    """Отсек языка. Образец — английский; немецкий, испанский, итальянский и французский
    открываются этим же экраном (lang="de" …): меняются только данные языка (см. langpack)."""

    TITLE = t("АНГЛИЙСКИЙ")

    def __init__(self, master, app, lang: str = "en") -> None:
        super().__init__(master, bg=BG)
        self.app = app
        self.lang = langpack.get(lang)
        self.cefr = self.lang.cefr
        self.TITLE = self.lang.title
        self.vocab = self.lang.make_vocab()
        self.progress = self.lang.make_progress(app)
        self.vocab.lang = self.lang.code
        self.progress.dict_tr = lambda slug: glossing.word(self.vocab.get(slug), self.lang.code)
        glossing.attach(self.winfo_toplevel())
        from stamina import word_card
        word_card.attach(self)           # удержать слово в тексте — перевод, «Знаю / Не знаю»
        self.progress.on_change.append(self._on_progress_event)
        self.tts = TTS()
        self.asr = self.lang.make_asr()
        self.current = None
        self._built = False
        self._want = ""              # страница, которую попросили до конца загрузки
        self._search_pop = None
        self._loading = L(self, t("ЗАГРУЗКА СЛОВАРЯ…"), fg=CYAN, size=14, bold=True, bg=BG)
        self._loading.place(relx=0.5, rely=0.4, anchor="center")
        self.vocab.load_async()
        # наборы A1–C2 нужны «Обзору» сразу: читаем их в фоне, а не в момент рисования карточки
        self._warm = threading.Thread(target=self._warm_cefr, name="cefr-warm", daemon=True)
        self._warm.start()
        self.after(150, self._wait_vocab)

    def _warm_cefr(self) -> None:
        try:
            for level in self.cefr.available():
                self.cefr.prepared_view(level)
        except Exception:  # noqa: BLE001 — не прочитали заранее: прочитает сама карточка
            pass

    def _wait_vocab(self) -> None:  # опрос из главного потока (Tk не любит вызовы из других потоков)
        if self.vocab.ready and not self._warm.is_alive():
            self._on_loaded()
        else:
            # фон с анимацией делит процессор с разбором словаря: на время загрузки он ждёт
            self.winfo_toplevel()._living_hold = time.monotonic() + 1.0
            self.after(60, self._wait_vocab)

    # -- сборка после загрузки словаря --------------------------------------------
    def _on_loaded(self) -> None:
        self._loading.destroy()
        if self.vocab.error or not self.vocab.words:
            L(self, t("Словарь не загрузился: {0}\nОжидается файл {1}").format(
                self.vocab.error or t("пустой файл"),
                paths.VOCAB_PATH if self.lang.is_english else self.cefr.folder), fg=AMBER, size=11, bg=BG,
              justify="left").place(relx=0.5, rely=0.4, anchor="center")
            return
        self._build()

    def page_help_key(self) -> str:
        sub = self.current or "overview"
        if sub == "sets":
            hub = self.pages.get("sets") if self._built else None
            if getattr(hub, "current", "") == "verbs":
                return "english.verbs"
        return f"english.{sub}"

    def _open_mobile(self) -> None:
        from stamina.languages.screen import open_mobile_module
        open_mobile_module(self.app)

    def _build(self) -> None:
        from .pages_book import BookCardsPage
        from .pages_learn import PracticePage, ReviewPage
        from .pages_main import OverviewPage
        from .pages_misc import ListsPage, LogPage, SettingsPage
        from .pages_setshub import SetsHubPage
        from .pages_warehouse import WarehousePage
        alt = getattr(self.app, "_alt_view", None) is not None
        top = tk.Frame(self, bg=BG)
        top.pack(fill=tk.X, padx=px(12) if alt else px(8), pady=(px(8), px(2)) if alt else (px(4), px(2)))
        self.top = top
        self.nav: dict[str, HudButton] = {}
        self.groups: dict[str, HudButton] = {}
        self._group = ""
        self._last = {g: pages[0] for g, _title, pages in GROUPS}   # группа открывает свою последнюю страницу
        if alt:
            tabs = top
        else:
            # классика: вкладки переносятся в несколько рядов, поиск всегда справа — ничего не уходит за край
            top.grid_columnconfigure(0, weight=1, minsize=0)
            tabs = tk.Frame(top, bg=BG)
            tabs.grid(row=0, column=0, sticky="nsew")
        sbox = tk.Frame(top, bg=BG)
        for gid, title, _pages in GROUPS:
            b = HudButton(tabs, title, lambda g=gid: self.show_group(g), height=30 if alt else 24, font_size=9)
            if alt:
                b.pack(side=tk.LEFT, padx=px(2))
            self.groups[gid] = b
        for name, title in SUBPAGES:
            if name == "settings":
                self.nav[name] = HudButton(sbox, "⚙", lambda: self.show("settings"), height=28, font_size=11, width=32)
                continue
            if name == "grammar":       # внутри группы «ГРАММАТИКА»
                title = t("ПРАВИЛА")
            self.nav[name] = HudButton(tabs, title, lambda n=name: self.show(n), height=30 if alt else 24,
                                       font_size=8, color=MUTED)
        self._tabs = None if alt else tabs
        if not alt:
            self._tabs_w = 0
            tabs.bind("<Configure>", lambda e: self._flow_tabs(e.width), add="+")
            self._flow_tabs(0)
        if alt:
            sbox.pack(side=tk.RIGHT)
        else:
            sbox.grid(row=0, column=1, sticky="ne", padx=(px(6), 0))
        # модуль открывается из любого языка, а не только с экрана выбора
        self.mobile_btn = HudButton(sbox, t("📱 МОБИЛЬНЫЙ МОДУЛЬ"), self._open_mobile, height=28, font_size=8, color=AMBER)
        self.mobile_btn.pack(side=tk.LEFT, padx=(0, px(8)))
        L(sbox, "⌕", fg=CYAN, size=13, bold=True, bg=BG).pack(side=tk.LEFT, padx=(0, px(4)))
        # alt: поле шире, чтобы подсказка <СКАНИРОВАТЬ СЛОВО:> не обрезалась; классика - как была
        self.search = entry(sbox, width=24 if alt else 16, size=10)
        self.search.pack(side=tk.LEFT, ipady=px(4))
        HudButton(sbox, "?", lambda: self.app.open_help(), height=28, font_size=10,
                  width=32, color=AMBER).pack(side=tk.LEFT, padx=(px(6), 0))
        self.nav["settings"].pack(side=tk.LEFT, padx=(px(4), 0))
        self._ph = t("СКАНИРОВАТЬ СЛОВО…")
        self._placeholder(True)
        self.search.bind("<FocusIn>", lambda _e: self._placeholder(False))
        self.search.bind("<FocusOut>", lambda _e: (self._placeholder(True), self.after(200, self._close_pop)))
        self.search.bind("<KeyRelease>", self._on_search)
        self.search.bind("<Return>", self._search_enter)
        self.search.bind("<Escape>", lambda _e: (self._close_pop(), self.focus_set()))
        self.body = tk.Frame(self, bg=BG)
        self.body.pack(fill=tk.BOTH, expand=True)
        self.body.grid_rowconfigure(0, weight=1)
        self.body.grid_columnconfigure(0, weight=1)
        self.pages = {
            "overview": OverviewPage(self.body, self), "sets": SetsHubPage(self.body, self),
            "practice": PracticePage(self.body, self),
            "review": ReviewPage(self.body, self), "warehouse": WarehousePage(self.body, self),
            "book": BookCardsPage(self.body, self),
            "lists": ListsPage(self.body, self), "log": LogPage(self.body, self),
            "settings": SettingsPage(self.body, self),
        }
        for p in self.pages.values():
            p.grid(row=0, column=0, sticky="nsew")
            p.grid_remove()
        self._built = True
        self.tts.warm_up()
        if self.progress.settings.get("asr", True):
            self.asr.load_async()
        self.show(self._want or "overview")

    def _flow_tabs(self, width: int) -> None:
        """Классика: разложить кнопки вкладок по рядам под текущую ширину (перенос, а не обрезка)."""
        self._tabs_w = width
        gap = px(2)
        x = y = rowh = 0
        subs = self._subs()
        for b in (*self.groups.values(), *subs):
            bw, bh = b.winfo_reqwidth(), b.winfo_reqheight()
            if subs and b is subs[0]:   # страницы группы — рядом с группами или все вместе строкой ниже
                x += px(14)
                if width > 1 and x + sum(s.winfo_reqwidth() + gap for s in subs) - gap > width:
                    x, y, rowh = 0, y + rowh + gap, 0
            if width > 1 and x and x + bw > width:
                x, y, rowh = 0, y + rowh + gap, 0
            b.place(x=x, y=y)
            x += bw + gap
            rowh = max(rowh, bh)
        self._tabs.configure(height=y + rowh, width=1)

    def _ensure_lessons(self) -> None:
        """«Уроки» — та же разбивка, что в «Мобильном модуле»; собирается при первом входе."""
        if "lessons" in self.pages:
            return
        from .pages_lessons import LessonsPage
        page = LessonsPage(self.body, self)
        page.grid(row=0, column=0, sticky="nsew")
        page.grid_remove()
        self.pages["lessons"] = page

    def _subs(self) -> list[HudButton]:
        """Кнопки страниц открытой группы; единственную страницу открывает сама группа."""
        pages = next((ps for g, _title, ps in GROUPS if g == self._group), ())
        return [self.nav[n] for n in pages] if len(pages) > 1 else []

    def _show_subs(self, group: str) -> None:
        if group == self._group:
            return
        for b in self._subs():
            b.pack_forget() if self._tabs is None else b.place_forget()
        self._group = group
        if self._tabs is None:          # альт-вид: одна строка
            for i, b in enumerate(self._subs()):
                b.pack(side=tk.LEFT, padx=(px(14) if not i else px(2), px(2)))
        else:
            self._flow_tabs(self._tabs_w)

    def show_group(self, group: str) -> None:
        """Группа открывает страницу, на которой её оставили."""
        self.show(self._last[group])

    def _ensure_phrasal(self) -> None:
        """Страница фразовых глаголов собирается лениво."""
        if "phrasal" in self.pages:
            return
        from .pages_phrasal import PhrasalPage
        page = PhrasalPage(self.body, self)
        page.grid(row=0, column=0, sticky="nsew")
        page.grid_remove()
        self.pages["phrasal"] = page


    def _ensure_path(self) -> None:
        """«Путь» A1–C2: уроки собираются при первом входе."""
        if "path" in self.pages:
            return
        from stamina.languages.path_page import PathPage
        page = PathPage(self.body, self)
        page.grid(row=0, column=0, sticky="nsew")
        page.grid_remove()
        self.pages["path"] = page

    def _ensure_drills(self) -> None:
        """«Тренажёры»: диктант, род и артикль."""
        if "drills" in self.pages:
            return
        from stamina.languages.drills_page import DrillsPage
        page = DrillsPage(self.body, self)
        page.grid(row=0, column=0, sticky="nsew")
        page.grid_remove()
        self.pages["drills"] = page

    def open_drill(self, name: str, level: str, lesson: int) -> None:
        """Тренажёр со словами урока «Пути»."""
        self.show("drills")
        self.pages["drills"].open_lesson(name, level, lesson)

    def _ensure_word_formation(self) -> None:
        """Ленивая догрузка вкладки «Словообразование»."""
        if "word_formation" in self.pages:
            return
        from .pages_word_formation import WordFormationPage
        page = WordFormationPage(self.body, self)
        page.grid(row=0, column=0, sticky="nsew")
        page.grid_remove()
        self.pages["word_formation"] = page

    def _ensure_grammar(self) -> None:
        """Грамматика собирается только при первом входе во вкладку, не при старте отсека."""
        if "grammar" in self.pages:
            return
        if self.lang.is_english:
            from .pages_grammar import GrammarPage
            page = GrammarPage(self.body, self)
        else:
            # грамматика языка — его курс A1–C2 и открытые источники (тот же GrammarSpread)
            from stamina.languages.grammar_page import build_grammar_page
            page = _GrammarHost(self.body)
            page.inner = build_grammar_page(page, self.lang.plugin, self.progress, self.app)
        page.grid(row=0, column=0, sticky="nsew")
        page.grid_remove()
        self.pages["grammar"] = page

    # -- навигация ------------------------------------------------------------------
    def show(self, name: str) -> None:
        if not self._built:
            self._want = name           # словарь ещё грузится: откроем, как только соберёмся
            return
        if name == "scanner":           # отдельной вкладки больше нет: сканер живёт внутри «Наборов»
            self.open_scanner()
            return
        if name == "lessons":
            self._ensure_lessons()
        if name == "path":
            self._ensure_path()
        if name == "drills":
            self._ensure_drills()
        if name == "phrasal":
            self._ensure_phrasal()
        if name == "word_formation":
            self._ensure_word_formation()
        if name == "grammar":
            self._ensure_grammar()
        for pg in self.pages.values():          # фокус-режим не переживает смену вкладки
            if getattr(pg, "_focus", None) is not None:
                try:
                    pg.toggle_focus(False, remember=False)
                except TypeError:
                    pg.toggle_focus(False)
        prev = self.current
        self.current = name
        page = self.pages[name]
        if prev != name:
            old = self.pages.get(prev) if prev else None
            if old is not None:
                close = getattr(old, "close_portal", None)
                if callable(close):
                    close()                 # портал спряжения живёт только на своей вкладке
                old.grid_remove()
            page.grid(row=0, column=0, sticky="nsew")
        if hasattr(page, "refresh"):
            page.refresh()
        if name == "grammar" and hasattr(page, "apply_session_focus"):
            try:
                page.after_idle(page.apply_session_focus)
            except tk.TclError:
                page.apply_session_focus()
        group = group_of(name)
        if group:
            self._last[group] = name
        self._show_subs(group)
        for n, b in self.nav.items():
            b.set_active(n == name)
            if n != "settings":
                b.set_color(AMBER if n == name else MUTED)
        for g, b in self.groups.items():
            b.set_active(g == group)
        self._update_nav()
        hook = getattr(self.app, "_alt_page_hook", None)   # есть только в alt-оболочке
        if hook is not None:
            hook()
        if prev != name:
            from stamina.nav_back import notify
            notify(self.app)

    def snapshot_place(self):
        from stamina import english_hook
        from stamina.nav_back import Place

        return Place(screen=english_hook.KEY, sub=self.current or "overview")

    def restore_place(self, place) -> None:
        if place.sub:
            self.show(place.sub)

    def handle_back(self) -> bool:
        """Закрыть портал/справку/урок грамматики или уйти со сканера слова."""
        if not self._built:
            return False
        page = self.pages.get(self.current)
        if page is None:
            return False
        portal_open = getattr(page, "portal_open", None)
        if callable(portal_open) and portal_open():
            page.close_portal()
            return True
        ref = getattr(page, "reference", None)
        if ref is not None:
            try:
                if ref.winfo_ismapped():
                    page.close_reference()
                    return True
            except tk.TclError:
                pass
        if self.current in ("grammar", "path", "drills"):
            hb = getattr(page, "handle_back", None)
            if callable(hb) and hb():
                return True
        return False

    # рабочие страницы и их предельная ширина (для alt-оболочки; классика не вызывает)
    WORK_PAGES = {"review": 840, "book": 820, "practice": 1040, "sets": 4000}  # sets: альт — без баннера, 24 карты в окно

    def alt_working(self):
        """(страница, макс. ширина) — если открыт сеанс карточек/миссия/«из книги»."""
        if not self._built or self.current not in self.WORK_PAGES:
            return None
        return self.pages[self.current], self.WORK_PAGES[self.current]

    def refresh(self) -> None:  # вызывается Star Typing при открытии вкладки
        if self._built and self.current:
            self.show(self.current)

    def _update_nav(self) -> None:
        due = len(self.progress.due_cards())
        self.nav["review"].set_text(t("ПРОВЕРКА СИСТЕМ ({0})").format(due) if due else t("ПРОВЕРКА СИСТЕМ"))
        today = t("СЕГОДНЯ")
        self.groups["today"].set_text(f"{today} ({due})" if due else today)
        try:
            from . import warehouse as wh
            n = wh.count_cards(self.progress, self.vocab)
            self.nav["warehouse"].set_text(t("СКЛАД КАРТОЧЕК ({0})").format(n) if n else t("СКЛАД КАРТОЧЕК"))
        except Exception:
            pass
        try:
            from . import book_sentences as bs
            n = bs.count_ready(self.progress)
            due_b = bs.count_due(self.progress)
            if due_b:
                self.nav["book"].set_text(t("ИЗ КНИГИ ({0})").format(due_b))
            elif n:
                self.nav["book"].set_text(t("ИЗ КНИГИ ({0})").format(n))
            else:
                self.nav["book"].set_text(t("ИЗ КНИГИ"))
        except Exception:
            pass
        if self._tabs is not None:
            self._flow_tabs(self._tabs_w)   # счётчики меняют ширину кнопок

    def changed(self) -> None:
        self._update_nav()
        # CEFR: если ученик закрыл слово прямо на плитке, сразу проверяем
        # порцию и грузим следующую. after_idle — чтобы не разрушать плитку
        # внутри её же обработчика клика.
        if self.current == "sets":
            hub = self.pages.get("sets")
            if getattr(hub, "current", "") == "cefr":
                self.after_idle(hub.cefr.refresh)

    def open_lesson(self, target: str) -> None:
        """Переход из вкладки «УРОКИ» в раздел «Стандартного варианта» (как экраны мобильного)."""
        hub = self.pages.get("sets")
        if target == "search":
            self.open_scanner()
        elif target == "warehouse":
            self.show("warehouse")
        elif target == "books":
            self.show("book")
        elif target == "grammar":
            self.show("grammar")
        elif target == "verbs":
            self.show("sets")
            if hub is not None:
                hub.show_tab("verbs")
        elif target == "phrasal":
            self.show("phrasal")
        elif target == "word_formation":
            self.show("word_formation")
        elif target == "cefr":
            self.show("sets")
            if hub is not None:
                hub.show_tab("cefr")
        elif target == "frequency":
            self.show("sets")
            if hub is not None:
                hub.show_tab("std")
        elif target == "path":
            self.show("path")

    def open_scanner(self, slug: str | None = None) -> None:
        """Сканер слова — на экране «Наборы» (слева список, справа сканер)."""
        hub = self.pages.get("sets")
        if hub is None:
            return
        self.show("sets")
        hub.focus_standard()
        if slug:
            hub.show_word(slug)

    def open_word(self, slug: str) -> None:
        if self.vocab.get(slug):
            self.open_scanner(slug)

    def start_session(self, mode: str, source: str = "set", single: str | None = None, ids=None) -> None:
        self.pages["practice"].start(mode, source=source, single=single, ids=ids)
        self.show("practice")

    def start_review(self, slugs: list[str] | None = None) -> None:
        self.pages["review"].start(slugs)
        self.show("review")

    def open_book_cards(self, tid: str | None = None) -> None:
        """Открыть «ИЗ КНИГИ» и синхронизировать предложения из прочитанного."""
        if not self._built:
            return
        page = self.pages.get("book")
        if page is not None and hasattr(page, "focus_book"):
            page.focus_book(tid)
        else:
            self.show("book")

    # -- озвучка с индикацией на кнопке ------------------------------------------------
    SPEAK_LABEL, ERR_LABEL = t("▶ ЧИТАЕТ…"), t("ОШИБКА ЗВУКА")

    def audio_button(self, parent, label: str, text_fn, slow: bool = False, **kw) -> HudButton:
        """Кнопка озвучки: при нажатии светится и пишет «▶ ЧИТАЕТ…», пока голос не договорит."""
        b = HudButton(parent, label, None, **kw)
        b.command = lambda: self.say(text_fn(), slow=slow, btn=b)
        return b

    def say(self, text: str, slow: bool = False, btn: HudButton | None = None, voice: str = "") -> None:
        if not text:
            return
        rate = int(self.progress.settings.get("rate", 0))
        if not hasattr(self, "_tts_btns"):
            self._tts_btns: dict[int, tuple] = {}
            self._tts_polling = False
        sid = self.tts.speak(text, rate - 4 if slow else rate, culture=self.lang.culture, network=True,
                             lang=self.lang.code, voice=voice)
        self._tts_until = time.time() + 12  # ловим ошибки и без кнопки (озвучка с клавиатуры)
        if btn is not None and sid:
            for k, (b, *_r) in list(self._tts_btns.items()):
                if b is btn:  # повторное нажатие той же кнопки — старая фраза будет отменена
                    self._tts_btns.pop(k)
                    self._btn_restore(b)
            self._btn_light(btn)
            self._tts_btns[sid] = (btn, time.time(), False)
        elif btn is not None:
            self._tts_btns[0] = (btn, time.time(), False)
        if not self._tts_polling:
            self._tts_polling = True
            self.after(60, self._tts_poll)

    def _btn_light(self, b: HudButton) -> None:
        if not hasattr(b, "_orig"):
            b._orig = (b._text, b.color)  # type: ignore[attr-defined]
        need = tkfont.Font(font=b._font).measure(self.SPEAK_LABEL) + px(30)
        if b.winfo_reqwidth() < need:
            b.configure(width=need)
        b.set_text(self.SPEAK_LABEL)
        b.set_color(AMBER)
        b.set_active(True)

    def _btn_restore(self, b: HudButton) -> None:
        try:
            if not b.winfo_exists():
                return
            text, color = getattr(b, "_orig", (b._text, b.color))
            b.set_text(text)
            b.set_color(color)
            b.set_active(False)
        except tk.TclError:
            pass

    def _btn_error(self, b: HudButton | None, msg: str) -> None:
        self.status(t("ОШИБКА ЗВУКА: {0}").format(msg), RED)
        self.sfx("error")
        if b is None:
            return
        try:
            if not hasattr(b, "_orig"):
                b._orig = (b._text, b.color)  # type: ignore[attr-defined]
            b.set_text(self.ERR_LABEL)
            b.set_color(RED)
            b.set_active(True)
            self.after(2200, lambda: self._btn_restore(b))
        except tk.TclError:
            pass

    def _tts_poll(self) -> None:
        for kind, sid, msg in self.tts.poll():
            if kind == "start":
                ent = self._tts_btns.get(sid)
                if ent:
                    self._tts_btns[sid] = (ent[0], ent[1], True)
            elif kind in ("done", "cancel"):
                ent = self._tts_btns.pop(sid, None)
                if ent:
                    self._btn_restore(ent[0])
            elif kind in ("error", "dead"):
                targets = [sid] if sid in self._tts_btns else list(self._tts_btns) if kind == "dead" or sid == 0 else []
                if not targets:
                    self._btn_error(None, msg)
                for k in targets:
                    self._btn_error(self._tts_btns.pop(k)[0], msg)
        now = time.time()
        for k, (b, t0, started) in list(self._tts_btns.items()):
            if not started and now - t0 > 10:  # голос так и не начал говорить
                self._tts_btns.pop(k)
                self._btn_error(b, self.tts.last_error or t("голос Windows не ответил за 10 с"))
            elif started and now - t0 > 120:
                self._tts_btns.pop(k)
                self._btn_restore(b)
        if self._tts_btns or time.time() < getattr(self, "_tts_until", 0):
            self.after(80, self._tts_poll)
        else:
            self._tts_polling = False

    def status(self, text: str, color=None) -> None:
        color = MUTED if color is None else color  # токен скина — в момент вызова, не при импорте
        try:
            self.app.set_status(text, color)
        except Exception:
            pass

    def sfx(self, name: str) -> None:
        try:
            getattr(self.app.sound, name)()
        except Exception:
            pass

    def _on_progress_event(self, kind, name, bonus) -> None:
        if kind == "achievement":
            self.status(t("★ НОВЫЙ ЗНАК ОТЛИЧИЯ: «{0}»  +{1} XP").format(name, bonus), AMBER)
            self.sfx("bell")

    # -- меню «В отсек» ---------------------------------------------------------------
    def list_menu(self, widget, slug: str, event=None, after=None) -> None:
        m = tk.Menu(self, tearoff=0, bg=PANEL, fg=TEXT, activebackground=LINE_HI, activeforeground=CYAN,
                    font=theme.font(10))
        cur = set(self.progress.lists_of(slug))
        for l in self.progress.lists:
            mark = "✓ " if l["id"] in cur else "   "
            m.add_command(label=f"{mark}{l['name']}  ({len(l['slugs'])})",
                          command=lambda lid=l["id"]: self._toggle_list(lid, slug, after))
        m.add_separator()
        m.add_command(label=t("+ Новый отсек…"), command=lambda: self._new_list(slug, after))
        x = event.x_root if event else widget.winfo_rootx() + 10
        y = event.y_root if event else widget.winfo_rooty() + widget.winfo_height()
        try:
            m.tk_popup(x, y)
        finally:
            m.grab_release()

    def _toggle_list(self, lid, slug, after) -> None:
        added = self.progress.toggle_in_list(lid, slug)
        name = self.progress.list_by_id(lid)["name"]
        self.status(t("«{0}» {1} отсек «{2}»").format(slug, t("добавлено в") if added else t("убрано из"), name), CYAN)
        if after:
            after()

    def _new_list(self, slug, after) -> None:
        name = simpledialog.askstring(t("Новый отсек"), t("Название отсека:"), parent=self)
        if name:
            l = self.progress.create_list(name)
            self._toggle_list(l["id"], slug, after)

    # -- поиск -------------------------------------------------------------------------
    def _placeholder(self, on: bool) -> None:
        cur = self.search.get()
        if on and not cur:
            self.search.insert(0, self._ph)
            self.search.configure(fg=MUTED)
        elif not on and cur == self._ph:
            self.search.delete(0, tk.END)
            self.search.configure(fg=TEXT)

    def _on_search(self, e) -> None:
        if e.keysym in ("Return", "Escape", "Down", "Up"):
            return
        q = self.search.get()
        if q == self._ph:
            return
        self._close_pop()
        res = self.vocab.search(q, extra=self.progress.tr)
        if not res:
            return
        pop = tk.Frame(self, bg=LINE_HI, padx=1, pady=1)
        inner = tk.Frame(pop, bg=PANEL)
        inner.pack(fill=tk.BOTH)
        for w in res:
            row = tk.Frame(inner, bg=PANEL, cursor="hand2")
            row.pack(fill=tk.X)
            a = L(row, w["word"], fg=TEXT, size=11, bold=True, bg=PANEL)
            a.pack(side=tk.LEFT, padx=px(8), pady=px(3))
            b = L(row, f"{w['pos']}  #{w['rank']}", fg=MUTED, size=8, bg=PANEL)
            b.pack(side=tk.RIGHT, padx=px(8))
            for x in (row, a, b):
                x.bind("<Button-1>", lambda _e, s=w["slug"]: self._pick(s))
                x.bind("<Enter>", lambda _e, r=row: [c.configure(bg=BG2) for c in [r, *r.winfo_children()]])
                x.bind("<Leave>", lambda _e, r=row: [c.configure(bg=PANEL) for c in [r, *r.winfo_children()]])
        self.update_idletasks()
        x = self.search.winfo_rootx() - self.winfo_rootx() - px(20)
        y = self.search.winfo_rooty() - self.winfo_rooty() + self.search.winfo_height() + px(2)
        pop.place(x=x, y=y, width=px(300))
        pop.lift()
        self._search_pop = pop
        self._search_res = res

    def _search_enter(self, _e) -> None:
        res = getattr(self, "_search_res", None) or self.vocab.search(self.search.get())
        if res:
            self._pick(res[0]["slug"])

    def _pick(self, slug: str) -> None:
        self._close_pop()
        self.search.delete(0, tk.END)
        self.focus_set()
        self.open_word(slug)

    def _close_pop(self) -> None:
        if self._search_pop is not None:
            self._search_pop.destroy()
            self._search_pop = None

    # -- клавиши (Star Typing передаёт сюда события, когда открыта вкладка) ---------------
    def on_key(self, e) -> None:
        if not self._built:
            return
        from .speech_std import typing_in
        page = self.pages.get(self.current)
        # Грамматика: Ctrl+O / двойной Esc работают и из поля ввода; O/Щ — только вне Entry.
        if self.current == "grammar" and page is not None and hasattr(page, "on_key"):
            if page.on_key(e) == "break":
                return
        if typing_in(e.widget):
            return                      # пробел и буквы в поле ввода — это текст
        if self.current == "grammar":
            return
        if page is not None and hasattr(page, "on_key"):
            page.on_key(e)

    def zen_target(self):
        """Виджет зенида: только страницы со своим общим зенидом."""
        page = self.pages.get(self.current) if self._built else None
        if isinstance(page, _GrammarHost):
            return page.inner           # зенид живёт на самой странице грамматики языка
        return page if page is not None and hasattr(page, "toggle_focus") else None

    def focus_active(self) -> bool:
        page = self.pages.get(self.current) if self._built else None
        return getattr(page, "_focus", None) is not None

    def on_key_up(self, e) -> None:
        if not self._built:
            return
        from .speech_std import typing_in
        if typing_in(e.widget):
            return
        page = self.pages.get(self.current)
        if page is not None and hasattr(page, "on_key_up"):
            page.on_key_up(e)

    def close(self) -> None:
        self.progress.save()
        self.tts.close()
        self.asr.stop()


class _GrammarHost(tk.Frame):
    """Рамка вкладки «Грамматика» языка (de/es/it/fr).

    Страница грамматики языка (languages.grammar_page.GrammarPage) — не виджет: она кладёт
    свой разворот в родителя через pack. Тело отсека раскладывает вкладки сеткой, поэтому
    страница живёт в этой рамке, а рамка передаёт ей клавиши, фокус и «назад».
    """

    def __init__(self, master) -> None:
        super().__init__(master, bg=BG)
        self.inner = None

    @property
    def _focus(self):
        return True if self.in_focus() else None

    def in_focus(self) -> bool:
        fn = getattr(self.inner, "in_focus", None)
        return bool(fn()) if callable(fn) else False

    def toggle_focus(self, on=None, *, remember: bool = True) -> None:
        fn = getattr(self.inner, "toggle_focus", None)
        if callable(fn):
            fn(on, remember=remember)

    def on_key(self, e):
        fn = getattr(self.inner, "on_key", None)
        return fn(e) if callable(fn) else None

    def handle_back(self) -> bool:
        fn = getattr(self.inner, "handle_back", None)
        return bool(fn()) if callable(fn) else False

    def apply_session_focus(self) -> None:
        fn = getattr(self.inner, "apply_session_focus", None)
        if callable(fn):
            fn()
