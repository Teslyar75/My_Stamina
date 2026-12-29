"""Главное окно — «пульт космического корабля»: верхняя панель, разделы, статус."""

from __future__ import annotations

from stamina.i18n import t as tr_

import time
import os
import sys
import tkinter as tk
from tkinter import messagebox

from pathlib import Path

from stamina import (APP_NAME, __version__, avatars, comm, comm_hook, english_hook, lounge_hook,
                      missions, nav, docs_hook, orion_hook, lab_hook, terraformer_hook, pilots,
                      radio_hook, speedread_hook, theme, languages_hook)
from stamina.achievements_page import AchievementsScreen
from stamina.homework_page import HomeworkScreen
from stamina.bridge import Bridge
from stamina import safe_mode
from stamina import ontop
from stamina.bridge_settings import BridgeSettingsScreen
from stamina.hud import HScrollStrip, HudButton
from stamina.screens import CargoScreen, HelpScreen, LogScreen, MissionsScreen, SettingsScreen
from stamina.session_storage import clear_session, load_session
from stamina.sounds import SoundBoard
from stamina.storage import Store
from stamina.text_processing import process_text
from stamina.theme import AMBER, BG, CYAN, CYAN_DIM, GREEN, LINE, MUTED, PANEL, TEXT, blend, px


class NavColumn(tk.Frame):
    """Меню отсеков столбцом. Контракт HScrollStrip, который ждёт кабина: inner, wire, _sync."""

    WIDTH = 164

    def __init__(self, master) -> None:
        super().__init__(master, bg=BG)
        self.inner = tk.Frame(self, bg=BG)
        self.inner.pack(side=tk.TOP, fill=tk.X)

    def wire(self, _w) -> None:
        return None

    def _sync(self, _e=None) -> None:
        return None


