# ship-lounge-courses — Курсы и новое ядро тренажёров «Отдыха»
> Сверено по ветке `agent/claude/lounge-courses` (от `a95d0dc`, 3.9.39); карта создана 2026-12-25.

Узел описывает 14 курсов (SQL, MongoDB, Python, Go, Data Science, Machine Learning, нейросети, PyTorch, алгоритмы,
паттерны и SOLID, архитектура ПО, HTML, CSS, JavaScript; последние шесть — ветка `agent/claude/lounge-courses-cs`)
и общее ядро терминальных тренажёров. Где он расходится с `ship-lounge-terminal`, `ship-lounge-docker` и
`ship_lounge-vim`, верен этот узел.

## Файлы desktop

| Путь | Роль |
|---|---|
| `stamina/lounge/course_game.py` | `CourseGame(GameShell)`: список уроков, теория, вопросы, редактор, вывод, повторение, установка библиотек |
| `stamina/lounge/courses/loader.py` | Разбор текстов курсов; формат описан в docstring |
| `stamina/lounge/courses/content/*.md` | Содержание курсов: теория, вопросы, задания с эталоном и подсказками |
| `stamina/lounge/courses/checker.py` | Проверка ответов и кода, правила `%%require` / `%%forbid` |
| `stamina/lounge/courses/progress.py` | XP, цена подсказок, интервалы повторения 1/3/7/21/60 дней |
| `stamina/lounge/courses/sql_run.py` | SQLite в памяти с учебной базой; ATTACH запрещён, лимит 3 с |
| `stamina/lounge/courses/mongo_sim.py` | Язык mongosh поверх документов в памяти |
| `stamina/lounge/courses/go_interp.py`, `go_parse.py`, `go_run.py` | Подмножество Go: разбор, проверка типов, исполнение, горутины |
| `stamina/lounge/courses/py_harness.py` | Обвязка запуска Python (десктоп — процесс, веб — Pyodide) |
| `stamina/lounge/courses/py_run.py` | Только десктоп: отдельный процесс, лимит 20 с, `pip --target` в `course_libs` |
| `stamina/lounge/courses/web_harness.js` | Обвязка HTML, CSS и JS: вывод, ошибки, проверка, учебные `fetch` и `localStorage`; общая с вебом |
| `stamina/lounge/courses/web_run.py` | Только десктоп: Edge/Chrome без окна, сеть закрыта, лимит 20 с, снимок страницы |
| `stamina/lounge/terminal_game.py` | `TerminalTrainerGame` — общий класс Docker, Linux и PowerShell |
| `stamina/lounge/terminal_missions.py` | Миссии трёх тренажёров, `prepare` / `solved` / `reward` |
| `stamina/lounge/linux_sim.py`, `ps_sim.py`, `docker_sim.py` | Стенды с живым состоянием |
| `stamina/lounge/safe_regex.py` | Регулярные выражения пользователя без зависаний |
| `stamina/lounge/vim_course_c.py` | Уроки VIM 56–60 «Каждый день» |

## Поведение

- **Лобби**: после восьми прежних карточек — SQL, MongoDB, Python, Golang, Data Science, Machine Learning, нейронные сети, PyTorch.
- **Урок**: теория, затем задания трёх видов: вопрос с вариантами, короткий ответ, код. «Выполнить» (F5) просто запускает,
  «Проверить» (Ctrl+Enter) сверяет результат с эталоном. Засчитывается любой верный способ.
- **Подсказки** (F3) по одной, последней — решение. Награда ниже, задание вернётся на повторение завтра.
- **Черновики** сохраняются; «ЗАНОВО» возвращает исходный код задания и не стирает прогресс.
- **Миссии терминалов**: в условии нет готовой команды; `setup` готовит стенд, поэтому начать можно с любой; после решения — разбор.
- **Esc** ставит на паузу и продолжает; «ЗАНОВО» даёт чистый стенд той же миссии. Прежде оба стирали прогресс.
- **VIM**: `yyp`/`ddp` кладут строку отдельной строкой, `cw` не съедает пробел, цифры и пробел вводятся во вставке,
  точка повторяет изменение вместе с текстом, `10gg` идёт на строку 10. Есть повторение и счёт нажатий.

## Данные

`lounge.json` пилота: `courses.<id>` = `{items, drafts, lesson}`; `docker_trainer` / `linux_trainer` / `powershell_trainer` =
`{earned, mission, sandbox_state}` (прежние номера миссий переводятся через `legacy`); `vim_trainer` = `{completed, keys, review, lesson}`.
Библиотеки курсов — `%APPDATA%\Stamina\course_libs`, ставятся только по кнопке.

