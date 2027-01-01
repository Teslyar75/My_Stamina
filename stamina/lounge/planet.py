"""«Оживи планету» — тренажёр терраформера: короткие вылазки, где машиной управляет сущность пилота.

Карта региона → сектор. Стрелки едут, Пробел копает, Enter сажает; буквы набирают команду на изучаемом
языке («dig», «go left»). Правила — stamina/planet_model.py, команды — stamina/planet_words.py.
"""
from __future__ import annotations

from stamina.i18n import t as _t

import os
import time
import tkinter as tk

from stamina import lab_data, lab_hook, nav, pilots, planet_exam as exam, planet_lessons as pl, planet_model as pm, planet_scene as ps, planet_story as story, planet_talk, planet_valley as pv, planet_words as words, terraformer_hook, theme
from stamina.entity_view import EntityView
from stamina.hud import HudButton
from stamina.theme import AMBER, BG, CYAN, GREEN, LINE, MUTED, PANEL, RED, TEXT, blend, px

from . import store
from .base import GameShell
from .planet_capsule import Capsule, draw_thing, meaning, theme_name
from stamina.planet_frames import BOXES, CAST, FRAMES, PAGE, PER_PAGE, speaker

from .planet_comic import INK, draw_face, draw_frame, draw_globe, draw_page
from .planet_sheet import ExamFlight, part_name, theme_name as topic_name, theme_title

SOIL, ROCK, WATER, LEAF, BLOOM = "#7A4A2B", "#5E6672", "#2E9BFF", "#3FA34D", "#FFD1E8"
FRAME_MS = 45
NAME = "Max"                # имя терраформера: одинаково звучит на всех пяти языках
DAWN_MS = 170               # шаг, с которым зелень дорастает в конце
LEFT_ARROWS = {"left": "←", "right": "→", "up": "↑", "down": "↓", "dig": "␣", "plant": "⏎"}
MEANING = {"left": _t("влево"), "right": _t("вправо"), "up": _t("вверх"), "down": _t("вниз"),
           "dig": _t("копать"), "plant": _t("посадить")}
REFUSAL = {"edge": _t("Дальше край сектора"), "rock": _t("Скала: терраформер A1 её не возьмёт"),
           "spring": _t("Это источник: объезжайте"), "dug": _t("Здесь уже русло"),
           "dry": _t("Земля сухая: подведите воду ближе"), "green": _t("Здесь уже растёт"), "over": ""}
ICONS = {"a1-1": "tree", "a1-2": "moon", "a1-3": "fish", "a1-4": "hill", "a1-5": "apple", "a1-6": "cat"}
#: Что у каждого языка своё.
PER_LANG = {"stars": dict, "valleys": dict, "points": dict, "paid": list}
TIPS = {"a1-1": _t("Копайте от источника: вода пойдёт следом. Посадите росток на влажной земле, дальше он растёт сам."),
        "a1-2": _t("Скалы не копаются. Ведите русло вдоль них."),
        "a1-3": _t("Два источника: соедините их одним руслом."),
        "a1-4": _t("Старое русло сухое. Дайте ему воду, и она пройдёт его целиком."),
        "a1-5": _t("Русло делит зелень. Сажайте ростки на обоих берегах."),
        "a1-6": _t("Здесь есть всё сразу. Сначала осмотритесь, потом копайте.")}


def load_state() -> dict:
    s = store.load().get("planet")
    s = s if isinstance(s, dict) else {}
    for key, kind in (("stars", dict), ("said", dict), ("paid", list), ("valleys", dict), ("named", dict), ("points", dict)):
        if not isinstance(s.get(key), kind):
            s[key] = kind()
    return s


#: Вкладки игры: в каждой своя работа. «room» — готовый экран (ангар, лаборатория), остальное рисует сама игра.
TABS = nav.PLANET_TABS
ROOMS = {"hangar": terraformer_hook, "lab": lab_hook}


def open_from(app, tab: str = "planet") -> None:
    """Открыть вкладку игры из любого места программы; начатая работа сохраняется."""
    app.show("lounge")
    lounge = app.screens.get("lounge")
    if not hasattr(lounge, "launch"):
        return
    if not isinstance(lounge.game, PlanetGame):
        lounge.launch(PlanetGame.game_id)
        if not isinstance(lounge.game, PlanetGame):         # другой скин: игра только в «Звездолёте»
            return
    if lounge.game.paused:
        lounge.game.toggle_pause()
    if lounge.game.tab != tab:
        lounge.game.show_tab(tab)


def robot_id() -> str:
    """Терраформер, выбранный в ангаре; иначе A1."""
    from stamina import terraformer_models as tm
    rid = ((pilots.read_json(pilots.active_dir() / "english.json") or {}).get("settings") or {}).get("terraformer_cefr")
    return rid if rid in {r.id for r in tm.ROBOTS} else "a1"


