# lang-hub-vocab — Словарь и слова

> Карта по commit 2fe2496 (My_Stamina 3.9.26)
## Что это
Набор страниц внутри отсека иностранного языка, связанных с работой со словарем: `sets` (наборы слов), `practice` (практика/миссии), `reading` (чтение), `warehouse` (поиск слова), `log` (журнал попыток) и `book` (из книги). Все они используют `VocabSource` из плагина выбранного языка и `LanguageProgress` для отслеживания изученных/известных слов.

## Файлы десктопа

| Путь | Роль | Ключевые классы/функции | Строк |
|---|---|---|---|
| `stamina/languages/screen.py` | `_build_sets()`, `_build_practice()`, `_build_reading()`, `_build_warehouse()`, `_build_log()`, `_build_book()` — каждый метод рисует соответствующую страницу | `WordsPage`, `MissionGenerator`, `ReadingPage`, `HudPanel`, `HudButton`, `_scroller`, `SectorCard` | ~300 |
| `stamina/languages/words_page.py` | `WordsPage` — отображение наборов слов, фильтрация по уровню, навигация по секторам | `level_set()`, `PORTION`, `frequency_band`, `known_total()`, `_known_in_band()` | ~200 |
| `stamina/languages/core/sqlite_vocab.py` | `gloss_lang()`, `glosses()`, `word_line()`, `count_band()`, `is_known()`, `is_learned()`, `SM2Scheduler`, `PORTION` | Работа с базой данных SQLite, интервалы SM2, bands частотности | ~120 |
| `stamina/languages/core/progress.py` | `LanguageProgress` — чтение/запись прогресса, `get_due_cards()`, `recent_attempts()`, `record_attempt()`, `current_streak()` | `xp`, `data`, `settings`, `cards`, `words`, `attempts` | ~80 |
| `stamina/languages/speech.py` | `speak()` — озвучка lemma слова при сканировании или из overview | `edge_tts`, `Windows TTS`, `on_done`, `stop_speak()` | ~50 |

### Ключевые классы/функции

- **`WordsPage`** (`words_page.py`) — отображает набор слов для выбранного уровня. Содержит:
  - Сектора уровней (A1–C2) в виде `SectorCard`, каждый показывает общую частоту, количество слов и сколько изучено/известно.
  - Клик на сектор → `_open_sets(lv)` → `_show_page("sets")` с фильтрацией по выбранному уровню.
  - Поддержка режимов practice: `set` (незнакомые слова), `due` (на повторение), `mistakes` (ошибки за 7 дней).
  - Настройка длины порции (`session_len`: 5, 10, 20) кнопками в шапке практики.
  - Кнопка "ПРОВЕРИТЬ" в конце миссии — `_grade_mission()`.
  - Поддержка Entry-ввода для ответов на свободные задания.

- **`MissionGenerator`** (`core/mission_generator.py` или ähnlich) — генерирует сессии миссий:
  - `generate_session(slugs, new_limit, review_limit)` — перемешивает due + fresh слова, ограничивает лимитами.
  - `cards_session(slugs, length)` — просто карточки без миссий.
  - Каждое задание имеет `prompt`, `options` (если выбор), `expected_answer`, `mode` (например, "choice", "fill").

- **`LanguageProgress`** — предоставляет методы для работы со словарем:
  - `get_due_cards(cards, limit)` — карточки, готовые к повторению (SM2 scheduler).
  - `mistakes(7)` — список слов с ошибками за 7 дней.
  - `is_known(slug)`, `is_learned(slug)` — проверка статуса слова.
  - `current_streak()` — текущая серия дней.
  - `recent_attempts(60)` — последние 60 попыток (для журнала).
  - `record_attempt(slug, ok, mode, quality=quality)` — запись результата попытки.
  - `get_card(slug)` — карточка с интервалом и данными SM2.

- **`SM2Scheduler.next_interval(card, quality)` — алгоритм SM2: обновление интервала карточки в зависимости от оценки quality (0-5).
  - quality=0 (Снова): interval = 1 day, e-factor уменьшается.
  - quality=1 (Трудно): interval устанавливается, e-factor снижается немного.
  - quality=2 (Хорошо): interval растет, e-factor сохраняется.
  - quality=3 (Легко): interval значительно растет, e-factor увеличивается.
  - quality=4/5 (Очень легко): interval максимально, e-factor увеличивается.

