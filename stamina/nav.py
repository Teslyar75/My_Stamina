"""Навигация по зонам (порт web shell/zones.ts + routes.ts).

Зоны в шапке: МОСТИК, ИНОСТРАННЫЕ ЯЗЫКИ, СКОРОЧТЕНИЕ, ОТДЫХ, РАДИОРУБКА, ЭФИР, ДОКУМЕНТЫ, ОРИОН,
МАГАЗИН, НАСТРОЙКИ. Ангар и Лаборатория — вкладки игры «Оживи планету» (GAME_TABS).
Миссии, Свой текст, Бортжурнал и Настройки мостика — подменю Мостика.
Под шапкой — строка пути «МОСТИК › БОРТЖУРНАЛ» с кликабельными частями.
Модуль без Tk — его проверяют тесты.
"""

from __future__ import annotations

from stamina.i18n import t
from stamina.shop import catalog

# «Английский» не в шапке: вход через «Иностранные языки», экран english — lazy.
ZONE_ORDER = ("bridge", "languages", "speedread", "lounge", "radio", "comm", "docs", "orion", "shop", "settings")

# прежние отсеки → вкладка игры «Оживи планету»: старые переходы ведут туда
GAME_TABS = {"lab": "lab", "terraformer": "hangar"}
PLANET_TABS = (("planet", t("ПЛАНЕТА")), ("ship", t("КОРАБЛЬ")), ("hangar", t("АНГАР")), ("lab", t("ЛАБОРАТОРИЯ")))

# подменю Мостика: (экран, подпись)
BRIDGE_LEAVES = (
    ("bridge", t("ПОЛЁТ")),
    ("missions", t("МИССИИ")),
    ("cargo", t("СВОЙ ТЕКСТ")),
    ("log", t("БОРТЖУРНАЛ")),
    ("bridge_settings", t("НАСТРОЙКИ МОСТИКА")),
)

ZONE_TITLES = {
    "bridge": t("МОСТИК"),
    "english": t("АНГЛИЙСКИЙ"),
    "languages": t("ИНОСТРАННЫЕ ЯЗЫКИ"),
    "speedread": t("СКОРОЧТЕНИЕ"),
    "lounge": t("ОТДЫХ"),
    "radio": t("РАДИОРУБКА"),
    "comm": t("ЭФИР"),
    "docs": t("ДОКУМЕНТЫ"),
    "orion": t("ОРИОН"),
    "shop": t("МАГАЗИН"),
    "settings": t("НАСТРОЙКИ"),
}

# экраны вне зон: показываем отдельной строкой пути
EXTRA_TITLES = {"help": t("СПРАВКА"), "honor": t("ДОСКА ПОЧЁТА"),
                "achievements": t("ДОСТИЖЕНИЯ"), "homework": t("ЗАДАНИЯ")}

