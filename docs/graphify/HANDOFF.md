# Актуальная передача — desktop и web Lounge

Эта передача отражает завершённую сверку desktop HEAD `084520a` (3.9.32) и web-правки Lounge.

## Сделано

- Обновлены Lounge-разделы карты и указатели `index_parts/`, `NODE_INDEX.md`; актуальный порядок desktop-карточек: Tetris, Snake, Breakout, Terraformer, VIM, Docker, Linux, PowerShell.
- Проверка покрытия исправлена: `python tools/graphify_map_check.py` теперь проверяет репозиторий рядом со скриптом; `--root` позволяет указать другой checkout. Результат: 122 из 122 корневых `stamina/*.py` отражены в sections, без пропусков.
- Web Lounge выровнен по числу и порядку карточек; добавлены Help/fullscreen controls, починена пауза VIM, Terraformer открывается из Lounge.
- Точечные web-проверки: 15 тестов прошли; `npm run build` завершился успешно. Lint и визуальная проверка desktop GUI не выполнялись.

## Оставшийся разрыв общей базы данных

- Уроки и справка VIM используют общий источник контента.
- Определения миссий и справки терминальных тренажёров остаются в backend-коде, а не в общей content-БД.
- Состояние стратегии Terraformer хранится в browser storage.

Это архитектурные остатки, а не расхождения карточек и общего вида. Изменения не коммичены и не развёрнуты; в обоих checkout до этой работы были посторонние незакоммиченные правки.

## Как продолжить обновление

1. Источник desktop — `D:\Star_Typing`, ярлык запускал `main.py`; не запускать `graphify update .` в рабочем checkout и не править `graphify-out/` вручную.
2. Для обновления графа использовать отдельную копию desktop commit, затем перенести проверенные описания в `docs/graphify/sections/`.
3. После изменений запускать `python tools/graphify_map_check.py`; для другой копии передавать `--root <repo>`.
4. Сохранять существующие незакоммиченные изменения; не коммитить и не публиковать без отдельной просьбы.

---

## Архив прежней передачи (2026-12-04)

Сведения ниже описывают состояние старой передачи и не заменяют актуальный статус выше.

Ветка продолжения: `agent/orion/graphify-hub-windows` (от свежего `origin/master` после PR #84).  
Обновлено: 2026-12-04 00:58 Europe/Kiev

## Состояние на тот момент

### Готово и слито в master

- Правило «сначала карта, потом код» и первая карта: My_Stamina PR #83 (`00c8e9d95890e5fc46238d469bdaeb9c8567ac4b`), Wed_Star_Typing_Version PR #48 (`16e05da6d6881515778c9bd06d576ef3aaa8703c`).
- Карта Vim (55 уроков, арена, песочница, F2/F3) и каталог окон «АНГЛИЙСКИЙ»: PR #84, обычный merge 2026-12-04 00:58 Europe/Kiev, https://github.com/Teslyar75/My_Stamina/pull/84
  - merge commit: `8dcd7c37b5f1e238a88f5595f134bd4910fce69e`
  - head ветки: `35cb71928469b802a38ff646d890aac8e5dae77a`
  - quality gate https://github.com/Teslyar75/My_Stamina/actions/runs/47217425015 — зелёный (Ubuntu 16m42s, Windows 27m18s, lint). Предыдущие красные прогоны Ubuntu были GUI-флейками, не docs.
- `python tools/graphify_map_check.py` — 0.
- Страницы Vim писала `freellmapi/auto`. Каталоги окон английского и хаба — по исходникам десктопа, не моделью.
- Не коммитить `_REFRESH_TASK.txt` и `opencode.json`. Tracked `graphify-out/` не трогать.

### Окна для 1:1 веба

- `docs/graphify/sections/lang-en-windows.md` — 11 вкладок **АНГЛИЙСКИЙ** (`EnglishScreen`): ОБЗОР, НАБОРЫ, СКАНЕР, МИССИИ, ПРОВЕРКА СИСТЕМ, СКЛАД КАРТОЧЕК, ИЗ КНИГИ, ОТСЕКИ, ЖУРНАЛ, НАСТРОЙКИ, ГРАММАТИКА.
- `docs/graphify/sections/lang-hub-windows.md` — сетка и 10 вкладок хаба **ИНОСТРАННЫЕ ЯЗЫКИ** (`LanguagesScreen`) для DE/FR/ES/IT: ОБЗОР, НАБОРЫ, МИССИИ, ЧТЕНИЕ, ПРОВЕРКА, СКЛАД, ИЗ КНИГИ (заглушка «Из книги (скоро)»), ЖУРНАЛ, НАСТРОЙКИ, ГРАММАТИКА. Карточка English из сетки открывает родной `EnglishScreen`.

### На тот момент оставалось

- Старые обзорные `lang-hub-*.md` и `lang-en-overview.md` / `lang-en-learning.md` ещё общие; для 1:1 веба сверять с `lang-hub-windows.md` и `lang-en-windows.md`.
- `graphify_map_check.py` по-прежнему поверхностный (верхний уровень `stamina/*.py`).

---

## История (кратко)

### Commit-верификация для VIM

Файлы по курсу Vim 55 уроков (master `00c8e9d`, релиз 3.9.29, курс из PR #82):

1. `docs/graphify/sections/trainer_vim.md` — 55 уроков, 10 модулей, F2/F3, арена 16×8, песочница, i18n, тесты.
2. `docs/graphify/sections/ship_lounge-vim.md` — курс (30 уроков), экзамен, арена, F3 изоляция.
3. `docs/graphify/index_parts/trainer_cli.md` — `55 (24 базовых + 30 курсовых + 1 экзамен)`.

## Как обновлять карту

1. Не запускать `graphify update .` прямо в репозитории и не править `graphify-out/` руками.
2. В отдельной копии: `git archive HEAD` в папку, удалить `graphify-out` если попал, `graphify update .` (без LLM).
3. Сверить затронутые узлы и обновить строки commit.
4. Проверить охват через `python tools/graphify_map_check.py` (теперь работает по репозиторию скрипта или переданному `--root`).
