"""Инструменты читалки «КНИГА»: плеер чтения вслух, голоса, поиск, закладки, слово по правой кнопке.

Примесь к `BookReaderPage` (`book_reader.py`): вёрстка и листание остаются там, здесь — всё, что
живёт рядом со страницей. Панели открываются по одной поверх страницы и вёрстку не трогают.

Закладки и выделения лежат в speedread.json пилота: ``marks[id книги] = [{start, end, text, note, ts}]``;
у закладки ``end == start``. Если книгу подрезали («Убрать лишнее»), место ищется заново по тексту.
"""
from __future__ import annotations

import re
import threading
import time
import tkinter as tk

from stamina import theme
from stamina.hud import HudButton
from stamina.i18n import t as _t
from stamina.theme import AMBER, GREEN, RED, blend, px
from stamina.voice import edge_engine
from stamina.voice.reader_tts import speech_ready, split_segments

SLEEP_STEPS = (0, 15, 30, 45, 60, -1)       # минуты; -1 — до конца главы
FIND_LIMIT = 500
CHUNK_CHARS = 30_000                        # «глава», когда в книге нет глав: около получаса речи
COUNTRIES = {"RU": _t("Россия"), "US": _t("США"), "GB": _t("Британия"), "UA": _t("Украина"), "DE": _t("Германия"),
             "ES": _t("Испания"), "FR": _t("Франция"), "IT": _t("Италия")}
FONTS = (("", _t("КНИЖНЫЙ")), ("Georgia", "GEORGIA"), ("Times New Roman", "TIMES"), ("Segoe UI", "SEGOE"),
         ("Verdana", "VERDANA"))
MARGINS = {"narrow": (0.04, 86), "normal": (0.07, 72), "wide": (0.12, 58)}     # доля поля, знаков в строке


def find_all(text: str, query: str, limit: int = FIND_LIMIT) -> list[tuple[int, int]]:
    """Все места запроса: без учёта регистра, е = ё, любой пробел равен любому."""
    words = (query or "").split()
    if not words:
        return []
    pat = r"\s+".join(re.sub("[её]", "[её]", re.escape(w.lower())) for w in words)
    out = []
    for m in re.finditer(pat, text, re.I):
        out.append(m.span())
        if len(out) >= limit:
            break
    return out


def word_span(text: str, char: int) -> tuple[int, int] | None:
    """Границы слова вокруг символа — без кавычек и знаков по краям."""
    if not 0 <= char < len(text) or text[char].isspace():
        return None
    for m in re.finditer(r"[^\W_]+(?:['’\-][^\W_]+)*", text[max(0, char - 80):char + 80]):
        a, b = m.start() + max(0, char - 80), m.end() + max(0, char - 80)
        if a <= char < b:
            return a, b
    return None


def phrase_span(text: str, char: int) -> tuple[int, int]:
    """Предложение вокруг символа (в пределах абзаца)."""
    a = text.rfind("\n\n", 0, char)
    a = 0 if a < 0 else a + 2
    b = text.find("\n\n", char)
    b = len(text) if b < 0 else b
    for seg in split_segments(text[a:b], min_chars=1, max_chars=100_000):
        if a + seg.end > char:
            return a + seg.start, a + seg.end
    return a, b


def settle_mark(mark: dict, text: str) -> dict | None:
    """Место отметки в нынешнем тексте книги; None — этого куска больше нет."""
    a, b, was = int(mark.get("start", 0)), int(mark.get("end", 0)), mark.get("text", "")
    if not was or text[a:a + len(was)] == was:
        return mark
    spots = [m.start() for m in re.finditer(re.escape(was), text)]
    if not spots:
        return None
    best = min(spots, key=lambda s: abs(s - a))
    return {**mark, "start": best, "end": best + (b - a)}