# «Отдых»: части и что в них лежит. Порядок карточек и списков «Опытного пилота» — отсюда.
LOUNGE_TITLES = {
    "tetris": t("ТЕТРИС"), "snake": t("ЗМЕЙКА"), "breakout": t("АРКАНОИД"), "trainer": t("ТЕРРАФОРМЕР"),
    "planet": t("ОЖИВИ ПЛАНЕТУ"),
    "vim_trainer": t("VIM ТРЕНАЖЁР"), "docker_trainer": t("DOCKER ТРЕНАЖЁР"), "linux_trainer": t("LINUX ТРЕНАЖЁР"),
    "powershell_trainer": t("POWERSHELL ТРЕНАЖЁР"), "course_sql": "SQL", "course_mongo": "MONGODB",
    "course_python": "PYTHON", "course_golang": "GOLANG", "course_html": "HTML", "course_css": "CSS",
    "course_javascript": "JAVASCRIPT", "course_datascience": "DATA SCIENCE", "course_ml": "MACHINE LEARNING",
    "course_neural": t("НЕЙРОННЫЕ СЕТИ"), "course_pytorch": "PYTORCH", "course_algorithms": t("АЛГОРИТМЫ"),
    "course_patterns": t("ПАТТЕРНЫ И SOLID"), "course_architecture": t("АРХИТЕКТУРА ПО"),
    "course_networks": t("СЕТИ"), "project_player": t("СВОЙ ПРОИГРЫВАТЕЛЬ"),
}
COURSE_GROUPS = (
    (t("ЯЗЫКИ И БАЗЫ ДАННЫХ"), ("course_python", "course_golang", "course_sql", "course_mongo")),
    (t("ВЕБ"), ("course_html", "course_css", "course_javascript")),
    (t("ДАННЫЕ И ИИ"), ("course_datascience", "course_ml", "course_neural", "course_pytorch")),
    (t("ИНЖЕНЕРИЯ"), ("course_networks", "course_algorithms", "course_patterns", "course_architecture")),
)
LOUNGE_PARTS = (
    ("games", t("ИГРЫ"), ("trainer", "tetris", "snake", "breakout")),
    ("trainers", t("ТРЕНАЖЁРЫ"), ("vim_trainer", "docker_trainer", "linux_trainer", "powershell_trainer")),
    ("courses", t("КУРСЫ"), tuple(i for _title, ids in COURSE_GROUPS for i in ids)),
    ("workshop", t("МАСТЕРСКАЯ"), ("project_player",)),
    ("exams", t("КОМИКСЫ/ЭКЗАМЕНЫ"), ("planet",)),          # позже — комиксы A2…C2
)
LOUNGE_PART_IDS = tuple(p[0] for p in LOUNGE_PARTS)
#: Игры одного скина: терраформирование — межпланетная история, в других мирах ей не место (решение Сергея).
SKIN_ONLY = {"planet": "spaceship"}
#: Убраны на время (решение Сергея, 01.01.2027): код и рекорды целы, вернуть — убрать из списка.
HIDDEN = ("trainer",)


def fits_skin(game_id: str) -> bool:
    """Видна ли игра: не убрана и есть в нынешнем скине."""
    from stamina import theme
    if game_id in HIDDEN:
        return False
    return SKIN_ONLY.get(game_id, theme.theme_id()) == theme.theme_id()


def fits_part(key: str) -> bool:
    """Есть ли на полке «Отдыха» хоть что-то для нынешнего скина."""
    return any(fits_skin(i) for part, _title, ids in LOUNGE_PARTS if part == key for i in ids)


def lounge_part(game_id: str) -> str:
    """В какой части «Отдыха» лежит игра, тренажёр, курс или проект."""
    return next((key for key, _title, ids in LOUNGE_PARTS if game_id in ids), LOUNGE_PART_IDS[0])


# Пункты внутри разделов: (внутренний ключ, подпись). Список лежит здесь, чтобы лента «Опытного
# пилота» знала их число до сборки отсека. Совпадение с самими отсеками проверяет
# tests/test_zone_leaves.py. Раздел без списка — один пункт, он сам.
INNER_LEAVES = {
    "languages": (("en", t("Английский").upper()), ("de", t("Немецкий").upper()), ("es", t("Испанский").upper()),
                  ("it", t("Итальянский").upper()), ("fr", t("Французский").upper())),
    "speedread": (("overview", t("ОБЗОР")), ("reader", t("ГИПЕРДРАЙВ")), ("book", t("КНИГА")),
                  ("exercises", t("ТРЕНАЖЁРЫ")), ("library", t("БИБЛИОТЕКА")), ("books", t("ВСЕ КНИГИ")),
                  ("journal", t("ЖУРНАЛ")), ("settings", t("НАСТРОЙКИ"))),
    "lounge": tuple((key, title) for key, title, _ids in LOUNGE_PARTS),
    "radio": (("air", t("ЭФИР")), ("receiver", t("ПРИЁМНИК"))),
    "comm": (("general", t("Общий чат")), ("rooms", t("Комнаты")), ("dm", t("Личные")), ("local", t("Этот компьютер"))),
    "orion": (("chat", t("ЧАТ")), ("agents", t("АГЕНТЫ")), ("archive", t("АРХИВ"))),
    "shop": (("all", t("ВИТРИНА")), *((a["id"], catalog.text(a["title"])) for a in catalog.APPS)),
    "settings": (("systems", t("СИСТЕМЫ")), ("more", t("ЕЩЁ")), ("skins", t("СКИНЫ")), ("crew", t("ЭКИПАЖ")),
                 ("slides", t("СЛАЙДЫ"))),
}


