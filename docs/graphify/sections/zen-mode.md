# zen-mode — Портал «Слепой печати»
> Карта по commit 2fe2496 (My_Stamina 3.9.26)
## Что это
Экран «дзен-режим» (Ctrl+M) — минималистичный тренажер набора текста в духе известных приложений. Шапка с логотипом, панель режимов, строка языка, три строки слов, подсказки клавиш и подвал. Своя реализация на Tk; логотип и название — Star Typing. Текст берет от текущей позиции мостика (модифицируется мостиком, сам мостик не трогает). Вход/выход — Ctrl+M, двойной Esc (одиночный — заново), значок «⟵ на борт». Итоги теста пишутся локально (portal_stats.py), профиль сайта подтягивается только на чтение (monkeytype.auto_sync), не чаще раза в 5 минут.

## Файлы десктопа
| Путь | Роль | Ключевые классы/функции | Строк |
|------|------|-------------------------|-------|
| `stamina/zen.py` | Основной экран дзен-режима: ZenOverlay, ZenController, отрисовка, хотkeys, режим, итоги | `ZenOverlay`, `ZenController`, `is_zen_hotkey`, `HOTKEY_LABEL`, `ESC_DOUBLE_MS`, `SERIKA_DARK`, `CARET_STYLES`, `PALETTES`, `FONT_FILE`, `FALLBACK_WORDS`, `_palette()`, `_mono_family()`, `is_zen_hotkey()`, `toggle()`, `apply()`, `set_palette()`, `handle_key()`, `key()` | 1058 |
| `stamina/zen_engine.py` | Логика теста: подготовка слов, счетчики, состояние PortalTest,.progress_label, .samples, .wi, .inputs, .finished, .started, .finish(), .tick(),.type_char(), .backspace(), .elapsed(), .result(), .samples | `COUNTS`, `PortalTest`, `prepare_words`, `quote_slice` | — |
| `stamina/zen_options.py` | Настройки тренировки: список, пояснения, программы, выгрузка для веба | `GROUPS`, `DEFAULTS`, `PROGRAMS`, `FAILS`, `normalize()`, `change()`, `with_program()`, `program_of()`, `export()` | — |
| `stamina/zen_settings.py` | Экран настроек (Canvas) | `draw()` | — |
| `stamina/zen_colors.py` | Темы портала и свои цвета (фон, шрифт, активный выбор), расчёт остальных | `THEMES`, `SWATCHES`, `paint()`, `weak()`, `theme_of()` | — |

## Точки входа
Открывается через горячую клавишу Ctrl+M на любом экране (мостик, лобби и др.) — вызов `app.zen.toggle()` или `app.zen.show()`. Также доступно через меню настроек и кнопку «⟵ на борт» в угле экрана дзен-режима. ПервыйEsc — возвращается к набору, второй Esc (≤400мс) — выход на борт.

## Поведение
- **Запуск**: `ZenController.toggle()` проверяет настройку `zen_mode` из store.settings, создает `ZenOverlay` если нужно, показывает его поверх текущего экрана
- **Режимы набора**: `time` (30 сек, 300 слов), `words` (N слов, по умолчанию 10), `custom` (N кастомное, по умолчанию 50), `quote` (цитата из текста), `zen` (бесконечный режим)
- **Подготовка слов**: `load_source()` — берет текст с мостика, выделяет слова регулярным выражением `\S+`, применяет подготовку (punctuation, numbers из настроек), падает back к fallback-словам если не найдено
- **Набор**: `key(e)` — обрабатывает каждую нажатую клавишу, `type_char(ch)` — добавление символа, `backspace(word=ctrl)` — удаление слова (Ctrl+BackSpace) или символа (обычный BackSpace)
- **Результат**: `show_result(res)` — итоговая страница с WPM, accuracy, график wpm/raw, нижняя строка с режимом и данными Monkeytype personal best
- **Режим переноса слов**: при достижении края экрана прокручивание строк автоматически (алгоритм в `render()` — проверка `top_word` и `caret`)
- **Настройки тренировки**: ⚙, строка языка или Ctrl+«,» → `show_settings()`; Esc — `hide_settings()`, новый тест на тех же словах. Значения — `zen_opts` (каретка — прежний `zen_caret`). «Стоп на ошибке» и «без возврата» исключают друг друга. Прерванный тест (`PortalTest.failed`: word/key/acc/wpm) не записывается, мостик не двигает, следующий — на тех же словах
- **Веб-аналог настроек**: `frontend/src/zen/zenOptions.ts` + `zenOptions.json` (выгрузка `python -m stamina.zen_options`), `ZenSettings.tsx`, `ZenKeys.tsx`, `ZenPortal.tsx`
- **Двойной Esc**: если открыт аккаунт — закрыть аккаунт; иначе если режим ожидания Esc_job — выход на борт, иначе начать таймер `ESC_DOUBLE_MS = 400мс`, при повторном Esc в течение 400мс — `toggle(False)` (скрыть дзен-режим, вернуться на борт)
- **Цветовые схемы**: `serika` (по умолчанию, темная с желтым акцентом) и `skin` (использует тему приложения)
- **Свои цвета**: настройка `zen_colors` {bg, text, main} поверх палитры; готовая тема задаёт все три. Веб: `frontend/src/zen/zenColors.ts`, темы и образцы — из `zenOptions.json`
- **Шрифт**: Roboto Mono (Variable Font) или Consolas/DejaVu Sans Mono как fallback
- **Подсказки** (в подвале): `esc` — закрыть/выход, `tab` — подсказки, `ctrl + shift + p` — командная строка, `Ctrl+M` — режим набора, `esc esc` — на борт

