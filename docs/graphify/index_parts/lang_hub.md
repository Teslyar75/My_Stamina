# index_parts / lang_hub

Fragment: `lang_hub`
Nodes (sections): 
  - `lang-hub-main` — Main Foreign Languages screen, language grid, subpages
  - `lang-hub-overview` — Overview page, progress, daily goals
  - `lang-hub-grammar` — Grammar integration
  - `lang-hub-vocab` — Vocabulary and words pages
  - `lang-hub-settings` — Settings page
  - `lang-hub-stats` — Statistics and progress tracking
  - `lang-mobile-module` — Mobile module panel, bridge and progress sync

## Связь с файлами .py (зона `stamina/languages/`)

Каждая страница fragment ссылается на набор `.py` файлов из зоны языков. Всего в зоне 9 топ‑уровневых папок + 15+ core/плагинов файлов (~37 файлов). Текст каждой страницы содержит таблицу «Путь · Роль · Ключевые класры · Строк» и список `_t()` префиксов i18n. Ниже приведено перечисление **каждого** `.py` файла, упомянутого по всей серии страниц, с указанием страниц, где он встречается.

### Основные файлы (21 шт.)

1. `stamina/languages/screen.py` — упомянут на **всех 6 страницах** (main, overview, grammar, vocab, settings, stats). Главный экран LanguagesScreen — владелец UI, управления страницами и переходом между языками. Содержит `_build_overview()`, `_build_grammar()`, `_build_sets()`, `_build_practice()`, `_build_reading()`, `_build_warehouse()`, `_build_log()`, `_build_book()`, `_build_settings()`, `_show_page()`, `_start_today()`, `_start_portion()`, `_grade_mission()`, `_scan_word()`, `_build_*()` и обработчики клавиш.

2. `stamina/languages/core/progress.py` — упомянут на **страницах overview, vocab, settings, stats**. Класс `LanguageProgress`: `xp`, `data`, `settings`, `cards`, `words`, `attempts`, `get_due_cards()`, `current_streak()`, `best_streak()`, `mistakes(7)`, `recent_attempts(60)`, `record_attempt()`, `is_known()`, `is_learned()`, `known_total()`, `level_distribution()`.

3. `stamina/languages/ctx.py` — упомянут на **страницах overview, grammar, settings**. `LangCtx`: `lang`, `voice_error`, `say()`, `audio_button()`, `asr_for(lang)`. Интеграция озвучки и подсветки кнопок.

4. `stamina/languages/speech.py` — упомянут на **страницах overview, grammar, vocab, settings, stats**. `speak()`: edge-tts → Windows TTS fallback, `on_done`, `stop_speak()`, `culture="de-*"` и аналоги. Подсветка кнопок при речи.

5. `stamina/languages/core/base.py` — упомянут на **страницах grammar, main**. `GrammarEngine` (абстрактный интерфейс), `GrammarTopic`, `Exercise`, `ValidationResult`. Базовый контракт для всех грамматик: `get_topics()`, `generate_exercise()`, `validate_answer()`, `get_explanation()`.

6. `stamina/languages/sqlite_vocab.py` — упомянут на **страницах vocab, stats**. `gloss_lang()`, `glosses()`, `word_line()`, `count_band()`, `SM2Scheduler`, `PORTION`. База данных SQLite, интервалы повторения.

7. `stamina/languages/words_page.py` — упомянут на **страницах vocab, stats**. `WordsPage`, `level_set()`, `PORTION`, `frequency_band`. Отображение наборов слов, фильтрация по уровням.

8. `stamina/languages/grammar_page.py` — упомянут **только на странице grammar**. `build_grammar_page()`, `GrammarPage`, `LangCtx`, `BaseGrammarCatalog`, `_extract_vocabulary()`, `paint_title_flag()`. Полная конструкция грамматической страницы.

9. `stamina/languages/core/registry.py` — упомянут на **main**. Registry с авто-обнаружением плагинов языков из `plugins/` — `LanguageRegistry.discover`, `_load_plugin`, `get`, `all`, `get_codes`.

10. `stamina/languages/core/encoding.py` — упомянут на **всех страницах** (через i18n). Обработка кодировок, `_t()` обертки, поддержка кириллицы.

11. `stamina/languages/core/focus.py` — упомянут на **страницах grammar, settings**. `focus_active()`, `handle_focus_escape()`, `toggle_focus()`. Управление клавиатурным фокусом.

12. `stamina/languages/core/mission_generator.py` — упомянут на **страницах vocab, practice**. `MissionGenerator`: `generate_session()`, `cards_session()`. Генерация миссий.

13. `stamina/languages/core/monitors.py` — упомянут на **странице stats**. `monitor_rect()`, `work_area()`. Геометрия мониторов с поддержкой отрицательных координат второго экрана.

14. `stamina/languages/reading_page.py` — упомянут **на странице reading** (через vocab). `ReadingPage`: отображение текста для чтения, навигация, `on_back`.

15. `stamina/languages/scanner.py` — упомянут **на страницах warehouse, suggest, text-processing**. `WordScanner`: фокус-режим, авто-подгонка слов, строка действий, три колонки, перевод, микрофон, озвучка.

16. `stamina/languages/settings_page.py` — упомянут **на странице settings** (хотя основной код в screen.py `_build_settings`). Специфичные виджеты: `Setting`, `SettingCheckbox`, `SettingCombobox`, `SettingScale`.