def leaves(zone: str) -> list[tuple[str, str]]:
    """Пункты раздела для лент: [(id, подпись)]. У Мостика id — экран, у прочих «раздел:ключ»."""
    if zone == "bridge":
        return [(key, t(title)) for key, title in BRIDGE_LEAVES]
    inner = INNER_LEAVES.get(zone)
    if inner:
        return [(f"{zone}:{key}", t(title)) for key, title in inner if zone != "lounge" or fits_part(key)]
    return [(zone, t(ZONE_TITLES.get(zone, zone.upper())))]


def current_leaf(screen: str | None, scr) -> str:
    """Какой пункт раздела открыт сейчас (id из leaves)."""
    zone = zone_of(screen) or "bridge"
    if zone == "bridge":
        return screen or "bridge"
    if screen == "english":
        return "languages:en"
    if zone == "languages":
        key = getattr(scr, "current_lang", None)
    elif zone == "lounge":
        game = getattr(scr, "game_id", None)
        key = lounge_part(game) if game else getattr(scr, "part", None)
    else:
        key = getattr(scr, "current_tab", None) or getattr(scr, "current", None)
    return f"{zone}:{key}" if zone in INNER_LEAVES and key else zone


_BRIDGE_SCREENS = {k for k, _ in BRIDGE_LEAVES}


def zone_of(screen: str | None) -> str | None:
    """Зона, которой принадлежит экран (None — экран вне зон: справка, доска почёта)."""
    if screen in _BRIDGE_SCREENS:
        return "bridge"
    if screen == "english":
        return "languages"
    if screen in ZONE_TITLES:
        return screen
    return None


def zones(available: set[str] | None = None) -> list[str]:
    """Зоны по порядку; available — какие разделы реально загрузились."""
    return [z for z in ZONE_ORDER if available is None or z in available or z in ("bridge", "settings")]


def path(screen: str | None) -> list[tuple[str, str]]:
    """Путь для строки под шапкой: [(подпись, экран-цель), …]."""
    if screen is None:
        return []
    zone = zone_of(screen)
    if zone is None:
        return [(t(EXTRA_TITLES.get(screen, screen.upper())), screen)]
    if screen == "english":
        return [(t(ZONE_TITLES["languages"]), "languages"), (t(ZONE_TITLES["english"]), "english")]
    segs = [(t(ZONE_TITLES[zone]), zone)]
    if zone == "bridge" and screen != "bridge":
        title = dict(BRIDGE_LEAVES)[screen]
        segs.append((t(title), screen))
    return segs


# Зоны с постоянной клавишей вне счёта Ctrl+1…9: остальные нумеруются по порядку,
# поэтому новая зона не сдвигает привычные Ctrl+N (НАСТРОЙКИ остаются Ctrl+9).
FIXED_HOTKEYS = {"shop": None, "languages": None, "settings": "9"}


def zone_hotkeys(names: list[str]) -> list[tuple[str, str]]:
    """[(клавиша, зона), …] для Ctrl+цифра: 1…9, затем 10, 11, 12…

    Закреплённая клавиша (settings=9) выигрывает всегда. Зона с None
    в FIXED_HOTKEYS раньше не получала клавишу вовсе — теперь
    получает номер по позиции, чтобы не было дыры: дыра сдвигала нумерацию,
    и Ctrl+2 вёл через соседнюю чёрточку.

    Номера — позиция в шапке. Больше девяти зон не обрезаются: десятая
    получает «10» и набирается как Ctrl+1, затем Ctrl+0 (`hotkey_codes`).
    """
    order = {name: i for i, name in enumerate(names)}
    fixed_keys = {key for key in FIXED_HOTKEYS.values() if key}
    assigned: dict[str, str] = {}
    taken: set[str] = set()
    for name in names:
        key = FIXED_HOTKEYS.get(name, ...)
        if key is not ... and key:
            assigned[name] = key
            taken.add(key)

    position = 0
    for name in names:
        if name in assigned:
            continue
        position += 1
        while str(position) in taken or str(position) in fixed_keys:
            position += 1
        assigned[name] = str(position)
        taken.add(str(position))

    rows = [(key, name) for name, key in assigned.items()]
    rows.sort(key=lambda pair: order.get(pair[1], 10 ** 6))
    return rows


