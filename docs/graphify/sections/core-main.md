# core-main — Точка входа и главный цикл

> Карта по commit 2fe2496 (My_Stamina 3.9.26)

## Что это
Точка запуска приложения: `stamina/app.py` определяет `_enable_dpi_awareness`, `_set_app_id`, `_journal`, `_safe_streams`, затем вызывает `run_app(argv)`. `run_app` мигрирует пилота, создаёт `Cockpit`, запускает главный цикл `cockpit.mainloop()`. В коде есть сторожем за зависанием потока, диагностикой долгих вызовов, защитой от петлей раскладки `<Configure>` и суточной резервной копией данных пилота.

## Файлы десктопа
| Путь | Роль | Ключевые классы/функции | Строк |
|----|------|-------------------------|-------|
| `stamina/app.py` | Главный модуль запуска; инициализация DPI, журналирование, безопасный вывод, запуск пилота и cockpit | `_enable_dpi_awareness`, `_set_app_id`, `_journal`, `_safe_streams`, `choose_pilot`, `run_app`, `_cb_exc`, `_snap`, `_pulse`, `_install_slow_log`, `_install_layout_guard`, `_ensure_connection`, `_backup_bg` | 476 |
| `stamina/cockpit.py` | Главное окно «пуctl»: шапка, навигация, экраны, статус-строка, зенид, idle, guide | `Cockpit`, `SCREENS`, `_build`, `_build_classic_chrome`, `_build_body`, `_only_screen`, `_fit_to_content`, `_apply_geometry`, `show`, `go_back`, `record_place`, `restore_place`, `subtabs`, `cycle_subtab`, `goto_subtab`, `bridge_menu`, `_zen_target`, `_exit_screen_focus`, `_in_grammar_context`, `_grammar_back`, `_handle_focus_escape` | ~950 |
| `stamina/screen.py` | Экраны: MissionsScreen, CargoScreen, LogScreen, SettingsScreen | `MissionCard`, `MissionsScreen`, `CargoScreen`, `LogScreen`, `SettingsScreen` | ~400 |
| `stamina/hud.py` | HudButton, HudPanel, HudKeyboard, LineChart — виджеты интерфейса | `HudButton`, `HudPanel`, `HudKeyboard`, `LineChart` | ~200 |
| `stamina/theme.py` | Токиены скина: BG, PANEL, TEXT, CYAN, AMBER и т.д. | `AMBER`, `BG`, `CYAN`, `TEXT`, `blend`, `px` | ~150 |
| `stamina/monitors.py` | Рабочая область мониторов, учёт отрицательных координат второго экрана | `work_area`, `monitor_rect`, `follow_toplevels` | ~80 |
| `stamina/alt_ui.py` | Альтернативный UI-режим (alt/experienced) | `layout_of`, `is_alt_like`, `make_content`, `SlimBar`, `HScrollStrip` | ~300 |
| `stamina/zen_mode.py` | Общий зенид: `EscDouble`, `toggle/is_active`, `enter/exit_zen`, `restore` | `EscDouble(0.6)`, `is_zen_hotkey`, `enter/exit_zen/toggle/is_active/mode_of/handle_key` | ~120 |
| `stamina/zen.py` | Учебный текст, underline-каретка, `test_underline_caret_under_next_char_and_space` | underline-каретка, `test_underline_caret_under_next_char_and_space` | ~60 |
| `stamina/onotop.py` | «Поверх всех окон»: `apply`, `KEY`, `HOTKEYS` | `apply`, `KEY`, `HOTKEYS` | ~40 |

## Точки входа
- `stamina/app.py:run_app()` — главный вход при запуске `python main.py` или `pythonw main.py`
- Выбор пилота: `choose_pilot()` → миграция реестра → приветствие (`welcome.run_welcome`) или вход в кабину (`pilot_screens.run_login`)
- Создание Cockpit и запуск `cockpit.mainloop()`
- Хоткеи: F1 справка, F5 заново, Esc/Del пауза, Home Орион, PgUp/PgDn слайды/экран, Ctrl+1…N зоны, Home — Орион, Prior/Next слайды

## Поведение
- **Запуск**: `_enable_dpi_awareness` дляClearType на Windows, `_set_app_id` для иконки на панели задач
- **Журналирование**: `_journal` пишет в `%APPDATA%\Stamina\start.log`; ошибки Tk — в `cockpit_error.log`
- **Безопасный вывод**: `_safe_streams` направляет stdout/stderr в файл при `pythonw.exe`
- **Пилот**: `choose_pilot` проверяет реестр, `--pilot`, `--welcome`, `--select`, `--board`; создаёт или восстанавливает пилота
- **Cockpit**: главное окно с шапкой, навигацией, экранами. Экраны lazy-loading через `_lazy` и `_ensure_screen`. Только текущий экран рисуется (`_only_screen`) — прочие удалены из раскладки, чтобы избежать 100% CPU от перерисовки больших текстовых виджетов
- **Зенид**: `zen_mode` с двойным Esc (`EscDouble(0.6)`), Ctrl+M вкл/выкл; при выходе восстанавливает FocusMode и сохранённое состояние экрана
- **Сторож зависаний**: `_pulse` каждые 250 мс проверяет время между тиками; `_stall_watch` поток watchdog пишет в `stall.log` при замораживании >1.5 с
- **Диагностика долгих вызовов**: `_install_slow_log` логирует вызовы `after`, дольше 0.2 с
- **Петля раскладки**: `_install_layout_guard` считает `<Configure>` событий по виджетам, при 300 событий снимает обработчик
- **Суточная backup**: `_backup_bg` потоком создаёт резервную копию в фоне
- **Горячие клавиши**: F1/? справка, F5 перезапуск, Esc/Del пауза, Home Орион, PgUp/PgDn навигация, Ctrl+1…N зоны, Ctrl+Tab/Ctrl+Shift-Tab подвкладки, Alt+1…9 подвкладки, Ctrl+F1…F5 подменю Мостика, Home — Орион, Prior/Next слайды
- **Темы и скины**: `theme.load_theme` из настроек пилота (`skin`, `ui_scale`); `alt_ui.layout_of` выбирает классический или «Пульт-кабина»
- **Мониторы**: `_fit_to_content` расширяет окно до ширины содержимого в пределах рабочей области монитора; `monitors.work_area` с учётом отрицательных координат второго экрана

