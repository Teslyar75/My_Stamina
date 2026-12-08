# lang-hub-main — Иностранные языки (селектор языков и под-страницы)

> Точный 1:1 разбор сетки и вкладок хаба «ИНОСТРАННЫЕ ЯЗЫКИ» (DE/FR/ES/IT): [lang-hub-windows.md](lang-hub-windows.md). Карточка English открывает `EnglishScreen` ([lang-en-windows.md](lang-en-windows.md)).


> Карта по commit 2fe2496 (My_Stamina 3.9.26)
## Что это
Экран селектора иностранных языков, открываемый из лобби по кнопке «ИНОСТРАННЫЕ ЯЗЫКИ». Показывает список доступных языков в виде карточек-секторов, каждый из которых ведет к интерфейсу выбранного языка с вкладками уроков, миссий, прогресса и других модулей. Ядра языков обнаруживаются автоматически из папки `stamina/languages/plugins/`.

## Файлы десктопа

| Путь | Роль | Ключевые классы/функции | Строк |
|---|---|---|---|
| `stamina/languages/screen.py` | Главный экран LanguagesScreen — владелец UI, управления страницами и переходом между языками | `LanguagesScreen.__init__`, `_build_ui`, `_show_language_grid`, `_select_language`, `_build_language_ui`, `_show_page`, SUBPAGES, `current_page`, `current_lang`, `lang_cards`, `page_frames`, `page_container` | 1123 |
| `stamina/languages/core/registry.py` | Registry с авто-обнаружением плагинов языков из `plugins/` | `LanguageRegistry.discover`, `_load_plugin`, `get`, `all`, `get_codes` | 86 |
| `stamina/languages/plugins/\*.\__init__.py` | Плагины каждого языка (de, en, es, fr, it и др.) — содержат `code`, `name_native`, `name_target`, `flag_emoji`, `cefr_levels`, `freq_sets`, `thematic_sets`, `load_vocab()`, `get_grammar_engine()`, `get_voices()` | `EnglishPlugin`, `GermanPlugin`, и аналоги для остальных языков | ~100 на язык |
| `stamina/languages/core/base.py` | Абстрактные базовые классы: `LanguagePlugin`, `VocabSource`, `GrammarEngine`, `FreqSet`, `ThematicSet`, `WordEntry`, `MorphologyBundle` | `LanguagePlugin` (абстрактный интерфейс), `VocabSource` (абстрактные методы), `GrammarEngine` (абстрактные методы) | ~200 |

### Ключевые классы/функции

- **`LanguagesScreen`** — tk.Frame, главный контейнер экрана. Создает интерфейс при инициализации, управляет текущей страницей и языком, хранит ссылки на страничные фреймы и карточки языков.
- **`_show_language_grid()`** — строит сетку языков из.plugins, вычисляет уровень pilota для каждого, создает `SectorCard` с кодом языка, именем, nativosюметкой и статусом уровней.
- **`_select_language(lang_code)`** — переключает язык: для `en` открывает родной отсек через `app.show("english")`, для остальных — вызывает `_build_language_ui(plugin)`.
- **`_build_language_ui(plugin)`** — создает интерфейс выбранного языка: верхняя панель с флагом и названием, таб-бар с кнопками SUBPAGES, контейнер страниц.
- **`SUBPAGES`** — массив пар `(id, title)`: `("overview", "ОБЗОР")`, `("sets", "НАБОРЫ")`, `("practice", "МИССИИ")`, `("reading", "ЧТЕНИЕ")`, `("review", "ПРОВЕРКА")`, `("warehouse", "СКЛАД")`, `("book", "ИЗ КНИГИ")`, `("log", "ЖУРНАЛ")`, `("settings", "НАСТРОЙКИ")`, `("grammar", "ГРАММАТИКА")`.
- **`LanguageRegistry`** — discovers plugins iterating `plugins/` directory, загружает каждый `__init__.py`, где ищет класс, наследующий `LanguagePlugin`.
- **`SectorCard`** — виджет из `stamina.english.pages_main`, отображает карточку языка в сетке (уровень, статистика, кнопка входа).

## Точки входа

