"""«Оживи планету»: правила вылазки, сектора региона A1 и энергия за учёбу. Без Tk.

Вылазка пошаговая. Терраформер стоит на клетке и за один ход едет, копает или сажает.
Вода течёт от источника по вырытым клеткам; земля рядом с водой (и по углам) влажная. Росток на
влажной земле разрастается по соседним влажным клеткам. Сколько зелени будет в конце, столько и звёзд.

Уровень и энергию даёт только учёба: в самой игре их заработать нельзя.
"""
from __future__ import annotations

from dataclasses import dataclass
from datetime import date, timedelta
from pathlib import Path
import time

SIZE = 8
SOIL, ROCK, SPRING, BED = ".", "#", "S", "~"     # BED — старое русло: копать не нужно
DIRS = {"left": (-1, 0), "right": (1, 0), "up": (0, -1), "down": (0, 1)}
Cell = tuple[int, int]


@dataclass(frozen=True)
class Sector:
    id: str
    rows: tuple[str, ...]          # R — где стоит терраформер
    moves: int
    goals: tuple[int, int, int]    # сколько клеток зелени нужно на 1, 2 и 3 звезды


#: Пороги подобраны перебором (tests/test_planet.py повторяет найденное решение на три звезды).
SECTORS: tuple[Sector, ...] = (
    Sector("a1-1", ("........", "........", "........", "...S....", "....R...", "........", "........", "........"),
           12, (9, 14, 18)),
    Sector("a1-2", ("........", ".S......", "..R.....", "....##..", "....##..", "........", "........", "........"),
           15, (10, 15, 20)),
    Sector("a1-3", ("#......#", "..R.....", ".S......", "...##...", "...##...", "......S.", "........", "#......#"),
           19, (14, 21, 27)),
    Sector("a1-4", ("........", "S.~~~...", "R...~...", "....~...", "##..~...", "......~~", "##....~.", "......~."),
           16, (12, 19, 24)),
    Sector("a1-5", ("##..S.##", "#......#", "...R....", "..####..", "..####..", "........", "#......#", "##....##"),
           22, (8, 12, 15)),
    Sector("a1-6", ("S..#....", "...#.~~.", ".R.#..~.", "...#..~.", "......~.", "####....", "...~~...", ".......S"),
           26, (14, 22, 29)),
)
BY_ID = {s.id: s for s in SECTORS}


def near(c: Cell, corners: bool = False) -> list[Cell]:
    x, y = c
    return [(x + dx, y + dy) for dy in (-1, 0, 1) for dx in (-1, 0, 1)
            if (dx or dy) and (corners or not (dx and dy)) and 0 <= x + dx < SIZE and 0 <= y + dy < SIZE]


class Expedition:
    """Одна вылазка в сектор."""

    def __init__(self, sector: Sector, bonus: int = 0) -> None:
        self.sector = sector
        self.ground = {(x, y): (SOIL if ch == "R" else ch) for y, row in enumerate(sector.rows) for x, ch in enumerate(row)}
        self.robot: Cell = next((x, y) for y, row in enumerate(sector.rows) for x, ch in enumerate(row) if ch == "R")
        self.facing = "right"
        self.moves = sector.moves + bonus
        self.green: set[Cell] = set()
        self.spoken = 0                 # верных команд словами за вылазку
        self.over = False               # ходы кончились или цель взята: зелень дорастает
        self._flow()

    # -- вода и зелень -------------------------------------------------------
    def _flow(self) -> None:
        self.water = {c for c, g in self.ground.items() if g == SPRING}
        todo = list(self.water)
        while todo:
            for n in near(todo.pop()):
                if n not in self.water and self.ground[n] == BED:
                    self.water.add(n)
                    todo.append(n)
        self.moist = {n for c in self.water for n in near(c, corners=True) if self.ground[n] == SOIL}

    def grow(self) -> bool:
        """Зелень занимает соседние влажные клетки. False — расти больше некуда."""
        new = {n for c in self.green for n in near(c) if n in self.moist} - self.green
        self.green |= new
        return bool(new)

    def forecast(self) -> set[Cell]:
        """Какой станет зелень, если больше ничего не делать."""
        out, todo = set(self.green), list(self.green)
        while todo:
            for n in near(todo.pop()):
                if n in self.moist and n not in out:
                    out.add(n)
                    todo.append(n)
        return out

    def stars(self) -> int:
        n = len(self.forecast())
        return sum(n >= g for g in self.sector.goals)

    # -- ходы ----------------------------------------------------------------
    def act(self, name: str) -> str:
        """«ok» — ход сделан; иначе причина (ход не тратится): over, edge, rock, spring, dug, dry, green."""
        if self.over:
            return "over"
        if name in DIRS:
            self.facing = name
            to = (self.robot[0] + DIRS[name][0], self.robot[1] + DIRS[name][1])
            why = {None: "edge", ROCK: "rock", SPRING: "spring"}.get(self.ground.get(to))
            if why:
                return why
            self.robot = to
        elif name == "dig":
            if self.ground[self.robot] != SOIL:
                return "dug"
            self.ground[self.robot] = BED
            self.green.discard(self.robot)
            self._flow()
        elif name == "plant":
            if self.ground[self.robot] != SOIL:
                return "dug"
            if self.robot not in self.moist:
                return "dry"
            if self.robot in self.green:
                return "green"
            self.green.add(self.robot)
        else:
            raise ValueError(name)
        self.moves -= 1
        self.grow()
        self.over = self.moves <= 0 or self.stars() == 3
        return "ok"

    def said(self) -> bool:
        """Команда словами выполнена. Каждая пятая даёт лишний ход; True — дала сейчас."""
        self.spoken += 1
        if self.spoken % 5 or self.over:
            return False
        self.moves += 1
        return True


