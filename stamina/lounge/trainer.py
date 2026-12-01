"""Тренажёр терраформера A1 — учебная смена в комнате отдыха.

F1 — инструкция (модальный оверлей поверх поля), Q — отсек «Находки».
Пока открыт оверлей, остальные клавиши и колесо не действуют.
"""
from __future__ import annotations

from stamina.i18n import language as _language, t as _t

import math
import tkinter as tk

from stamina import layouts, theme, wheel_router
from stamina.theme import AMBER, BG, BG2, CYAN, GREEN, LINE, MUTED, TEXT, blend, px

from ..terraformer_trainer import (
    RESOURCES,
    Camera,
    TrainerModel,
    archive_blueprint,
    load_blueprint,
    minimap_click_to_world,
    minimap_rect,
    point_in_rect,
    save_blueprint,
    world_to_minimap,
    PLATFORM_YIELD,
    PLATFORM_VARIANTS,
    VARIANT_DESC,
    VARIANT_YIELD_MULT,
    PROGRESSION_TIERS,
    get_language_level,
    get_unlocked_variants,
    get_next_tier_preview,
    platform_height,
    deposit_is_visible,
    generate_finds,
)
from .. import terraformer_strategy as strategy
from . import iso
from .iso import prism_faces, apply_zoom

from .base import GameShell

# Наши терраформеры из отсека «Терраформер»: имя уровня → id модели.
try:                                        # без Tk и без побочных эффектов
    from stamina import terraformer_models as _tm
    _ROBOT_BY_NAME = {r.name: r.id for r in _tm.ROBOTS}
except Exception:                            # noqa: BLE001 — игра работает и без моделей
    _tm = None
    _ROBOT_BY_NAME = {}


def robot_id_for_level(level: str) -> str | None:
    """'B1.1' → 'b1_1' (модель из отсека терраформеров)."""
    return _ROBOT_BY_NAME.get(str(level))


SOIL = "#7A4A2B"
CLAY = "#B8860B"
METAL = "#8FA6BF"
DUG_OUT = "#0A1420"
SPRING = "#2E9BFF"
TOAST_MS = 2600
# Панорама камеры у края экрана: ширина полосы и шаг за такт.
EDGE_MARGIN = 28
EDGE_PAN_STEP = 1.0
EDGE_PAN_MS = 70
# Спрайт терраформера: выше плитки, чтобы модель читалась издалека, и растёт
# с габаритом уровня (A1 1.00 … C2 1.60).
SPRITE_ELEV_FACTOR = 3.2
SPRITE_MIN_PX = 20
SPRITE_MAX_PX = 220

# keysym → действие; keycode (Windows) — запасной путь для русской раскладки
# Стрелки — двигать выделенный отряд (путь A*), WASD — главного терраформера.
KEYSYM_ACTIONS = {
    "left": ("move_selected", -1, 0),
    "up": ("move_selected", 0, -1),
    "right": ("move_selected", 1, 0),
    "down": ("move_selected", 0, 1),
    "a": ("move", -1, 0), "w": ("move", 0, -1),
    "d": ("move", 1, 0), "s": ("move", 0, 1),
    "space": ("dig",), "e": ("place_block",), "q": ("finds",),
    "b": ("build_plan",), "tab": ("cycle_priority",), "g": ("gallery",),
    "t": ("missions",), "n": ("structures",), "x": ("select_all",),
    "m": ("mixed_mode",), "plus": ("zoom_in",), "equal": ("zoom_in",), "kp_add": ("zoom_in",),
    "minus": ("zoom_out",), "kp_subtract": ("zoom_out",),
    "0": ("home",), "kp_0": ("home",),
    "escape": ("esc",), "p": ("pause",), "f1": ("help",), "i": ("iso",),
    "v": ("toggle_mode",),
}
KEYCODE_ACTIONS = {
    65: ("move", -1, 0), 87: ("move", 0, -1), 68: ("move", 1, 0), 83: ("move", 0, 1),
    32: ("dig",), 69: ("place_block",), 81: ("finds",), 66: ("build_plan",), 9: ("cycle_priority",), 71: ("gallery",),
    84: ("missions",), 78: ("structures",), 88: ("select_all",),
    80: ("pause",),
    187: ("zoom_in",), 107: ("zoom_in",), 189: ("zoom_out",), 109: ("zoom_out",),
    48: ("home",), 96: ("home",), 112: ("help",), 73: ("iso",),
    86: ("toggle_mode",),
}

# Опциональный Vim-ход (по умолчанию выключен). F4 / кнопка в панели.
VIM_NAV_KEYS = {
    "h": ("vim_move", -1, 0), "j": ("vim_move", 0, 1),
    "k": ("vim_move", 0, -1), "l": ("vim_move", 1, 0),
    "cyrillic_er": ("vim_move", -1, 0), "р": ("vim_move", -1, 0),
    "cyrillic_o": ("vim_move", 0, 1), "о": ("vim_move", 0, 1),
    "cyrillic_el": ("vim_move", 0, -1), "л": ("vim_move", 0, -1),
    "cyrillic_de": ("vim_move", 1, 0), "д": ("vim_move", 1, 0),
    "w": ("vim_jump", 1, 0), "cyrillic_tse": ("vim_jump", 1, 0), "ц": ("vim_jump", 1, 0),
    "b": ("vim_jump", -1, 0), "cyrillic_i": ("vim_jump", -1, 0), "и": ("vim_jump", -1, 0),
    "0": ("vim_row_start",), "kp_0": ("vim_row_start",),
}
VIM_NAV_KEYCODES = {
    72: ("vim_move", -1, 0), 74: ("vim_move", 0, 1),
    75: ("vim_move", 0, -1), 76: ("vim_move", 1, 0),
    87: ("vim_jump", 1, 0), 66: ("vim_jump", -1, 0),
    48: ("vim_row_start",), 96: ("vim_row_start",),
}


def vim_nav_action(e, vim_mode: bool, pending_g: bool = False) -> tuple | None:
    """Чистая функция: действие Vim-навигации или None. Не трогает Tk."""
    if not vim_mode:
        return None
    k = (getattr(e, "keysym", "") or "").lower()
    keycode = int(getattr(e, "keycode", 0) or 0)
    state = int(getattr(e, "state", 0) or 0)
    shift = bool(state & 0x1)
    char = getattr(e, "char", "") or ""

    if pending_g and k in ("g", "cyrillic_pe", "п"):
        return ("vim_top",)
    if k in ("g", "cyrillic_pe", "п") and not shift:
        return ("vim_g",)
    if (shift and k in ("g", "cyrillic_pe", "п")) or char == "G":
        return ("vim_bottom",)
    if char == "$" or (shift and keycode == 52):
        return ("vim_row_end",)

    if k.isdigit() and k != "0":
        return ("vim_digit", k)
    if k == "0" and pending_g:
        return None
    act = VIM_NAV_KEYS.get(k)
    if act is None:
        act = VIM_NAV_KEYCODES.get(keycode)
    return act


def vim_target_cell(action: tuple, count: int, x: int, y: int, w: int, h: int) -> tuple[int, int] | None:
    """Чистая функция: целевая клетка Vim-команды."""
    name = action[0]
    c = max(1, int(count or 1))
    if name == "vim_move":
        return max(0, min(w - 1, x + action[1] * c)), max(0, min(h - 1, y + action[2] * c))
    if name == "vim_jump":
        step = 5 * c
        return max(0, min(w - 1, x + action[1] * step)), y
    if name == "vim_row_start":
        return 0, y
    if name == "vim_row_end":
        return w - 1, y
    if name == "vim_top":
        return x, 0
    if name == "vim_bottom":
        return x, h - 1
    return None


def key_hint(vim_mode: bool = False) -> str:
    """Постоянная подсказка внизу экрана (одна строка, влезает в 1280 на всех языках)."""
    if vim_mode:
        return _t("F1 · WASD · стрелки · h/j/k/l · w/b · gg/G · 0/$ · F4 Vim · ЛКМ · ПКМ · I")
    return _t("F1 · WASD · Стрелки · Пробел · E · Q · B · G · T · N · ЛКМ · ПКМ · СКМ · I")


def resource_name(res: str) -> str:
    return {
        "water": _t("Источник воды"),
        "stone": _t("Камень"),
        "organic": _t("Органика"),
        "iron": _t("Железная руда"),
        "quartz": _t("Кварцевый песок"),
        "spice": _t("Специя"),
    }.get(res, res)


def resource_use(res: str) -> tuple[str, str]:
    """(зачем нужен, на каком этапе пригодится)."""
    return {
        "water": (_t("Для будущих поселенцев и раствора для стен."),
                  _t("стены и инфраструктура")),
        "stone": (_t("Укрепление фундамента и стен."), _t("стены")),
        "organic": (_t("Почва для будущих теплиц."), _t("инфраструктура")),
        "iron": (_t("Каркас и инструменты; переплавим позже."), _t("укрытие")),
        "quartz": (_t("Стекло и солнечные панели."), _t("укрытие и инфраструктура")),
        "spice": (_t("Самый ценный ресурс пустыни — топливо для прыжков."), _t("дальние карты")),
    }.get(res, ("", ""))


def help_sections() -> list[tuple[str, str]]:
    """Разделы инструкции F1. Каждый факт сверен с кодом тренажёра.

    Текст намеренно по-русски без ``_t()``: это учебник смены, как help_texts,
    и он не должен растить долг переводов.
    """
    return [
        ("Что это",
         "Стратегическая смена на планете: восемь уровней — A1, A2, B1.1, B1.2, B2.1, "
         "B2.2, C1, C2 — как у английского. Следующий уровень открывается, когда предыдущий "
         "пройден больше чем на 80 %. Ошибки на тренажёре ничего не портят."),
("Управление",
          "WASD — ехать главным терраформером (по клетке), стрелки — двигать выделенный отряд по пути (A*). "
          "Esc или P — пауза. Ctrl+колесо — масштаб вокруг курсора, СКМ — таскать карта, 0 — вернуться к отряду. "
          "У края экрана камера едет сама; клик по миникарте в углу прыгает в точку."),
("Отряд и приказы",
          "ЛКМ: рамка выделяет отряд, клик по юниту выделяет, клик по пустой земле снимает выделение. "
          "ПКМ — приказ идти выделенным терраформерам (как в Red Alert). Стрелки — то же, что ПКМ, "
          "но по одной клетке в направлении нажатия. X — выделить весь отряд. Отряд обходит здания, "
          "фундамент, платформы и источники, а карта растёт, когда терраформер подходит к краю."),
        ("Копание и грунт",
         "Пробел — копать клетку под главным терраформером. Отсек грунта вмещает 5. "
         "Стройплощадку и источник воды копать нельзя. E — уложить блок из полного отсека."),
        ("Терраформеры и уровни",
         "Модель на карте — та же машина, что в отсеке «Терраформер»: A1 маленькая, C2 крупная. "
         "Чем выше уровень, тем больше габарит и тем больше слоёв машина снимает за одно "
         "нажатие Пробела: A1 и A2 — слой, B1–B2.1 — два, B2.2 и C1 — три, C2 — четыре. "
         "Найденное по-прежнему уходит в отсек своего грунта."),
        ("Рельеф",
         "Планета не плоская: холмы поднимаются над низинами, у базы — ровная площадка. "
         "Рельеф влияет только на вид, ход и копание остаются по клеткам. Чертёж хранит "
         "высоты, поэтому карта открывается такой же, какой её оставили."),
        ("Находки и платформы",
         "В клетках спрятаны находки: вода, камень, органика, железо, кварц. Q — отсек "
         "«Находки». Платформа — схема блоков вокруг ресурса; когда все клетки заполнены, "
         "она даёт ресурс каждый тик. Чем выше уровень терраформера, тем выше здание платформы."),
        ("Туман войны",
         "Карта большая, но видно только то, что попало в радиус обзора отряда. "
         "Разведанная часть остаётся на карте приглушённой. Радар и высокие здания "
         "расширяют обзор."),
        ("Задания и тревоги",
         "Задания приходят сообщениями-тревогами; выполненные отмечаются зелёной галочкой "
         "и открывают инфраструктуру. T — список заданий. Награда — кредиты."),
        ("Здания и доход",
         "N — стройка: ↑/↓ выбрать здание, Пробел — построить под выбранным терраформером. "
         "Высота здания ограничена уровнем терраформера: A1 — 1, C2 — 8. Завершённые и "
         "связанные здания приносят кредиты каждый тик; связь — до 6 клеток до другого "
         "здания или базы."),
        ("Песчаный червь",
         "Червь идёт под песком: след вспучивает песок, по нему видно, где он прошёл. "
         "На фундаменте и камне техника в безопасности; на открытом песке червь бьёт. "
         "Иногда он оставляет специю — самый ценный ресурс."),
        ("Сохранение и «ЗАНОВО»",
         "Площадка сохраняется сама в папке пилота (terraformer_trainer.json). «ЗАНОВО» "
         "кладёт текущую площадку в архив terraformer_trainer_archive/ и начинает новую."),
    ]


