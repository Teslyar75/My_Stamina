# core-screens — Экраны и навигация

> Карта по commit 2fe2496 (My_Stamina 3.9.26)

## Что это
Модуль `stamina/screen.py` определяет экраны приложения: `MissionsScreen`, `CargoScreen`, `LogScreen`, `SettingsScreen`. Навигация между экранами происходит через `Cockpit.show(name)` и кнопки в шапке или хоткеи (Ctrl+1…N, Tab, arrows). Каждый экран — `tk.Frame`, лежит в одной ячейке `content`, и только текущий отображается thanks to `_only_screen`. Экраны Lazy-loading: тяжелые модули (english, speedread, lounge, radio, comm, docs, orion, lab, terraformer, languages) импортируются при первом заходе в отсек через `_lazy` / `_ensure_screen`.

## Файлы десктопа
| Путь | Роль | Ключевые классы/функции | Строк |
|----|------|-------------------------|-------|
| `stamina/screen.py` | Экраны приложения: MissionsScreen, CargoScreen, LogScreen, SettingsScreen | `MissionCard`, `MissionsScreen`, `CargoScreen`, `LogScreen`, `SettingsScreen` | ~380 |
| `stamina/cockpit.py` | Управление навигацией: `show`, `go_back`, `record_place`, `restore_place`, `subtabs`, `cycle_subtab`, `goto_subtab` | `Cockpit.show`, `Cockpit.go_back`, `Cockpit.record_place`, `Cockpit.restore_place`, `Cockpit.subtabs`, `Cockpit.cycle_subtab`, `Cockpit.goto_subtab` | ~950 (включает навигацию) |
| `stamina/nav_back.py` | BackStack: история нажатий Backspace, снимок места, восстановление | `BackStack`, `arrive`, `here`, `back`, `snapshot_screen`, `restore_place` | ~100 |
| `stamina/page_help.py` | `open_page_help` — модалка справки по F1 / «?» | `open_page_help` | ~60 |
| `stamina/i18n/__init__.py` | `_t()` — обертка перевода, фолбэк на английский | `_t` | ~30 |

## Точки входа
- `Cockpit.show(name)` — смена экрана: закрывает текущий (_exit_screen_focus), запоминает место (record_place), переключает current, оставляет только текущий экран (_only_screen), tkraise выбранный, вызывает refresh если есть
- `Cockpit.go_back(event)` — Backspace: сначала tries `backspace_edits_text` (если поле ввода с текстом), иначе назад по истории BackStack; на корне — ничего не делает
- Кнопки в шапке: `nav_buttons[name]` — вызывают `self.show(name)`
- Хоткеи: Ctrl+1…N → `show_zone`, Tab/Ctrl+Shift-Tab → `cycle_subtab`, PgUp/PgDn → `Prior`/`Next` (слайды), Home → `_call_orion` (Орион)
- `show_zone(zone)` — из шапки или Ctrl+1…9: если bridge — toggle inside/outside, иначе `show(zone)`
- F1: `scr.on_help()` если есть, иначе `open_page_help(self)`
- Esc/Del: пауза цикла (не закрывает окно)

## Поведение
- **Один экран в раскладке**: `_only_screen(name)` — все остальные `grid_remove`, предотвращает 100% CPU от перерисовки больших текстовых виджетов (книга «Скорочтение», лента Ориона)
- **Lazy-loading**: `_lazy(hook, available)` запоминает фабрику; `_ensure_screen(name)` — импортирует модуль и создаёт экран при первом обращении; сохраняет в `self.screens[name]`
- **Запоминание места**: `record_place()` → `back_stock.arrive(snapshot_screen)`; `restore_place(place)` — возвращает в прошний экран с вкладкой
- **История Backspace**: `BackStack` хранит `place` (screen, sub, координаты); `go_back` вызывает `restore_place`
- **Фокус ввода**: при входе в `cargo` — `scr.text.focus_set()`, в `comm` — `scr.focus_input()`, в `docs` / `orion` / `languages` — аналогично
- **Терминалный ввод**: `CargoScreen.text` — `tk.Text` с undo, softnl-переносы, обработка опций (lower, punct, spaces, glue, yo, translit)
- **Журнал**: `LogScreen` — статистика полётов, тепловая карта ошибок, слабкие клавиши, Monkeytype панель
- **Справка**: `page_help.py:open_page_help` — модальная справка с пошаговой инструкцией; каждый экран может перехватить F1 своим `on_help()`