## Тексты и i18n
- Ключи i18n хранятся в `stamina/i18n/*.json` (8 файлов: ru, uk, en, de, es, fr, it, plus резервные)
- Резервированные/служебные ключи (не переводить): `ВЫБРАТЬ/WÄHLEN/PICK/ВИБРАТИ`, `{0} out of {1}`, заголовки экранов в коде
- Языки: `DEFAULT_SETTINGS["lang"] = "en"`; при активации пилота устанавливается сохранённый язык
- `_t()` — обёртка для перевода; фолбэк на английский внутри кода
- Число языков: 7 основных (ru/uk/en/de/es/fr/it) + английский как базовый

## Данные и ресурсы
- Настройки: `%APPDATA%\Stamina\settings.json` — see DEFAULT_SETTINGS (около 93 ключей)
- Статистика: `%APPDATA%\Stamina\stats.json` — версии, runs, keys, missions, xp, total_time, total_chars
- Груз (свой текст): `%APPDATA%\Stamina\cargo.txt`, `cargo_original.txt`
- Сессия: `session_storage.SESSION_PATH` — текущий прогресс текста
- Журналы: `start.log`, `cockpit_error.log`, `stall.log`
- Кэш переводов: `stamina/cache/`
- Скины: `stamina/themes/<id>.json`
- Ассеты: `stamina/assets/star_typing_64.png`, `star_typing.ico`
- Модели (voice/STT): `stamina/models/` — Vosk модели
- Шрифты: используются токены `theme.font()` (S/M/L/XL, mono)

## Связи
- `app.py` → `cockpit.py:run_app` → `Cockpit.__init__` → сборка chrome + body + screens
- `Cockpit._lazy` → отложенный импорт heavy-модулей (english, speedread, lounge, radio, comm, docs, orion, lab, terraformer, languages)
- `Cockpit._only_screen` → оставляет один экран в раскладке, остальные grid_remove — профилактика 100% CPU
- `Cockpit._zen_target` / `zen_mode` — общий зенид для всех экранов кроме bridge/settings/bridge_settings/ether
- `monitors.work_area` / `_fit_to_content` — подгонка геометрии под экран
- `i18n/*.json` — переводы всех строк UI; новые ключи добавляются в конце файлов, порядок не меняется

## Тесты
- `tests/test_app_launch.py` — проверка запуска с `--pilot`, `--welcome`, `--select`, `--board`
- `tests/test_cockpit.py` — тесты Cockpit: создание, навигация, зенид, фокус, геометрия
- `tests/test_screens.py` — тесты экранов: Missions, Cargo, Log, Settings
- `tests/test_hud.py` — тесты виджетов HUD
- `tests/test_theme.py` — тесты скина и тем
- `tests/test_monitors.py` — тесты мониторов и геометрии окна
- `tests/test_zen.py` — тесты зенида: двойной Esc, Ctrl+M, enter/exit
- Запуск: `STAR_TYPING_SILENT=1 pytest tests/ -k "launch or cockpit or screen or hud or theme or monitor or zen" -q`

## Веб-аналог
- `D:\tmp\stw-graphify\` — frontend (React/Vue), backend (FastAPI/uvicorn)
- Веб-версия имеет похожую структуру запуска: точка входа, выбор пользователя, главный цикл
- Разница: веб не использует Tk, а использует HTTP-сервер и WebSocket; хранение состояния в сессии/Storage
- i18n ключи частично пересекаются, веб имеет свои ключи перевода
- Веб не имеет концепции «пилота» с реестром, использует авторизацию

## На что обратить внимание при порте
- Защита от петли `<Configure>`: в вебе используется CSS `overflow` и виртуальный скролл, в Tk — снятие `<Configure>` обработчика после 300 событий
- Lazy-loading экранов: в вебе код-splitting, в Tk — `_lazy` + `_ensure_screen`
- Журналирование и debug-вывод: в десктопе `%APPDATA%\Stamina\*.log`, в вебе — консоль браузера и файлы логов сервера
- Зенид: в вебе своя реализация (Ctrl+M/Esc), в десктопе `stamina/zen_mode.py` с `EscDouble(0.6)`
- Геометрия окна: `_fit_to_content` с `monitors.work_area`, в вебе — viewport meta и ресайз
- Хранение пилота в реестре Windows: `pilots.load_registry()`, миграция данных при первом запуске