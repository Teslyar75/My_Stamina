"""Экран «Мостик» — тренировка: иллюминатор, приборы, клавиатура, UPLINK."""

from __future__ import annotations

from stamina.i18n import t

import time
import tkinter as tk
from typing import TYPE_CHECKING

from stamina import layouts, missions, theme
from stamina.engine import DONE, ERROR, TypingEngine
from stamina.hud import (
    HudButton, HudPanel, TranslatorPanel, Viewport, fit_text,
)
from stamina.session_storage import SessionState, clear_session, load_session, save_session
from stamina.theme import (
    AMBER, BG, CYAN, GREEN, LINE, LINE_HI, MUTED, PANEL, RED, TEXT, blend,
    chamfer, px,
)

if TYPE_CHECKING:
    from stamina.cockpit import Cockpit

from stamina.typing_style import FONT_SIZES  # S…XXL, общий с «Мостик → Настройки»


def fmt_time(sec: float) -> str:
    sec = int(sec)
    h, rem = divmod(sec, 3600)
    m, s = divmod(rem, 60)
    return f"{h}:{m:02d}:{s:02d}" if h else f"{m:02d}:{s:02d}"


def fmt_int(n: int) -> str:
    return f"{n:,}".replace(",", " ")


class MissionStrip(tk.Canvas):
    """Заголовок миссии + цель + полоса прогресса."""

    def __init__(self, master: tk.Misc) -> None:
        super().__init__(master, bg=BG, highlightthickness=0, bd=0, height=px(52))
        self.title = t("ОЖИДАНИЕ ЗАДАНИЯ")
        self.subtitle = t("Выберите миссию или загрузите свой текст")
        self.progress = 0.0
        self.progress_text = ""
        self.bind("<Configure>", lambda _e: self.redraw())

    def set(self, *, title=None, subtitle=None, progress=None, progress_text=None) -> None:
        changed = False
        for name, val in (("title", title), ("subtitle", subtitle), ("progress", progress),
                          ("progress_text", progress_text)):
            if val is not None and getattr(self, name) != val:
                setattr(self, name, val)
                changed = True
        if changed:
            self.redraw()

    def redraw(self) -> None:
        self.delete("all")
        w, h = self.winfo_width(), self.winfo_height()
        if w < 50:
            return
        self.create_polygon(px(2), px(8), px(10), px(8), px(10), h - px(8), px(2), h - px(8),
                            fill=AMBER, outline="")
        bw = min(px(380), w * 0.34)
        room = int(w - bw - px(44))       # заголовок и цель не заезжают под полосу прогресса
        for y, text, col, f in ((px(16), self.title, TEXT, theme.font(14, True)),
                                (px(38), self.subtitle, MUTED, theme.font(9))):
            self.create_text(px(20), y, text=fit_text(f, text, room), anchor="w", fill=col, font=f)
        x2 = w - px(4)
        x1 = x2 - bw
        y1, y2 = px(26), px(40)
        self.create_polygon(chamfer(x1, y1, x2, y2, px(5)), fill=PANEL, outline=LINE_HI)
        fill_w = (bw - px(4)) * max(0.0, min(1.0, self.progress))
        if fill_w > 1:
            self.create_rectangle(x1 + px(2), y1 + px(3), x1 + px(2) + fill_w, y2 - px(3),
                                  fill=CYAN, outline="")
        for i in range(1, 10):
            x = x1 + bw * i / 10
            self.create_line(x, y1 + px(2), x, y2 - px(2), fill=blend(BG, LINE, 0.5))
        num = self.create_text(x2, px(14), text=self.progress_text, anchor="e", fill=CYAN,
                               font=theme.font(9, True, mono=True))
        left = (self.bbox(num) or (x2,))[0] - px(8)
        f = theme.font(8, True)
        self.create_text(x1, px(14), text=fit_text(f, t("ПРОГРЕСС МАРШРУТА"), int(left - x1)), anchor="w",
                         fill=MUTED, font=f)


#: Окно двойного Esc: второе нажатие быстрее — выход из отсека.
ESC_EXIT_WINDOW = 0.6


