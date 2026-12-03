# NODE_INDEX.md — Unified Node Index for Star Typing Desktop

> Generated from graphify_map_check.py at commit 2fe2496 (My_Stamina 3.9.26)
> 
> **Total nodes:** aggregated from all `index_parts/*.md` fragments + `core-misc-files.md`
> **Coverage:** see COVERAGE.md for percentages

## Index Fragments (alphabetical order)

Each fragment documents a category of the desktop application. See individual files for complete tables.

### `core.md` — Core module overview
- Point of entry, main screens, themes
- Includes: app launch, cockpit, screens, HUD, theme, monitors, zen mode

### `lang_english.md` — English module detailed
- 35 files in stamina/english/
- Nodes: lang-en-overview, lang-en-learning, lang-en-grammar, lang-en-books, lang-en-progress
- Progress keys: english_trainer / english_books

### `lang_hub.md` — Languages hub overview
- Main Foreign Languages screen, language grid, subpages
- 9 top-level folders + 15+ core/plugin files (~37 files)
- Covers all languages (en, de, es, fr, it) and plugins

### `lang_grammar.md` — Grammar module
- German, French, Italian, Spanish grammar pages
- Catalogs: GermanGrammarCatalog, ItalianGrammarCatalog, etc.
- GrammarPage engine with theory, exercises, traps

### `lang_guide_content.md` — Guide content
- Lesson structure, vocabulary extraction
- Grammar section cards with vocabulary display

### `lang_tr_tools.md` — Language tools
- Dictionary/word list tools for beginning of lessons

### `media.md` — Media resources
- Media files and resources

### `pilot.md` — Pilot/entry module
- Pilot entry screens, registration, account management

### `ship_lounge.md` — Ship lounge / lounge screen
- Lounge interface and related components

### `ship_orion.md` — Ship Orion / bridges
- Bridge between pilot and agents
- bridges.json with 68 "what you will learn / RU-UA → DE / trap" records

### `trainer_cli.md` — Trainer CLI
- CLI-based trainer interfaces

### `trainer_terra.md` — Terraformer trainer
- Terraformer strategy game trainer

### `typing_docs.md` — Typing docs
- Typing documentation and reference