## Тексты и i18n
- Все строки в экранах обернуты в `_t()` из `stamina/i18n/__init__.py`
- Число языков: 7 основных (ru/uk/en/de/es/fr/it) + английский как базовый
- Ключи i18n для экранов: MissionsScreen — `ЗВЁЗДНАЯ КАРТА МИССИЙ`, `РУССКИЙ ЙЦУКЕН`, `ENGЛИШЬ QWERTY`, `СЛАБЫЕ КЛАВИШИ`, etc.
- SettingsScreen — `СИСТЕМЫ`, `ЕЩЁ`, `СКИНЫ`, `ЭКИПАЖ`, `Ctrl+Tab — следующая вкладка`, `Tab, стрелки — по кнопкам`, `Enter/пробел — нажать`
- LogScreen — `БОРТЖУРНАЛ — СТАТИСТИКА ПОЛЁТОВ`, `ДИНАМИКА — ПОСЛЕДНИЕ 30 ПОЛЁТОВ`, `ТЕПЛОВАЯ КАРТА ОШИБОК (ЗА ВСЁ ВРЕМЯ)`, `СЛАБЫЕ КЛАВИШИ`, etc.
- CargoScreen — `ПОДГОТОВКА ТЕКСТА — ЗАГРУЗКА ГРУЗА`, `1) Откройте файл или вставьте текст → 2) выберите обработку справа → 3) проверьте предпросмотр → 4) «Сохранить на борт» или «Старт»`, etc.
- Резервный фолбэк: если `_t()` ключ отсутствует, возвращается английский вариант внутри JSON или исходная строка

## Данные и ресурсы
- Экраны получают доступ к `app.store` (настройки, статистика, груз)
- `CargoScreen` использует `stamina.adapt.FlowFrame`, `stamina.text_processing.process_text`
- `LogScreen` использует `stamina.store.DATA_DIR`, `stamina.store.Settings_PATH`, `stamina.mt_panel.MonkeytypePanel`
- Настройки экранов хранятся в `%APPDATA%\Stamina\settings.json` (см. DEFAULT_SETTINGS)
- Журнал статистики логируется в `%APPDATA%\Stamine\stats.json`
- Модели STT/Vosk для voice: `stamina/models/`

## Связи
- `Cockpit.show(name)` → `_exit_screen_focus(self.current)` → `_only_screen(name)` → `scr.tkraise()`
- `Cockpit.go_back(event)` → `backspace_edits_text(self, event)` → если не обработал → `stack.back()` → `restore_place(place)`
- `Cockpit._lazy` / `_ensure_screen` → отложенный import heavy-модулей
- `LogScreen._relayout` / `_wheel` — прокрутка содержимого
- `MissionsScreen.set_lang` / `set_lang` — смена раскладки (ru/en), пересоздание карточек миссий
- `CargoScreen._process` / `_process_async` — обработка текста с опциями

## Тесты
- `tests/test_screens.py` — тесты экранов: создания, set_lang, refresh, процесс текста
- `tests/test_cockpit.py` — тесты навигации: show, go_back, record_place, restore_place, subtabs
- `tests/test_nav_back.py` — тесты BackStack: arrive, back, restore_place
- `tests/test_page_help.py` — тесты модалки справки F1
- `tests/test_hud.py` — тесты виджетов HUD
- Запуск: `STAR_TYPING_SILENT=1 pytest tests/ -k "screen or cockpit or nav_back or page_help or hud" -q`

## Веб-аналог
- Веб-версия использует маршрутизацию (`/screen/<name>`) и состояние в URL или Redux store
- Навигация: кнопки в шапке, хоткеи (Ctrl+1…N), меню — аналогичны десктопу
- Lazy-loading: code-splitting маршрутов, а не `_lazy`/_`ensure_screen`
- История Backspace: веб использует `window.history.back()` или состояние маршрута
- F1 справка: модальное окно с пошагой инструкцией, позиция курсора в тексте
- Monkeytype панель в LogScreen: веб имеет отдельную страницу статистики

## На что обратить внимание при порте
- `_only_screen` — профилактика 100% CPU: в вебе нужно следить, чтобы не рендерились невидимые компоненты large текст
- Lazy-loading: в вебе `import()` dynamic imports, в Tk `_lazy` + `_ensure_screen` с флагами availability
- Backspace behavior: в десктопе `backspace_edits_text` проверяет, находится ли курсор в поле ввода; в вебе — зависит от фокуса элемента
- F1 on_help: каждый экран может определять `on_help()` — в вебе это отдельный маршрут/компонент
- `softnl`-переносы в `CargoScreen.text`: в вебе другой механизм переноса строк (CSS flex/grid)