def hotkey_codes(key: str) -> list[str]:
    """Раскладка номера на нажатия: «1» → [1], «10» → [1, 0], «12» → [1, 2].

    Tk не биндит Ctrl+10 как одну клавишу, поэтому двухзначные зоны
    набираются последовательно: держим Ctrl и жмём цифры по одной.
    """
    return list(str(key))


def digit_for(zone: str, names: list[str] | None = None) -> str | None:
    """Номер зоны для подсказок: «2», «10» и т.д."""
    rows = dict((name, key) for key, name in zone_hotkeys(list(names or ZONE_ORDER)))
    return rows.get(zone)


# --- глубже пунктов раздела: списки «Опытного пилота» -------------------------------------
# id вложенного пункта — путь через «/» от пункта раздела: «languages:de/words/sets/cefr»,
# «lounge:vim_trainer/m0/4», «missions/en/en_01». Списки берутся у самих отсеков, поэтому новый
# урок или тренажёр появляется здесь сам. Импорты внутри: без нужды отсеки не грузим.

CEFR = ("A1", "A2", "B1", "B2", "C1", "C2")
LOG_PAGES = (("achievements", "ДОСТИЖЕНИЯ"), ("honor", "ДОСКА ПОЧЁТА"), ("homework", "ЗАДАНИЯ"))
TERMINALS = {"docker_trainer": "docker", "linux_trainer": "linux", "powershell_trainer": "powershell"}


def has_sub(iid: str) -> bool:
    """Есть ли у пункта вложенный список. Дёшево: содержимое курсов не читается."""
    head, *tail = iid.split("/")
    zone, _sep, key = head.partition(":")
    if zone in ("missions", "log"):
        return not tail or (zone == "missions" and len(tail) == 1)
    if zone == "speedread":
        return key == "exercises" and len(tail) < 2
    if zone == "languages" and key:
        return bool(_language_rows(key, tail))
    if zone == "lounge":
        if key == "planet":
            return not tail and fits_skin(key)
        if key in LOUNGE_PART_IDS:
            return not tail and fits_part(key)
        if key in TERMINALS:
            return not tail
        if key == "vim_trainer" or key.startswith(("course_", "project_")):
            return not tail or (len(tail) == 1 and tail[0].startswith("m"))
    return False


def sub(iid: str) -> list[tuple[str, str]]:
    """Вложенный список пункта: [(id, подпись)]; пусто — пункт открывается сразу."""
    if not has_sub(iid):
        return []
    head, *tail = iid.split("/")
    zone, _sep, key = head.partition(":")
    if zone == "lounge" and key in LOUNGE_PART_IDS:
        # Часть — только полка: у того, что на ней лежит, свой путь «lounge:vim_trainer».
        return [(f"lounge:{i}", t(LOUNGE_TITLES[i])) for i in dict((p[0], p[2]) for p in LOUNGE_PARTS)[key] if fits_skin(i)]
    if zone == "missions":
        rows = _mission_rows(tail)
    elif zone == "log":
        rows = [(k, t(title)) for k, title in LOG_PAGES]
    elif zone == "speedread":
        from stamina.speedread import drill_core
        rows = ([(d[0], t(d[4])) for d in drill_core.DRILLS if d[1] == tail[0]] if tail
                else [(g[0], t(g[1])) for g in drill_core.GROUPS])
    elif zone == "languages":
        rows = _language_rows(key, tail)
    else:
        rows = _lounge_rows(key, tail)
    return [(f"{iid}/{k}", label) for k, label in rows]


