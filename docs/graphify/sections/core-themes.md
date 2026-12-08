# core-themes — Темы и скины

> Карта по commit 2fe2496 (My_Stamina 3.9.26)

## Что это
Модуль `stamina/theme.py` определяет токены скина (цвета, шрифты, отступы), которые используются во всем интерфейсе. Скины хранятся как JSON-файлы в `stamina/themes/<id>.json`. По умолчанию используется скин `spaceship`. Пользователь может сменить скин через Настройки → Скины. Также есть альтернативный UI-режим «Пульт-кабина» (`alt_ui`), который настраивается через `stamina/alt_ui.py` и флажок `ui_layout: alt | experienced` в настройках. Есть файл `docs/ALT_UI.md` с описанием различий.

## Файлы десктопа
| Путь | Роль | Ключевые классы/функции | Строк |
|----|------|-------------------------|-------|
| `stamina/theme.py` | Токиены скина: BG, PANEL, TEXT, CYAN, AMBER, LINE, MUTED, CYAN_DIM, GREEN, PANEL_HI, RED, FAINT, blend, px, font, chamfer | `AMBER`, `BG`, `PANEL`, `TEXT`, `CYAN`, `AMBER`, `LINE`, `MUTED`, `GREEN`, `PANEL_HI`, `blend`, `px`, `font`, `chamfer` | ~180 |
| `stamina/themes/spaceship.json` | Скин «Полётный аппарат»: цвета, шрифты, формы кнопок | цвета шапки, панелей, статус-строки, кнопок | ~40 |
| `stamina/themes/serika.json` | Скин «Serika»: приглушённая цветовая палитра, каретка underline/line/block | цвета для дзен-режима, настройки каретки | ~30 |
| `stamina/alt_ui.py` | «Пульт-кабина»: другая раскладка виджетов, скролл-бар, мини-радии | `layout_of`, `is_alt_like`, `make_content`, `SlimBar`, `HScrollStrip` | ~300 |
| `docs/ALT_UI.md` | Руководство по альтернативному UI | различия classic vs alt vs experienced | ~80 |
| `stamina/i18n/*.json` | Ключи перевода, зависящие от скина (названия цветов, подсказки) | переводимые строки UI | ~300 на скин |

## Точки входа
- `theme.init(root)` — инициализация скина при старте Cockpit; читает `store.settings["skin"]` (по умолчанию `spaceship`)
- `theme.load_theme(skin_id, apply_ui=False, root=root)` — загружает JSON-скин и применяет токены; `apply_ui=False` — только цвета, без перестройки виджетов
- `theme.set_ui_scale(st)` — установка масштаба UI: `S/M/L/XL` из настроек пилота
- `alt_ui.layout_of(st)` — определяет вид интерфейса: `classic` (по умолчанию), `alt`, `experienced`; считывает `store.settings["ui_layout"]`
- `alt_ui.is_alt_like(st)` — проверяет, нужен ли суженный rail в alt-режиме
- `HudButton(..., color=AMBER/MUTED/GREEN)` — кнопки рисуются в цвете текущего скина
- `theme.heat_color(i)`, `theme.heat_fill(r)` — цвета для тепловой карты клавиш (LogScreen)
- `theme.skin_rank(rank)` — префикс звания в зависимости от скина

## Поведение
- **Токиены скина** используются как `bg=BG`, `fg=TEXT`, `activebackground=blend(PANEL, AMBER, 0.2)` и т.д. в виджетах
- **Масштаб UI** (`ui_scale`: S/M/L/XL) multiplies all `px()` values; меняет размер шрифта и отступов глобально
- **Смена скина** в настройках: перезагружает JSON, обновляет токены во всех виджетах; кнопки и панели меняют цвет/форму
- **Alt-режим** (`ui_layout: alt`): сужает rail отсеков, меняет размер минимального окна (1024×768 или 1280×720), скрывает некоторые элементы шапки, добавляет SlimBar вместо HScrollStrip
- **Experienced-режим** (`ui_layout: experienced`): полноэкранный вид с одной кнопкой зенида, чёрточками и радио; отсутствует шапка с навигацией в классическом стиле
- **Теплая карта** (LogScreen): `theme.heat_fill(r)` и `theme.heat_color(i)` рисуют цвета ошибок на клавишах — от зелёного (хорошо) через янтарный (внимание) к красному (нужен ремонт)
- **Шрифты**: `theme.font(size, bold=False, mono=False)` возвращает семейство шрифта (например, `'Segoe UI'` для латиницы, `'Tahoma'` для кириллицы); mono-варианты для поля ввода