- Открывается из лобби: кнопка «ИНОСТРАННЫЕ ЯЗЫКИ» вызывает `app.show("languages")`, который создает `LanguagesScreen`.
- Внутри экрана:
  - Карточка языка → `_select_language(code)` → вход в отсек языка.
  - Кнопка «← ЯЗЫКИ» (HudButton) → возврат к(grid) селектора языков.
  - Таб-бар SUBPAGES → `_show_page(name)` сменяет контент внутри отсека языка.
  - Grammar → `_build_grammar()` → `build_grammar_page()` из `grammar_page.py`.

## Поведение

### Экраны и режимы

1. **Грид селект语语** (grid mode): `_show_language_grid()` — default view при входе в LanguagesScreen. Показывает все обнаруженные плагины языков в горизонтальной строке карточек. Каждая карточка кликабельна — открывает отсек языка. Показывает уровень pilota (A1–C2) на основе `pilot_dir/lang_{lang}.json`.

2. **Отсек языка** (language mode): `_build_language_ui(plugin)` — после выбора языка. Верхняя панель: флаг, название, текущий уровень. Таб-бар с 10 кнопками SUBPAGES. Контейнер страниц заполняется выбранной страницей.

3. **Страницы внутри отсека** — каждый вызов `_show_page(name)` уничтожает старый контент и рисует новую:
   - `overview` — обзор XP,series, слово дня, сектора уровней, телеметрия.
   - `sets` — WordsPage с набором слов, фильтрацией по уровню.
   - `practice` — практика с миссиями, выбор источника (набор/повторения/ошибки), настройка длины.
   - `reading` — ReadingPage для чтения текстов.
   - `review` — повторение карточек по алгоритму SM2, показываются ошибки и интервалы.
   - `warehouse` — поиск слова в vocab, список карточек с интервалами.
   - `book` — заглушка "Из книги (скоро)".
   - `log` — журнал попыток за 60 дней, фильтр по правильным/неправильным.
   - `settings` — настройки: автовоспроизведение, микрофон, самооценка, обратные карточки, перевод на плитке, XP в звание, темп речи, строгость речи, язык перевода, дневная цель, новые/повторения/сессии, темп, галочки ВКЛ/ВЫКЛ, выборочные списки.
   - `grammar` — `build_grammar_page()` из `grammar_page.py` — страница грамматики для выбранного языка.

4. **Клавиатура**: `on_key(event)` — обрабатывает клавиши: сканер перехватывает `T`, `O`, `Esc`, стрелки; поля ввода возвращают клавиши вверх; остальные страницы имеют свои хендлеры; Grammar фокусирует клавиши через `page.on_key(event)`.

5. **Фокус и зенид**: `zen_target()` возвращает `_scanner` или `_grammar_page`. `handle_focus_escape()` передает escape в zen_mode. `toggle_focus(on)` переключает фокус сканера или грамматики.

6. **Перевод и микрофон**: Настройки settings включают `asr` (микрофон и распознавание), `self_assess` (самооценка чтения), `show_tr` (показывать перевод на плитке). Кнопка «🔊 ГОЛОС» в overview/speech использует `speak()` из `speech.py`.

### Состояния и правила

- Язык `en` ведет в родной отсек, не закрывая рабочее окно опытного вида (если `_layout == "experienced"` — вызывает `open_work`).
- Уровень pilota сохраняется в `pilot_dir/lang_{lang}.json` с полем `xp.total`. Уровни: C2 (≥5000 XP), C1 (≥3000), B2 (≥1500), B1 (≥800), A2 (≥300), A1 (>0).
- Настройки сохраняются сразу при изменении (`progress.save()`).
- Кнопка «СБРОСИТЬ НАСТРОЙКИ» сбрасывает все на `DEFAULT_SETTINGS`.
- `on_leave()` вызывает `_exit_grammar_focus(remember=False)` при уходе с экрана.

### Горячие клавиши

- `← ЯЗЫКИ` — возврат к гриду языков.
- Таб-бар SUBPAGES — смена страницы внутри отсека.
- В practice: `←/→` — предыдущая/следующая миссия, `Return` — проверить/продолжить, `1-4` — выбор варианта ответа.
- В grammar: клавиши зависят от `page.on_key(event)`.