## Тексты и i18n
Внутренние строки (без `_t()` оберток, некоторые ключи i18n используются):
- HOTKEY_LABEL = "Ctrl+M"
- ESC_DOUBLE_MS = 400   # Esc Esc быстрее этого — выход на борт
- SERIKA_DARK = {"bg": "#323437", ...} — палитра "serika dark"
- CARET_STYLES = ("underline", "line", "block")
- PALETTES = ("serika", "skin")
- FONT_FILE = "stamina/assets/fonts/roboto_mono/RobotoMono-VariableFont_wght.ttf"
- FALLBACK_WORDS — длинный кортеж английских слов для fallback-режима
- LANGS = {"en": "english", "ru": "russian", "uk": "ukrainian", "de": "german"}
- `"⟵ на борт"` — текст кнопки возврата
- `"ваш ник на Monkeytype? ›"` — подсказка в чате
- `"wpm"`, `"acc"`, `"raw"`, `"characters"`, `"consistency"`, `"time"` — метрики в итогах
- `"tab / enter - next test   ·   ↺ esc - restart"` — строка подвала
- `"contact"`, `"support"`, `"github"`, `"discord"`, `"twitter"`, `"terms"`, `"security"`, `"privacy"` — подвал
- `"⑂ v{version}"` — версия приложения
- `"serika dark"` / `"скин"` — выбор палитры

## Данные и ресурсы
- Текст берётся с мостика (`br._full_text` или `br.engine.text`) с текущей позиции
- Источник слов: из мостика или fallback-кортеж FALLBACK_WORDS
- Настройки сохраняются в `store.settings`: `zen_mode`, `zen_palette`, `zen_mt_mode`, `zen_mt_counts`, `zen_punct`, `zen_numbers`, `zen_caret`, `mt_username`, `mt_prompt_done`
- Кэш Monkeytype: `%APPDATA%\Stamina\monkeytype_cache.json`
- Результаты тестов: локальное сохранение через `portal_stats.add_result(res)`
- Уровень Monkeytype: `level(xp)` — по формуле `1 + (√(392·xp + 22801) − 151) / 98`
- Average pace: `average_pace(mode, n)` — по сохраненным personal bests

## Связи
- Интегрирован с `stamina/monkeytype.py` — уровень, XP,personal bests
- Интегрирован с `stamina/bridge.py` — текст берется с текущей позиции мостика
- Интегрирован с `stamina/cockpit.py` — кнопка зенида в интерфейсе пилота
- Связь с `stamina/suggest.py` — подсказки через Suggester (Tab)
- Связь с `stamina/prompt_box.py` — пульт набора в чате Oriana
- Вызывается из `stamina/lounge/screen.py` как часть режимов отсека

## Тесты
- `tests/test_zen.py` — unit-тесты модуля zen.py (без запуска Tk Fenster, моки событий)
- `tests/test_zen_engine.py` — тесты логики PortalTest (подготовка слов, счетчики, режим)
- Покрытие: `is_zen_hotkey()`, `ZenOverlay.__init__`, `_layout`, `_draw_chrome`, `render`, `key`, `new_test`, `carry_to_bridge`, `finished_test`, `show_result`, `handle_key`, `toggle`, `apply`, `set_palette`
- Тесты проверяют работу с горячими клавишами (Ctrl+M, Esc, Tab, Return, BackSpace,стрелки)
- Проверка палитр (serika vs skin), шрифтов, версий

## Веб-аналог
- В веб-репозитории `Wed_Star_Typing_Version` дзен-режим реализован в `frontend/`
- Горячая клавиша Ctrl+M переносится как `Ctrl + M` (веб использует документы keymap)
- Подсказки Tab/↑/↓/Esc переносятся в виджет подсказок веб-редактора
- Двойной Esc веб-версии работает иначе (нет концепции "на борт")
- Веб использует собственную палитру цветов, серika dark — десктопная особенность
- Интеграция с Monkeytype через те же API endpoints

## На что обратить внимание при порте
- Модуль heavily использует Tk — перенос на веб требует переписывания отрисовки на Canvas/WebGL или использование headless Tk
- Алгоритм подсветки курсора ( underline/line/block) — десктопная специфика, веб использует CSS caret
- Fallback-кортеж FALLBACK_WORDS — большой массив английских слов, веб может использовать меньший список
- Двойной Esc с таймером 400мс — специфика десктопа, веб использует单一 Esc для закрытия
- Управление режимами (time/words/custom/quote/zen) — переносится как select/mode switch
- Интеграция с мостиком (получение текста) — веб имеет свою структуру текста/текстов
- Цветовые схемы и шрифты — веб использует системные настройки и CSSVariables