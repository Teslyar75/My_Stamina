"""Настройки тренировки в портале Ctrl+M: что можно включить и готовые программы.

Отобрано из настроек сайтов-тренажёров только то, что учит печатать вслепую: точность,
набор без взгляда на клавиатуру, темп и отклик. Значения лежат в settings["zen_opts"];
поведение — stamina/zen_engine.py, экран — stamina/zen_settings.py. Веб берёт этот же
список из frontend/src/zen/zenOptions.json; после правки здесь его обновляет команда
«python -m stamina.zen_options ПУТЬ/zenOptions.json». Чистые данные, без Tk.
"""
from __future__ import annotations

OFF_ON = ((False, "выкл"), (True, "вкл"))

# (раздел, ((ключ, название, пояснение, ((значение, подпись), …)), …))
GROUPS = (
    ("Точность", (
        ("stop", "Стоп на ошибке",
         "«Буква» — неверная буква не ставится, пока не нажмёте верную. "
         "«Слово» — к следующему слову только после исправления.",
         (("off", "выкл"), ("letter", "буква"), ("word", "слово"))),
        ("confidence", "Без возврата",
         "«К словам» — нельзя вернуться в прошлые слова. «Полный» — Backspace выключен совсем: "
         "приучает не печатать наугад.",
         (("off", "выкл"), ("on", "к словам"), ("max", "полный"))),
        ("difficulty", "Строгость",
         "«Слово» — тест прерывается на первом слове с ошибкой. «Буква» — на первой неверной клавише.",
         (("normal", "выкл"), ("expert", "слово"), ("master", "буква"))),
        ("min_acc", "Точность не ниже",
         "Опустилась ниже порога — тест прерывается. Проверяется с четвёртого слова.",
         ((0, "выкл"), (90, "90%"), (95, "95%"), (98, "98%"))),
    )),
    ("Вслепую", (
        ("keymap", "Клавиатура под текстом",
         "«Подсказка» показывает следующую клавишу и зону пальца. «Отклик» загорается только при ошибке: "
         "место нужной клавиши.",
         (("off", "выкл"), ("next", "подсказка"), ("react", "отклик"))),
        ("blind", "Скрыть ошибки",
         "Ошибки не краснеют до конца теста: учит чувствовать промах пальцами, а не глазами.", OFF_ON),
        ("typos", "Что показать на месте ошибки",
         "«Нужная» — буква из текста красным. «Набранная» — то, что вы нажали: видно, с какой клавишей путаете.",
         (("expected", "нужная"), ("typed", "набранная"))),
        ("opp_shift", "Противоположный Shift",
         "Прописная буква засчитывается, только если Shift нажат другой рукой. Нужна включённая «punctuation».",
         OFF_ON),
    )),
    ("Темп", (
        ("pace", "Каретка темпа",
         "Вторая каретка идёт по тексту с ровной скоростью: держитесь рядом с ней. "
         "«+5» — чуть быстрее вашей средней.",
         (("off", "выкл"), ("average", "средняя"), ("plus", "+5"), ("best", "рекорд"), ("last", "прошлый тест"))),
        ("min_wpm", "Скорость не ниже",
         "Опустилась ниже стольких слов в минуту — тест прерывается. Включайте, когда точность уже держится.",
         ((0, "выкл"), (20, "20"), (30, "30"), (40, "40"), (60, "60"))),
        ("live", "Показывать на ходу",
         "Скорость и точность рядом со счётчиком. Если цифры отвлекают — выключите.",
         (("off", "выкл"), ("wpm", "скорость"), ("acc", "точность"), ("both", "всё"))),
    )),
    ("Звук и итоги", (
        ("sound", "Звук клавиш",
         "«Ошибки» — сигнал только при промахе: слышно, не глядя на экран. "
         "«Все» — ещё и щелчок на каждую клавишу для ритма.",
         (("off", "выкл"), ("errors", "ошибки"), ("all", "все"))),
        ("caret", "Каретка",
         "Вид курсора в тексте. Черта сбоку меньше закрывает букву, блок заметнее всего.",
         (("underline", "подчёркивание"), ("line", "черта"), ("block", "блок"))),
        ("hard", "Трудные слова в итогах",
         "После теста — список слов, где была хоть одна ошибка, даже исправленная.", OFF_ON),
        ("save", "Записывать результат",
         "Выключите для разминки: тест не попадёт в рекорды и среднюю скорость.", OFF_ON),
    )),
)

DEFAULTS = {
    "stop": "off", "confidence": "off", "difficulty": "normal", "min_acc": 0,
    "keymap": "off", "blind": False, "typos": "expected", "opp_shift": False,
    "pace": "off", "min_wpm": 0, "live": "off",
    "sound": "off", "caret": "underline", "hard": True, "save": True,
}
KEEP = ("caret", "hard", "save", "opp_shift", "typos")     # вкус пилота: программа их не трогает

