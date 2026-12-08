# ship-lounge-docker — Docker тренажёр
> Карта по commit 2fe2496 (My_Stamina 3.9.26)
## Что это
Чистый симулятор Docker с оборажиями образов, контейнеров, портов, томов, сетей. Есть Tkinter-тренажёр с 8 миссиями, терминальным UI, подсказками, XP и режимом песочницы. Есть чистый Python-симулятор (без Tk) для unit-тестов: `docker_sim.py`. Интеграция в лобби через `screen.py` (сетка 3×2 и карточка «Док-станция»).

## Файлы десктопа
| Путь | Роль | Ключевые классы/функции | Строк |
|---|---|---|---|
| `stamina/lounge/docker_sim.py` | Чистый Python-симулятор: образы, контейнеры, порты, тома, сети, compose, build, prune, сериализация | `DockerSim`, `Image`, `Container`, `Network`, `Volume`, `simulate_build()`, `simulate_run()`, `from_dict`/`to_dict` | 800 |
| `stamina/lounge/docker_trainer.py` | Tkinter-тренажёр: 8 миссий, терминал, подсказки, XP, sandbox, F1 справка, сохранение прогресса | `DockerTrainer`, `8 миссий`, `store`, ключ `docker_trainer`, `build_tools()` | 500 |
| `stamina/lounge/docker_ref_panel.py` | Панель F2: темы слева, команды по центру с поиском, карточка справа, кнопки «→ В СТРОКУ» / «▶ ВЫПОЛНИТЬ» | `VrefPanel`, `PANEL_TITLE`, `SIM_HINT`, `REAL_HINT`, поиск команд | 150 |
| `stamina/lounge/docker_reference.py` | Учебник: 9 тем, 103 команды, поля cmd/desc/example/sim. Зелёным помечены команды из симулятора | `THEMES` (9 тем), `paint_title_flag("it")`, per-тема `theory` (3 тезиса), `blurb` | 400 |

## Точки входа
Открывается из лобби через кнопку «Док-станция» в сетке 3×2 (`screen.py`). Создаётся `DockerTrainer` → `_build_console()` → терминал с полем ввода. F2 переключает `docker_ref_panel`. Кнопка «▶ ВЫПОЛНИТЬ` выполняет команду из миссии, «→ В СТРОКУ» вставляет команду в поле. Sandbox mode (галка) отключает проверку миссий.

## Поведение
- Mодели образов: `ship/radio`, `busybox`, `alpine`, `nginx` и другие
- Контейнеры имеют имя, статус (running/exited), порты, тома, сети
- `docker run` парсер с обработкой detached-режима, ошибок дубликатов имён/портов, неизвестных образов
- compose-сервисы: `web`, `db`, `cache` и т.д.
- Missions 1-8 с проверкой по образу (Mission 1: `ship/radio`, раньше сравнивали с «ship_radio»/«radio» — исправлено)
- Sandbox mode: галка в третьей строке панели, `store.setting/set_setting`, `lounge.json → settings.backspace_edits`
- XP начисляется за выполнение миссий, режим песочницы позволяет тестировать команды без ограничений
- Gалка `backspace_edits`: при включении — стирает текст в поле ввода; при выключении — глобальное поведение не меняется
- `GameShell.tools_row` — вторая строка панели с `build_tools()` (build, run, stop, prune)
- i18n: 21 ключ добавлен во все 7 локалей + 2 ключа переименованы (миссия/приветствие F1/F2)

## Тексты и i18n
- Ключи в `stamina/i18n/*.json` (7 локалей): `ДОК-СТАНЦИЯ`, `BUILD`, `RUN`, `STOP`, `PRUNE`, `MISION · {0}`, `{0} · миссий: {1}`, приветствия тренажёра
- Внутренние строки: `PANEL_TITLE = _t("ДОК-СТАНЦИЯ")`, `SIM_HINT = _t("✓ работает в симуляторе")`, `REAL_HINT = _t("· только в настоящем Docker")`
- 21 ключ i18n добавлен во все 7 локалей
- `tools/i18n_check` — 2998/2998, ошибок 0

## Данные и ресурсы
- `DockerSim`pure Python: `ROBOTS`, `IMAGES`, `CONTAINERS`, `NETWORKS`, `VOLUMES` словари
- `from_dict`/`to_dict` для сериализации состояния песочницы
- `build_tools()`: build, run, stop, prune команды
- `store` — прогресс под ключом `docker_trainer`, ключ `backspace_edits`
- `ImageTk.PhotoImage` для текстур (использует `PIL`, сохраняет ссылки в `self._texture_photos`)
- `help_texts/docker_trainer.json` — 8 миссий, sandbox после миссии 8
- `models/` — Vosk-модели для ASR (аж английская `vosk-model-small-en-us-0.15`)

## Веб-аналог
В `D:\tmp\stw-graphify` веб-версия имеет `DockerScreen` с теми же миссиями 1-8. Web-версия использует `docker_sim.py` логику для симуляции, но Tk интерфейс заменён на веб-компоненты. Панель F2 переносится через общую структуру тем/команд. Ключевые различия: веб не имеет Tk-специфичных галок (backspace_edits),compose syntax несколько отличается.

## На что обратить внимание при порте
- `backspace_edits` галка: на вебе поведение поля ввода отличается, нужно адаптировать проверку ввода
- `sandbox mode`: сохранять возможность отключать проверку миссий
- `Mission 1`: проверка по образу `ship/radio` (было ошибкой сравнивать с `ship_radio`/`radio`)
- `build_tools()` кнопки: build, run, stop, prune — веб-версия должна иметь аналогичные действия
- `ImageTk.PhotoImage` с PIL: на вебе использовать HTML5 canvas или заменять на фоллбэк заливки
- `Vosker model`: английская модель `vosk-model-small-en-us-0.15` нужна для ASR, при переносе проверять наличие моделей для других языков

---
*Автоматически сгенерировано на основе кода stamina/lounge/ (25 файлов, ~13 тыс. строк)*