"""Навигация по зонам (порт web shell/zones.ts + routes.ts).

Зоны в шапке: МОСТИК, ИНОСТРАННЫЕ ЯЗЫКИ, СКОРОЧТЕНИЕ, ОТДЫХ, РАДИОРУБКА, ЭФИР, ДОКУМЕНТЫ, ОРИОН,
ЛАБОРАТОРИЯ, НАСТРОЙКИ.
Миссии, Свой текст, Бортжурнал и Настройки мостика — подменю Мостика.
Под шапкой — строка пути «МОСТИК › БОРТЖУРНАЛ» с кликабельными частями.
Модуль без Tk — его проверяют тесты.
"""

from __future__ import annotations

from stamina.i18n import t

# «Английский» не в шапке: вход через «Иностранные языки», экран english — lazy.
ZONE_ORDER = ("bridge", "languages", "speedread", "lounge", "radio", "comm", "docs", "orion", "lab",
              "terraformer", "settings")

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
    "lab": t("ЛАБОРАТОРИЯ"),
    "terraformer": t("ТЕРРАФОРМЕР"),
    "settings": t("НАСТРОЙКИ"),
}

# экраны вне зон: показываем отдельной строкой пути
EXTRA_TITLES = {"help": t("СПРАВКА"), "honor": t("ДОСКА ПОЧЁТА"),
                "achievements": t("ДОСТИЖЕНИЯ"), "homework": t("ЗАДАНИЯ")}

# Пункты внутри разделов: (внутренний ключ, подпись). Список лежит здесь, чтобы лента «Опытного
# пилота» знала их число до сборки отсека. Совпадение с самими отсеками проверяет
# tests/test_zone_leaves.py. Раздел без списка — один пункт, он сам.
INNER_LEAVES = {
    "languages": (("en", t("Английский").upper()), ("de", t("Немецкий").upper()), ("es", t("Испанский").upper()),
                  ("it", t("Итальянский").upper()), ("fr", t("Французский").upper())),
    "speedread": (("overview", t("ОБЗОР")), ("reader", t("ГИПЕРДРАЙВ")), ("book", t("КНИГА")),
                  ("exercises", t("ТРЕНАЖЁРЫ")), ("library", t("БИБЛИОТЕКА")), ("books", t("ВСЕ КНИГИ")),
                  ("journal", t("ЖУРНАЛ")), ("settings", t("НАСТРОЙКИ"))),
    "lounge": (("tetris", t("ТЕТРИС")), ("snake", t("ЗМЕЙКА")), ("breakout", t("АРКАНОИД")),
               ("trainer", t("ТРЕНАЖЁР")), ("vim_trainer", t("VIM ТРЕНАЖЁР")),
               ("docker_trainer", t("DOCKER ТРЕНАЖЁР")), ("linux_trainer", t("LINUX ТРЕНАЖЁР")),
               ("powershell_trainer", t("POWERSHELL ТРЕНАЖЁР")), ("course_sql", "SQL"), ("course_mongo", "MONGODB"),
               ("course_python", "PYTHON"), ("course_golang", "GOLANG"), ("course_datascience", "DATA SCIENCE"),
               ("course_ml", "MACHINE LEARNING"), ("course_neural", t("НЕЙРОННЫЕ СЕТИ")), ("course_pytorch", "PYTORCH"),
               ("course_algorithms", t("АЛГОРИТМЫ")), ("course_patterns", t("ПАТТЕРНЫ И SOLID")),
               ("course_architecture", t("АРХИТЕКТУРА ПО")), ("course_html", "HTML"), ("course_css", "CSS"),
               ("course_javascript", "JAVASCRIPT")),
    "radio": (("air", t("ЭФИР")), ("receiver", t("ПРИЁМНИК"))),
    "comm": (("general", t("Общий чат")), ("rooms", t("Комнаты")), ("dm", t("Личные")), ("local", t("Этот компьютер"))),
    "orion": (("chat", t("ЧАТ")), ("agents", t("АГЕНТЫ")), ("archive", t("АРХИВ"))),
    "settings": (("systems", t("СИСТЕМЫ")), ("more", t("ЕЩЁ")), ("skins", t("СКИНЫ")), ("crew", t("ЭКИПАЖ")),
                 ("slides", t("СЛАЙДЫ"))),
}


def leaves(zone: str) -> list[tuple[str, str]]:
    """Пункты раздела для лент: [(id, подпись)]. У Мостика id — экран, у прочих «раздел:ключ»."""
    if zone == "bridge":
        return [(key, t(title)) for key, title in BRIDGE_LEAVES]
    inner = INNER_LEAVES.get(zone)
    if inner:
        return [(f"{zone}:{key}", t(title)) for key, title in inner]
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
        key = getattr(scr, "game_id", None)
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
FIXED_HOTKEYS = {"lab": "0", "terraformer": None, "languages": None, "settings": "9"}


def zone_hotkeys(names: list[str]) -> list[tuple[str, str]]:
    """[(клавиша, зона), …] для Ctrl+цифра: 1…9, затем 10, 11, 12…

    Закреплённые клавиши (lab=0, settings=9) выигрывают всегда. Зона с None
    в FIXED_HOTKEYS (терраформер) раньше не получала клавишу вовсе — теперь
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
