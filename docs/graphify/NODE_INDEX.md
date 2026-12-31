# Как пользоваться

Найдите нужный раздел в таблице ниже — ссылка вести на `docs/graphify/sections/<id>.md`. Откройте страницу узла и сверьте с исходными файлами в `stamina/` для деталей реализации.

Общий граф source построен по desktop commit `084520a` (3.9.32). Разделы Lounge ниже и их web-сверка обновлены 2026-12-16; прочие разделы не считаются полностью перепроверенными этим обновлением.

---

## Общие узлы

| id | Раздел | Файлы десктопа | Веб-аналог | Тесты |
|---|--------|---------------|------------|-------|
| [core-main](sections/core-main.md) | Точка входа и главный цикл | stamina/app.py<br>stamina/cockpit.py<br>stamina/screen.py<br>stamina/hud.py<br>stamina/theme.py<br>stamina/monitors.py<br>stamina/alt_ui.py<br>stamina/zen_mode.py<br>stamina/zen.py<br>stamina/onotop.py | frontend/, backend/ (структура запуска похожа, но без Tk) | tests/test_app_launch.py<br>tests/test_cockpit.py<br>tests/test_screens.py<br>tests/test_hud.py<br>tests/test_theme.py<br>tests/test_monitors.py<br>tests/test_zen.py |
| [core-screens](sections/core-screens.md) | Экраны и навигация | stamina/screen.py<br>stamina/cockpit.py<br>stamina/nav_back.py<br>stamina/page_help.py<br>stamina/i18n/__init__.py | frontend/, backend/ (навигация через /screen/<name>, Redux) | tests/test_screens.py<br>tests/test_cockpit.py<br>tests/test_nav_back.py<br>tests/test_page_help.py |
| [core-themes](sections/core-themes.md) | Темы и скины | stamina/theme.py<br>stamina/themes/spaceship.json<br>stamina/themes/serika.json<br>stamina/alt_ui.py<br>docs/ALT_UI.md<br>stamina/i18n/*.json | frontend/, backend/ (CSS custom properties, theme switching) | tests/test_theme.py<br>tests/test_skins.py<br>tests/test_alt_ui.py |
| [core-pilot-shell](sections/core-pilot-shell.md) | Оболочка «Опытный пилот»: ленты и стрелки | stamina/ui/experienced.py<br>stamina/ui/timeline.py<br>stamina/nav.py<br>stamina/radio/altpanel.py | frontend/src/shell/ExperiencedChrome.tsx<br>frontend/src/shell/navTree.ts<br>frontend/src/shell/place.ts<br>frontend/src/shell/XpRadio.tsx | tests/test_zone_leaves.py<br>tests/test_timeline.py<br>tests/test_experienced_ui.py |
| [ship-shop](sections/ship-shop.md) | «Магазин»: витрина приложений | stamina/shop/screen.py<br>stamina/shop/catalog.py<br>stamina/shop/catalog.json<br>stamina/shop_hook.py<br>stamina/hud.py | frontend/src/shop/<br>frontend/public/shop/<br>frontend/src/shell/navStrip.ts | tests/test_shop.py |

## Английский модуль

| id | Раздел | Файлы десктопа | Веб-аналог | Тесты |
|---|--------|---------------|------------|-------|
| [lang-en-overview](sections/lang-en-overview.md) | Обзор английского | stamina/english/pages_main.py<br>stamina/english/screen.py<br>stamina/english/ui.py<br>stamina/english/vocab.py<br>stamina/english/vocab_lazy.py | frontend/, backend/ (обзор с секторами и наборами) | tests/test_languages_english_ui.py |
| [lang-en-learning](sections/lang-en-learning.md) | Уроки и миссии английского | stamina/english/tasks.py<br>stamina/english/sm2.py<br>stamina/english/speech_std.py<br>stamina/english/tts.py<br>stamina/english/mic.py<br>stamina/english/access.py | frontend/, backend/ (модули уроков, проверка ответов) | tests/test_languages_english_ui.py |
| [lang-en-grammar](sections/lang-en-grammar.md) | Грамматика английского | stamina/english/grammar/grammar_engine.py<br>stamina/english/grammar/advanced.py<br>stamina/english/grammar/engine.py<br>stamina/english/verbs.py<br>stamina/english/data/irregular_verbs.json | frontend/, backend/ (секции грамматики A1-C2) | tests/test_english_grammar.py<br>tests/test_english_grammar_lessons.py<br>tests/test_english_advanced_grammar.py<br>tests/test_english_advanced_ui.py |
| [lang-en-books](sections/lang-en-books.md) | Книги и предложения | stamina/english/pages_book.py<br>stamina/english/warehouse.py | frontend/, backend/ (экран книги, карточки) | tests/test_english_books.py |
| [lang-en-progress](sections/lang-en-progress.md) | Прогресс и уровни | stamina/english/progress.py<br>stamina/english/cefr.py<br>stamina/english/cefr_display.py<br>stamina/english/settings.py | frontend/, backend/ (таблица рекордов, уровни) | tests/test_english_progress.py |

## Окна «АНГЛИЙСКИЙ» (1:1 для веба)

Единый разбор всех 11 вкладок: файл, функция, порядок блоков и подписи — [lang-en-windows](sections/lang-en-windows.md).

| Узел | Окно | Файл и функция десктопа | Веб-аналог | Тесты |
|------|------|-------------------------|------------|-------|
| [overview](sections/lang-en-windows.md#overview) | ОБЗОР | stamina/english/pages_main.py · OverviewPage.__init__ | frontend/ (портировать 1:1) | tests/test_english_hub_ui.py |
| [sets](sections/lang-en-windows.md#sets) | НАБОРЫ | stamina/english/pages_setshub.py · SetsHubPage.__init__ / show_tab; SetsPage.__init__ | frontend/ (портировать 1:1) | tests/test_english_hub_ui.py<br>tests/test_english_cefr.py<br>tests/test_english_verbs.py |
| [scanner](sections/lang-en-windows.md#scanner) | СКАНЕР | stamina/english/pages_main.py · ScannerPage._build_compact | frontend/ (портировать 1:1) | tests/test_english_scanner_compact.py<br>tests/test_scanner_lifecycle.py |
| [practice](sections/lang-en-windows.md#practice) | МИССИИ | stamina/english/pages_learn.py · PracticePage._build_hub | frontend/ (портировать 1:1) | tests/test_english_speech.py<br>tests/test_english_unified_check.py |
| [review](sections/lang-en-windows.md#review) | ПРОВЕРКА СИСТЕМ | stamina/english/pages_learn.py · ReviewPage.render | frontend/ (портировать 1:1) | tests/test_english_quality.py |
| [warehouse](sections/lang-en-windows.md#warehouse) | СКЛАД КАРТОЧЕК | stamina/english/pages_warehouse.py · WarehousePage.__init__ / _render_list | frontend/ (портировать 1:1) | tests/test_english_quality.py |
| [book](sections/lang-en-windows.md#book) | ИЗ КНИГИ | stamina/english/pages_book.py · BookCardsPage._render_hub | frontend/ (портировать 1:1) | tests/test_english_book_perf.py<br>tests/test_english_captain_unlock.py |
| [lists](sections/lang-en-windows.md#lists) | ОТСЕКИ | stamina/english/pages_misc.py · ListsPage.__init__ | frontend/ (портировать 1:1) | tests/test_english_hub_ui.py |
| [log](sections/lang-en-windows.md#log) | ЖУРНАЛ | stamina/english/pages_misc.py · LogPage.refresh | frontend/ (портировать 1:1) | tests/test_english_hub_ui.py |
| [settings](sections/lang-en-windows.md#settings) | НАСТРОЙКИ | stamina/english/pages_misc.py · SettingsPage.refresh | frontend/ (портировать 1:1) | tests/test_english_hub_ui.py<br>tests/test_english_speech.py |
| [grammar](sections/lang-en-windows.md#grammar) | ГРАММАТИКА | stamina/english/pages_grammar.py · GrammarPage; grammar_ui/spread.py · GrammarSpread._build_skeleton | frontend/ (портировать 1:1) | tests/test_english_grammar.py<br>tests/test_english_advanced_ui.py<br>tests/test_grammar_focus.py |

## Грамматика и лексика

| id | Раздел | Файлы десктопа | Веб-аналог | Тесты |
|---|--------|---------------|------------|-------|
| [lang-grammar-ui](sections/lang-grammar-ui.md) | Грамматическое интерфейс | stamina/grammar_ui/__init__.py<br>stamina/grammar_ui/model.py<br>stamina/grammar_ui/spread.py<br>stamina/grammar_ui/focus.py<br>stamina/grammar_ui/flags.py | частично (GrammarSpread, но без протокола GrammarCatalog, фокус-режима, ловушек) | tests/test_grammar_focus.py<br>tests/test_grammar_flags.py<br>tests/test_languages_grammar_de.py<br>tests/test_languages_grammar_de_ui.py |
| [lang-lexicon](sections/lang-lexicon.md) | Словарная система | stamina/lexicon/en.txt.gz<br>stamina/lexicon/ru.txt.gz<br>stamina/lexicon/en_rare.txt.gz<br>stamina/lexicon/ru_rare.txt.gz<br>stamina/glue_fix.py<br>stamina/text_processing.py | частично (glosses, segment, но без find, repair, rare_words) | tests/test_languages_vocab.py<br>tests/test_merge_lang_vocab_cards.py<br>tests/test_vocab_lazy.py |
| [lang-tr-translator](sections/lang-tr-translator.md) | Переводчик UPLINK | stamina/translator.py | частично (UI-цепочка вызова отличается) | tests/test_mic_availability.py |
| [lang-tr-bilingual](sections/lang-tr-bilingual.md) | Импорт двуязычной книги | stamina/bilingual_dialog.py | частично (API add_bilingual отличается) | tests included in CI gate |
| [lang-tr-textmap](sections/lang-tr-textmap.md) | Карта текста (TextMap) | stamina/textmap.py | частично (алгоритм align_words портирован) | CI gate зелёный |
| [lang-guide_content](sections/lang-guide_content.md) | Бортовой гид | stamina/guide_content/ru.json | нет (веб использует собственный набор шуток/фактов) | CI gate зелёный |

## Языковые отсеки (hub)

| id | Раздел | Файлы десктопа | Веб-аналог | Тесты |
|---|--------|---------------|------------|-------|
| [lang-hub-main](sections/lang-hub-main.md) | Главный экран языков | stamina/languages/screen.py | frontend/, backend/ (сетка языков, карточки) | tests/test_languages_screen.py |
| [lang-mobile-module](sections/lang-mobile-module.md) | Мобильный модуль и обмен прогрессом | stamina/mobile_module/panel.py<br>stamina/mobile_module/webview_host.py<br>stamina/mobile_module/bridge.py<br>stamina/mobile_module/service.py<br>stamina/mobile_module/sync.py | frontend/src/mobileModule/<br>backend/app/api_integration.py<br>backend/app/desktop_sync.py | tests/test_module_sync.py<br>tests/test_module_bridge.py<br>tests/test_mobile_module_bundle.py |
| [lang-path](sections/lang-path.md) | «Путь»: уроки A1–C2 | stamina/languages/lesson_path.py<br>stamina/languages/path_data.py<br>stamina/languages/path_page.py | backend/app/lesson_path.py<br>backend/app/api_path.py<br>frontend/src/languages/PathPage.tsx | tests/test_path_course.py |
| [lang-word-card](sections/lang-word-card.md) | Карточка слова: перевод, «Знаю / Не знаю» из книги и удержанием | stamina/word_card.py<br>stamina/english/word_pick.py | frontend/src/words/ | tests/test_word_card.py |
| [lang-drills](sections/lang-drills.md) | «Тренажёры»: диктант, повтор за диктором, род, звуки, смысл фразы | stamina/languages/drills.py<br>stamina/languages/drills_data.py<br>stamina/languages/drills_page.py<br>stamina/languages/genders.json<br>stamina/languages/contrasts.json | backend/app/drills.py<br>backend/app/api_drills.py<br>frontend/src/languages/DrillsPage.tsx | tests/test_drills.py |
| [achievements](sections/achievements.md) | Достижения | stamina/achievements.py<br>stamina/pilot_achievements.py<br>stamina/achievements_page.py | backend/app/achievements.py<br>backend/app/api_achievements.py<br>frontend/src/achievements/ | tests/test_achievements.py<br>tests/test_achievements_ui.py |
| [homework](sections/homework.md) | Задания и кабинет учителя | stamina/homework.py<br>stamina/homework_page.py<br>stamina/teacher_page.py | backend/app/teacher_cabinet.py<br>backend/app/practice_check.py<br>frontend/src/teacher/ | tests/test_homework.py<br>tests/test_homework_ui.py |
| [lang-hub-overview](sections/lang-hub-overview.md) | Обзор прогресса | stamina/languages/core/progress.py | frontend/, backend/ (LanguageProgress, XP) | tests/test_languages_progress.py |
| [lang-hub-grammar](sections/lang-hub-grammar.md) | Грамматика | stamina/languages/grammar_page.py | frontend/, backend/ (секции грамматики) | tests/test_languages_grammar_de.py<br>tests/test_languages_grammar_es.py<br>tests/test_languages_grammar_fr.py<br>tests/test_languages_grammar_it.py |
| [lang-hub-vocab](sections/lang-hub-vocab.md) | Словарь и слова | stamina/languages/words_page.py<br>stamina/languages/sqlite_vocab.py | frontend/, backend/ (словарь, фильтрация) | tests/test_languages_vocab.py |
| [lang-hub-settings](sections/lang-hub-settings.md) | Настройки | stamina/languages/settings_page.py | frontend/, backend/ (переключатель тем, настройки) | tests/test_languages_settings.py |
| [lang-hub-stats](sections/lang-hub-stats.md) | Статистика | stamina/languages/core/progress.py<br>stamina/languages/core/monitors.py | frontend/, backend/ (тепловая карта, статистика) | tests/test_languages_progress.py |

## Окна хаба «ИНОСТРАННЫЕ ЯЗЫКИ» (DE/FR/ES/IT)

Единый разбор сетки и 10 вкладок `LanguagesScreen`: [lang-hub-windows](sections/lang-hub-windows.md). Карточка English из сетки открывает родной отсек `EnglishScreen` (см. lang-en-windows).

| Узел | Окно | Файл и функция десктопа | Веб-аналог | Тесты |
|------|------|-------------------------|------------|-------|
| [grid](sections/lang-hub-windows.md) | Сетка языков | stamina/languages/screen.py · LanguagesScreen._show_language_grid | frontend/ (портировать 1:1) | tests/test_languages_tile.py |
| [overview](sections/lang-hub-windows.md#overview) | ОБЗОР | LanguagesScreen._build_overview | frontend/ (портировать 1:1) | tests/test_languages_core.py |
| [sets](sections/lang-hub-windows.md#sets) | НАБОРЫ | LanguagesScreen._build_sets; words_page.py · WordsPage.__init__ | frontend/ (портировать 1:1) | tests/test_languages_vocab.py |
| [practice](sections/lang-hub-windows.md#practice) | МИССИИ | LanguagesScreen._build_practice / _render_mission | frontend/ (портировать 1:1) | tests/test_languages_core.py |
| [reading](sections/lang-hub-windows.md#reading) | ЧТЕНИЕ | reading_page.py · ReadingPage._build | frontend/ (портировать 1:1) | tests/test_languages_reading.py |
| [review](sections/lang-hub-windows.md#review) | ПРОВЕРКА | LanguagesScreen._render_review | frontend/ (портировать 1:1) | tests/test_languages_core.py |
| [warehouse](sections/lang-hub-windows.md#warehouse) | СКЛАД | LanguagesScreen._build_warehouse | frontend/ (портировать 1:1) | tests/test_languages_vocab.py |
| [book](sections/lang-hub-windows.md#book) | ИЗ КНИГИ | LanguagesScreen._build_book (заглушка «Из книги (скоро)») | нет готового вида | — |
| [log](sections/lang-hub-windows.md#log) | ЖУРНАЛ | LanguagesScreen._build_log | frontend/ (портировать 1:1) | tests/test_languages_core.py |
| [settings](sections/lang-hub-windows.md#settings) | НАСТРОЙКИ | LanguagesScreen._build_settings | frontend/ (портировать 1:1) | tests/test_languages_speech.py |
| [grammar](sections/lang-hub-windows.md#grammar) | ГРАММАТИКА | grammar_page.py · build_grammar_page; GrammarSpread | frontend/ (портировать 1:1) | tests/test_languages_grammar_de.py<br>tests/test_languages_grammar_fr.py<br>tests/test_languages_grammar_es.py<br>tests/test_languages_grammar_it.py |

## Медиа модули

| id | Раздел | Файлы десктопа | Веб-аналог | Тесты |
|---|--------|---------------|------------|-------|
| [media-radio](sections/media-radio.md) | Радио | stamina/radio/screen.py<br>stamina/radio/engine.py<br>stamina/radio/store.py<br>stamina/radio/browser.py<br>stamina/radio/player.py<br>stamina/radio/drag.py<br>stamina/radio/minibark.py<br>stamina/radio/altpanel.py<br>stamina/mobile_module/media_bridge.py<br>stamina/mobile_module/phone.py | frontend/src/radio/, frontend/src/mobileModule/, backend/app/api_radio.py | tests/test_radio_cards.py<br>tests/test_alt_radio_panel.py<br>tests/test_radio_modules.py |
| [media-idle](sections/media-idle.md) | Режим ожидания | stamina/idle/overlay.py<br>stamina/idle/__init__.py<br>stamina/idle/images.py<br>stamina/idle/guide_idle.py | frontend/, backend/ (idle overlay, подсказки) | tests/test_idle_overlay.py<br>tests/test_guide_idle.py |
| [media-backgrounds](sections/media-backgrounds.md) | Фоновые сцены | stamina/backgrounds/scenes.py<br>stamina/backgrounds/image_backdrop.py | frontend/, backend/ (сцены дня/ночи, фильтры) | tests/test_backgrounds.py<br>tests/test_skins.py<br>tests/test_scene_transitions.py |
| [media-reading](sections/media-reading.md) | Библиотека | stamina/library.py<br>stamina/book_shelf.py<br>stamina/book_catalog.py<br>stamina/pdf_import.py<br>stamina/living_space.py | frontend/, backend/ (чтение текста, PDF импорт) | tests/test_library.py<br>tests/test_book_shelf.py<br>tests/test_book_catalog.py<br>tests/test_pdf_import.py<br>tests/test_living_space.py |
| [media-speedread](sections/media-speedread.md) | Скорочтение | stamina/speedread/screen.py<br>stamina/speedread/rsvp.py<br>stamina/speedread/paper_tex.py<br>stamina/speedread/quiz.py<br>stamina/speedread/book_reader.py<br>stamina/speedread/text_norm.py<br>stamina/speedread/exercises.py<br>stamina/speedread/store.py | frontend/, backend/ (RSVP, WPM, экспорт) | tests/test_speedread.py<br>tests/test_rsvp.py<br>tests/test_paper_tex.py<br>tests/test_quiz.py<br>tests/test_speedread_store.py |
| [media-speedread-drills](sections/media-speedread-drills.md) | Тренажёры скорочтения | stamina/speedread/drill_core.py<br>stamina/speedread/drills.py<br>stamina/speedread/exercises.py | backend/app/drill_core.py, backend/app/api_speedread.py, frontend/src/speedread/DrillView.tsx | tests/test_speed_drills.py |

## Лобби и тренажёры

| id | Раздел | Файлы десктопа | Веб-аналог | Тесты |
|---|--------|---------------|------------|-------|
| [ship-lounge-vim](sections/ship_lounge-vim.md) | VIM тренажёр | stamina/lounge/vim_reference.py<br>stamina/lounge/vim_ref_panel.py<br>stamina/lounge/vim_engine.py<br>stamina/lounge/vim_trainer.py<br>stamina/lounge/vim_course.py<br>stamina/lounge/vim_cheatsheet.py<br>stamina/lounge/base.py<br>stamina/lounge/ref_list.py | frontend/src/lounge/vim/; content через `/api/lounge/trainers/vim/*` | tests/test_vim_reference.py<br>tests/test_vim_trainer.py<br>tests/test_vim_course_integration.py |
| [ship-lounge-terminal](sections/ship-lounge-terminal.md) | Linux и PowerShell | stamina/lounge/terminal_sim.py<br>stamina/lounge/linux_trainer.py<br>stamina/lounge/linux_reference.py<br>stamina/lounge/powershell_trainer.py<br>stamina/lounge/powershell_reference.py | frontend/src/lounge/TerminalTrainer.tsx; backend/app/lounge_sim/ | tests/test_terminal_trainers.py |
| [ship-lounge-docker](sections/ship-lounge-docker.md) | Docker тренажёр | stamina/lounge/docker_sim.py<br>stamina/lounge/docker_trainer.py<br>stamina/lounge/docker_ref_panel.py<br>stamina/lounge/docker_reference.py | TerminalTrainer kind=docker; backend/app/lounge_sim/ | tests/test_docker_sim.py<br>tests/test_docker_trainer_input.py |
| [ship-lounge-courses](sections/ship-lounge-courses.md) | Курсы: SQL, MongoDB, Python, Go, Data Science, ML, нейросети, PyTorch, алгоритмы, паттерны и SOLID, архитектура ПО, HTML, CSS, JavaScript; ядро терминальных тренажёров | stamina/lounge/course_game.py<br>stamina/lounge/courses/<br>stamina/lounge/terminal_game.py<br>stamina/lounge/terminal_missions.py<br>stamina/lounge/linux_sim.py<br>stamina/lounge/ps_sim.py | frontend/src/lounge/courses/, backend/app/api_courses.py, backend/app/lounge_courses/ | tests/test_courses.py<br>tests/test_course_limits.py<br>tests/test_terminal_trainers.py |
| [ship-lounge-games](sections/ship-lounge-games.md) | Аркадные игры | stamina/lounge/tetris.py<br>stamina/lounge/breakout.py<br>stamina/lounge/snake.py | frontend/src/lounge/{TetrisGame,SnakeGame,BreakoutGame}.tsx | tests/test_tetris.py<br>tests/test_breakout.py |
| [ship-lounge-terraformer](sections/ship-lounge-terraformer.md) | Терраформер | stamina/lounge/trainer.py<br>stamina/terraformer_strategy.py<br>stamina/terraformer_trainer.py<br>stamina/lounge/iso.py | frontend/src/terraformer/ (отдельно от Lounge; состояние localStorage) | tests/test_terraformer_trainer.py<br>tests/test_terraformer_iso.py |
| [ship-lounge-infra](sections/ship-lounge-infra.md) | Лобби и общая оболочка | stamina/lounge/store.py<br>stamina/lounge/base.py<br>stamina/lounge/help_overlay.py<br>stamina/lounge/ref_list.py<br>stamina/lounge/screen.py | frontend/src/lounge/LoungePanel.tsx, GameShell.tsx; backend/app/api_lounge.py | tests/test_lounge_store.py<br>tests/test_lounge_preview.py |

## Орион и агенты

| id | Раздел | Файлы десктопа | Веб-аналог | Тесты |
|---|--------|---------------|------------|-------|
| [ship-orion-core](sections/ship-orion-core.md) | Ядро Орион | stamina/orion.py | backend/app/api_orion.py, frontend/src/orion/ | tests/test_orion.py, tests/test_orion_auto_switch.py |
| [ship-agent-wizard](sections/ship-agent-wizard.md) | Мастер «Заселить ИИ-агента», модели на замену, характер, инструкция | stamina/agent_wizard.py<br>stamina/agent_cli.py<br>stamina/openrouter_login.py<br>stamina/model_backup.py<br>stamina/character_dialog.py<br>stamina/orion_guide.py | frontend/src/orion/AgentWizard.tsx, OrionGuide.tsx, backend/app/api_orion.py | tests/test_agent_wizard.py<br>tests/test_model_backup.py |
| [ship-orion-screen](sections/ship-orion-screen.md) | UI экрана Орион | stamina/orion_screen.py | нет (чат с агентами) | tests/test_orion_screen.py |
| [ship-orion-link](sections/ship-orion-link.md) | Deep link Орион | stamina/orion_link.py | нет (ссылки на агентов) | tests/test_orion_link.py |
| [ship-ship-chat](sections/ship-ship-chat.md) | Чат | stamina/ship_chat.py | нет (история диалогов) | tests/test_ship_chat.py |
| [ship-agent-dialog](sections/ship-agent-dialog.md) | Создание агента | stamina/agent_dialog.py | нет (конструкция агентов) | tests/test_agent_dialog.py |
| [ship-agent-connect](sections/ship-agent-connect.md) | Подключение агента | stamina/agent_connect.py | нет (приём/отправка приглашений) | tests/test_agent_connect.py |
| [bridge-own-text](sections/bridge-own-text.md) | Свой текст, предложения из карточек, перевод на язык интерфейса | stamina/screens.py<br>stamina/english/typing_cards.py<br>stamina/english/typing_cards_dialog.py<br>stamina/english/glossing.py | frontend/src/cargo, backend/app/api_typing_cards.py, backend/app/localize.py | tests/test_typing_cards.py<br>tests/test_glossing.py |
| [ship-bridge](sections/ship-bridge.md) | Мостик | stamina/bridge.py<br>stamina/bridge_settings.py | нет (контекст и запросы к агентам) | tests/test_bridge.py<br>tests/test_bridge_settings.py |
| [ship-comm-screen](sections/ship-comm-screen.md) | «Эфир»: общий чат, комнаты, личные, окно переписки «✉» | stamina/comm_screen.py, comm_online.py, comm_mini.py, comm_net.py, comm_local.py | backend/app/api_comm.py, frontend/src/comm/ | tests/test_comm_net.py, tests/test_comm.py |
| [ship-voice](sections/ship-voice.md) | Голос | stamina/voice/ | нет (STT/TTS, микрофон) | tests/test_voice_engine.py<br>tests/test_stt.py<br>tests/test_tts.py<br>tests/test_mic.py |
| [ship-task-progress](sections/ship-task-progress.md) | Отслеживание задач | stamina/task_progress.py | нет (долгие операции с прогрессом) | tests/test_task_progress.py |
| [ship-roles](sections/ship-roles.md) | Роли пилота | stamina/roles.py | нет (RBAC, COMMANDER/OBSERVER/GUEST) | tests/test_roles.py |

## Пилот

| id | Раздел | Файлы десктопа | Веб-аналог | Тесты |
|---|--------|---------------|------------|-------|
| [pilot-entry](sections/pilot-entry.md) | Вход в Brücke | stamina/welcome.py<br>stamina/pilots.py<br>stamina/cockpit.py | frontend/, backend/ (выбор языка, ник) | tests/test_welcome.py<br>tests/test_pilots.py |
| [pilot-account](sections/pilot-account.md) | Аккаунт пилота | stamina/account_view.py<br>stamina/pilots.py | frontend/, backend/ (профиль, XP, рекорды) | tests/test_account_view.py<br>tests/test_pilots.py |
| [pilot-storage](sections/pilot-storage.md) | Хранилище | stamina/storage.py<br>stamina/session_storage.py | frontend/, backend/ (настройки, серии дней) | tests/test_storage.py |

## CLI тренажёры

| id | Раздел | Файлы десктопа | Веб-аналог | Тесты |
|---|--------|---------------|------------|-------|
| [trainer-cli-overview](sections/trainer-cli-overview.md) | Обзор CLI тренажёров | stamina/lounge/base.py<br>stamina/lounge/store.py<br>stamina/lounge/screen.py | frontend/src/lounge/, backend/app/api_lounge.py | tests/test_docker_sim.py<br>tests/test_docker_trainer_input.py<br>tests/test_terminal_trainers.py<br>tests/test_vim_trainer.py |
| [trainer-docker](sections/trainer_docker.md) | Docker тренажёр | stamina/lounge/docker_sim.py<br>stamina/lounge/docker_trainer.py<br>stamina/lounge/docker_ref_panel.py<br>stamina/lounge/docker_reference.py | frontend/src/lounge/TerminalTrainer.tsx; backend/app/lounge_sim/ | tests/test_docker_sim.py<br>tests/test_docker_trainer_input.py |
| [trainer-linux](sections/trainer_linux.md) | Linux тренажёр | stamina/lounge/terminal_sim.py<br>stamina/lounge/linux_trainer.py<br>stamina/lounge/linux_reference.py | frontend/src/lounge/TerminalTrainer.tsx; backend/app/lounge_sim/ | tests/test_terminal_trainers.py |
| [trainer-powershell](sections/trainer_powershell.md) | PowerShell тренажёр | stamina/lounge/powershell_trainer.py<br>stamina/lounge/powershell_reference.py | frontend/src/lounge/TerminalTrainer.tsx; backend/app/lounge_sim/ | tests/test_terminal_trainers.py |
| [trainer-vim](sections/trainer_vim.md) | VIM тренажёр | stamina/lounge/vim_trainer.py<br>stamina/lounge/vim_engine.py<br>stamina/lounge/vim_reference.py<br>stamina/lounge/vim_ref_panel.py<br>stamina/lounge/vim_cheatsheet.py<br>stamina/lounge/vim_course.py | frontend/src/lounge/vim/; `/api/lounge/trainers/vim/*` (содержание из общей БД) | tests/test_vim_trainer.py<br>tests/test_vim_course_integration.py |

## Терраформер

| id | Раздел | Файлы десктопа | Веб-аналог | Тесты |
|---|--------|---------------|------------|-------|
| [trainer-terra-strategy](sections/trainer-terra-strategy.md) | Стратегический слой | stamina/terraformer_strategy.py<br>stamina/terraformer_trainer.py | frontend/src/terraformer/isoEngine.ts (отдельная реализация) | tests/test_terraformer_strategy.py |
| [trainer-terra-trainer](sections/trainer-terra-trainer.md) | Игровой цикл | stamina/lounge/trainer.py<br>stamina/terraformer_trainer.py | frontend/src/terraformer/TerraformerStrategy.tsx | tests/test_terraformer_trainer.py |
| [trainer-terra-models](sections/trainer-terra-models.md) | Модели роботов | stamina/terraformer_models.py | frontend/src/terraformer/robots.ts<br>TerraformerBay.tsx | tests/test_terraformer_models.py |
| [trainer-terra-iso](sections/trainer-terra-iso.md) | Изометрический вид | stamina/lounge/iso.py<br>stamina/lounge/trainer.py | Canvas в frontend/src/terraformer/TerraformerStrategy.tsx | tests/test_terraformer_iso.py |

## Документация

| id | Раздел | Файлы десктопа | Веб-аналог | Тесты |
|---|--------|---------------|------------|-------|
| [docs-system](sections/docs-system.md) | Отсек «Документы» | stamina/docs*.py<br>stamina/mdlite.py | backend/app/api_docs.py<br>docs_files.py, docs_io.py, docs_shared/<br>frontend/src/docs/ | tests/test_docs*.py |
| [docs-schemes](sections/docs-schemes.md) | Блок-схемы и макеты сайтов | stamina/scheme_*.py<br>stamina/docs_scheme.py | backend/app/docs_shared/<br>frontend/src/docs/scheme/ | tests/test_scheme_*.py<br>tests/test_docs_scheme.py |
| [monkeytype](sections/monkeytype.md) | Интеграция Monkeytype | stamina/monkeytype.py | frontend/, backend/ (профиль, статистика) | tests/test_monkeytype.py |
| [zen-mode](sections/zen-mode.md) | Дзен-режим | stamina/zen.py<br>stamina/zen_engine.py | frontend/, backend/ (режим набора) | tests/test_zen.py |
| [text-processing](sections/text-processing.md) | Обработка текста | stamina/text_processing.py | frontend/, backend/ (нормализация, разбиение) | tests/test_text_processing.py |
| [prompt-box](sections/prompt-box.md) | Пульт набора | stamina/prompt_box.py | frontend/, backend/ (многослойный ввод) | tests/test_prompt_box.py |
| [missions](sections/missions.md) | Система миссий | stamina/missions.py | frontend/, backend/ (уроки, звания) | tests/test_missions.py |
| [suggest](sections/suggest.md) | Подсказчики | stamina/suggest.py | frontend/, backend/ (словарь, подсказки) | tests/test_suggest.py |

---

## Поиск по ключевым словам

- **Vim** → `trainer-vim`, `ship-lounge-vim`
- **Linux** → `trainer-linux`, `ship-lounge-terminal`
- **SQL, MongoDB, Python, Go, Pandas, ML, PyTorch, нейросети, алгоритмы, паттерны, SOLID, архитектура, HTML, CSS, JavaScript, курсы** → `ship-lounge-courses`
- **Docker** → `trainer-docker`, `ship-lounge-docker`
- **PowerShell** → `trainer-powershell`, `ship-lounge-terminal`
- **терраформер** → `trainer-terra-*`, `ship-lounge-terraformer`
- **грамматика** → `lang-grammar-ui`, `lang-hub-grammar`, `lang-en-grammar`, `lang-en-windows`
- **карточки** → `lang-en-books`, `lang-en-windows`, `ship-lounge-vim`
- **английский** → `lang-en-*`, `lang-en-windows`
- **обзор / наборы / сканер / миссии / проверка систем / склад карточек / из книги / отсеки / журнал** → `lang-en-windows`
- **иностранные языки** → `lang-hub-windows`, `lang-hub-main`; окна английского — `lang-en-windows`
- **радио**, **мобильное радио**, **проигрыватель**, **на телефон**, **QR-код** → `media-radio`
- **магазин**, **витрина**, **приложения**, **установка по QR-коду**, **прокрутка меню отсеков** → `ship-shop`
- **библиотека** → `media-reading`
- **скорочтение** → `media-speedread`
- **тренажёры скорочтения**, **указка**, **вспышка**, **Шульте** → `media-speedread-drills`
- **лобби** → `ship-lounge-*`
- **Орион** → `ship-orion-*`
- **заселить ИИ-агента**, **подписка ChatGPT / Claude**, **запасная модель**, **характер агента** → `ship-agent-wizard`
- **свой текст**, **из карточек слов**, **язык перевода** → `bridge-own-text`
- **мостик** → `ship-bridge`
- **мобильный модуль**, **обмен прогрессом** → `lang-mobile-module`
- **путь**, **уроки A1–C2** → `lang-path`
- **тренажёры**, **диктант**, **род и артикль**, **звуки**, **смысл фразы**, **повтор за диктором** → `lang-drills`
- **достижения** → `achievements`
- **задания**, **учитель**, **группа** → `homework`
- **чат** → `ship-ship-chat`
- **голос** → `ship-voice`
- **миссии** → `lang-en-windows`, `trainer-*`
- **i18n** → все секции
- **справка** → `help_texts/`
- **скины** → `core-themes`
- **документы**, **документация**, **Word**, **PDF** → `docs-system`
- **блок-схема**, **диаграмма**, **макет сайта** → `docs-schemes`
- **monkeytype** → `monkeytype`
- **монак** → `zen-mode`
- **suggest** → `text-processing`, `suggest`
- **bridge** → `ship-bridge`
- **zen** → `core-main`, `zen-mode`