# --------------------------------------------------------------------- энергия и успехи
XP_PER_RUN = 50
RUNS_PER_DAY = 3
ENERGY_CAP = 5
WELCOME = 2                 # чтобы попробовать игру до первого занятия
LEARNED = 5                 # столько верных команд — и сущность усвоила слово
LANGS = ("en", "de", "fr", "es", "it")


def _num(x) -> int:
    try:
        return int(x or 0)
    except (TypeError, ValueError):
        return 0


def _read(folder: Path, name: str) -> dict:
    from stamina import pilots
    return pilots.read_json(Path(folder) / name) or {}


def _lang_file(lang: str) -> str:
    return "english.json" if lang == "en" else f"lang_{lang}.json"


def xp_by_day(folder: Path) -> dict[str, int]:
    """Баллы за учёбу по дням: языки, скорочтение, печать. Сама игра баллов не даёт."""
    out: dict[str, int] = {}
    for name in (*map(_lang_file, LANGS), "speedread.json"):
        xp = _read(folder, name).get("xp")
        days = xp.get("by_day") if isinstance(xp, dict) else None
        for day, n in (days.items() if isinstance(days, dict) else ()):
            out[day] = out.get(day, 0) + _num(n)
    for run in _read(folder, "stats.json").get("runs") or ():
        if isinstance(run, dict) and run.get("ts") and run.get("xp"):
            day = time.strftime("%Y-%m-%d", time.localtime(float(run["ts"])))
            out[day] = out.get(day, 0) + _num(run["xp"])
    return out


def settle(state: dict, by_day: dict[str, int], today: date | None = None) -> int:
    """Начислить энергию за дни с прошлого раза. Неистраченное копится, за перерыв ничего не отнимается."""
    today = today or date.today()
    if "energy" not in state:
        state["energy"], state["day"], state["counted"] = WELCOME, today.isoformat(), 0
    try:
        last = date.fromisoformat(str(state.get("day")))
    except ValueError:
        last = today
    if last > today:                    # часы перевели назад
        last = today
    for back in range(min((today - last).days, 14), -1, -1):
        day = (today - timedelta(days=back)).isoformat()
        earned = min(RUNS_PER_DAY, by_day.get(day, 0) // XP_PER_RUN)
        before = _num(state.get("counted")) if day == state.get("day") else 0
        if earned > before:
            state["energy"] = max(state["energy"], min(ENERGY_CAP, state["energy"] + earned - before))
        state["day"], state["counted"] = day, max(earned, before)
    return state["energy"]


def xp_to_next(by_day: dict[str, int], today: date | None = None) -> int:
    """Сколько баллов до следующей единицы энергии; 0 — на сегодня всё."""
    have = by_day.get((today or date.today()).isoformat(), 0)
    return 0 if have >= XP_PER_RUN * RUNS_PER_DAY else XP_PER_RUN - have % XP_PER_RUN


def bonus_moves(folder: Path) -> int:
    """Лишние ходы за печать: по одному за скорость 200 и 300 знаков и за точность 98 %."""
    got = _read(folder, "achievements.json").get("got")
    return sum(k in got for k in ("cpm_200", "cpm_300", "acc_98")) if isinstance(got, dict) else 0


def known_words(folder: Path, lang: str) -> set[str]:
    """Слова, которые пилот уже знает: «dig», «links» (номер «links-adv» — слово и часть речи)."""
    words = _read(folder, _lang_file(lang)).get("words")
    known = {k for k, w in words.items() if isinstance(w, dict) and w.get("known")} if isinstance(words, dict) else set()
    return known if lang == "en" else {k.rsplit("-", 1)[0] for k in known}


def language_xp(folder: Path, lang: str) -> int:
    xp = _read(folder, _lang_file(lang)).get("xp")
    return _num(xp.get("total")) if isinstance(xp, dict) else 0


def main_lang(folder: Path) -> str:
    """Язык, которым пилот занимается больше всего."""
    return max(LANGS, key=lambda lang: language_xp(folder, lang))