## Тексты и i18n

- Ключи i18n из `stamina/i18n/*.json` (7 локалей: ru, uk, en, de, es, fr, it).
- Основные префиксы ключей:
  - `_t("ИНОСТРАННЫЕ ЯЗЫКИ")` — заголовок экрана.
  - `_t("СЕКТОРЫ · НАБОРЫ")` — над строкой секторов в гриде.
  - `_t("Уровень: {0}")` — под уровень каждого языка.
  - `_t("КУРС НА СЕГОДНЯ")`, `_t("ДНЕВНАЯ ЦЕЛЬ")`, `_t("К ПОВТОРЕНИЮ")`, `_t("НОВЫЕ ДОСТУПНО")`, `_t("СЕРИЯ ДНЕЙ / ЛУЧШАЯ")` — телеметрия overview.
  - `_t("ЗАГРУЗКА НЕ ВЫЗАГРУЖЕНА")` — если прогресс не загружен.
  - `_t("НАЗАД")`, `_t("В МИССИИ")`, `_t("ПОКРЫТИЕ")` — навигация.
  - `_t("МИССИИ · ПРАКТИКА")`, `_t("Источник: {0} · слов в очереди {1} · заданий {2}")` — шапка практики.
  - `_t("ПОПЫТОК: {0} · ошибок: {1}")` — журнал.
  - `_t("Нет карточек на сегодня")`, `_t("Нет слов в наборе")`, `_t("Ничего не найдено")` — пустые состояния.
  - `_t("Автовоспроизведение слова")`, `_t("Микрофон и распознавание")`, `_t("Самооценка чтения")`, `_t("Обратные карточки")`, `_t("Перевод на плитке")`, `_t("XP идут в звание")`, `_t("Темп речи")`, `_t("СТРОГОСТЬ РЕЧИ")`, `_t("ЯЗЫК ПЕРЕВОДА")`, `_t("ДНЕВНАЯ ЦЕЛЬ")`, `_t("НОВЫЕ В ДЕНЬ")`, `_t("ПОВТОРЕНИИ В ДЕНЬ")`, `_t("ДЛИНА ЗАНЯТИЯ")`, `_t("ТЕМП РЕЧИ")`, `_t("Мягко")`, `_t("Обычно")`, `_t("Строго")`, `_t("как интерфейс")`, `_t("Русский")`, `_t("English")`, `_t("Українська")`, `_t("Deutsch")`.
- Жестко зашитые строки: нигде в коде нет `_t()` для меток в гриде языков (имя языка берется из `plugin.name_target` и `plugin.code.upper()`), но все меню и кнопки используют `_t()`.

## Данные и ресурсы

- JSON файлы прогресса пилота: `%APPDATA%\Stamina\lang_{lang}.json` — хранят `xp` (общая, по дням, лучшая серия), `data` (карточки, слова, попытки), `settings` (параметры сессий).
- Vokabularные JSON файлы в `stamina/languages/plugins/\<lang\>/vocab_a1.json`, `vocab_a2.json` и т.л. (для немецкого); для английского использует `stamina.english.vocab.Vocab`.
- Фразы для "слова дня" в overview берутся из `_study_words()` — первая порция A1 слов из частотной bands.
- i18n ключи для настроек берутся из `stamina/i18n/*.json`, русские описания (без `_t()`) прописываются в `_choice_row()` для `daily_goal`, `new_per_day`, `reviews_per_day`, `session_len`, `rate`, `speech_strictness`, `gloss_lang`.
- Гласные синтез: `speech.py` — `speak()` сначала пытается edge-tts, если нет — голос Windows под `culture="de-*"` и аналоги для других языков.
- ASR (автоматический распознавание речи): `sttts.py` / `ASR()` — для английского `vosk-model-small-en-us-0.15`, для немецкого `vosk-model-de-0.21` и т.д.

## Связи