## Web-сверка

| Desktop | Web | Совпадение |
|---|---|---|
| `courses/*`, `content/*` | `backend/app/lounge_courses/` | Копия один в один: `backend/tools/sync_lounge.py --check` |
| `*_sim.py`, `terminal_missions.py`, `*_reference.py` | `backend/app/lounge_sim/` | То же |
| `course_game.py` | `frontend/src/lounge/courses/CoursePanel.tsx`, `backend/app/api_courses.py` | Поведение то же |
| `web_run.py` (браузер без окна) | `courses/webRunner.ts` (рамка `iframe sandbox`) | Обвязка одна; в вебе страница живая, на десктопе — снимок |
| `py_run.py` (процесс) | `courses/pythonWorker.js` (Pyodide) | Отличается: сервер не исполняет чужой Python |
| Код PyTorch | — | Отличается: в Pyodide нет `torch`; в вебе доступны теория и вопросы |
| `terminal_game.py` | `TerminalTrainer.tsx`, `lounge_sim/engine.py` | Подсказки, разбор, `setup`, переход к следующей миссии |
| `vim_trainer.py`, `vim_engine.py`, `vim_excmd.py` | `vim/session.ts`, `operations.ts` | 44 эталонных решения десктопа проходят в `desktop.parity.test.ts` |
| Повторение уроков VIM | — | В вебе пока нет |

## Тесты

`tests/test_courses.py`, `tests/test_course_limits.py`, `tests/test_terminal_trainers.py`, `tests/test_docker_trainer_input.py`,
`tests/test_vim_course_b.py`, `tests/test_vim_trainer.py`.

## Четыре части и «Мастерская»
> Сверено по ветке `agent/claude/book-voices-workshop` (от 3.9.49), 30.12.2026. Где раздел ниже расходится с текстом выше, верен этот.

| Десктоп | Роль | Сайт |
|---|---|---|
| `stamina/nav.py` — `LOUNGE_PARTS`, `COURSE_GROUPS`, `lounge_part` | части «Отдыха» и порядок карточек | `frontend/src/lounge/parts.ts` |
| `stamina/lounge/screen.py` — `show_part` | лобби по частям | `LoungePanel.tsx` |
| `stamina/lounge/project_game.py` | экран проекта, проверка папки ученика | `courses/ProjectStep.tsx` |
| `stamina/lounge/courses/project.py` | образцы, сверка, выдача | копия в `backend/app/lounge_courses/project.py` |
| `courses/content/player.md`, `courses/projects/player/` | уроки и файлы приложения | копия (`tools/sync_lounge.py`) |

Код уроки не повторяют, а вырезают из `projects/player`: `{{путь:10-40}}`. Обновить образец: `tools/build_player_project.py`.
Отличие сайта: папку ученика он не видит — файл вставляют для сверки, готовое скачивают архивом.
Тесты: `tests/test_player_project.py`, `tests/test_lounge_nav.py`.

## Курс «Сети» и справочник на телефон
> Сверено по ветке `agent/claude/courses-net` (от 3.9.52), 30.12.2026. Курсов теперь 15; где раздел расходится с текстом выше, верен этот.

| Десктоп | Роль | Сайт |
|---|---|---|
| `courses/content/networks.md` | 18 уроков, 26 практических заданий | копия (`tools/sync_lounge.py`) |
| `courses/net_lab.js` | учебная сеть: ARP, маршруты, TTL, NAT, iptables, DNS, DHCP, HTTP, TLS, VLAN и схема SVG | копия; отдаётся вместе с `web_harness.js` (`checker.web_harness`) |
| `lounge/course_game.py` — `_fit_scheme` | схема справа от редактора, снимок | живая страница под выводом (`course-live`), пакет движется |
| `courses/handbook/*.md` | статьи глубже, шпаргалки, словарики | не нужны: они внутри модуля |
| `tools/build_handbook.py` | теория курсов + статьи → данные приложения | — |
| `mobile_module/media/courses-module` | сборка справочника, одна на все версии | `frontend/public/courses-module` |
| `lounge/screen.py` — `handbook_bar` | «📘 СПРАВОЧНИК» и «📲 НА ТЕЛЕФОН», только в части «Курсы» | `LoungePanel.tsx` |

Язык курса — `net`, исполняется в браузере, как HTML и CSS. Схема сети задания — `%%page`; проверкам доступны `net.ping`, `net.tcp`, `net.http`, `net.resolve`, `net.ran`.
На телефоне только теория: абзацы про упражнения вырезает `build_handbook.py`, экзаменов там нет.
Тесты: `tests/test_courses.py` (`TestNet`), `tests/test_handbook.py`.
