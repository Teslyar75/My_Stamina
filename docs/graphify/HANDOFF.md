# Handoff — карта десктопа (graphify)

Ветка: `agent/orion/graphify-refresh` (от `origin/master` `00c8e9d`, после 3.9.29 и PR #83).  
Обновлено: 2026-12-04 00:25 Europe/Kiev

## Статус сейчас

### Готово

- Правило «сначала карта, потом код» и первая карта: слиты My_Stamina PR #83 (`00c8e9d95890e5fc46238d469bdaeb9c8567ac4b`) и Wed_Star_Typing_Version PR #48 (`16e05da6d6881515778c9bd06d576ef3aaa8703c`).
- Карта Vim (55 уроков, арена, песочница, F2/F3) на этой ветке: `e358875`, `827adf3`, правки ссылок/шапки `144888d9cd974a160478388d0fb47275c6e80058`.
- PR в master: https://github.com/Teslyar75/My_Stamina/pull/84 — открыт, не слит (черновик снят).
- Локально на `144888d`: `python tools/graphify_map_check.py` — 0; `STAR_TYPING_SILENT=1 pytest tests/test_vim_trainer.py tests/test_vim_course_integration.py` — зелёные.
- Windows quality gate PR #84 — зелёный. Lint и «окно открывается» — зелёные.
- Модель, которая записала страницы Vim: `freellmapi/auto` (nemotron завис в цикле чтения, процесс снят). OpenCode Go free — лимит.
- Рабочая копия чистая относительно origin; не коммитить `_REFRESH_TASK.txt` и `opencode.json`.

### Окна «АНГЛИЙСКИЙ» / «Иностранные языки» (этот шаг)

Добавлен точный каталог для 1:1 переноса в веб: `docs/graphify/sections/lang-en-windows.md` (и строки в `NODE_INDEX.md`).

Это 11 вкладок отсека **АНГЛИЙСКИЙ** (`EnglishScreen`, `stamina/english/screen.py`): ОБЗОР, НАБОРЫ, СКАНЕР, МИССИИ, ПРОВЕРКА СИСТЕМ, СКЛАД КАРТОЧЕК, ИЗ КНИГИ, ОТСЕКИ, ЖУРНАЛ, НАСТРОЙКИ, ГРАММАТИКА. Для каждого окна: файл и функция, порядок блоков, подписи из кода. Хаб **ИНОСТРАННЫЕ ЯЗЫКИ** (`LanguagesScreen`) — отдельный экран, набор вкладок не совпадает (нет СКАНЕР/ОТСЕКИ, есть ЧТЕНИЕ).

Писалось по исходникам десктопа, не моделью.

### Не сливать #84, пока CI красный

Ubuntu `gate (ubuntu-24.04)` в quality-gate https://github.com/Teslyar75/My_Stamina/actions/runs/47202710925 снова красный — не из-за docs:

1. Сначала timeout `tests/test_scanner_lifecycle.py::test_scanner_wraplength_stays_bounded_on_open_and_resize`.
2. После rerun: падение воркера `tests/test_orion_agents_list.py::OrionScreenTest::test_activity_task_checkbox_closes_and_reopens`.
3. Третий rerun (job 144633754855): фокус-тесты Tk прошли, снова упал воркер — `tests/test_laboratory.py::LabCockpitTest::test_zone_in_menu_and_opens` (2175 passed, 17 skipped).

Это GUI-флейки Linux/Xvfb, как раньше на master. Windows зелёный. Обычный merge — только когда весь quality gate зелёный. Без force-push.

### Осталось

- Дожать точность остальных страниц `lang-hub-*` (окна хаба DE/ES/FR/IT: обзор, наборы, миссии, чтение, проверка, склад, из книги, журнал, настройки, грамматика), если веб будет портировать и их 1:1.
- Старые обзорные `lang-en-overview.md` / `lang-en-learning.md` и др. ещё содержат неточности (часть поправлена ссылкой на каталог); сверять веб с `lang-en-windows.md`.
- `graphify_map_check.py` по-прежнему поверхностный (верхний уровень `stamina/*.py`).
- Tracked `graphify-out/` в репо не трогать; свежий граф только в отдельной копии.
- После пуша этого шага CI на #84 перезапустится сам. Если Ubuntu снова красный на GUI-флейке — не сливать, сообщить.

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
3. Сверить затронутые узлы, обновить строку commit в шапке.
4. Прогнать `python tools/graphify_map_check.py`.