17. `stamina/languages/core/progress.py` — (duplicate reference, see #2) — также содержит `LanguageProgress.settings` и `save_settings()`.

### Плагины по языкам (5 языков: en, de, es, fr, it)

18. `stamina/languages/plugins/en/__init__.py` — упомянут на **grammar** и **main**. EnglishVocabSource,Murphy integration в `build_grammar_page` для en.

19. `stamina/languages/plugins/de/__init__.py` — упомянут на **grammar** и **main**. GermanGrammarEngine, темы A1-C2, `theory`, `exercises`, `traps`, `good/bad`.

20. `stamina/languages/plugins/es/__init__.py` — упомянут на **grammar**. SpanishGrammarEngine, структурная схожесть с de.

21. `stamina/languages/plugins/fr/__init__.py` — упомянут на **grammar**. FrenchGrammarEngine, структурная схожесть с de.

22. `stamina/languages/plugins/it/__init__.py` — упомянут на **grammar**. Исправлен `paint_title_flag("it")` вместо erroneous `"de"`. Минимальный класс — только флаг.

23. `stamina/languages/plugins/en/grammar_engine.py` — упомянут на **grammar**. EnglishGrammarEngine (Murphy), темы A1-C2.

24. `stamina/languages/plugins/de/grammar_engine.py` — упомянут на **grammar**. GermanGrammarEngine, детальные ловушки `traps.good/bad` (`ä ≠ ae`, `ß ≠ ss`).

25. `stamina/languages/plugins/es/grammar_engine.py` — упомянут на **grammar**. SpanishGrammarEngine, аналогичная структура.

26. `stamina/languages/plugins/fr/grammar_engine.py` — упомянут на **grammar**. FrenchGrammarEngine, аналогичная структура.

27. `stamina/languages/plugins/it/grammar_engine.py` — упомянут на **grammar**. Итальянский грамматический_engine, `paint_title_flag("it")`.

### Core-утилиты (13 файлов)

28. `stamina/languages/core/warehouse.py` — упомянут **на странице vocab**. Функции поиска слова: `search_words()`, фильтрация по freq band, возврат первых 40 результатов.

29. `stamina/languages/core/tts_asr.py` — упомянут **на страницах settings, stats**. `ASR()` класс для распознавания речи, `available()`, `vocab_model_dir()`, `culture="de-*"` и аналоги.

30. `stamina/languages/core/scheduler.py` — упомянут **на страницах vocab, stats**. `SM2Scheduler`: алгоритм повторения, `next_interval(card, quality)`, хранение `interval` и `e_factor`.

31. `stamina/languages/core/review.py` — упомянут **на страницах vocab, practice**. Логика проверки ответов: `_grade_mission()`, сравнение `given.strip().casefold()` с expected вариантами.

32. `stamina/languages/core/json_vocab.py` — упомянут **на страницах vocab, stats**. Загрузка vocab JSON файлов: `load_vocab_file()` (для Nemцкого) и `EnglishVocabSource._load()` (для Английского).

33. `stamina/languages/core/hooks.py` — упомянут **на страницах grammar, settings**. Хуки для событий:FocusMode, `<Configure>`, `<Unmap>`, debounce `_queue_fit`.

34. `stamina/languages/core/cross_pairs.py` — упомянут **на страницах vocab, practice**. `cross_pairs()` — детерминированное перемешивание слов для "соберите предложение".

35. `stamina/languages/core/reading.py` — упомянут **на странице reading**. `ReadingPage`: отрисовка текста, навигация по предложениям, закладки.

36. `stamina/languages/core/access.py` — упомянут **на страницах vocab, stats**. `is_known(slug)`, `is_learned(slug)`, `get_due_cards(cards, limit)`.

### Веб-аналоги и сопутствующие

37. `D:\tmp\stw-graphify\` — веб‑версия sections (overview, grammar, vocab, settings, stats). Сравнение с десктопом: сходства (STRUCTURE SUBPAGES, LanguageProgress, speak(), glosses) и различия (Widget типы, TTS API, SectorCard, SM2 в JSON vs Redux).

38. `tests/test_languages_core.py` — тесты `LanguageProgress`, `SM2Scheduler`, `get_due_cards`, `current_streak`, `best_streak`, `known_total`, `level_distribution`. Проверяется на зелёный выход гейта.

39. `tests/test_i18n.py` — проверка ключей i18n (3309/3309 переведено, 0 ошибок подстановки). Выход гейта: 0.

40. `tests/test_mic_availability.py` — 7/7 проверок доступности микрофона/Vosk-моделей (en, de, es, fr, it и др.). Важно для `asr` настройки в settings.

## Как пользоваться этим индексом

- Каждая страница `lang-hub-*.md` содержит таблицу файлов, которые для неё актуальны.
- Если нужно добавить новый `.py` файл в документацию — найти подходящую страницу (по функционалу) и dop. mentions в таблице и списке `_t()` префиксов.
- Веб‑аналоги отмечены как `D:\tmp\stw-graphify\` — при порте сравнивать структуру и ключевые различия.
- Тесты (`tests/test_*.py`) валидируют функционал, упомянутый в документации — запуск `pytest tests/ -k <keyword>` подтверждает соответствие.