class PlanetGame(GameShell):
    game_id = "planet"
    title = _t("ТЕРРАФОРМЕР · ОЖИВИ ПЛАНЕТУ")
    tools_row = True

    def __init__(self, master, **kw) -> None:
        self.state = load_state()
        self.folder = pilots.active_dir()
        self.captain = pilots.is_captain()
        self.lang = self.state.get("lang") if self.state.get("lang") in pm.LANGS else pm.main_lang(self.folder)
        self.theme, self.part_index = "family", 0
        self.tab = "planet"
        self.reading = True                         # вкладка «Корабль»: листаем комикс или открыта тема кадра
        at = self.state.get("frame")
        self.frame_at = at if isinstance(at, int) and -1 <= at < len(FRAMES) else 0     # -1 — страница героев
        self.kept: dict[str, tuple] = {}            # начатая работа вкладок, которых сейчас не видно
        self.rooms: dict[str, tk.Widget] = {}       # экраны ангара и лаборатории, собираются при первом заходе
        self._room_live = False
        self._use_lang()
        self.name = str(self.state.get("name") or NAME)
        self.sound = bool(self.state.get("sound", True))
        self.run: pm.Expedition | None = None       # None — карта региона
        self.capsule: Capsule | None = None         # вид из шлема
        self.index = 0
        self.buf, self.msg, self.msg_color = "", "", MUTED
        self.done: dict | None = None               # итог вылазки
        self.t0, self._dawn = time.perf_counter(), 0.0
        self.spots: list[tuple[float, float, float, float, object]] = []
        self._saying, self._sprites = False, {}
        super().__init__(master, **kw)
        self.being = EntityView(self.canvas)
        self._look_around()
        self.canvas.bind("<Button-1>", self._on_click)
        self.show_map()

    def build_tools(self) -> None:
        def button(text, go, width, color=CYAN):
            b = HudButton(self.toolbar, text, go, height=34, font_size=10, width=width, color=color)
            b.pack(side=tk.LEFT, padx=(px(4), 0))
            return b
        self.tab_buttons = {}
        for name, title in TABS:
            b = self.tab_buttons[name] = HudButton(self.tools, title, lambda n=name: self.show_tab(n), height=36, font_size=11, width=170)
            b.pack(side=tk.LEFT, padx=(0, px(4)))
        self.btn_lang = button("", self.next_lang, 130)
        self.btn_sound = button("", self.toggle_sound, 130)
        self.btn_name = button("", self.rename, 150, AMBER)
        button(_t("УЧИТЬСЯ"), self.study, 110, GREEN)
        self._label_tools()

    def _label_tools(self) -> None:
        self.btn_lang.set_text(_t("ЯЗЫК: {0}").format(self.lang.upper()))
        self.btn_name.set_text(_t("ИМЯ: {0}").format(self.name.upper()))
        self.btn_sound.set_text(_t("ГОЛОС: ДА") if self.sound else _t("ГОЛОС: НЕТ"))

    def study(self) -> None:
        """К урокам: закрыта ступень предложений — в грамматику, иначе в «Путь»."""
        if self.app is not None:
            passed = pl.passed_levels(self.folder, self.lang)
            pl.open_study(self.app, self.lang, "path" if len(passed) == len(pl.LESSONS[self.lang]) else "grammar")

    # -- состояние -----------------------------------------------------------------
    def _look_around(self) -> None:
        """Перечитать успехи пилота: энергия, сущность, выученные слова, бонус за печать."""
        days = pm.xp_by_day(self.folder)
        pm.settle(self.state, days)
        self.to_next = pm.xp_to_next(days)
        self.graph = lab_data.collect(self.folder)
        self.entity, self.skills = self.graph.entity(), self.graph.counts()
        self.bonus = pm.bonus_moves(self.folder) + (self.entity["vitality"] >= 0.5)
        self.known = pl.known_words(self.folder, self.lang)
        self.smart = planet_talk.ready()        # ИИ-агент оценит свободную речь
        self.save()

    def save(self) -> None:
        self.state["lang"], self.state["sound"] = self.lang, self.sound
        data = store.load()
        data["planet"] = self.state
        store.save(data)

    def _stars(self, sector_id: str) -> int:
        n = self.state["stars"].get(sector_id)
        return n if isinstance(n, int) and 0 < n <= 3 else 0

    def valley(self, sector_id: str) -> int:
        n = self.state["valleys"].get(sector_id)
        return n if isinstance(n, int) and 0 < n <= 3 else 0

    def points(self, sector_id: str) -> int:
        n = self.state["points"].get(sector_id)
        return n if isinstance(n, int) and n > 0 else 0

    def show_score(self) -> None:
        self.score = self.total()
        store.set_best(self.game_id, self.score)
        self._update_labels()

    def spend(self, key: str) -> None:
        """Энергия уходит один раз на вылазку: повтор до первой звезды бесплатный."""
        if key not in self.state["paid"]:
            self.state["paid"].append(key)
            self.state["energy"] = max(0, self.state["energy"] - 1)
            self.save()

    def unpay(self, key: str) -> None:
        if key in self.state["paid"]:
            self.state["paid"].remove(key)

    def is_open(self, i: int) -> bool:
        prev = pm.SECTORS[i - 1].id
        return self.captain or i == 0 or self.valley(prev) > 0 or self._stars(prev) > 0

    def _said(self, action: str) -> int:
        n = self.state["said"].get(f"{self.lang}:{action}")
        return n if isinstance(n, int) else 0

    def learned(self, action: str) -> bool:
        return words.learned(self.lang, action, self._said(action), self.known)

    def next_lang(self) -> None:
        mine = self.studied()
        if len(mine) < 2:
            self._tell(_t("Другие языки появятся здесь, когда вы начнёте их учить"), MUTED)
            return
        self.kept.clear()                       # начатое собрано из слов одного языка
        if self.capsule is not None or self.run is not None:
            self._home()
        self.lang = mine[(mine.index(self.lang) + 1) % len(mine)]
        self._use_lang()
        self.known, self.buf = pl.known_words(self.folder, self.lang), ""
        self.save()
        self._label_tools()
        self.redraw()

    def toggle_sound(self) -> None:
        self.sound = not self.sound
        if not self.sound:
            self.hush()
        self.save()
        self._label_tools()

    # -- вкладки ------------------------------------------------------------------------
    def _switch(self, tab: str) -> None:
        """Сменить вкладку: начатое в прежней ждёт на том же месте."""
        if tab == self.tab:
            return
        self._room_stop()
        if self.capsule is not None:
            self.capsule.close()
        self.hush()
        self.kept[self.tab] = (self.capsule, self.run, self.done, self.buf)
        self.tab = tab
        self.capsule, self.run, self.done, self.buf = self.kept.pop(tab, (None, None, None, ""))
        self.msg = ""
        self._show_room()

    def show_tab(self, tab: str) -> None:
        """Кнопка вкладки: чужая — перейти, своя — к её началу."""
        if tab == self.tab:
            if tab not in ROOMS:
                self.reading = self.capsule is None     # из разговора — к его теме, с темы — к комиксу
                self._home()
            return
        self._switch(tab)
        self._look_around()
        self.backspace_edits = tab != "planet" or self.capsule is not None or self.run is not None
        self.show_score()
        self.redraw()
        self.focus_set()

    def _show_room(self) -> None:
        """Ангар и лаборатория — готовые экраны на месте игрового поля."""
        for room in self.rooms.values():
            room.pack_forget()
        if self.tab not in ROOMS:
            if not self.canvas.winfo_manager():
                self.canvas.pack(fill=tk.BOTH, expand=True)
            return
        self.help_overlay.hide()
        if self.tab not in self.rooms:
            hook = ROOMS[self.tab]
            room = hook.create(hook.load_class(), self.canvas.master, self.app)
            if room is None:                    # экран не собрался: причина в журнале отсека
                room = tk.Label(self.canvas.master, text=_t("Отсек не открылся. Подробности в журнале ошибок."), bg=PANEL, fg=AMBER, font=theme.font(12))
            self.rooms[self.tab] = room
        self.canvas.pack_forget()
        self.rooms[self.tab].pack(fill=tk.BOTH, expand=True)
        self._room_start()

    def _room_start(self) -> None:
        room = self.rooms.get(self.tab)
        if room is not None and not self._room_live:
            self._room_live = True
            if hasattr(room, "refresh"):
                room.refresh()
            if hasattr(room, "start"):
                room.start()

    def _room_stop(self) -> None:
        room = self.rooms.get(self.tab)
        if room is not None and self._room_live and hasattr(room, "stop"):
            room.stop()
        self._room_live = False

    def _room_key(self, e: tk.Event) -> None:
        room, k = self.rooms.get(self.tab), e.keysym
        if hasattr(room, "on_key"):
            room.on_key(e)
        elif hasattr(room, "step") and k in ("Left", "Right"):
            room.step(1 if k == "Right" else -1)
        elif hasattr(room, "choose") and k in ("Return", "KP_Enter"):
            room.choose()

    def _label_tabs(self) -> None:
        """Точка у вкладки, где ждёт начатая работа."""
        for name, title in TABS:
            kept = self.kept.get(name)
            self.tab_buttons[name].set_text(title + (" ●" if kept and (kept[0] or kept[1]) else ""))
            self.tab_buttons[name].set_active(name == self.tab)

    def show_map(self) -> None:
        """Карта планеты; начатая вылазка сбрасывается."""
        self._switch("planet")
        self._home()

    def _home(self) -> None:
        """Начало вкладки: карта или лист."""
        if self.capsule is not None:
            self.capsule.close()
            self.hush()
        if self.run is not None or self.capsule is not None:
            self._look_around()
        self.capsule = None
        self.run, self.done, self.buf, self.msg = None, None, "", ""
        self.backspace_edits = self.tab != "planet"
        self.show_score()
        self.redraw()

    def open_sector(self, i: int) -> bool:
        """Начать вылазку. Энергия тратится с первым ходом; пока нет ни одной звезды, повтор бесплатный."""
        self._switch("planet")
        self.index, sector = i, pm.SECTORS[i]
        if not self.is_open(i):
            self._tell(_t("Сначала оживите предыдущий сектор"), AMBER)
        elif not (self.captain or sector.id in self.state["paid"] or self.state["energy"] > 0):
            self._tell(self._no_energy(), AMBER)
        else:
            self.run, self.done, self.buf = pm.Expedition(sector, self.bonus), None, ""
            self.backspace_edits = True         # иначе лишний Backspace уводил бы из вылазки
            self._tell(TIPS[sector.id], MUTED)
            return True
        return False

    def _use_lang(self) -> None:
        """У каждого языка своя планета: сектора, баллы и оплаченные вылеты не смешиваются."""
        langs = self.state.get("langs")
        if not isinstance(langs, dict):         # запись до разделения: всё пройденное — у текущего языка
            langs = self.state["langs"] = {self.lang: {k: self.state[k] for k in PER_LANG}}
        mine = langs.setdefault(self.lang, {})
        for key, kind in PER_LANG.items():
            if not isinstance(mine.get(key), kind):
                mine[key] = kind()
            self.state[key] = mine[key]

    def studied(self) -> list[str]:
        """Языки, которые пилот учит; текущий — всегда."""
        return [c for c in pm.LANGS if c == self.lang or pm.language_xp(self.folder, c) > 0]

    # -- экзаменационный лист ----------------------------------------------------------
    def open_sheet(self) -> None:
        """Корабль: разговоры темы; начатая часть сбрасывается."""
        self._switch("ship")
        self.reading = False
        self._home()

    def open_part(self, i: int) -> bool:
        """Сдавать часть листа. Это учёба: энергию она не тратит, а даёт."""
        self._switch("ship")
        self.part_index, part = i, exam.PARTS[i]
        if not (self.captain or exam.is_open(exam.sheet(self.state, self.lang, self.theme), part)):
            self._tell(_t("Проверка откроется, когда все части сданы на {0} %").format(exam.PASS), AMBER)
        else:
            self.run, self.done, self.capsule = None, None, ExamFlight(self, part)
            self.backspace_edits = True
            self.redraw()
            self.capsule.give_task()
            return True
        return False

    @staticmethod
    def ui() -> str:
        from stamina.i18n import language
        return language()

    def hear_signal(self) -> None:
        """Слова поселенцев вслух."""
        self.say(story.page(self.state, self.lang, self.theme, self.ui())["signal"])

    def turn(self, step: int) -> None:
        """Листать комикс по кадрам; перед первым — страница героев."""
        self.show_frame(max(-1, min(len(FRAMES) - 1, self.frame_at + step)))

    def show_frame(self, at: int) -> None:
        if at != self.frame_at:
            self.frame_at = self.state["frame"] = at
            self.save()
        self._tell("")

    def open_frame(self) -> None:
        """Войти в кадр: разговоры на его тему. Темы ещё нет — листаем дальше."""
        theme = FRAMES[self.frame_at][0] if self.frame_at >= 0 else ""
        if theme in exam.THEMES:
            self.open_theme(theme)
        else:
            self.turn(1)

    def open_theme(self, theme: str) -> None:
        """Страница темы: девять разговоров, выбран первый несданный."""
        best = exam.sheet(self.state, self.lang, theme)["best"]
        self.theme, self.reading = theme, False
        self.part_index = next((i for i, p in enumerate(exam.PARTS) if best.get(p, 0) < exam.PASS), len(exam.PARTS) - 1)
        self._tell("")

    def _caption(self, x: float, y: float, w: float, text: str, size: int = 11) -> int:
        """Слова рассказчика в жёлтой плашке, как в комиксе. Возвращает нижний край."""
        c = self.canvas
        it = c.create_text(x + px(10), y + px(6), text=text, fill=INK, font=theme.font(size), anchor="nw", width=w - px(20))
        low = c.bbox(it)[3] + px(6)
        c.create_rectangle(x, y, x + w, low, fill="#F7E7A6", outline=INK, width=px(2))
        c.tag_raise(it)
        return low

    def _button(self, x1: float, y: float, x2: float, text: str, go, bright: bool = True) -> None:
        c = self.canvas
        c.create_rectangle(x1, y, x2, y + px(26), fill=AMBER if bright else "#1B2130", outline=INK, width=px(2))
        c.create_text((x1 + x2) / 2, y + px(13), text=text, fill=INK if bright else TEXT, font=theme.font(11, True))
        self.spots.append((x1, y, x2, y + px(26), go))

    def _draw_cast(self, w: int, h: int) -> None:
        """Страница героев: завязка и портреты."""
        c, ui, m, gap = self.canvas, self.ui(), px(24), px(12)
        c.create_rectangle(0, 0, w, h, fill="#10131C", outline="")
        self._text(w / 2, px(12), _t("ПИЛОТ ЗВЕЗДОЛЁТА"), AMBER, 20, True, "n")
        low = self._caption(m, px(54), w - 2 * m, story.prologue(ui), 12) + px(14)
        cols, rows = 5, 2
        wide, tall = (w - 2 * m - gap * (cols - 1)) / cols, (h - low - px(62) - gap * (rows - 1)) / rows
        side = min(wide, tall - px(48))
        for i, who in enumerate(CAST):
            x, y = m + i % cols * (wide + gap) + wide / 2, low + i // cols * (tall + gap)
            at = draw_face(c, who, x - side / 2, y, side)
            if at:
                c.create_rectangle(*at, outline=INK, width=px(3))
            bottom = self._text(x, y + side + px(3), story.name(who, ui), AMBER if who == "captain" else "#FFFFFF", 11, True, "n")
            self._text(x, bottom, story.about(who, ui), TEXT, 8, anchor="n", width=wide)
        self._button(w / 2 - px(110), h - px(52), w / 2 + px(110), "▶ " + _t("ДАЛЬШЕ"), lambda: self.turn(1))

    def _draw_comic(self, w: int, h: int) -> None:
        """Комикс: кадр крупно, рядом вся страница. Кадр — вход в разговор по своей теме."""
        if self.frame_at < 0:
            self._draw_cast(w, h)
            return
        c, ui, m = self.canvas, self.ui(), px(12)
        page, n = divmod(self.frame_at, PER_PAGE)
        topic, words = FRAMES[self.frame_at]
        c.create_rectangle(0, 0, w, h, fill="#10131C", outline="")
        foot, split = h - px(26), w * .72
        whole = draw_page(c, split, m, w - split - m, foot - m, page)
        if whole:
            k = (whole[2] - whole[0]) / PAGE[0]
            head = whole[1] + (BOXES[page][0][1] - 16) * k     # шапка страницы: слова пишет программа
            c.create_rectangle(whole[0] + 26 * k, whole[1] + 24 * k, whole[2] - 26 * k, head, fill="#F2C21A", outline=INK, width=px(1))
            c.create_text((whole[0] + whole[2]) / 2, (whole[1] + 24 * k + head) / 2, text=_t("ПИЛОТ ЗВЕЗДОЛЁТА") + f" · {page + 1}", fill="#C8202B", font=theme.font(max(6, int(56 * k)), True))
            for i, box in enumerate(BOXES[page]):
                spot = [whole[j % 2] + box[j] * k for j in range(4)]
                if i == n:
                    c.create_rectangle(*spot, outline=AMBER, width=px(4))
                self.spots.append((*spot, lambda at=page * PER_PAGE + i: self.show_frame(at)))
        top = self._caption(m, m, split - 2 * m, words[exam.fam.LANGS.index(ui)], 12) + px(6)
        big = draw_frame(c, m, top, split - 2 * m, foot - top - px(34), self.frame_at) or (m, top, split - m, foot - px(34))
        ready = topic in exam.THEMES
        best = exam.sheet(self.state, self.lang, topic)["best"] if ready else {}
        won = sum(best.get(p, 0) >= exam.PASS for p in exam.PARTS)
        label = (("✓ " if won == len(exam.PARTS) else "▶ ") + _t("ГОВОРИТЬ · {0}").format(topic_name(topic)) + f" · {won} / {len(exam.PARTS)}") if ready \
            else _t("Тема «{0}» скоро · дальше ▶").format(topic_name(topic))
        x1, x2 = (big[0], big[2]) if big[2] - big[0] > px(330) else ((big[0] + big[2]) / 2 - px(165), (big[0] + big[2]) / 2 + px(165))
        self._button(x1, big[3] + px(5), x2, label, self.open_frame, ready)
        self.spots.append((big[0], big[1], big[2], big[3], self.open_frame))
        note = self.msg or _t("← → — листать · Enter — говорить · Tab — на планету") + f" · {self.frame_at + 1} / {len(FRAMES)}"
        self._text(w / 2, h - px(5), note, self.msg_color if self.msg else MUTED, 10, anchor="s", width=w - px(40))

    def _draw_theme(self, w: int, h: int) -> None:
        """Тема кадра: рассказ, слова поселенцев и девять разговоров — части экзамена."""
        c, row, ui, m = self.canvas, exam.sheet(self.state, self.lang, self.theme), self.ui(), px(14)
        page = story.page(self.state, self.lang, self.theme, ui)
        c.create_rectangle(0, 0, w, h, fill="#10131C", outline="")
        self._text(w / 2, px(8), page["title"].upper(), AMBER, 15, True, "n")
        self._text(w / 2, px(32), theme_title(self.theme) + f" · A1 · {self.lang.upper()} · " + (_t("ИИ на связи") if self.smart else _t("ИИ не подключён, проверяет программа")), MUTED, 10, anchor="n")
        self._text(px(30), px(8), "◀", AMBER, 16, True, "n")
        self.spots.append((0, 0, px(60), px(40), self.back_to_comic))
        low = self._caption(m, px(52), w - 2 * m, page["text"]) + px(6)
        y0 = low
        low = self._text(m + px(4), low, f"🔊 {story.name('margaret', ui)}: «{page['signal']}»", CYAN, 11, True, width=w - 2 * m) + px(8)
        self.spots.append((m, y0, w - m, low, self.hear_signal))
        foot, half = h - px(26), m + (w - 2 * m) * .46
        at = self.frame_at if self.frame_at >= 0 and FRAMES[self.frame_at][0] == self.theme else next(i for i, f in enumerate(FRAMES) if f[0] == self.theme)
        big = draw_frame(c, m, low, half - m, foot - low - px(22), at)
        if page["planet"]:
            self._text(m + (half - m) / 2, (big[3] if big else foot - px(22)) + px(4), page["planet"], GREEN, 10, True, "n", half - m)
        left, step = half + px(12), (foot - low) / len(exam.PARTS)
        for i, part in enumerate(exam.PARTS):
            y, best, open_ = low + i * step, row["best"].get(part, 0), self.captain or exam.is_open(row, part)
            here, good = i == self.part_index, best >= exam.PASS
            c.create_rectangle(left, y, w - m, y + step - px(4), fill=blend(PANEL, CYAN, .16 if here else .05), outline=AMBER if here else LINE, width=px(2) if here else 1)
            mid = y + (step - px(4)) / 2
            who = story.name(speaker(self.theme, part), ui)
            c.create_text(left + px(16), mid, text="✓" if good else "▶" if open_ else "🔒", fill=GREEN if good else AMBER if open_ else MUTED, font=theme.font(11, True))
            c.create_text(left + px(34), mid, text=part_name(part), fill=TEXT, font=theme.font(11, True), anchor="w")
            c.create_text(left + (w - m - left) * .6, mid, text=who, fill=MUTED, font=theme.font(10), anchor="w")
            c.create_text(w - m - px(10), mid, text=f"{best} %" if best else "—", fill=GREEN if good else AMBER if best else MUTED, font=theme.font(11, True), anchor="e")
            self.spots.append((left, y, w - m, y + step - px(4), lambda n=i: self.open_part(n)))
        keys = _t("↑ ↓ — разговор · Enter — начать · Пробел — слушать · Backspace — к комиксу")
        due = _t("Следующая проверка: {0}.").format(row["due"]) if row["due"] else _t("Тема закрыта!") if exam.closed(row) else ""
        self._text(w / 2, h - px(5), self.msg or " · ".join(t for t in (due, keys) if t), self.msg_color if self.msg else MUTED, 10, anchor="s", width=w - px(40))

    def back_to_comic(self) -> None:
        self.reading = True
        self._tell("")

    def total(self) -> int:
        """Счёт: лучшие баллы секторов и звёзды тренажёра каналов."""
        return sum(self._stars(s.id) + self.points(s.id) for s in pm.SECTORS)

    def open_capsule(self, i: int) -> bool:
        """Главная игра: оживить сектор словами."""
        self._switch("planet")
        self.index, sid = i, pm.SECTORS[i].id
        if not self.is_open(i):
            self._tell(_t("Сначала оживите предыдущий сектор"), AMBER)
        elif not (self.captain or f"valley:{sid}" in self.state["paid"] or self.state["energy"] > 0):
            self._tell(self._no_energy(), AMBER)
        else:
            self.run, self.done, self.capsule = None, None, Capsule(self, sid)
            self.backspace_edits = True
            self.redraw()
            self.say_orion(f"{self.capsule.orion} {self.capsule.task()}")
            return True
        return False

    def after_flight(self) -> None:
        """Сектор ожил: карта, выбран следующий."""
        if isinstance(self.capsule, ExamFlight):
            won = self.capsule.stars
            self.open_sheet()
            if won and self.part_index + 1 < len(exam.PARTS):
                self.part_index += 1
                self.redraw()
            return
        won = self.capsule is None or self.capsule.stars
        self.show_map()
        if won and self.index + 1 < len(pm.SECTORS):
            self.index += 1
            self.redraw()

    def recalled(self, thing: str) -> bool:
        """Пилот помнит слово: отметил «знаю» в отсеке языка или дважды назвал здесь без ошибки."""
        low = {k.lower() for k in self.known}
        return any(a.lower() in low for a in pv.answers(thing, self.lang)) or \
            int(self.state["named"].get(f"{self.lang}:{thing}") or 0) >= pv.RECALL

    @staticmethod
    def robot_id() -> str:
        return robot_id()

    def rename(self) -> None:
        """Как звать терраформер: латиницей, чтобы имя узнали и клавиатура, и микрофон."""
        from tkinter import simpledialog
        got = simpledialog.askstring(_t("Имя терраформера"), _t("Латинские буквы, от 2 до 12:"), initialvalue=self.name, parent=self)
        if got is not None:
            self.set_name(got)
        self.focus_set()

    def set_name(self, name: str) -> bool:
        name = name.strip()
        if not (2 <= len(name) <= 12 and name.isascii() and name.isalpha()):
            return False
        self.name = self.state["name"] = name[0].upper() + name[1:]
        self.save()
        self._label_tools()
        self.redraw()
        return True

    def _no_energy(self) -> str:
        if self.to_next:
            return _t("Энергия кончилась. Ещё {0} XP учёбы, и можно лететь").format(self.to_next)
        return _t("На сегодня энергия набрана полностью. Завтра будет новая")

    def _tell(self, text: str, color: str = MUTED) -> None:
        self.msg, self.msg_color = text, color
        self.redraw()

    # -- ход -------------------------------------------------------------------------
    def do(self, action: str, typed: bool = False) -> bool:
        run = self.run
        if run is None or run.over or self.paused:
            return False
        before = run.facing
        why = run.act(action)
        if why != "ok":
            self._tell(REFUSAL[why], AMBER)
            return False
        self.spend(run.sector.id)
        if not typed:
            self.msg = ""
            if action not in pm.DIRS or run.facing != before:
                self.say(words.phrase(self.lang, action))
        self.redraw()
        return True

    def command(self, text: str) -> bool:
        """Команда словами: «go left 3». Верная учит сущность, каждая пятая даёт лишний ход."""
        got = words.understand(self.lang, text)
        if got is None:
            self._tell(_t("Сущность не поняла: «{0}»").format(text.strip()), RED)
            return False
        action, count = got
        done = 0
        while done < count and self.do(action, typed=True):
            done += 1
        if not done:
            return False
        was = self.learned(action)
        self.state["said"][f"{self.lang}:{action}"] = self._said(action) + 1
        self.save()
        extra = self.run.said()
        self.say(words.phrase(self.lang, action))
        if self.learned(action) and not was:
            self._tell(_t("Сущность усвоила команду «{0}»").format(words.phrase(self.lang, action)), GREEN)
        elif extra:
            self._tell(_t("Пять верных команд: +1 ход"), GREEN)
        else:
            self._tell("")
        return True

    def say(self, text: str) -> None:
        if not self.sound or self._saying or os.environ.get("STAR_TYPING_SILENT"):
            return                              # фраза ещё звучит: очередь отстала бы от машины
        from stamina.languages import speech
        self._saying = True

        def end(*_a) -> None:
            self._saying = False
        speech.speak(text, self.lang, on_error=end, on_done=end)

    def say_orion(self, text: str) -> None:
        """Голос Ориона на языке интерфейса."""
        if not self.sound or os.environ.get("STAR_TYPING_SILENT"):
            return
        from stamina.i18n import language
        from stamina.voice import agent_voice, tts
        ui = language()
        try:
            tts.speak(text, voice=agent_voice.orion_voice(ui), lang=ui)
        except Exception as exc:  # noqa: BLE001 — без голоса контрольная идёт дальше, текст на экране
            pilots.log_error(f"planet: {type(exc).__name__}: {exc}", "planet_error.log")

    def hush(self) -> None:
        """Замолчать: пилот говорит."""
        if not os.environ.get("STAR_TYPING_SILENT"):
            from stamina.voice import tts
            tts.stop()

    def _finish(self) -> None:
        run = self.run
        stars, sid = run.stars(), run.sector.id
        best = self._stars(sid)
        if stars:
            self.state["stars"][sid] = max(best, stars)
            self.unpay(sid)
        self.done = {"stars": stars, "green": len(run.green), "better": stars > best}
        self.save()
        self.show_score()
        self.redraw()

    # -- клавиши и мышь ----------------------------------------------------------------
    def restart(self) -> None:
        super().restart()
        if isinstance(self.capsule, ExamFlight):
            self.open_part(self.part_index)
        elif self.capsule is not None:
            self.open_capsule(self.index)
        elif self.run is None:
            self._home() if self.tab not in ROOMS else None
        else:
            self.open_sector(self.index)

    def stop(self) -> None:
        super().stop()
        self._room_stop()
        if self.capsule is not None:
            self.capsule.close()

    def on_key(self, e: tk.Event) -> None:
        k = e.keysym
        if k == "F7":                           # следующая вкладка
            names = [n for n, _title in TABS]
            self.show_tab(names[(names.index(self.tab) + 1) % len(names)])
            return
        if self.tab in ROOMS:
            self._room_key(e)
            return
        if self.handle_help_keys(e):
            return
        if k == "Escape":
            self.toggle_pause()
            return
        if self.paused:
            return
        enter = k in ("Return", "KP_Enter")
        if self.capsule is not None:
            self.capsule.on_key(e)
        elif self.tab == "ship":
            if k == "Tab" or k == "BackSpace" and self.reading:
                self.show_tab("planet")
            elif self.reading:
                if enter:
                    self.open_frame()
                elif k in ("Left", "Up", "Right", "Down", "space"):
                    self.turn(-1 if k in ("Left", "Up") else 1)
            elif k in ("BackSpace", "Left"):
                self.back_to_comic()
            elif k in ("Up", "Down"):
                self.part_index = max(0, min(len(exam.PARTS) - 1, self.part_index + (1 if k == "Down" else -1)))
                self._tell("")
            elif enter:
                self.open_part(self.part_index)
            elif k == "space":
                self.hear_signal()
        elif self.run is None and k == "Tab":
            self.show_tab("ship")
        elif self.run is None:
            step = {"Left": -1, "Right": 1, "Up": -3, "Down": 3}.get(k)
            if step and 0 <= self.index + step < len(pm.SECTORS):
                self.index += step
                self._tell("")
            elif enter:
                self.open_capsule(self.index)
            elif k == "space":
                self.open_sector(self.index)
        elif self.done:
            if enter:
                self._next()
            elif k == "space":
                self.open_sector(self.index)
        elif k in ("Left", "Right", "Up", "Down"):
            self.do(k.lower())
        elif enter:
            text, self.buf = self.buf, ""
            self.command(text) if text.strip() else self.do("plant")
        elif k == "BackSpace":
            self.buf = self.buf[:-1]
            self.redraw()
        elif k == "space" and not self.buf:
            self.do("dig")
        elif not (getattr(e, "state", 0) or 0) & 0x4 and len(e.char or "") == 1 and e.char.isprintable() and len(self.buf) < 32:
            self.buf += e.char
            self.redraw()

    def _next(self) -> None:
        """После вылазки — следующий сектор на карте."""
        won, self.done = self.done["stars"], None
        self.show_map()
        if won and self.index + 1 < len(pm.SECTORS):
            self.index += 1
        self.redraw()

    def _on_click(self, e: tk.Event) -> None:
        self.focus_set()
        ov = self.help_overlay
        if self.paused or ov.is_visible():
            return
        for x1, y1, x2, y2, go in reversed(self.spots):
            if x1 <= e.x <= x2 and y1 <= e.y <= y2:
                go()
                return

    def _click_cell(self, c: pm.Cell) -> None:
        dx, dy = c[0] - self.run.robot[0], c[1] - self.run.robot[1]
        name = next((n for n, d in pm.DIRS.items() if d == (dx, dy)), None)
        if name:
            self.do(name)
        elif dx or dy:
            self._tell(_t("За один ход терраформер едет на соседнюю клетку"), MUTED)

    # -- анимация ----------------------------------------------------------------------
    def tick_ms(self) -> int:
        return 250 if self.tab in ROOMS else FRAME_MS       # в ангаре и лаборатории анимация своя

    def on_help(self) -> bool:
        """У ангара и лаборатории своя справка."""
        if self.tab not in ROOMS:
            return super().on_help()
        from stamina.page_help import open_page_help
        open_page_help(self.app, ROOMS[self.tab].KEY)
        return True

    def pause_leave(self) -> None:
        """Пилот ушёл в другой отсек: вылазка — на паузу, ангар и лаборатория просто замирают."""
        if self.tab in ROOMS:
            self._room_stop()
        else:
            super().pause_leave()

    def _on_tick(self) -> None:
        """Поле перерисовывается только после хода, между ходами живёт одна сущность."""
        self._tick_id = None
        if not self._running or self.paused:
            return
        if self.tab in ROOMS:
            if getattr(self.app, "current", "lounge") == "lounge":
                self._room_start()
            self.schedule_tick()
            return
        run, now = self.run, time.perf_counter()
        if run is not None and run.over and self.done is None and now - self._dawn > DAWN_MS / 1000:
            self._dawn = now
            if run.grow():
                self.redraw()
            else:
                self._finish()
        self._place_being()
        self.schedule_tick()

    def _place_being(self) -> None:
        if self.capsule is not None:
            if not self.help_overlay.is_visible():
                self.capsule.animate()
            return
        spot = getattr(self, "_being_at", None)
        if spot and not self.help_overlay.is_visible():
            self.being.place(*spot, time.perf_counter() - self.t0, self.entity, self.skills)

    # -- рисунок -----------------------------------------------------------------------
    def redraw(self) -> None:
        c = self.canvas
        w, h = c.winfo_width(), c.winfo_height()
        c.delete("all")
        self.spots, self._being_at = [], None
        if not hasattr(self, "being") or w < px(200) or h < px(150):
            return
        self.being.forget()
        self._label_tabs()
        if self.tab in ROOMS:
            return
        if self.capsule is not None:
            self.capsule.draw(w, h)
            if self.paused:
                self.draw_overlay(_t("ПАУЗА"))
            return
        if self.tab == "ship":
            (self._draw_comic if self.reading else self._draw_theme)(w, h)
            if self.paused:
                self.draw_overlay(_t("ПАУЗА"))
            return
        side = max(px(250), min(px(340), int(w * 0.32)))
        (self._draw_sector if self.run is not None else self._draw_map)(w - side, h)
        self._draw_side(w - side, w, h)
        self._place_being()
        if self.done:
            self._draw_result(w - side, h)
        if self.paused:
            self.draw_overlay(_t("ПАУЗА"))

    def _text(self, x, y, text, color=TEXT, size=11, bold=False, anchor="nw", width=None, mono=False) -> int:
        """Нарисовать строку и вернуть её нижний край."""
        it = self.canvas.create_text(x, y, text=text, fill=color, font=theme.font(size, bold, mono=mono), anchor=anchor,
                                     width=width or 0, justify="center" if anchor in ("n", "center") else "left")
        box = self.canvas.bbox(it)
        return box[3] if box else int(y)

    def _draw_map(self, w: int, h: int) -> None:
        c = self.canvas
        done = story.passed(self.state, self.lang)
        c.create_rectangle(0, 0, w, h, fill="#010302", outline="")      # космос вокруг планеты
        cx, cy = w / 2, h / 2 + px(4)
        r = max(px(60), min(w / 2 - px(20), h / 2 - px(58)))
        won = .6 * sum(self.valley(s.id) for s in pm.SECTORS) / (3 * len(pm.SECTORS)) + .4 * len(done) / len(story.CHAPTERS)
        if not draw_globe(c, cx, cy, r, len(done)):     # планета оживает с каждыми тремя темами
            c.create_oval(cx - r, cy - r, cx + r, cy + r, fill=blend(PANEL, blend(SOIL, LEAF, won), 0.55),
                          outline=blend(PANEL, CYAN, 0.5), width=2)
        self._text(w / 2, px(12), _t("РЕГИОН A1 · ВЫСАДКА"), AMBER, 14, True, "n")
        if done:                                # что история уже изменила на планете
            self._text(w / 2, px(36), story.page(self.state, self.lang, done[-1], self.ui())["planet"], GREEN, 11, anchor="n", width=w - px(40))
        note = self.msg or _t("Стрелки — сектор · Enter — в капсулу · Пробел — тренажёр каналов · Tab — на корабль")
        self._text(w / 2, h - px(12), note, self.msg_color if self.msg else MUTED, 11, anchor="s", width=w - px(40))
        s = r * 0.19
        for i, sector in enumerate(pm.SECTORS):
            x, y = cx + (i % 3 - 1) * r * 0.56, cy + (i // 3 - 0.5) * r * 0.76 - px(8)
            stars, open_, valley = self._stars(sector.id), self.is_open(i), self.valley(sector.id)
            fill = blend(SOIL, LEAF, valley / 3) if open_ else blend(PANEL, ROCK, 0.5)
            here = i == self.index
            c.create_oval(x - s, y - s, x + s, y + s, fill=fill, outline=AMBER if here else blend(PANEL, TEXT, 0.4), width=px(3) if here else 1)
            if open_:                           # знак темы — первая её вещь
                draw_thing(c, ICONS[sector.id], x, y + s * .42 * (ICONS[sector.id] not in pv.SKY), s * .75)
            else:
                c.create_text(x, y, text="🔒", fill="#FFFFFF", font=theme.font(16, True))
            label = theme_name(sector.id) + (f" · {self.points(sector.id)}" if self.points(sector.id) else "")
            for d, star, ink in ((px(1), INK, INK), (0, AMBER if open_ else MUTED, "#FFFFFF" if open_ else MUTED)):     # тень, потом подпись
                c.create_text(x + d, y + s + px(11) + d, text="★" * valley + "☆" * (3 - valley), fill=star, font=theme.font(12, True))
                c.create_text(x + d, y + s + px(27) + d, text=label, fill=ink, font=theme.font(10, True))
            self.spots.append((x - s, y - s, x + s, y + s, lambda n=i: self.open_capsule(n)))
            if open_:                           # капля: тренажёр каналов этого сектора
                bx, by, q = x + s * .95, y - s * .8, s * .34
                c.create_oval(bx - q, by - q, bx + q, by + q, fill=blend(PANEL, CYAN, 0.25), outline=GREEN if stars else CYAN, width=2)
                c.create_polygon(bx, by - q * .65, bx + q * .45, by + q * .15, bx, by + q * .55, bx - q * .45, by + q * .15, fill=WATER, smooth=True)
                self.spots.append((bx - q, by - q, bx + q, by + q, lambda n=i: self.open_sector(n)))

    def _draw_sector(self, w: int, h: int) -> None:
        c, run = self.canvas, self.run
        line_h = px(42)
        cell = int(min((w - px(24)) / pm.SIZE, (h - line_h - px(62)) / pm.SIZE))
        ox, oy = (w - cell * pm.SIZE) // 2, px(10)
        later = run.forecast()
        for (x, y), g in run.ground.items():
            x1, y1 = ox + x * cell, oy + y * cell
            wet = (x, y) in run.moist
            fill = blend(SOIL, "#24180F", 0.45 if wet else 0.08 * ((x * 7 + y * 5) % 3))
            c.create_rectangle(x1, y1, x1 + cell, y1 + cell, fill=fill, outline=blend(SOIL, BG, 0.45))
            m = cell * 0.08
            if g == pm.ROCK:
                c.create_polygon(x1 + m, y1 + cell - m, x1 + cell * .22, y1 + cell * .3, x1 + cell * .55, y1 + m, x1 + cell * .85,
                                 y1 + cell * .35, x1 + cell - m, y1 + cell - m, fill=ROCK, outline=blend(ROCK, "#FFFFFF", 0.35))
            elif g in (pm.BED, pm.SPRING):
                water = (x, y) in run.water
                c.create_rectangle(x1 + 1, y1 + 1, x1 + cell, y1 + cell, fill=WATER if water else blend(SOIL, "#000000", 0.55), outline="")
                if water:
                    for k in (0.35, 0.65):
                        c.create_line(x1 + cell * .2, y1 + cell * k, x1 + cell * .4, y1 + cell * (k - .07), x1 + cell * .6, y1 + cell * k,
                                      x1 + cell * .8, y1 + cell * (k - .07), fill=blend(WATER, "#FFFFFF", 0.5), smooth=True, width=2)
                if g == pm.SPRING:
                    c.create_oval(x1 + cell * .25, y1 + cell * .25, x1 + cell * .75, y1 + cell * .75, fill="#DDF3FF", outline=WATER, width=2)
            elif (x, y) in run.green:
                c.create_rectangle(x1 + 1, y1 + 1, x1 + cell, y1 + cell, fill=LEAF, outline="")
                for k in range(3):
                    px_, py_ = x1 + cell * (0.25 + 0.25 * k), y1 + cell * (0.68 if k % 2 else 0.42)
                    c.create_line(px_, py_ + cell * .16, px_, py_, fill="#BFF0B0", width=2)
                    q = cell * .06
                    c.create_oval(px_ - q, py_ - q, px_ + q, py_ + q, fill=BLOOM if (x + y + k) % 3 == 0 else "#8FE07A", outline="")
            elif (x, y) in later:
                q = cell * .1
                c.create_oval(x1 + cell / 2 - q, y1 + cell / 2 - q, x1 + cell / 2 + q, y1 + cell / 2 + q, fill=LEAF, outline="")
            self.spots.append((x1, y1, x1 + cell, y1 + cell, lambda p=(x, y): self._click_cell(p)))
        self._draw_robot(ox + run.robot[0] * cell, oy + run.robot[1] * cell, cell)
        y = oy + cell * pm.SIZE + px(8)
        x1, x2 = ox, ox + cell * pm.SIZE
        c.create_rectangle(x1, y, x2, y + line_h - px(8), fill=BG, outline=CYAN if self.buf else LINE)
        fresh = next((a for a in ("dig", "plant", *words.ACTIONS) if not self.learned(a)), None)
        hint = _t("Набирайте команду словами: {0}").format(words.phrase(self.lang, fresh) if fresh else "…")
        c.create_text(x1 + px(10), y + (line_h - px(8)) / 2, anchor="w", text=f"› {self.buf}▏" if self.buf else f"› {hint}",
                      fill=TEXT if self.buf else MUTED, font=theme.font(13 if self.buf else 11, mono=bool(self.buf)))
        self._text(w / 2, y + line_h - px(2), self.msg, self.msg_color, 11, anchor="n", width=w - px(24))

    def _draw_robot(self, x: float, y: float, cell: int) -> None:
        c = self.canvas
        c.create_rectangle(x + 1, y + 1, x + cell - 1, y + cell - 1, outline=AMBER, width=px(2))
        img = self._sprite(int(cell * 1.02))
        if img is not None:
            c.create_image(x + cell / 2, y + cell * 0.96, image=img, anchor="s")
        else:
            m = cell * .22
            c.create_rectangle(x + m, y + m, x + cell - m, y + cell - m, fill=CYAN, outline=TEXT)

    def _sprite(self, height: int):
        """Модель из ангара, уменьшенная до клетки."""
        if height not in self._sprites:
            img = ps.robot_image(robot_id(), height)
            if img is not None:
                from PIL import ImageTk
                img = ImageTk.PhotoImage(img, master=self.canvas)
            self._sprites = {height: img}
        return self._sprites[height]

    def _draw_side(self, x: int, w: int, h: int) -> None:
        c, run = self.canvas, self.run
        c.create_line(x, px(10), x, h - px(10), fill=LINE)
        left, width = x + px(16), w - x - px(32)
        top = max(px(96), min(px(170), int(h * 0.27)))
        self._being_at = ((x + w) / 2, top * 0.5, top * 0.125)
        y = self._text((x + w) / 2, top, _t("СУЩНОСТЬ · знаний {0}").format(sum(self.skills.values())), CYAN, 11, True, "n", width) + px(4)
        if run is None:
            y = self._text(left, y + px(6), _t("Энергия: {0}").format("⚡" * self.state["energy"] or "0"), AMBER, 13, True, width=width)
            text = (_t("{0} XP учёбы — ещё одна вылазка").format(self.to_next) if self.to_next
                    else _t("На сегодня энергия набрана полностью. Завтра будет новая"))
            y = self._text(left, y + px(2), text, MUTED, 10, width=width) + px(10)
            sid = pm.SECTORS[self.index].id
            y = self._text(left, y, _t("СЛОВА СЕКТОРА · {0}").format(self.lang.upper()), CYAN, 11, True, width=width) + px(4)
            for thing in pv.THEMES[sid]:
                know = self.recalled(thing)     # знакомое слово вспоминают сами
                self._text(left, y, "✓" if know else "·", GREEN if know else MUTED, 11, True)
                self._text(left + px(20), y, "…" if know else pv.word(thing, self.lang), MUTED if know else TEXT, 11, True)
                y = self._text(left + width, y, meaning(thing, self.lang), GREEN if know else MUTED, 11, anchor="ne") + px(3)
            return
        else:
            n, goals = len(run.forecast()), run.sector.goals
            y = self._text(left, y + px(4), _t("Ходов: {0}").format(run.moves), AMBER if run.moves > 3 else RED, 16, True, width=width)
            y = self._text(left, y, _t("Зелени вырастет: {0}").format(n), GREEN, 12, True, width=width) + px(6)
            bar = px(10)
            c.create_rectangle(left, y, left + width, y + bar, fill=BG, outline=LINE)
            c.create_rectangle(left, y, left + width * min(1, n / goals[2]), y + bar, fill=LEAF, outline="")
            for k, g in enumerate(goals):
                gx = left + width * g / goals[2]
                c.create_line(gx, y - px(2), gx, y + bar + px(2), fill=AMBER)
                c.create_text(min(gx, left + width - px(16)), y + bar + px(10), text=f"★{g}", fill=AMBER if n >= g else MUTED, font=theme.font(9))
            y += bar + px(24)
        y = self._text(left, y, _t("КОМАНДЫ · {0}").format(self.lang.upper()), CYAN, 11, True, width=width) + px(4)
        for a in words.ACTIONS:
            know = self.learned(a)
            # усвоенную команду вспоминают сами: видно только значение
            text = MEANING[a] if know else words.phrase(self.lang, a)
            end = self._text(left + px(26), y, text, GREEN if know else TEXT, 11, True, width=width - px(86))
            self._text(left, y, LEFT_ARROWS[a], MUTED, 11)
            self._text(left + width, y, "✓" if know else f"{min(self._said(a), pm.LEARNED)}/{pm.LEARNED}", GREEN if know else MUTED, 10, anchor="ne")
            if run is not None:
                self.spots.append((left, y, left + width, end, lambda n=a: self.do(n)))
            y = end + px(3)

    def _draw_result(self, w: int, h: int) -> None:
        c, d = self.canvas, self.done
        bw, bh = min(w - px(30), px(420)), px(150)
        x1, y1 = (w - bw) / 2, h - bh - px(10)        # внизу, чтобы было видно, что выросло
        c.create_rectangle(x1, y1, x1 + bw, y1 + bh, fill=PANEL, outline=AMBER, width=2)
        y = self._text(w / 2, y1 + px(12), "★" * d["stars"] + "☆" * (3 - d["stars"]), AMBER, 26, True, "n")
        head = (_t("Сектор ожил") if d["stars"] == 3 else _t("Сектор зеленеет") if d["stars"] else _t("Зелени пока мало"))
        y = self._text(w / 2, y, head, TEXT, 15, True, "n")
        y = self._text(w / 2, y + px(2), _t("Клеток зелени: {0} из {1}").format(d["green"], self.run.sector.goals[2]), GREEN, 12, anchor="n")
        again = _t("Пробел — ещё раз, бесплатно") if not d["stars"] else _t("Пробел — ещё раз")
        self._text(w / 2, y + px(8), f"{again} · {_t('Enter — на карту')}", MUTED, 11, anchor="n", width=bw - px(20))
        self.spots.append((0, 0, w, h, self._next))
