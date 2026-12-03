# Handoff — карта десктопа (graphify)

Ветка: `agent/orion/graphify-refresh` (от `origin/master` 00c8e9d, после 3.9.29 и PR #83). Карта сверена с полным курсом Vim.  
Обновлено: 2026-12-03 23:05 Europe/Kiev  

### Commit-верификация для VIM
Следующие файлы обновлены согласно текущей реализации 55 уроков VIM (master `00c8e9d`, релиз 3.9.29, курс из PR #82):

1. `docs/graphify/sections/trainer_vim.md` — обновлён: 55 уроков вместо 12, 10 модулей, F2/F3, арена 16×8, песочница, i18n ключи, тесты.
2. `docs/graphify/sections/ship_lounge-vim.md` — полностью переписан с добавлением курса (30 уроков), экзамена, арены, F3 изоляции, 3437 i18n ключей.
3. `docs/graphify/index_parts/trainer_cli.md` — обновлена строка уроков: `55 (24 базовых + 30 курсовых + 1 экзамен)`.

---

## Где что

- Карта (WIP): `docs/graphify/` — узлы в `sections/`; часть ship-страниц ещё лежит в `docs/graphify/ship-*.md` (перенести в `sections/` при сборке индекса).
- Индекс-фрагменты: `docs/graphify/index_parts/` — lang_english, lang_hub, media, ship_lounge, ship_orion, trainer_cli, typing_docs. Нет `trainer_terra.md` (страницы терраформера есть, индекс m3b не сдал). Единых `NODE_INDEX.md`, `DESKTOP_MAP.md`, `README.md`, `COVERAGE.md` ещё нет — задача m1 после остальных зон.
- Свежий граф (не в git): `D:\tmp\st-graphify-scratch\graphify-out\` — `graphify update .` 2026-12-03 17:37 Europe/Kiev, 16412 узлов, 40435 рёбер, 614 сообществ, без LLM. Tracked `graphify-out/` в репо — от 2026-11-15 (commit 99282da3), руками не править.
- Правило для агентов уже в обеих ветках (см. ниже).
- `opencode.json` в рабочих копиях — временный, в git не класть.

## Готово

Правило «ПРАВИЛО №1 — сначала карта, потом код» в обоих репозиториях:

- **My_Stamina** `agent/orion/graphify-map`: AGENTS.md, CLAUDE.md, QWEN.md, GEMINI.md, CONVENTIONS.md, .aider.conf.yml, .clinerules/desktop-map.md, .kiro/steering/desktop-map.md, .cursor/rules/desktop-map.mdc (через `git add -f`, т.к. `.cursor/` в .gitignore), .github/copilot-instructions.md, указатель в .opencode/agents/context.md.
- **Wed_Star_Typing_Version** `agent/orion/graphify-map` (bb57218): те же файлы + правка .cursor/rules/desktop-web-port.mdc и указатель в docs/web/CURSOR_HANDOFF.md.

Карта (модели: в основном `freellmapi/nemotron-3-ultra-550b` и `freellmapi/auto`; OpenCode Go free-модели упёрлись в лимит):
- CLI-тренажёры: trainer_vim, trainer_linux, trainer_powershell, trainer_docker + индекс trainer_cli
- Терраформер: trainer-terra-iso, models, strategy, trainer (индекса trainer_terra нет)
- Английский: lang-en-overview, learning, books, grammar, progress + индекс lang_english
- Хаб языков: lang-hub-main, overview, grammar, vocab, settings, stats + индекс lang_hub
- Набор/документация: docs-system, monkeytype, zen-mode, text-processing, prompt-box, missions, suggest + индекс typing_docs
- Орион/агенты: ship-orion-core, screen, link, ship-chat, agent-dialog, agent-connect, bridge, comm-screen, roles, task-progress, voice + индекс ship_orion (файлы в docs/graphify/, не в sections/)
- Lounge: ship-lounge-docker, games, infra, terminal, terraformer, ship_lounge-vim + индекс ship_lounge
- Медиа: media-radio, idle, backgrounds, reading, speedread + индекс media

Быстрые аудиты i18n/dep при первом коммите правила: зелёные.

## В работе (21:03 Europe/Kiev)

- Черновики PR (не сливать): https://github.com/Teslyar75/My_Stamina/pull/83 и https://github.com/Teslyar75/Wed_Star_Typing_Version/pull/48
- Зона языков закрыта: добавлены lang-tr-translator, bilingual, textmap, lang-guide_content и индексы lang_grammar / lang_tr_tools / lang_guide_content.
- Пилоты: есть pilot-entry, account, storage; индекса pilot.md нет (m4d count=0).
- Собраны NODE_INDEX.md, DESKTOP_MAP.md, README.md, tools/graphify_map_check.py, COVERAGE.md, core-misc-files.md. ci_gate i18n/dep — зелёный.
- NODE_INDEX.md пересобран в единую таблицу «id → раздел → файлы десктопа → веб-аналог → тесты» плюс поиск по ключевым словам. Черновики PR: https://github.com/Teslyar75/My_Stamina/pull/83 и https://github.com/Teslyar75/Wed_Star_Typing_Version/pull/48
- Остаточные пробелы: в тексте индекса могут не совпасть имена trainer_vim.md / ship_lounge-vim.md (подчёркивание vs дефис); graphify_map_check.py всё ещё смотрит только верхний уровень stamina/*.py и содержит путь D:\\tmp\\st-graphify — править отдельным шагом. lang-hub-main.md модель урезала, откатил к прежней версии.

## Как обновлять карту (когда появится README — дублировать туда)

1. Не запускать `graphify update .` прямо в репозитории и не править `graphify-out/` руками.
2. В отдельной копии: `git archive HEAD` в папку, удалить `graphify-out` если попал, `graphify update .` (без LLM).
3. Сверить затронутые узлы, обновить строку commit в шапке.
4. Прогнать `python tools/graphify_map_check.py` (скрипт ещё не создан — задача m1).

## PR

Ещё не открыты. Открыть черновики по текущему WIP и не сливать.