def _mission_rows(tail: list[str]) -> list[tuple[str, str]]:
    if not tail:
        return [("en", "ENGLISH  QWERTY"), ("ru", t("РУССКИЙ  ЙЦУКЕН"))]
    from stamina import missions
    return [(m["id"], f"{m['num']}. {t(m['title'])}") for m in missions.missions_for(tail[0])]


def language_page(code: str, tail: list[str]) -> tuple[str, list[str]]:
    """Страница отсека языка и что открыть внутри неё: (страница, остаток пути)."""
    if tail[0] == "settings":
        return "settings", tail[1:]
    pages = _language_groups(code)[tail[0]][1]
    if len(pages) == 1:
        return pages[0], tail[1:]
    return (tail[1], tail[2:]) if len(tail) > 1 else (pages[0], [])


def _language_groups(code: str) -> dict[str, tuple[str, list[str]]]:
    from stamina.english.screen import GROUPS, subpages_for
    have = {k for k, _ in subpages_for(code)}
    return {g: (title, [p for p in pages if p in have]) for g, title, pages in GROUPS}


def _language_rows(code: str, tail: list[str]) -> list[tuple[str, str]]:
    groups = _language_groups(code)
    if not tail:
        return [(g, title) for g, (title, _pages) in groups.items()] + [("settings", t("НАСТРОЙКИ"))]
    if tail[0] == "settings":
        return []
    if len(tail) == 1 and len(groups[tail[0]][1]) > 1:
        from stamina.english.screen import subpages_for
        titles = dict(subpages_for(code))
        return [(p, titles[p]) for p in groups[tail[0]][1]]
    page, rest = language_page(code, tail)
    if rest:
        return []
    if page in ("path", "grammar"):
        # английская грамматика — учебник A1–B2, у остальных языков курс A1–C2
        return [(lv, lv) for lv in (CEFR[:4] if page == "grammar" and code == "en" else CEFR)]
    if page == "sets":
        from stamina.english import langpack
        from stamina.english.pages_setshub import TABS
        have = langpack.get(code).hub_tabs
        return [(k, title) for k, title in TABS if k in have]
    if page == "drills":
        from stamina.languages import drills
        from stamina.languages.drills_page import TITLE
        return [(name, TITLE[name].upper()) for name in drills.names(code, 0)]
    return []


def _lounge_rows(key: str, tail: list[str]) -> list[tuple[str, str]]:
    if key == "planet":
        return [(name, t(title)) for name, title in PLANET_TABS]
    if key in TERMINALS:
        from stamina.lounge.terminal_missions import MISSIONS_BY_KIND
        return [(str(i), m["title"]) for i, m in enumerate(MISSIONS_BY_KIND[TERMINALS[key]])]
    mods = _lounge_modules(key)
    if not tail:
        return [(f"m{i}", title) for i, (title, _rows) in enumerate(mods)]
    n = int(tail[0][1:])
    return mods[n][1] if n < len(mods) else []


def _lounge_modules(key: str) -> list[tuple[str, list[tuple[str, str]]]]:
    """Модули курса с уроками: [(модуль, [(номер урока, подпись)])]."""
    mods: list[tuple[str, list[tuple[str, str]]]] = []
    if key == "vim_trainer":
        from stamina.lounge.vim_course import module_of
        from stamina.lounge.vim_trainer import LESSONS
        pairs = [((module_of(i + 1) or {}).get("title") or t("ЭКЗАМЕН"), les["title"]) for i, les in enumerate(LESSONS)]
    else:
        from stamina.lounge.courses import loader
        pairs = [(les["module"], f"{i + 1}. {les['title']}")
                 for i, les in enumerate(loader.lessons(key.removeprefix("course_").removeprefix("project_")))]
    for i, (module, title) in enumerate(pairs):
        if not mods or mods[-1][0] != module:
            mods.append((module, []))
        mods[-1][1].append((str(i), title))
    return mods