class TrainerGame(GameShell):
    game_id = "trainer"
    title = _t("ТЕРРАФОРМЕР · СТРАТЕГИЯ ПЛАНЕТЫ")

    @staticmethod
    def _draw_text_stacked(c: tk.Canvas, x: int, ty: int, text: str, fill: str, anchor: str, font, width: int | None = None, pad: int = 4) -> int:
        """Рисует текст с anchor='nw' в (x, ty), возвращает новый ty после текста + pad.
        Если bbox недоступен — падает назад на фиксированный шаг.
        """
        kw = {"anchor": "nw", "fill": fill, "font": font}
        if width is not None:
            kw["width"] = width
        tid = c.create_text(x, ty, text=text, **kw)
        bb = c.bbox(tid)
        if bb is not None:
            return bb[3] + pad
        # фолбэк: приблизительная высота строки
        return ty + px(14) + pad

    def __init__(self, master, **kw) -> None:
        super().__init__(master, **kw)
        self.model = load_blueprint() or TrainerModel.for_level()
        self.camera = Camera(self.model.w, self.model.h)
        self.camera.reset(*self.model.robot)
        self.msg = ""
        self.overlay: str | None = None      # help | finds | build_plan | gallery | missions | structures
        self.toast: tuple[str, bool] | None = None
        self._toast_job = None
        self.help_fits = True
        self.hint_font_size = 10
        # состояние галереи
        self._gallery_resource: str = "water"
        self._gallery_variant: int = 0
        self._gallery_view_3d: bool = False
        self._gallery_level: str = ""
        self._gallery_finds_cache: dict[tuple[int, str], dict] = {}
        # состояние стратегии: рамка выделения и перетаскивание карты
        self._lmb_start: tuple[float, float] | None = None
        self._lmb_box: int | None = None
        self._rmb_start: tuple[float, float] | None = None
        self._rmb_cell: tuple[int, int] | None = None
        self._rmb_box: int | None = None
        self._mmb_last: tuple[float, float] | None = None
        self._struct_index = 0
        self._last_mouse: tuple[int, int] = (0, 0)
        self._iso_view = False                # I: переключение плоский/изометрический вид
        self._iso_zoom = 1.0                  # отдельный зум для изометрии
        self._iso_cell_anchor: dict[tuple[int, int], int] = {}
        self._unit_sprites: dict[tuple[str, int], object] = {}   # иконки наших роботов
        self._sprite_masters: dict[str, object] = {}             # RGBA-эталоны моделей
        # миникарта и панорама у края
        self.vim_move_mode = False
        self._vim_count = ""
        self._vim_pending_g = False
        self._minimap_rect: tuple[int, int, int, int] | None = None
        self._minimap_press = False
        self._edge_job = None
        self.set_hint("")                     # подсказка — одной строкой внизу поля
        self.set_score(len(self.model.blocks))
        for seq in ("<MouseWheel>", "<Button-4>", "<Button-5>"):
            self.canvas.bind(seq, self._wheel_event)
        # стратегическое управление: ЛПМ — рамка/выделение, ПКМ — приказ идти, СКМ — таскать карту
        self.canvas.bind("<Button-1>", self._on_lmb_down)
        self.canvas.bind("<B1-Motion>", self._on_lmb_drag)
        self.canvas.bind("<ButtonRelease-1>", self._on_lmb_up)
        # стратегическое управление: ПКМ — приказ идти, СКМ — таскать карту
        self.canvas.bind("<Button-3>", self._on_rmb_down)
        self.canvas.bind("<B3-Motion>", self._on_rmb_drag)
        self.canvas.bind("<ButtonRelease-3>", self._on_rmb_up)
        self.canvas.bind("<Button-2>", self._on_mmb_down)
        self.canvas.bind("<B2-Motion>", self._on_mmb_drag)
        self.canvas.bind("<ButtonRelease-2>", self._on_mmb_up)
        self.canvas.bind("<Motion>", self._on_motion)

    def tick_ms(self) -> int:
        return 250

    def tick(self) -> None:
        # отряд, экономика, червь, задания
        if self.model.tick_units():
            self.camera.resize(self.model.w, self.model.h)
            self._track_camera(*self.model.robot)
        # автономное поведение юнитов не в manual режиме
        self.model.tick_autonomous()
        if self.model.tick_income():
            pass
        event = self.model.tick_worm()
        if event and event.get("spice"):
            self.show_toast(_t("Специя! Червь оставил ценный ресурс"), True)
        if event and event.get("attacked"):
            self.show_toast(_t("Червь атакует технику на песке!"))
        if event and event.get("lost_intel"):
            self.show_toast(_t("Часть разведданных потеряна"))
        fresh = self.model.evaluate_missions()
        if fresh:
            m = fresh[-1]
            self.show_toast(_t("Задание выполнено: {0}").format(m.title), True)
            self.set_score(self.model.credits + len(self.model.buildings) * 10)
        added = self.model.refresh_standing()
        if added:
            u = added[-1]
            self.show_toast(_t("Новый терраформер: {0}").format(u.name), True)
        # автодобыча с платформ
        gained = self.model.tick_extraction()
        if gained:
            # показываем тост только за первый ресурс, чтобы не спамить
            first_res, amount = next(iter(gained.items()))
            self.show_toast(_t("Добыто: {0} ×{1}").format(resource_name(first_res), amount))
        self.redraw()

    def reset(self) -> None:
        # ЗАНОВО: прежняя площадка не теряется — сохраняем и кладём копию в архив
        model = getattr(self, "model", None)
        if model is not None:
            try:
                save_blueprint(model)
                archive_blueprint()
            except Exception:  # noqa: BLE001
                pass
        self.model = TrainerModel.for_level()
        self.camera = Camera(self.model.w, self.model.h)
        self.camera.reset(*self.model.robot)
        self._iso_cell_anchor.clear()
        self.msg = ""
        self.overlay = None
        self._lmb_start = None
        self._lmb_box = None
        self._rmb_start = None
        self._rmb_cell = None
        self._rmb_box = None
        self._mmb_last = None
        self._struct_index = 0
        self._gallery_resource = "water"
        self._gallery_variant = 0
        self._gallery_view_3d = False
        self._gallery_level = ""
        self._gallery_finds_cache.clear()
        self._last_mouse = (0, 0)
        self._minimap_rect = None
        self._minimap_press = False
        self.vim_move_mode = False
        self._vim_count = ""
        self._vim_pending_g = False
        self._stop_edge_pan()
        self._clear_toast()
        self.set_score(0)
        self.redraw()

    def stop(self) -> None:
        super().stop()
        self._stop_edge_pan()
        self._clear_toast()
        try:
            save_blueprint(self.model)
        except Exception:  # noqa: BLE001
            pass

    # -- оверлеи ---------------------------------------------------------------
    def help_game_id(self) -> str:
        return "terraformer"

    def help_level_id(self) -> str | None:
        try:
            from stamina.terraformer_trainer import get_language_level
            lvl = int(get_language_level())
        except Exception:
            lvl = 0
        return f"stage_{max(0, min(len(strategy.LEVELS) - 1, lvl))}"

    def on_help(self) -> bool:
        """F1 / «?»: общий оверлей справки текущего этапа языка."""
        if self.overlay == "help":
            self.overlay = None
        return super().on_help()


    def toggle_finds(self) -> str | None:
        self.overlay = None if self.overlay == "finds" else "finds"
        self.redraw()
        return self.overlay

    def close_overlay(self) -> None:
        self.overlay = None
        self.redraw()

    # -- клавиатура ----------------------------------------------------------
    @staticmethod
    def _action(e) -> tuple | None:
        key = (getattr(e, "keysym", "") or "").lower()
        act = KEYSYM_ACTIONS.get(key)
        if act is None:
            act = KEYCODE_ACTIONS.get(getattr(e, "keycode", 0) or 0)
        return act

    def on_key(self, e: tk.Event) -> None:
        if self.handle_help_keys(e):
            return
        act = self._action(e)
        name = act[0] if act else None
        # открыт оверлей — работают только его клавиши закрытия
        if self.overlay == "help":
            if name in ("esc", "help"):
                self.close_overlay()
            return
        if self.overlay == "finds":
            if name in ("esc", "finds"):
                self.close_overlay()
            return
        if self.overlay == "build_plan":
            if name in ("esc", "build_plan"):
                self.close_overlay()
            elif name == "cycle_priority":
                self.cycle_priority()
            return
        if self.overlay == "gallery":
            k = (getattr(e, "keysym", "") or "").lower()
            if self.vim_move_mode and k in ("g", "cyrillic_pe", "п"):
                self.close_overlay()
                return
            if name in ("esc", "gallery"):
                self.close_overlay()
            elif name == "move":
                # влево/вправо — смена ресурса, вверх/вниз — смена варианта
                if act[1] != 0:  # left/right
                    self._gallery_change_resource(act[1])
                elif act[2] != 0:  # up/down
                    self._gallery_change_variant(act[2])
            elif name in ("space", "return"):  # переключение 2D/3D
                self._gallery_toggle_3d()
            return
        if self.overlay == "missions":
            if name in ("esc", "missions"):
                self.model.mission_book.mark_read()
                self.close_overlay()
            elif name in ("space", "return"):
                self.model.mission_book.mark_read()
                self.redraw()
            return
        if self.overlay == "structures":
            if name in ("esc", "structures"):
                self.close_overlay()
            elif name == "move":
                if act[2] != 0:
                    self._struct_change(act[2])
            elif name in ("space", "return"):
                self._struct_build()
            return
        if name == "help":
            self.on_help()
            return
        if name in ("esc", "pause"):
            self.toggle_pause()
            return
        if self.paused:
            return
        if getattr(e, "keycode", 0) == 115 or (getattr(e, "keysym", "") or "").lower() == "f4":
            self.toggle_vim_move_mode()
            return
        if self._handle_vim_nav(e):
            return
        if act is None:
            return
        if name == "move":
            self.do_move(act[1], act[2])
        elif name == "move_selected":
            self.do_move_selected(act[1], act[2])
        elif name == "pan_camera":
            self.pan_camera(act[1], act[2])
        elif name == "dig":
            self.do_dig()
        elif name == "place_block":
            self.do_place_block()
        elif name == "finds":
            self.toggle_finds()
        elif name == "build_plan":
            self.toggle_build_plan()
        elif name == "cycle_priority":
            self.cycle_priority()
        elif name == "gallery":
            self.toggle_gallery()
        elif name == "missions":
            self.toggle_missions()
        elif name == "structures":
            self.toggle_structures()
        elif name == "select_all":
            self.model.select_all()
            self.show_toast(_t("Выделен весь отряд: {0}").format(len(self.model.units)))
            self.redraw()
        elif name == "zoom_in":
            if self._iso_view:
                w = max(self.canvas.winfo_width(), 10)
                h = max(self.canvas.winfo_height(), 10)
                # Zoom around screen center
                self._iso_zoom = iso.apply_zoom(-1, w / 2, h / 2, w, h,
                                                self.camera, self._iso_zoom,
                                                self.model.dug, self.model.w, self.model.h,
                                                elev_grid=self.model.elev)
                self._clamp_camera(w, h)
            else:
                self.camera.zoom_in()
            self.redraw()
        elif name == "zoom_out":
            if self._iso_view:
                w = max(self.canvas.winfo_width(), 10)
                h = max(self.canvas.winfo_height(), 10)
                # Zoom around screen center
                self._iso_zoom = iso.apply_zoom(1, w / 2, h / 2, w, h,
                                                self.camera, self._iso_zoom,
                                                self.model.dug, self.model.w, self.model.h,
                                                elev_grid=self.model.elev)
                self._clamp_camera(w, h)
            else:
                self.camera.zoom_out()
            self.redraw()
        elif name == "home":
            self._iso_zoom = 1.0
            if self.vim_move_mode:
                self._vim_nav_command(("vim_row_start",))
            else:
                self.camera.reset(*self.model.robot)
                if self._iso_view:
                    self._center_iso_cell(*self.model.robot)
                self._clamp_camera()
                self.redraw()
        elif name == "mixed_mode":
            self._toggle_mixed_mode()
            self.redraw()
        elif name == "iso":
            self._toggle_iso_view()
            self.redraw()
        elif name == "toggle_mode":
            self._toggle_mode()
            self.redraw()

    # -- iso: геометрия камеры и мыши ------------------------------------------
    def _iso_metrics(self, w: int | None = None, h: int | None = None) -> iso.TileMetrics:
        w = max(self.canvas.winfo_width(), 10) if w is None else int(w)
        h = max(self.canvas.winfo_height(), 10) if h is None else int(h)
        return iso.tile_metrics(self._iso_zoom, w, h, self.camera)

    def _cell_from_screen(self, sx: float, sy: float,
                          w: int | None = None, h: int | None = None) -> tuple[int, int] | None:
        """Точный screen→cell: в изометрии — по верхней грани тайла."""
        w = max(self.canvas.winfo_width(), 10) if w is None else int(w)
        h = max(self.canvas.winfo_height(), 10) if h is None else int(h)
        if not self._iso_view:
            return self.camera.to_cell(sx, sy, w, h)
        m = self._iso_metrics(w, h)
        hit = iso.pick_surface(sx, sy, m, self.model.dug, self.model.w, self.model.h,
                               elev_grid=self.model.elev)
        return None if hit is None else (hit[0], hit[1])

    def _iso_cell_camera(self, x: int, y: int) -> tuple[float, float]:
        """Центр камеры, при котором верхняя грань клетки (x,y) — в центре экрана."""
        if not (0 <= x < self.model.w and 0 <= y < self.model.h):
            return self.camera.cx, self.camera.cy
        gz = iso.model_surface_gz(self.model, x, y) + 1
        return x + 0.5 - gz, y + 0.5 - gz

    def _center_iso_cell(self, x: int, y: int) -> None:
        self.camera.cx, self.camera.cy = self._iso_cell_camera(int(x), int(y))

    def _clamp_camera(self, w: int | None = None, h: int | None = None) -> None:
        w = max(self.canvas.winfo_width(), 10) if w is None else int(w)
        h = max(self.canvas.winfo_height(), 10) if h is None else int(h)
        if self._iso_view:
            m = self._iso_metrics(w, h)
            self.camera.clamp_iso(m.hw, m.hh, w, h)
        else:
            self.camera._clamp()

    def _track_camera(self, x: float, y: float) -> None:
        if not self.camera.follow:
            return
        if self._iso_view:
            self._center_iso_cell(int(x), int(y))
        else:
            self.camera.track(x, y)
        self._clamp_camera()

    def _pan_screen(self, dx: float, dy: float, step: float = 1.0) -> None:
        """Панорама по экранным осям (в изометрии — по диагоналям ромба)."""
        if self._iso_view:
            m = self._iso_metrics()
            sx, sy = dx * step, dy * step
            wx = (sx / m.hw + sy / m.hh) / 2.0
            wy = (sy / m.hh - sx / m.hw) / 2.0
            self.camera.pan(wx, wy)
        else:
            self.camera.pan(dx * step, dy * step)
        self._clamp_camera()

    def _iso_selection_points(self, sx0: float, sy0: float, sx1: float, sy1: float,
                              w: int | None = None, h: int | None = None) -> list[float] | None:
        """Рамка выделения в iso — параллелограмм по линиям ромбовой сетки."""
        w = max(self.canvas.winfo_width(), 10) if w is None else int(w)
        h = max(self.canvas.winfo_height(), 10) if h is None else int(h)
        a = self._cell_from_screen(sx0, sy0, w, h)
        b = self._cell_from_screen(sx1, sy1, w, h)
        if a is None or b is None:
            return None
        x0, x1 = sorted((a[0], b[0]))
        y0, y1 = sorted((a[1], b[1]))
        m = self._iso_metrics(w, h)
        corners = ((x0, y0), (x1 + 1, y0), (x1 + 1, y1 + 1), (x0, y1 + 1))
        flat: list[float] = []
        for gx, gy in corners:
            # угол рамки — на поверхности ближайшей клетки карты
            cx = min(max(gx, 0), self.model.w - 1)
            cy = min(max(gy, 0), self.model.h - 1)
            flat.extend(iso.world_to_screen(
                gx, gy, iso.model_surface_gz(self.model, cx, cy) + 1, m))
        return flat

    def _toggle_iso_view(self) -> None:
        """Переключает вид, сохраняя клетку в центре экрана."""
        w = max(self.canvas.winfo_width(), 10)
        h = max(self.canvas.winfo_height(), 10)
        if self._iso_view:
            cell = self._cell_from_screen(w / 2, h / 2, w, h)
            if cell is None:
                cell = self.camera.to_cell(w / 2, h / 2, w, h)
        else:
            cell = self.camera.to_cell(w / 2, h / 2, w, h)
        follow = self.camera.follow
        self._iso_view = not self._iso_view
        if self._iso_view:
            self._warm_unit_sprites()
            self._center_iso_cell(cell[0], cell[1])
        else:
            self.camera.center_on(cell[0] + 0.5, cell[1] + 0.5)
        self.camera.follow = follow
        self._clamp_camera(w, h)
        mode = _t("ИЗОМЕТРИЯ") if self._iso_view else _t("ПЛОСКИЙ ВИД")
        self.show_toast(_t("Вид: {0}").format(mode))

    @property
    def iso_view(self) -> bool:
        """Включён ли изометрический вид."""
        return self._iso_view

    def toggle_vim_move_mode(self) -> None:
        self.vim_move_mode = not self.vim_move_mode
        self._vim_count = ""
        self._vim_pending_g = False
        state = _t("ВКЛ") if self.vim_move_mode else _t("ВЫКЛ")
        self.show_toast(_t("Vim-ход: {0}").format(state))
        self._refresh_vim_button()
        self.set_hint(key_hint(self.vim_move_mode))
        self.redraw()

    def _vim_nav_command(self, action: tuple) -> bool:
        count = int(self._vim_count) if self._vim_count else 1
        self._vim_count = ""
        self._vim_pending_g = False
        units = self.model.selected_units() or [self.model.main_unit]
        moved_any = False
        for u in units:
            target = vim_target_cell(action, count, u.x, u.y, self.model.w, self.model.h)
            if not target:
                continue
            tx, ty = target
            if tx == u.x and ty == u.y:
                continue
            u.x, u.y = tx, ty
            u.path = []
            u.target = None
            moved_any = True
        self.camera.track(*self.model.robot)
        self.redraw()
        return True

    def _handle_vim_nav(self, e) -> bool:
        if not self.vim_move_mode or self.overlay:
            self._vim_pending_g = False
            self._vim_count = ""
            return False
        k = (getattr(e, "keysym", "") or "").lower()
        state = int(getattr(e, "state", 0) or 0)
        ctrl = bool(state & 0x4)
        alt = bool(state & 0x20000) or bool(state & 0x8)
        if ctrl or alt:
            self._vim_pending_g = False
            self._vim_count = ""
            return False
        action = vim_nav_action(e, self.vim_move_mode, self._vim_pending_g)
        if action is None:
            if self._vim_count and not (k.isdigit()):
                self._vim_count = ""
            self._vim_pending_g = False
            return False
        name = action[0]
        if name == "vim_digit":
            self._vim_count += action[1]
            self.show_toast(_t("Vim: счёт {0}").format(self._vim_count))
            return True
        if name == "vim_g":
            self._vim_pending_g = True
            return True
        return self._vim_nav_command(action)

    def _refresh_vim_button(self) -> None:
        """Кнопка F4 в шапке игр: показывает текущее состояние Vim-хода."""
        btn = getattr(self, "btn_vim", None)
        if btn is None:
            bar = getattr(self, "toolbar", None)
            if bar is None:
                return
            from stamina.hud import HudButton
            btn = HudButton(
                bar, _t("VIM-ХОД  F4: {0}").format(_t("ВЫКЛ")),
                self.toggle_vim_move_mode, height=34, font_size=10, width=160, color=CYAN,
            )
            btn.pack(side=tk.LEFT, padx=(px(4), 0))
            self.btn_vim = btn
        else:
            state = _t("ВКЛ") if self.vim_move_mode else _t("ВЫКЛ")
            btn.set_text(_t("VIM-ХОД  F4: {0}").format(state))

    def _toggle_mixed_mode(self) -> None:
        """Переключает смешанный режим: Orion-foreman копает и достраивает приоритетную платформу/базу."""
        self.model._mixed_mode = not getattr(self.model, "_mixed_mode", False)
        status = _t("ВКЛ") if self.model._mixed_mode else _t("ВЫКЛ")
        self.show_toast(_t("Смешанный режим {0}").format(status))

    def _toggle_mode(self) -> None:
        """Переключает режим выбранного юнита: manual → autonomous → semi-autonomous → manual."""
        units = self.model.selected_units()
        if not units:
            units = [self.model.main_unit]
        for u in units:
            if u.mode == "manual":
                u.mode = "autonomous"
            elif u.mode == "autonomous":
                u.mode = "semi-autonomous"
            else:
                u.mode = "manual"
            # Сброс автоматических приказов при смене режима
            u.path = []
            u.order = ""
            u.target = None
        if len(units) == 1:
            mode_map = {"manual": _t("РУЧНОЙ"), "autonomous": _t("АВТОНОМНЫЙ"), "semi-autonomous": _t("ПОЛУ-АВТО")}
            self.show_toast(_t("Режим: {0}").format(mode_map.get(units[0].mode, units[0].mode)))
        else:
            self.show_toast(_t("Режим изменён для {0} юнитов").format(len(units)))

    def do_move(self, dx: int, dy: int) -> bool:
        moved = self.model.move(dx, dy)
        self._track_camera(*self.model.robot)
        self.msg = ""
        self.redraw()
        return moved

    def do_move_selected(self, dx: int, dy: int) -> None:
        """Двигает выделенные юниты (или главного, если никого нет) на одну клетку
        в заданном направлении, используя поиск пути A* вокруг препятствий."""
        units = self.model.selected_units() or [self.model.main_unit]
        for u in units:
            tx, ty = u.x + dx, u.y + dy
            if 0 <= tx < self.model.w and 0 <= ty < self.model.h:
                result = self.model.command_move(tx, ty)
                if result.get(u.uid, 0) > 0:
                    self.show_toast(_t("Приказ: идти в {0},{1}").format(tx, ty))
                else:
                    self.show_toast(_t("Путь закрыт: {0},{1}").format(tx, ty))
        self.redraw()

    # -- камера: стрелки, край экрана, миникарта --------------------------------
    def pan_camera(self, dx: int, dy: int, step: float = 2.0) -> None:
        """Сдвинуть камеру стрелками; слежение за отрядом выключается."""
        self._pan_screen(dx, dy, step)
        self.redraw()

    @staticmethod
    def edge_pan_direction(mx: float, my: float, w: int, h: int,
                           margin: int = EDGE_MARGIN) -> tuple[int, int]:
        """Направление панорамы, если курсор у края холста (0 — не у края)."""
        dx = dy = 0
        if mx <= margin:
            dx = -1
        elif mx >= w - margin:
            dx = 1
        if my <= margin:
            dy = -1
        elif my >= h - margin:
            dy = 1
        return dx, dy

    def edge_pan_step(self, w: int | None = None, h: int | None = None,
                      margin: int = EDGE_MARGIN) -> tuple[int, int]:
        """Один шаг панорамы у края по последней позиции курсора."""
        w = max(self.canvas.winfo_width(), 10) if w is None else int(w)
        h = max(self.canvas.winfo_height(), 10) if h is None else int(h)
        mx, my = self._last_mouse
        if point_in_rect(mx, my, self._minimap_rect):
            return 0, 0
        dx, dy = self.edge_pan_direction(mx, my, w, h, margin)
        if dx or dy:
            self._pan_screen(dx, dy, EDGE_PAN_STEP)
            self.redraw()
        return dx, dy

    def _update_edge_pan(self) -> None:
        if self.overlay is not None or self.paused:
            self._stop_edge_pan()
            return
        dx, dy = self.edge_pan_step()
        if not (dx or dy):
            self._stop_edge_pan()
            return
        if self._edge_job is None:
            try:
                self._edge_job = self.after(EDGE_PAN_MS, self._edge_pan_tick)
            except tk.TclError:
                self._edge_job = None

    def _edge_pan_tick(self) -> None:
        self._edge_job = None
        if self.overlay is not None or self.paused:
            return
        dx, dy = self.edge_pan_step()
        if dx or dy:
            try:
                self._edge_job = self.after(EDGE_PAN_MS, self._edge_pan_tick)
            except tk.TclError:
                self._edge_job = None

    def _stop_edge_pan(self) -> None:
        if self._edge_job is not None:
            try:
                self.after_cancel(self._edge_job)
            except tk.TclError:
                pass
            self._edge_job = None

    def _minimap_jump(self, sx: float, sy: float) -> None:
        """Клик по миникарте ставит камеру в соответствующую клетку карты."""
        if self._minimap_rect is None:
            return
        gx, gy = minimap_click_to_world(sx, sy, self._minimap_rect,
                                        self.model.w, self.model.h)
        if self._iso_view:
            self._center_iso_cell(int(gx), int(gy))
            self.camera.follow = False
        else:
            self.camera.center_on(gx, gy)
        self._clamp_camera()
        self.redraw()

    def do_dig(self) -> str:
        """Dig for all selected units (or main unit if none selected)."""
        selected = self.model.selected_units()
        if not selected:
            # Use main unit at robot position
            x, y = self.model.robot
            result = self.model.dig_at(x, y, self.model.main_unit)
            dug_cells = [(x, y)]
        else:
            results = []
            dug_cells = []
            for u in selected:
                # работа зависит от уровня: старшие машины снимают больше слоёв
                result = self.model.dig_at(u.x, u.y, u, u.work)
                results.append(result)
                dug_cells.append((u.x, u.y))
            # Use the first non-"ok" result for message, or "ok" if all ok
            result = next((r for r in results if r != "ok"), "ok")
        if result == "site":
            self.msg = _t("Здесь стройплощадка")
        elif result == "too_deep":
            self.msg = _t("Слой недоступен для A1")
        elif result == "hold_full":
            self.msg = _t("Отсек грунта полон — нажми E")
        elif result == "spring":
            self.msg = _t("Здесь источник воды — копать нельзя")
        else:
            self.msg = ""
        found = self.model.last_find
        if found:
            self.show_toast(self.find_text(found["res"]), bool(found["first"]))
            try:
                save_blueprint(self.model)
            except Exception:  # noqa: BLE001
                pass
        self._track_camera(*self.model.robot)
        # Redraw only the cells that were dug
        for x, y in dug_cells:
            self.redraw_cell(x, y)
        return result

    def do_place_block(self) -> tuple[bool, str]:
        """Укладка блока в текущей клетке выделенного юнита (или главного)."""
        unit = self.model.active_unit()
        x, y = unit.x, unit.y
        success, msg = self.model.try_place_block(x, y, unit)
        if success:
            self.msg = msg
            self.show_toast(msg)
            self.set_score(len(self.model.blocks) + len(self.model.platform_blocks))
        else:
            # более полезная подсказка
            cap = self.model._hold_cap()
            if unit.holds.get("soil", 0) < cap:
                self.msg = _t("Соберите {0} грунта (Пробел)").format(cap - unit.holds.get("soil", 0))
            else:
                # подсказываем, где ближайшая платформа
                prio = self.model.get_priority_platform()
                if prio and not prio.complete:
                    rx, ry = self.model.robot
                    # направление к платформе
                    cx, cy = prio.center
                    dx = "→" if cx > rx else "←" if cx < rx else ""
                    dy = "↓" if cy > ry else "↑" if cy < ry else ""
                    self.msg = _t("Платформа {0} {1}{2} (B — план, Tab — приоритет)").format(
                        resource_name(prio.resource), dx, dy)
                else:
                    self.msg = _t("Нельзя уложить: {0}").format(msg)
        self._track_camera(*self.model.robot)
        save_blueprint(self.model)
        self.redraw()
        return success, msg

    def do_unload(self) -> str:
        """Выгрузка грунта на стройплощадку (E при полном отсеке)."""
        unit = self.model.active_unit()
        result = self.model.unload(unit)
        if result == "not_full":
            cap = self.model._hold_cap()
            self.msg = _t("Отсек не полон — набери {0} грунта").format(cap - unit.holds.get("soil", 0))
        elif result == "ok":
            self.msg = _t("Блок уложен")
        elif result == "complete":
            self.msg = _t("Платформа завершена — стены открыты!")
        elif result == "done":
            self.msg = _t("Все блоки уже уложены")
        self.set_score(len(self.model.blocks) + len(self.model.platform_blocks))
        self._track_camera(*self.model.robot)
        save_blueprint(self.model)
        self.redraw()
        return result

    def toggle_build_plan(self) -> str | None:
        self.overlay = None if self.overlay == "build_plan" else "build_plan"
        self.redraw()
        return self.overlay

    def cycle_priority(self) -> None:
        """Переключает приоритет на следующую незавершённую платформу."""
        platforms = [p for p in self.model.platforms if not p.complete]
        if not platforms:
            return
        # находим текущую приоритетную
        current = None
        for i, p in enumerate(platforms):
            if p.priority > 0:
                current = i
                break
        # снимаем приоритет у текущей
        if current is not None:
            self.model.set_platform_priority(platforms[current].resource, platforms[current].center, 0)
        # ставим приоритет на следующую
        next_idx = (current + 1) % len(platforms) if current is not None else 0
        next_p = platforms[next_idx]
        self.model.set_platform_priority(next_p.resource, next_p.center, 1)
        self.show_toast(_t("Приоритет: {0} ({1},{2})").format(
            resource_name(next_p.resource), next_p.center[0], next_p.center[1]))
        self.redraw()

    # -- галерея платформ ------------------------------------------------------
    def toggle_gallery(self) -> str | None:
        self.overlay = None if self.overlay == "gallery" else "gallery"
        if self.overlay == "gallery":
            # инициализируем на первом найденном ресурсе или воде
            found = self.model.found_types()
            self._gallery_resource = found[0] if found else "water"
            self._gallery_variant = 0
            self._gallery_view_3d = False
            self._gallery_level = self.model.standing.current_level
        self.redraw()
        return self.overlay

    def _gallery_change_resource(self, direction: int) -> None:
        resources = RESOURCES
        idx = resources.index(self._gallery_resource) if self._gallery_resource in resources else 0
        idx = (idx + direction) % len(resources)
        self._gallery_resource = resources[idx]
        self._gallery_variant = 0
        self.redraw()

    def _gallery_change_variant(self, direction: int) -> None:
        variants = PLATFORM_VARIANTS.get(self._gallery_resource, ())
        if not variants:
            return
        unlocked = get_unlocked_variants(self._gallery_resource)
        if not unlocked:
            return
        # циклим только по разблокированным
        try:
            idx = unlocked.index(self._gallery_variant)
        except ValueError:
            idx = 0
        idx = (idx + direction) % len(unlocked)
        self._gallery_variant = unlocked[idx]
        self.redraw()

    def _gallery_toggle_3d(self) -> None:
        self._gallery_view_3d = not self._gallery_view_3d
        self.redraw()

    # -- уведомления -----------------------------------------------------------
    @staticmethod
    def find_text(res: str) -> str:
        if res == "water":
            return _t("Отлично, нашёл источник воды!")
        return _t("Нашёл ресурс: {0}").format(resource_name(res))

    def show_toast(self, text: str, bright: bool = False) -> None:
        self._clear_toast()
        self.toast = (text, bright)
        try:
            self._toast_job = self.after(TOAST_MS, self._toast_done)
        except tk.TclError:
            self._toast_job = None
        try:
            self.redraw()
        except tk.TclError:
            pass

    def _toast_done(self) -> None:
        self._toast_job = None
        self.toast = None
        try:
            self.redraw()
        except tk.TclError:
            pass

    def _clear_toast(self) -> None:
        if self._toast_job is not None:
            try:
                self.after_cancel(self._toast_job)
            except tk.TclError:
                pass
            self._toast_job = None
        self.toast = None

    def _on_canvas_click(self, e: tk.Event) -> None:
        """Обработка кликов по холсту: кнопка 'Language boost' в галерее."""
        if self.overlay != "gallery":
            return
        # проверяем, попал ли клик в кнопку "Учить английский"
        # кнопка находится в левой части, под описанием тиров
        # примерные координаты: x=pad..pad+180, y=после описаний
        # проще: ищем тег
        item = self.canvas.find_closest(e.x, e.y)
        if item:
            tags = self.canvas.gettags(item[0])
            if "lang_boost_btn" in tags:
                self.close_overlay()
                # переключаемся на английский
                if hasattr(self.app, "open_english"):
                    self.app.open_english()
                return

    # -- кнопки HUD: режимы и «Сформировать» ----------------------------------
    _MODE_LABELS = (
        ("manual", "РУЧНОЙ"),
        ("autonomous", "АВТО"),
        ("semi-autonomous", "ПОЛУ-АВТО"),
    )

    def _set_unit_mode(self, uid: str, mode: str) -> None:
        """Переключить режим одного юнита и сразу записать его в чертёж."""
        if mode not in dict(self._MODE_LABELS):
            return
        unit = self.model.unit_by_uid(uid)
        if unit is None:
            return
        unit.mode = mode
        unit.path = []
        unit.order = ""
        unit.target = None
        self.model.set_active_unit(unit)
        save_blueprint(self.model)
        label = _t(dict(self._MODE_LABELS)[mode])
        self.show_toast(_t("{0}: {1}").format(unit.name, label), True)

    def _form_stage(self) -> None:
        """Кнопка «Сформировать»: готовит текущий этап и сохраняет чертёж."""
        ok, msg = self.model.form_current_stage()
        self.msg = msg
        save_blueprint(self.model)
        self.show_toast(msg, ok)

    def _hud_button_tags(self, x: float, y: float) -> tuple[str, ...]:
        """Найти кнопку HUD под курсором (клик по тексту тоже считается)."""
        for item in reversed(self.canvas.find_withtag("hud_button")):
            box = self.canvas.bbox(item)
            if box is None:
                continue
            if box[0] <= x <= box[2] and box[1] <= y <= box[3]:
                return tuple(self.canvas.gettags(item))
        return ()

    def _handle_hud_click(self, e: tk.Event) -> bool:
        if self.overlay is not None or self.paused:
            return False
        tags = self._hud_button_tags(e.x, e.y)
        for tag in tags:
            if tag.startswith("mode:"):
                _, uid, mode = tag.split(":", 2)
                self._set_unit_mode(uid, mode)
                return True
            if tag == "form_stage":
                self._form_stage()
                return True
        return False

    def _draw_mode_controls(self, selected: list, ty: float) -> float:
        """Общие кликабельные чекбоксы режимов и кнопка «Сформировать».

        Возвращает Y под кнопкой, чтобы обе карты (плоская и изо) клали
        остальной HUD на одно и то же место.
        """
        c = self.canvas
        c.create_text(px(10), ty, text=_t("РЕЖИМ:"), fill=CYAN, anchor="nw",
                      font=theme.font(9, True))
        ty += px(15)
        for u in selected[:3]:
            for col, (mode_key, mode_label) in enumerate(self._MODE_LABELS):
                checked = u.mode == mode_key
                tags = ("hud_button", "mode_checkbox", f"mode:{u.uid}:{mode_key}")
                box_x = px(10 + col * 72)
                box_y = ty
                box_size = px(11)
                c.create_rectangle(box_x, box_y, box_x + box_size, box_y + box_size,
                                   outline=GREEN if checked else MUTED,
                                   width=2 if checked else 1, tags=tags)
                if checked:
                    c.create_line(box_x + 2, box_y + box_size // 2,
                                  box_x + box_size // 2, box_y + box_size - 2,
                                  fill=GREEN, width=2, tags=tags)
                    c.create_line(box_x + box_size // 2, box_y + box_size - 2,
                                  box_x + box_size - 2, box_y + 2,
                                  fill=GREEN, width=2, tags=tags)
                c.create_text(box_x + box_size + px(3), box_y, text=_t(mode_label),
                              fill=TEXT if checked else MUTED, anchor="nw",
                              font=theme.font(8, checked), tags=tags)
            ty += px(16)

        ty += px(3)
        bx0, by0 = px(10), ty
        bx1, by1 = px(120), ty + px(19)
        tags = ("hud_button", "form_stage")
        c.create_rectangle(bx0, by0, bx1, by1, fill=BG2, outline=AMBER, width=1,
                           tags=tags)
        c.create_text((bx0 + bx1) / 2, (by0 + by1) / 2, text=_t("СФОРМИРОВАТЬ"),
                      fill=TEXT, anchor="center", font=theme.font(9, True), tags=tags)
        return by1 + px(8)

    # -- колесо --------------------------------------------------------------
    def on_wheel(self, direction: int, ctrl: bool, shift: bool,
                 x: int | None = None, y: int | None = None) -> None:
        ov = getattr(self, "help_overlay", None)
        if ov is not None and ov.is_visible():
            return
        if self.overlay is not None:
            return                       # инструкция/находки не прокручиваются
        w = max(self.canvas.winfo_width(), 10)
        h = max(self.canvas.winfo_height(), 10)
        if ctrl:
            # масштаб вокруг указателя мыши
            if self._iso_view:
                self._iso_zoom = apply_zoom(direction,
                    self._last_mouse[0] if x is None else x,
                    self._last_mouse[1] if y is None else y, w, h,
                    self.camera, self._iso_zoom,
                    self.model.dug, self.model.w, self.model.h,
                    elev_grid=self.model.elev)
                self._clamp_camera(w, h)
            else:
                self.camera.zoom_at(direction, self._last_mouse[0] if x is None else x,
                                    self._last_mouse[1] if y is None else y, w, h)
        elif shift:
            self._pan_screen(2 * direction, 0, 1.0)
        else:
            self._pan_screen(0, 2 * direction, 1.0)
        self.redraw()

    def _wheel_event(self, e: tk.Event) -> str:
        state = getattr(e, "state", 0) or 0
        self._last_mouse = (int(getattr(e, "x", 0)), int(getattr(e, "y", 0)))
        self.on_wheel(wheel_router.direction(e), bool(state & 0x4), bool(state & 0x1),
                      self._last_mouse[0], self._last_mouse[1])
        return "break"

    def _on_motion(self, e: tk.Event) -> None:
        self._last_mouse = (int(e.x), int(e.y))
        self._update_edge_pan()

    # -- мышь: выделение рамкой и приказ --------------------------------
    def _on_rmb_down(self, e: tk.Event) -> str:
        if self.overlay is not None or self.paused:
            return ""
        w = max(self.canvas.winfo_width(), 10)
        h = max(self.canvas.winfo_height(), 10)
        self._rmb_start = (float(e.x), float(e.y))
        self._rmb_cell = self._cell_from_screen(e.x, e.y, w, h)
        return "break"

    def _on_rmb_drag(self, e: tk.Event) -> str:
        # RMB drag does nothing (no selection rectangle)
        if self._rmb_start is not None:
            return "break"
        return ""

    def _on_rmb_up(self, e: tk.Event) -> str:
        start = self._rmb_start
        self._rmb_start = None
        if start is None or self.overlay is not None or self.paused:
            return ""
        w = max(self.canvas.winfo_width(), 10)
        h = max(self.canvas.winfo_height(), 10)
        cell = self._cell_from_screen(e.x, e.y, w, h)
        if cell is not None:
            tx, ty = cell
        else:
            tx, ty = -1, -1
        if 0 <= tx < self.model.w and 0 <= ty < self.model.h:
            # RMB click: order selected units to move (не выделяет, не box-select)
            result = self.model.command_move(tx, ty)
            n = sum(1 for v in result.values() if v)
            self.show_toast(_t("Приказ: идти в {0},{1} ({2})").format(tx, ty, n))
        self.redraw()
        return "break"

    def _on_lmb_down(self, e: tk.Event) -> str:
        if self.paused:
            return ""
        if self.overlay == "gallery":
            # gallery button handling from _on_canvas_click
            item = self.canvas.find_closest(e.x, e.y)
            if item:
                tags = self.canvas.gettags(item[0])
                if "lang_boost_btn" in tags:
                    self.close_overlay()
                    if hasattr(self.app, "open_english"):
                        self.app.open_english()
                    return ""
                for tag in tags:
                    if tag.startswith("gallery_level:"):
                        level = tag.split(":", 1)[1]
                        if level in strategy.LEVELS:
                            self._gallery_level = level
                            self.redraw()
                        return ""
        if self.overlay is not None:
            return ""
        if self._handle_hud_click(e):
            return "break"
        if point_in_rect(e.x, e.y, self._minimap_rect):
            self._minimap_press = True
            self._lmb_start = None
            self._minimap_jump(e.x, e.y)
            return "break"
        self._lmb_start = (float(e.x), float(e.y))
        self._lmb_cell = self._cell_from_screen(e.x, e.y)
        self._lmb_box = None
        return "break"

    def _on_lmb_drag(self, e: tk.Event) -> str:
        if self._minimap_press:
            self._minimap_jump(e.x, e.y)
            return "break"
        if self._lmb_start is None:
            return ""
        x0, y0 = self._lmb_start
        if abs(e.x - x0) + abs(e.y - y0) < 6 and self._lmb_box is None:
            return "break"
        if self._lmb_box is not None:
            self.canvas.delete(self._lmb_box)
        if self._iso_view:
            points = self._iso_selection_points(x0, y0, e.x, e.y)
            if points is None:
                return "break"
            self._lmb_box = self.canvas.create_line(
                *points, points[0], points[1], fill=GREEN, width=2,
                dash=(4, 2), tags="selbox")
        else:
            self._lmb_box = self.canvas.create_rectangle(
                x0, y0, e.x, e.y, outline=GREEN, width=2, dash=(4, 2), tags="selbox")
        return "break"

    def _on_lmb_up(self, e: tk.Event) -> str:
        if self._minimap_press:
            self._minimap_press = False
            return "break"
        start = self._lmb_start
        self._lmb_start = None
        if self._lmb_box is not None:
            self.canvas.delete(self._lmb_box)
            self._lmb_box = None
        if start is None or self.overlay is not None or self.paused:
            return ""
        w = max(self.canvas.winfo_width(), 10)
        h = max(self.canvas.winfo_height(), 10)
        x0, y0 = start
        if abs(e.x - x0) + abs(e.y - y0) >= 6:
            # box select
            first = self._cell_from_screen(x0, y0, w, h)
            last = self._cell_from_screen(e.x, e.y, w, h)
            if first is None or last is None:
                return "break"
            ax, ay = first
            bx, by = last
            picked = self.model.select_rect(ax, ay, bx, by)
            self.show_toast(_t("Выделено терраформеров: {0}").format(len(picked)))
        else:
            # LMB click - select unit or clear selection
            cell = self._cell_from_screen(e.x, e.y, w, h)
            if cell is None:
                return "break"
            tx, ty = cell
            if 0 <= tx < self.model.w and 0 <= ty < self.model.h:
                unit = self.model.unit_at(tx, ty)
                if unit is not None:
                    self.model.select_unit(unit)
                    self.show_toast(_t("Выделено терраформеров: {0}").format(1))
                else:
                    self.model.clear_selection()
        self.redraw()
        return "break"

    def _on_mmb_down(self, e: tk.Event) -> str:
        self._mmb_last = (float(e.x), float(e.y))
        return "break"

    def _on_mmb_drag(self, e: tk.Event) -> str:
        if self._mmb_last is None:
            return ""
        lx, ly = self._mmb_last
        if self._iso_view:
            self._pan_screen(-(e.x - lx), -(e.y - ly), 1.0)
        else:
            cell = max(self.camera.cell_px(), 1.0)
            self.camera.pan(-(e.x - lx) / cell, -(e.y - ly) / cell)
            self._clamp_camera()
        self._mmb_last = (float(e.x), float(e.y))
        self.redraw()
        return "break"

    def _on_mmb_up(self, e: tk.Event) -> str:
        self._mmb_last = None
        return "break"

    # -- оверлеи заданий и стройки --------------------------------------
    def toggle_missions(self) -> str | None:
        self.overlay = None if self.overlay == "missions" else "missions"
        if self.overlay == "missions":
            self.model.mission_book.mark_read()
        self.redraw()
        return self.overlay

    def toggle_structures(self) -> str | None:
        self.overlay = None if self.overlay == "structures" else "structures"
        self.redraw()
        return self.overlay

    def _structure_rows(self) -> list[strategy.Structure]:
        return list(strategy.STRUCTURES.values())

    def _available_structures(self) -> list[strategy.Structure]:
        unit = (self.model.selected_units() or [self.model.main_unit])[0]
        return [s for s in strategy.STRUCTURES.values()
                if strategy.structure_available(s.key, unit.level, self.model.developer)]

    def _struct_change(self, direction: int) -> None:
        items = self._structure_rows()
        if not items:
            return
        self._struct_index = (self._struct_index + direction) % len(items)
        self.redraw()

    def _struct_build(self) -> None:
        items = self._structure_rows()
        if not items:
            return
        spec = items[self._struct_index % len(items)]
        ok, msg = self.model.build_structure(spec.key)
        self.msg = msg
        self.show_toast(msg, ok)
        save_blueprint(self.model)
        self.redraw()

    # -- отрисовка -----------------------------------------------------------
    def _layer_color(self, depth: int) -> str:
        if depth <= 0:
            return SOIL
        if depth == 1:
            return CLAY
        if depth == 2:
            return METAL
        return DUG_OUT

    def redraw_cell(self, x: int, y: int) -> None:
        """Redraw a single cell at (x, y) in correct z-order:
        terrain → deposit → foundation/blueprint → fog tint → units."""
        if self._iso_view:
            self._redraw_iso_cell(x, y)
            return
        c = self.canvas
        model = self.model
        cam = self.camera
        w = max(c.winfo_width(), 10)
        h = max(c.winfo_height(), 10)
        cell = max(cam.cell_px(), 4.0)

        # Only redraw if cell is on screen
        sx, sy = cam.to_screen(x, y, w, h)
        if sx + cell < 0 or sx > w or sy + cell < 0 or sy > h:
            return

        # Delete old cell items
        c.delete(f"cell_{x}_{y}")

        # If not explored, draw fog
        if (x, y) not in model.explored:
            c.create_rectangle(sx, sy, sx + cell, sy + cell,
                               fill=BG, outline="",
                               tags=(f"cell_{x}_{y}",))
            return

        # 1. Terrain (base layer)
        color = self._layer_color(model.dug[y][x])
        visible = model.visible_cells()
        if (x, y) not in visible:
            color = blend(color, BG, 0.62)
        c.create_rectangle(sx, sy, sx + cell, sy + cell,
                           fill=color, outline=blend(color, BG2, 0.45),
                           tags=(f"cell_{x}_{y}",))

        # 2. Deposit (if visible)
        if (x, y) in model.finds and deposit_is_visible(model, x, y):
            res, layer = model.finds[(x, y)]
            if res == "water":
                c.create_oval(sx + cell * 0.18, sy + cell * 0.18,
                              sx + cell * 0.82, sy + cell * 0.82,
                              fill=SPRING, outline=TEXT, width=1,
                              tags=(f"cell_{x}_{y}",))
            else:
                mx, my, r = sx + cell / 2, sy + cell / 2, cell * 0.16
                c.create_polygon(mx, my - r, mx + r, my, mx, my + r, mx - r, my,
                                 fill=GREEN, outline="",
                                 tags=(f"cell_{x}_{y}",))

        # 3. Foundation/blueprint blocks
        if (x, y) in model.blocks or (x, y) in model.platform_blocks:
            block_fill = blend(AMBER, TEXT, 0.25)
            c.create_rectangle(sx + 2, sy + 2, sx + cell - 2, sy + cell - 2,
                               fill=block_fill, outline=AMBER, width=2,
                               tags=(f"cell_{x}_{y}",))

        # 4. Site outline (construction site)
        if (x, y) in model.site_cells():
            c.create_rectangle(sx + 2, sy + 2, sx + cell - 2, sy + cell - 2,
                               outline=AMBER, dash=(3, 3), width=1,
                               tags=(f"cell_{x}_{y}",))

        # 5. Units on this cell
        for u in model.units:
            if u.x == x and u.y == y:
                self._draw_unit_on_cell(c, sx, sy, cell, u, tags=(f"cell_{x}_{y}",))
                break

    def redraw(self) -> None:
        c = self.canvas
        c.delete("all")
        self._minimap_rect = None
        w = max(c.winfo_width(), 10)
        h = max(c.winfo_height(), 10)
        c.create_rectangle(0, 0, w, h, fill=BG2, outline="")

        if self._iso_view:
            self._draw_iso(w, h)
            # HUD и оверлеи рисуются в _draw_iso через _draw_hud
            self._draw_overlays(w, h)
            return

        model = self.model
        cam = self.camera
        cell = max(cam.cell_px(), 4.0)
        half_w = w / (2.0 * cell)
        half_h = h / (2.0 * cell)
        x0 = max(0, int(math.floor(cam.cx - half_w)) - 1)
        x1 = min(model.w - 1, int(math.ceil(cam.cx + half_w)) + 1)
        y0 = max(0, int(math.floor(cam.cy - half_h)) - 1)
        y1 = min(model.h - 1, int(math.ceil(cam.cy + half_h)) + 1)

        visible = model.visible_cells()
        explored = model.explored

        for y in range(y0, y1 + 1):
            row = model.dug[y]
            for x in range(x0, x1 + 1):
                sx, sy = cam.to_screen(x, y, w, h)
                if (x, y) not in explored:
                    # туман: карта большая, видна только разведанная часть
                    c.create_rectangle(sx, sy, sx + cell, sy + cell, fill=BG, outline="")
                    continue
                color = self._layer_color(row[x])
                if (x, y) not in visible:
                    color = blend(color, BG, 0.62)      # разведано, но сейчас не видно
                c.create_rectangle(sx, sy, sx + cell, sy + cell,
                                   fill=color, outline=blend(color, BG2, 0.45))

        # открытые находки и находки на построенных платформах
        for (x, y), (res, layer) in model.finds.items():
            if not deposit_is_visible(model, x, y):
                continue
            if not (x0 <= x <= x1 and y0 <= y <= y1):
                continue
            sx, sy = cam.to_screen(x, y, w, h)
            if res == "water":
                c.create_oval(sx + cell * 0.18, sy + cell * 0.18, sx + cell * 0.82, sy + cell * 0.82,
                              fill=SPRING, outline=TEXT, width=1)
            else:
                mx, my, r = sx + cell / 2, sy + cell / 2, cell * 0.16
                c.create_polygon(mx, my - r, mx + r, my, mx, my + r, mx - r, my,
                                 fill=GREEN, outline="")

        # контур стройплощадки
        for x, y in model.site_cells():
            px_, py_ = cam.to_screen(x, y, w, h)
            c.create_rectangle(px_ + 2, py_ + 2, px_ + cell - 2, py_ + cell - 2,
                               outline=AMBER, dash=(3, 3), width=1)

        # уложенные блоки (фундамент + платформы)
        block_fill = blend(AMBER, TEXT, 0.25)
        for x, y in model.blocks:
            px_, py_ = cam.to_screen(x, y, w, h)
            c.create_rectangle(px_ + 2, py_ + 2, px_ + cell - 2, py_ + cell - 2,
                               fill=block_fill, outline=AMBER, width=2)
        # блоки платформ добычи — тот же стиль
        for x, y in model.platform_blocks:
            px_, py_ = cam.to_screen(x, y, w, h)
            c.create_rectangle(px_ + 2, py_ + 2, px_ + cell - 2, py_ + cell - 2,
                               fill=block_fill, outline=AMBER, width=2)

        # граница поля
        bx0, by0 = cam.to_screen(0, 0, w, h)
        bx1, by1 = cam.to_screen(model.w, model.h, w, h)
        c.create_rectangle(bx0, by0, bx1, by1, outline=LINE, width=2)

        # призрачный паттерн приоритетной платформы на карте
        self._draw_priority_ghost(w, h, cell, cam, x0, x1, y0, y1)

        self._draw_buildings(w, h, cell)
        self._draw_worm(w, h, cell)
        self._draw_units(w, h, cell)

        # подсказка платформы, если робот стоит на открытой находке
        self._draw_platform_hint(w, h, cell)

        # верхняя панель — всегда в экранных координатах, на тёмной подложке
        # Рисуем фон ПЕРВЫМ, сохраняем id, и перерисуем coords в конце по реальному ty
        found = sum(model.finds_count.values())
        bg_id = c.create_rectangle(0, 0, px(230), px(8), fill=BG, outline=LINE)
        ty = px(8)
        level_name = model.standing.current_level
        allowed_h = strategy.max_height(level_name)
        unit = model.active_unit()
        cap = model._hold_cap()
        lines = (
            (_t("Учебная смена / тренажёр"), TEXT, True),
            (f"Уровень {level_name} · высота до {allowed_h}", AMBER, True),
            (_t("Грунт {0}/{1}").format(unit.holds.get("soil", 0), cap), MUTED, False),
            (_t("Фундамент {0}/{1}").format(*model.progress()), MUTED, False),
            (_t("Находки {0}").format(found), MUTED, False),
            (f"Кредиты {model.credits}", GREEN, False),
            (f"Отряд {len(model.units)}", MUTED, False),
            (_t("Масштаб {0}%").format(int(round(cam.zoom * 100))), MUTED, False),
        )
        for text, color, bold in lines:
            c.create_text(px(10), ty, text=text, fill=color, anchor="nw",
                          font=theme.font(10, bold))
            ty += px(16)

        # Режим выбранного юнита — кликабельные чекбоксы и «Сформировать»
        selected = model.selected_units()
        if not selected:
            selected = [model.main_unit]
        ty = self._draw_mode_controls(selected, ty + px(4))

        # задания: сколько выполнено и сколько непрочитанных тревог
        book = model.mission_book
        done = book.done_count()
        total = len(book.missions)
        mark = " ●" if book.unread else ""
        c.create_text(px(10), ty, text=f"ЗАДАНИЯ {done}/{total}{mark}",
                      fill=GREEN if done else MUTED, anchor="nw", font=theme.font(9, True))
        ty += px(15)
        if unit.holds.get(strategy.SPICE, 0):
            c.create_text(px(10), ty, text=f"Специя {unit.holds.get(strategy.SPICE, 0)}",
                          fill=AMBER, anchor="nw", font=theme.font(9, True))
            ty += px(14)

        # прогресс платформ в HUD
        active_platforms = [p for p in model.platforms if not p.complete]
        if active_platforms:
            ty += px(4)
            c.create_text(px(10), ty, text=_t("ПЛАТФОРМЫ:"), fill=CYAN, anchor="nw",
                          font=theme.font(9, True))
            ty += px(14)
            for p in active_platforms[:3]:  # показываем до 3
                prio_mark = " ★" if p.priority > 0 else ""
                pct = p.progress_pct()
                fill = GREEN if pct == 100 else AMBER if pct > 0 else MUTED
                c.create_text(px(10), ty,
                              text=f"{resource_name(p.resource)[:10]} {pct}% · h{p.height}{prio_mark}",
                              fill=fill, anchor="nw", font=theme.font(8))
                ty += px(13)

        if model.walls_open:
            c.create_text(px(10), ty, text=_t("СТЕНЫ ОТКРЫТЫ"), fill=GREEN, anchor="nw",
                          font=theme.font(11, True))
            ty += px(16)

        # визуальная шкала прогресса языка — возвращает нижнюю Y
        ty = self._draw_language_progress_bar(w, h, ty + px(10))
        ty = self._draw_reminders(ty)

        # расширяем фон панели под реальный контент
        c.coords(bg_id, 0, 0, px(230), ty)

        if self.overlay is None and not self.paused:
            self._draw_minimap(w, h)

        bar_top = self._draw_key_hint(w, h)
        if self.msg:
            c.create_text(px(10), bar_top - px(6), text=self.msg, fill=AMBER, anchor="sw",
                          font=theme.font(10, True))
        if self.toast:
            self._draw_toast(w)

        if self.overlay == "help":
            self._draw_help(w, h)
        elif self.overlay == "finds":
            self._draw_finds(w, h)
        elif self.overlay == "gallery":
            self._draw_gallery(w, h)
        elif self.overlay == "missions":
            self._draw_missions(w, h)
        elif self.overlay == "structures":
            self._draw_structures(w, h)
        elif self.paused:
            self.draw_overlay(_t("ПАУЗА"))

    def _draw_key_hint(self, w: int, h: int) -> int:
        """Одна строка подсказки внизу; шрифт уменьшается, если окно узкое. Возвращает верх полосы."""
        c = self.canvas
        text = key_hint(self.vim_move_mode)
        for size in (10, 9, 8):
            tid = c.create_text(px(10), h - px(6), text=text, fill=TEXT, anchor="sw",
                                font=theme.font(size), tags="keyhint")
            bb = c.bbox(tid)
            if not bb or bb[2] <= w - px(10) or size == 8:
                break
            c.delete(tid)
        self.hint_font_size = size
        bb = c.bbox(tid) or (0, h - px(24), w, h)
        top = bb[1] - px(4)
        back = c.create_rectangle(0, top, w, h, fill=BG, outline=LINE, tags="keyhint")
        c.tag_lower(back, tid)
        return top

    @staticmethod
    def _upgrade_display_names() -> dict[str, str]:
        """Возвращает локализованные имена апгрейдов по их id."""
        return {
            "soil_compactor": _t("Пресс для грунта"),
            "auto_unloader": _t("Автовыгрузка"),
            "water_purifier": _t("Очистка воды"),
            "yield_booster": _t("Усилитель добычи"),
            "remote_control": _t("Дистанционное управление"),
            "logistics_network": _t("Логистическая сеть"),
            "auto_builder": _t("Автостроитель"),
            "terraform_core": _t("Ядро терраформирования"),
        }

    def _reminder_lines(self) -> tuple[str, str]:
        """Две спокойные подсказки: что нужно и что можно прямо сейчас."""
        model = self.model
        level = model.standing.current_level
        pending = [m for m in model.mission_book.by_level(level) if not m.done]
        if pending:
            need = _t("НУЖНО: {0}").format(pending[0].title)
        elif not model.walls_open:
            need = _t("НУЖНО: уложить блоки фундамента ({0}/{1})").format(*model.progress())
        else:
            need = _t("НУЖНО: закрыть задания уровня")

        unit = model.active_unit()
        complete, total = model.progress()
        if unit.holds.get("soil", 0) >= model._hold_cap() and complete < total:
            can = _t("МОЖНО: уложить блок (E)")
        elif any(not p.complete for p in model.platforms):
            can = _t("МОЖНО: построить платформу (G)")
        else:
            level_name = model.standing.current_level
            affordable = [spec.title for key, spec in strategy.STRUCTURES.items()
                          if model.credits >= spec.cost
                          and strategy.structure_available(key, level_name, model.developer)]
            can = (_t("МОЖНО: построить {0} (N)").format(affordable[0])
                   if affordable else _t("МОЖНО: копайте грунт (Пробел)"))
        return need, can

    def _draw_reminders(self, y: int) -> int:
        c = self.canvas
        need, can = self._reminder_lines()
        for text, color in ((need, AMBER), (can, GREEN)):
            y = self._draw_text_stacked(c, px(10), y, text, color, "nw",
                                        theme.font(8, True), width=px(210), pad=2)
        return y + px(2)

    def _draw_language_progress_bar(self, w: int, h: int, y: int) -> int:
        """Шкала из восьми уровней A1…C2: текущий, проценты и что откроется дальше.

        Возвращает нижнюю Y после всего содержимого.
        """
        c = self.canvas
        standing = self.model.standing
        levels = strategy.LEVELS
        current = standing.current
        tier = PROGRESSION_TIERS.get(current.index, PROGRESSION_TIERS[0])
        next_tier = get_next_tier_preview(current.index)

        bar_x = px(10)
        bar_w = px(210)
        bar_h = px(16)
        seg_w = max(1, bar_w // len(levels))

        ty = self._draw_text_stacked(c, bar_x, y, _t("ПРОГРЕСС ЯЗЫКА →"), CYAN, "nw",
                                     theme.font(9, True))
        c.create_rectangle(bar_x, ty, bar_x + bar_w, ty + bar_h, fill=BG2,
                           outline=LINE, tags="langbar")
        bar_y = ty
        ty += bar_h + px(4)

        for i, name in enumerate(levels):
            state = standing.levels[i]
            seg_x = bar_x + i * seg_w
            is_current = name == current.level
            fill = AMBER if is_current else (CYAN if state.unlocked else BG2)
            c.create_rectangle(seg_x + 1, bar_y + 1, seg_x + seg_w - 1, bar_y + bar_h - 1,
                               fill=fill, outline="", tags="langbar")
            # процент внутри сегмента — зелёная полоса снизу
            if state.pct > 0:
                pct_w = int((seg_w - 2) * min(100, state.pct) / 100)
                if pct_w > 0:
                    c.create_rectangle(seg_x + 1, bar_y + bar_h - px(5),
                                       seg_x + 1 + pct_w, bar_y + bar_h - 1,
                                       fill=GREEN, outline="", tags="langbar")
            c.create_text(seg_x + seg_w / 2, bar_y + bar_h / 2 - px(1), text=name,
                          fill=BG if is_current else TEXT, anchor="center",
                          font=theme.font(7, True, mono=True), tags="langbar")

        ty = self._draw_text_stacked(
            c, bar_x, ty,
            f"Сейчас: {current.title} · {current.pct}%",
            TEXT, "nw", theme.font(8, True), width=bar_w)

        unlocked_variants: list[int] = []
        for res in RESOURCES:
            unlocked_variants.extend(tier["platform_variants"].get(res, []))
        max_var = max(unlocked_variants) if unlocked_variants else 0
        robots = ", ".join(tier["robots"])
        upgrade_names = self._upgrade_display_names()
        upgrades_localized = (", ".join(upgrade_names.get(u, u) for u in tier["upgrades"])
                              if tier["upgrades"] else _t("—"))
        ty = self._draw_text_stacked(
            c, bar_x, ty,
            _t("Открыто: варианты до {0} · Роботы: {1} · Апгрейды: {2}").format(
                max_var, robots, upgrades_localized),
            TEXT, "nw", theme.font(8), width=bar_w)

        if next_tier and current.index < len(levels) - 1:
            next_unlocked: list[int] = []
            for res in RESOURCES:
                next_unlocked.extend(next_tier["platform_variants"].get(res, []))
            next_max_var = max(next_unlocked) if next_unlocked else max_var
            next_robots = ", ".join(next_tier["robots"])
            next_upgrades = (", ".join(upgrade_names.get(u, u) for u in next_tier["upgrades"])
                             if next_tier["upgrades"] else _t("—"))
            ty = self._draw_text_stacked(
                c, bar_x, ty,
                _t("След. уровень: варианты до {0} · {1} · {2}").format(
                    next_max_var, next_robots, next_upgrades),
                AMBER, "nw", theme.font(8, True), width=bar_w)
            ty = self._draw_text_stacked(
                c, bar_x, ty,
                f"До уровня {standing.next_level}: {100 - current.pct}%",
                MUTED, "nw", theme.font(7), width=bar_w)

        return ty

    def _draw_toast(self, w: int) -> None:
        c = self.canvas
        text, bright = self.toast
        color = GREEN if bright else AMBER
        tid = c.create_text(w // 2, px(14), text=text, fill=color, anchor="n",
                            font=theme.font(14 if bright else 12, True), tags="toast")
        bb = c.bbox(tid)
        if bb:
            back = c.create_rectangle(bb[0] - px(14), bb[1] - px(6), bb[2] + px(14), bb[3] + px(6),
                                      fill=BG, outline=color, width=2 if bright else 1, tags="toast")
            c.tag_lower(back, tid)

    def _draw_platform_hint(self, w: int, h: int, cell: float) -> None:
        """Рисует мини-схему платформы вокруг ресурса, если робот стоит на этой находке."""
        c = self.canvas
        model = self.model
        rx, ry = model.robot

        # проверяем, стоит ли робот на открытой находке
        if (rx, ry) not in model.revealed:
            return

        res = model.finds.get((rx, ry))
        if not res:
            return
        res = res[0]

        # находим платформу для этого ресурса и центра
        platform = None
        for p in model.platforms:
            if p.resource == res and p.center == (rx, ry):
                platform = p
                break
        if not platform:
            return

        # рисуем мини-схему справа от робота
        sx, sy = self.camera.to_screen(rx, ry, w, h)
        # схема появляется справа от робота
        hint_x = sx + cell + px(8)
        hint_y = sy - px(4)
        max_h = h - hint_y - px(40)  # место под подсказку
        if max_h < px(80):
            hint_y = sy - max_h - px(8)
            if hint_y < px(40):
                hint_y = px(40)

        # границы паттерна
        min_dx = min(dx for dx, _ in platform.pattern) if platform.pattern else -1
        max_dx = max(dx for dx, _ in platform.pattern) if platform.pattern else 1
        min_dy = min(dy for _, dy in platform.pattern) if platform.pattern else -1
        max_dy = max(dy for _, dy in platform.pattern) if platform.pattern else 1
        grid_w = max_dx - min_dx + 1
        grid_h = max_dy - min_dy + 1
        cell_size = min(px(18), max(px(8), min(max_h // max(1, grid_h), px(80) // max(1, grid_w))))

        # заголовок
        unlocked = get_unlocked_variants(res)
        is_unlocked = platform.variant_index in unlocked
        variant_num = unlocked.index(platform.variant_index) + 1 if is_unlocked else platform.variant_index + 1
        total_unlocked = len(unlocked)

        title = _t("Платформа {0}: {1}/{2}").format(
            resource_name(res), variant_num, total_unlocked)
        if not is_unlocked:
            title += " 🔒"
        c.create_text(hint_x, hint_y, text=title, fill=AMBER if is_unlocked else MUTED, anchor="nw",
                      font=theme.font(9, True), tags="hint")
        hint_y += px(18)

        # сетка
        origin_x = hint_x
        origin_y = hint_y

        for dy in range(min_dy, max_dy + 1):
            for dx in range(min_dx, max_dx + 1):
                cx = origin_x + (dx - min_dx) * cell_size
                cy = origin_y + (dy - min_dy) * cell_size
                is_center = (dx == 0 and dy == 0)
                is_block = (dx, dy) in platform.pattern
                is_built = (dx, dy) in platform.built

                if is_center:
                    # центр — находка
                    fill = SPRING if res == "water" else GREEN
                    c.create_rectangle(cx, cy, cx + cell_size, cy + cell_size,
                                       fill=fill, outline=TEXT, width=2, tags="hint")
                    c.create_text(cx + cell_size // 2, cy + cell_size // 2, text="●",
                                  fill=BG, anchor="center", font=theme.font(max(8, cell_size // 2)), tags="hint")
                elif is_block:
                    # клетка платформы
                    if is_built:
                        fill = AMBER
                        outline = TEXT
                    else:
                        fill = blend(AMBER, BG, 0.4) if is_unlocked else MUTED
                        outline = LINE
                    c.create_rectangle(cx + 1, cy + 1, cx + cell_size - 1, cy + cell_size - 1,
                                       fill=fill, outline=outline, width=1, tags="hint")
                    if is_built:
                        c.create_text(cx + cell_size // 2, cy + cell_size // 2, text="█",
                                      fill=BG, anchor="center", font=theme.font(max(8, cell_size // 2)), tags="hint")
                else:
                    # пусто
                    c.create_rectangle(cx, cy, cx + cell_size, cy + cell_size,
                                       fill=BG2, outline=LINE, tags="hint")

        # легенда
        legend_y = origin_y + grid_h * cell_size + px(4)
        c.create_text(hint_x, legend_y, text=_t("● — ресурс   █ — блок   □ — нужно поставить"),
                      fill=MUTED, anchor="nw", font=theme.font(7), tags="hint")
        if not is_unlocked:
            needed_level = next(i for i, t in PROGRESSION_TIERS.items()
                                if platform.variant_index in t["platform_variants"].get(res, ()))
            c.create_text(hint_x, legend_y + px(12),
                          text=_t("🔒 Нужен уровень языка {0}").format(needed_level),
                          fill=AMBER, anchor="nw", font=theme.font(8, True), tags="hint")

    def _draw_priority_ghost(self, w: int, h: int, cell: float, cam, x0: int, x1: int, y0: int, y1: int) -> None:
        """Рисует полупрозрачный призрачный паттерн приоритетной платформы на карте."""
        c = self.canvas
        model = self.model
        prio = model.get_priority_platform()
        if not prio or prio.complete:
            return

        # рисуем только если платформа на экране
        cx, cy = prio.center
        # проверяем, виден ли центр
        min_dx = min(dx for dx, _ in prio.pattern) if prio.pattern else -1
        max_dx = max(dx for dx, _ in prio.pattern) if prio.pattern else 1
        min_dy = min(dy for _, dy in prio.pattern) if prio.pattern else -1
        max_dy = max(dy for _, dy in prio.pattern) if prio.pattern else 1

        for dy in range(min_dy, max_dy + 1):
            for dx in range(min_dx, max_dx + 1):
                x = cx + dx
                y = cy + dy
                if (dx == 0 and dy == 0) or (x, y) not in prio.all_cells_abs():
                    continue
                if not (x0 <= x <= x1 and y0 <= y <= y1):
                    continue
                sx, sy = cam.to_screen(x, y, w, h)
                is_built = (x, y) in prio.built
                if is_built:
                    continue  # уже уложенные блоки рисуются отдельно
                # полупрозрачный призрак
                fill = blend(AMBER, BG2, 0.6)
                c.create_rectangle(sx + 2, sy + 2, sx + cell - 2, sy + cell - 2,
                                   fill=fill, outline=AMBER, width=1, dash=(4, 4), tags="ghost")
                # маленькая стрелка-указатель
                if cell > 16:
                    mx = sx + cell / 2
                    my = sy + cell / 2
                    c.create_text(mx, my, text="▢", fill=AMBER, anchor="center",
                                  font=theme.font(max(8, int(cell * 0.3))), tags="ghost")

        # метка ресурса у центра
        sx, sy = cam.to_screen(cx, cy, w, h)
        c.create_text(sx + cell / 2, sy - cell * 0.3,
                      text=_t("🎯 {0}").format(resource_name(prio.resource)),
                      fill=AMBER, anchor="s", font=theme.font(8, True), tags="ghost")

    def _draw_help(self, w: int, h: int) -> None:
        """Инструкция поверх поля: две колонки; шрифт уменьшается, пока всё не влезет."""
        c = self.canvas
        c.create_rectangle(0, 0, w, h, fill=BG, outline="")
        pad = px(18)
        secs = help_sections()
        half = (len(secs) + 1) // 2
        colw = max(px(160), (w - pad * 3) // 2)
        for size in (11, 10, 9, 8):
            title = c.create_text(w // 2, pad, text=_t("ИНСТРУКЦИЯ · ТРЕНАЖЁР ТЕРРАФОРМЕРА"),
                                  fill=AMBER, anchor="n", font=theme.font(size + 3, True), tags="help")
            top = (c.bbox(title) or (0, 0, 0, pad))[3] + px(10)
            ys = [top, top]
            for i, (head, body) in enumerate(secs):
                col = 0 if i < half else 1
                x = pad + col * (colw + pad)
                hid = c.create_text(x, ys[col], text=head, fill=CYAN, anchor="nw", width=colw,
                                    font=theme.font(size + 1, True), tags="help")
                ys[col] = c.bbox(hid)[3] + px(3)
                bid = c.create_text(x, ys[col], text=body, fill=TEXT, anchor="nw", width=colw,
                                    font=theme.font(size), tags="help")
                ys[col] = c.bbox(bid)[3] + px(10)
            foot = c.create_text(w // 2, h - px(8), text=_t("F1 или Esc — закрыть"), fill=MUTED,
                                 anchor="s", font=theme.font(size, True), tags="help")
            fits = max(ys) <= c.bbox(foot)[1] - px(2)
            if fits or size == 8:
                self.help_fits = fits
                break
            c.delete("help")

    def _draw_finds(self, w: int, h: int) -> None:
        """Отсек «Находки»: найденные типы, количество, зачем нужны; ненайденные — «???»."""
        c = self.canvas
        pw = min(w - px(40), px(760))
        x0 = (w - pw) // 2
        model = self.model
        for size in (11, 10, 9, 8):
            items = []
            y = px(18)
            items.append(c.create_text(w // 2, y, text=_t("ОТСЕК «НАХОДКИ»"), fill=AMBER, anchor="n",
                                       font=theme.font(size + 3, True), tags="finds"))
            y = c.bbox(items[-1])[3] + px(10)
            for res in RESOURCES:
                n = model.finds_count.get(res, 0)
                if n > 0:
                    use, stage = resource_use(res)
                    head = f"{resource_name(res)} × {n}"
                    body = use + "\n" + _t("Пригодится на этапе: {0}").format(stage)
                    hc, bc = GREEN, TEXT
                else:
                    head, body, hc, bc = "???", _t("Ещё не найдено"), MUTED, MUTED
                items.append(c.create_text(x0 + px(16), y, text=head, fill=hc, anchor="nw",
                                           font=theme.font(size + 1, True), tags="finds"))
                y = c.bbox(items[-1])[3] + px(2)
                items.append(c.create_text(x0 + px(16), y, text=body, fill=bc, anchor="nw",
                                           width=pw - px(32), font=theme.font(size), tags="finds"))
                y = c.bbox(items[-1])[3] + px(8)
            items.append(c.create_text(w // 2, y + px(4), text=_t("Q или Esc — закрыть"), fill=MUTED,
                                       anchor="n", font=theme.font(size, True), tags="finds"))
            bottom = c.bbox(items[-1])[3] + px(12)
            if bottom <= h - px(6) or size == 8:
                back = c.create_rectangle(x0, px(6), x0 + pw, min(h - px(2), bottom),
                                          fill=BG, outline=AMBER, width=2, tags="finds")
                c.tag_lower(back, items[0])
                break
            c.delete("finds")

    def _draw_missions(self, w: int, h: int) -> None:
        """Оверлей заданий: уровни слева, задания текущего уровня и тревоги справа."""
        c = self.canvas
        c.create_rectangle(0, 0, w, h, fill=BG, outline="")
        pad = px(16)
        book = self.model.mission_book
        standing = self.model.standing
        c.create_text(w // 2, pad, text="ЗАДАНИЯ · ТРЕВОГИ", fill=AMBER, anchor="n",
                      font=theme.font(14, True), tags="missions")
        top = pad + px(28)

        left_w = min(px(300), w // 3)
        y = top
        c.create_text(pad, y, text="УРОВНИ", fill=CYAN, anchor="nw",
                      font=theme.font(10, True), tags="missions")
        y += px(20)
        for i, name in enumerate(strategy.LEVELS):
            items = book.by_level(name)
            done = sum(1 for m in items if m.done)
            total = len(items)
            state = standing.levels[i]
            is_cur = name == standing.current_level
            complete = bool(total) and done == total
            mark = "✓" if complete else "○"
            color = GREEN if complete else (AMBER if is_cur else (TEXT if state.unlocked else MUTED))
            prefix = "▶ " if is_cur else "  "
            c.create_text(pad, y, text=f"{prefix}{mark} {name} · {done}/{total} · {state.pct}%",
                          fill=color, anchor="nw",
                          font=theme.font(9, is_cur), tags="missions")
            y += px(18)

        c.create_line(pad + left_w, top, pad + left_w, h - px(38), fill=LINE, tags="missions")
        x = pad + left_w + px(16)
        right_w = max(px(120), w - x - pad)
        y = top
        cur = standing.current_level
        y = self._draw_text_stacked(c, x, y, f"ЗАДАНИЯ УРОВНЯ {cur}", CYAN, "nw",
                                    theme.font(10, True), width=right_w)
        stats = self.model.stats()
        for m in book.by_level(cur):
            prog = m.progress(stats)
            head = ("✓ " if m.done else "○ ") + m.title
            y = self._draw_text_stacked(c, x, y, head, GREEN if m.done else TEXT, "nw",
                                        theme.font(9, True), width=right_w)
            body = f"{m.hint}  [{prog}/{m.target}]  +{m.reward_credits} кр."
            y = self._draw_text_stacked(c, x + px(12), y, body, MUTED, "nw",
                                        theme.font(8), width=right_w - px(12))
            y += px(4)

        y += px(4)
        y = self._draw_text_stacked(c, x, y, "ТРЕВОГИ", AMBER, "nw",
                                    theme.font(10, True), width=right_w)
        alerts = book.alerts[-5:]
        if not alerts:
            y = self._draw_text_stacked(c, x, y, "Пока тихо. Копайте и стройте.", MUTED, "nw",
                                        theme.font(8), width=right_w)
        for a in alerts:
            color = {"mission": GREEN, "reward": GREEN, "warn": AMBER}.get(a.kind, MUTED)
            line = a.title + (f" — {a.body}" if a.body else "")
            y = self._draw_text_stacked(c, x, y, line, color, "nw",
                                        theme.font(8), width=right_w)

        c.create_text(w // 2, h - px(8), text="T или Esc — закрыть", fill=MUTED,
                      anchor="s", font=theme.font(9, True), tags="missions")

    def _draw_structures(self, w: int, h: int) -> None:
        """Оверлей стройки: высота, цена, доход и требуемый уровень каждого здания."""
        c = self.canvas
        c.create_rectangle(0, 0, w, h, fill=BG, outline="")
        pad = px(16)
        rows = list(strategy.STRUCTURES.values())
        if not rows:
            return
        self._struct_index %= len(rows)
        unit = (self.model.selected_units() or [self.model.main_unit])[0]
        c.create_text(w // 2, pad, text="СТРОЙКА · ЗДАНИЯ", fill=AMBER, anchor="n",
                      font=theme.font(14, True), tags="structs")
        top = pad + px(28)
        c.create_text(pad, top, text=f"Кредиты: {self.model.credits}", fill=GREEN,
                      anchor="nw", font=theme.font(10, True), tags="structs")
        c.create_text(pad, top + px(16),
                      text=f"Строитель: {unit.name} · высота до {unit.max_height}",
                      fill=TEXT, anchor="nw", font=theme.font(9), tags="structs")

        y = top + px(40)
        row_h = px(22)
        for i, spec in enumerate(rows):
            avail = strategy.structure_available(spec.key, unit.level, self.model.developer)
            afford = self.model.credits >= spec.cost
            selected = i == self._struct_index
            color = GREEN if (avail and afford) else (AMBER if avail else MUTED)
            mark = "✓" if avail else "🔒"
            prefix = "▶ " if selected else "  "
            if selected:
                c.create_rectangle(pad - px(4), y - px(2), w - pad, y + row_h - px(4),
                                   fill=BG2, outline=AMBER, tags="structs")
            c.create_text(pad, y, anchor="nw", fill=color, font=theme.font(9, selected), tags="structs",
                          text=f"{prefix}{mark} {spec.title}  h{spec.height}  "
                               f"{spec.cost} кр · +{spec.income}/тик · {spec.level}+")
            y += row_h

        spec = rows[self._struct_index]
        y += px(6)
        y = self._draw_text_stacked(c, pad, y, spec.hint, TEXT, "nw",
                                    theme.font(9), width=w - pad * 2)
        if not strategy.structure_available(spec.key, unit.level, self.model.developer):
            y = self._draw_text_stacked(
                c, pad, y,
                f"Нужен терраформер {spec.level} (высота {spec.height}).",
                AMBER, "nw", theme.font(9, True), width=w - pad * 2)
        elif self.model.credits < spec.cost:
            y = self._draw_text_stacked(
                c, pad, y,
                f"Не хватает {spec.cost - self.model.credits} кредитов.",
                AMBER, "nw", theme.font(9, True), width=w - pad * 2)

        c.create_text(w // 2, h - px(8),
                      text="↑/↓ выбор · Пробел построить · N или Esc — закрыть",
                      fill=MUTED, anchor="s", font=theme.font(9, True), tags="structs")

    def _unit_color(self, level: str) -> str:
        palette = (CYAN, GREEN, AMBER, "#FF7AD9", "#9B8CFF", "#FFB454", "#7FE0C3", TEXT)
        return palette[strategy.level_index(level) % len(palette)]

    def _draw_unit_on_cell(self, c: tk.Canvas, sx: float, sy: float, cell: float,
                            u, tags: tuple = ()) -> None:
        """Draw a single unit at screen coordinates (sx, sy)."""
        cx = sx + cell / 2.0
        cy = sy + cell / 2.0
        body = cell * 0.52
        color = self._unit_color(u.level)
        if u.uid in self.model.selected:
            c.create_oval(sx + 1, sy + 1, sx + cell - 1, sy + cell - 1,
                          outline=GREEN, width=max(2, int(cell * 0.08)), tags=tags)
        track_w = max(2.0, cell * 0.16)
        c.create_rectangle(sx + cell * 0.10, sy + cell * 0.20,
                           sx + cell * 0.10 + track_w, sy + cell * 0.80,
                           fill=MUTED, outline="", tags=tags)
        c.create_rectangle(sx + cell * 0.90 - track_w, sy + cell * 0.20,
                           sx + cell * 0.90, sy + cell * 0.80,
                           fill=MUTED, outline="", tags=tags)
        c.create_rectangle(cx - body / 2, cy - body / 2, cx + body / 2, cy + body / 2,
                           fill=color, outline=blend(color, TEXT, 0.35), tags=tags)
        label = u.level if len(u.level) <= 4 else u.level[:4]
        c.create_text(cx, cy, text=label, fill=BG, tags=tags,
                      font=theme.font(max(6, int(cell * 0.24)), True, mono=True))
        if u.hp < 100:
            bar_w = cell * 0.7
            x0 = sx + cell * 0.15
            y0 = sy + cell * 0.92
            c.create_rectangle(x0, y0, x0 + bar_w, y0 + max(2, cell * 0.08),
                               fill=BG, outline="", tags=tags)
            c.create_rectangle(x0, y0, x0 + bar_w * max(0, u.hp) / 100.0,
                               y0 + max(2, cell * 0.08), fill=GREEN if u.hp > 40 else AMBER,
                               outline="", tags=tags)
        if u.uid == self.model.main_unit.uid:
            fx, fy = self.model.facing
            c.create_line(cx, cy, cx + fx * cell * 0.45, cy + fy * cell * 0.45,
                          fill=AMBER, width=max(2, int(cell * 0.12)), arrow="last",
                          tags=tags)

    def _draw_units(self, w: int, h: int, cell: float) -> None:
        """Все терраформеры отряда: цвет по уровню, кольцо выделения, HP."""
        c = self.canvas
        for u in self.model.units:
            sx, sy = self.camera.to_screen(u.x, u.y, w, h)
            cx = sx + cell / 2.0
            cy = sy + cell / 2.0
            body = cell * 0.52
            color = self._unit_color(u.level)
            if u.uid in self.model.selected:
                c.create_oval(sx + 1, sy + 1, sx + cell - 1, sy + cell - 1,
                              outline=GREEN, width=max(2, int(cell * 0.08)), tags="unit")
            track_w = max(2.0, cell * 0.16)
            c.create_rectangle(sx + cell * 0.10, sy + cell * 0.20,
                               sx + cell * 0.10 + track_w, sy + cell * 0.80,
                               fill=MUTED, outline="", tags="unit")
            c.create_rectangle(sx + cell * 0.90 - track_w, sy + cell * 0.20,
                               sx + cell * 0.90, sy + cell * 0.80,
                               fill=MUTED, outline="", tags="unit")
            c.create_rectangle(cx - body / 2, cy - body / 2, cx + body / 2, cy + body / 2,
                               fill=color, outline=blend(color, TEXT, 0.35), tags="unit")
            label = u.level if len(u.level) <= 4 else u.level[:4]
            c.create_text(cx, cy, text=label, fill=BG, tags="unit",
                          font=theme.font(max(6, int(cell * 0.24)), True, mono=True))
            if u.hp < 100:
                bar_w = cell * 0.7
                x0 = sx + cell * 0.15
                y0 = sy + cell * 0.92
                c.create_rectangle(x0, y0, x0 + bar_w, y0 + max(2, cell * 0.08),
                                   fill=BG, outline="", tags="unit")
                c.create_rectangle(x0, y0, x0 + bar_w * max(0, u.hp) / 100.0,
                                   y0 + max(2, cell * 0.08), fill=GREEN if u.hp > 40 else AMBER,
                                   outline="", tags="unit")
            if u.uid == self.model.main_unit.uid:
                fx, fy = self.model.facing
                c.create_line(cx, cy, cx + fx * cell * 0.45, cy + fy * cell * 0.45,
                              fill=AMBER, width=max(2, int(cell * 0.12)), arrow="last",
                              tags="unit")
            if u.path:
                # пунктир маршрута
                points = [cx, cy]
                for px_, py_ in u.path[::max(1, len(u.path) // 8)]:
                    ax, ay = self.camera.to_screen(px_, py_, w, h)
                    points += [ax + cell / 2, ay + cell / 2]
                if u.target:
                    ax, ay = self.camera.to_screen(u.target[0], u.target[1], w, h)
                    points += [ax + cell / 2, ay + cell / 2]
                if len(points) >= 4:
                    c.create_line(*points, fill=color, width=1, dash=(2, 4), tags="unit")

    def _draw_robot(self, w: int, h: int, cell: float) -> None:
        """Совместимость: главный терраформер рисуется вместе с отрядом."""
        self._draw_units(w, h, cell)

    def _draw_buildings(self, w: int, h: int, cell: float) -> None:
        """Здания: высота видна как вертикальный объём, связь — зелёная нить."""
        c = self.canvas
        model = self.model
        for b in model.buildings:
            sx, sy = self.camera.to_screen(b.center[0], b.center[1], w, h)
            if sx < -cell * 4 or sy < -cell * 8 or sx > w + cell or sy > h + cell:
                continue
            spec = strategy.STRUCTURES.get(b.type)
            color = GREEN if b.built else MUTED
            rise = cell * 0.16 * max(1, b.height)
            # тень/основание
            c.create_rectangle(sx + 2, sy + 2, sx + cell - 2, sy + cell - 2,
                               fill=blend(color, BG, 0.55), outline=color, width=1, tags="building")
            # объём вверх
            c.create_rectangle(sx + cell * 0.28, sy - rise, sx + cell * 0.72, sy + cell * 0.55,
                               fill=color, outline=blend(color, TEXT, 0.4), tags="building")
            c.create_text(sx + cell / 2, sy + cell * 0.30,
                          text=f"h{b.height}", fill=BG, tags="building",
                          font=theme.font(max(6, int(cell * 0.2)), True))
            if b.connected:
                # коммуникация к ближайшему зданию/базе
                best = None
                for other in model.buildings + [None]:
                    ox, oy = (other.center if other is not None else model.site[:2])
                    if (ox, oy) == tuple(b.center):
                        continue
                    d = abs(ox - b.center[0]) + abs(oy - b.center[1])
                    if best is None or d < best[0]:
                        best = (d, ox, oy)
                if best:
                    ox, oy = self.camera.to_screen(best[1], best[2], w, h)
                    c.create_line(sx + cell / 2, sy + cell / 2, ox + cell / 2, oy + cell / 2,
                                  fill=blend(GREEN, BG, 0.35), width=1, dash=(1, 3), tags="building")

    def _draw_worm(self, w: int, h: int, cell: float) -> None:
        """След червя (песок вспучился) и сам червь под верхним слоем."""
        c = self.canvas
        worm = self.model.worm
        if not worm.alive:
            return
        for (x, y), ttl in worm.trail.items():
            if not self.model.is_explored(x, y):
                continue
            sx, sy = self.camera.to_screen(x, y, w, h)
            fade = max(0.15, min(1.0, ttl / max(1, strategy.WORM_TRAIL_TTL)))
            c.create_rectangle(sx + cell * 0.18, sy + cell * 0.18,
                               sx + cell * 0.82, sy + cell * 0.82,
                               fill=blend("#C79A4A", BG, 1.0 - fade), outline="", tags="worm")
        sx, sy = self.camera.to_screen(worm.x, worm.y, w, h)
        cx, cy = sx + cell / 2, sy + cell / 2
        r = cell * 0.34
        c.create_oval(cx - r, cy - r, cx + r, cy + r,
                      fill=blend("#C79A4A", BG, 0.25), outline=AMBER, width=2, tags="worm")
        c.create_text(cx, cy, text="≈", fill=BG, tags="worm",
                      font=theme.font(max(8, int(cell * 0.35)), True))

    # -- галерея платформ: отрисовка -------------------------------------------
    def _gallery_finds(self, level: str) -> dict:
        """Раскладка находок уровня: детерминирована сидом пилота и размером карты."""
        if level not in strategy.LEVELS:
            level = self.model.standing.current_level
        key = (self.model.seed, level)
        if key not in self._gallery_finds_cache:
            mw, mh = strategy.map_size(level)
            self._gallery_finds_cache[key] = generate_finds(self.model.seed, mw, mh)
        return self._gallery_finds_cache[key]

    @staticmethod
    def _layout_name(kind: str) -> str:
        return {"ru": "ЙЦУКЕН", "de": "QWERTZ", "en": "QWERTY"}.get(kind, kind)

    def _gallery_key_hints(self) -> str:
        """Буквы ресурсов на клавиатуре этого пилота."""
        kind = layouts.keyboard_for(_language())
        pairs = (("water", "w"), ("stone", "s"), ("organic", "o"),
                 ("iron", "i"), ("quartz", "q"))
        keys = []
        for res, char in pairs:
            key = layouts.key_for_char(char, kind) or char
            keys.append(f"{resource_name(res)[:4]}={key.upper()}")
        return ", ".join(keys)

    def _draw_gallery_level_strip(self, w: int, y: int) -> int:
        """Восемь кликабельных уровней A1…C2 и мини-карта выбранного уровня."""
        c = self.canvas
        pad = px(20)
        levels = strategy.LEVELS
        gap = px(4)
        card_w = max(px(24), (w - pad * 2 - gap * (len(levels) - 1)) // len(levels))
        card_h = px(26)
        for i, name in enumerate(levels):
            x0 = pad + i * (card_w + gap)
            selected = name == self._gallery_level
            unlocked = self.model.standing.levels[i].unlocked
            tags = ("gallery", "gallery_level", f"gallery_level:{name}")
            c.create_rectangle(x0, y, x0 + card_w, y + card_h,
                               fill=AMBER if selected else (CYAN if unlocked else BG2),
                               outline=TEXT if selected else LINE,
                               width=2 if selected else 1, tags=tags)
            c.create_text(x0 + card_w // 2, y + card_h // 2, text=name,
                          fill=BG if selected or unlocked else MUTED,
                          font=theme.font(9, True), anchor="center", tags=tags)
        y += card_h + px(4)

        level = self._gallery_level or self.model.standing.current_level
        mw, mh = strategy.map_size(level)
        finds = self._gallery_finds(level)
        layout = layouts.keyboard_for(_language())
        c.create_text(pad, y, text=_t("СИД {0} · РАСКЛАДКА {1}").format(
            self.model.seed, self._layout_name(layout)),
            fill=CYAN, anchor="nw", font=theme.font(9, True), tags="gallery")
        y += px(15)
        c.create_text(pad, y, text=_t("НАХОДКИ {0} · КАРТА {1}×{2}").format(
            len(finds), mw, mh), fill=TEXT, anchor="nw", font=theme.font(8), tags="gallery")
        y += px(14)
        c.create_text(pad, y, text=self._gallery_key_hints(), fill=MUTED, anchor="nw",
                      font=theme.font(8), width=w - pad * 2, tags="gallery")
        y += px(15)

        colors = {
            "water": "#2E9BFF", "stone": "#888888", "organic": "#4A7C2E",
            "iron": "#A0522D", "quartz": "#E8E8F0",
        }
        cols, rows = 24, 7
        size = min((w - pad * 2) / cols, px(9))
        for gy in range(rows):
            for gx in range(cols):
                cell = (min(mw - 1, int((gx + 0.5) * mw / cols)),
                        min(mh - 1, int((gy + 0.5) * mh / rows)))
                found = finds.get(cell)
                fill = colors.get(found[0], LINE) if found else BG2
                c.create_rectangle(pad + gx * size, y + gy * size,
                                   pad + (gx + 1) * size - 1, y + (gy + 1) * size - 1,
                                   fill=fill, outline="", tags="gallery")
        y += rows * size + px(4)
        c.create_text(pad, y, text=_t("Клик по уровню — выбрать карту"), fill=MUTED,
                      anchor="nw", font=theme.font(8), tags="gallery")
        return y + px(14)

    def _draw_gallery(self, w: int, h: int) -> None:
        """Галерея платформ: A1–C2 по сиду, 2D схема, 3D превью, прогрессия языка."""
        c = self.canvas
        c.create_rectangle(0, 0, w, h, fill=BG, outline="")
        pad = px(20)

        # заголовок
        lang_level = get_language_level()
        tier = PROGRESSION_TIERS.get(lang_level, PROGRESSION_TIERS[0])
        next_tier = get_next_tier_preview(lang_level)

        title_text = _t("ГАЛЕРЕЯ ПЛАТФОРМ · Уровень языка: {0}").format(lang_level)
        c.create_text(w // 2, pad, text=title_text, fill=AMBER, anchor="n",
                      font=theme.font(14, True), tags="gallery")

        # уровни A1…C2 и карта пилота
        strip_bottom = self._draw_gallery_level_strip(w, pad + px(22))
        content_top = strip_bottom + px(8)

        # текущий тир
        y = content_top
        c.create_text(pad, y, text=_t("Текущий уровень:"), fill=CYAN, anchor="nw",
                      font=theme.font(10, True), tags="gallery")
        y += px(18)
        for line in tier["description"].split(". "):
            c.create_text(pad + px(10), y, text="• " + line, fill=TEXT, anchor="nw",
                          font=theme.font(9), width=w - pad * 2 - px(20), tags="gallery")
            y += px(16)

        # следующий тир — мотивация
        if next_tier:
            y += px(10)
            c.create_text(pad, y, text=_t("Следующий уровень (мотивация учить):"), fill=GREEN, anchor="nw",
                          font=theme.font(10, True), tags="gallery")
            y += px(18)
            for line in next_tier["description"].split(". "):
                c.create_text(pad + px(10), y, text="→ " + line, fill=MUTED, anchor="nw",
                              font=theme.font(9), width=w - pad * 2 - px(20), tags="gallery")
                y += px(16)
            c.create_text(pad, y + px(4), text=_t("Изучайте язык, чтобы разблокировать!"), fill=AMBER, anchor="nw",
                          font=theme.font(9, True), tags="gallery")

        # кнопка-скороход к обучению языку
        if lang_level < 5:
            btn_y = y + px(28)
            btn_w = px(180)
            btn_h = px(28)
            btn_x = pad
            # проверяем наведение мыши (простая реализация — просто рисуем кнопку)
            c.create_rectangle(btn_x, btn_y, btn_x + btn_w, btn_y + btn_h,
                               fill=GREEN, outline=CYAN, width=2, tags=("gallery", "lang_boost_btn"))
            c.create_text(btn_x + btn_w // 2, btn_y + btn_h // 2,
                          text=_t("📚 Учить английский →"), fill=BG, anchor="center",
                          font=theme.font(10, True), tags=("gallery", "lang_boost_btn"))

        # область превью справа
        preview_x = w // 2 + pad
        preview_w = w // 2 - pad * 2
        preview_y = content_top

        # выбор ресурса (вкладки сверху)
        res_y = preview_y
        res_names = RESOURCES
        btn_w = preview_w // len(res_names)
        for i, res in enumerate(res_names):
            bx = preview_x + i * btn_w
            unlocked = get_unlocked_variants(res)
            is_sel = res == self._gallery_resource
            is_unlocked = bool(unlocked)
            fill = AMBER if is_sel else (CYAN if is_unlocked else MUTED)
            outline = TEXT if is_sel else LINE
            c.create_rectangle(bx + 2, res_y, bx + btn_w - 2, res_y + px(28),
                               fill=fill, outline=outline, width=2 if is_sel else 1, tags="gallery")
            c.create_text(bx + btn_w // 2, res_y + px(14), text=resource_name(res)[:12],
                          fill=BG if is_sel else TEXT, anchor="center",
                          font=theme.font(8, True), tags="gallery")
            if not is_unlocked:
                c.create_text(bx + btn_w // 2, res_y + px(14), text="🔒",
                              fill=MUTED, anchor="center", font=theme.font(10), tags="gallery")

        # область схемы
        schema_y = res_y + px(36)
        schema_h = h - schema_y - pad - px(40)
        schema_w = preview_w

        # рисуем 2D схему или 3D превью
        if self._gallery_view_3d:
            self._draw_gallery_3d_preview(c, preview_x, schema_y, schema_w, schema_h)
        else:
            self._draw_gallery_2d_schema(c, preview_x, schema_y, schema_w, schema_h)

        # переключатель 2D/3D
        toggle_y = h - pad - px(24)
        c.create_rectangle(preview_x, toggle_y, preview_x + schema_w, toggle_y + px(28),
                           fill=BG2, outline=LINE, tags="gallery")
        view_text = _t("3D превью") if self._gallery_view_3d else _t("2D схема")
        c.create_text(preview_x + schema_w // 2, toggle_y + px(14),
                      text=_t("Пробел/Enter: {0}").format(view_text), fill=TEXT, anchor="center",
                      font=theme.font(9), tags="gallery")

        # подсказки управления
        hint_y = h - pad - px(8)
        c.create_text(w // 2, hint_y, text=_t("←/→ ресурс · ↑/↓ вариант · Пробел 2D/3D · G/Esc закрыть"),
                      fill=MUTED, anchor="s", font=theme.font(8), tags="gallery")

    def _draw_gallery_2d_schema(self, c: tk.Canvas, x: int, y: int, w: int, h: int) -> None:
        """Рисует 2D схему платформы: сетка с центром, блоками, легендой."""
        res = self._gallery_resource
        variant_idx = self._gallery_variant
        variants = PLATFORM_VARIANTS.get(res, ())
        if variant_idx >= len(variants):
            variant_idx = 0
        pattern = variants[variant_idx]
        desc = VARIANT_DESC.get(res, ("",))[variant_idx] if variant_idx < len(VARIANT_DESC.get(res, ("",))) else ""
        mult = VARIANT_YIELD_MULT.get(res, (1.0,))[variant_idx] if variant_idx < len(VARIANT_YIELD_MULT.get(res, (1.0,))) else 1.0
        base_res, base_amount = PLATFORM_YIELD.get(res, (res, 0))
        yield_amount = int(base_amount * mult)
        unlocked = get_unlocked_variants(res)
        is_unlocked = variant_idx in unlocked

        # заголовок варианта
        c.create_text(x, y, text=_t("Вариант {0} из {1}").format(
            unlocked.index(variant_idx) + 1 if is_unlocked else "🔒",
            len(unlocked)
        ), fill=AMBER if is_unlocked else MUTED, anchor="nw", font=theme.font(11, True), tags="gallery")
        y += px(22)

        # описание
        c.create_text(x, y, text=desc, fill=TEXT, anchor="nw", width=w,
                      font=theme.font(9), tags="gallery")
        y += px(40)

        # сетка: вычисляем границы паттерна
        min_dx = min(dx for dx, _ in pattern) if pattern else -1
        max_dx = max(dx for dx, _ in pattern) if pattern else 1
        min_dy = min(dy for _, dy in pattern) if pattern else -1
        max_dy = max(dy for _, dy in pattern) if pattern else 1
        grid_w = max_dx - min_dx + 1
        grid_h = max_dy - min_dy + 1
        cell_size = min(w // max(1, grid_w + 2), h // max(1, grid_h + 2), 32)
        origin_x = x + (w - grid_w * cell_size) // 2
        origin_y = y + (h - grid_h * cell_size) // 2

        # рисуем клетки
        for dy in range(min_dy, max_dy + 1):
            for dx in range(min_dx, max_dx + 1):
                cx = origin_x + (dx - min_dx) * cell_size
                cy = origin_y + (dy - min_dy) * cell_size
                is_center = (dx == 0 and dy == 0)
                is_block = (dx, dy) in pattern

                if is_center:
                    # центр находки
                    c.create_rectangle(cx, cy, cx + cell_size, cy + cell_size,
                                       fill=SPRING if res == "water" else GREEN, outline=TEXT, width=2, tags="gallery")
                    c.create_text(cx + cell_size // 2, cy + cell_size // 2, text="●",
                                  fill=BG, anchor="center", font=theme.font(max(8, cell_size // 2)), tags="gallery")
                elif is_block:
                    # блок платформы
                    fill = AMBER if is_unlocked else MUTED
                    c.create_rectangle(cx + 1, cy + 1, cx + cell_size - 1, cy + cell_size - 1,
                                       fill=fill, outline=TEXT, width=1, tags="gallery")
                    c.create_text(cx + cell_size // 2, cy + cell_size // 2, text="█",
                                  fill=BG, anchor="center", font=theme.font(max(8, cell_size // 2)), tags="gallery")
                else:
                    # пусто
                    c.create_rectangle(cx, cy, cx + cell_size, cy + cell_size,
                                       fill=BG2, outline=LINE, tags="gallery")

        # легенда и статы под сеткой
        legend_y = origin_y + grid_h * cell_size + px(10)
        platform_h = platform_height(res, variant_idx)
        need_level = strategy.level_for_height(platform_h)
        height_ok = (self.model.developer
                     or get_language_level() >= strategy.level_index(need_level))
        stats = [
            (_t("Блоков: {0}").format(len(pattern)), CYAN),
            (f"Высота здания: h{platform_h} · нужен {need_level}", GREEN if height_ok else AMBER),
            (_t("Добыча/тик: {0} ×{1}").format(resource_name(base_res), yield_amount), GREEN),
            (_t("Множитель: {0:.0%}").format(mult), AMBER),
        ]
        if not height_ok:
            stats.insert(0, (f"🔒 Высокое здание: нужен терраформер {need_level}", MUTED))
        if not is_unlocked:
            needed_level = next(i for i, t in PROGRESSION_TIERS.items() if variant_idx in t["platform_variants"].get(res, ()))
            stats.insert(0, (_t("🔒 ЗАБЛОКИРОВАНО — нужен уровень языка {0}").format(needed_level), MUTED))
            # визуальная шкала прогресса к нужному уровню
            current_level = get_language_level()
            prog = None
            try:
                from stamina.english.progress import Progress
                from stamina import pilots
                prog = Progress(pilots.active_dir() / "english.json")
            except Exception:
                pass
            if prog:
                xp_total = prog.xp_total
                lvl, start_xp, next_xp = prog.level()
                # прогресс к нужному уровню
                target_start_xp = 50 * (needed_level - 1) ** 2 if needed_level > 0 else 0
                target_next_xp = 50 * needed_level ** 2
                if xp_total < target_next_xp:
                    pct = (xp_total - target_start_xp) / (target_next_xp - target_start_xp)
                    pct = max(0, min(1, pct))
                    bar_w = px(180)
                    bar_h = px(8)
                    bar_x = x
                    bar_y = legend_y + px(20)
                    c.create_rectangle(bar_x, bar_y, bar_x + bar_w, bar_y + bar_h, fill=BG2, outline=LINE, tags="gallery")
                    c.create_rectangle(bar_x, bar_y, bar_x + int(bar_w * pct), bar_y + bar_h, fill=GREEN, outline="", tags="gallery")
                    c.create_text(bar_x + bar_w + px(8), bar_y + bar_h // 2,
                                  text=_t("{0}% к уровню {1}").format(int(pct * 100), needed_level),
                                  fill=AMBER, anchor="w", font=theme.font(8, True), tags="gallery")
                    legend_y += px(28)

        for text, color in stats:
            c.create_text(x, legend_y, text=text, fill=color, anchor="nw", font=theme.font(10, color != MUTED), tags="gallery")
            legend_y += px(18)

    def _draw_gallery_3d_preview(self, c: tk.Canvas, x: int, y: int, w: int, h: int) -> None:
        """Псевдо-3D изометрический превью платформы (простая проекция)."""
        res = self._gallery_resource
        variant_idx = self._gallery_variant
        variants = PLATFORM_VARIANTS.get(res, ())
        if variant_idx >= len(variants):
            variant_idx = 0
        pattern = variants[variant_idx]
        unlocked = get_unlocked_variants(res)
        is_unlocked = variant_idx in unlocked

        # заголовок
        c.create_text(x, y, text=_t("3D превью (изометрия)"), fill=AMBER, anchor="nw", font=theme.font(11, True), tags="gallery")
        y += px(20)
        platform_h = platform_height(res, variant_idx)
        need_level = strategy.level_for_height(platform_h)
        height_ok = (self.model.developer
                     or get_language_level() >= strategy.level_index(need_level))
        c.create_text(x, y, text=f"Высота здания: h{platform_h} · нужен {need_level}",
                      fill=GREEN if height_ok else AMBER, anchor="nw",
                      font=theme.font(9, True), tags="gallery")
        y += px(22)

        # изометрическая проекция: x->right-down, y->left-down, z->up
        iso_w = w * 0.9
        iso_h = h - px(50)
        cx = x + iso_w // 2
        cy = y + iso_h // 3

        # цвета по ресурсу
        res_colors = {
            "water": ("#2E9BFF", "#1A5FB4"),
            "stone": ("#888888", "#555555"),
            "organic": ("#4A7C2E", "#2E4D1A"),
            "iron": ("#A0522D", "#6B341A"),
            "quartz": ("#E8E8F0", "#B0B0C0"),
        }
        top_color, side_color = res_colors.get(res, ("#888888", "#555555"))
        if not is_unlocked:
            top_color = "#555555"
            side_color = "#333333"

        # границы паттерна
        min_dx = min(dx for dx, _ in pattern) if pattern else -1
        max_dx = max(dx for dx, _ in pattern) if pattern else 1
        min_dy = min(dy for _, dy in pattern) if pattern else -1
        max_dy = max(dy for _, dy in pattern) if pattern else 1

        cell_w = 24
        cell_h = 12
        height = 16

        # рисуем блоки в изометрии (сначала дальние, потом ближние)
        # сортируем по dy+dx для правильного порядка
        blocks = [(dx, dy) for dx, dy in pattern]
        blocks.sort(key=lambda p: p[0] + p[1])

        for dx, dy in blocks:
            # изометрические координаты
            ix = cx + (dx - dy) * cell_w // 2
            iy = cy + (dx + dy) * cell_h // 2

            # верхняя грань
            top = [
                (ix, iy - height),
                (ix + cell_w // 2, iy - height + cell_h // 2),
                (ix, iy - height + cell_h),
                (ix - cell_w // 2, iy - height + cell_h // 2),
            ]
            c.create_polygon([c for p in top for c in p], fill=top_color, outline=TEXT, width=1, tags="gallery")

            # правая грань
            right = [
                (ix + cell_w // 2, iy - height + cell_h // 2),
                (ix + cell_w // 2, iy + cell_h // 2),
                (ix, iy + cell_h),
                (ix, iy - height + cell_h),
            ]
            c.create_polygon([c for p in right for c in p], fill=side_color, outline="", tags="gallery")

            # левая грань
            left = [
                (ix - cell_w // 2, iy - height + cell_h // 2),
                (ix - cell_w // 2, iy + cell_h // 2),
                (ix, iy + cell_h),
                (ix, iy - height + cell_h),
            ]
            darker = "#" + "".join(f"{max(0, int(c, 16) - 30):02x}" for c in (side_color[1:3], side_color[3:5], side_color[5:7]))
            c.create_polygon([c for p in left for c in p], fill=darker, outline="", tags="gallery")

        # центр находки
        ix = cx
        iy = cy
        center_top = [
            (ix, iy - height),
            (ix + cell_w // 2, iy - height + cell_h // 2),
            (ix, iy - height + cell_h),
            (ix - cell_w // 2, iy - height + cell_h // 2),
        ]
        center_color = SPRING if res == "water" else GREEN
        c.create_polygon([c for p in center_top for c in p], fill=center_color, outline=TEXT, width=2, tags="gallery")

        # легенда
        legend_y = y + iso_h - px(60)
        if not is_unlocked:
            c.create_text(x, legend_y, text=_t("🔒 Разблокируется на уровне языка..."), fill=MUTED, anchor="nw", font=theme.font(10, True), tags="gallery")
        elif not height_ok:
            c.create_text(x, legend_y, text=f"🔒 Нужен терраформер {need_level}", fill=MUTED, anchor="nw", font=theme.font(10, True), tags="gallery")
        else:
            c.create_text(x, legend_y, text=_t("Доступно для строительства"), fill=GREEN, anchor="nw", font=theme.font(10, True), tags="gallery")

    # -- изометрическая отрисовка -------------------------------------------------
    def _iso_hovered_uid(self, m: iso.TileMetrics, w: int, h: int) -> str | None:
        """Юнит под курсором — по точному iso-пику, а не по плоской сетке."""
        if not hasattr(self, "_last_mouse"):
            return None
        cell = self._cell_from_screen(self._last_mouse[0], self._last_mouse[1], w, h)
        if cell is None:
            return None
        unit = self.model.unit_at(cell[0], cell[1])
        return None if unit is None else unit.uid

    def _draw_iso_cell(self, x: int, y: int, m: iso.TileMetrics,
                       explored: set, visible: set,
                       hovered_uid: str | None) -> list[int]:
        """Одна клетка целиком: земля, находки, постройки, червь, отряд.

        Все объекты клетки получают общий тег ``iso_cell_x_y`` и общий ключ
        painter's order ``(x+y, высота, тип)``. Ближние клетки рисуются после
        дальних, поэтому здание закрывает юнита, стоящего за ним.
        """
        c = self.canvas
        model = self.model
        cell_tag = f"iso_cell_{x}_{y}"
        ids: list[int] = []

        def put(creator, args, extra: tuple[str, ...] = (), **kw):
            kw["tags"] = tuple(extra) + (cell_tag,)
            item = creator(*args, **kw)
            ids.append(item)
            return item

        # туман: неразведанная клетка — сплошной тёмный ромб с сеткой
        if (x, y) not in explored:
            fog_gz = iso.model_surface_gz(model, x, y)
            fog_drop = iso.wall_drop_gz(model, x, y)
            fog = prism_faces(x, y, fog_gz, fog_gz - fog_drop, m)
            put(c.create_polygon, fog.sw, fill=blend(BG, "#000000", 0.15),
                outline="", extra=("map",))
            put(c.create_polygon, fog.se, fill=blend(BG, "#000000", 0.08),
                outline="", extra=("map",))
            poly = fog.top
            put(c.create_polygon, poly, fill=BG, outline="", extra=("map",))
            put(c.create_line, (*poly, poly[0], poly[1]),
                fill=blend(BG2, BG, 0.4), width=1, extra=("map", "iso_grid"))
            # Свои юниты и постройки видны всегда, даже в неразведанной клетке.
            for unit in model.units:
                if unit.x == x and unit.y == y:
                    self._draw_unit_iso(unit, m, hovered_uid, put)
                    break
            for building in model.buildings:
                if tuple(building.center) == (x, y):
                    self._draw_building_iso(building, m, put, True)
            return ids

        dug = model.dug[y][x]
        gz = iso.model_surface_gz(model, x, y)
        dim = (x, y) not in visible
        base = self._layer_color(dug)
        if dim:
            base = blend(base, BG, 0.62)

        # Призмы: боковые стенки тянутся до переднего соседа, поэтому холм
        # сам закрывает дальнюю клетку, а яма — нет.  Сплошной многоугольник
        # под текстурой убирает щели между соседними ромбами.
        drop = iso.wall_drop_gz(model, x, y)
        faces = prism_faces(x, y, gz, gz - drop, m)
        put(c.create_polygon, faces.sw, fill=blend(base, BG, 0.25),
            outline="", extra=("map",))
        put(c.create_polygon, faces.se, fill=blend(base, BG, 0.15),
            outline="", extra=("map",))
        put(c.create_polygon, faces.top, fill=base, outline="", extra=("map",))
        texture = "sand" if dug == 0 else ("rock" if dug < 8 else None)
        if texture and texture in self._texture_photos:
            cx, cy = iso.world_to_screen(x + 0.5, y + 0.5, gz + 1, m)
            put(c.create_image, (cx, cy), image=self._texture_photos[texture],
                anchor="center", extra=("map",))
        grid = blend(BG2, BG, 0.45) if dim else blend(BG2, base, 0.3)
        put(c.create_line, (*faces.top, faces.top[0], faces.top[1]),
            fill=grid, width=1, extra=("map", "iso_grid"))

        # разметка стройплощадки — на верхней грани рельефа
        if (x, y) in model.site_cells():
            put(c.create_polygon, iso.tile_polygon(x, y, gz, m),
                fill="", outline=AMBER, dash=(3, 3), width=1, extra=("map",))

        # находки — по центру видимой верхней грани
        if (x, y) in model.finds and deposit_is_visible(model, x, y):
            res, _ = model.finds[(x, y)]
            cx, cy = iso.world_to_screen(x + 0.5, y + 0.5, gz + 1, m)
            if res == "water":
                r = m.hw * 0.35
                put(c.create_oval, (cx - r, cy - r, cx + r, cy + r),
                    fill=SPRING, outline=TEXT, width=1, extra=("map",))
            else:
                r = m.hw * 0.2
                put(c.create_polygon,
                    (cx, cy - r, cx + r, cy, cx, cy + r, cx - r, cy),
                    fill=GREEN, outline="", extra=("map",))

        # фундамент и блоки платформ — слой над поверхностью
        if (x, y) in model.blocks or (x, y) in model.platform_blocks:
            put(c.create_polygon, iso.tile_polygon(x, y, gz + 1, m),
                fill=blend(AMBER, TEXT, 0.25), outline=AMBER, width=2,
                extra=("map", "iso_block"))

        # отряд: тени, корпуса, метки и маршруты — внутри своей клетки
        for unit in model.units:
            if unit.x == x and unit.y == y:
                self._draw_unit_iso(unit, m, hovered_uid, put)
                break

        # здание рисуется последним в своей клетке и закрывает юнита за собой
        for building in model.buildings:
            if tuple(building.center) == (x, y):
                self._draw_building_iso(building, m, put, dim)

        # след и тело червя
        ttl = model.worm.trail.get((x, y))
        if model.worm.alive and ttl is not None:
            fade = max(0.15, min(1.0, ttl / max(1, strategy.WORM_TRAIL_TTL)))
            cx, cy = iso.world_to_screen(x + 0.5, y + 0.5, gz + 1, m)
            r = m.hw * 0.35
            put(c.create_oval, (cx - r, cy - r, cx + r, cy + r),
                fill=blend("#C79A4A", BG, 1.0 - fade), outline="", extra=("worm",))
        if model.worm.alive and (model.worm.x, model.worm.y) == (x, y):
            cx, cy = iso.world_to_screen(x + 0.5, y + 0.5, gz + 1, m)
            r = m.hw * 0.4
            put(c.create_oval, (cx - r, cy - r, cx + r, cy + r),
                fill=blend("#C79A4A", BG, 0.25), outline=AMBER, width=2,
                extra=("worm",))
            put(c.create_text, (cx, cy), text="≈", fill=BG, extra=("worm",),
                font=theme.font(max(8, int(m.hw * 0.3)), True))
        return ids

    # -- спрайты терраформеров --------------------------------------------------
    @staticmethod
    def _sprite_height(elev_px: float, level: str | None = None) -> int:
        """Высота иконки: слой рельефа × габарит уровня (старшие машины крупнее)."""
        scale = strategy.unit_scale(level) if level else 1.0
        return max(SPRITE_MIN_PX,
                   min(SPRITE_MAX_PX,
                       int(round(elev_px * SPRITE_ELEV_FACTOR * scale))))

    def _sprite_master(self, robot_id: str):
        """RGBA-эталон робота из отсека «Терраформер» (рисуется один раз)."""
        cached = self._sprite_masters.get(robot_id)
        if cached is not None:
            return cached or None
        if _tm is None:
            self._sprite_masters[robot_id] = False
            return None
        try:
            from PIL import Image, ImageDraw
        except Exception:  # noqa: BLE001 — без Pillow остаётся запасной корпус
            self._sprite_masters[robot_id] = False
            return None
        base = 160
        try:
            polys = _tm.frame_polys(robot_id, _tm.DEFAULT_YAW, _tm.DEFAULT_PITCH,
                                    width=base, height=base, scale=0.46)
        except Exception:  # noqa: BLE001
            self._sprite_masters[robot_id] = False
            return None
        img = Image.new("RGBA", (base, base), (0, 0, 0, 0))
        draw = ImageDraw.Draw(img)
        for coords, fill, outline in polys:
            if len(coords) < 6:
                continue
            pts = [(coords[i], coords[i + 1]) for i in range(0, len(coords), 2)]
            draw.polygon(pts, fill=fill, outline=outline)
        box = img.getbbox()
        if box:
            img = img.crop(box)
        self._sprite_masters[robot_id] = img
        return img

    def _unit_sprite(self, level: str, height_px: int):
        """Иконка робота нужной высоты; кэш на (модель, размер)."""
        rid = robot_id_for_level(level)
        if rid is None:
            return None
        key = (rid, height_px)
        if key in self._unit_sprites:
            return self._unit_sprites[key] or None
        master = self._sprite_master(rid)
        if master is None:
            self._unit_sprites[key] = False
            return None
        try:
            from PIL import Image, ImageTk
            width, height = master.size
            new_w = max(1, int(round(width * height_px / float(height))))
            scaled = master.resize((new_w, height_px), Image.Resampling.LANCZOS)
            photo = ImageTk.PhotoImage(scaled, master=self.canvas)
        except Exception:  # noqa: BLE001
            self._unit_sprites[key] = False
            return None
        self._unit_sprites[key] = photo
        return photo

    def _warm_unit_sprites(self) -> None:
        """Заранее испечь иконки отряда, чтобы первый кадр не тормозил."""
        for u in self.model.units:
            try:
                self._unit_sprite(u.level, self._sprite_height(
                    iso.ELEV_PX * self._iso_zoom, u.level))
            except Exception:  # noqa: BLE001
                pass

    def _draw_unit_iso(self, unit, m: iso.TileMetrics, hovered_uid: str | None, put) -> None:
        """Один терраформер в изометрии (все примитивы — тега ``unit``)."""
        c = self.canvas
        x, y = unit.x, unit.y
        gz = iso.model_surface_gz(self.model, x, y)
        cx, cy = iso.world_to_screen(x + 0.5, y + 0.5, gz + 1, m)
        selected = unit.uid in self.model.selected
        hovered = unit.uid == hovered_uid
        size = strategy.unit_scale(unit.level)

        shadow_w = m.hw * (0.6 if selected else 0.5) * size
        shadow_h = m.hh * (0.3 if selected else 0.25) * size
        put(c.create_oval, (cx - shadow_w, cy - shadow_h,
                            cx + shadow_w, cy + shadow_h),
            fill=blend(BG, "#000000", 0.3), outline="", extra=("unit",))
        if selected:
            put(c.create_polygon, iso.tile_polygon(x, y, gz, m),
                fill="", outline=GREEN, width=max(2, int(m.hw * 0.08)),
                extra=("unit", "iso_selection"))
            r = m.hw * 0.6 * size
            put(c.create_oval, (cx - r, cy - r, cx + r, cy + r),
                fill="", outline=GREEN, width=max(2, int(m.hw * 0.1)),
                extra=("unit", "iso_selection"))

        color = self._unit_color(unit.level)
        sprite_h = self._sprite_height(iso.ELEV_PX * self._iso_zoom, unit.level)
        sprite = self._unit_sprite(unit.level, sprite_h)
        body = m.hw * 0.55 * size
        if sprite is not None:
            put(c.create_image, (cx, cy), image=sprite, anchor="s", extra=("unit",))
        else:
            track_w = max(2.0, m.hw * 0.18)
            put(c.create_rectangle,
                (cx - m.hw * 0.15, cy - m.hh * 0.3,
                 cx - m.hw * 0.15 + track_w, cy + m.hh * 0.3),
                fill=MUTED, outline="", extra=("unit",))
            put(c.create_rectangle,
                (cx + m.hw * 0.15 - track_w, cy - m.hh * 0.3,
                 cx + m.hw * 0.15, cy + m.hh * 0.3),
                fill=MUTED, outline="", extra=("unit",))
            put(c.create_rectangle,
                (cx - body / 2, cy - body / 2, cx + body / 2, cy + body / 2),
                fill=color, outline=blend(color, TEXT, 0.35), extra=("unit",))

        if selected or hovered:
            short = unit.level if len(unit.level) <= 4 else unit.level[:4]
            label = f"{short} ×{strategy.unit_work(unit.level)}"
            top = cy - sprite_h if sprite is not None else cy - m.hh * 0.6
            offset_y = 0.0
            for other in self.model.units:
                if other is not unit and abs(other.x - x) <= 1 and abs(other.y - y) <= 1:
                    offset_y -= m.hh * 0.5
            put(c.create_text, (cx, top - m.hh * 0.2 + offset_y), text=label,
                fill=TEXT if sprite is not None else BG, extra=("unit",),
                font=theme.font(max(6, int(m.hw * 0.18)), True, mono=True))

        if unit.hp < 100:
            bar_w = m.hw * 0.7 * size
            x0 = cx - bar_w / 2
            y0 = (cy - sprite_h - m.hh * 0.1) if sprite is not None else cy + m.hh * 0.4
            put(c.create_rectangle,
                (x0, y0, x0 + bar_w, y0 + max(2, m.hh * 0.1)),
                fill=BG, outline="", extra=("unit",))
            put(c.create_rectangle,
                (x0, y0, x0 + bar_w * max(0, unit.hp) / 100.0,
                 y0 + max(2, m.hh * 0.1)),
                fill=GREEN if unit.hp > 40 else AMBER, outline="", extra=("unit",))

        if unit.uid == self.model.main_unit.uid:
            fx, fy = self.model.facing
            put(c.create_line, (cx, cy, cx + fx * m.hw * 0.5, cy + fy * m.hh * 0.5),
                fill=AMBER, width=max(2, int(m.hw * 0.15)), arrow="last",
                extra=("unit",))

        if unit.path:
            points = [cx, cy]
            for px_, py_ in unit.path[::max(1, len(unit.path) // 8)]:
                if not (0 <= px_ < self.model.w and 0 <= py_ < self.model.h):
                    continue
                pz = iso.model_surface_gz(self.model, px_, py_) + 1
                points.extend(iso.world_to_screen(px_ + 0.5, py_ + 0.5, pz, m))
            if unit.target and (0 <= unit.target[0] < self.model.w
                                and 0 <= unit.target[1] < self.model.h):
                tx, ty = unit.target
                tz = iso.model_surface_gz(self.model, tx, ty) + 1
                points.extend(iso.world_to_screen(tx + 0.5, ty + 0.5, tz, m))
            if len(points) >= 4:
                put(c.create_line, points, fill=color, width=1,
                    dash=(2, 4), extra=("unit", "iso_path"))

    def _draw_building_iso(self, building, m: iso.TileMetrics, put, dim: bool) -> None:
        """Одно здание-призма; рисуется после юнитов своей и дальних клеток."""
        c = self.canvas
        x, y = building.center
        gz = iso.model_surface_gz(self.model, x, y)
        cx, cy = iso.world_to_screen(x + 0.5, y + 0.5, gz + 1, m)
        color = GREEN if building.built else MUTED
        if dim:
            color = blend(color, BG, 0.45)
        height = max(1, building.height)
        faces = prism_faces(x, y, gz + height, gz, m)
        put(c.create_polygon, faces.sw, fill=blend(color, BG, 0.3),
            outline="", extra=("building",))
        put(c.create_polygon, faces.se, fill=blend(color, BG, 0.2),
            outline="", extra=("building",))
        put(c.create_polygon, faces.top, fill=color,
            outline=blend(color, TEXT, 0.5), width=1, extra=("building",))
        put(c.create_text, (cx, cy - m.hh * (height + 0.3)), text=f"h{building.height}",
            fill=BG, extra=("building",),
            font=theme.font(max(6, int(m.hw * 0.15)), True))

        if building.connected:
            best = None
            for other in self.model.buildings + [None]:
                ox, oy = (other.center if other is not None else self.model.site[:2])
                if (ox, oy) == (x, y):
                    continue
                distance = abs(ox - x) + abs(oy - y)
                if best is None or distance < best[0]:
                    best = (distance, ox, oy)
            if best:
                ox, oy = iso.world_to_screen(
                    best[1] + 0.5, best[2] + 0.5,
                    iso.model_surface_gz(self.model, best[1], best[2]) + 1, m)
                put(c.create_line, (cx, cy - m.hh * 0.3, ox, oy - m.hh * 0.3),
                    fill=blend(GREEN, BG, 0.35), width=1, dash=(1, 3),
                    extra=("building",))

    def _draw_iso(self, w: int, h: int) -> None:
        """Изометрия: painter's order по ``x+y`` и высоте, сетка по ромбам."""
        c = self.canvas
        model = self.model
        self._clamp_camera(w, h)
        m = self._iso_metrics(w, h)
        margin = 2 + max(0, int(getattr(model, "max_build_height", 1)))
        min_gx, min_gy, max_gx, max_gy = iso.visible_cell_bounds(
            m, model.w, model.h, w, h, margin=margin)
        # Юнит и здание должны рисоваться со своим порядком слоёв даже когда
        # их клетка за краем экрана (путь юнита виден и за пределами вьюпорта).
        for unit in model.units:
            min_gx, max_gx = min(min_gx, unit.x), max(max_gx, unit.x)
            min_gy, max_gy = min(min_gy, unit.y), max(max_gy, unit.y)
        for building in model.buildings:
            bx, by = building.center
            min_gx, max_gx = min(min_gx, bx), max(max_gx, bx)
            min_gy, max_gy = min(min_gy, by), max(max_gy, by)
        min_gx, min_gy = max(0, min_gx), max(0, min_gy)
        max_gx = min(model.w - 1, max_gx)
        max_gy = min(model.h - 1, max_gy)
        self._ensure_textures(m.hw, m.hh)

        explored = model.explored
        visible = model.visible_cells()
        hovered_uid = self._iso_hovered_uid(m, w, h)
        self._iso_cell_anchor = {}

        cells = []
        for gy in range(min_gy, max_gy + 1):
            for gx in range(min_gx, max_gx + 1):
                z = iso.model_surface_gz(model, gx, gy)
                cells.append(iso.draw_order_key(gx, gy, z))
        for order in sorted(cells):
            gx, gy = order[3], order[4]
            ids = self._draw_iso_cell(gx, gy, m, explored, visible, hovered_uid)
            if ids:
                self._iso_cell_anchor[(gx, gy)] = ids[0]

        corners = [
            iso.world_to_screen(0, 0, 0, m),
            iso.world_to_screen(model.w, 0, 0, m),
            iso.world_to_screen(model.w, model.h, 0, m),
            iso.world_to_screen(0, model.h, 0, m),
        ]
        c.create_polygon(*[value for point in corners for value in point],
                         outline=LINE, width=2, fill="", tags="map")

        # рамка выделения переживает перерисовку во время перетаскивания
        if self._lmb_start is not None:
            points = self._iso_selection_points(
                self._lmb_start[0], self._lmb_start[1],
                self._last_mouse[0], self._last_mouse[1], w, h)
            if points:
                c.create_line(*points, points[0], points[1], fill=GREEN,
                              width=2, dash=(4, 2), tags="selbox")

        self._draw_hud(w, h, m)

    def _redraw_iso_cell(self, x: int, y: int) -> None:
        """Точечный перерисов одной клетки без полной перерисовки карты."""
        if not (0 <= x < self.model.w and 0 <= y < self.model.h):
            return
        c = self.canvas
        tag = f"iso_cell_{x}_{y}"
        old = list(c.find_withtag(tag))
        if not old:
            return
        next_id = next((item for item in c.find_all() if item > max(old)), None)
        c.delete(tag)
        w = max(c.winfo_width(), 10)
        h = max(c.winfo_height(), 10)
        m = self._iso_metrics(w, h)
        ids = self._draw_iso_cell(x, y, m, self.model.explored,
                                  self.model.visible_cells(),
                                  self._iso_hovered_uid(m, w, h))
        if ids:
            self._iso_cell_anchor[(x, y)] = ids[0]
        if next_id is not None:
            c.tag_lower(tag, next_id)
        else:
            c.tag_raise(tag)
        hud = c.find_withtag("hud")
        if hud:
            c.tag_lower(tag, min(hud))

    def _draw_hud(self, w: int, h: int, m: iso.TileMetrics) -> None:
        """HUD панель (верхняя левая) — как в плоском виде."""
        c = self.canvas
        model = self.model
        unit = model.active_unit()
        cap = model._hold_cap()
        found = sum(model.finds_count.values())
        bg_id = c.create_rectangle(0, 0, px(230), px(8), fill=BG, outline=LINE)
        ty = px(8)
        level_name = model.standing.current_level
        allowed_h = strategy.max_height(level_name)
        lines = (
            (_t("Учебная смена / тренажёр"), TEXT, True),
            (f"Уровень {level_name} · высота до {allowed_h}", AMBER, True),
            (_t("Грунт {0}/{1}").format(unit.holds.get("soil", 0), cap), MUTED, False),
            (_t("Фундамент {0}/{1}").format(*model.progress()), MUTED, False),
            (_t("Находки {0}").format(found), MUTED, False),
            (f"Кредиты {model.credits}", GREEN, False),
            (f"Отряд {len(model.units)}", MUTED, False),
            (_t("Масштаб {0}%").format(int(round(self._iso_zoom * 100))), MUTED, False),
        )
        for text, color, bold in lines:
            c.create_text(px(10), ty, text=text, fill=color, anchor="nw",
                          font=theme.font(10, bold))
            ty += px(16)

        # Режим выбранного юнита — кликабельные чекбоксы и «Сформировать»
        selected = model.selected_units()
        if not selected:
            selected = [model.main_unit]
        ty = self._draw_mode_controls(selected, ty + px(4))

        book = model.mission_book
        done = book.done_count()
        total = len(book.missions)
        mark = " ●" if book.unread else ""
        c.create_text(px(10), ty, text=f"ЗАДАНИЯ {done}/{total}{mark}",
                      fill=GREEN if done else MUTED, anchor="nw", font=theme.font(9, True))
        ty += px(15)
        if unit.holds.get(strategy.SPICE, 0):
            c.create_text(px(10), ty, text=f"Специя {unit.holds.get(strategy.SPICE, 0)}",
                          fill=AMBER, anchor="nw", font=theme.font(9, True))
            ty += px(14)

        active_platforms = [p for p in model.platforms if not p.complete]
        if active_platforms:
            ty += px(4)
            c.create_text(px(10), ty, text=_t("ПЛАТФОРМЫ:"), fill=CYAN, anchor="nw",
                          font=theme.font(9, True))
            ty += px(14)
            for p in active_platforms[:3]:
                prio_mark = " ★" if p.priority > 0 else ""
                pct = p.progress_pct()
                fill = GREEN if pct == 100 else AMBER if pct > 0 else MUTED
                c.create_text(px(10), ty,
                              text=f"{resource_name(p.resource)[:10]} {pct}% · h{p.height}{prio_mark}",
                              fill=fill, anchor="nw", font=theme.font(8))
                ty += px(13)

        if model.walls_open:
            c.create_text(px(10), ty, text=_t("СТЕНЫ ОТКРЫТЫ"), fill=GREEN, anchor="nw",
                          font=theme.font(11, True))
            ty += px(16)

        ty = self._draw_language_progress_bar(w, h, ty + px(10))
        ty = self._draw_reminders(ty)
        c.coords(bg_id, 0, 0, px(230), ty)

    # -- миникарта ------------------------------------------------------------
    def _viewport_cells(self, w: int, h: int) -> tuple[float, float, float, float]:
        """Какие клетки карты сейчас видны (в мировых координатах)."""
        cam = self.camera
        model = self.model
        if self._iso_view:
            m = iso.tile_metrics(self._iso_zoom, w, h, cam)
            min_gx, min_gy, max_gx, max_gy = iso.visible_cell_bounds(
                m, model.w, model.h, w, h)
            return float(min_gx), float(min_gy), float(max_gx + 1), float(max_gy + 1)
        cell = max(cam.cell_px(), 4.0)
        half_w = w / (2.0 * cell)
        half_h = h / (2.0 * cell)
        return cam.cx - half_w, cam.cy - half_h, cam.cx + half_w, cam.cy + half_h

    def _draw_minimap(self, w: int, h: int) -> None:
        """Полная карта в углу: рельеф, рамка вида, отряд и здания."""
        c = self.canvas
        model = self.model
        rect = minimap_rect(w, h, model.w, model.h,
                            margin=px(10), bottom=px(34),
                            max_w=px(190), max_h=px(150))
        self._minimap_rect = rect
        x0, y0, x1, y1 = rect
        c.create_rectangle(x0 - 2, y0 - 2, x1 + 2, y1 + 2,
                           fill=BG, outline=LINE, tags="minimap")
        c.create_rectangle(x0, y0, x1, y1, fill=BG2, outline=LINE, tags="minimap")

        step_x = max(1, math.ceil(model.w / 36))
        step_y = max(1, math.ceil(model.h / 28))
        explored = model.explored
        for gy in range(0, model.h, step_y):
            for gx in range(0, model.w, step_x):
                ax, ay = world_to_minimap(gx, gy, rect, model.w, model.h)
                bx, by = world_to_minimap(gx + step_x, gy + step_y, rect,
                                          model.w, model.h)
                if (gx, gy) not in explored:
                    fill = BG
                else:
                    fill = self._layer_color(model.dug[gy][gx])
                c.create_rectangle(ax, ay, max(ax + 1, bx), max(ay + 1, by),
                                   fill=fill, outline="", tags="minimap")

        # рамка текущего вида
        vx0, vy0, vx1, vy1 = self._viewport_cells(w, h)
        vx0 = max(0.0, min(float(model.w), vx0))
        vy0 = max(0.0, min(float(model.h), vy0))
        vx1 = max(0.0, min(float(model.w), vx1))
        vy1 = max(0.0, min(float(model.h), vy1))
        ax, ay = world_to_minimap(vx0, vy0, rect, model.w, model.h)
        bx, by = world_to_minimap(vx1, vy1, rect, model.w, model.h)
        c.create_rectangle(ax, ay, bx, by, outline=AMBER, width=1, tags="minimap")

        # здания и отряд
        for b in model.buildings:
            bx, by = world_to_minimap(b.center[0] + 0.5, b.center[1] + 0.5,
                                      rect, model.w, model.h)
            c.create_rectangle(bx - 1, by - 1, bx + 1, by + 1,
                               fill=AMBER, outline="", tags="minimap")
        for u in model.units:
            ux, uy = world_to_minimap(u.x + 0.5, u.y + 0.5, rect,
                                      model.w, model.h)
            color = AMBER if u.uid == model.main_unit.uid else GREEN
            c.create_oval(ux - 2, uy - 2, ux + 2, uy + 2,
                          fill=color, outline="", tags="minimap")

    def _draw_overlays(self, w: int, h: int) -> None:
        """Оверлеи (подсказка, тост, модальные окна) — общие для обоих видов."""
        c = self.canvas
        if self.overlay is None and not self.paused:
            self._draw_minimap(w, h)
        bar_top = self._draw_key_hint(w, h)
        if self.msg:
            c.create_text(px(10), bar_top - px(6), text=self.msg, fill=AMBER, anchor="sw",
                          font=theme.font(10, True))
        if self.toast:
            self._draw_toast(w)
        if self.overlay == "help":
            self._draw_help(w, h)
        elif self.overlay == "finds":
            self._draw_finds(w, h)
        elif self.overlay == "gallery":
            self._draw_gallery(w, h)
        elif self.overlay == "missions":
            self._draw_missions(w, h)
        elif self.overlay == "structures":
            self._draw_structures(w, h)
        elif self.paused:
            self.draw_overlay(_t("ПАУЗА"))

    # -- процедурные текстуры --------------------------------------------------
    def _ensure_textures(self, hw: float, hh: float) -> None:
        """Создаёт/обновляет кэш процедурных текстур для заданного размера тайла.
        Создаёт ромбовидные PhotoImage с прозрачностью за пределами верхней грани."""
        key = (int(hw), int(hh))
        if getattr(self, "_texture_cache_key", None) == key:
            return
        try:
            from PIL import Image, ImageDraw, ImageFilter, ImageTk
        except Exception:
            self._textures = {}
            self._texture_photos = {}
            self._texture_cache_key = key
            return

        # Размер ромба: ширина = 2*hw, высота = 2*hh
        # Делаем немного больше для качества
        dw = max(16, int(hw * 2))
        dh = max(16, int(hh * 2))
        # Размер изображения с запасом
        img_w = dw + 4
        img_h = dh + 4
        cx = img_w // 2
        cy = img_h // 2

        def make_diamond_mask(base_img: Image.Image) -> Image.Image:
            """Наложить ромб-маску на базовую текстуру."""
            mask = Image.new("L", (img_w, img_h), 0)
            md = ImageDraw.Draw(mask)
            # Ромб: top, right, bottom, left
            md.polygon([
                (cx, 2),           # top
                (img_w - 2, cy),   # right
                (cx, img_h - 2),   # bottom
                (2, cy),           # left
            ], fill=255)
            # Применяем маску
            result = base_img.resize((img_w, img_h), Image.Resampling.LANCZOS)
            result.putalpha(mask)
            return result

        # Песок: шум бежевых оттенков (dug == 0)
        tw = max(32, int(hw * 4))
        th = max(32, int(hh * 4))
        img_sand = Image.new("RGBA", (tw, th), (194, 160, 102, 255))
        draw = ImageDraw.Draw(img_sand)
        import random
        rng = random.Random(42)
        for _ in range(tw * th // 4):
            x = rng.randrange(tw)
            y = rng.randrange(th)
            v = rng.randint(-20, 20)
            c = max(0, min(255, 194 + v))
            draw.point((x, y), fill=(c, max(0, min(255, 160 + v)), max(0, min(255, 102 + v)), 255))
        sand_diamond = make_diamond_mask(img_sand)

        # Камень: более темные, контрастные шумы (dug > 0 и dug < 8)
        img_rock = Image.new("RGBA", (tw, th), (110, 110, 110, 255))
        draw = ImageDraw.Draw(img_rock)
        rng = random.Random(43)
        for _ in range(tw * th // 3):
            x = rng.randrange(tw)
            y = rng.randrange(th)
            v = rng.randint(-40, 40)
            c = max(0, min(255, 110 + v))
            draw.point((x, y), fill=(c, c, c, 255))
        img_rock = img_rock.filter(ImageFilter.SMOOTH)
        rock_diamond = make_diamond_mask(img_rock)

        # Специя: красновато-оранжевые искры (есть специя в клетке)
        img_spice = Image.new("RGBA", (tw, th), (200, 100, 30, 255))
        draw = ImageDraw.Draw(img_spice)
        rng = random.Random(44)
        for _ in range(tw * th // 2):
            x = rng.randrange(tw)
            y = rng.randrange(th)
            v = rng.randint(-30, 30)
            r = max(0, min(255, 200 + v))
            g = max(0, min(255, 100 + v))
            b = max(0, min(255, 30 + v))
            draw.point((x, y), fill=(r, g, b, 255))
        spice_diamond = make_diamond_mask(img_spice)

        # Конвертируем в PhotoImage через ImageTk (НЕ tk.PhotoImage(image=PIL)).
        # master обязателен: без него ImageTk берёт tk._default_root — первый
        # когда-либо созданный в процессе Tk. Если тест открыл другой root,
        # картинка живёт в чужом интерпретаторе и Canvas выдаёт
        # «image "pyimageNN" does not exist».
        try:
            self._texture_photos = {
                "sand": ImageTk.PhotoImage(sand_diamond, master=self),
                "rock": ImageTk.PhotoImage(rock_diamond, master=self),
                "spice": ImageTk.PhotoImage(spice_diamond, master=self),
            }
            self._textures = {
                "sand": sand_diamond,
                "rock": rock_diamond,
                "spice": spice_diamond,
            }
        except Exception:
            self._texture_photos = {}
            self._textures = {}

        self._texture_cache_key = key
