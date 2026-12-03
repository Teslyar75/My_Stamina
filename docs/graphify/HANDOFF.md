# Handoff — карта десктопа (graphify)

Ветка: `agent/orion/graphify-map` (от `origin/master` 2fe2496, релиз 3.9.26)  
Обновлено: 2026-12-03 19:55 Europe/Kiev  
Задание 3 Сергея: полный аудит/карта десктопа + правило «сначала карта» для всех агентов в обоих репо. Не сливать, пока Сергей не скажет «Сливай».

## Где что

- Карта (WIP): `docs/graphify/` — страницы узлов в `sections/` и часть ship-страниц пока лежит прямо в `docs/graphify/*.md` (нужно перенести в `sections/` при сборке индекса).
- Индекс-фрагменты: `docs/graphify/index_parts/` (lang_english, ship_lounge, ship_orion, trainer_cli). Единого `NODE_INDEX.md`, `DESKTOP_MAP.md`, `README.md`, `COVERAGE.md` ещё нет — их собирает задача m1 после остальных зон.
- Свежий граф кода (не в git, не трогать `graphify-out/` в репо): `D:\tmp\st-graphify-scratch\graphify-out\` — построен `graphify update .` 2026-12-03 17:37, 16412 узлов, 40435 рёбер, 614 сообществ, без LLM. Старый tracked `graphify-out/` в репо — от 2026-11-15 (commit 99282da3, путь D:\My_New_Stamina), руками не править.
- Правило для агентов уже в обеих ветках (см. ниже).
- `opencode.json` в рабочих копиях — временный, в git не класть.

## Готово

Правило «ПРАВИЛО №1 — сначала карта, потом код» добавлено в оба репозитория, ветки запушены:

**My_Stamina** `agent/orion/graphify-map` (последний коммит см. `git log`):
AGENTS.md, CLAUDE.md, QWEN.md, GEMINI.md, CONVENTIONS.md, .aider.conf.yml, .clinerules/desktop-map.md, .kiro/steering/desktop-map.md, .cursor/rules/desktop-map.mdc (файл в .gitignore, добавлен через `git add -f`), .github/copilot-instructions.md, указатель в .opencode/agents/context.md (исходное содержимое сохранено).

**Wed_Star_Typing_Version** `agent/orion/graphify-map` (bb57218):
те же файлы + правка .cursor/rules/desktop-web-port.mdc и указатель в docs/web/CURSOR_HANDOFF.md.

Карта (фрагменты, модели FreeLLMAPI/nemotron-3-ultra-550b и auto):
- CLI-тренажёры: trainer_vim, trainer_linux, trainer_powershell, trainer_docker
- Терраформер: trainer-terra-iso, models, strategy, trainer (индекс trainer_terra ещё не сдан — m3b count=0, страницы есть)
- Английский: lang-en-overview, learning, books, grammar, progress + индекс lang_english
- Орион/агенты: ship-orion-core, screen, link, ship-chat, agent-dialog, agent-connect, bridge, comm-screen, roles, task-progress, voice + индекс ship_orion (файлы пока в docs/graphify/, не в sections/)
- Lounge: ship-lounge-docker, games, infra, terminal, terraformer, ship_lounge-vim + индекс ship_lounge

Быстрые аудиты i18n/dep по десктопу при первом коммите: зелёные.

## В работе (модели ещё пишут)

На 19:54 Europe/Kiev крутятся OpenCode (freellmapi/nemotron-3-ultra-550b):
- m2b — хаб «Иностранные языки» (lang_hub)
- m3c — документация / набор текста (typing_docs)
- m4c — медиа: радио, idle, библиотека, speedread (media)
m3b (терраформер, индекс) завершилась count=0, хотя 4 страницы уже лежат в sections/ — индексу `index_parts/trainer_terra.md` ещё нет.
Остались в очереди: m2c (грамматика/лексика/переводчик), m4d (пилоты), затем m1 (сборка NODE_INDEX, DESKTOP_MAP, README, graphify_map_check.py, покрытие всех .py).

## Как обновлять карту (когда README появится — дублировать туда)

1. Не запускать `graphify update .` прямо в репозитории и не править `graphify-out/` руками.
2. В отдельной копии: `git archive HEAD | tar -x -C <папка>`, удалить `graphify-out` если попал, `graphify update .` (без LLM).
3. Сверить затронутые узлы, обновить строку commit в шапке.
4. Прогнать `python tools/graphify_map_check.py` (скрипт ещё не создан — задача m1).

## PR

Ещё не открыты. Открыть, когда будет NODE_INDEX + README, либо открыть черновики по текущему WIP. Не сливать.