class Bridge(tk.Frame):
    # Сколько текста держим в памяти вокруг курсора. Набранное, ушедшее с экрана,
    # отпускается: книга в 100 000 слов не висит в памяти целиком, а позиция
    # остановки помнится отдельно (offset + индекс в окне).
    TEXT_WINDOW = 20_000
    TEXT_WINDOW_BACK = 2_000      # сколько набранного остаётся позади курсора

    def __init__(self, master: tk.Misc, app: "Cockpit") -> None:
        super().__init__(master, bg=BG)
        self.app = app
        self.engine: TypingEngine | None = None
        self.meta: dict = {}
        self._full_text = ""       # весь текст, а в памяти — окно вокруг курсора
        self._offset = 0           # на сколько символов окно отступило от начала
        self.state = "idle"        # idle | ready | run | pause | done
        self._session_dirty = False
        self._last_persist = 0.0
        self._segments = None
        self._seg_i: int | None = None
        self._seg_key: str | None = None
        self._tr_dir = ("en", "ru")
        self._card_tr: dict[str, str] = {}
        self._last_retry = 0.0
        self._last_stats = 0.0
        self._segments = None
        self._seg_i = None
        self._seg_key = None
        self._word_key = None
        self._word_src = None
        self.debrief: HudPanel | None = None
        self._build()

    # ------------------------------------------------------------------
    def _build(self) -> None:
        self._alt_responsive = True       # раскладку выбирает скин, а не уплотнитель «Пульта-кабины»
        self.strip = MissionStrip(self)
        st = self.app.store.settings
        self.viewport = Viewport(self, FONT_SIZES.get(st["font"], 26))
        self.uplink = TranslatorPanel(self)
        self.viewport.set_style(st)
        self.uplink.set_style(st)
        from stamina import bridge_layouts
        bridge_layouts.build(self)
        self.uplink.grid_remove()

        center = self.center
        self.keyboard.pack(fill=tk.BOTH, expand=True)
        self.keyboard.set_zones(st["zones"])
        bar = tk.Canvas(center.body, bg=PANEL, highlightthickness=0, bd=0, height=px(28))
        bar.pack(fill=tk.X, pady=(px(4), 0))
        self.btn_pause = HudButton(bar, t("❚❚ ПАУЗА  Esc/Del"), self.toggle_pause, height=28, font_size=8)
        self.btn_pause.pack(side=tk.LEFT)
        HudButton(bar, t("↻ ЗАНОВО  F5"), self.app.restart_current, height=28,
                  font_size=8).pack(side=tk.LEFT, padx=px(6))
        self.btn_zen = HudButton(bar, t("◯ ДЗЕН  Ctrl+M"), lambda: self.app.zen.toggle(), height=28,
                                 font_size=8)
        self.btn_zen.pack(side=tk.LEFT, padx=(0, px(6)))
        self.btn_side = HudButton(bar, t("◧ ПАНЕЛЬ"), self.toggle_side, height=28, font_size=8)
        if self.side:                    # у «Неона» и «Сада» показания строкой — прятать нечего
            self.btn_side.pack(side=tk.LEFT, padx=(0, px(6)))
            self.show_side(st.get("bridge_side", True))
        self.btn_heat = HudButton(bar, t("ТЕПЛОВАЯ КАРТА"), self.toggle_heat, height=28,
                                  font_size=8, color=AMBER)
        self.btn_heat.pack(side=tk.RIGHT)
        self.bind("<Configure>", lambda e: self.after(1, self._stack_if_narrow, e.width, bar), add="+")
        self.legend = tk.Label(bar, text="", bg=PANEL, fg=MUTED, font=theme.font(8))
        self.legend.pack(side=tk.RIGHT, padx=px(8))
        if not st["keyboard"]:
            self.keyboard.pack_forget()

        self.show_idle()
        self.refresh_stats()

    # ------------------------------------------------------------------
    # Старт / состояние
    # ------------------------------------------------------------------
    def show_idle(self, message: str = t("ПУЛЬТ ГОТОВ К ПОЛЁТУ"),
                  sub: str = t("Миссии, свой текст и бортжурнал — в разделе «Мостик»")) -> None:
        self.state = "idle" if self.engine is None else self.state
        self.viewport.set_state(mode="idle", message=message, sub_message=sub,
                                status=t("ОЖИДАНИЕ"), status_color=MUTED, finger="")
        self.keyboard.highlight(None)

    def show_side(self, on: bool) -> None:
        from stamina import bridge_layouts
        bridge_layouts.show_side(self, on)
        self.btn_side.set_active(on)

    def toggle_side(self) -> None:
        """Приборы по бокам: убрать, чтобы остались текст и клавиатура, или вернуть."""
        st = self.app.store.settings
        st["bridge_side"] = not st.get("bridge_side", True)
        self.app.store.save_settings()
        self.show_side(st["bridge_side"])

    def _stack_if_narrow(self, width: int, bar) -> None:
        """Узкое окно «Пульта-кабины»: кнопки полёта не влезли рядом с приборами — всё в один
        столбец с прокруткой. В классике прокрутки нет, там раскладка остаётся."""
        if width < px(200) or getattr(self.app, "_alt_view", None) is None or getattr(self, "_alt_stacked", False):
            return
        if self.center.winfo_width() < bar.winfo_reqwidth() + px(20):
            from stamina import alt_ui
            self._alt_responsive = False
            hidden = self.side and not self.app.store.settings.get("bridge_side", True)
            if hidden:                   # переставляем все панели, иначе спрятанные вернутся на старые места
                self.show_side(True)
            if alt_ui._stack_grid(self):
                self.keyboard.configure(height=px(200))
                self._keyboard_under_text()
            if hidden:
                self.show_side(False)

    def _keyboard_under_text(self) -> None:
        """В столбце клавиатура с подсказкой идёт сразу под текстом, приборы - ниже."""
        order = sorted(self.grid_slaves(), key=lambda k: int(k.grid_info()["row"]))
        if self.center not in order or self.viewport not in order:
            return
        order.remove(self.center)
        after = self.uplink if self.uplink in order else self.viewport
        order.insert(order.index(after) + 1, self.center)
        for n, k in enumerate(order):
            k.grid_configure(row=n)

    def _window(self, full: str, index: int) -> tuple[int, str, int]:
        """Окно текста вокруг курсора → (смещение, кусок текста, индекс внутри куска).

        Набранное, ушедшее с экрана, в памяти не держим — отпускаем сразу.
        """
        if len(full) <= self.TEXT_WINDOW:
            return 0, full, max(0, min(index, len(full)))
        off = max(0, min(int(index) - self.TEXT_WINDOW_BACK, len(full) - self.TEXT_WINDOW))
        return off, full[off:off + self.TEXT_WINDOW], int(index) - off

    def _slide(self) -> None:
        """Сдвинуть окно вперёд, когда курсор подошёл к его краю.

        Счётчики (набрано, ошибки, время) переносим — прогресс не теряется.
        """
        eng = self.engine
        if eng is None or len(self._full_text) <= self.TEXT_WINDOW:
            return
        if eng.index < self.TEXT_WINDOW * 0.75:
            return
        full_index = self._offset + eng.index
        off, text, index = self._window(self._full_text, full_index)
        if off == self._offset:
            return
        from stamina.engine import TypingEngine
        moved = off - self._offset
        new = TypingEngine(text, index=index, typed=eng.typed, errors=eng.errors,
                           elapsed=eng.elapsed(time.perf_counter()),
                           case_sensitive=eng.case_sensitive)
        new.paused = eng.paused
        new.streak, new.best_streak = eng.streak, eng.best_streak
        new.key_stats = eng.key_stats
        new.start_index = max(0, eng.start_index - moved)
        new.start_typed, new.start_errors = eng.start_typed, eng.start_errors
        new.start_elapsed = eng.start_elapsed
        self.engine = new
        self._offset = off
        self.viewport.set_state(text=text, index=new.index)

    def advance_to(self, full_index: int, *, typed: int = 0, errors: int = 0, elapsed: float = 0.0) -> bool:
        """Перенести набранное в портале (дзен): курсор → full_index, счётчики пополняются.

        «Прогресс маршрута» и сессия груза сохраняются как при обычной печати; заход
        (segment) считает и портальные символы — они попадут в Бортжурнал.
        """
        eng = self.engine
        if eng is None or self.state == "done" or getattr(self, "debrief", None) is not None:
            return False
        full = self._full_text or eng.text
        cur = self._full_index()
        full_index = max(cur, min(int(full_index), len(full)))
        if full_index == cur and not typed:
            return False
        from stamina.engine import TypingEngine
        now = time.perf_counter()
        old_off = self._offset
        off, text, index = self._window(full, full_index)
        new = TypingEngine(text, index=index, typed=eng.typed + typed, errors=eng.errors + errors,
                           elapsed=eng.elapsed(now) + max(0.0, elapsed), case_sensitive=eng.case_sensitive)
        new.paused = eng.paused
        new.streak, new.best_streak = eng.streak, eng.best_streak
        new.key_stats = eng.key_stats
        new.start_index = eng.start_index - (off - old_off)
        new.start_typed, new.start_errors = eng.start_typed, eng.start_errors
        new.start_elapsed = eng.start_elapsed
        self.engine = new
        self._offset = off
        self._session_dirty = True
        self.viewport.set_state(text=text, index=new.index)
        self.persist(force=True)
        try:
            self._update_cursor()
            self.refresh_stats()
        except Exception:  # noqa: BLE001
            pass
        return True

    def _full_index(self) -> int:
        """Абсолютная позиция в полном тексте (окно + индекс внутри окна)."""
        eng = self.engine
        return self._offset + (eng.index if eng is not None else 0)

    def start(self, text: str, *, mode: str, title: str, subtitle: str,
              mission: dict | None = None, resume: SessionState | None = None,
              original: str = "", case_sensitive: bool = False, process=None,
              keep: bool = True) -> None:
        """keep=False — практика по карточкам: место не пишется, книга на борту не тронута."""
        self.leave_current()
        self.hide_debrief()
        # В памяти держим окно вокруг курсора, а не весь текст: прогресс считается
        # по абсолютной позиции (смещение окна + индекс), поэтому не теряется.
        full = text
        start_at = resume.index if resume is not None else 0
        self._full_text = full
        self._offset, text, start_at = self._window(full, start_at)
        if resume is not None:
            self.engine = TypingEngine(text, index=start_at, typed=resume.typed,
                                       errors=resume.errors, elapsed=resume.elapsed,
                                       case_sensitive=case_sensitive)
        else:
            self.engine = TypingEngine(text, index=start_at, case_sensitive=case_sensitive)
        lang = missions.detect_lang(text)
        self.meta = {"mode": mode, "title": title, "subtitle": subtitle,
                     "mission": mission, "lang": lang, "original": original,
                     "process": process, "keep": keep}
        self.state = "ready"
        self.keyboard.set_lang(lang)
        self.keyboard.set_heat(None)
        self.btn_heat.set_active(False)
        from stamina import langdetect, translator
        from stamina.english import typing_cards
        # предложения из карточек слов: язык и перевод известны заранее
        card_lang, self._card_tr = typing_cards.lookup(original) if mode == "cargo" else ("", {})
        text_lang = card_lang or langdetect.detect(original or text)
        if text_lang == "de" and lang != "ru" and any(ch in text.lower() for ch in "äöüß"):
            lang = "de"                                  # подсказка по раскладке QWERTZ
            self.meta["lang"] = "de"
            self.keyboard.set_lang("de")
        if lang == "ru" and text_lang == "uk" and any(ch in text.lower() for ch in t("іїєґ")):
            lang = "uk"                                  # подсказка по украинской раскладке
            self.meta["lang"] = "uk"
            self.keyboard.set_lang("uk")
        self.meta["text_lang"] = text_lang
        self._tr_dir = translator.direction(text_lang, self.app.store.settings.get("uplink_target"))
        self._setup_uplink()
        sub = ""
        if resume is not None:
            abs_index = self._offset + start_at
            sub = (t("Продолжение: {0} из {1} ({2:.0f}%)").format(
                fmt_int(abs_index), fmt_int(len(full)), abs_index / max(1, len(full)) * 100))
        self.viewport.set_state(text=text, index=self.engine.index, mode="ready",
                                sub_message=sub, status=t("К ЗАПУСКУ ГОТОВ"), status_color=AMBER)
        self.strip.set(title=title, subtitle=subtitle)
        self._update_cursor()
        self.refresh_stats()
        self.app.sound.start()
        self.app.focus_set()

    def leave_current(self) -> None:
        """Сохранить текущий заход перед переключением (журнал + сессия груза)."""
        if self.engine is None or self.state == "done":
            return
        now = time.perf_counter()
        if self.meta.get("mode") == "cargo":
            self.persist(force=True)
        seg = self.engine.segment(now)
        if seg["chars"] >= 30:
            self._record_run(seg, stars=0, partial=True)
            self.engine.mark_segment_saved(now)

    def _record_run(self, seg: dict, stars: int, partial: bool = False) -> int:
        xp = missions.xp_for(seg["chars"], seg["acc"], stars)
        m = self.meta.get("mission")
        run = dict(seg, mode=self.meta.get("mode"), title=self.meta.get("title"),
                   mission=m["id"] if m else None, stars=stars, xp=xp, partial=partial)
        self.app.store.add_run(run)
        self.app.update_rank()
        return xp

    # ------------------------------------------------------------------
    # Клавиатура
    # ------------------------------------------------------------------
    def _radio_duck_typing(self) -> None:
        """Приглушить радио на время набора (если включено в радиорубке)."""
        try:
            from stamina.radio.engine import get_engine
            eng = get_engine()
            if not eng.data.get("duck_typing") or not eng.playing:
                return
            eng.duck(18)
            job = getattr(self, "_radio_unduck_job", None)
            if job:
                try:
                    self.after_cancel(job)
                except tk.TclError:
                    pass
            self._radio_unduck_job = self.after(1800, lambda: eng.unduck())
        except Exception:  # noqa: BLE001
            pass

    def on_key(self, e: tk.Event) -> None:
        live = getattr(self.app, "living", None)
        if live is not None:
            live.key()
        if self.debrief is not None:
            self._debrief_key(e)
            return
        ks = e.keysym
        eng = self.engine
        if ks in ("Escape", "Delete"):
            # Одно нажатие — пауза. Второе быстрое подряд — выход из отсека:
            # в «Опытном пилоте» это пустой вид (фото и чёрточки), в обычном —
            # экран миссий. Так же, как двойной Esc в отсеках с зенидом.
            now = time.monotonic()
            again = now - getattr(self, "_esc_at", 0.0) <= ESC_EXIT_WINDOW
            self._esc_at = 0.0 if again else now
            if again:
                self._exit_zone()
                return
            self.toggle_pause()
            return
        if eng is None or eng.finished:
            return
        if self.state == "pause":
            # Esc/Delete уже обработаны выше (пауза/выход по двойному).
            if ks in ("space", "Return"):
                self.resume()
            return
        if e.state & 0x4:      # Ctrl+что-то — не печать
            return
        ch = e.char
        if not ch or len(ch) != 1 or not ch.isprintable():
            return
        now = time.perf_counter()
        expected = eng.current
        res = eng.press(ch, now)
        if res is None:
            return
        ok = res != ERROR
        self.app.store.record_key(expected, ok)
        self._radio_duck_typing()
        live = getattr(self.app, "living", None)
        if live is not None:
            live.key()
        if ok:
            self.app.sound.click()
            if live is not None:
                sc = getattr(live, "scene", None)
                if sc is not None and hasattr(sc, "ping"):
                    try:
                        sc.ping()  # эхо сонара (Батискаф)
                    except Exception:  # noqa: BLE001
                        pass
                try:
                    live.warp = min(2.5, max(0.6, eng.instant_cpm() / 180.0))
                except Exception:  # noqa: BLE001
                    pass
        else:
            self.app.sound.error()
            hint = ""
            if expected.isalpha() and ch.isalpha() and \
                    layouts.is_cyrillic(ch) != layouts.is_cyrillic(expected):
                hint = t("ПЕРЕКЛЮЧИТЕ РАСКЛАДКУ (Alt+Shift)")
            self.viewport.flash_error(ch, expected, hint)
            self.keyboard.flash(layouts.key_for_char(expected, self.meta.get("lang", "en")))
        if self.state == "ready":
            self.state = "run"
        if self.meta.get("mode") == "cargo":
            self._session_dirty = True
        if res == DONE:
            # «Текст закончился» может означать конец окна — тогда просто едем дальше
            if self._full_index() < len(self._full_text):
                self._slide()
                self._update_cursor()
                self.refresh_stats()
                return
            self.finish()
            return
        if ok:
            self._update_cursor()
        self.refresh_stats()

    def _update_cursor(self) -> None:
        eng = self.engine
        if eng is None:
            return
        self._slide()      # набранное, ушедшее с экрана, отпускаем
        eng = self.engine
        cur = eng.current
        lang = self.meta.get("lang", "en")
        finger = layouts.finger_for_char(cur, lang)
        finger_info = ""
        if finger is not None and layouts.FINGER_NAMES.get(finger):
            name = layouts.FINGER_NAMES[finger]
            if layouts.needs_shift(cur, lang):
                name += t(" + Shift другой рукой")
            finger_info = (name, layouts.FINGER_COLORS[finger])
        mode = "pause" if self.state == "pause" else ("ready" if self.state == "ready" else "run")
        status = {"ready": (t("К ЗАПУСКУ ГОТОВ"), AMBER), "run": (t("● В ПОЛЁТЕ"), GREEN),
                  "pause": (t("❚❚ ПАУЗА"), AMBER)}[mode]
        self.viewport.set_state(index=eng.index, mode=mode, finger=finger_info,
                                status=status[0], status_color=status[1])
        self.keyboard.highlight(layouts.key_for_char(cur, lang))
        self._update_uplink()

    # ------------------------------------------------------------------
    # Пауза
    # ------------------------------------------------------------------
    def toggle_pause(self) -> None:
        if self.state == "pause":
            self.resume()
        elif self.state in ("run", "ready"):
            self.pause()

    def _exit_zone(self) -> None:
        """Двойной Esc: выйти из отсека — в «Опытном пилоте» в пустой вид."""
        self._esc_at = 0.0
        if getattr(self.app, "_layout", None) == "experienced" and getattr(
            self.app, "_xp_work_open", False
        ):
            from stamina.ui.experienced import close_work

            close_work(self.app)
            return
        self.app.show("missions")

    def pause(self, sub: str = "") -> None:
        if self.engine is None or self.state not in ("run", "ready"):
            return
        self.engine.pause(time.perf_counter())
        self._prev_state = self.state
        self.state = "pause"
        self.viewport.set_state(sub_message=sub)
        self._update_cursor()
        self.btn_pause.set_text(t("▶ ПРОДОЛЖИТЬ  Esc/Del"))
        self.persist(force=True)
        self.refresh_stats()
        # фокус обратно на кабину — иначе Esc уходит в keynav кнопки и «не снимает паузу»
        try:
            self.app.focus_set()
        except tk.TclError:
            pass

    def resume(self) -> None:
        if self.engine is None or self.state != "pause":
            return
        self.engine.resume()
        self.state = getattr(self, "_prev_state", "run")
        self.viewport.set_state(sub_message="")
        self.btn_pause.set_text(t("❚❚ ПАУЗА  Esc/Del"))
        self._update_cursor()
        self.app.focus_set()

    # ------------------------------------------------------------------
    # Завершение и отчёт
    # ------------------------------------------------------------------
    def finish(self) -> None:
        eng = self.engine
        now = time.perf_counter()
        seg = eng.segment(now)
        m = self.meta.get("mission")
        stars = 0
        if m:
            stars = missions.stars_for(seg["acc"], seg["cpm"], m["goal"])
            self.app.store.update_mission(m["id"], stars, seg["cpm"], seg["acc"])
        old_rank = missions.rank_for(self.app.store.stats["xp"])[0]
        xp = self._record_run(seg, stars)
        new_rank = missions.rank_for(self.app.store.stats["xp"])[0]
        if new_rank != old_rank:
            from stamina import theme as _th
            old_rank, new_rank = _th.skin_rank(old_rank), _th.skin_rank(new_rank)
        if self.meta.get("mode") == "cargo":
            if self.meta.get("keep", True):
                clear_session()
                self.app.forget_typing_place(self._full_text)
            self._session_dirty = False
        self.state = "done"
        passed = stars > 0 or not m
        if passed:
            self.app.sound.bell()
        else:
            self.app.sound.error()
        self.viewport.set_state(mode="done",
                                message=t("МИССИЯ ВЫПОЛНЕНА") if passed else t("МИССИЯ НЕ ЗАСЧИТАНА"),
                                sub_message="", status=t("ФИНИШ"), status_color=GREEN if passed else RED,
                                finger="")
        self.keyboard.highlight(None)
        self.strip.set(progress=1.0)
        weak = sorted(((ch, s[1]) for ch, s in eng.key_stats.items() if s[1] > 0 and ch != " "),
                      key=lambda x: x[1], reverse=True)[:5]
        self.show_debrief(seg, stars, xp, passed, weak,
                          new_rank if new_rank != old_rank else None)
        self.refresh_stats()
        self.app.screens["missions"].refresh()

    def show_debrief(self, seg, stars, xp, passed, weak, new_rank) -> None:
        self.hide_debrief()
        m = self.meta.get("mission")
        accent = GREEN if passed else RED
        panel = HudPanel(self, t("ОТЧЁТ О ПОЛЁТЕ"), accent=accent, pad=16)
        self.debrief = panel
        panel.place(relx=0.5, rely=0.56, anchor="center", relwidth=0.7, relheight=0.76)
        b = panel.body
        if m:
            title = t("МИССИЯ ВЫПОЛНЕНА") if passed else t("МИССИЯ НЕ ЗАСЧИТАНА")
        else:
            title = t("ГРУЗ ДОСТАВЛЕН — ТЕКСТ ПРОЙДЕН")
        tk.Label(b, text=title, bg=PANEL, fg=accent, font=theme.font(20, True)).pack(pady=(0, px(2)))
        if m:
            tk.Label(b, text="★" * stars + "☆" * (3 - stars), bg=PANEL, fg=AMBER,
                     font=theme.font(26)).pack()
            if not passed:
                tk.Label(b, text=t("Нужна точность не ниже {0:.0f}% — попробуйте ещё раз, не спешите.").format(missions.PASS_ACCURACY), bg=PANEL, fg=MUTED,
                         font=theme.font(10)).pack()
            else:
                tk.Label(b, text=t("Цель: {0} зн/мин. ★★ — точность ≥95% и цель по скорости, ★★★ — точность ≥98% и скорость на 25% выше цели.").format(m['goal']),
                         bg=PANEL, fg=MUTED, font=theme.font(9), wraplength=px(700)).pack()
        grid = tk.Frame(b, bg=PANEL)
        grid.pack(pady=px(10))
        cells = [
            (t("СКОРОСТЬ"), f"{seg['cpm']:.0f}", t("зн/мин"), CYAN),
            (t("ТОЧНОСТЬ"), f"{seg['acc']:.1f}%", "", GREEN if seg["acc"] >= 96 else AMBER),
            (t("ОШИБКИ"), str(seg["errors"]), "", RED if seg["errors"] else GREEN),
            (t("ВРЕМЯ"), fmt_time(seg["elapsed"]), "", TEXT),
            (t("РИТМ"), f"{seg['rhythm']:.0f}%", "", CYAN),
            (t("ЛУЧШАЯ СЕРИЯ"), str(seg["best_streak"]), t("без ошибок"), AMBER),
        ]
        for i, (cap, val, unit, col) in enumerate(cells):
            f = tk.Frame(grid, bg=PANEL)
            f.grid(row=i // 3, column=i % 3, padx=px(22), pady=px(6))
            tk.Label(f, text=cap, bg=PANEL, fg=MUTED, font=theme.font(8, True)).pack()
            tk.Label(f, text=val, bg=PANEL, fg=col, font=theme.font(20, True, mono=True)).pack()
            if unit:
                tk.Label(f, text=unit, bg=PANEL, fg=MUTED, font=theme.font(8)).pack()
        info = f"+{xp} XP"
        if new_rank:
            info += t("   ·   НОВОЕ ЗВАНИЕ: {0}!").format(new_rank.upper())
        tk.Label(b, text=info, bg=PANEL, fg=AMBER, font=theme.font(12, True)).pack()
        if weak:
            keys = ", ".join(f"«{ch}» ×{n}" for ch, n in weak)
            tk.Label(b, text=t("Ошибки чаще всего на: {0}").format(keys), bg=PANEL, fg=TEXT,
                     font=theme.font(10), wraplength=px(700)).pack(pady=(px(4), 0))
        row = tk.Frame(b, bg=PANEL)
        row.pack(side=tk.BOTTOM, pady=(px(8), 0))
        HudButton(row, t("↻ ПОВТОР  Enter"), self.app.restart_current, color=CYAN,
                  height=36, font_size=9).pack(side=tk.LEFT, padx=px(4))
        nxt = missions.next_mission(m["id"]) if (m and passed) else None
        if nxt:
            HudButton(row, t("▶ ДАЛЕЕ: {0}  →").format(nxt['title'].upper()),
                      lambda: self.app.start_mission(nxt), color=GREEN,
                      height=36, font_size=9).pack(side=tk.LEFT, padx=px(4))
        if not self.meta.get("keep", True) and load_session() is not None:
            HudButton(row, t("▶ ПРОДОЛЖИТЬ КНИГУ"), self.app.resume_cargo, color=GREEN,
                      height=36, font_size=9).pack(side=tk.LEFT, padx=px(4))
        if weak or self.app.store.weakest_keys():
            HudButton(row, t("⚙ РЕМОНТ  R"), lambda: self.app.start_repair(self.meta.get("lang")),
                      color=AMBER, height=36, font_size=9).pack(side=tk.LEFT, padx=px(4))
        HudButton(row, t("✕ ЗАКРЫТЬ  Esc"), self._close_debrief, color=MUTED,
                  height=36, font_size=9).pack(side=tk.LEFT, padx=px(4))
        self._debrief_next = nxt

    def _debrief_key(self, e: tk.Event) -> None:
        ks = e.keysym
        if ks == "Return":
            self.app.restart_current()
        elif ks == "Escape":
            self._close_debrief()
        elif ks == "Right" and getattr(self, "_debrief_next", None):
            self.app.start_mission(self._debrief_next)
        elif ks.lower() in ("r", "cyrillic_ka"):
            self.app.start_repair(self.meta.get("lang"))

    def _close_debrief(self) -> None:
        self.hide_debrief()
        self.show_idle(t("ПОЛЁТ ЗАВЕРШЁН"),
                       t("F5 — повторить"))

    def hide_debrief(self) -> None:
        if self.debrief is not None:
            self.debrief.destroy()
            self.debrief = None

    # ------------------------------------------------------------------
    # Сохранение сессии своего текста
    # ------------------------------------------------------------------
    def persist(self, force: bool = False) -> None:
        eng = self.engine
        if eng is None or self.meta.get("mode") != "cargo" or eng.finished:
            return
        if not self.meta.get("keep", True):
            return
        now = time.perf_counter()
        if not force and (not self._session_dirty or now - self._last_persist < 3.0):
            return
        save_session(SessionState(text=self._full_text or eng.text, index=self._full_index(),
                                  typed=eng.typed, errors=eng.errors, elapsed=eng.elapsed(now),
                                  case_sensitive=eng.case_sensitive))
        self._session_dirty = False
        self._last_persist = now

    # ------------------------------------------------------------------
    # Тепловая карта
    # ------------------------------------------------------------------
    def toggle_heat(self) -> None:
        if self.keyboard.heat is None:
            self.keyboard.set_heat(self.app.store.key_error_rates(min_total=5))
            self.btn_heat.set_active(True)
            self.legend.configure(text=t("процент ошибок по клавишам (за всё время)"))
        else:
            self.keyboard.set_heat(None)
            self.btn_heat.set_active(False)
            self.legend.configure(text="")

    def apply_settings(self) -> None:
        st = self.app.store.settings
        self.viewport.set_style(st)
        try:
            self.uplink.set_style(st)
        except (AttributeError, tk.TclError):
            pass
        self.viewport.set_stars_visible(st["stars"])
        self.viewport.set_blink(st.get("cursor_blink", "on"))
        self.keyboard.set_zones(st["zones"])
        if st["keyboard"]:
            if not self.keyboard.winfo_ismapped():
                self.keyboard.pack(fill=tk.BOTH, expand=True, before=self.keyboard.master.winfo_children()[1])
        else:
            self.keyboard.pack_forget()
        self._setup_uplink()

    # ------------------------------------------------------------------
    # UPLINK — переводчик
    # ------------------------------------------------------------------
    @staticmethod
    def _word_at(text: str, index: int) -> str:
        """Слово под прицелом: токен вокруг index; на пробеле — следующее слово."""
        if not text or index < 0:
            return ""
        if index >= len(text):
            index = len(text) - 1
        if text[index] != " ":
            i = index
            while i > 0 and text[i - 1] != " ":
                i -= 1
            j = index
            while j < len(text) and text[j] != " ":
                j += 1
            return text[i:j]
        j = index + 1
        while j < len(text) and text[j] == " ":
            j += 1
        k = j
        while k < len(text) and text[k] != " ":
            k += 1
        return text[j:k]

    @staticmethod
    def _word_cursor(text: str, index: int) -> int:
        """Индекс текущей буквы внутри слова (−1, если сейчас пробел)."""
        if not text or index < 0 or index >= len(text) or text[index] == " ":
            return -1
        start = index
        while start > 0 and text[start - 1] != " ":
            start -= 1
        return index - start

    def _setup_uplink(self) -> None:
        self._segments = None
        self._seg_i = None
        self._seg_key = None
        self._word_key = None
        self._word_src = None
        on = (self.app.store.settings.get("translator") and self.engine is not None
              and self.meta.get("mode") == "cargo")
        if not on:
            self.uplink.grid_remove()
            return
        from stamina.translator import Segments
        self._segments = Segments(self.engine.text, self.meta.get("original") or None,
                                  self.meta.get("process"), known=self._card_tr)
        sl, tl = self._tr_dir
        if self._card_tr:                    # в карточках перевод русский, на другие языки — из кэша карточек
            from stamina.english import glossing
            self.app.get_translator().put_many({s: glossing.cached(r, tl) for s, r in self._card_tr.items()}, sl, tl)
        self.uplink.set(direction=f"{sl.upper()} → {tl.upper()}", source="", translation="",
                        word="", word_tr="", status="")
        self.uplink.grid()
        self._update_uplink(force=True)

    def _update_uplink(self, *, force: bool = False) -> None:
        if self._segments is None or self.engine is None or not len(self._segments):
            return
        eng = self.engine
        si = self._segments.index_at(min(eng.index, len(eng.text) - 1))
        tr = self.app.get_translator()
        sl, tl = self._tr_dir

        # --- предложение (только при смене сегмента) ---
        if force or si != self._seg_i:
            self._seg_i = si
            source = self._segments.sources[si]
            self._seg_key = tr.key(source, sl, tl)
            cached = tr.cached(source, sl, tl)
            if cached:
                self.uplink.set(source=source, translation=cached, status=t("✓ ПРИНЯТО"),
                                status_color=GREEN)
            else:
                tr.request(source, sl, tl)
                self.uplink.set(source=source, translation=t("Запрос перевода…"),
                                status=t("◌ ПРИЁМ…"), status_color=AMBER)
            if si + 1 < len(self._segments):
                tr.request(self._segments.sources[si + 1], sl, tl)

        # --- слово под прицелом (при каждом сдвиге индекса) ---
        word = self._word_at(eng.text, eng.index)
        cursor = self._word_cursor(eng.text, eng.index)
        if not word:
            self._word_src = ""
            self._word_key = None
            self.uplink.set(word="—", word_tr="—", word_cursor=-1)
            return
        if word == self._word_src and not force:
            # то же слово — только сдвигаем красную букву
            self.uplink.set(word_cursor=cursor)
            return
        self._word_src = word
        self._word_key = tr.key(word, sl, tl)
        w_cached = tr.cached(word, sl, tl)
        if w_cached:
            self.uplink.set(word=word, word_tr=w_cached, word_cursor=cursor)
        else:
            tr.request(word, sl, tl)
            self.uplink.set(word=word, word_tr="…", word_cursor=cursor)

    def _poll_uplink(self) -> None:
        tr = self.app.translator
        if tr is None:
            return
        results = tr.poll()
        if self._segments is None:
            return
        for key, result in results:
            if key == self._word_key:
                if result:
                    self.uplink.set(word_tr=result)
                else:
                    self.uplink.set(word_tr="?")
            if key != self._seg_key:
                continue
            if result:
                self.uplink.set(translation=result, status=t("✓ ПРИНЯТО"), status_color=GREEN)
            else:
                self.uplink.set(translation=t("Нет связи с интернетом — перевод появится, когда сеть вернётся. Уже переведённые фразы хранятся в кэше."),
                                status=t("✕ НЕТ СВЯЗИ"), status_color=RED)
                self._last_retry = time.monotonic()
        # повторная попытка раз в 20 секунд, если связи не было
        if tr.online is False and time.monotonic() - self._last_retry > 20 and self._seg_i is not None:
            self._last_retry = time.monotonic()
            sl, tl = self._tr_dir
            tr.request(self._segments.sources[self._seg_i], sl, tl)
            if self._word_src:
                tr.request(self._word_src, sl, tl)

    # ------------------------------------------------------------------
    # Приборы и анимация
    # ------------------------------------------------------------------
    def refresh_stats(self) -> None:
        eng = self.engine
        now = time.perf_counter()
        self._last_stats = time.monotonic()
        if eng is None:
            self.speed.set(0)
            self.ring.set(None, t("ОШИБОК 0"))
            self.rhythm.set(None, "—")
            self.readouts.set([(t("ВРЕМЯ"), "00:00", CYAN), (t("ОШИБКИ"), "0", GREEN),
                               (t("СЕРИЯ / ЛУЧШАЯ"), "0 / 0", AMBER), (t("ОСТАЛОСЬ"), "—", TEXT)])
            return
        avg = eng.cpm(now)
        running = self.state == "run" and eng.elapsed(now) - eng._elapsed < 3.0
        live = eng.instant_cpm() if running else avg
        m = self.meta.get("mission")
        self.speed.set(live, goal=m["goal"] if m else None,
                       sub=t("СРЕДН. {0:.0f} · ≈{1:.0f} WPM").format(avg, avg / 5))
        acc = eng.accuracy
        self.ring.set(acc, t("ОШИБОК {0}").format(eng.errors))
        r = eng.rhythm
        self.rhythm.set(None if r is None else r / 100, "—" if r is None else f"{r:.0f}%")
        total = len(self._full_text) or len(eng.text)
        done = self._full_index()
        left = max(0, total - done)
        eta = f"≈{fmt_time(left / avg * 60)}" if avg > 10 and left else fmt_int(left)
        self.readouts.set([
            (t("ВРЕМЯ"), fmt_time(eng.elapsed(now)), CYAN),
            (t("ОШИБКИ"), str(eng.errors), RED if eng.errors else GREEN),
            (t("СЕРИЯ / ЛУЧШАЯ"), f"{eng.streak} / {eng.best_streak}", AMBER),
            (t("ОСТАЛОСЬ"), eta, TEXT),
        ])
        self.strip.set(progress=done / max(1, total),
                       progress_text=f"{fmt_int(done)} / {fmt_int(total)} · "
                                     f"{done / max(1, total) * 100:.0f}%")

    def tick(self, visible: bool) -> bool:
        """Вызывается таймером окна. Возвращает True, если нужна плавная анимация."""
        self._poll_uplink()
        if not visible:
            return False
        stars_on = bool(self.app.store.settings.get("stars"))
        eng = self.engine
        if self.state == "run" and eng is not None:
            warp = 1.0 + eng.instant_cpm() / 70.0
        elif self.state == "pause":
            warp = 0.15
        else:
            warp = 0.6
        live = getattr(self.app, "living", None)
        if live is not None and live.on:          # «Живой космос» рисует фон сам (свой таймер)
            live.warp = warp
            stars_on = False
        self.viewport.tick(warp, stars_on)
        self.keyboard.tick()
        moving = self.speed.animate()
        if self.viewport.blink == "fast" and self.state in ("run", "ready"):
            moving = True    # быстрому миганию (0,35 с) не хватает медленного таймера 200 мс
        if time.monotonic() - self._last_stats > 0.25 and self.state in ("run", "ready"):
            self.refresh_stats()
        self.persist()
        return stars_on or moving
