"""Плавающая панель радио в «Пульт-кабине» (alt_ui): справа поверх окна отсека.

Логика — та же, что у плашки классического вида (RadioMiniBar): движок ``get_engine()``,
пауза/пуск, громкость ±/ползунок, стоп, станции из избранного ◂◂ ▸▸, клик по названию —
в РАДИОРУБКУ. Вид — по скину: рамка ``alt_ui.wrap`` (hud, латунь, иллюминатор, неон,
гравюра, буквица, кисть), подпись, значок и акцент профиля, шрифты темы.
Видна, пока играет станция (в «Опытном пилоте» — всегда, ``pinned``); «›» сворачивает в
ярлычок, наведение — раскрывает.
"""
from __future__ import annotations

import tkinter as tk

from stamina import theme
from stamina.hud import HudButton
from stamina.i18n import t as _t
from stamina.theme import blend, px

from . import drag
from .engine import get_engine

#: Профиль alt-скина → (заголовок, значок, акцентный токен, фон-смесь)
STYLE: dict[str, tuple[str, str, str, float]] = {
    "starship": (_t("АНТЕННЫЙ ОТСЕК"), "≋", "CYAN", 0.10),
    "steampunk": (_t("ГРАММОФОН"), "☊", "AMBER", 0.14),
    "bathyscaphe": (_t("ГИДРОФОН"), "◉", "CYAN", 0.10),
    "neon_city": ("RADIO · FM", "≋", "PURPLE", 0.16),
    "old_england": ("WIRELESS", "☎", "AMBER", 0.10),
    "scriptorium": (_t("ПЕСНОПЕНИЯ"), "♪", "AMBER", 0.08),
    "zen_garden": (_t("ЗВУКИ САДА"), "≋", "GREEN", 0.06),
    "generic": (_t("РАДИО"), "≋", "CYAN", 0.08),
}
STATE_KEY = "alt_radio_collapsed"
POS_KEY = "alt_radio_pos"   # [доля x, доля y] в окне отсеков; None — справа по центру


def style_of(prof: str) -> tuple[str, str, str, float]:
    return STYLE.get(prof, STYLE["generic"])