class Cockpit(tk.Tk):

    comm_dm_unread = 0            # из него личного: горит кнопка «✉»
    mini_chat = None              # окно личной переписки поверх отсеков
    btn_chat = None
    comm_online_unread = 0        # непрочитанное общего чата на сервере: ведут экран «ЭФИР» и _ask_comm
    SCREENS = [("bridge", tr_("МОСТИК")), ("missions", tr_("МИССИИ")), ("cargo", tr_("СВОЙ ТЕКСТ")),
               ("log", tr_("БОРТЖУРНАЛ")), ("settings", tr_("НАСТРОЙКИ"))]

    def __init__(self) -> None:
        super().__init__()
        # Окно не показываем, пока не собрана кабина и не применена геометрия:
        # иначе оно рисуется сначала обычным, потом шире, потом развёрнутым.
        self.withdraw()
        theme.init(self)
        from stamina import reskin
        reskin.remember(self)
        self._assemble()
        from stamina import auto_install
        auto_install.bind(self, lambda text, tone: self.set_status(
            text, {"ok": theme.GREEN, "bad": theme.RED}.get(tone, theme.AMBER)))

    def _assemble(self, again: bool = False) -> None:
        """Собрать кабину по настройкам пилота. ``again`` — пересборка в том же окне при
        смене облика (stamina/reskin.py): окно, геометрию и загруженные данные не трогаем."""
        if not again:
            self.store = Store()
        st = self.store.settings
        theme.set_ui_scale(st.get("ui_scale", "M"))
        theme.load_theme(st.get("skin", "spaceship"), apply_ui=False, root=self)
        self.sound = SoundBoard(False if safe_mode.enabled() else bool(st["sound"]), int(st.get("volume", 3)))
        if not again:
            self.translator = None
        self.current: str | None = None
        self._prev_screen: str | None = None
        from stamina.nav_back import BackStack
        self.back_stack = BackStack()
        self._back_restoring = False
        if not again:
            self._last_action = None      # для F5: функция перезапуска
        self.pilot = pilots.active()  # None — режим без экипажа (миграция не удалась)
        self._update_title()
        self._set_icon()
        self.configure(bg=BG)
        from stamina import wheel_router
        wheel_router.install(self)  # колесо под курсором и в classic (Linux: Button-4/5)
        self._apply_geometry(keep=again)
        from stamina import monitors as _mon
        _mon.follow_toplevels(self)   # диалоги едут за окном на другой монитор
        ontop.apply(self, bool(st.get(ontop.KEY, True)))   # «Поверх всех окон»
        # load_class() — только проверка файлов на диске, без import тяжёлых модулей.
        # Import и сборка виджетов — при первом заходе в отсек (фабрика / _ensure_screen).
        self._english_cls = english_hook.load_class()  # вкладка «АНГЛИЙСКИЙ» (stamina/english)
        if self._english_cls is not None:
            self.SCREENS = [s for s in self.SCREENS if s[0] != "settings"] + \
                [(english_hook.KEY, english_hook.TITLE), ("settings", tr_("НАСТРОЙКИ"))]
        self._speed_cls = speedread_hook.load_class()  # вкладка «СКОРОЧТЕНИЕ» (stamina/speedread)
        if self._speed_cls is not None:
            self.SCREENS = [s for s in self.SCREENS if s[0] != "settings"] + \
                [(speedread_hook.KEY, speedread_hook.TITLE), ("settings", tr_("НАСТРОЙКИ"))]
        self._lounge_cls = lounge_hook.load_class()  # вкладка «ОТДЫХ» (комната отдыха)
        if self._lounge_cls is not None:
            self.SCREENS = [s for s in self.SCREENS if s[0] != "settings"] + \
                [(lounge_hook.KEY, lounge_hook.TITLE), ("settings", tr_("НАСТРОЙКИ"))]
        self._radio_cls = radio_hook.load_class()  # вкладка «РАДИОРУБКА»
        if self._radio_cls is not None:
            self.SCREENS = [s for s in self.SCREENS if s[0] != "settings"] + \
                [(radio_hook.KEY, radio_hook.TITLE), ("settings", tr_("НАСТРОЙКИ"))]
        self._comm_cls = comm_hook.load_class()  # вкладка «ЭФИР» — лента сообщений экипажа
        if self._comm_cls is not None:
            self.SCREENS = [s for s in self.SCREENS if s[0] != "settings"] + \
                [(comm_hook.KEY, comm_hook.TITLE), ("settings", tr_("НАСТРОЙКИ"))]
        self._docs_cls = docs_hook.load_class()  # вкладка «ДОКУМЕНТЫ» — тексты и снимки
        if self._docs_cls is not None:
            self.SCREENS = [s for s in self.SCREENS if s[0] != "settings"] + \
                [(docs_hook.KEY, docs_hook.TITLE), ("settings", tr_("НАСТРОЙКИ"))]
        self._orion_cls = orion_hook.load_class()  # вкладка «ОРИОН» — бортовой разум
        if self._orion_cls is not None:
            self.SCREENS = [s for s in self.SCREENS if s[0] != "settings"] + \
                [(orion_hook.KEY, orion_hook.TITLE), ("settings", tr_("НАСТРОЙКИ"))]
        self._lab_cls = lab_hook.load_class()  # вкладка «ЛАБОРАТОРИЯ» — созвездия знаний
        if self._lab_cls is not None:
            self.SCREENS = [s for s in self.SCREENS if s[0] != "settings"] + \
                [(lab_hook.KEY, lab_hook.TITLE), ("settings", tr_("НАСТРОЙКИ"))]
        self._terraformer_cls = terraformer_hook.load_class()  # вкладка «ТЕРРАФОРМЕР»
        if self._terraformer_cls is not None:
            self.SCREENS = [s for s in self.SCREENS if s[0] != "settings"] + \
                [(terraformer_hook.KEY, terraformer_hook.TITLE), ("settings", tr_("НАСТРОЙКИ"))]
        self._languages_cls = languages_hook.load_class()  # отсек «ИНОСТРАННЫЕ ЯЗЫКИ»
        if self._languages_cls is not None:
            self.SCREENS = [s for s in self.SCREENS if s[0] != "settings"] + \
                [(languages_hook.KEY, languages_hook.TITLE), ("settings", tr_("НАСТРОЙКИ"))]
        # Английский только через «Иностранные языки» — убираем из шапки, экран остаётся lazy.
        if self._languages_cls is not None and self._english_cls is not None:
            self.SCREENS = [s for s in self.SCREENS if s[0] != english_hook.KEY]
        # зоны в шапке (как в веб-версии); Миссии/Свой текст/Бортжурнал — подменю Мостика
        loaded = {s[0] for s in self.SCREENS}
        self.SCREENS = [(z, tr_(nav.ZONE_TITLES[z])) for z in nav.zones(loaded)]
        if not again:
            self._last_bridge = "bridge"
            self._fullscreen = False
            self._fs_restore: dict | None = None   # геометрия перед «ЭКРАНОМ» (чтобы вернуться на свой монитор)
        from stamina import alt_ui
        self._layout = alt_ui.layout_of(st)  # вид интерфейса: classic | alt (docs/ALT_UI.md)
        self._build()
        self._start_stall_watch()
        from stamina import tk_gc       # Linux: мусор Tk собираем только в главном потоке
        if tk_gc.install(self):
            self.bind("<Destroy>", lambda e: tk_gc.uninstall() if e.widget is self else None, add="+")
        # Окно не должно быть уже содержимого: иначе шапка, вкладки и клавиатура обрезаны
        self.after(800, self._fit_to_content)
        self._show_when_settled()
        self.bind("<Key>", self._on_key)
        self.bind("<KeyRelease>", self._on_key_up, add="+")   # только для удержания T в АНГЛИЙСКОМ
        # Ctrl+1…9 — прямая привязка. Двухзначные («10», «11», …) набираются
        # последовательно: держим Ctrl и жмём цифры (Tk не биндит Ctrl+10).
        self._hotkey_seq = []          # набранные цифры многоразрядного номера
        self._hotkey_zones = {str(key): name for key, name in nav.zone_hotkeys(
            [n for n, _t in self.SCREENS])}
        for key, name in nav.zone_hotkeys([n for n, _t in self.SCREENS]):
            if len(str(key)) == 1:
                self.bind(f"<Control-Key-{key}>", lambda _e, n=name: self.show_zone(n))
        self.bind("<KeyPress>", self._hotkey_multi, add="+")
        # Home — Орион, Prior (PgUp) — слайды, Next (PgDn) — экран (как на вебе)
        def _all_chrome(e, want: tuple[str, ...]):
            if e.keysym not in want:
                return None
            try:
                if e.widget.winfo_toplevel() is not self:
                    return None
            except tk.TclError:
                return None
            return "break" if self._chrome_hotkey(e) else None
        self.bind_all("<KeyPress-Home>", lambda e: _all_chrome(e, ("Home",)))
        self.bind_all("<KeyPress-Prior>", lambda e: _all_chrome(e, ("Prior",)))
        self.bind_all("<KeyPress-Next>", lambda e: _all_chrome(e, ("Next",)))
        # подвкладки с клавиатуры: Ctrl+Tab / Ctrl+Shift+Tab и Alt+1…9
        self.bind("<Control-Tab>", lambda _e: self.cycle_subtab(1) or "break")
        for seq in ("<Control-Shift-Tab>", "<Control-ISO_Left_Tab>"):
            try:
                self.bind(seq, lambda _e: self.cycle_subtab(-1) or "break")
            except tk.TclError:
                pass
        # подменю Мостика одним нажатием из любой зоны: Ctrl+F1…F5
        for i, (leaf, _tt) in enumerate(nav.BRIDGE_LEAVES, 1):
            self.bind(f"<Control-F{i}>", lambda _e, k=leaf: self.show(k) or "break")
        for i in range(1, 10):
            self.bind(f"<Alt-Key-{i}>", lambda _e, n=i: self.goto_subtab(n - 1) or "break")
        self.bind("<Control-Shift-P>", lambda _e: self.switch_pilot())
        for seq in ontop.HOTKEYS:   # «Поверх всех окон» вкл/выкл
            self.bind(seq, lambda _e: self.toggle_topmost() or "break")
        self.bind("<F5>", lambda _e: self.restart_current())
        self.bind("<F9>", self._on_f9)
        self.bind("<F10>", lambda _e: self.toggle_shell() or "break")
        self.bind("<F1>", lambda _e: self.open_help())
        self.bind("<Shift-F1>", lambda _e: self._guide_help())  # гид читает справку окна вслух
        self.bind("<Button-3>", self._mark_point, add="+")
        self.bind("<FocusOut>", self._on_focus_out)
        self.protocol("WM_DELETE_WINDOW", self._on_close)
        self._clock_tick()
        from stamina import keynav
        keynav.install(self, current_menu=lambda: self.nav_buttons.get(nav.zone_of(self.current) or ""), before_tab=self._tab_typing)
        from stamina.living_space import LivingSpace, DEFAULT_MODE
        self.living = LivingSpace(self, self.content, "off" if safe_mode.enabled() else self.store.settings.get("living_space", DEFAULT_MODE))
        from stamina.idle.overlay import IdleController
        self.idle = IdleController(self)  # слайдшоу простоя — только у скинов со slideshow
        from stamina.guide_idle import GuideController
        self.guide = GuideController(self)
        from stamina.zen import ZenController
        self.zen = ZenController(self)   # минималистичный набор: Ctrl+M / Esc
        from stamina.journal import Sender
        self.journal = Sender(self)      # журнал занятий → общий сервер, когда он доступен
        from stamina.pilot_achievements import Watcher
        self.achievements = Watcher(self, self._new_achievements)
        from stamina import homework
        self.homework = homework.Watcher(self, self._new_homework)
        self.after(200, self.zen.apply)  # бортовой гид: шутки/факты и голосовая справка (офлайн)
        if again:
            self._bootstrapped = True
            self.after(6 * 60 * 60 * 1000, self._check_updates_bg)
        else:
            self.after(60, self._bootstrap)
        self.after(100, self._tick)
        # Кабина создаётся уже после окна входа: Windows не отдаёт ей клавиатуру
        # сама, и «клавиши не работают». Забираем фокус дважды — сразу и чуть позже.
        self.after(120, self._take_focus)
        self.after(900, self._take_focus)

    def _show_when_settled(self) -> None:
        """Показать кабину один раз: после раскладки и подгонки ширины под содержимое."""
        def show() -> None:
            try:
                if self.state() == "withdrawn":
                    self.update_idletasks()
                    self._fit_to_content()
                    self.deiconify()
            except tk.TclError:
                pass
        self.after_idle(show)

    def _take_focus(self) -> None:
        """Сделать окно кабины активным и вернуть клавиатуру пульту.

        Нужно на Windows: система не отдаёт фокус окну после экрана входа.
        На Linux focus_force при нескольких процессах Tk (CI под Xvfb) роняет процесс.
        """
        if sys.platform != "win32":
            return
        try:
            if not self.winfo_exists():
                return
            if str(self.state()) == "withdrawn":
                return
            self.lift()
            # focus_force зовёт XSetInputFocus. В pytest под xvfb это роняет
            # процесс (segfault) на update(), когда окно ещё не на экране.
            # В обычном запуске захват фокуса нужен: Windows сама его не отдаёт.
            if os.environ.get("PYTEST_CURRENT_TEST"):
                self.focus_set()
            else:
                self.focus_force()
        except tk.TclError:
            pass

    def _start_stall_watch(self) -> None:
        """Сторож главного потока: замерло дольше 1.5 с — пишем стек в журнал.

        Замирания зависят от пути входа: через экран логина событий раскладки
        в разы больше. Без журнала причину приходится угадывать, поэтому сторож
        всегда на борту и стоит копейки — один пульс раз в 100 мс.
        """
        import sys
        import threading
        import traceback

        if os.environ.get("STAR_TYPING_NO_STALL_WATCH"):
            return
        pulse = [time.time()]
        stop = threading.Event()
        self._stall_stop = stop
        main_id = threading.main_thread().ident
        folder = os.path.join(os.environ.get("APPDATA") or os.path.expanduser("~"),
                              "Stamina")
        path = os.path.join(folder, "stall.log")

        def beat() -> None:
            if stop.is_set():
                return
            pulse[0] = time.time()
            try:
                self.after(100, beat)
            except tk.TclError:
                pass

        def watch() -> None:
            while not stop.is_set():
                time.sleep(0.1)
                gap = time.time() - pulse[0]
                if gap < 1.5:
                    continue
                frame = sys._current_frames().get(main_id)
                lines = ["--- %.2f c  %s" % (gap, time.strftime("%H:%M:%S"))]
                try:
                    for fs in traceback.extract_stack(frame)[-12:]:
                        lines.append("%s:%s %s" % (os.path.basename(fs.filename),
                                                   fs.lineno, (fs.line or "")[:100]))
                except Exception:  # noqa: BLE001
                    lines.append(tr_("стек не снялся"))
                try:
                    os.makedirs(folder, exist_ok=True)
                    with open(path, "a", encoding="utf-8") as f:
                        f.write("\n".join(lines) + "\n")
                except OSError:
                    pass
                pulse[0] = time.time()

        self.after(200, beat)
        # Окно закрыто — сторож уходит вместе с ним (в тестах окон много: иначе потоки копятся
        # и снимают стек чужого интерпретатора — на Linux это роняло процесс).
        self.bind("<Destroy>", lambda e: stop.set() if e.widget is self else None, add="+")
        threading.Thread(target=watch, daemon=True, name="stall-watch").start()

    def _fit_to_content(self) -> None:
        """Расширить окно до ширины содержимого (в пределах экрана).

        В alt («Пульт-кабина») не нужно: экран прокручивается, ряды кнопок свёрнуты.

        Иначе при крупном интерфейсе шапка и клавиатура не влезают и выглядят
        «сломанными»: текст обрезан, кнопки наезжают.
        """
        if getattr(self, "_layout", "classic") in ("alt", "experienced"):
            return              # оба прокручиваются; «Опытный пилот» здесь сжимался до 1000×600
        try:
            if self.state() == "zoomed":
                return                      # развёрнутое окно уже во весь экран
            req_w = self.winfo_reqwidth()
            cur_w, cur_h = self.winfo_width(), self.winfo_height()
        except tk.TclError:
            return
        from stamina import monitors
        l, t, r, b = monitors.work_area(self)     # монитор, где окно стоит СЕЙЧАС
        sw, sh = r - l, b - t
        # окно шире экрана = обрезанные шапка и клавиатура, поэтому жёсткий предел по экрану
        need = min(req_w + px(8), sw - px(20))
        if need <= cur_w:
            return
        try:
            self.geometry(f"{need}x{min(cur_h, sh - px(60))}"
                          f"+{l + max(0, (sw - need) // 2)}+{max(t, self.winfo_y())}")
        except tk.TclError:
            pass

    # ------------------------------------------------------------------
    def _apply_geometry(self, keep: bool = False) -> None:
        sw, sh = self.winfo_screenwidth(), self.winfo_screenheight()
        from stamina import alt_ui
        if alt_ui.is_alt_like(self.store.settings):
            # «Пульт-кабина» прокручивается: окно можно сузить до 1024×768 и 1280×720 при любом DPI
            self.minsize(min(1000, sw - 40), min(600, sh - 80))
        else:
            self.minsize(min(px(1000), sw - 40), min(px(660), sh - 80))
        if keep:
            return
        geo = self.store.settings.get("geometry") or ""
        if self.pilot is not None:
            geo = pilots.load_app().get("geometry") or geo  # окно — общее для экипажа
        if geo == "zoomed":
            try:
                self.state("zoomed")   # пока окно скрыто: первый показ уже развёрнутый
            except tk.TclError:
                self.after(10, lambda: self.state("zoomed"))
            geo = ""
        if geo:
            try:
                size, x, y = geo.replace("+", " +").split(" ")[0], *geo.split("+")[1:3]
                w, h = (int(v) for v in size.split("x"))
                # сохранённая раскладка годится, только если окно целиком влезает в экран
                from stamina import monitors
                on = monitors.on_some_monitor(int(x) + 100, int(y) + 50)   # второй монитор, x<0
                inside = on if on is not None else (0 <= int(x) < sw - 100 and 0 <= int(y) < sh - 100)
                if inside and px(600) <= w <= sw * 3 and px(400) <= h <= sh * 3:
                    self.geometry(geo)
                    return
            except (ValueError, TypeError):
                pass
        w = min(px(1500), sw - px(20))
        h = min(px(860), sh - px(60))
        self.geometry(f"{w}x{h}+{max(0, (sw - w) // 2)}+{max(0, (sh - h) // 2 - px(20))}")

    def _build(self) -> None:
        # Рама: классическая шапка или «Пульт-кабина» (stamina/alt_ui.py). Экраны,
        # статус-строка и горячие клавиши — общие для обоих видов.
        from stamina import alt_ui
        lay = getattr(self, "_layout", "classic")
        if lay == "experienced":
            from stamina.ui.experienced import build_chrome as build_experienced
            host = build_experienced(self)
            self._content_host = getattr(self, "_xp_body", host)
        elif lay == "alt":
            host = alt_ui.build_chrome(self)
            self._content_host = getattr(self, "_alt_body", None)
        else:
            self._content_host = None
            host = self._build_classic_chrome()
        self._build_body(host)

    def _build_classic_chrome(self):
        """Классическая рама. Меню отсеков — отдельной полосой там, где его держит мир скина:
        сверху, столбцом слева или снизу (``kit.nav``). В общей строке с приборами шапки
        из десяти отсеков было видно два. Возвращает рамку для области экранов."""
        from stamina import alt_ui, skinkit, tips
        side = self._nav_side = skinkit.get("nav")
        top = self._head = tk.Frame(self, bg=BG)
        top.pack(fill=tk.X, padx=px(10), pady=(px(6), 0))
        self._compact = True
        logo = tk.Canvas(top, bg=BG, highlightthickness=0, width=px(44), height=px(40))
        logo.pack(side=tk.LEFT)
        self._draw_logo(logo, text=False)
        self.btn_nav = HudButton(top, "☰", self.toggle_nav, height=30, font_size=10, width=36)
        self.btn_nav.pack(side=tk.LEFT, padx=(px(2), px(6)))
        tips.attach(self.btn_nav, lambda: tr_("Меню отсеков: развернуть или свернуть · F8"))
        right = tk.Frame(top, bg=BG)
        right.pack(side=tk.RIGHT)
        self.clock = tk.Label(right, text="", bg=BG, fg=CYAN, font=theme.font(14, True, mono=True))
        self.clock.pack(side=tk.RIGHT, padx=(px(10), 0))
        if self.pilot is not None:
            from stamina import comm_mini
            comm_mini.add_button(self, right, height=30)
        self.rank_label = tk.Canvas(right, bg=BG, highlightthickness=0, height=px(42), width=px(156), cursor="hand2")
        self.rank_label.pack(side=tk.RIGHT, padx=px(6))
        self.rank_label.bind("<Button-1>", lambda _e: self.pilot_menu())
        # Редкие команды — под одной кнопкой; сами кнопки живут скрытыми: их состояние
        # (звук, полный экран) показывает список, а клавиши у них те же.
        self.btn_more = HudButton(right, "⋯", self._more_menu, height=30, font_size=11, width=38, color=AMBER)
        self.btn_more.pack(side=tk.RIGHT, padx=px(3))
        tips.attach(self.btn_more, lambda: tr_("Справка, слайды, полный экран, звук"))
        tools = self._tools = tk.Frame(right, bg=BG)
        self.btn_help = HudButton(tools, "?", self.open_help, width=36)
        self.btn_slides = HudButton(tools, tr_("СЛАЙДЫ"), lambda: self.idle.open(), width=86)
        self.btn_screen = HudButton(tools, tr_("⛶ ЭКРАН"), self.toggle_fullscreen, width=96)
        self.btn_sound = HudButton(tools, "♪", self.toggle_sound, width=38)
        # Орион на десктопе: кнопка открывает зону «ОРИОН» и включает микрофон, хоткей Home
        self.btn_orion = HudButton(right, tr_("ОРИОН"), self._call_orion, height=30, font_size=9,
                                   width=78, color=GREEN)
        self.btn_orion.pack(side=tk.RIGHT, padx=px(3))
        # строка пути «МОСТИК › БОРТЖУРНАЛ» и список экранов Мостика — тоже в шапке
        self.crumbs = tk.Frame(top, bg=BG)
        self.crumbs.pack(side=tk.LEFT)
        self.crumb_path = tk.Frame(self.crumbs, bg=BG)
        self.crumb_path.pack(side=tk.LEFT)
        self.subnav = tk.Frame(self.crumbs, bg=BG)
        self.subnav.pack(side=tk.LEFT, padx=(px(8), 0))
        self.btn_leaf = HudButton(self.subnav, alt_ui.overview_label(), self._leaf_menu, height=28, font_size=8,
                                  color=AMBER)
        self.btn_leaf.pack(side=tk.LEFT)
        self.btn_leaf.nav_menu = True
        self.subnav_buttons: dict[str, HudButton] = {}
        for i, (key, title) in enumerate(nav.BRIDGE_LEAVES, 1):
            self.subnav_buttons[key] = HudButton(self.subnav, f"{tr_(title)} · Ctrl+F{i}",
                                                 lambda k=key: self.show(k), height=26, font_size=8)

        host = self
        if side == "left":
            host = tk.Frame(self, bg=BG)
            host.pack(fill=tk.BOTH, expand=True, pady=(px(2), 0))
            self.nav_strip = NavColumn(host)
            self.nav_strip.pack(side=tk.LEFT, fill=tk.Y, padx=(px(10), 0), pady=(px(2), px(6)))
            page = tk.Frame(host, bg=BG)
            page.pack(side=tk.LEFT, fill=tk.BOTH, expand=True)
            self._content_host, host = host, page
        else:
            # ряд сам прокручивается колёсиком, если окно уже ряда кнопок
            self.nav_strip = HScrollStrip(self, height=34, bg=BG)
            self.nav_strip.bind("<Configure>", lambda e: self._fit_nav(int(e.width)), add="+")
        self.nav_buttons: dict[str, HudButton] = {}
        prof = alt_ui.profile_id(theme.theme_id())
        zones = [n for n, _t in self.SCREENS]
        for name, title in self.SCREENS:
            b = HudButton(self.nav_strip.inner, f"{title}", lambda n=name: self.show_zone(n), height=32, font_size=8)
            b.nav_title, b.nav_glyph = f"{title}", alt_ui.glyph(prof, name)
            # подпись нужна только значку: у развёрнутого меню названия и так на кнопках
            tips.attach(b, lambda n=name, t=title: tips.zone_caption(t, n, zones) if self._nav_collapsed else "",
                        "right" if side == "left" else "below")
            if name == "bridge":
                b.bind("<Button-3>", lambda _e: self.bridge_menu())
            if side == "left":
                b.pack(side=tk.TOP, pady=px(1.5))
            else:
                b.pack(side=tk.LEFT, padx=px(1))
            b.nav_menu = True
            self.nav_buttons[name] = b
            self.nav_strip.wire(b)

        # мини-приёмник — в свободной середине шапки
        self._radio_mini = None
        self._mini_row = tk.Frame(top, bg=BG)
        self._mini_row.pack(side=tk.RIGHT, padx=px(4))
        try:
            from stamina.radio.minibark import RadioMiniBar
            self._radio_mini = RadioMiniBar(self._mini_row, self)
        except Exception:  # noqa: BLE001
            self._radio_mini = None
        self.bind("<F8>", lambda _e: self.toggle_nav() or "break")
        self.toggle_nav(bool(self.store.settings.get("nav_collapsed", True)), save=False)
        self.after_idle(self.nav_strip._sync)
        return host

    def toggle_nav(self, collapsed: bool | None = None, save: bool = True) -> None:
        """F8: меню отсеков значками внутри шапки (место отдано работе) или полосой с подписями."""
        if collapsed is None:
            collapsed = not self._nav_collapsed
        self._nav_collapsed = collapsed
        self._nav_pad = None
        left = self._nav_side == "left"
        for b in self.nav_buttons.values():
            b._font = theme.font(11 if collapsed else 8, True)
            b.align = "w" if left and not collapsed else "center"
            b.set_text(b.nav_glyph if collapsed else b.nav_title)
            if collapsed or left:
                b.configure(width=px(30 if collapsed else NavColumn.WIDTH))
        if not left:
            strip = self.nav_strip
            strip.pack_forget()
            if collapsed:                 # родитель ряда — окно, поэтому он ложится и в шапку
                strip.pack(in_=self._head, side=tk.LEFT, fill=tk.X, expand=True, padx=(px(10), px(4)))
            elif self._nav_side == "bottom":
                strip.pack(side=tk.BOTTOM, fill=tk.X, padx=px(10), pady=(0, px(4)), before=self._head)
            else:
                strip.pack(fill=tk.X, padx=px(10), pady=(px(2), 0), after=self._head)
            strip.lift()
            strip.canvas.xview_moveto(0)
        self.btn_nav.set_active(not collapsed)
        self.store.settings["nav_collapsed"] = collapsed
        if save:
            self.store.save_settings()

    def _drop(self, anchor, entries) -> None:
        from stamina import alt_ui
        alt_ui.DropList(anchor, entries, lambda b: b.invoke(), alt_ui.profile_id(theme.theme_id()))

    def _leaf_menu(self) -> None:
        self._drop(self.btn_leaf, [(b._text, b, key == self.current, True) for key, b in self.subnav_buttons.items()])

    def _more_menu(self) -> None:
        sound = bool(self.store.settings["sound"])
        self._drop(self.btn_more, [
            (tr_("? СПРАВКА") + " · F1", self.btn_help, False, True),
            (tr_("СЛАЙДЫ") + " · PgUp", self.btn_slides, False, True),
            (tr_("⛶ ЭКРАН") + " · PgDn", self.btn_screen, bool(self._fullscreen), True),
            ((tr_("♪ ЗВУК ВКЛ") if sound else tr_("♪ ЗВУК ВЫКЛ")) + " · F9", self.btn_sound, sound, True)])

    def _fit_nav(self, width: int) -> None:
        """Все отсеки на виду: в узком окне поля кнопок меню сжимаются, а не уезжают за край."""
        from stamina.hud import _measure_px
        bs = list(self.nav_buttons.values())
        if width < 10 or not bs or self._nav_collapsed:
            return
        for b in bs:
            b._font = theme.font(8, True)
        texts = [_measure_px(b._font, b._text) for b in bs]
        pad = (width - sum(texts)) // len(bs) - 2 * px(2)
        if pad < px(15):
            small = theme.font(7, True)          # подписи целиком важнее крупного шрифта
            for b in bs:
                b._font = small
            texts = [_measure_px(small, b._text) for b in bs]
            pad = (width - sum(texts)) // len(bs) - 2 * px(2)
        pad = max(px(15), min(px(30), pad))
        if pad != getattr(self, "_nav_pad", None):
            self._nav_pad = pad
            for b, w in zip(bs, texts):
                b.configure(width=w + pad)

    def _build_body(self, host) -> None:
        """Область экранов и статус-строка (общая часть обоих видов)."""
        from stamina import alt_ui
        if self._layout in ("alt", "experienced"):
            # alt/experienced: экраны лежат в окне с прокруткой — ничего не обрезается на 1024×768
            self.content = alt_ui.make_content(self, host)
        else:
            self.content = tk.Frame(host, bg=BG)
            self.content.pack(fill=tk.BOTH, expand=True)
        self.content.grid_rowconfigure(0, weight=1)
        self.content.grid_columnconfigure(0, weight=1)
        # Экран не должен «растягивать» окно под себя: все экраны лежат в одной ячейке,
        # и самый широкий из них (например, «Скорочтение», 2601 px) задавал ширину
        # всему окну. Из-за этого шапка и клавиатура уезжали за край, а Tk бесконечно
        # пересчитывал раскладку — окно уходило в 100 % CPU и не отвечало.
        self.content.grid_propagate(False)

        status = tk.Frame(self, bg=blend(BG, CYAN, 0.04))
        status.pack(fill=tk.X, side=tk.BOTTOM, before=self._content_host or self.content)  # статус-строка не выдавливается контентом
        self.status_dot = tk.Label(status, text="●", bg=status["bg"], fg=GREEN, font=theme.font(9))
        self.status_dot.pack(side=tk.LEFT, padx=(px(10), px(4)))
        self.status = tk.Label(status, text=tr_("ВСЕ СИСТЕМЫ В НОРМЕ"), bg=status["bg"], fg=MUTED,
                               font=theme.font(8, True))
        self.status.pack(side=tk.LEFT)
        # Компактный индикатор связи с агентом Ориона (зеркало вкладки АГЕНТЫ).
        from stamina import orion_link
        self._orion_link_ind = orion_link.LinkIndicator(
            status, compact=True, bg=status["bg"],
            on_click=self.show_orion_agents)
        self._orion_link_ind.pack(side=tk.LEFT, padx=(px(12), px(4)))
        self._orion_link_name = tk.Label(status, text="", bg=status["bg"], fg=MUTED,
                                         font=theme.font(8, True), cursor="hand2")
        self._orion_link_name.pack(side=tk.LEFT)
        self._orion_link_name.bind("<Button-1>", lambda _e: self.show_orion_agents())
        # Ctrl+1…N без FIXED_HOTKEYS (lab=0 и т.п.), иначе подсказка врёт про число зон
        _n_zones = min(9, sum(1 for s_ in self.SCREENS if s_[0] not in nav.FIXED_HOTKEYS))
        self._status_hint = tk.Label(
            status,
            text=(alt_ui.status_hint(_n_zones) if self._layout in ("alt", "experienced")
                  else tr_("F1 справка · F5 заново · Esc/Del пауза · Home Орион · PgUp слайды · PgDn экран · Ctrl+1…{0}").format(_n_zones)),
            bg=status["bg"], fg=MUTED, font=theme.font(8), anchor="w")
        self._status_hint.pack(side=tk.RIGHT, padx=px(10))
        if self._layout == "experienced":
            status.pack_forget()       # пустой вид: только фото, чёрточки и радио
        self._start_orion_link_watcher()

        self.screens = {
            "bridge": Bridge(self.content, self),
            "missions": MissionsScreen(self.content, self),
            "cargo": CargoScreen(self.content, self),
            "log": LogScreen(self.content, self),
            "settings": SettingsScreen(self.content, self),
            "bridge_settings": BridgeSettingsScreen(self.content, self),
            "help": HelpScreen(self.content, self),
            "honor": self._make_honor(),
            "achievements": AchievementsScreen(self.content, self),
            "homework": HomeworkScreen(self.content, self),
        }
        # Тяжёлые отсеки собираем только по требованию (show / _ensure_screen).
        # Фоновый _build_pending больше не гоняет все фабрики — иначе RSS и CPU
        # растут, пока пилот ещё на мостике (см. docs/perf/LAZY_COMPARTMENTS.md).
        self._factories: dict[str, object] = {}
        self._lazy(english_hook, self._english_cls)
        self._lazy(speedread_hook, self._speed_cls)
        self._lazy(lounge_hook, self._lounge_cls)
        self._lazy(radio_hook, self._radio_cls)
        self._lazy(comm_hook, self._comm_cls)
        self._lazy(docs_hook, self._docs_cls)
        self._lazy(orion_hook, self._orion_cls)
        self._lazy(lab_hook, self._lab_cls)
        self._lazy(terraformer_hook, self._terraformer_cls)
        self._lazy(languages_hook, self._languages_cls)
        for scr in self.screens.values():
            scr.grid(row=0, column=0, sticky="nsew")
        # Сразу оставляем в раскладке один экран: невидимые Tk всё равно перерисовывает,
        # а внутри них большие тексты — окно уходило в 100 % CPU (см. _only_screen).
        self._only_screen(self.current or "bridge")
        self.update_rank()
        self._update_sound_button()
        self.update_comm_badge()
        self.after(20_000, self._ask_comm)
        self.after(2500, self._restore_mini_chat)

    def _set_icon(self) -> None:
        """Иконка окна и панели задач: звезда в шестиграннике (stamina/assets)."""
        assets = Path(__file__).resolve().parent / "assets"
        try:
            self._icon_img = tk.PhotoImage(file=str(assets / "star_typing_64.png"))
            self.iconphoto(True, self._icon_img)
        except tk.TclError:
            pass
        ico = assets / "star_typing.ico"
        if ico.exists() and self.tk.call("tk", "windowingsystem") == "win32":
            try:
                self.iconbitmap(default=str(ico))
            except tk.TclError:
                pass

    def _draw_logo(self, c: tk.Canvas, text: bool = True) -> None:
        cx, cy, r = px(22), px(22), px(17)
        import math
        pts = []
        for i in range(6):
            a = math.radians(60 * i + 30)
            pts += [cx + r * math.cos(a), cy + r * math.sin(a)]
        c.create_polygon(pts, fill=blend(BG, CYAN, 0.15), outline=CYAN, width=2)
        star = []
        for i in range(10):
            a = math.radians(-90 + 36 * i)
            rr = r * (0.62 if i % 2 == 0 else 0.26)
            star += [cx + rr * math.cos(a), cy + px(1) + rr * math.sin(a)]
        c.create_polygon(star, fill=AMBER, outline="")
        if not text:
            return
        compact = getattr(self, "_compact", False)
        from stamina.hud import _measure_px
        need = px(52) + max(_measure_px(theme.font(14 if compact else 17, True), "STAR TYPING"),
                            _measure_px(theme.font(7, True), tr_("ПУЛЬТ ПИЛОТА")))
        if need > int(c.cget("width")):      # шрифт скина шире: название не обрезаем
            c.configure(width=need)
        c.create_text(px(48), px(15), text="STAR TYPING", anchor="w", fill=TEXT,
                      font=theme.font(14 if compact else 17, True))
        c.create_text(px(49), px(35), text=tr_("ПУЛЬТ ПИЛОТА") if compact else tr_("ПУЛЬТ ПИЛОТА · ТРЕНАЖЁР ПЕЧАТИ"),
                      anchor="w", fill=MUTED, font=theme.font(7, True))

    def _draw_line(self, c: tk.Canvas) -> None:
        c.delete("all")
        w = c.winfo_width()
        c.create_line(0, px(3), w, px(3), fill=LINE)
        c.create_line(0, px(3), px(260), px(3), fill=CYAN, width=2)
        c.create_line(w - px(160), px(3), w, px(3), fill=AMBER, width=2)
        for i in range(12):
            x = px(280) + i * px(10)
            c.create_line(x, px(1), x + px(5), px(1), fill=CYAN_DIM, width=2)

    # ------------------------------------------------------------------
    def _guide_help(self):
        guide = getattr(self, "guide", None)
        if guide is not None:
            guide.speak_help()
        return "break"

    def open_help(self) -> None:
        """F1 / «?»: модалка «как работает эта страница»; полная инструкция — из модалки.

        Экран может перехватить F1 своим on_help() → True (тренажёр в комнате отдыха)."""
        scr = (getattr(self, "screens", None) or {}).get(getattr(self, "current", None))
        handler = getattr(scr, "on_help", None)
        if callable(handler):
            try:
                if handler():
                    return
            except Exception:  # noqa: BLE001
                pass
        from stamina.page_help import open_page_help
        open_page_help(self)

    # ------------------------------------------------------------------
    def _lazy(self, hook, available) -> None:
        """Запомнить фабрику отсека. Import модуля — внутри hook.create при первом заходе."""
        if available is None:
            return

        def build(hook=hook, available=available):
            return hook.create(available, self.content, self)

        self._factories[hook.KEY] = build

    def _ensure_screen(self, name: str):
        """Вернуть экран, собрав его по требованию (отложенная сборка)."""
        scr = self.screens.get(name)
        if scr is not None:
            return scr
        build = self._factories.pop(name, None)
        if build is None:
            return None
        scr = build()
        if scr is None:
            self._drop_zone(name)
            return None
        self.screens[name] = scr
        scr.grid(row=0, column=0, sticky="nsew")
        if name != self.current:
            scr.grid_remove()
        return scr

    def _drop_zone(self, name: str) -> None:
        """Отсек не собрался (не установлен модуль) — убрать его из навигации."""
        self.SCREENS = [s for s in self.SCREENS if s[0] != name]
        btn = self.nav_buttons.pop(name, None)
        if btn is not None:
            try:
                btn.destroy()
            except tk.TclError:
                pass

    def _build_pending(self) -> None:
        """Раньше собирал все lazy-отсеки в фоне. Теперь no-op: только по show/_ensure_screen.

        Метод оставлен: тесты и утилиты могут вызывать его явно; поведение как у safe mode.
        """
        return

    def _only_screen(self, name: str) -> None:
        """Оставить в раскладке только текущий экран.

        Все экраны лежали друг на друге в одной ячейке, и Tk перерисовывал их все —
        включая невидимые, а внутри них большие тексты (книга в «Скорочтении», лента
        Ориона). Из-за этого главный поток уходил в 100 % CPU, окно вставало и кнопки
        не нажимались. Замер: с убранными невидимыми экранами 1.25 с CPU за 5 с вместо 5.
        """
        for key, scr in (getattr(self, "screens", None) or {}).items():
            try:
                # Признак именно «лежит в раскладке» (grid), а не «виден на экране»:
                # на старте окно ещё не отрисовано, winfo_ismapped() = 0 у всех,
                # и лишние экраны оставались в раскладке — окно уходило в 100 % CPU.
                if key == name:
                    if scr.winfo_manager() != "grid":
                        scr.grid(row=0, column=0, sticky="nsew")
                elif scr.winfo_manager() == "grid":
                    scr.grid_remove()
            except tk.TclError:
                pass


    def _zen_target_for(self, screen_name: str | None):
        """Виджет, где работает общий зенид (стройка и Ether по-прежнему вне)."""
        # Мостик больше не участвует в общем зениде: его кнопка убрана, а
        # Ctrl+O на тренировке не должен прятать приборы и клавиатуру.
        if screen_name in (None, "bridge", "settings", "bridge_settings", "ether"):
            return None
        scr = self.screens.get(screen_name)
        if scr is None:
            return None
        target = getattr(scr, "zen_target", None)
        if callable(target):
            return target()
        if screen_name == lounge_hook.KEY:
            return getattr(scr, "game", None) or scr
        return scr

    def _zen_target(self):
        # В «Опытном пилоте» зенид относится к рабочему окну целиком: все
        # отсеки открываются одним и тем же полноэкранным режимом.
        # Но мостик — исключение: там Esc ставит полёт на паузу, как в обычном
        # виде. Иначе зенид съедал одиночный Esc (нужно было два нажатия).
        if getattr(self, "_layout", None) == "experienced":
            if getattr(self, "current", None) == "bridge":
                return None
            work = getattr(self, "_xp_work", None)
            if work is not None:
                return work
        return Cockpit._zen_target_for(self, getattr(self, "current", None))

    def _exit_screen_focus(self, screen_name: str | None) -> None:
        """Снять фокус-режим текущего отсека и восстановить шапку."""
        if not screen_name:
            return
        from stamina import zen_mode
        zen_mode.exit_zen(self._zen_target_for(screen_name))
        scr = self.screens.get(screen_name)
        if scr is None:
            return
        if getattr(scr, "focus_active", lambda: False)():
            if hasattr(scr, "pages"):
                page = scr.pages.get(getattr(scr, "current", None))
                if page is not None and hasattr(page, "toggle_focus"):
                    try:
                        page.toggle_focus(False, remember=False)
                    except TypeError:
                        page.toggle_focus(False)
                    return
            if hasattr(scr, "toggle_focus"):
                try:
                    scr.toggle_focus(False, remember=False)
                except TypeError:
                    scr.toggle_focus(False)
                return
        if getattr(scr, "in_focus", lambda: False)():
            try:
                scr.toggle_focus(False, remember=False)
            except TypeError:
                scr.toggle_focus(False)

    def _in_grammar_context(self) -> bool:
        """Грамматика на экране: в опытном виде Esc не должен закрывать отсек."""
        scr = self.screens.get(getattr(self, "current", None))
        if scr is None:
            return False
        return bool(getattr(scr, "current", None) == "grammar"
                    or getattr(scr, "current_page", None) == "grammar")

    def _grammar_back(self) -> bool:
        """Шаг назад внутри грамматики (родной отсек en или общая страница языков)."""
        scr = self.screens.get(getattr(self, "current", None))
        if scr is None or not self._in_grammar_context():
            return False
        back = getattr(scr, "handle_back", None)
        return bool(callable(back) and back())

    def _handle_focus_escape(self) -> bool:
        """Esc в зениде: общий двойной Esc для всех экранов."""
        from stamina import zen_mode
        target = self._zen_target()
        if target is not None and zen_mode.is_active(target):
            return zen_mode.handle_escape(target)
        scr = self.screens.get(self.current)
        if scr is None:
            return False
        if self.current == english_hook.KEY and getattr(scr, "focus_active", lambda: False)():
            page = scr.pages.get(scr.current) if hasattr(scr, "pages") else None
            if page is not None and hasattr(page, "handle_focus_escape"):
                return bool(page.handle_focus_escape())
            if page is not None and hasattr(page, "toggle_focus"):
                page.toggle_focus(False)
                return True
        if self.current == languages_hook.KEY and getattr(scr, "focus_active", lambda: False)():
            if hasattr(scr, "handle_focus_escape"):
                return bool(scr.handle_focus_escape())
            if hasattr(scr, "toggle_focus"):
                scr.toggle_focus(False)
                return True
        if self.current == docs_hook.KEY and getattr(scr, "in_focus", lambda: False)():
            scr.toggle_focus(False)
            return True
        # Кнопка «⛶ ЗЕНИД» на мостике включает зенид САМОГО экрана, а не рабочего
        # окна опытного вида. Двойной Esc должен снять его, не закрывая отсек —
        # иначе остаётся чёрный экран с включённым зенидом без хрома.
        zen_fn = getattr(scr, "zen_target", None)
        if callable(zen_fn):
            zt = zen_fn()
            if zt is not None and zen_mode.is_active(zt):
                zen_mode.handle_escape(zt)
                return True
        return False

    def _vim_trainer_owner(self, e: tk.Event):
        """Активный VIM-тренажёр забирает Esc у всех глобальных слоёв.

        Внутри урока Esc — это переключатель режимов VIM, а не выход из ЭКРАНа
        и не первый тап двойного Esc зенида. Забираем клавишу в ЛЮБОМ режиме:
        иначе deux Esc всё равно вынесли бы игрока из тренажёра в лобби/зенид.
        """
        ks = (getattr(e, "keysym", "") or "").lower()
        if ks not in ("escape", "esc") and int(getattr(e, "keycode", 0) or 0) != 27:
            return None
        if getattr(self, "current", None) != lounge_hook.KEY:
            return None
        scr = self.screens.get(lounge_hook.KEY)
        game = getattr(scr, "game", None)
        if game is None or getattr(game, "game_id", None) != "vim_trainer":
            return None
        if getattr(game, "state", None) is None:
            return None
        return game if callable(getattr(game, "on_key", None)) else None

    def show(self, name: str) -> None:
        if name == self.current:
            self._only_screen(name)      # экран уже открыт — просто убираем чужие
            return
        # Смена отсека: выйти из фокуса/зенида, иначе шапка останется скрытой
        self._exit_screen_focus(self.current)
        bridge: Bridge = self.screens["bridge"]
        if self.current == "bridge" and bridge.state in ("run", "ready") and name != "bridge":
            bridge.pause(tr_("Пауза — вы перешли в другой раздел"))
        if self.current == speedread_hook.KEY and name != self.current:
            try:
                self.screens[speedread_hook.KEY].on_leave()
            except Exception:  # noqa: BLE001
                pass
        if self.current == lounge_hook.KEY and name != self.current:
            try:
                self.screens[lounge_hook.KEY].on_leave()
            except Exception:  # noqa: BLE001
                pass
        if self.current == radio_hook.KEY and name != self.current:
            try:
                self.screens[radio_hook.KEY].on_leave()
            except Exception:  # noqa: BLE001
                pass
        if name == "honor" and self.current != "honor":
            try:
                from stamina.pilot_stats import summary
                self.store.save_stats()
                if self.pilot is not None:
                    pilots.update_pilot(self.pilot["id"], summary=summary(self.pilot["id"]))
            except Exception:  # noqa: BLE001
                pass
        # куда вернуться (Бортжурнал) и откуда пилот позвал Ориона — прежний раздел
        self._prev_screen = self.current
        self.current = name
        scr = self._ensure_screen(name)
        if scr is None:
            self.current = self._prev_screen
            return
        self._only_screen(name)          # невидимые экраны не рисуем (см. _only_screen)
        scr.tkraise()
        if hasattr(scr, "refresh"):
            scr.refresh()
        if hasattr(self, "living"):
            self.after(30, lambda s_=scr: self.current_screen_is(s_) and self.living.attach(s_))
        zone = nav.zone_of(name)
        if zone == "bridge":
            self._last_bridge = name
        for n, b in self.nav_buttons.items():
            b.set_active(n == zone)
        self._update_crumbs()
        self.update_comm_badge()
        self.btn_help.set_active(False)
        if getattr(self, "zen", None) is not None:
            self.zen.apply()             # дзен-режим виден только на «Полёте»
        if name == "cargo":
            scr.text.focus_set()
            scr.refresh_resume()
        elif name == comm_hook.KEY and hasattr(scr, "focus_input"):
            scr.focus_input()
        elif name == docs_hook.KEY and hasattr(scr, "focus_input"):
            scr.focus_input()
        elif name == orion_hook.KEY and hasattr(scr, "focus_input"):
            scr.focus_input()
            if hasattr(scr, "on_show"):
                scr.on_show()
        else:
            # Орион — гид: при входе в любой отсек рассказывает что происходит
            orion_scr = self.screens.get(orion_hook.KEY)
            if orion_scr is not None and hasattr(orion_scr, "on_zone_enter"):
                zone = nav.zone_of(name)
                sub = ""
                scr_obj = self.screens.get(name)
                if scr_obj is not None and hasattr(scr_obj, "current_tab"):
                    titles = dict(getattr(scr_obj, "TABS", ()))
                    sub = titles.get(scr_obj.current_tab, "")
                orion_scr.on_zone_enter(zone or name, sub)
            self.focus_set()
        self.record_place()

    def record_place(self) -> None:
        """Запомнить текущий отсек в истории Backspace (не во время go_back)."""
        if getattr(self, "_back_restoring", False):
            return
        if getattr(self, "_xp_side", None) is not None:
            from stamina.ui import experienced
            experienced.sync_leaf(self)
        stack = getattr(self, "back_stack", None)
        if stack is None:
            return
        place = self.snapshot_place()
        if place is not None:
            stack.arrive(place)

    def snapshot_place(self):
        from stamina.nav_back import snapshot_screen

        name = self.current
        if not name:
            return None
        screens = getattr(self, "screens", None) or {}
        return snapshot_screen(name, screens.get(name))

    def restore_place(self, place) -> None:
        self._back_restoring = True
        try:
            if self.current != place.screen:
                self.show(place.screen)
            if self.current != place.screen:
                return
            scr = self.screens.get(place.screen)
            rest = getattr(scr, "restore_place", None)
            if callable(rest):
                rest(place)
            else:
                show_tab = getattr(scr, "show_tab", None)
                if callable(show_tab) and place.sub:
                    show_tab(place.sub)
            if getattr(self, "back_stack", None) is not None:
                self.back_stack.here = place
        finally:
            self._back_restoring = False

    def go_back(self, event=None) -> bool:
        """Backspace: сначала закрыть подпанель, иначе предыдущий экран. На корне — ничего."""
        from stamina.nav_back import backspace_edits_text

        if event is not None and backspace_edits_text(self, event):
            return False
        scr = self.screens.get(self.current) if hasattr(self, "screens") else None
        handle = getattr(scr, "handle_back", None)
        if callable(handle) and handle():
            return True
        if event is not None:
            widget = getattr(event, "widget", None)
            try:
                top = widget.winfo_toplevel() if widget is not None else None
                if top is not None and top is not self:
                    return False
            except tk.TclError:
                pass
        stack = getattr(self, "back_stack", None)
        if stack is None:
            return False
        place = stack.back()
        if place is None:
            return False
        self.restore_place(place)
        return True

    def update_comm_badge(self) -> None:
        """Эфир: если есть непрочитанные сообщения, кнопка раздела подсвечена янтарным."""
        b = self.nav_buttons.get(comm_hook.KEY)
        if b is None:
            return
        try:
            n = 0 if self.current == comm_hook.KEY else (
                comm.unread((self.pilot or {}).get("id", "")) + self.comm_online_unread)
        except Exception:  # noqa: BLE001
            n = 0
        b.set_color(AMBER if n else CYAN)

    def comm_counts(self, unread: int, dm: int) -> None:
        """Счётчики сервера: кнопка «ЭФИР» и кнопка окна личной переписки."""
        self.comm_online_unread, self.comm_dm_unread = unread, dm
        self.update_comm_badge()
        if self.btn_chat is not None and self.btn_chat.winfo_exists():
            self.btn_chat.set_color(AMBER if dm else CYAN)

    def open_mini_chat(self, room: int = 0) -> None:
        """Личная переписка в окне: не закрывается при переходе между отсеками."""
        from stamina import comm_mini
        if self.mini_chat is None or not self.mini_chat.winfo_exists():
            self.mini_chat = comm_mini.MiniChat(self, room)
        else:
            if room:
                self.mini_chat.chat.open_room(room)
            self.mini_chat.lift()

    def toggle_mini_chat(self) -> None:
        if self.mini_chat is not None and self.mini_chat.winfo_exists():
            self.mini_chat.close()
        else:
            self.open_mini_chat()
            self.mini_chat.chat.focus_input()

    def _restore_mini_chat(self) -> None:
        saved = self.store.settings.get("comm_mini")
        if self.pilot is not None and self.mini_chat is None and isinstance(saved, dict) and saved.get("open"):
            self.open_mini_chat()

    def _ask_comm(self) -> None:
        """Раз в минуту: есть ли новое в общем чате. Кто его не открывал, в сеть не ходит."""
        self.after(60_000, self._ask_comm)
        from stamina import comm_net
        from stamina.mobile_module import service
        cur = service.SyncService.pilot()
        if cur is None or self.current == comm_hook.KEY or not comm_net.used_before(cur[1]):
            return
        if getattr(self, "_comm_client", None) is None:
            self._comm_client = comm_net.Client(self)

        def done(got, exc) -> None:
            if exc is None and self.current != comm_hook.KEY:
                self.comm_counts(*got)

        service.run(self, lambda: comm_net.unread_online(self._comm_client), done)

    def show_zone(self, zone: str) -> None:
        """Кнопка зоны в шапке / Ctrl+1…9. Мостик из другой зоны — туда, где были в нём последний раз."""
        if zone == "bridge":
            in_bridge = nav.zone_of(self.current) == "bridge"
            self.show("bridge" if in_bridge else (self._last_bridge or "bridge"))
        else:
            self.show(zone)

    def subtabs(self):
        """Подвкладки текущего экрана: (ключи, текущий, показать) — для Ctrl+Tab и Alt+1…9.

        Экран со своими вкладками (НАСТРОЙКИ, НАСТРОЙКИ МОСТИКА) — его вкладки,
        иначе в зоне Мостика — подменю Мостика."""
        scr = self.screens.get(self.current)
        if scr is not None and hasattr(scr, "tab_keys") and hasattr(scr, "show_tab"):
            return scr.tab_keys(), scr.current_tab, scr.show_tab
        if nav.zone_of(self.current) == "bridge":
            return [k for k, _ in nav.BRIDGE_LEAVES], self.current, self.show
        return None

    def cycle_subtab(self, step: int) -> None:
        st = self.subtabs()
        if not st:
            return
        keys, cur, show = st
        i = keys.index(cur) if cur in keys else -step
        show(keys[(i + step) % len(keys)])

    def goto_subtab(self, idx: int) -> None:
        st = self.subtabs()
        if st and 0 <= idx < len(st[0]):
            st[2](st[0][idx])

    def bridge_menu(self) -> None:
        """Правый клик по «МОСТИК» — выпадающее подменю."""
        m = tk.Menu(self, tearoff=0, bg=PANEL, fg=TEXT, activebackground=blend(PANEL, AMBER, 0.2),
                    activeforeground=TEXT, font=theme.font(10, True))
        for key, title in nav.BRIDGE_LEAVES:
            m.add_command(label=tr_(title), command=lambda k=key: self.show(k))
        b = self.nav_buttons["bridge"]
        m.tk_popup(b.winfo_rootx(), b.winfo_rooty() + b.winfo_height())

    def _update_crumbs(self) -> None:
        for w in self.crumb_path.winfo_children():
            w.destroy()
        segs = nav.path(self.current)
        for i, (label, target) in enumerate(segs):
            last = i == len(segs) - 1
            if i:
                tk.Label(self.crumb_path, text="›", bg=BG, fg=MUTED,
                         font=theme.font(10, True)).pack(side=tk.LEFT, padx=px(4))
            lb = tk.Label(self.crumb_path, text=label, bg=BG, fg=AMBER if last else CYAN,
                          font=theme.font(9, True, mono=False), cursor="arrow" if last else "hand2")
            lb.pack(side=tk.LEFT)
            if not last:
                lb.bind("<Button-1>", lambda _e, tg=target: self.show(tg))
                lb.bind("<Enter>", lambda _e, w=lb: w.configure(fg=TEXT))
                lb.bind("<Leave>", lambda _e, w=lb: w.configure(fg=CYAN))
        lay = getattr(self, "_layout", "classic")
        in_bridge = nav.zone_of(self.current) == "bridge"
        if lay == "classic":
            if in_bridge:
                if not self.subnav.winfo_ismapped():
                    self.subnav.pack(side=tk.LEFT, padx=(px(8), 0))
                for k, b in self.subnav_buttons.items():
                    b.set_active(k == self.current)
            else:
                self.subnav.pack_forget()
        else:
            if lay == "alt":              # подменю мостика — только на мостике, как в классике
                if not in_bridge:
                    self.subnav.pack_forget()
                elif not self.subnav.winfo_manager():
                    self.subnav.pack(side=tk.LEFT)
            for k, b in getattr(self, "subnav_buttons", {}).items():
                try:
                    b.set_active(k == self.current)
                except Exception:
                    pass
        if lay == "experienced":
            from stamina.ui import experienced
            experienced.on_screen(self)
        elif lay == "alt":
            from stamina import alt_ui
            alt_ui.on_screen(self)

    def toggle_fullscreen(self, on: bool | None = None) -> None:
        """ЭКРАН: полный экран на мониторе, где стоит окно (PgDn, Esc/Del — выход).

        Tk-атрибут -fullscreen на Windows расправляет окно на ПЕРВИЧНОМ мониторе:
        перенесённую на второй экран программу кнопка возвращала на ноутбук.
        Поэтому убираем рамку сами и задаём геометрию монитора, на котором окно
        находится в момент нажатия (включая отрицательные координаты).
        """
        on = (not self._fullscreen) if on is None else on
        if on == bool(self._fullscreen):
            return
        if on:
            from stamina import monitors
            l, t, r, b = monitors.monitor_rect(self)
            w, h = max(1, r - l), max(1, b - t)
            state = {}
            for key, getter in (("geometry", self.geometry),
                                ("overrideredirect", self.overrideredirect),
                                ("topmost", lambda: self.attributes("-topmost"))):
                try:
                    state[key] = getter()
                except tk.TclError:
                    pass
            self._fs_restore = state
            try:
                self.overrideredirect(True)
                self.attributes("-topmost", True)
                self.geometry(f"{w}x{h}+{l}+{t}")
                self.lift()
            except tk.TclError:
                # виджет ещё не создан — старый путь всё равно лучше, чем ничего
                self.overrideredirect(False)
                self.attributes("-fullscreen", True)
                self._fs_restore["tk_fullscreen"] = True
        else:
            state = getattr(self, "_fs_restore", None) or {}
            if state.get("tk_fullscreen"):
                try:
                    self.attributes("-fullscreen", False)
                except tk.TclError:
                    pass
            try:
                self.overrideredirect(bool(state.get("overrideredirect", False)))
                self.attributes("-topmost", bool(state.get("topmost", False)))
                if state.get("geometry"):
                    self.geometry(state["geometry"])
            except tk.TclError:
                pass
            self._fs_restore = None
        self._fullscreen = on
        label = tr_("✕ ЭКРАН") if on else tr_("⛶ ЭКРАН")
        # Кнопка «ЭКРАН» в опытном виде живёт на самом холсте и видна всегда —
        # полоса с названием программы убирается одним нажатием, без F8.
        for btn in (getattr(self, "btn_screen", None),
                    getattr(self, "_xp_screen_button", None)):
            if btn is None:
                continue
            try:
                btn.set_text(label)
                btn.set_active(on)
                btn.set_color(AMBER if on else CYAN)
            except (tk.TclError, AttributeError):
                pass

    def _esc_fullscreen(self, _e=None) -> None:
        if self._fullscreen:
            self.toggle_fullscreen(False)

    def _make_honor(self):
        from stamina.pilot_screens import HonorBoard
        return HonorBoard(self.content, on_back=lambda: self.show(self._prev_screen or "bridge"),
                          active=self.pilot["id"] if self.pilot else None)

    def _zone_title(self, name: str | None) -> str:
        """Русское имя отсека по ключу — для пометок и подсказок."""
        for key, title in getattr(self, "SCREENS", []):
            if key == name:
                return title
        return name or ""

    @staticmethod
    def _widget_label(w) -> str:
        """Подпись виджета под курсором: «HudButton «ПЕЧАТЬ»», «Text», «Label «Ранг»»."""
        if w is None:
            return ""
        try:
            kind = w.winfo_class()
        except tk.TclError:
            return ""
        label = getattr(w, "text", "")
        if not isinstance(label, str) or not label:
            try:
                got = w.cget("text")
                label = got if isinstance(got, str) else ""
            except Exception:  # noqa: BLE001
                label = ""
        label = label.strip()
        if label:
            return f"{kind} «{label}»"
        return kind

    def _mark_point(self, e) -> None:
        """Правая кнопка мыши: запомнить место, о котором говорит пилот.

        Пометка уходит в «Орион» вместе с пожеланием — подчинённый агент получает
        не «где-то в интерфейсе», а отсек, подвкладку и точку в координатах окна.
        """
        try:
            from stamina import marks

            zone = self._zone_title(self.current)
            scr = self.screens.get(self.current or "")
            subtab = getattr(scr, "current_tab", "") if scr is not None else ""
            under = self.winfo_containing(e.x_root, e.y_root)
            mark = marks.add(
                e.x_root - self.winfo_rootx(),
                e.y_root - self.winfo_rooty(),
                zone,
                str(subtab or ""),
                self._widget_label(under),
                root=(self.winfo_width(), self.winfo_height()),
            )
            text = marks.describe(mark)
            copied = self._copy_mark(text, e.widget)
            self.set_status("⊕ " + text + (
                tr_("  ·  скопировано") if copied else ""), GREEN)
            try:
                self.sound.click()
            except Exception:  # noqa: BLE001
                pass
        except Exception:  # noqa: BLE001
            pass

    def _copy_mark(self, text: str, widget=None) -> bool:
        """Put the location string on the system clipboard.

        Text fields keep their own clipboard/context menu: a right click there must
        not overwrite what the pilot is about to paste.
        """
        if isinstance(widget, (tk.Entry, tk.Text)):
            return False
        from stamina import clipboard

        return clipboard.set_text(text, self)

    def set_status(self, text: str, color: str | None = None) -> None:
        self.status.configure(text=text, fg=color or theme.MUTED)

    def _new_achievements(self, keys: list[str]) -> None:
        from stamina.pilot_achievements import describe
        names = "», «".join(describe(k) for k in keys[:3]) + ("…" if len(keys) > 3 else "")
        self.set_status(tr_("★ НОВОЕ ДОСТИЖЕНИЕ: «{0}»").format(names), AMBER)
        try:
            self.sound.bell()
        except Exception:  # noqa: BLE001 — без звука тоже видно
            pass
        if self.current == "achievements":
            self.screens["achievements"].refresh()

    def _new_homework(self, n: int) -> None:
        self.set_status(tr_("✎ НОВОЕ ОТ УЧИТЕЛЯ. Заданий: {0}. Бортжурнал → «Задания»").format(n), AMBER)
        try:
            self.sound.bell()
        except Exception:  # noqa: BLE001 — без звука тоже видно
            pass
        if self.current == "homework":
            self.screens["homework"].news()

    def update_rank(self) -> None:
        xp = self.store.stats["xp"]
        rank, lo, hi = missions.rank_for(xp)
        from stamina import theme as _th
        rank = _th.skin_rank(rank)
        tail = f"{xp} / {hi} XP" if hi else f"{xp} XP"
        c = self.rank_label
        c.delete("all")
        w = int(c.cget("width"))
        x = w - px(2)
        from stamina.hud import fit_text
        if self.pilot is not None:
            avatars.draw(c, w - px(18), px(22), px(34), self.pilot, bg=BG)
            x = w - px(42)
            name = self.pilot["callsign"]
            if len(name) > 13:
                name = name[:12] + "…"
            room = max(px(20), x - px(2))
            f_name = theme.font(8, True)
            f_rank = theme.font(7, True)
            f_tail = theme.font(7, True)
            c.create_text(x, px(9), text=fit_text(f_name, f"{name.upper()} ▾", room), anchor="e",
                          fill=TEXT, font=f_name)
            c.create_text(x, px(24), text=fit_text(f_rank, f"★ {rank.upper()}", room), anchor="e",
                          fill=AMBER, font=f_rank)
            c.create_text(x, px(37), text=fit_text(f_tail, tail, room), anchor="e",
                          fill=MUTED, font=f_tail)
        else:
            room = max(px(20), x - px(2))
            c.create_text(x, px(13), text=fit_text(theme.font(10, True), f"★ {rank.upper()}", room),
                          anchor="e", fill=AMBER, font=theme.font(10, True))
            c.create_text(x, px(32), text=fit_text(theme.font(9, True), tail, room), anchor="e",
                          fill=AMBER, font=theme.font(9, True))

    # ------------------------------------------------------------------
    # Экипаж
    # ------------------------------------------------------------------
    def _update_title(self) -> None:
        who = tr_("пилот {0}").format(self.pilot['callsign']) if self.pilot else tr_("пульт пилота")
        self.title(f"{APP_NAME} — {who}  v{__version__}")

    def pilot_menu(self) -> None:
        m = tk.Menu(self, tearoff=0, bg=PANEL, fg=TEXT, activebackground=blend(PANEL, AMBER, 0.2),
                    activeforeground=TEXT, font=theme.font(10, True))
        if self.pilot is not None:
            m.add_command(label=tr_("⇄  СМЕНИТЬ ПИЛОТА   Ctrl+Shift+P"), command=self.switch_pilot)
            m.add_command(label=tr_("✎  ЛИЧНОЕ ДЕЛО"), command=self.edit_pilot)
            m.add_command(label=tr_("⇪  ЭКСПОРТ ПИЛОТА"), command=self.export_pilot)
            m.add_separator()
        m.add_command(label=tr_("★  ДОСКА ПОЧЁТА"), command=lambda: self.show("honor"))
        m.add_command(label=tr_("☆  ДОСТИЖЕНИЯ"), command=lambda: self.show("achievements"))
        m.add_command(label=tr_("✎  ЗАДАНИЯ"), command=lambda: self.show("homework"))
        c = self.rank_label
        m.tk_popup(c.winfo_rootx(), c.winfo_rooty() + c.winfo_height())

    def edit_pilot(self) -> None:
        from stamina.pilot_screens import ProfileDialog
        if self.pilot is None:
            return
        ProfileDialog(self, self.pilot["id"]).run()
        self.pilot = pilots.get(self.pilot["id"]) or self.pilot
        self._update_title()
        self.update_rank()

    def export_pilot(self) -> None:
        from stamina.pilot_screens import export_pilot
        if self.pilot is not None:
            export_pilot(self, pilots.get(self.pilot["id"]) or self.pilot, __version__)

    def switch_pilot(self) -> None:
        """Сохранить всё и перезапустить программу с экраном «ВХОД В КАБИНУ» (SPEC §6.3)."""
        if self.pilot is None:
            return
        import subprocess
        import sys
        self._save_all()
        main = Path(__file__).resolve().parent.parent / "main.py"
        try:
            subprocess.Popen([sys.executable, str(main), "--select"], cwd=str(main.parent))
        except OSError as exc:
            messagebox.showerror(tr_("Смена пилота"), tr_("Не удалось перезапустить программу:\n{0}").format(exc), parent=self)
            return
        self.destroy()

    # ------------------------------------------------------------------
    # Запуск упражнений
    # ------------------------------------------------------------------
    def start_mission(self, m: dict) -> None:
        if not self.store.is_unlocked(m):
            self.set_status(tr_("МИССИЯ ЗАКРЫТА — сначала пройдите предыдущую"), AMBER)
            return
        text = missions.generate_mission_text(m)
        title, subtitle = self.mission_labels(m)
        self.screens["bridge"].start(text, mode="mission", mission=m, title=title, subtitle=subtitle)
        self._last_action = lambda: self.start_mission(m)
        self.show("bridge")

    @staticmethod
    def mission_labels(m: dict) -> tuple[str, str]:
        """Заголовок и цель миссии словами текущего скина."""
        keys = " ".join(m["new"].upper()) if m["new"] and not m["new"].isdigit() else (
            tr_("цифры 0–9") if m["new"] else tr_("все буквы"))
        return (
            tr_("МИССИЯ {0}-{1:02d} · {2}").format(m['lang'].upper(), m['num'], m['title'].upper()),
            tr_("Сектор: {0} · новые клавиши: {1} · цель: {2} зн/мин при точности ≥ {3:.0f}%").format(
                m['sector'].lower(), keys, m['goal'], missions.PASS_ACCURACY))

    def start_repair(self, lang: str | None = None) -> None:
        lang = lang or self.store.settings.get("lang", "en")
        if lang not in ("ru", "en"):      # украинский → кириллица, немецкий и др. → латиница
            lang = "ru" if lang == "uk" else "en"
        weak = self.store.weakest_keys(lang)
        if not weak:
            other = "ru" if lang == "en" else "en"
            if self.store.weakest_keys(other):
                lang, weak = other, self.store.weakest_keys(other)
        if not weak:
            messagebox.showinfo(tr_("Ремонт систем"), tr_("Пока недостаточно данных об ошибках.\nПройдите пару миссий — и бортовой компьютер найдёт слабые клавиши."),
                                parent=self)
            return
        chars = [ch for ch, _r in weak]
        text = missions.generate_repair_text(chars, lang)
        self.screens["bridge"].start(
            text, mode="repair", title=tr_("РЕМОНТ СИСТЕМ · СЛАБЫЕ КЛАВИШИ"),
            subtitle=tr_("Тренируем: ") + "  ".join(f"«{c}»" for c in chars) +
                     tr_(" — упражнение собрано из слов с этими буквами"))
        self._last_action = lambda: self.start_repair(lang)
        self.show("bridge")

    def cargo_process(self, original: str = ""):
        """Функция подготовки своего текста по текущим опциям (original — весь исходный текст)."""
        opts = self._cargo_opts(original)
        lower, punct, spaces = (bool(opts.get(k, True)) for k in ("lower", "punct", "spaces"))
        translit, yo = bool(opts.get("translit", False)), bool(opts.get("yo", False))
        glue = bool(opts.get("glue", True))
        return lambda t: process_text(t, lower=lower, punct=punct, spaces=spaces, translit=translit,
                                      yo=yo, glue=glue)

    def _cargo_opts(self, original: str) -> dict:
        from stamina.english.typing_cards import keep_glue
        opts = dict(self.store.settings.get("cargo_opts") or {})
        opts["glue"] = keep_glue(original, bool(opts.get("glue", True)))
        return opts

    def start_cargo(self, adapted: str, original: str, switch: bool = True) -> None:
        from stamina.english.typing_cards import is_cards
        if is_cards(original):
            # практика по карточкам: книга остаётся на борту со своим местом (session.json, cargo*.txt)
            self._start_cargo_engine(adapted, original, None, switch=switch)
            return
        try:  # общая библиотека: место прежнего текста — на полку, новый текст доступен и для чтения
            lib = self._typing_library()
            self.screens["bridge"].persist(force=True)
            old = load_session()
            old_original = self._original_for(old.text, self.store.load_cargo()[1]) if old else ""
            lib.keep_typing_place(self._cargo_opts(old_original), old_original)
            lib.upsert_from_cargo(adapted, original, self._cargo_opts(original))
        except Exception:  # noqa: BLE001
            speedread_hook._log(__import__("traceback").format_exc())
        self.store.save_cargo(adapted, original)
        clear_session()
        self._start_cargo_engine(adapted, original, None, switch=switch)

    def _typing_library(self):
        from stamina.library import Library
        spd = self.screens.get(speedread_hook.KEY)
        return getattr(spd, "lib", None) or Library()

    def forget_typing_place(self, prepared: str) -> None:
        try:
            self._typing_library().finish_typing(prepared)
        except Exception:  # noqa: BLE001
            speedread_hook._log(__import__("traceback").format_exc())

    def resume_cargo(self) -> None:
        saved = load_session()
        bridge = self.screens["bridge"]
        if saved is not None and getattr(bridge, "_full_text", "") == saved.text:
            bridge.persist(force=True)      # последние секунды набора ещё не на диске
            saved = load_session() or saved
        if saved is None:
            self.show("cargo")
            return
        # оригинал нужен переводу под набором: если на борту его нет, берём из библиотеки
        original = self._original_for(saved.text, self.store.load_cargo()[1])
        self._start_cargo_engine(saved.text, original, saved)

    def _start_cargo_engine(self, text: str, original: str, resume, switch: bool = True) -> None:
        preview = text[:40] + ("…" if len(text) > 40 else "")
        lower = bool((self.store.settings.get("cargo_opts") or {}).get("lower", True))
        from stamina.english.typing_cards import is_cards
        keep = not is_cards(original)
        case_sensitive = resume.case_sensitive if resume is not None else not lower
        self.screens["bridge"].start(
            text, mode="cargo", resume=resume, original=original,
            case_sensitive=case_sensitive, process=self.cargo_process(original), keep=keep,
            title=tr_("СВОЙ ТЕКСТ · ДОСТАВКА ГРУЗА"),
            subtitle=(tr_("«{0}» · прогресс сохраняется автоматически, можно закрыть программу") if keep else
                      tr_("«{0}» · предложения из карточек, место в книге не меняется")).format(preview)
                     + (tr_(" · с заглавными буквами") if case_sensitive else ""))

        def again():
            if messagebox.askyesno(tr_("Заново"), tr_("Начать этот текст с самого начала?"), parent=self):
                if keep:
                    clear_session()
                self._start_cargo_engine(text, original, None)
        self._last_action = again
        if switch:
            self.show("bridge")

    def restart_current(self) -> None:
        if self._last_action:
            self._last_action()
        else:
            self.show("missions")

    # ------------------------------------------------------------------
    def get_translator(self):
        if self.translator is None:
            from stamina.translator import Translator
            self.translator = Translator()
        return self.translator

    def toggle_topmost(self) -> None:
        st = self.store.settings
        st[ontop.KEY] = not st.get(ontop.KEY, True)
        self.apply_settings()
        try:
            self.screens["settings"].refresh()
        except (KeyError, tk.TclError):
            pass

    def _on_f9(self, _e=None):
        """F9: в ДОКУМЕНТАХ — диктовка, в остальных отсеках — звук."""
        scr = self.screens.get(docs_hook.KEY) if self.current == docs_hook.KEY else None
        if scr is not None and hasattr(scr, "dictate"):
            scr.dictate()
        else:
            self.toggle_sound()
        return "break"

    def toggle_sound(self) -> None:
        st = self.store.settings
        st["sound"] = not st["sound"]
        self.apply_settings()
        self.screens["settings"].refresh()

    def _update_sound_button(self) -> None:
        on = self.store.settings["sound"]
        if len(self.SCREENS) >= 6:  # шесть зон + ЭКРАН — компактная кнопка
            self.btn_sound.set_text("♪" if on else "♪̸")
        else:
            self.btn_sound.set_text(tr_("♪ ЗВУК ВКЛ") if on else tr_("♪ ЗВУК ВЫКЛ"))
        self.btn_sound.set_active(on)
        self.btn_sound.set_color(CYAN if on else MUTED)

    def _tab_typing(self, e) -> bool:
        """Tab во время полёта на мостике — клавиша печати, как раньше (выйти: Esc, потом Tab)."""
        if self.current == "bridge" and self.screens["bridge"].state == "run":
            self.screens["bridge"].on_key(e)
            return True
        return False

    def current_screen_is(self, scr) -> bool:
        return self.screens.get(self.current) is scr

    def restyle(self) -> None:
        """Применить новый скин, вид, оболочку или масштаб без перезапуска и повторного входа."""
        self.store.save_settings()
        from stamina import reskin
        reskin.request(self)

    def toggle_shell(self, on: bool | None = None) -> None:
        """F10: надеть или снять оболочку «Опытный пилот»; скин и вид под ней остаются."""
        from stamina import alt_ui
        st = self.store.settings
        was = alt_ui.shell_on(st)
        on = (not was) if on is None else bool(on)
        if on != was:
            alt_ui.set_shell(st, on)
            self.restyle()

    def on_rebuild(self, hook) -> None:
        """``hook()`` после каждой пересборки: таймеры, заведённые снаружи кабины, она снимает."""
        self._rebuild_hooks.append(hook)

    def apply_settings(self) -> None:
        st = self.store.settings
        skin = st.get("skin", "spaceship")
        if theme.theme_id() != skin:      # скин выбран не в Настройках (мобильный модуль)
            self.restyle()
        ontop.apply(self, bool(st.get(ontop.KEY, True)))
        self.sound.enabled = bool(st["sound"])
        self.sound.volume = int(st.get("volume", 3))
        self._update_sound_button()
        self.screens["bridge"].apply_settings()
        mode = st.get("living_space", "light")
        if hasattr(self, "living"):
            self.living.set_mode(mode)
        try:   # окно входа не знает настроек пилота — режим фона дублируется в app.json
            app = pilots.load_app()
            if app.get("living_space") != mode:
                app["living_space"] = mode
                pilots.save_app(app)
            if app.get("skin") != skin:
                app["skin"] = skin
                pilots.save_app(app)
        except Exception:  # noqa: BLE001
            pass
        self.store.save_settings()

    # ------------------------------------------------------------------
    def _bootstrap(self) -> None:
        self._bootstrapped = True
        self._bootstrap_main()
        start = os.environ.pop("STAMINA_START", "")
        if start == "settings:skins":  # после смены скина — обратно в Настройки → Скины
            self.show("settings")
            self.after(200, lambda: self.goto_subtab(2))
        elif start == "settings:more":
            self.show("settings")
            self.after(200, lambda: self.goto_subtab(1))  # ЕЩЁ
        if not safe_mode.enabled():
            self.after(400, self._show_update_notice)
            self.after(2500, self._check_updates_bg)
        else:
            self.set_status(tr_("Безопасный режим: без звука, сети и живого космоса"), AMBER)

    def _show_update_notice(self) -> None:
        """Ненавязчиво показать итог автообновления в строке статуса (без диалога)."""
        from stamina.i18n import t as _t
        from stamina.updater import consume_update_notice
        notice = consume_update_notice()
        if not notice:
            return
        ver = str(notice.get("version") or "")
        kind = str(notice.get("kind") or "")
        if not ver:
            return
        if kind == "applied":
            self.set_status(_t(tr_("Программа обновлена до версии {0}.")).format(ver), GREEN)
        else:
            self.set_status(
                _t(tr_("Установлена версия {0}. Перезапустите программу, чтобы она вступила в силу.")).format(ver),
                AMBER,
            )

    def _check_updates_bg(self) -> None:
        """Фоновая проверка GitHub Releases: автоустановка или только лог."""
        import threading
        from stamina.i18n import t as _t
        from stamina.updater import is_auto_update_enabled, run_auto_update

        # Повтор каждые 6 часов, пока окно живо.
        try:
            self.after(6 * 60 * 60 * 1000, self._check_updates_bg)
        except tk.TclError:
            return

        if not is_auto_update_enabled(self.store.settings):
            return

        def work() -> None:
            try:
                result = run_auto_update(settings=self.store.settings)
            except Exception:  # noqa: BLE001
                return
            if result.notice_kind:
                def show() -> None:
                    ver = result.version
                    if result.notice_kind == "applied":
                        self.set_status(_t(tr_("Программа обновлена до версии {0}.")).format(ver), GREEN)
                    else:
                        self.set_status(
                            _t(tr_("Установлена версия {0}. Перезапустите программу, чтобы она вступила в силу.")).format(ver),
                            AMBER,
                        )
                try:
                    self.after(0, show)
                except tk.TclError:
                    pass

        threading.Thread(target=work, daemon=True).start()

    def _original_for(self, text: str, cargo_original: str) -> str:
        """Оригинал для продолженного текста: из груза или из библиотеки (по совпадению)."""
        try:
            if cargo_original and self.cargo_process(cargo_original)(cargo_original) == text:
                return cargo_original
        except Exception:  # noqa: BLE001
            pass
        try:
            from stamina.library import Library
            from stamina.library import sha as _sha
            lib = Library()
            key = _sha(text)
            for tid in lib.ids():
                m = lib.meta(tid)
                if m and m.get("prepared", {}).get("sha256") == key:
                    return lib.original(tid)
        except Exception:  # noqa: BLE001
            pass
        return ""

    def _bootstrap_main(self) -> None:
        saved = load_session()
        adapted, original = self.store.load_cargo()
        if saved is not None:
            # прежние версии писали практику по карточкам поверх книги: такое место не продолжаем
            from stamina.english.typing_cards import is_cards
            if is_cards(self._original_for(saved.text, original)):
                clear_session()
                saved = None
        if not adapted and saved:
            adapted = saved.text
        self.screens["cargo"].load_initial(adapted, original)
        if self._layout == "experienced":
            # «Опытный пилот» начинается с пустого вида, но незаконченный текст
            # должен быть уже готов на мостике: иначе пилот искал книгу по отсекам.
            # Вид остаётся пустым — загрузка идёт с switch=False, отсек откроется
            # щелчком по рамке (или Enter на «ПОЛЁТ»).
            if saved is not None and saved.is_unfinished:
                self._start_cargo_engine(
                    saved.text, self._original_for(saved.text, original), saved, switch=False
                )
            return
        if saved is not None and saved.is_unfinished:
            # Продолжаем ровно там, где пилот остановился: набранный фрагмент книги
            # остаётся в работе на мостике. Позиция хранится в session.json и пишется
            # во время набора, поэтому прогресс не теряется ни при переходе в другой
            # раздел, ни при закрытии программы.
            self._start_cargo_engine(saved.text, self._original_for(saved.text, original), saved)
            done = len(saved.text[:saved.index].split())
            total = len(saved.text.split())
            self.set_status(tr_("ПРОДОЛЖАЕМ С МЕСТА ОСТАНОВКИ — слово {0:,} из {1:,}").format(done, total), CYAN)
        elif saved is not None:
            self.show("bridge")
            self.set_status(tr_("Сохранённый груз ждёт в разделе «СВОЙ ТЕКСТ»"), MUTED)
        elif not self.store.stats.get("runs"):
            # новичок: сразу на мостик с первой миссией (домашний ряд) — нажмите любую клавишу и летите
            self.start_mission(missions.missions_for("en")[0])
            self.set_status(tr_("ДОБРО ПОЖАЛОВАТЬ НА БОРТ — первая миссия готова: печатайте F и J. F1 — инструкция"), AMBER)
        else:
            self.show("missions")

    def _call_orion(self) -> None:
        """Кнопка ОРИОН / Home: голосовой вызов на месте, с любого экрана (без перехода).

        Говорит Орион (не наш вызов) - нажатие его останавливает. В раздел Ориона
        ведёт только меню отсеков слева.
        """
        vc = getattr(self, "voice_call", None)
        from stamina.voice import tts
        if (vc is None or not vc.active()) and tts.speaking():
            tts.stop()
            self.btn_orion.set_text(tr_("ОРИОН"))
            self.btn_orion.set_color(GREEN)
            return
        self._voice_call_toggle()

    def _voice_call_toggle(self) -> None:
        """Голосовой вызов на месте (stamina/voice_call.py): старт или отмена."""
        from stamina.voice_call import VoiceCall
        if getattr(self, "voice_call", None) is None:
            self.voice_call = VoiceCall(self, self._voice_call_state, where=self.voice_context)
        if not self.voice_call.active():
            br = self.screens.get("bridge")
            if self.current == "bridge" and br is not None and getattr(br, "state", "") == "run":
                br.toggle_pause()          # говорим - печать на паузе
        self.voice_call.toggle()

    BRIEF_ATTRS = ("current_tab", "level", "word", "current_word", "book_title", "title",
                   "doc_name", "doc_title", "current_doc", "mission_title")

    def voice_context(self) -> str:
        """Где пилот: путь отсеков › подвкладка, плюс дешёвые детали экрана (слово, книга, документ)."""
        parts = []
        try:
            parts = [str(label) for label, _t in nav.path(self.current) if label]
        except Exception:  # noqa: BLE001
            parts = [str(self.current)]
        scr = self.screens.get(self.current) if hasattr(self, "screens") else None
        brief = []
        hook = getattr(scr, "voice_brief", None)
        if callable(hook):
            try:
                b = hook()
                if b:
                    brief.append(str(b))
            except Exception:  # noqa: BLE001
                pass
        for name in self.BRIEF_ATTRS if not brief else ():
            val = getattr(scr, name, None)
            if callable(val):
                continue
            if isinstance(val, (tk.StringVar, tk.IntVar)):
                try:
                    val = val.get()
                except tk.TclError:
                    val = None
            if isinstance(val, (str, int)) and str(val).strip() and str(val) not in parts:
                txt = " ".join(str(val).split())[:60]
                if name == "current_tab":
                    parts.append(txt)
                else:
                    brief.append(f"{name}: {txt}")
        line = " › ".join(parts)
        if brief:
            line += " (" + "; ".join(brief[:3]) + ")"
        return line

    def _voice_call_state(self, state: str, text: str = "") -> None:
        """Статус вызова на самой кнопке ОРИОН: места на 1024x600 не занимает."""
        labels = {"listening": ("● " + tr_("СЛУШАЮ"), AMBER), "thinking": ("… " + tr_("ДУМАЮ"), CYAN),
                  "speaking": ("♪ " + tr_("ОТВЕТ"), CYAN), "error": ("! " + tr_("ОРИОН"), AMBER)}
        label, color = labels.get(state, (tr_("ОРИОН"), GREEN))
        scr = self.screens.get(orion_hook.KEY) if state != "listening" else None
        if scr is not None and hasattr(scr, "_render_feed"):
            try:
                scr._render_feed()       # вопрос и ответ сразу видны в чате Ориона
            except Exception:  # noqa: BLE001
                pass
        try:
            self.btn_orion.set_text(label)
            self.btn_orion.set_color(color)
            if state == "listening":
                self.set_status(tr_("Орион слушает: спросите голосом. Тишина - отправить, Esc или Home - отмена"), AMBER)
            elif state == "thinking":
                self.set_status(tr_("Вопрос Ориону: {0}").format(text[:80]), CYAN)
            elif state == "error":
                self.set_status(text[:120], AMBER)
        except tk.TclError:
            pass

    def show_orion_agents(self) -> None:
        """Открыть зону Ориона с вкладкой «АГЕНТЫ» (для заселения с экрана входа)."""
        self.show(orion_hook.KEY)
        scr = self.screens.get(orion_hook.KEY)
        if scr is not None and hasattr(scr, "show_tab"):
            scr.show_tab("agents")

    def _start_orion_link_watcher(self) -> None:
        """Лёгкий опрос связи с активным агентом → HUD-индикатор."""
        from stamina import orion_link
        self.orion_link_watcher = orion_link.LinkWatcher(self)
        self.orion_link_watcher.subscribe(self._on_orion_link)
        self.orion_link_watcher.start()

    def _on_orion_link(self, agent, _health, view) -> None:
        ind = getattr(self, "_orion_link_ind", None)
        name_lbl = getattr(self, "_orion_link_name", None)
        if ind is None:
            return
        from stamina import orion_link
        tip = orion_link.tooltip_for(view, agent, _health)
        try:
            ind.apply(view, tip=tip)
            if name_lbl is not None:
                name = str((agent or {}).get("name") or "")
                fg = {"green": GREEN, "amber": AMBER, "red": theme.RED}.get(view.name_fg, MUTED)
                name_lbl.configure(text=name, fg=fg)
        except tk.TclError:
            pass

    def _greet_orion(self) -> None:
        """Орион приветствует пилота при входе в зону."""
        scr = self.screens.get(orion_hook.KEY)
        if scr is not None and hasattr(scr, "on_show"):
            scr.on_show()

    def _chrome_hotkey(self, e: tk.Event) -> bool:
        """Home → Орион, Prior(PgUp) → слайды, Next(PgDn) → экран."""
        from stamina.hotkeys import ALT, CTRL, SHIFT
        if e.state & (CTRL | ALT | SHIFT):    # Alt на Windows — 0x20000, 0x8 там NumLock
            return False
        from stamina.hotkeys import typing_in
        if typing_in(getattr(e, "widget", None)):
            return False                  # в поле ввода Home/PgUp/PgDn принадлежат тексту
        ks = e.keysym
        # Не перебиваем локальную навигацию по карточкам в английской зоне:
        # там PgUp/PgDn листают страницы, как и раньше.
        if self.current == "english" and ks in ("Prior", "Next"):
            return False
        if ks == "Home":
            self._call_orion()
            return True
        if ks == "Prior":
            try:
                self.idle.open()
            except Exception:  # noqa: BLE001
                pass
            return True
        if ks == "Next":
            self.toggle_fullscreen()
            return True
        return False

    def _hotkey_multi(self, e: tk.Event) -> str | None:
        """Ctrl+10, Ctrl+11… — набор цифр подряд, без отпускания Ctrl."""
        if not (int(getattr(e, "state", 0) or 0) & 0x4):
            return None
        ks = getattr(e, "keysym", "") or ""
        if len(ks) != 1 or not ks.isdigit():
            return None
        zones = getattr(self, "_hotkey_zones", {})
        seq = getattr(self, "_hotkey_seq", [])
        seq.append(ks)
        code = "".join(seq)
        if code in zones and not any(k.startswith(code) and k != code for k in zones):
            self._hotkey_seq = []
            self.show_zone(zones[code])
            return "break"
        if any(k.startswith(code) for k in zones):
            self._hotkey_seq = seq
            return "break"          # ждём следующую цифру
        self._hotkey_seq = []
        return None

    def _on_key(self, e: tk.Event) -> str | None:
        # Порядок важен: VIM-урок — «поглотитель» Esc. Он забирает клавишу раньше
        # голосового вызова, старого зенида, ЭКРАНа и двойного Esc. Вызов через
        # класс: тесты зовут _on_key с подставным self без методов.
        vim_owner = Cockpit._vim_trainer_owner(self, e)
        if vim_owner is not None:
            from stamina import zen_mode
            zen_mode.reset_escape()       # предыдущий Esc не должен «дозреть» до двойного
            zen_mode.mark_handled(e)      # страница не обработает тот же Esc повторно
            vim_owner.on_key(e)           # Esc всегда переключает режим VIM
            return "break"
        zen = getattr(self, "zen", None)
        if zen is not None and zen.handle_key(e):
            return "break"               # Ctrl+M / Esc — дзен-режим (stamina/zen.py)
        vc = getattr(self, "voice_call", None)
        if e.keysym == "Escape" and vc is not None and vc.active():
            vc.cancel()                  # Esc - отмена голосового вызова, а не пауза
            return "break"
        # ЭКРАН — внешний слой: Esc/Del снимает его ПЕРВЫМ. Иначе двойной Esc
        # зенида закрывает рабочее окно и оставляет чёрный полноэкранный вид.
        if e.keysym in ("Escape", "Delete") and self._fullscreen:
            self.toggle_fullscreen(False)     # Esc/Del выходит из ЭКРАНА
            # На мостике в паузе — сразу продолжить полёт тем же Esc/Del
            if self.current == "bridge" and self.screens["bridge"].state == "pause":
                self.screens["bridge"].resume()
            return
        target = Cockpit._zen_target(self)
        if target is not None:
            from stamina import zen_mode
            if zen_mode.is_zen_hotkey(e):
                zen_mode.mark_handled(e)
                page_toggle = getattr(target, "toggle_focus", None)
                if callable(page_toggle):
                    page_toggle()
                else:
                    zen_mode.toggle(target)
                return "break"
            if zen_mode.is_escape(e) and zen_mode.is_active(target):
                # В грамматике двойной Esc — шаг назад, если есть куда. На верхнем
                # уровне шага нет: обычный двойной Esc возвращает в исходное состояние
                # (слайдшоу/мостик), а не оставляет чёрный отсек без выхода.
                if zen_mode.double_esc_pending() and self._grammar_back():
                    zen_mode._ESC.reset()
                    return "break"
                zen_mode.mark_handled(e)
                zen_mode.handle_key(e, target)
                return "break"
        if e.keysym == "Escape" and self._handle_focus_escape():
            return "break"
        if (e.keysym == "Escape" and self._layout == "experienced"
                and getattr(self, "_xp_work_open", False)
                and self.current != "bridge"
                and not (zen is not None and getattr(zen, "on", False))):
            # Зенид рабочего окна обработан выше (двойной Esc). Здесь только
            # страховка для окна, открытого без зенида.
            # Мостик исключён: там Esc — пауза (одно нажатие) и выход (двойное),
            # как в обычном виде. Иначе первый Esc закрывал окно, фокус терялся
            # и выйти с мостика было нельзя.
            from stamina import zen_mode
            if not zen_mode.is_active(getattr(self, "_xp_work", None)):
                from stamina.ui.experienced import close_work
                close_work(self)
                return "break"
        if e.keysym == "Escape" and self.current == "bridge_settings":
            from stamina.hud import HudButton
            if not isinstance(self.focus_get(), HudButton):
                self.show("bridge")               # Esc — назад на мостик
                return
        # Ctrl+Shift+P в любой раскладке (Windows: код клавиши P = 80)
        if (e.state & 0x4) and (e.state & 0x1) and (e.keycode == 80 or e.keysym in ("P", "p")):
            self.switch_pilot()
            return
        if self._chrome_hotkey(e):
            return "break"      # не даём тому же хоткею сработать ещё раз через bind_all
        # «Опытный пилот» на пустом экране: стрелки ходят по чёрточкам и сразу
        # раскрывают их таблицы, Enter выбирает пункт. В открытом отсеке клавиши
        # отдаём самому экрану (полёт, набор и т.п.).
        if (getattr(self, "_layout", "") == "experienced"
                and not getattr(self, "_xp_work_open", False)):
            from stamina.hotkeys import typing_in
            if not typing_in(getattr(e, "widget", None)):
                top = getattr(self, "_xp_top", None)
                side = getattr(self, "_xp_side", None)
                ks = e.keysym
                if ks in ("Left", "Right") and top is not None:
                    self._xp_key_ribbon = top
                    top._move_focus(-1 if ks == "Left" else 1)
                    if side is not None:
                        try:
                            side.close_popup()
                        except Exception:  # noqa: BLE001
                            pass
                    # Стрелки по верхней ленте ведут за собой и правую: она показывает
                    # пункты выбранного раздела, а не застревает на прежнем.
                    if (not getattr(self, "_xp_work_open", False)
                            and top is not None and side is not None):
                        from stamina import nav as _nav
                        zone = top._hover_id or top.active_id()
                        if zone and zone != "xp_home" and _nav.zone_of(zone) is not None:
                            try:
                                side.close_popup()
                            except Exception:  # noqa: BLE001
                                pass
                            try:
                                _rebuild_side_lazy = __import__("stamina.ui.experienced", fromlist=["_rebuild_side"])._rebuild_side
                                _rebuild_side_lazy(self, zone, None)
                            except Exception:  # noqa: BLE001
                                pass
                            self._xp_side_preview_zone = zone
                    return "break"
                if ks in ("Up", "Down") and side is not None:
                    self._xp_key_ribbon = side
                    side._move_focus(-1 if ks == "Up" else 1)
                    if top is not None:
                        try:
                            top.close_popup()
                        except Exception:  # noqa: BLE001
                            pass
                    return "break"
                if ks in ("Return", "KP_Enter", "space"):
                    ribbon = None
                    if top is not None and getattr(top, "_popup", None) is not None:
                        ribbon = top
                    elif side is not None and getattr(side, "_popup", None) is not None:
                        ribbon = side
                    elif side is not None and getattr(self, "_xp_key_ribbon", None) is side:
                        ribbon = side       # подпись гаснет через 2 с, а выбранная точка остаётся
                    elif top is not None:
                        ribbon = top
                    if ribbon is not None:
                        ribbon._on_key_activate(e)
                        other = side if ribbon is top else top
                        if other is not None:
                            try:
                                other.close_popup()
                            except Exception:  # noqa: BLE001
                                pass
                        return "break"
                if ks in ("Escape", "Delete"):
                    closed = False
                    for ribbon in (top, side):
                        if ribbon is not None and getattr(ribbon, "_popup", None) is not None:
                            ribbon.close_popup()
                            closed = True
                    if closed:
                        return "break"
        from stamina.nav_back import backspace_edits_text, is_back_key
        if is_back_key(e) and not backspace_edits_text(self, e):
            self.go_back(e)
            return "break"
        if self.current == "bridge":
            from stamina.hud import HudButton
            if isinstance(self.focus_get(), HudButton):
                self.focus_set()         # начали печатать с кнопки в фокусе — фокус обратно мостику
            self.screens["bridge"].on_key(e)
            if zen is not None:
                zen.after_key()
        elif self.current == english_hook.KEY:
            self.screens[english_hook.KEY].on_key(e)
        elif self.current == speedread_hook.KEY:
            self.screens[speedread_hook.KEY].on_key(e)
        elif self.current == lounge_hook.KEY:
            self.screens[lounge_hook.KEY].on_key(e)
        elif self.current == languages_hook.KEY:
            self.screens[languages_hook.KEY].on_key(e)
        elif self.current == radio_hook.KEY:
            self.screens[radio_hook.KEY].on_key(e)
        elif self.current == comm_hook.KEY:
            self.screens[comm_hook.KEY].on_key(e)
        elif self.current == docs_hook.KEY:
            self.screens[docs_hook.KEY].on_key(e)
        elif self.current == orion_hook.KEY:
            self.screens[orion_hook.KEY].on_key(e)
        elif self.current in ("honor", "achievements", "homework", "log"):
            self.screens[self.current].on_key(e)

    def _on_key_up(self, e: tk.Event) -> None:
        """Отпускание клавиши — английской зоне и сканеру языков (перевод T держится, пока нажата)."""
        if self.current in (english_hook.KEY, languages_hook.KEY):
            scr = self.screens.get(self.current)
            fn = getattr(scr, "on_key_up", None)
            if callable(fn):
                fn(e)

    def _on_focus_out(self, _e) -> None:
        def check():
            try:
                if self.focus_displayof() is None and self.current == "bridge":
                    self.screens["bridge"].pause(tr_("Окно потеряло фокус — полёт на паузе"))
            except (tk.TclError, KeyError):
                pass
        self.after(150, check)

    def _clock_tick(self) -> None:
        self.clock.configure(text=time.strftime("%H:%M"))
        self.status_dot.configure(fg=GREEN if int(time.time()) % 2 else blend(GREEN, BG, 0.6))
        self.after(1000, self._clock_tick)

    def _tick(self) -> None:
        smooth = False
        try:
            visible = self.current == "bridge" and self.state() != "iconic"
            smooth = self.screens["bridge"].tick(visible)
        except tk.TclError:
            return
        self.after(33 if smooth else 200, self._tick)

    def destroy(self) -> None:
        """Закрыть окно целиком: на снятом чужим виджетом таймере Tk обрывал разбор на середине."""
        from stamina import reskin
        try:
            reskin._drop_dead_commands(self)
        except tk.TclError:              # окно уже закрыто
            pass
        super().destroy()

    def _on_close(self) -> None:
        watcher = getattr(self, "orion_link_watcher", None)
        if watcher is not None:
            try:
                watcher.stop()
            except Exception:  # noqa: BLE001
                pass
        self._stop_agents()
        self._save_all()
        self.destroy()

    def _stop_agents(self) -> None:
        """Закрыли корабль — гасим живых агентов: сирота доделает работу в пустоту."""
        try:
            from stamina import orion
            orion.stop_all()
        except Exception:
            pass

    def _save_all(self, keep_radio: bool = False) -> None:
        if self.mini_chat is not None and self.mini_chat.winfo_exists():
            self.mini_chat.remember()
        try:
            self.screens["bridge"].leave_current()
        except Exception:
            pass
        for key in (english_hook.KEY, speedread_hook.KEY, lounge_hook.KEY, radio_hook.KEY):
            if key in self.screens:
                try:
                    self.screens[key].close()
                except Exception:
                    pass
        if not keep_radio:                # при смене облика музыка не прерывается
            try:
                from stamina.radio.engine import get_engine
                get_engine().close()
            except Exception:
                pass
        st = self.store.settings
        st["geometry"] = "zoomed" if self.state() == "zoomed" else self.geometry()
        self.store.save_settings()
        self.store.save_stats()
        if self.translator is not None:
            self.translator.save()
        if self.pilot is not None:
            try:
                app = pilots.load_app()
                app["geometry"] = st["geometry"]
                pilots.save_app(app)
                from stamina.pilot_stats import summary
                pilots.update_pilot(self.pilot["id"], last_seen=pilots.now_iso(), summary=summary(self.pilot["id"]))
            except Exception:  # noqa: BLE001
                pass