## Тексты и i18n
- Названия скинов (`spaceship`, `serika`) не переводятся — это идентификаторы JSON-файлов
- Цветовые токены (`BG`, `TEXT`, `AMBER` и т.д.) используются в коде без `_t()` — они являются техническими именами, а не пользовательскими строками
- Подсказки кнопок (tooltips) переводится через `_t()`, ключи хранятся в `stamina/i18n/*.json`
- Резервированные ключи i18n: `ВЫБРАТЬ/WÄHLEN/PICK/ВИБРАТИ`, `{0} out of {1}` — не менять

## Данные и ресурсы
- Скины: `stamina/themes/<id>.json` — форматы `spaceship.json`, `serika.json`
- Кэш темы не используется — скин читается из файла при каждом запуске (или при смене в настройках)
- Минимальный набор токенов: `BG`, `PANEL`, `TEXT`, `CYAN`, `AMBER`, `LINE`, `MUTED`, `GREEN`, `PANEL_HI`, `FAINT`
- Дополнительные токены: `CYAN_DIM`, `RED`, `FAINT`, `blend`, `px`, `font`, `chamfer`
- Шрифты по умолчанию: зависит от скина и языка (кириллица/латиница)

## Связи
- `cockpit.py:Cockpit.__init__` → `theme.init(self)` → `theme.load_theme(skin, apply_ui=False, root=self)`
- `cockpit.py:Cockpit._apply_geometry` → `theme.set_ui_scale(st)` — масштаб геометрии
- `cockpit.py:Cockpit._build` → `alt_ui.layout_of(st)` — выбор вида интерфейса
- `cockpit.py:Cockpit._build_body` → `alt_ui.make_content(self, host)` — создание контента в alt-режиме
- `log_screen.py:LogScreen` → `theme.heat_color`, `theme.heat_fill` — тепловая карта
- `settings_screen.py:SettingsScreen` → чётбоксы `skin`, `ui_scale`, `ui_layout`, `guide_enabled`, `guide_interval`, `guide_voice`
- `settings_screen.py:SettingsScreen` → `theme.load_theme` при смене скина

## Тесты
- `tests/test_theme.py` — тесты токенов скина: значения, blend, px, font
- `tests/test_skins.py` — тесты загрузки скинов: spaceship, serika
- `tests/test_alt_ui.py` — тесты альтернативного UI: layout_of, is_alt_like, make_content
- `tests/test_screens.py` — вкл. проверка цветов и масштаба на экрах
- Запуск: `STAR_TYPING_SILENT=1 pytest tests/ -k "theme or skin or alt_ui" -q`

## Веб-аналог
- Веб-версия использует CSS-переменные (custom properties) для тем; скины соответствуют CSS-классам
- Смена темы: переключение CSS-переменных в корневом элементе `<html>` или `<body>`
- Alt-режим: в вебе отдельный видlayouts или таб переключения темы
- Теплая карта: веб использует тот же подход с цветовой палитрой, но через CSS `filter` или `background-color`
- Шрифты: веб использует `font-family` в CSS, размеры в `rem`/`em` относительно корневого элемента

## На что обратить внимание при порте
- `px()` — функция масштабирования: в Tk округляет до пикселей, в вебе `rem`/`em` относительно根元素
- `blend()` — смешивание цветов с прозрачностью; в вебе `rgba()` +CSS-фильтры или JS-функция
- `theme.heat_color/i` — цвета для тепловой карты: в вебе нужно обеспечить контраст при разных темах
- `alt_ui.layout_of` / `is_alt_like` — в вебе анализ `ui_layout` setting и переключение CSS-классов
- Смена скина в реальном времени: в Tk нужно пере-create некоторые виджеты или обновлять их цвета; в вебе — однократное изменение CSS-переменных