class AltRadioPanel:
    """Создаётся в ``alt_ui.build_chrome``: ``AltRadioPanel(app, app._alt_body, prof)``."""

    def __init__(self, app, host, prof: str, right_inset: int = 0, pinned: bool = False) -> None:
        from stamina import alt_ui
        self.app, self.host, self.prof = app, host, prof
        self.right_inset = max(0, int(right_inset))
        self.pinned = pinned
        self.eng = get_engine()
        self.eng.bind_ui(app)
        title, self.glyph, acc_name, mix = style_of(prof)
        self.acc = getattr(theme, acc_name, theme.CYAN)
        self.bg = blend(theme.BG, self.acc, mix)
        st = getattr(getattr(app, "store", None), "settings", {}) or {}
        self.collapsed = bool(st.get(STATE_KEY, False))
        self._hover = False
        self._leave_job = None
        self._shown = None          # None — скрыта, "full" / "tab"
        self._last = None

        # полная панель
        self.frame = alt_ui.wrap(host, prof, bg=self.bg, edge=8)   # название — в строке заголовка ниже
        self.frame.living_skip = True
        inner = self.frame.inner
        head = tk.Frame(inner, bg=self.bg)
        head.pack(fill=tk.X, padx=px(6), pady=(px(4), 0))
        self.grip = tk.Label(head, text=f"⠿ {self.glyph} {_t(title)}", bg=self.bg,
                             fg=blend(self.acc, theme.TEXT, 0.25), font=theme.font(7, True))
        self.grip.pack(side=tk.LEFT)
        self.btn_fold = HudButton(head, "›", self.fold, height=20, width=24, font_size=8, color=theme.MUTED)
        self.btn_fold.pack(side=tk.RIGHT)
        self.lbl = tk.Label(inner, text="", bg=self.bg, fg=theme.GREEN, font=theme.font(9, True),
                            cursor="hand2", anchor="w", justify="left", wraplength=px(190))
        self.lbl.pack(fill=tk.X, padx=px(8), pady=(px(4), 0))
        self.lbl.bind("<Button-1>", lambda _e: self.open_radio())
        self.track = tk.Label(inner, text="", bg=self.bg, fg=theme.MUTED, font=theme.font(8),
                              anchor="w", justify="left", wraplength=px(190))
        self.track.pack(fill=tk.X, padx=px(8))
        row = tk.Frame(inner, bg=self.bg)
        row.pack(padx=px(6), pady=px(4))
        self.btn_prev = HudButton(row, "◂◂", self.eng.prev_favorite, height=26, width=34, font_size=8, color=self.acc)
        self.btn_play = HudButton(row, "▮▮", self.toggle, height=26, width=40, font_size=8, color=theme.AMBER)
        self.btn_next = HudButton(row, "▸▸", self.eng.next_favorite, height=26, width=34, font_size=8, color=self.acc)
        self.btn_stop = HudButton(row, "✕", self.eng.stop, height=26, width=28, font_size=8, color=theme.RED)
        for b in (self.btn_prev, self.btn_play, self.btn_next, self.btn_stop):
            b.pack(side=tk.LEFT, padx=px(1))
        vrow = tk.Frame(inner, bg=self.bg)
        vrow.pack(fill=tk.X, padx=px(6), pady=(0, px(6)))
        self.btn_down = HudButton(vrow, "−", lambda: self.step(-8), height=24, width=26, font_size=9, color=self.acc)
        self.btn_down.pack(side=tk.LEFT)
        self.vol = tk.IntVar(value=self.eng.volume)
        self.scale = tk.Scale(vrow, from_=0, to=100, orient=tk.HORIZONTAL, variable=self.vol, showvalue=False,
                              length=px(96), sliderlength=px(14), width=px(8), bd=0, highlightthickness=0,
                              bg=self.bg, troughcolor=blend(self.bg, self.acc, 0.35),
                              activebackground=self.acc, command=self._on_scale)
        self.scale.pack(side=tk.LEFT, padx=px(3))
        self.btn_up = HudButton(vrow, "+", lambda: self.step(+8), height=24, width=26, font_size=9, color=self.acc)
        self.btn_up.pack(side=tk.LEFT)
        self.vlbl = tk.Label(vrow, text="", bg=self.bg, fg=theme.MUTED, font=theme.font(8, mono=True), width=3)
        self.vlbl.pack(side=tk.LEFT, padx=(px(3), 0))
        self._scale_job = None
        self._syncing = False

        # свёрнутый ярлычок
        self.tab = alt_ui.wrap(host, prof, bg=self.bg, edge=6)
        self.tab.living_skip = True
        self.tab_lbl = tk.Label(self.tab.inner, text=f"{self.glyph}\n‹", bg=self.bg, fg=self.acc,
                                font=theme.font(11, True), cursor="hand2", padx=px(4), pady=px(6))
        self.tab_lbl.pack()
        self.tab_lbl.bind("<Button-1>", lambda _e: self.unfold())
        for w in (self.tab, self.tab_lbl):
            w.bind("<Enter>", self._enter, add="+")
        self.frame.bind("<Enter>", self._enter, add="+")
        self.frame.bind("<Leave>", self._leave, add="+")

        # перетаскивание за заголовок (и за ярлычок); двойной щелчок — на место
        self.drag = drag.Dragger(self.frame, host, [self.grip], drag.load(st, POS_KEY), self._pos_changed)
        self.tab_drag = drag.Dragger(self.tab, host, [], None, self._pos_changed)
        host.bind("<Configure>", lambda _e: self._reposition(), add="+")

        self.eng.subscribe(self._on_eng)
        self.refresh()

    # --- действия: те же, что у плашки классики ---
    def step(self, d: int) -> None:
        self.eng.set_volume(max(0, min(100, self.eng.volume + d)))

    def _next_up(self) -> dict | None:
        """Что заиграет по ▶, если станцию ещё не выбирали: прошлая или первая из избранного."""
        data = getattr(self.eng, "data", None) or {}
        return self.eng.station or data.get("last") or next(iter(data.get("favorites") or []), None)

    def toggle(self) -> None:
        if not self.pinned or self.eng.playing or self.eng.station:
            self.eng.toggle()
            return
        station = self._next_up()
        if station:
            self.eng.play_station(station)
        else:
            self.open_radio()              # играть пока нечего: ведём выбирать станцию

    def _on_scale(self, _v=None) -> None:
        if self._syncing:
            return
        if self._scale_job:
            self.frame.after_cancel(self._scale_job)
        self._scale_job = self.frame.after(150, lambda: self.eng.set_volume(int(self.vol.get())))

    def open_radio(self) -> None:
        from stamina import radio_hook
        self.app.show(radio_hook.KEY)          # отсек соберётся сам, если его ещё не открывали
        scr = (getattr(self.app, "screens", None) or {}).get(radio_hook.KEY)
        if hasattr(scr, "show"):
            scr.show("receiver" if self.eng.station else "air")
        if self.pinned:
            from stamina.ui.experienced import open_work
            open_work(self.app)

    def fold(self) -> None:
        self.collapsed, self._hover = True, False
        self._save()
        self.refresh(force=True)

    def unfold(self) -> None:
        self.collapsed, self._hover = False, self._hover
        self._save()
        self.refresh(force=True)

    def _pos_changed(self, pos) -> None:
        self.drag.pos = pos
        try:
            self.app.store.settings[POS_KEY] = list(pos) if pos else None
            self.app.store.save_settings()
        except Exception:  # noqa: BLE001
            pass
        self._shown = "?"
        self.refresh(force=True)

    def _reposition(self) -> None:
        """Окно изменилось (сдвиг на другой монитор, размер): панель — в его пределах."""
        if self._shown in ("full", "tab") and (self.drag.pos is not None or self._shown != self.mode()):
            self._shown = "?"
            self._place(self.mode())

    def _save(self) -> None:
        try:
            self.app.store.settings[STATE_KEY] = self.collapsed
            self.app.store.save_settings()
        except Exception:  # noqa: BLE001
            pass

    def _enter(self, _e=None) -> None:
        if self._leave_job:
            self.frame.after_cancel(self._leave_job)
            self._leave_job = None
        if self._shown == "tab" and not self._hover:
            self._hover = True
            self.refresh(force=True)

    def _leave(self, e=None) -> None:
        if not self._hover:
            return
        # уход с панели (не на дочерний виджет): сворачиваем с небольшой задержкой
        try:
            x, y = self.frame.winfo_pointerxy()
            w = self.frame.winfo_containing(x, y)
            if w is not None and str(w).startswith(str(self.frame)):
                return
        except tk.TclError:
            pass
        self._leave_job = self.frame.after(700, self._hover_off)

    def _hover_off(self) -> None:
        self._leave_job = None
        self._hover = False
        self.refresh(force=True)

    # --- вид ---
    def _on_eng(self) -> None:
        try:
            if self.frame.winfo_exists():
                self.refresh()
        except tk.TclError:
            pass

    def mode(self) -> str | None:
        if not self.pinned and not self.eng.playing and not self.eng.station:
            return None
        # Пока станции нет, внутри раздела — ярлычок: плеер на виду, но карточек не закрывает.
        # То же на пустом виде в небольшом окне: иначе молчащий плеер закрывает треть фотографии.
        idle = self.pinned and not (self.eng.playing or self.eng.station)
        quiet = idle and (getattr(self.app, "_xp_work_open", False)
                          or 1 < self.host.winfo_width() < 4.5 * px(210))
        return "tab" if (self.collapsed or quiet) and not self._hover else "full"

    def refresh(self, force: bool = False) -> None:
        st = (self._next_up() if self.pinned else self.eng.station) or {}
        playing = self.eng.playing
        view = (self.mode(), st.get("name"), self.eng.track, playing, self.eng.volume)
        if view == self._last and not force:
            return
        self._last = view
        self.lbl.configure(text=f"📻 {(st.get('name') or _t('РАДИО'))[:40]}",
                           fg=theme.GREEN if playing else theme.MUTED)
        self.track.configure(text=(self.eng.track or "")[:60])
        self.btn_play.set_text("▮▮" if playing else "▶") if hasattr(self.btn_play, "set_text") else None
        self._syncing = True
        self.vol.set(self.eng.volume)
        self._syncing = False
        self.vlbl.configure(text=str(self.eng.volume))
        favs = bool((getattr(self.eng, "data", {}) or {}).get("favorites"))
        for b in (self.btn_prev, self.btn_next):
            try:
                b.set_enabled(favs) if hasattr(b, "set_enabled") else None
            except Exception:  # noqa: BLE001
                pass
        self._place(self.mode())

    def _place(self, mode: str | None) -> None:
        if mode == self._shown:
            if mode:
                (self.frame if mode == "full" else self.tab).lift()
            return
        self._shown = mode
        self.frame.place_forget()
        self.tab.place_forget()
        pos = self.drag.pos
        if mode == "full":
            xy = self.drag.xy()
            if xy is None:
                self.frame.place(relx=1.0, rely=0.5, anchor="e", x=-(self.right_inset + px(4)))
            else:
                self.frame.place(x=xy[0], y=xy[1], relx=0, rely=0, anchor="nw")
            self.frame.lift()
        elif mode == "tab":
            # Внутри раздела «Опытного пилота» — в верхней полосе, справа от чёрточек: сбоку
            # ярлычок закрывал угол страницы.
            strip = pos is None and self.pinned and getattr(self.app, "_xp_work_open", False)
            self.tab_lbl.configure(text=f"{self.glyph} ‹" if strip else f"{self.glyph}\n‹", pady=px(1 if strip else 6))
            if strip:
                self.tab.place(relx=1.0, rely=0, anchor="ne", x=-px(4), y=px(4))
            elif pos is None:
                self.tab.place(relx=1.0, rely=0.5, anchor="e", x=-(self.right_inset + px(2)))
            else:
                # ярлычок — у ближайшего края, на высоте перенесённой панели
                self.tab_drag.pos = (1.0 if pos[0] >= 0.5 else 0.0, pos[1])
                x, y = self.tab_drag.xy()
                self.tab.place(x=x, y=y, relx=0, rely=0, anchor="nw")
            self.tab.lift()

    def destroy(self) -> None:
        self.eng.unsubscribe(self._on_eng)
        for w in (self.frame, self.tab):
            try:
                w.destroy()
            except tk.TclError:
                pass