class BookTools:
    """Примесь: ждёт от страницы text, chapters, st, ctx, _theme(), _goto_char() и прочее из читалки."""

    def _tools_init(self) -> None:
        self.player_row: tk.Frame | None = None
        self._panel: tk.Frame | None = None
        self._panel_name = ""
        self._find: list[tuple[int, int]] = []
        self._find_i = -1
        self._find_q = ""
        self._drawn: dict[int, tuple[int, int, str, int]] = {}      # строка → x, y, нарисованный текст, высота
        self._sleep_step = 0
        self._sleep_at = 0.0
        self._sleep_char = -1
        self._save: dict | None = None
        self._tts_spec = ""
        self._word_job = None
        self._word_ask = 0

    # ------------------------------------------------------------------ плеер
    def _player_open(self) -> bool:
        return bool(self.st.get("book_player", False))

    def _build_player(self, bar: tk.Frame) -> None:
        """Вторая строка нижней панели: всё про чтение вслух. Закрыта — книге достаётся её высота."""
        th = self._theme()
        self.player_row = row = tk.Frame(bar, bg=th["bar"])
        row.pack(side=tk.TOP, fill=tk.X)
        self._speech_need = px(210)         # место под состояние только растёт: строки не прыгают на каждой фразе

        def btn(text, cmd, tip, width, color=None):
            b = HudButton(row, text, cmd, height=26, font_size=8, width=width, color=color or th["accent"])
            self._tip(b, tip)
            return b

        self.btn_read = btn(_t("▶ ЧИТАТЬ"), self.speech_toggle, _t("Читать вслух с этого места (пробел — пауза)"),
                            96, GREEN)
        self.btn_stop = btn("■", self.speech_stop, _t("Остановить чтение (Esc)"), 28)
        btn("◀◀", lambda: self.speech_step(-1), _t("Предыдущая фраза"), 34)
        btn("▶▶", lambda: self.speech_step(+1), _t("Следующая фраза"), 34)
        btn("−", lambda: self.speech_rate_delta(-1), _t("Голос медленнее"), 26)
        self.lbl_rate = tk.Label(row, text=self._rate_word(self.speech_rate()), bg=th["bar"], fg=th["bar_fg"],
                                 font=theme.font(8, True, mono=True))
        btn("+", lambda: self.speech_rate_delta(+1), _t("Голос быстрее"), 26)
        self.btn_voice = btn(self._voice_btn_text(), self.toggle_voices, _t("Выбрать голос чтеца"), 118)
        self.btn_sleep = btn(self._sleep_text(), self.sleep_next, _t("Таймер сна: через сколько замолчать"), 92)
        self.btn_save = btn(_t("⬇ ГЛАВУ"), self.save_chapter,
                            _t("Сохранить озвучку главы, чтобы слушать без интернета"), 78)
        self.lbl_speech = tk.Label(row, text="", bg=th["bar"], fg=th["bar_fg"], anchor="w",
                                   font=theme.font(9, True))
        row.bind("<Configure>", lambda _e: self._flow_player())
        self._flow_player()

    def _flow_player(self) -> None:
        """Разложить плеер по строкам: чему не хватило ширины, уходит ниже, а не обрезается."""
        row = self.player_row
        if row is None or not row.winfo_exists():
            return
        self._speech_need = max(self._speech_need, self.lbl_speech.winfo_reqwidth())
        width = row.winfo_width() if row.winfo_width() > 1 else self.bot_bar.winfo_width()
        room = (width if width > 1 else 10 ** 6) - px(10)
        x, line, high = px(10), 0, px(34)
        for w in row.winfo_children():
            status = w is self.lbl_speech
            need = self._speech_need if status else w.winfo_reqwidth()
            if x + need > room and x > px(10):
                x, line = px(10), line + 1
            y = line * high + high // 2
            if status:
                w.place(x=x + px(6), y=y, anchor="w", width=max(1, room - x - px(6)))
            else:
                w.place(x=x, y=y, anchor="w")
            x += need + px(3)
        total = (line + 1) * high
        if int(row.cget("height")) != total:
            row.configure(height=total)
        if int(self.bot_bar.cget("height")) != px(36) + total:
            self.bot_bar.configure(height=px(36) + total)

    def _fit_player(self, bar: tk.Frame) -> None:
        opened = self._player_open()
        if self.player_row is not None and self.player_row.winfo_exists():
            self.player_row.destroy()
        self.player_row = None
        if opened:
            self._build_player(bar)
        else:
            bar.configure(height=px(36))
        self.btn_loud.set_active(opened)

    def _put(self, name: str, text: str) -> None:
        """Подпись в плеере — если он открыт."""
        w = getattr(self, name, None)
        if w is not None and w.winfo_exists():
            w.set_text(text) if isinstance(w, HudButton) else w.configure(text=text)

    def _player_show(self, on: bool) -> None:
        if on != self._player_open():
            self.st["book_player"] = on
            self.ctx.sstore.save()
            self._fit_player(self.bot_bar)
            self._sync_speech_btn()
            self._speech_status()

    def player_toggle(self) -> None:
        """«ВСЛУХ»: открыть плеер и сразу читать; открыт — закрыть."""
        if self._player_open():
            self.player_close()
        else:
            self._player_show(True)
            if self.tts is None or self.tts.state != "playing":
                self.speech_toggle()

    def player_close(self) -> None:
        self.speech_stop()
        self._player_show(False)

    def speech_step(self, d: int) -> None:
        q = self.tts
        if q is None or q.state == "idle":
            return
        q.step(d)
        if q.state == "paused" and q.current is not None:
            self._on_speech_segment(q.current)

    def read_from(self, char: int) -> None:
        """Читать вслух с указанной фразы."""
        self._player_show(True)
        q = self._ensure_tts()
        if q is None:
            return
        if q.state != "idle":
            q.stop()
        q.play(from_char=char)
        self._ensure_tts_tick()
        self._sync_speech_btn()
        self._speech_status()

    # -- голос -----------------------------------------------------------------
    def _speech_voice(self) -> str:
        """Чем читать: живой голос языка книги, пока пилот не выбрал голос Windows."""
        v = str(self.st.get("book_speech_voice", "") or "")
        if v == "windows":
            return ""
        if v and not v.startswith("edge:"):
            return v
        lang = self._speech_lang()
        if not edge_engine.voices_for(lang) or not edge_engine.tts_edge.ready():
            return ""
        live = self.st.get("book_live_voices")
        name = live.get(lang.split("-")[0], "") if isinstance(live, dict) else ""
        return "edge:" + (name if name in edge_engine.NAMES else edge_engine.voices_for(lang)[0][0])

    def _voice_btn_text(self) -> str:
        spec = self._speech_voice()
        if spec.startswith("edge:"):
            return _t("ГОЛОС: {0}").format(edge_engine.short(spec[5:]).upper())
        name = self._voice_short(spec)
        return _t("ГОЛОС: {0}").format((name or "Windows").upper())

    def set_voice(self, spec: str) -> None:
        """Выбрать голос. Чтение, если шло, продолжается им с той же фразы."""
        if spec.startswith("edge:"):
            live = self.st.get("book_live_voices")
            self.st["book_live_voices"] = {**(live if isinstance(live, dict) else {}), spec[5:7]: spec[5:]}
            self.st["book_speech_voice"] = ""
        else:
            self.st["book_speech_voice"] = spec
        self.ctx.sstore.save()
        self._voice_changed()

    def _voice_changed(self) -> None:
        q, playing, char = self.tts, False, 0
        if q is not None:
            playing, char = q.state == "playing", q.current_char
            q.stop()
            self.tts = None
        self._put("btn_voice", self._voice_btn_text())
        if playing:
            self.read_from(char)
        else:
            self._speech_status()

    def toggle_voices(self) -> None:
        self._panel_toggle("voices", self._build_voices, 430)

    def _build_voices(self, body: tk.Frame) -> None:
        th = self._theme()
        cur = self._speech_voice()
        lang = self._speech_lang()

        def head(text):
            tk.Label(body, text=text, bg=th["bar"], fg=th["dim"], anchor="w", font=theme.font(8, True)).pack(
                fill=tk.X, padx=px(6), pady=(px(8), px(2)))

        def voice(label, spec, chosen):
            fr = tk.Frame(body, bg=th["bar"])
            fr.pack(fill=tk.X, padx=px(6), pady=px(1))
            b = HudButton(fr, "♪", lambda: self.voice_sample(spec), height=26, font_size=9, width=32, color=GREEN)
            b.pack(side=tk.RIGHT, padx=(px(3), 0))
            self._tip(b, _t("Послушать голос"))
            pick = HudButton(fr, label, lambda: (self.set_voice(spec), self._panel_refresh()), height=26, font_size=9,
                             width=200, color=th["accent"], active=chosen)
            pick.align = "w"
            pick.pack(side=tk.LEFT, fill=tk.X, expand=True)

        rows = edge_engine.voices_for(lang) if edge_engine.tts_edge.ready() else ()
        if rows:
            head(_t("ЖИВЫЕ ГОЛОСА · НУЖЕН ИНТЕРНЕТ"))
            for name, country, sex in rows:
                who = _t("женский") if sex == "f" else _t("мужской")
                voice(f"{edge_engine.short(name)} · {_t(COUNTRIES[country])} · {who}", f"edge:{name}",
                      cur == f"edge:{name}")
            tk.Label(body, text=_t("Текст книги отправляется на сервер Microsoft, где его и озвучивают. "
                                   "Без интернета читает голос Windows."),
                     bg=th["bar"], fg=th["dim"], justify="left", wraplength=px(380), anchor="w",
                     font=theme.font(8)).pack(fill=tk.X, padx=px(6), pady=px(4))
        head(_t("ГОЛОСА КОМПЬЮТЕРА · БЕЗ ИНТЕРНЕТА"))
        voice(_t("По языку книги"), "windows", cur == "")
        self._voice_row = voice
        wait = tk.Label(body, text=_t("Ищу голоса…"), bg=th["bar"], fg=th["dim"], font=theme.font(8))
        wait.pack(anchor="w", padx=px(6))
        box: list = []
        threading.Thread(target=lambda: box.append(self._computer_voices(lang)), daemon=True).start()

        def show(tries=0):
            if not wait.winfo_exists():
                return
            if not box and tries < 100:
                wait.after(150, lambda: show(tries + 1))
                return
            wait.destroy()
            for label, spec in (box[0] if box else []):
                voice(label, spec, cur == spec)

        wait.after(50, show)

    @staticmethod
    def _computer_voices(lang: str) -> list[tuple[str, str]]:
        """Голоса компьютера для этого языка; нет таких — все."""
        from stamina.voice.engine import voice_options
        try:
            rows = voice_options()[1:]
        except Exception:  # noqa: BLE001 — без списка панель всё равно работает
            return []
        same = [r for r in rows if f" {lang.split('-')[0]}-" in r[0].lower()]
        return same or rows

    def voice_sample(self, spec: str) -> None:
        """Прочитать выбранным голосом фразу с открытой страницы."""
        from stamina.voice.engine import make_engine_for
        if self.tts is not None and self.tts.state == "playing":
            self.tts.pause()
            self._sync_speech_btn()
        a, b = phrase_span(self.text, self._page_start_char()) if self.text else (0, 0)
        text = speech_ready(self.text[a:b])[:160]
        eng, name = make_engine_for("" if spec == "windows" else spec)
        if text and eng is not None:
            eng.stop()
            eng.speak(text, rate=self.speech_rate(), lang=self._speech_lang(), voice=name)

    # -- таймер сна --------------------------------------------------------------
    def _sleep_text(self) -> str:
        step = SLEEP_STEPS[self._sleep_step]
        if step < 0:
            return _t("СОН: ГЛАВА")
        return _t("СОН: {0} МИН").format(step) if step else _t("СОН: ВЫКЛ")

    def sleep_next(self) -> None:
        self._sleep_step = (self._sleep_step + 1) % len(SLEEP_STEPS)
        step = SLEEP_STEPS[self._sleep_step]
        self._sleep_at = time.monotonic() + step * 60 if step > 0 else 0.0
        here = self.tts.current_char if self.tts is not None and self.tts.state != "idle" else self._page_start_char()
        self._sleep_char = self.chapter_span(here)[1] if step < 0 else -1
        self._put("btn_sleep", self._sleep_text())

    def _sleep_due(self) -> bool:
        q = self.tts
        if q is None or q.state != "playing":
            return False
        return bool(self._sleep_at and time.monotonic() >= self._sleep_at
                    or self._sleep_char >= 0 and q.current_char >= self._sleep_char)

    def _sleep_now(self) -> None:
        self.tts.pause()
        self._sleep_step, self._sleep_at, self._sleep_char = 0, 0.0, -1
        self._put("btn_sleep", self._sleep_text())
        self.save_pos()

    # -- глава на диск -----------------------------------------------------------
    def chapter_span(self, char: int) -> tuple[int, int]:
        """Глава вокруг символа; в книге без глав — кусок примерно на полчаса речи."""
        starts = [0] + [off for off, _title in self.chapters if off > 0]
        if len(starts) == 1:
            start = phrase_span(self.text, char)[0]
            end = self.text.find("\n\n", start + CHUNK_CHARS)
            return start, end if end > 0 else len(self.text)
        i = max(i for i, off in enumerate(starts) if off <= char)
        return starts[i], starts[i + 1] if i + 1 < len(starts) else len(self.text)

    def save_chapter(self) -> None:
        if self._save is not None:
            self._save["stop"] = True
            return
        spec = self._speech_voice()
        if not spec.startswith("edge:"):
            self._speech_status(_t("Голосу компьютера интернет не нужен"))
            return
        from stamina.voice.engine import make_engine_for
        eng, voice = make_engine_for(spec)
        a, b = self.chapter_span(self._page_start_char())
        texts = [speech_ready(s.text) for s in split_segments(self.text) if a <= s.start < b]
        job = self._save = {"stop": False, "n": 0, "all": len(texts), "bad": None}
        rate, lang = self.speech_rate(), self._speech_lang()

        def work():
            try:
                bad = eng.save_all([t for t in texts if t], rate, lang, voice,
                                   lambda n, total: job.update(n=n, all=total), lambda: job["stop"])
            except Exception:  # noqa: BLE001
                bad = -1
            job["bad"] = bad

        threading.Thread(target=work, daemon=True).start()
        self._save_tick()

    def _save_tick(self) -> None:
        job = self._save
        if job is None or not self.winfo_exists():
            return
        if job["bad"] is None:
            self._put("btn_save", f"✕ {job['n']}/{job['all']}")
            self.after(300, self._save_tick)
            return
        self._save = None
        self._put("btn_save", _t("⬇ ГЛАВУ"))
        if job["stop"]:
            msg = _t("Сохранение остановлено: {0} из {1}").format(job["n"], job["all"])
        elif job["bad"]:
            msg = _t("Не удалось озвучить фраз: {0}. Нажмите «⬇ ГЛАВУ» ещё раз").format(max(job["bad"], 0) or job["all"])
        else:
            msg = _t("Глава сохранена, интернет для неё не нужен")
        self.ctx.app.set_status(msg, AMBER if job["bad"] or job["stop"] else GREEN)

    # ------------------------------------------------------------------ панель поверх страницы
    def _panel_visible(self) -> bool:
        return bool(self._panel is not None and self._panel.winfo_exists())

    def _panel_drop(self) -> None:
        frame, self._panel, self._panel_name = self._panel, None, ""
        if frame is not None and frame.winfo_exists():
            frame.destroy()

    def _panel_close(self) -> None:
        name = self._panel_name
        self._panel_drop()
        if name == "find":
            self._find, self._find_i = [], -1
            self._paint_marks()
        self._focus_page()

    def _focus_page(self) -> None:
        w = self.spread or self.scroll_view or self
        try:
            w.focus_set()
        except tk.TclError:
            pass

    def _panel_toggle(self, name: str, build, width: int) -> None:
        if self._panel_visible() and self._panel_name == name:
            self._panel_close()
            return
        self._panel_drop()
        self._aa_hide()
        self._panel_name, self._panel_build, self._panel_width = name, build, width
        self._panel_make()

    def _panel_make(self) -> None:
        from stamina.english.ui import ScrollFrame
        area = self._active_shell()
        th = self._theme()
        f = self._panel = tk.Frame(area, bg=th["bar"], highlightthickness=1, highlightbackground=th["accent"])
        w = min(px(self._panel_width), area.winfo_width() - px(20))
        if self.mode != "scroll":
            w = min(w, area.winfo_width() // 2 - px(16))        # не шире страницы: соседняя остаётся видна
        self._panel_w = w = max(w, px(200))
        h = min(px(460), area.winfo_height() - px(20))
        f.place(relx=1.0, x=-px(10), y=px(10), anchor="ne", width=w, height=max(h, px(120)))
        self.panel_head = tk.Frame(f, bg=th["bar"])
        self.panel_head.pack(fill=tk.X)
        HudButton(self.panel_head, "✕", self._panel_close, height=26, font_size=8, width=28, color=AMBER).pack(
            side=tk.RIGHT, padx=px(4), pady=px(4))
        self.panel_list = ScrollFrame(f, bg=th["bar"])
        self.panel_list.pack(fill=tk.BOTH, expand=True, pady=(0, px(6)))
        self._panel_build(self.panel_list.inner)
        f.lift()

    def _panel_refresh(self) -> None:
        if self._panel_visible():
            f = self._panel
            self._panel_make()
            f.destroy()

    def _panel_row(self, body: tk.Frame, title: str, text: str, go) -> tk.Frame:
        """Строка списка: место в книге и отрывок, щелчок — перейти."""
        th = self._theme()
        row = tk.Frame(body, bg=th["bar"], cursor="hand2")
        row.pack(fill=tk.X, padx=px(6), pady=px(3))
        for s, fg, font in ((title, th["accent"], theme.font(8, True)), (text, th["bar_fg"], theme.font(10))):
            lab = tk.Label(row, text=s, bg=th["bar"], fg=fg, font=font, anchor="w", justify="left",
                           wraplength=self._panel_w - px(70), cursor="hand2")
            lab.pack(fill=tk.X)
            lab.bind("<Button-1>", lambda _e: go())
        return row

    def _percent_of(self, char: int) -> str:
        return f"{100 * char // max(1, len(self.text))}%"

    # ------------------------------------------------------------------ поиск
    def toggle_find(self) -> None:
        self._panel_toggle("find", self._build_find, 380)

    def _build_find(self, body: tk.Frame) -> None:
        th = self._theme()
        self.find_entry = tk.Entry(self.panel_head, bg=th["fallback"], fg=th["fg"], insertbackground=th["fg"],
                                   relief=tk.FLAT, font=theme.font(11))
        self.find_entry.insert(0, self._find_q)
        self.find_entry.pack(side=tk.LEFT, fill=tk.X, expand=True, padx=(px(6), px(4)), pady=px(6), ipady=px(3))
        self.lbl_find = tk.Label(self.panel_head, text="", bg=th["bar"], fg=th["dim"], font=theme.font(8, True))
        self.lbl_find.pack(side=tk.LEFT)
        for sym, d in (("▲", -1), ("▼", 1)):
            HudButton(self.panel_head, sym, lambda d=d: self.find_step(d), height=26, font_size=8, width=28,
                      color=th["accent"]).pack(side=tk.LEFT, padx=px(1))
        e = self.find_entry
        e.bind("<Return>", lambda _e: self._stop_key(lambda: self.find(e.get())))
        e.bind("<Shift-Return>", lambda _e: self._stop_key(lambda: self.find_step(-1)))
        e.bind("<Escape>", lambda _e: self._stop_key(self._panel_close))
        e.bind("<space>", lambda _e: None)
        e.focus_set()
        e.select_range(0, tk.END)
        self._find_body = body
        self._fill_find()

    @staticmethod
    def _stop_key(fn) -> str:
        fn()
        return "break"

    def find(self, query: str) -> None:
        """Искать; тот же запрос ещё раз — следующее место."""
        query = " ".join(query.split())
        if query == self._find_q and self._find:
            self.find_step(1)
            return
        self._find_q = query
        self._find = find_all(self.text, query)
        here = self._page_start_char()
        self._find_i = next((i for i, (a, _b) in enumerate(self._find) if a >= here), 0) if self._find else -1
        self._fill_find()
        if self._find:
            self.find_step(0)

    def find_step(self, d: int) -> None:
        if not self._find:
            return
        self._find_i = (self._find_i + d) % len(self._find)
        self._goto_char(self._find[self._find_i][0])
        self._paint_marks()
        self._panel_aside()
        self._find_count()

    def _panel_aside(self) -> None:
        """Найденное на правой странице — панель слева, и наоборот; тесно — выше или ниже него."""
        if self.mode == "scroll" or not self._panel_visible():
            return
        box = next(iter(self._span_boxes(*self._find[self._find_i])), None)
        left = box is not None and box[2] > self.spread.winfo_width() / 2
        wide, high = self.spread.winfo_width(), self.spread.winfo_height()
        gap = px(10)
        top, tall = gap, max(min(px(460), high - 2 * gap), px(120))
        if box is not None:
            x0 = gap if left else wide - gap - self._panel_w
            if box[0] < x0 + self._panel_w and box[2] > x0:     # одна широкая страница: сбоку места нет
                above, below = box[1] - 2 * gap, high - box[3] - 2 * gap
                tall = max(min(tall, max(above, below)), px(80))
                top = gap if above >= below else high - gap - tall
        self._panel.place_configure(relx=0.0 if left else 1.0, x=gap if left else -gap, y=top, height=tall,
                                    anchor="nw" if left else "ne")

    def _find_count(self) -> None:
        if self._find:
            more = "+" if len(self._find) >= FIND_LIMIT else ""
            text = f"{self._find_i + 1} / {len(self._find)}{more}"
        else:
            text = _t("не найдено") if self._find_q else ""
        if self._panel_name == "find":
            self.lbl_find.configure(text=text)

    def _fill_find(self) -> None:
        for w in self._find_body.winfo_children():
            w.destroy()
        for i, (a, b) in enumerate(self._find[:60]):
            left = self.text[max(0, a - 40):a].replace("\n", " ")
            right = self.text[b:b + 60].replace("\n", " ")

            def go(n=i):
                self._find_i = n
                self.find_step(0)
            self._panel_row(self._find_body, self._percent_of(a), f"…{left}«{self.text[a:b]}»{right}…", go)
        self._find_count()

    # ------------------------------------------------------------------ закладки и выделения
    def marks(self) -> list[dict]:
        """Отметки открытой книги по порядку, на своих местах в нынешнем тексте."""
        rows = (self.ctx.sstore.data.get("marks") or {}).get(self.tid or "", [])
        return sorted(filter(None, (settle_mark(m, self.text) for m in rows)), key=lambda m: m["start"])

    def _marks_write(self, rows: list[dict]) -> None:
        self.ctx.sstore.data.setdefault("marks", {})[self.tid] = rows
        self.ctx.sstore.save()
        self._paint_marks()
        if self._panel_name == "marks":
            self._panel_refresh()

    def _raw_marks(self) -> list[dict]:
        return list((self.ctx.sstore.data.get("marks") or {}).get(self.tid or "", []))

    def add_mark(self, start: int, end: int, note: str = "") -> None:
        snippet = self.text[start:end] if end > start else self.text[start:start + 60]
        self._marks_write(self._raw_marks() + [{"start": start, "end": end, "text": snippet, "note": note,
                                               "ts": time.time()}])

    def del_mark(self, ts: float) -> None:
        self._marks_write([m for m in self._raw_marks() if m.get("ts") != ts])

    def note_mark(self, ts: float, note: str) -> None:
        self._marks_write([{**m, "note": note.strip()} if m.get("ts") == ts else m for m in self._raw_marks()])

    def bookmark_here(self) -> None:
        """Закладка на открытой странице: поставить или снять."""
        if not self.tid or not self.text:
            return
        a, b = self._shown_range()
        old = [m for m in self.marks() if m["end"] == m["start"] and a <= m["start"] < b]
        if old:
            self.del_mark(old[0]["ts"])
            self.ctx.app.set_status(_t("Закладка снята"))
        else:
            self.add_mark(a, a)
            self.ctx.app.set_status(_t("Закладка поставлена"), GREEN)

    def _shown_range(self) -> tuple[int, int]:
        if self.mode != "scroll":
            return self._page_range()
        a = self._page_start_char()
        return a, max(a + 1, self._tk_index_to_char(self.scroll_view.index(f"@10,{self.scroll_view.winfo_height()}")))

    def toggle_marks(self) -> None:
        self._panel_toggle("marks", self._build_marks, 400)

    def _build_marks(self, body: tk.Frame) -> None:
        th = self._theme()
        HudButton(self.panel_head, _t("★ ЗАКЛАДКА НА ЭТОЙ СТРАНИЦЕ"), self.bookmark_here, height=26, font_size=8,
                  width=250, color=AMBER).pack(side=tk.LEFT, padx=px(6), pady=px(4))
        rows = self.marks()
        if not rows:
            tk.Label(body, text=_t("Закладок пока нет. Чтобы выделить фразу или добавить заметку, щёлкните по слову "
                                   "правой кнопкой мыши."),
                     bg=th["bar"], fg=th["dim"], justify="left", wraplength=px(350), font=theme.font(10)).pack(
                anchor="w", padx=px(8), pady=px(10))
        for m in rows:
            quote = m["end"] > m["start"]
            text = " ".join(m["text"].split())
            row = self._panel_row(body, f"{'❝' if quote else '★'} {self._percent_of(m['start'])}",
                                  text[:220] + ("…" if len(text) > 220 or not quote else ""),
                                  lambda c=m["start"]: self._goto_char(c))
            tools = tk.Frame(row, bg=th["bar"])
            tools.pack(fill=tk.X)
            note = tk.Entry(tools, bg=blend(th["bar"], th["bar_fg"], 0.12), fg=th["bar_fg"], relief=tk.FLAT,
                            insertbackground=th["bar_fg"], font=theme.font(9))
            note.insert(0, m.get("note", ""))
            note.pack(side=tk.LEFT, fill=tk.X, expand=True, ipady=px(2))
            self._tip(note, _t("Заметка: Enter — сохранить"))
            note.bind("<Return>", lambda _e, ts=m["ts"], w=note: self._stop_key(lambda: self.note_mark(ts, w.get())))
            note.bind("<Escape>", lambda _e: self._stop_key(self._panel_close))
            HudButton(tools, "✕", lambda ts=m["ts"]: self.del_mark(ts), height=24, font_size=8, width=28,
                      color=RED).pack(side=tk.RIGHT, padx=(px(4), 0))

    # ------------------------------------------------------------------ места на странице
    def _line_words(self, ln: int):
        """Слова строки на экране: (начало, конец в тексте, x слева, x справа)."""
        row = self._drawn.get(ln)
        if row is None or ln >= len(self._line_starts):
            return
        x, _y, shown, _h = row
        font = self._font_obj()
        pos = self._line_starts[ln]
        for m in re.finditer(r"\S+", shown):
            at = self.text.find(m.group(), pos, pos + len(m.group()) + 8)
            if at < 0:
                return
            pos = at + len(m.group())
            yield at, pos, x + font.measure(shown[:m.start()]), x + font.measure(shown[:m.end()])

    def _span_boxes(self, a: int, b: int):
        """Прямоугольники куска текста на открытой странице."""
        for ln, (_x, y, _s, h) in self._drawn.items():
            hit = [(x0, x1) for s, e, x0, x1 in self._line_words(ln) if s < b and e > a]
            if hit:
                yield hit[0][0], y, hit[-1][1], y + h

    def _paint_marks(self) -> None:
        """Выделения — чертой под строкой, найденное — рамкой, закладка — ленточкой в углу."""
        th = self._theme()
        found = self._find[self._find_i] if self._find and self._find_i >= 0 else None
        view = self.scroll_view
        try:
            if self.mode == "scroll" and view is not None:
                for tag, kw in (("mark", {"underline": True}), ("find", {"background": AMBER, "foreground": "#1A140E"})):
                    view.tag_remove(tag, "1.0", "end")
                    view.tag_configure(tag, **kw)
                for m in self.marks():
                    if m["end"] > m["start"]:
                        view.tag_add("mark", self._char_to_tk(m["start"]), self._char_to_tk(m["end"]))
                if found:
                    view.tag_add("find", self._char_to_tk(found[0]), self._char_to_tk(found[1]))
                return
            c = self.spread
            if c is None or not self._drawn:
                return
            c.delete("marks")
            a, b = self._page_range()
            for m in self.marks():
                if m["end"] > m["start"] and m["start"] < b and m["end"] > a:
                    for x0, _y0, x1, y1 in self._span_boxes(m["start"], m["end"]):
                        c.create_line(x0, y1 - px(4), x1, y1 - px(4), fill=th["accent"], width=max(2, px(2)),
                                      tags="marks")
                elif m["end"] == m["start"] and a <= m["start"] < b:
                    x = max(r[3] for r in self._line_boxes) + px(8)
                    y = min(r[2] for r in self._line_boxes) - px(14)
                    c.create_polygon(x, y, x + px(12), y, x + px(12), y + px(26), x + px(6), y + px(19), x, y + px(26),
                                     fill=RED, outline="", tags="marks")
            if found and found[0] < b and found[1] > a:
                for x0, y0, x1, y1 in self._span_boxes(*found):
                    c.create_rectangle(x0 - px(3), y0, x1 + px(3), y1 - px(2), outline=RED, width=max(2, px(2)),
                                       tags="marks")
        except tk.TclError:
            pass

    # ------------------------------------------------------------------ слово по правой кнопке
    def _char_at(self, e: tk.Event) -> int | None:
        if self.mode == "scroll" and self.scroll_view is not None:
            return self._tk_index_to_char(self.scroll_view.index(f"@{e.x},{e.y}"))
        for ln, (_x, y, _s, h) in self._drawn.items():
            if y <= e.y < y + h:
                for a, b, x0, x1 in self._line_words(ln):
                    if x0 - 2 <= e.x <= x1 + 2:
                        return a + int((b - a) * max(0, min(0.99, (e.x - x0) / max(1, x1 - x0))))
        return None

    def on_word(self, e: tk.Event) -> str:
        """Правая кнопка по слову: перевод и действия с этим местом."""
        char = self._char_at(e)
        span = word_span(self.text, char) if char is not None else None
        self._panel_drop()
        if span is None:
            return "break"
        self._aa_hide()
        self._panel_name = "word"
        word = self.text[span[0]:span[1]]
        a, b = phrase_span(self.text, span[0])
        th = self._theme()
        area = self._active_shell()
        f = self._panel = tk.Frame(area, bg=th["bar"], highlightthickness=1, highlightbackground=th["accent"])
        tk.Label(f, text=word, bg=th["bar"], fg=th["accent"], font=theme.font(14, True), anchor="w").pack(
            fill=tk.X, padx=px(10), pady=(px(8), 0))
        self.lbl_word = tk.Label(f, text="…", bg=th["bar"], fg=th["bar_fg"], font=theme.font(12), anchor="w",
                                 justify="left", wraplength=px(260))
        self.lbl_word.pack(fill=tk.X, padx=px(10), pady=(0, px(6)))

        def act(text, fn, color=None):
            def run():
                self._panel_close()
                fn()
            btn = HudButton(f, text, run, height=28, font_size=9, width=240, color=color or th["accent"])
            btn.align = "w"
            btn.pack(fill=tk.X, padx=px(8), pady=px(1))

        act(_t("♪ ПРОИЗНЕСТИ"), lambda: self.say_word(word))
        act(_t("▶ ЧИТАТЬ ВСЛУХ ОТСЮДА"), lambda: self.read_from(a), GREEN)
        act(_t("❝ ВЫДЕЛИТЬ ФРАЗУ"), lambda: self.add_mark(a, b))
        act(_t("✎ ФРАЗА С ЗАМЕТКОЙ"), lambda: (self.add_mark(a, b), self.toggle_marks()))
        from stamina import word_card
        self.word_sort = None
        if self._tr_dir[0] in word_card.word_pick.LANGS:      # язык из отсека «Языки» — слово можно взять в учёбу
            self.word_sort = word_card.SortRow(f, self.ctx.app, self._tr_dir[0], word, bg=th["bar"], fg=th["dim"])
            self.word_sort.pack(fill=tk.X, padx=px(8), pady=(px(4), 0))
        tk.Frame(f, bg=th["bar"], height=px(6)).pack()
        self._ask_word(word)
        word_card.settle(f, area, e.widget.winfo_rootx() - area.winfo_rootx() + e.x,
                         e.widget.winfo_rooty() - area.winfo_rooty() + e.y)
        return "break"

    def _ask_word(self, word: str) -> None:
        """Перевод слова тем же UPLINK: сначала запас, затем сеть."""
        self._word_ask += 1
        ask, label = self._word_ask, self.lbl_word
        try:
            tr = self.ctx.app.get_translator()
        except Exception:  # noqa: BLE001
            tr = None
        sl, tl = self._tr_dir
        if tr is None:
            label.configure(text=_t("перевод недоступен"))
            return
        tr.request(word, sl, tl, priority=0, group="bookword")

        def look(tries=0):
            if ask != self._word_ask or not label.winfo_exists():
                return
            hit = tr.cached(word, sl, tl)
            if hit is None:
                self._ingest_tr_results(tr.poll())
                hit = tr.cached(word, sl, tl)
            if hit is not None:
                label.configure(text=hit)
            elif tries < 60:
                self.after(120, lambda: look(tries + 1))
            else:
                label.configure(text=_t("перевод недоступен"))

        look()

    def say_word(self, word: str) -> None:
        from stamina.voice.engine import make_engine_for
        if self.tts is not None and self.tts.state == "playing":
            self.tts.pause()
            self._sync_speech_btn()
        eng, name = make_engine_for(self._speech_voice())
        if eng is not None:
            eng.stop()
            eng.speak(word, lang=self._speech_lang(), voice=name)

    # ------------------------------------------------------------------ шрифт и поля
    def _family(self) -> str:
        fam = str(self.st.get("book_font", "") or "")
        return fam if fam in dict(FONTS) else ""

    def _margin(self) -> tuple[float, int]:
        return MARGINS.get(str(self.st.get("book_margin", "normal")), MARGINS["normal"])

    def set_look(self, key: str, value: str) -> None:
        """Шрифт или поля: переверстать, оставшись на том же месте."""
        char = self._page_start_char()
        self.st[key] = value
        self.ctx.sstore.save()
        self._layout_key = None
        self._aa_build()
        self.after(20, lambda: self._relayout(keep_char=char))