# (id, название, пояснение, что включает поверх обычного)
PROGRAMS = (
    ("usual", "Обычный набор",
     "Без ограничений: ошибки видны, стирать можно. Подходит, чтобы замерить скорость.", {}),
    ("touch", "Без взгляда на руки",
     "Под текстом клавиатура показывает следующую клавишу, неверная буква не ставится. Для первых недель.",
     {"keymap": "next", "stop": "letter", "sound": "errors"}),
    ("clean", "Чистый набор",
     "Слово с ошибкой не отпускает дальше, а точность ниже 95% прерывает тест.",
     {"stop": "word", "min_acc": 95, "live": "acc"}),
    ("blind", "Полностью вслепую",
     "Ошибки не видны до конца теста, стирать нельзя. Слушайте пальцы.",
     {"blind": True, "confidence": "max"}),
    ("speed", "Скорость и ритм",
     "Вторая каретка идёт на 5 слов в минуту быстрее вашей средней, назад возвращаться нельзя.",
     {"pace": "plus", "confidence": "on", "live": "wpm"}),
)
FAILS = {
    "word": "Тест прерван: ошибка в слове", "key": "Тест прерван: неверная клавиша",
    "acc": "Тест прерван: точность ниже порога", "wpm": "Тест прерван: скорость ниже порога",
}
CHOICES = {row[0]: tuple(v for v, _l in row[3]) for _g, rows in GROUPS for row in rows}


def normalize(raw: dict | None) -> dict:
    """Полный набор значений: чужое и испорченное заменяется обычным."""
    raw = raw if isinstance(raw, dict) else {}
    out = {k: raw[k] if k in raw and any(raw[k] == v and type(raw[k]) is type(v) for v in CHOICES[k]) else d
           for k, d in DEFAULTS.items()}
    if out["confidence"] != "off":
        out["stop"] = "off"          # стирать нельзя — и ждать исправления нельзя
    return out


def change(opts: dict, key: str, value) -> dict:
    """Новое значение; «стоп на ошибке» и «без возврата» исключают друг друга."""
    new = dict(normalize(opts), **{key: value})
    if key == "stop" and value != "off":
        new["confidence"] = "off"
    return normalize(new)


def with_program(opts: dict, pid: str) -> dict:
    cur = normalize(opts)
    extra = next((e for i, _n, _d, e in PROGRAMS if i == pid), {})
    return normalize({**DEFAULTS, **{k: cur[k] for k in KEEP}, **extra})


def program_of(opts: dict) -> str:
    """Какая программа сейчас включена; пусто — свой набор."""
    cur = normalize(opts)
    return next((i for i, _n, _d, _e in PROGRAMS if with_program(cur, i) == cur), "")


def export() -> dict:
    """Список настроек с переводами — для веб-версии."""
    import json
    from pathlib import Path
    texts = {"Настройки тренировки", "Готовая программа", "своя", "назад к тесту", "⇧ другой рукой",
             "исправьте слово", "трудные слова", "Результат не записан. Те же слова — ещё раз.", *FAILS.values()}
    for group, rows in GROUPS:
        texts.add(group)
        for _k, title, about, choices in rows:
            texts.update((title, about, *(lab for _v, lab in choices)))
    for _i, name, about, _e in PROGRAMS:
        texts.update((name, about))
    from stamina import zen_colors
    texts.update(("Цвета", "Подстройка", "скин", "свой цвет", "свои цвета", "сбросить", *zen_colors.WEAK.values(),
                  *(n for n, *_c in zen_colors.THEMES)))
    for _k, name, about in zen_colors.ROLES:
        texts.update((name, about))
    here, tr = Path(__file__).parent / "i18n", {}
    for lang in ("uk", "en", "de", "fr", "es", "it"):
        d = json.loads((here / f"{lang}.json").read_text(encoding="utf-8"))
        tr[lang] = {k: d[k] for k in sorted(texts) if d.get(k, k) != k}
    return {"groups": GROUPS, "programs": PROGRAMS, "defaults": DEFAULTS, "keep": KEEP, "fails": FAILS, "texts": tr,
            "colors": {"roles": zen_colors.ROLES, "swatches": zen_colors.SWATCHES,
                       "themes": zen_colors.THEMES, "weak": zen_colors.WEAK}}


if __name__ == "__main__":
    import json
    import sys
    with open(sys.argv[1], "w", encoding="utf-8", newline="\n") as out:
        json.dump(export(), out, ensure_ascii=False, indent=1)
        out.write("\n")