- **`glosses(word, lang)`** — перевод слова на язык `lang` (по умолчанию язык интерфейса). Возвращает список вариантов перевода.
- **`gloss_lang(progress.settings)`** — язык перевода из настроек ( `ui`, `ru`, `en`, `uk`, `de`).
- **`word_line(word, gloss_lang)`** — форматирование строки слова для отображения: `lemma + перевод + частота`.
- **`count_band(vocab, freq_id)`** — подсчет слов в freq band.
- **`_study_words(plugin, vocab)`** — первая порция A1 слов: `portion_slugs(vocab, freq.id, 0, min(freq.size, PORTION))`. Используется для слова дня и старта порции.
- **`_known_total(progress)`** — общее количество известных+выученных слов (из `progress.data.get("cards", {})` и `progress.data.get("words", {})).
- **`_known_in_band(progress, vocab, band_id)`** —Known words within a specific frequency band.

- **`_scroller(parent)`** — полоса прокрутки для длинных списков: Canvas + Scrollbar + inner Frame. Используется в `_build_warehouse`, `_build_settings`, `_build_log` и других местах с длинными списками.

- **`_build_warehouse(entry)`** — поиск слова: вводится запрос, возвращаются первые 40 совпадений (или все карточки на сегодня при пустом запросе). Результат: `word_line(word, gloss()) + interval`.

- **`_build_log()`** — журналAttempts: последние 60 попыток, shown с галочкой ✓/✗, дата, режим и слово.

- **`_build_book()`** — заглушка: `tk.Label(frame, text=_t("Из книги (скоро)"), bg=BG, fg=MUTED).pack(expand=True)`.

- **`HudButton`** — кастомная кнопка с цветом, размером шрифта и состоянием `active`. Используется повсеместно для навигации и действий.

- **`SectorCard`** (из `stamina.english.pages_main`) — виджет карточки в сетке: код языка, имя, уровень, статистика. Грид раскладывает карточки с `grid_columnconfigure(i, weight=1, uniform="lang")` или `"lvl"`.

## Поведение

### Страница sets (Наборы слов)

1. Вызывается из `_show_page("sets")` или клика на сектор уровня в overview.
2. `WordsPage` создается с `plugin, progress, vocab, on_practice=self._start_portion, app=self.app, level=level`.
3. Показываются сектора уровней (те, что есть vocab для этого уровня).
4. Пользователь может фильтровать слова по freq band.
5. Кнопка "НАЗАД" возврат в overview.
6. Кнопка "В МИССИИ" → `_show_page("practice", keep_pool=True)`.

### Страница practice (Практика/миссии)

1. `_show_page("practice", keep_pool=True)` или из sets → practice.
2. Планирование полета: `_practice_panel` с кнопками источника (set/due/mistakes), длиной (5/10/20).
3. `MissionGenerator.generate_session(slugs, new_limit, review_limit)[:length]` — генерация миссий.
4. Если миссий нет — `generator.cards_session(slugs, length)` — просто карточки.
5. Рендеринг текущей миссии: `_render_mission()` — HudPanel с prompt, варианты ответов (кнопки или Entry) или галочка "ПРОВЕРИТЬ".
6. Навигация миссий: `_mission_nav()` — строки "◀ НАЗАД", "Задание N из M", "ДАЛЕЕ ▶", "ПРОПУСТИТЬ".
7. `_grade_mission(mission, given)` — проверка ответа: `given.strip().casefold() in {item.strip().casefold() for item in expected}`. Запись `progress.record_attempt(mission.slug, ok, mission.mode)`.
8. `_mission_summary()` — "Миссия пройдена" или "Осталось заданий: N".
9. `_restart_mission()` — очистка ответов и возврат к первому неотвеченному.
10. `_first_unanswered()` — поиск первого задания без ответа.

### Страница reading (Чтение)

1. `_show_page("reading")` → `ReadingPage(self.page_container, plugin, progress, vocab, self.app, on_back=...)`.
2. `ReadingPage` отображает текст для чтения с навигацией.
3. Кнопка "НАЗАД" → возврат в overview.
4. Интеграция с `on_back` для возврата в нужную страницу.

### Страница warehouse (Склад/поиск)

1. `_show_page("warehouse")` — строка поиска и список результатов.
2. Entry для ввода запроса + кнопка "НАЙТИ".
3. Результаты: `word_line(word, gloss()) + interval` для каждого совпадения.
4. Если запрос пуст — показывать первые 80 карточек на сегодня из `progress.data.get("cards", {})`.
5. Полоса прокрутки (_scroller) для длинных списков.
6. Пустое состояние: `_t("Ничего не найдено")` или `_t("Нет карточек на сегодня")`.

### Страница log (Журнал)

1. `_show_page("log")` — журнал последних 60 попыток.
2. Список Attempts: дата (формат `dd.mm HH:MM`), галочка ✓/✗, lemma слова, режим (set/due/mistakes).
3. Строка заголовка: "Попыток: N · ошибок: M".
4. Кнопка "ПОВТОРИТЬ ОШИБКИ" → `_set_practice_src("mistakes")` → `_show_page("practice", keep_pool=True)`.
5. ЕслиAttempts пуст — `_t("Записей пока нет")`.

### Страница book (Из книги)

1. `_show_page("book")` — заглушка: `_t("Из книги (скоро)")`.

## Тексты и i18n

- Ключи i18n из `stamina/i18n/*.json` (7 локалей).
- Основные префиксы:
  - `_t("СЕКТОРЫ · НАБОРЫ")` — над секторами уровней.
  - `_t("Уровень: {0}")` — под сектором уровня.
  - `_t("В МИССИИ")` — кнопка перехода в практику.
  - `_t("НАЗАД")` — навигация назад.
  - `_t("МИССИИ · ПРАКТИКА")` — шапка практики.
  - `_t("Источник: {0} · слов в очереди {1} · заданий {2}")` — формат шапки.
  - `_t("К ПОВТОРЕНИЮ")`, `_t("НОВЫЕ ДОСТУПНО")` — readouts.
  - `_t("СЛОВО")`, `_t("ПРОИЗНОШЕНИЕ")`, `_t("ПЕРЕВОД")` — формат слова.
  - `_t("знаю {0} / {1} · {2}")` — формат статистики сектора (k/topic_code).
  - `_t("Нет слов в наборе")` — пустое состояние.
  - `_t("Показаны первые {0} из {1}")` — если показано ограниченное количество слов.
  - `_t("Журнал ЯЗЫКА")` — заголовок журнала.
  - `_t("Попыток: {0} · ошибок: {1}")` — строка заголовка журнала.
  - `_t("Нет карточек на сегодня")` — если очередь пуста.
  - `_t("Попыток: {0} · ошибок: {1}")` — строка в журнале.
  - `_t("ПОВТОРИТЬ ОШИБКИ")` — из журнала в практику.
  - `_t("Попытка {0} из {1}")` — нумерация попыток.
  - `_t("Нет записей пока нет")` — еслиAttempts пуст.
  - `_t("✓")`, `_t("✗")` — галочки в журнале.
  - `_t("СНОВА")`, `_t("ТРУДНО")`, `_t("ХОРОШО")`, `_t("ЛЕГКО")` — кнопки оценки.
  - `_t("ВЕРНО")`, `_t("Мимо")` — результат ответа.
  - `_t("Твой ответ: {0}")`, `_t("Правильный ответ: {0}")` — форматы ответа.
  - `_t("Миссия пройдена")`, `_t("Осталось заданий: {0}")` — summary.
  - `_t("К НЕЗАВЕРШЁННОМУ")`, `_t("⟲ ЕЩЁ РАЗ")` — кнопы перезапуска.
  - `_t("ДНЕВНАЯ ЦЕЛЬ")`, `_t("НОВЫЕ В ДЕНЬ")`, `_t("ПОВТОРЕНИИ В ДЕНЬ")`, `_t("ДЛИНА ЗАНЯТИЯ")` — настройки.
  - `_t("Мягко")`, `_t("Обычно")`, `_t("Строго")` — strictness levels.
  - `_t("как интерфейс")`, `_t("Русский")`, `_t("English")`, `_t("Українська")`, `_t("Deutsch")` — язык перевода.
  - `_t("Учите испанский по-английски? Поставьте интерфейс и перевод на English — карточки будут переводиться на английский.")` — справка.
  - `_t("СБРОСИТЬ НАСТРОЙКИ")` — сброс настроек.

- Жестко зашитые строки (без `_t()`):
  - `f"{xt} / {goal} XP"` (формат ring gauge в overview).
  - `f"{streak} / {max(streak, best)}"` (серия дней).
  - `f"{word.frequency_rank or 0}"` (ранг слова).
  - `f"#{word.frequency_rank or 0} · {(word.pos or '').upper()}"` (мета-слово дня).
  - `f"when = time.strftime("%d.%m %H:%M", time.localtime(attempt.get("ts", 0)))"` (дата в журнале).
  - `title = word.lemma if word else attempt.get("slug", "")` (lemma в журнале).
  - `ok = bool(attempt.get("correct"))` (статус в журнале).
  - `f"{when}  {'✓' if ok else '✗'}  {title}  ·  {attempt.get('mode', '')}"` (строка строки журнала).
  - `metа = f"#{word.frequency_rank or 0} · {(word.pos or '').upper()}"` (мета-слово дня).
  - `f"Слово {word.frequency_rank or 0} · {(word.pos or '').upper()}"` (варианты отображения).

## Данные и ресурсы

- JSON файлы прогресса: `%APPDATA%\Stamina\lang_{lang}.json` — `xp` (total, by_day), `data` (cards, words), `settings`, `best_streak`, `recent_attempts`.
- Vokabularные файлы: `stamina/languages/plugins/\<lang\>/vocab_a1.json`, `vocab_a2.json`, ..., загружаются через `load_vocab_file()` (для Nemецкого) или `EnglishVocabSource._load()` (для Английского, старый vocab из `stamina.english.vocab`).
- `sqlite_path()` — путь к SQLite базе данных для каждого языка (`.sqlite` файл в `%APPDATA%\Stamina\`).
- `attach_sqlite(src, sqlite_path(), "de")` — прикрепление словарей к SQLite для Nemецкого.
- `PORTION` = 10 — количество слов в первой порции.
- `frequency_band` — identifikátory: `goethe-a1`, `goethe-a2`, `goethe-b1`, `goethe-b2`, `goethe-c1`, `goethe-c2`, `rest`, `top-1000`, `top-3000`, `top-10000`, `top-20000`, `dev-interview`.
- `thematic_sets` — `dtz`, `testdaf`, `business-de`, `medical-de`, `pflege-de` (для Nemецкого).
- `SM2Scheduler` — сохранение интервалов и e-factor в данных карточки (`card.interval`, `card.e_factor`).
- `recent_attempts(60)` — последние 60 попыток с полями `ts` (timestamp), `slug`, `correct`, `mode`, `quality`.
- `get_due_cards(cards, limit)` — фильтрация по interval: карточки, interval которых прошло или близко к пороге повторения.

## Связи

- `LanguagesScreen._start_today()` → `_start_portion()` → `MissionGenerator` → `practice`.
- `speak(word.lemma, plugin.code)` → `stamina.languages.speech.speak()` — озвучка.
- `_scan_word(word, progress, lang)` → `WordScanner` из `scanner.py`.
- `_grade_mission()` → `progress.record_attempt()` → `SM2Scheduler.next_interval()`.
- `_known_total()`, `_known_in_band()` — статистика слов.
- `glosses(word, gloss_lang())` — перевод слова.
- `word_line(word, gloss_lang())` — форматирование строки слова.
- `_scroller()` — полоса прокрутки для всех длинных списков.
- `WordsPage` ↔ `MissionGenerator` — генерация сессий миссий.
- `LanguageProgress` — central store для всех методов словаря.
- `stima/hud/` — `HudButton`, `HudPanel`, `Readouts`, `RingGauge` — виджеты интерфейса.

## Тесты

- `tests/test_languages_core.py` — `LanguageProgress`, `SM2Scheduler`, `get_due_cards`, `current_streak`.
- `tests/test_languages_vocab.py` — тесты vocabs, поиска, получения по freq band.
- `tests/test_languages_sqlite.py` — SQLitevocab и сохранение данных.
- `tests/test_mic_availability.py` — 7/7 проверок микрофона (доступность Vosk-моделей).
- `tests/test_i18n.py` — проверка ключей i18n (3309/3309 переведено).
- `tests/test_languages_tile.py` — тайлинг/размещение виджетов (scroll, packing).
- `tests/test_docs.py`, `tests/test_docs_format.py` — аудит формата страниц документации.
- `tests/test_english_grammar.py`, `tests/test_english_grammar_lessons.py` — английская грамматика (включая vocabs).
- `tests/test_languages_grammar_de.py`, `_ui.py` — немецкая грамматика (темы, ловушки, vocabulary).
- `tests/test_terraformer_trainer.py` — terraformer trainer (использует некоторые методы vocab).

## Веб-аналог

- `D:\tmp\stw-graphify/` — веб-версия.
- Веб-версия раздела словаря реализована через набор компонентов: `WordsList`, `WordCard`, `PracticeSession`, `SearchBar`, `JournalList`.
- **Сходства**: `WordsPage`-логика фильтрации по уровням, `MissionGenerator` для миссий, `LanguageProgress` для отслеживания, `SM2Scheduler` для интервалов повторения, `glosses()` для перевода, `speak()` для озвучки, `_scroller` для списков, `HudButton`-аналоги, `SectorCard`-карточки уровней (в виде карточек в сетке).
- **Различия**:
  - Web не использует `SectorCard` из `stamina.english.pages_main` — своя реализация карточек уровней, часто проще (текст + кнопка), без графики ring gauge.
  - Web `MissionGenerator` идет через Redux actions / API calls, а не через прямой вызов `progress.get_due_cards()` и `_pick_lesson`.
  - Web `SM2 scheduler` может храниться в Redux store или на бэкенде, а не в JSON файлах `%APPDATA%\Stamina\`.
  - Web `gloss_lang` выпадающий список в настройках имеет иной формат (обычно чекбоксы или селект с Fewer options).
  - Web `journal/log` может не иметь полей `mode` и `quality`, а показывать только дату и правильность.
  - Web `speak()` использует Web Speech API или fetch к edge-tts, но без подсветки кнопок "while speaking".
  - Web `portion_slugs` + `level_set` алгоритм выбора A1 порции может быть заменен на простой random выбор из freq band.
  - **Чего не хватает**: `SectorCard` с иконкой уровня и статистикой, `RingGauge` circular widget, `gloss_lang` выпадающий список с 5 вариантами (`ui`, `ru`, `en`, `uk`, `de`), `SM2Scheduler` с e-factor в JSON файлах, `portion_slugs` + `PORTION` 10, `Missions` с exactly 12 заданиями mixed check, `warehouse` поиск с ограничением 40 результатов, `log` с 60Attempts и режимами.

## На что обратить внимание при порте

- **`SectorCard`**: десктопный виджет с иконкой языка, уровнем и статистикой (`code`, `name`, `sub`, `note`, `stats`). На вебе нужен аналог или собственная карточка с тем же набором данных для отображения в гриде.
- **`_pick_lesson` + `portion_slugs` + `level_set`**: алгоритм "первая порция A1 слов" через `level_set(plugin, "A1")` → `portion_slugs(vocab, freq.id, 0, min(freq.size, PORTION))`. На вебеmapper lese логику выбора из freq bands с учетом уже изученных слов.
- **`SM2Scheduler` с e-factor**: интервалы повторения хранятся в JSON файлах `%APPDATA%\Stamina\lang_{lang}.json`. На вебе mapper lese либо использовать тот же формат, либо mapper lese на базу данных / Redux с тем же алгоритмом.
- **`gloss_lang`**: выпадающий список `["ui", "ru", "en", "uk", "de"]` в settings — на вебе нужно.mapper lese значения keys на отображаемые метки (`Как интерфейс`, `Русский`, `English`, `Українська`, `Deutsch`).
- **`speak()` fallback**: `speech.py` пробует edge-tts, если нет — голос Windows под `culture="de-*"` и аналоги. На вебе TTS API могут отличаться (Browser Speech Synthesis или сторонний сервис). mapper lese на fallback стратегию для веба.
- **`_scroller`**: Canvas + Scrollbar + inner Framepattern — на вебе используются CSS overflow или библиотечные виджеты (например, react-virtualized), но логика "обновлять scrollregion на Configure"mapper lese.
- **`warehouse` поиск**: возврат 40 результатов или всех карточек на сегодня. На вебе mapper leseMapper lese ожидаемый формат результатов (Card компонент с lemma + interval).
- **`log` с 60Attempts и режимами**: формат вывода `"{when}  {'✓' if ok else '✗'}  {title}  ·  {mode}"`. На вебе mapper leseeither сохранить тот же формат или mapper lese на формат store/Redux.
- **`Mixed check (12 заданий)`**: в practice есть режим, где генерируются 12 заданий mixed по пройденным урокам, оценки не меняет. На вебеmapper leseeither implement такую проверку (12 вопросов, без начисления XP) или mapper lese на continuous quiz with XP.
- **`pflege-de` thematic set**: для Nemецкого есть специальный thematik `pflege-de` (German for nursing care). На вебе.mapper leseeither добавить аналогичный thematik или mapper lese на общий vocab.
- **`show_tr` (показывать перевод на плитке)**: настройка в settings, влияет на отображение перевода в карточках. На вебе.mapper leseeither сохранить ту же функциональность через селект языка перевода или mapper lese на постоянный перевод.