### `core-misc-files.md` — Miscellaneous core files
- All stamina/*.py files on root level not in other categories
- 55 files covering: adapt, alt2_ui, avatars, backups, bilinguis_catalog, book_check, chat_md, clip_html, clipboard, comm, comm_hook, compose, deps, doc_translate, english_hook, guests, guide_settings, hotkeys, image_viewer, keynav, lab_data, lab_demo, lab_hook, laboratory, langdetect, languages_hook, launch_check, lounge_hook, mailer, marks, mt_panel, nav, ontop, orion_hook, owner_key, pdf_dialog, pilot_migrate, pilot_pin, pilot_screens, pilot_stats, radio_hook, safe_mode, screens, shot_editor, shots, sounds, speedread_hook, terraformer_bay, terraformer_hook, terraformer_render, tk_gc, tts_edge, typing_style, updater, wheel_router

---

## Unified Node List

| Node ID | Category | File Patterns | Description |
|---------|----------|---------------|-------------|
| `core-main` | Core | `stamina/app.py`, `stamina/cockpit.py`, `stamina/screen.py`... | Точка входа, главный цикл |
| `core-screens` | Core | `stamina/screen.py`, `stamina/nav_back.py`, `stamina/page_help.py`... | Экраны и навигация |
| `core-themes` | Core | `stamina/theme.py`, `stamina/themes/*.json`, `stamina/alt_ui.py`... | Темы и скины |
| `lang-en-overview` | English | `stamina/english/pages_main.py`... | Обзор, сканер |
| `lang-en-learning` | English | `stamina/english/tasks.py`... | Уроки, миссии |
| `lang-en-grammar` | English | `stamina/english/grammar/`... | Грамматика |
| `lang-en-books` | English | `stamina/english/pages_book.py`... | Книга, предложения |
| `lang-en-progress` | English | `stamina/english/progress.py`... | Уровни, XP |
| `lang-hub-main` | Languages | `stamina/languages/screen.py`... | Экран языков |
| `lang-hub-overview` | Languages | `stamina/languages/core/progress.py`... | Обзор, прогресс |
| `lang-hub-grammar` | Languages | `stamina/languages/grammar_page.py`... | Грамматика |
| `lang-hub-vocab` | Languages | `stamina/languages/words_page.py`... | Слова и vocab |
| `lang-hub-settings` | Languages | `stamina/languages/settings_page.py`... | Настройки |
| `lang-hub-stats` | Languages | `stamina/languages/monitors.py`... | Статистика |
| `lang-grammar-de` | Languages/DE | `stamina/languages/plugins/de/`... | Немецкая грамматика |
| `lang-grammar-fr` | Languages/FR | `stamina/languages/plugins/fr/`... | Французская грамматика |
| `lang-grammar-es` | Languages/ES | `stamina/languages/plugins/es/`... | Испанская грамматика |
| `lang-grammar-it` | Languages/IT | `stamina/languages/plugins/it/`... | Итальянская грамматика |
| `lang-vocab` | Languages | `stamina/languages/core/vocab.py`... | Словарь слов |
| `lang-progress` | Languages | `stamina/languages/core/progress.py`... | Прогресс по языкам |
| `lang-focus` | Languages | `stamina/languages/core/focus.py`... | Фокус-режим |
| `lang-scheduler` | Languages | `stamina/languages/core/scheduler.py`... | SM2 интервалы |
| `lang-tts-asr` | Languages | `stamina/languages/core/tts_asr.py`... | TTS + ASR |
| `lang-words-page` | Languages | `stamina/languages/words_page.py`... | Страница слов |
| `lang-reading` | Languages | `stamina/languages/reading_page.py`... | Чтение текстов |
| `lang-scanner` | Languages | `stamina/languages/scanner.py`... | Сканер слов |
| `lang-mic` | Languages | `stamina/languages/mic.py`... | Микрофон/Vosk |
| `lang-monitor` | Languages | `stamina/languages/core/monitors.py`... | Мониторы |
| `lang-registry` | Languages | `stamina/languages/core/registry.py`... | Реестр языков |
| `lang-encoding` | Languages | `stamina/languages/core/encoding.py`... | Кодировки |
| `lang-core-base` | Languages | `stamina/languages/core/base.py`... | Базовый контракт |
| `lang-core-json-vocab` | Languages | `stamina/languages/core/json_vocab.py`... | JSON vocab |
| `lang-core-cross-pairs` | Languages | `stamina/languages/core/cross_pairs.py`... | Детерминированное перемешивание |
| `core-misc` | Core (misc) | 55 files from core-misc-files.md | Прочие файлы stamina/ |

---

## Coverage Report

Refer to COVERAGE.md for detailed coverage metrics.

## How to Use This Index

1. **Find a node**: Use the table above to locate the node ID for a given module or feature
2. **Read the fragment**: See the corresponding `index_parts/*.md` file for detailed file lists and descriptions
3. **Check coverage**: Compare against COVERAGE.md to see what's documented vs. what's missing
4. **Map to web**: Use the web repo `D:\tmp\stw-graphify` to compare desktop vs. web architecture
5. **Run queries**: Use `graphify query` / `graphify explain` / `graphify path` with the fresh graph at `D:\tmp\st-graphify-scratch\graphify-out\graph.json`

## Related Files

- `docs/graphify/README.md` — Usage instructions and guidelines
- `docs/graphify/DESKTOP_MAP.md` — System-level desktop architecture map
- `tools/graphify_map_check.py` — Script that identified undocumented files
- `docs/graphify-sections/` — Per-section markdown documentation
- `D:\tmp\stw-graphify\` — Web version for comparison

---
*Generated automatically. Keep index_parts/ files in sync when adding new documentation.*