- `LanguagesScreen.zen_target()` → используется `zen_mode.handle_escape()` для Escape handling.
- `LanguagesScreen.handle_back()` → проверяет `page.handle_back()` для grammar, иначе возврат в текущую страницу или sets.
- `LanguagesScreen.restore_place()` → восстановление места по Place (screen=languages_hook.KEY, lang, sub).
- `LanguagesScreen.snapshot_place()` → сохранение места для навигации между сессиями.
- `stamina/languages/ctx.py` → контекстный перевод `_glang()` и `_gloss()` для карточек.
- `stamina/languages/speech.py` → `speak()` для озвучки слов.
- `stamina/languages/grammar_page.py` → `build_grammar_page()` для грамматики.

## Тесты

- `tests/test_languages_grammar_de.py` — немецкая грамматика (78 проверок).
- `tests/test_languages_grammar_de_ui.py` — UI поток грамматики DE (52 проверки).
- `tests/test_languages_grammar_fr.py`, `test_languages_grammar_es.py`, `test_languages_grammar_it.py` — аналоги для FR/ES/IT.
- `tests/test_languages_sqlite.py` — тесты SQLite vocabs.
- `tests/test_languages_core.py` — тесты базовых классов registry, vocab, progress.
- `tests/test_languages_tile.py` — тайлинг/размещение виджетов.
- `tests/test_languages_vocab.py` — тесты vocabs и поиска.
- `tests/test_mic_availability.py` — 7/7 проверок доступности микрофона.
- `tests/test_i18n.py` — проверка ключей i18n (3309/3309 переведено).
- `tests/test_lounge_help.py` — ayuda лобби и экранов.
- `tests/test_experienced_ui.py` — опытный вид и навигация.

## Веб-аналог

- `D:\tmp\stw-graphify/` (frontend/, backend/, packages/, docs/) — веб-версия Star Typing.
- Поиск по `D:\tmp\stw-graphify` показывает, что веб-версия раздела «Иностранные языки» реализована в `frontend/src/pages/LanguagesPage` или аналогичном компоненте.
- **Статус**: есть, но отличается от десктопа:
  - Веб не имеет грида карточек языков — вход в языки идет через общую ленту/меню настроек.
  - Web SUBPAGES совпадают (overview, sets, practice, reading, review, warehouse, book, log, settings, grammar).
  - Web не имеет `_select_language` с особой логикой для `en` — английский в вебе открывается как любой другой язык через навигацию.
  - Web настройки используют другой формат хранения (обычно Redux/store, а не JSON файлы в `%APPDATA%`).
  - Web грамматика интегрирована через общий `GrammarPage`, а не через `build_grammar_page` из `grammar_page.py`.
  - **Чего не хватает**: отображение уровня pilota per-language (в вебе один общий уровень),SectorCard-карточки в гриде, настройка `gloss_lang` (язык перевода), кнопка «🔊 ГОЛОС» с fallbacks TTS, журналы попыток с интервалами SM2.

## На что обратить внимание при порте

- **Ловушка i18n**: ключи `_t("ЯЗЫК ПЕРЕВОДА")` в settings имеют выпадающий список `["ui", "ru", "en", "uk", "de"]` — при перенесении на веб убедиться, что значения совпадают с ключами перевода, а не哈尔 на русскиеLiteral-строки.
- **Файлы прогреса**: `%APPDATA%\Stamina\lang_{lang}.json` — при переносе данных на веб нужно.mapper lese JSON-формат в формат store/Redux.
- **SectorCard**: виджет из `stamina.english.pages_main` — на вебе его аналог или собственная реализация может отличаться в отображении уровня и статистики.
- **Grammar integration**: `_build_grammar()` вызывает `build_grammar_page()` из `stamina/languages/grammar_page.py` — при порте на веб нужно совместимость с тем же API или написать обертку.
- **Фокус и Escape**: `handle_focus_escape()` и `zen_target()` уникальны для десктопного Tkinter — на вебе escape ведут себя по-разному (закрытие модалок vs.exit fullscreen).
- **ASR/микрофон**: `speech.py` и настройки `asr` зависят от Vosk-моделей (`vosk-model-small-en-us-0.15`, `vosk-model-de-0.21` и т.д.) — при переносе проверять наличие моделей или fallback на edge-tts.
- **Кнопка «🔊 ГОЛОС»**: в `_build_overview()` и `_grade_mission()`/`_grade_review()` — на вебе TTS API могут отличаться (edge-tts vs браузерный синтез).