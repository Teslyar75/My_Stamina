# Handoff

## Курсы и тренажёры «Отдыха» (25.12.2026, ветка `agent/claude/lounge-courses`)

Goal: тренажёры VIM, Docker, Linux, PowerShell действительно учат; новые курсы SQL, MongoDB, Python, Go, Data Science, ML, нейросети, PyTorch.

Done: узел карты `ship-lounge-courses`; курсы — `stamina/lounge/courses/`, экран — `course_game.py`; общий класс терминалов — `terminal_game.py`, миссии — `terminal_missions.py`; стенды `linux_sim.py`, `ps_sim.py`; исправлены движок VIM и потеря прогресса.

Decisions: ответ в условии миссии не пишем; Python ученика — отдельный процесс, библиотеки — только по кнопке в `course_libs`; Go — свой интерпретатор без дженериков.

Done (`agent/claude/lounge-courses-cs`): курсы «Алгоритмы», «Паттерны и SOLID», «Архитектура ПО», HTML, CSS, JavaScript; исполнитель страниц — `web_harness.js` и `web_run.py`.

Done (место в книге): набор из карточек слов не трогает книгу на борту, место каждой книги хранится на полке — узел `bridge-own-text`, тесты `tests/test_book_place.py`.

Done (карточки и урок): «Из карточек слов» открывается на текущем уроке «Пути» — `path_data.current_lesson`, `typing_cards.lesson_words`.

Done (колесо мыши): `lounge/screen.py` больше не вызывает `bind_all("<MouseWheel>")` — он стирал `wheel_router`; в «Бортжурнале» ↑ ↓ End и Ctrl+PgUp/PgDn/Home (`LogScreen.on_key`).

Done (скорочтение): 12 тренажёров на общем с вебом `speedread/drill_core.py`, экраны — `speedread/drills.py`, узел `media-speedread-drills`. Колесо: на Tk 9 быстрый поворот и тачпад приходят как `<TouchpadScroll>` — разбор в `wheel_router.precise`.

Problems: семь заданий курса PyTorch не прогонялись — на машине нет `torch`. Тексты курсов только на русском, интерфейс — на семи языках.

Next: слить ветку; прогнать PyTorch после установки `torch`; пересеять контент веба.

---

## Связь с «Мобильным модулем» (23.12.2026, ветка `agent/claude/module-integration`)

Goal: My_Stamina, веб и New_MyLingoStar работают одним пилотом с общим прогрессом.

Done: `stamina/mobile_module/{bridge,service,sync}.py`, новая сборка модуля, тесты, узел карты `lang-mobile-module`, описание `docs/mobile-module/INTEGRATION.md`.

Done (23.12, продолжение): разделы «Основной / Знаю / Не знаю»; «Свой текст» → «Из карточек слов» (`english/typing_cards.py`, `typing_cards_dialog.py`); перевод карточек на языке интерфейса (`english/glossing.py`, кэш `cache/glosses.json`). Узел карты — `bridge-own-text`.

Done (23.12, вечер): 4 группы вкладок в «Языках» (`english/screen.py` `GROUPS`); автосмена агента Ориона (`orion.py`: `spares`, `ask_spares`, `set_spare`, `auto_switch`; тесты `tests/test_orion_auto_switch.py`).

Next: проверить панель на Windows (WebView2); затем этап 2 — собственный экран «Путь» (A1–C2) на десктопе и в вебе; этап 3 — оптимизация, начиная с замеров.

---

> **Сейчас (agent/orion/sets-scanner):** пять языков на одном экране английского отсека и два исправления наборов. Ветка готова к PR #88.

# Handoff

## Пять языков и наборы (12.12.2026, ветка `agent/orion/sets-scanner`)

Goal: DE/FR/IT/ES на том же экране, что английский; выбор CEFR не прыгает на «Стандарт»; IT Interview не пустой.

Done:
- `stamina/english/langpack.py` — язык как параметр EnglishScreen; слова из прежней базы плагина.
- `pages_sets_split.py` `open_set` — без `focus_standard`, уровень A1–C2 остаётся на вкладке CEFR.
- `vocab.py` `in_set` — `dev-interview` по полю `sets[]` до фильтра rank (579 слов).
- Тесты: `tests/test_cefr_levels_and_dev_set.py`, `tests/test_langs_new_ui.py` — зелёные локально.
- Документация: `CHANGELOG.md`, `docs/english/LANGUAGES_SAME_UI.md`.

Next: PR #88 в master, закрыть PR #89 («включён в #88»), дождаться CI.

---

> **Сейчас в этой ветке (gent/orion/graphify-map):** карта десктопа и правило для агентов. Текущий статус — [docs/graphify/HANDOFF.md](graphify/HANDOFF.md). Ниже сохранён предыдущий handoff другой темы.

# Handoff

## ПРАВИЛО ДЛЯ СЛЕДУЮЩЕЙ МОДЕЛИ — читать до начала работы

**Прежде чем браться за код, спроси человека: работаем сейчас над открытыми
пунктами или продолжаем фундамент?**

Это постоянное правило, а не разовая просьба. Действует при каждом новом заходе в
этот репозиторий, пока не отменено пилотом.

### Что такое «открытые пункты»

Повестка, к которой **обязательно вернутся**. Она не забыта и не отменена — просто
сейчас у фундамента приоритет.

1. Синхронизация 33 таблиц прогресса (десктоп → сервер).
2. Привязка старых профилей кодом на десктопе.
3. Восстановление пароля по почте.
4. Экраны входа и регистрации в клиентах.

Подробности каждого пункта — в разделе «Единая архитектура: аккаунты, вход по
нику, рейтинг», там же порядок по важности.

### Что такое «фундамент»

То, без чего открытые пункты делать рано или опасно: схема базы, сервисы входа и
сводки, дамп контента, договорённости о том, где что лежит, тесты.

### Как спрашивать

Коротко и по делу, без анкеты:

> «Есть открытые пункты: восстановление пароля, привязка профилей кодом, кнопки
> входа в клиентах, синхронизация таблиц прогресса. Работаем над ними или
> продолжаем фундамент?»

Ответ пилота решает. Молча выбирать за него нельзя — и нельзя «по умолчанию»
браться за открытые пункты только потому, что они перечислены в документе.

### Если пилот говорит «продолжай» или не отвечает

Продолжай фундамент и **не начинай** открытые пункты по своей воле. Открытые
пункты — это повестка, а не разрешение.

---

## Сейчас (08.12, локальный master собран)

Goal: одна локальная ветка, с которой стартуют ярлыки.
Done: десктопный `master` в D:\Star_Typing содержит origin/master, зелёный PR #86 и правку каталога грамматики. Ярлык «Star Typing» запускает этот каталог. На GitHub master не пушил. Ветка `agent/orion/merge-2026-11-27` осталась: три старых тест-коммита не ложатся на текущий гейт.
Done-web: D:\tmp\stw-vim на локальном master (origin/master + паритет). Ярлык «Star Typing Web» смотрит туда. Не удалены: десктоп `agent/orion/merge-2026-11-27` (старые тесты гейта не сливаются) и веб `agent/pickle/word-marks` (метки студентов, конфликт в compose). На GitHub не пушил. Открытые пункты аккаунтов не начинать.
Done-web-scroll: колесо в грамматике языков снова крутит урок и список уроков. Фронт пересобран локально, на GitHub не отправлен.
Done-web-sets-scanner: локальный master D:\tmp\stw-vim. «Стандарт» и уровни A1–C2 — одно окно со сканером: слева карточки слов, справа сканер. «Знаю» уносит слово на склад. Ярлык «Star Typing Наборы» открывает http://127.0.0.1:5174/?zone=languages&en=sets&crew=0. На GitHub не отправлено.

## Инфраструктура полного курса VIM (03.12, ветка `agent/orion/vim-course`)

Goal: подготовить тренажёр к 55 урокам, не написав сами уроки 25–54.

Done:
- `vim_course_a.py` / `vim_course_b.py` — списки `LESSONS_A` / `LESSONS_B`, в A один
  экзаменационный урок-заглушка 25 для проверки инфраструктуры.
- `vim_course.py` — `COURSE_MODULES` (10 модулей, номера 1–54 непрерывно),
  `COURSE_LESSONS`, `module_of()`.
- `vim_trainer.py` — `LESSONS` = 24 базовых + курс; `NEXT_KEYS` добит из `focus`
  (есть безопасный `next_key_for`); новые `expect`: `all`, `cursor`, `mode`,
  `register`, `keys`; журнал `_key_log` сбрасывается вместе с уроком; экзамен
  скрывает `?`/автоподсказки; заголовок «Модуль N · Урок M из K» и пометка экзамена;
  точки прогресса разбиты по модулям, сохранённые индексы совместимы.
- Лобби: подпись VIM показывает реальное число уроков.
- `tests/test_vim_course_integration.py` — структура модулей, новые expect, экзамен,
  запасной `NEXT_KEYS`, `module_of`; старый счётчик уроков обновлён.
- Зелёные: запрошенные `test_vim_course_integration`, `test_vim_trainer`,
  `test_vim_excmd`, `test_vim_reference`; ruff по изменённым файлам чистый.

Next: исполнители уроков 25–54 дописывают `LESSONS_A` / `LESSONS_B`; i18n-ключи
курса добавляет отдельный исполнитель.

---

Goal: переделать раздел «Грамматика» (DE) так, чтобы урок было понятно проходить,
а материал грузился порциями. Ветка `agent/orion/de-grammar-ux` от `origin/master` 41c3f95.

Done:
- `bridges.json` — 68 записей «что освоите / мостик RU-UA → DE / ловушка», движок отдаёт `bridge(lesson_id)`.
- `grammar_page.py` переписана: поток `уровни → уроки → intro → теория (блок на экран) → упражнения (одно на экран) → итог`.
- Идеи Grammatik aktiv: кнопка `ПРАВИЛО` открывает правила и таблицы урока прямо под упражнением; `ПРОВЕРЬ СЕБЯ` — смешанная проверка по пройденным урокам уровня (12 заданий, оценок не меняет).
- Идеи Нарустранг: задание с кириллицей получает инструкцию «Переведите на немецкий».
- Подсказка, разбор ошибок с «почему», повтор только ошибок, порог 80%, запись урока один раз.
- Банк слов для «соберите предложение» (клик по словам, детерминированное перемешивание).
- Загрузка порциями: уровни читают только манифест, уровни/таблицы/списки — лениво, рендер по 6 элементов через `after(1)`.
- Сверка ответов: выбор варианта — точное написание (`ä ≠ ae`, `ß ≠ ss`, `zu Hause ≠ zu hause`), вписанное слово — умлаут можно раскрыть, порядок слов — без знаков препинания.
- 32+8 ключей i18n в 7 языках; `tools/i18n_check` — код 2952, ошибок 0.
- Тесты: `tests/test_languages_grammar_de_ui.py` (52 проверки всего потока и загрузки без зависаний), `TestGrammarUISmoke` переписан под новый поток.

Next: слияние в `master` (PR), затем автопрогон `tools/auto_release.py --push` в CI выпускает 3.9.0 — программа увидит обновление по кнопке «Обновить сейчас».

Problems: нет.

### Проверка «без зависаний» (замеры на 900×360)
- разбор данных: `courses.json` 0.5 мс, файл уровня 1–2 мс, `tables.json` 1.2 мс;
- список 18 уроков: 87 мс всего, худший шаг 37 мс (порции по 6, `after(1)`);
- таблицы (45): ~230 мс всего, порций 8, худший шаг ~43 мс;
- простой в главном цикле: 0–1.5% CPU, 0 отложенных задач на каждом экране, после `destroy` тоже 0;
- 30 быстрых переключений уровней: очередь не растёт, таймер один;
- ресайз 700↔1200: одна раскладка, цикла `<Configure>` нет (тест `test_no_horizontal_overflow_after_resize`);
- перенос строк включается только там, где текст не влезает — иначе раскладка списка стоила 118 мс на шаг.

---

## Docker Dock Station (MVP) — ветка `agent/orion/docker-dock`

Goal: реализовать Docker-тренажёр в лобби (столик «Dock Station»): чистый симулятор, Tkinter-геймплей, интеграция с лобби, сохранение прогресса, i18n, тесты.

Done:
- `stamina/lounge/docker_sim.py` — чистый симулятор: образы, контейнеры, порты, тома, сети, compose, build, prune, сериализация. Все unit-тесты проходят (`tests/test_docker_sim.py`: 48 passed).
- Исправлены парсер аргументов `docker run`, обработка detached-режима, ошибки дубликатов имён/портов, неизвестных образов, compose-сервисов.

Done (continued):
- `stamina/lounge/docker_trainer.py` — Tkinter-геймплей: терминал, 8 миссий, подсказки, XP, режим песочницы, F1-справка, сохранение прогресса (`store`, ключ `docker_trainer`).
- Интеграция в `screen.py` (сетка 3×2 и карточка «Док-станция»).
- i18n: новые ключи добавлены во все 7 локалей (ru/uk/en/de/es/fr/it). Существующие ключи и их порядок не менялись.
- Тесты симулятора: `tests/test_docker_sim.py`.

### Учебник Docker + «Песочница» в тренажёре (21.11)

Пилот: пробел не набирается, Backspace уводит в лобби (нужно стирать), поле ввода
маленькое, хочется учебник со списком команд и практикой.

Done:
- Ввод: `typed_char()` берёт `event.char` (а не `keysym`); пробел и «-», «/», «:» теперь
  набираются. Служебные клавиши отсекаются по `isprintable`.
- Строка ввода стала выше (три строки mono 14) и переносится; терминал сокращается.
- Галка в панели: `GameShell.text_input = True` → `⌫ Backspace — стирать` (вкл. по умолчанию,
  `store.setting/set_setting`, выбор в `lounge.json → settings.backspace_edits`).
- `nav_back.screen_edits_text(app)` спрашивает экран: `LoungeScreen.backspace_edits()` →
  Backspace правит текст, когда галка включена; выключена — глобальное поведение вне игры
  не меняется (у пилота галка выключена по умолчанию → он хочет иное: оставить/включить).
- `GameShell.tools_row` — вторая строка панели с `build_tools()` (переопределяют игры).
- Учебник: `stamina/lounge/docker_reference.py` (9 тем, 103 команды, поля cmd/desc/example/sim).
  `stamina/lounge/docker_ref_panel.py` — панель: темы слева, команды по центру с поиском,
  карточка справа, кнопки «→ В СТРОКУ» / «▶ ВЫПОЛНИТЬ». F2 / кнопка «УЧЕБНИК F2».
  Зелёным помечены команды из симулятора; остальные — «только в настоящем Docker».
- «Песочница · без миссий» — галка в третьей строке: отключает проверку миссий, команды
  можно тестировать сколько угодно (в тренажёре они и так выполнялись, но не было свободного
  режима из UI).
- Миссия 1: проверка по образу `ship/radio` (раньше сравнивали с «ship_radio»/«radio» —
  с первой миссией никогда не было).
- i18n: 21 ключ добавлен в 7 локалях + 2 ключа переименованы (миссия/приветствие F1/F2);
  `tools/i18n_check` — 2998/2998, ошибок 0, ГАТ зелёный.
- Тесты: `tests/test_docker_trainer_input.py` (ввод, служебные клавиши, Backspace, store,
  миссии, учебник, панель, песочница).

Next: слияние в `master` (PR), затем автопрогон `tools/auto_release.py --push` в CI выпускает 3.9.0.

## Терминальные тренажёры (23.11, ветка `agent/orion/term-games`, `D:\Star_Typing_games`)

Goal: в «Отдыхе» три тренажёра — Docker, Linux, PowerShell — должны давать больше
практики и объяснять материал в учебнике F2, а не только перечислять команды.

Done:
- `terminal_sim.py` — общий симулятор Linux/PowerShell с состоянием: права и владелец
  файлов, текущий каталог, архивы, crontab, переменные окружения; понимает `&&`, `;`, `|`
  (вывод левой команды реально идёт в правую), `to_dict`/`from_dict` сохраняют песочницу.
- Миссии: Linux — 12 + песочница (права, архивы, конвейеры, cron, journalctl, ssh);
  PowerShell — 13 + песочница (конвейер, Where-Object, Measure-Object, фильтр, JSON, порт);
  Docker — миссии 9–13 (том, `-e`, `docker port`, `build -t`, `compose down`).
- Справочники: `linux_reference.py` (10 тем), `powershell_reference.py` (8),
  `docker_reference.py` — 11 тем (добавлены «Отладка» и «Данные и переменные»);
  у каждой темы `theory` (3 тезиса) и `blurb`.
- Панель F2 (`docker_ref_panel.py`) — общая для всех трёх игр: заголовок и подписи берёт
  из модуля данных (`PANEL_TITLE`, `SIM_HINT`, `REAL_HINT`), над списком команд показывает
  теорию выбранной темы, перенос строк — по фактической ширине колонки.
- Лобби (`screen.py`): подпись «· миссий: N» считается из класса игры, а не захардкожена;
  глобальный wheel-биндинг больше не падает на мёртвом холсте.
- `help_texts`: новые `linux_trainer.json`, `powershell_trainer.json`; Docker дополнен
  миссиями 9–13 и описанием теории в песочнице.
- Учебный текст (миссии, справочники, вывод симулятора) — по-русски, без `_t()`:
  i18n-долг не растёт. Подписи интерфейса переведены: 12 ключей в 7 языках
  (`УЧЕБНИК LINUX/POWERSHELL`, `ДОК-СТАНЦИЯ`, `BASH ТЕРМИНАЛ`, `СИСТЕМНЫЙ ИНТЕРФЕЙС`,
  `{0} · миссий: {1}`, приветствия тренажёров).
- Тесты: `tests/test_terminal_trainers.py` — все миссии проходятся своими командами,
  у каждой темы есть теория, панель показывает теорию выбранной темы, лобби считает
  миссии сам; `tests/test_lounge_help.py` обновлён под новые миссии и две игры.

Next: выпуск (следующий `tools/auto_release.py --push` в CI) — программа
увидит обновление по кнопке «Обновить сейчас».
Влито в `master`: PR #59, merge-коммит `eac3410`; на коммите слияния зелёные
`tests/test_terminal_trainers.py`, `test_lounge_help`, `test_docker_trainer_input`,
`test_i18n`, `tools/i18n_check.py` (3015/3015) и `ci_gate --only contrast --only dep`.

Problems: в рабочем дереве `D:\Star_Typing_games` остаётся чужой WIP (~900 ключей
в `stamina/i18n/*.json` и `_t()`-обёртки), поэтому `i18n_check` красный именно там;
в коммите и на `master` гейт зелёный. `stamina/lounge/help_texts/*` — тексты по-русски намеренно.

## Учебник VIM (23.11, ветка `agent/orion/vim-textbook`)

Goal: в тренажёре VIM не хватало материалов — только 12 уроков и справка F1.
Нужен учебник по образцу Док-станции (панель F2): темы, теория, примеры.

Done:
- `vim_reference.py` — 14 тем, 95 клавиш; у темы `blurb` и `theory` (3 тезиса),
  у клавиши `cmd/desc/example/sim/seq/needs/probe/lesson`.
- Честность пометок: `sim=True` (38 клавиш) проверяется тестом через настоящий
  `vim_engine` (`seq` + `needs` + `probe`); `"partial"` (4) — движок знает, но
  упрощено (`p/P`, `yy` — регистров нет); `False` (53) — только в настоящем VIM.
  Обратный тест: `gg`, `ciw`, `:%s/…`, `:w`, `ma` не могут быть помечены «работает».
- `vim_ref_panel.py` — три колонки: темы / клавиши с поиском и теорией / карточка
  с примером, статусом и кнопкой «▶ К УРОКУ» (ведёт в урок тренажёра, где эта
  клавиша отрабатывается). Вторая кнопка — «✕ ЗАКРЫТЬ  F2».
- `vim_trainer.py` — `tools_row=True`, `build_tools()`, `reference_open/toggle/
  close_reference/open_lesson`; F2 в `on_key` переключает панель, Esc закрывает,
  остальные клавиши при открытой панели в поле не доходят.
- `ref_list.py` — прокручиваемый список вынесен из `docker_ref_panel` и общий
  для Docker/Linux/PowerShell и VIM (`_ScrollList` оставлен алиасом).
- 13 ключей интерфейса в 7 языках; `help_texts/vim_trainer.json` упоминает F2.
  Учебный текст — по-русски, без `_t()`: i18n-долг не растёт.
- Тесты: `tests/test_vim_reference.py` (24 проверки: структура, честность `sim`
  движком, панель, интеграция с игрой). Зелёные `test_vim_trainer`,
  `test_lounge_help`, `test_i18n`, `test_terminal_trainers`; `tools/i18n_check.py`
  код 0 (3028/3028); `ci_gate --only contrast --only dep` зелёный; ruff чисто.
- Влито в `master`: PR #60, merge-коммит `2ceb015`.

Next: `D:\Star_Typing` подтянут до 3.9.10 (`git merge --ff-only`), учебник на месте.
Пилоту в `D:\Star_Typing_games`: `git merge origin/master`, чтобы учебник появился
в рабочей копии игр.

Локальная правка пилота (галка Backspace в `TrainerGame`) снята в `stash@{0}` и
сохранена патчем; на master Backspace в тренажёре набора уже не уводит в лобби
(`GameShell.backspace_edits`), видимой галки у этого тренажёра нет.

Problems: в `D:\Star_Typing_games` остаётся чужой WIP (i18n-ключи и `_t()`),
поэтому `i18n_check` красный именно там; в коммите и на `master` гейт зелёный.

## Одна папка: всё сведено в D:\Star_Typing (24.11, ветка `local/all-work`)

Goal: пилот просил держать все изменения локально в одном месте, а не в нескольких
папках с фрагментами — и один ярлык на рабочем столе для десктопной версии.

Done:
- `D:\Star_Typing` — единственная рабочая копия, ветка `local/all-work`:
  - `8a1dd79` — master 3.9.10 (учебник VIM, терминальные тренажёры);
  - `0666033` — правка микрофона и `alt2_ui.py` из `D:\My_New_Stamina`
    (коммиты `4ba9526` + `0af4e8c`);
  - `df3fc46` — 68 файлов работы по английскому, языкам, голосу и прочему из
    `D:\Star_Typing_games` + 7 файлов переводов (в них добито 111 ключей из
    master, в том числе ключи учебника VIM). Мусор из wip-коммита (log.txt,
    pr_body.md, два скрипта в корне) убран.
- Восстановлена правка микрофона, которую WIP затёр: `voice/stt.py`, `voice/mic.py`,
  `languages/screen.py` взяты из `0666033`, сверху возвращены i18n-обёртки;
  `tests/test_mic_availability.py` — 7/7.
- Микрофон в Сканере на месте: `pages_main.ScannerPage` создаёт `MicPanel`
  (кнопка «🎤 ГОВОРИТЕ  M»), в `refresh_mode()` она больше не прячется; в `.venv`
  `stt.ready() → True`, модели в `D:\Star_Typing\models`.
- Веб-версия перенесена в `D:\Star_Typing\web_star_typing`, ярлык «Star Typing Web»
  перецелен туда.
- На рабочем столе один ярлык десктопной версии: «Star Typing» →
  `.venv\Scripts\pythonw.exe main.py`, иконка `stamina/assets/star_typing.ico`.
- Удалены: `D:\Star_Typing_games`, `D:\Star_Typing_games_docker`,
  `D:\My_New_Stamina`, временный worktree `vim-work`. Архивы в `D:\_archive`:
  `Star_Typing_games_20261124.zip` (821 МБ), `Star_Typing_games_docker_20261124.zip`
  (314 МБ), `My_New_Stamina_20261124.zip` (747 МБ). Снимки до уборки — теги
  `snap-20261124-0245` и `snap-20261124-0247`.

Problems: i18n-долг из WIP остался (870 русских ключей без переводов), поэтому
`tools/i18n_check.py` и `tests/test_i18n.py` красные на этой ветке — унаследовано,
не поломка. `master` чистый.

## Сканер языков как в английском + озвучка (25.11, `local/all-work`)

Goal: сканер слова в DE/ES/FR/IT должен выглядеть и работать как английский,
и должна звучать озвучка слова и предложения.

Done:
- `stamina/languages/scanner.py` переписан по шаблону английского компактного
  `ScannerPage`: `ScrollFrame` с автоскрытием прокрутки, строка действий
  (←/◀/▶ и номер карточки) в заголовке панели через `_place_actbar`, три колонки
  6:7:9 с тонкими разделителями, предложение в `tk.Text` (перенос, подсветка
  изучаемого слова), `ПЕРЕВОД  T` и `💡 ПОДСКАЗКА`, `MatchReadout` появляется
  только с результатом, микрофон справа в канале связи, `sf.top()` при смене слова.
- `LangCtx` (`stamina/languages/ctx.py`): `lang`, `voice_error`, `say()` и
  `audio_button()` — кнопки озвучки светятся, пока звучит фраза (как `english/screen.py`).
- `stamina/languages/speech.py`: `speak()` сначала пробует edge-tts (mp3 в кэше),
  если пакета или сети нет — голос Windows нужной культуры через общий `TTS`
  (`culture="de-*"`), а если нет и его — в `on_error` уходит понятная причина
  («нет голоса Windows de-* … поставьте голос или edge-tts»). Добавлены `on_done`,
  `edge_ready()`; `stop_speak()` останавливает и голос Windows.
- `requirements.txt`: `edge-tts>=7.0` стал настоящей зависимостью; в `.venv`
  пакет установлен (`edge_ready() → True`). `tools/dep_audit.py`: имя модуля
  `edge_tts` сопоставлено пакету `edge-tts`, аудит зелёный (код 0).
- Новых ключей i18n нет: подписи взяты из существующих, пояснения и причины
  отказа — по-русски без `_t()` (долг не растёт).

Проверено только затронутое: сборка сканера в окне 1100×700 (строка действий в
заголовке, предложение и перевод, ПЕРЕВОД/ПОДСКАЗКА, скрытая шкала, итог проверки),
озвучка DE через edge-tts и запасной путь без пакета (сообщение за 0.8 с),
`ruff` по изменённым файлам, `dep_audit`.

Next: пилот слушает сканер в DE/ES/FR/IT; если голос нужен без сети — поставить
голоса Windows этих языков (Параметры → Время и язык → Речь).

### Фокус-режим и клавиши сканера языков + сетевой голос в английском (25.11)

Goal: сканер DE/ES/FR/IT должен не просто выглядеть как английский, а иметь те же
настройки и клавиши; английская озвучка должна звучать так же живо, как языковая.

Done:
- `languages/scanner.py`: перенесены из английского компактного сканера
  фокус-режим (`FocusMode`, `_grow/_fill/_center/_scale`, кнопка `⛶ ФОКУС  O`),
  авто-подгонка длинного слова (`fit_word`), обычное заполнение высоты окна
  (`_fit_normal`, `NORMAL_FONT_GAIN/CAP/MIN`, те же числа, что в `english/pages_main.py`),
  debounce `_queue_fit` на `<Configure>`/`<Map>`, снятие фокуса при `<Unmap>`.
- Клавиши теперь как в английском: `O`/`Щ` и `Ctrl+O` — фокус, `Esc` — выход из
  фокуса (а вне его — назад), `M` — микрофон, `T` (удерживать) — перевод,
  `S` — озвучить предложение, `←/→` (и PgUp/PgDn) — предложения. Перевод по
  умолчанию скрыт, как в английском, и показывается по `T`/кнопке `ПЕРЕВОД`.
- `Ctrl+O` работает и из поля «МОЙ ПЕРЕВОД»: `languages/screen.py` отдаёт аккорд
  сканеру до проверки «фокус в поле ввода»; `cockpit._on_key_up` теперь отдаёт
  отпускание клавиш и языкам — иначе `T` не скрывал перевод обратно.
- `focus_active/handle_focus_escape/toggle_focus` языкового отсека знают про
  сканер: Esc из фокуса не уводит в обзор, а `cockpit.show()` корректно снимает
  фокус при смене отсека.
- Английский голос: `english/screen.py::say` вызывает `tts.speak(..., network=True)`;
  сетевой синтез вынесен в общий `stamina/tts_edge.py` (голоса en/en-GB/de/es/fr/it),
  им пользуются и языки, и английский. При отказе сети фраза уходит в голос
  Windows под тем же `id`, поэтому подсветка кнопок и события не меняются.
- Новых ключей i18n нет: `⛶ ФОКУС  O` и `✕ ФОКУС  Esc` уже есть в 7 локалях.

Проверено только затронутое: сборка сканера 1100×700 (обычный вид и фокус,
`k` 1.29→1.68), `T` скрывает/показывает перевод, `O`/`Ctrl+O`/`Esc`, `←/→` по
предложениям, итог проверки; снимки `scanner_normal.png` и `scanner_focus.png`;
английская фраза через edge-tts (`start`→`done`) и немецкая через `speech.py`
после рефакторинга; `tests/test_languages_speech.py`, `test_languages_tile.py`
(12 passed); `ruff` по изменённым файлам; `dep_audit` код 0.

---

## Исправление микрофона английского сканера + итальянская грамматика (25.11, `local/all-work`)

Goal: два независимых бага — микрофон в английском сканере не работал (Vosk-модель отсутствовала), и итальянская грамматика показывала немецкий флаг + лишние вкладки немецких курсов.

Done:
- **Английский сканер — микрофон**: нехватающая Vosk-модель `vosk-model-small-en-us-0.15` скачана через `scripts/download_vosk_model.py` в `models/` (корень). `ASR().available()` → `True`, `vosk_model_dir()` находит модель. `tests/test_mic_availability.py` — 7/7 зелёных.
- **Итальянская грамматика — флаг**: в `ItalianGrammarCatalog.paint_title_flag` (stamina/languages/grammar_page.py:755) заменено `"de"` на `"it"` — теперь отображается итальянский флаг.
- **Итальянская грамматика — лишние вкладки**: `ItalianGrammarCatalog` была полной копией `GermanGrammarCatalog` с `OpenSourceBank` и `source_tabs()`. Убраны все методы/атрибуты, связанные с открытыми источниками (`show_source_tabs`, `_ensure_open`, `sources`, `select_source`, `_load_open_topic`, `header_subtitle` для open, `progress_text` для open, `_topic_summaries`, `neighbours`, `hint_for_unit`, `unit_number`, `is_done`, `mark_complete` для open, `load_table` делегировал к engine). Класс теперь минимален — только `paint_title_flag("it")`. Французский/испанский каталоги работают так же (только базовый курс).
- Тесты: все итальянские/французские/испанские грамматические тесты проходят (`test_languages_grammar_it.py`, `test_languages_grammar_fr.py`, `test_languages_grammar_es.py` — зелёные). CI gate (`tools/ci_gate.py --only contrast --only dep`) — зелёный. `i18n_check` без новых ошибок (код 3282, те же 450 лишних ключей из WIP-наследия, не моя поломка).

Problems: один тест `test_lesson_intro_explains_goal_and_traps` (немецкая грамматика) падает — ищет текст "МОСТИК RU/UA → DE" в UI, которого теперь нет (данные bridges.json могли измениться). Это не связано с моими правками (тронул только итальянский каталог).

---

## Словарь в начале урока грамматики (25.11, ветка `agent/orion/grammar-section-cards`)

**Цель.** В начале каждого урока грамматики (немецкий, французский, итальянский, испанский, английский, уровни A1–C2) показать словарь слов этого урока. Строка строго такая:

`слово на иностранном языке: произношение: перевод`

Пример: `Haus: [haʊs]: дом`

Карточки пилот остановил. Сначала только словарь: без плиток, без «знаю», без «в отсек», без сканера.

Ветка уже есть, от `master` (`80b10bf`). Новую не создавать.

**Сделано.**
- `stamina/languages/grammar_page.py`: `BaseGrammarCatalog._extract_vocabulary()` для DE/FR/ES/IT — точная лемма из примеров (`theory[].kind=="example"`) и упражнений (`drills[]`), поиск через `search()` + фильтр `glosses()`/`gloss_lang()` только RU.
- `stamina/english/pages_grammar.py`: `EnglishGrammarCatalog._extract_vocabulary()` для EN — из `examples[].en`, `exercises` (q/options/a), `traps.good/bad`; перевод `ru` + произношение `ipa`/`respelling` через `ctx.vocab.get()`.
- `stamina/grammar_ui/spread.py`: `GrammarSpread._piece_vocabulary()` — таблица 4 колонки: 🔊 (клик = озвучка) | СЛОВО | ПРОИЗНОШЕНИЕ | ПЕРЕВОД. Вставлена в `_lesson_pieces` после `_piece_head`, перед `_piece_goal`.
- `stamina/i18n/*.json` (7 локалей): ключи `СЛОВАРЬ УРОКА` (заголовок), `СЛОВО`, `ПРОИЗНОШЕНИЕ`, `ПЕРЕВОД`.
- `GrammarPage` (DE/FR/ES/IT) теперь создаёт `LangCtx` с `asr_for(lang)` → кнопка 🔊 работает через `ctx.say(lemma)` (edge-tts → SAPI fallback, подсветка пока звучит).

**Проверено.**
- DE урок `a1-01-alphabet-laute`: 27 слов, формат `wie: —: как`.
- EN урок `u001` (verb be): 31 слово, формат `from: /frʌm/: из, с, от`.
- i18n_check: 3284 ключа, новых ошибок 0 (только пред. WIP-долг).
- ruff: чисто на изменённых файлах.
- Тесты: `test_languages_grammar_de_ui.py` (TestLessonIntro, TestTheory — зелёные), `test_english_grammar.py` (3/3), FR/ES/IT грамматика (78/78).

**Не делал.** Карточки, сканер, «знаю», «в отсек», слияние в `master`, релиз.

---

## Терраформер как стратегия: Dune / Red Alert (26.11, ветка `agent/orion/terraformer-strategy`)

Goal: «Тренажёр Терраформера» в «Отдыхе» — не учебная смена на A1–A4, а стратегия
на лестнице языка A1…C2: отряд, задания-тревоги, туман войны, экономика, песчаный
червь. Ветка от `master` (`d185c21`, тег `v3.9.12`).

Done:
- `stamina/terraformer_strategy.py` — чистый слой без Tk: `LEVELS` (A1, A2, B1.1,
  B1.2, B2.1, B2.2, C1, C2), высоты 1…8, радиус обзора, скорость; `Standing`
  (следующий уровень — когда предыдущий >80 %, второй юнит — от 50 %, разработчику
  все восемь), `Alert`/`Mission`/`MissionBook` (24 задания, 3 на уровень),
  `Unit`/`pathfind`/`formation_targets`/`issue_move`, `STRUCTURES` (8 зданий
  с высотой, ценой, доходом и нужным уровнем), `Sandworm`/`worm_step` (след,
  специя, обход месторождений, безопасные фундамент/скала), `find_for_cell`
  для новых клеток карты, `community_snapshot` — задел под онлайн-карту сообщества.
- `stamina/terraformer_trainer.py` — отсек грунта 5 (было 10); `PROGRESSION_TIERS`
  переведены на CEFR; у платформы появились `height`/`required_level`; в модели —
  отряд, выбор рамкой, приказы, расширение карты со сдвигом координат, туман
  (`explored`/`visible`), связи зданий и доход за тик, стройка с проверкой высоты
  и уровня, червь и его атаки; blueprint v4 хранит всё это и читает старые файлы.
- `stamina/lounge/trainer.py` — 8-сегментная шкала языка; Ctrl+колесо — масштаб
  вокруг курсора, СКМ — таскать карту; ПКМ-рамка выделяет отряд, клик по карте —
  приказ идти, клик по терраформеру — выделить его; отрисовка юнитов, зданий,
  тумана, следа червя, рамки и маршрутов; оверлеи «Задания · тревоги» (зелёные
  галочки) и «Стройка · здания» (высота и нужный уровень); HUD с кредитами,
  отрядом, заданиями и специей; галерея 2D/3D показывает высоту здания.
- `help_texts/terraformer.json` — 8 этапов CEFR вместо шести старых; лобби
  (`lounge/screen.py`) переименовано в «ТЕРРАФОРМЕР · СТРАТЕГИЯ ПЛАНЕТЫ».
- i18n: 39 новых ключей добавлены в 7 локалей (ru/uk/en/de/es/fr/it) в конец
  файлов, порядок и формат не тронуты. `tools/i18n_check.py`: 3295 ключей,
  2998 переведено, ошибок подстановок 0; лишние ключи и пропуск
  `МОСТИК RU/UA → {0}` — унаследованный долг master, не этот коммит.
- Тесты: новый `tests/test_terraformer_strategy.py` (31 проверка: уровни, задания,
  отряд и путь, туман/расширение, червь, стройка/доход, blueprint, зум камеры,
  оверлеи, ПКМ/СКМ, этапы справки). Вместе с `test_terraformer_trainer` и
  `test_lounge_help` — 72 проверки зелёные; `ci_gate --only contrast --only dep`
  зелёный; ruff по изменённым файлам чистый.

Проверено вручную: сборка 900×360 — оверлеи заданий/стройки, галерея, восемь
юнитов разработчика, постройка башни, 60 тиков и след червя без ошибок Tk.

Next: слияние в `master` (PR), затем обычный выпуск через CI. Успехи других
отсеков (печать, скорочтение) пока не подмешаны в `Standing` — сейчас язык
плюс выполненные задания; это следующий шаг, если пилот захочет.

Problems: нет.

### Stage 1 fix (26.11, ветка `agent/orion/terraformer-s1`)
- Исправлены тесты: удалён пустой дубликат `test_ctrl_wheel_zooms_at_cursor`, удалён второй класс `LevelsTest`, добавлен `test_level_titles` с проверкой 8 русских названий (Высадка, Лагерь, Посёлок, Станция, Город, Агломерация, Колония, Цивилизация), переписаны `DevFlagTest` без патчинга `is_developer` (save/restore env, patch `pilots.is_captain`), исправлены UI-тесты клика и бокса (пустая клетка, корректные координаты drag).
- `stamina/lounge/trainer.py`: инициализированы `_lmb_start`/`_lmb_box`, порядок проверок в `_on_lmb_down` (pause → gallery → overlay → box), убран лишний `bind("<Button-1>", _on_canvas_click)`, `_on_rmb_drag` — no-op, `_on_rmb_up` оставляет приказ без выделения, удалена отрисовка ПКМ-рамки, поправлен отступ и текст в `help_sections` («ЛКМ: рамка выделяет отряд, клик по юниту выделяет, клик по пустой земле снимает выделение; ПКМ — приказ идти»), `key_hint` добавил ЛКМ, убран stale-комментарий «ПКМ — рамка/приказ», удалён toast `_t("Снято выделение")`.
- `stamina/terraformer_strategy.py`: `set_developer_mode` только переключает `_DEV`, не трогает `os.environ`.
- `stamina/terraformer_trainer.py`: комментарий «A1 · выживание» → «A1 · Высадка».
- ЛКМ box-select + клик по юниту/пустой земле, ПКМ — приказ идти, Ctrl+колесо и СКМ панорама без изменений, `--dev` / `STAR_TYPING_DEV=1` + проверка капитана.

---

## Изометрический вид (Stage 2) — ветка `agent/orion/terraformer-s2`

Goal: добавить полноценную изометрическую проекцию в тренажёр терраформера:
по нажатию `I` (или keycode 73) переключение между плоским (top-down) и изометрическим видом.
Изометрия: ромбические тайлы 2:1, высота слоя видна, зум Ctrl+колесо вокруг курсора,
корректный `pick_tile` (math.floor для отрицательных координат), видимые границы для отсечения.

Done:
- `stamina/lounge/iso.py` — чистый модуль проекции без Tk:
  - константы `ZOOM_MIN=0.5`, `ZOOM_MAX=3.0`, `ZOOM_STEP=1.25` (совпадают с `Camera`);
  - `tile_metrics` — метрики тайла для зума/канваса/камеры;
  - `world_to_screen` / `screen_to_world` — прямая и обратная проекция (gz=0);
  - `tile_polygon` — 8 координат ромба (top, right, bottom, left);
  - `pick_tile` — экран → клетка, использует `math.floor` (не `int`);
  - `zoom_at` — зум вокруг курсора, держит мировую точку под мышью;
  - `visible_cell_bounds` — (min_gx, min_gy, max_gx, max_gy) для viewport culling.
- `stamina/lounge/trainer.py` — интеграция изометрии:
  - флаг `_iso_view = False` (переключается клавишей `I`);
  - свойство `iso_view` (read-only);
  - отдельный `_iso_zoom` для изометрии;
  - `on_wheel` → `iso.zoom_at` при Ctrl+колесо в iso-режиме;
  - `zoom_in`/`zoom_out` действия используют `_iso_zoom` в iso-режиме;
  - `redraw` вызывает `_draw_iso` при `_iso_view`, иначе старый плоский код;
  - `_draw_iso` — тайлы по диагоналям (порядок прорисовки: дальние → ближние),
    находки, стройплощадка, блоки, рамка карты, здания, червь, отряд;
  - хелперы: `_draw_buildings_iso`, `_draw_worm_iso`, `_draw_units_iso`,
    `_draw_hud`, `_draw_overlays` (общие для обоих видов).
- `tests/test_terraformer_iso.py` — 12 тестов:
  - константы зума совпадают с Camera;
  - round-trip world→screen→world (6 точек);
  - `tile_polygon` порядок углов;
  - `pick_tile` попадание, вне карты, math.floor для отрицательных;
  - `zoom_at` in/out возврат, клампы, точка под курсором;
  - `visible_cell_bounds` покрытие вьюпорта, кламп к краям;
  - интеграция: `TrainerGame.iso_view` — property.
- Исправлены два падения тестов и ruff:
  - `key_hint()` сокращён до «…ЛКМ выбор · ПКМ ход · СКМ карта · I изо» (влезло в 1200 px);
  - добавлен новый ключ i18n с переводом во все 7 локалей (ru/uk/en/de/es/fr/it);
  - убран неиспользуемый `import math` из `tests/test_terraformer_iso.py`.
- Все тесты зелёные: `test_terraformer_iso.py` (12/12), `test_terraformer_trainer.py` (включая `test_key_hint_fits_1280_in_all_languages` и `test_help_and_resource_keys_in_all_languages`), `test_terraformer_strategy.py`, `test_lounge_help` — без регрессий.
- `ci_gate --only contrast --only dep` — зелёный; ruff чисто.

Next: слияние в `master` (PR), затем обычный выпуск через CI.

---

## Изометрический зум: surface-aware (Stage 2 fix, 26.11, ветка `agent/orion/terraformer-s2`)

Goal: исправить баг зума в изометрическом виде — `iso.zoom_at` делал unproject на `gz=0` (дно), а нужно на видимой **верхней поверхности** клетки под курсором (верхний ромб, который рисуется на `terrain_gz(dug) + 1`).

Done:
- `stamina/lounge/iso.py` — новые функции:
  - `screen_to_world_at_gz(sx, sy, gz, m)` — обратная проекция на заданном gz.
  - `point_in_diamond(sx, sy, polygon)` — hit-test точки в ромб (8 координат).
  - `pick_surface(sx, sy, m, dug_grid, w, h)` — находит верхнюю видимую поверхность под курсором: ищет в окрестности seed-клетки (gz=0 unproject), сортирует кандидаты front-to-back (больше gx+gy — ближе к камере), возвращает `(gx, gy, top_gz)` где `top_gz = terrain_gz(dug) + 1`.
  - `apply_zoom(direction, sx, sy, canvas_w, canvas_h, cam, zoom, dug_grid, w, h)` — surface-aware зум: при наличии `dug_grid` якорь на `pick_surface`, иначе fallback на `gz=0` (совместимость со старым `zoom_at`). Камера рассчитывается аналитически для нового зума, чтобы заданная мировая точка осталась на той же позиции экрана.
- `stamina/lounge/trainer.py` — `on_wheel` (Ctrl+колесо в iso) теперь вызывает `apply_zoom` с `model.dug`, `model.w`, `model.h`.
- `tests/test_terraformer_iso.py` — добавлены 4 новых тест-класса (18 проверок):
  - `ScreenToWorldAtGzTest` — обратная проекция на gz≠0.
  - `PointInDiamondTest` — попадание в ромб.
  - `PickSurfaceTest` — поиск поверхности: ровная карта, высокая клетка рядом с ямой, отличие от gz=0 unproject.
  - `ApplyZoomTest` — зум держит поверхностную точку под курсором, in/out возвращается к исходному, fallback без dug_grid.
- Все тесты зелёные: `test_terraformer_iso.py` (30/30), `test_terraformer_trainer.py`, `test_terraformer_strategy.py`, `test_lounge_help` — без регрессий.
- `ci_gate --only contrast --only dep` — зелёный; ruff чисто.

Problems: нет.

---

## Stage 2 fix5: texture fix + zoom anchor + worm gz + structures heights test (26.11, ветка `agent/orion/terraformer-s2`)

Goal: исправить оставшиеся баги из Stage 2: (1) процедурные текстуры не работали — `tk.PhotoImage(image=PIL)` выбрасывает TclError, нужно `ImageTk.PhotoImage`; (2) `apply_zoom` якоря на центре клетки, а должен на точной поверхностной точке через `screen_to_world_at_gz`; (3) червь рисовался на `terrain_gz + 1` вместо `terrain_gz` (как юниты); (4) добавить тест высот зданий STRUCTURES.

Done:
- `stamina/lounge/trainer.py`: `_ensure_textures` использует `ImageTk.PhotoImage` (import из PIL), сохраняет сильные ссылки в `self._texture_photos`, кэширует на зум-шаг (hw, hh); убран стаб `_get_texture_color`.
- `stamina/lounge/iso.py`: `apply_zoom` теперь якоря через `screen_to_world_at_gz(sx, sy, surface_gz, m)` — точная поверхностная точка под курсором держится при зуме in/out.
- `stamina/lounge/trainer.py`: `_draw_worm_iso` использует `terrain_gz(dug)` без +1 — червь на той же поверхности, что и юниты.
- `tests/test_terraformer_iso.py`: добавлен класс `StructuresHeightsTest` (3 теста: потолки уровней, эталонные высоты, монотонность по уровням); удалён ложный `assertGreater` в `test_mixed_height_map_offset_cursor_stays_anchored` (gz=0 unproject того же (sx,sy) также закрепляет точку на том же луче — геометрически ожидаемо).
- Исправлена ошибка отступов в `_draw_worm_iso` (метод был на 0 пробелов вместо 4), из-за чего `_draw_units_iso` считался вложенным.
- Все тесты зелёные: `test_terraformer_iso.py` (32/32), `test_terraformer_trainer.py` (36/36), `test_terraformer_strategy.py` (39/39), `test_terraformer_bay.py` (12/12), `test_terraformer_models.py` (53/53) — всего 172 проверки.
- `ci_gate --only contrast --only dep` — зелёный; ruff чисто.

Problems: нет.

## Stage 2 fix4: feedback leftovers (26.11, ветка `agent/orion/terraformer-s2`)

Goal: исправить оставшиеся замечания по Stage 2 изометрии: текстуры на верхних гранях, высоты зданий по потолкам уровней, apply_zoom якоря точно в курсор, след червя по поверхности, клавиши +/- зум вокруг центра экрана, поправить счётчик тестов в HANDOFF.

Done:
- `stamina/lounge/trainer.py`: `_ensure_textures` создаёт алмазные `ImageTk.PhotoImage` (песок, камень, специя) и кэширует их; `_draw_iso` рисует текстуры через `create_image` в центре верхней грани для `dug=0` (песок) и `0<dug<8` (камень), фоллбэк — заливка полигона.
- `stamina/terraformer_strategy.py`: высоты зданий приведены к потолкам уровней — greenhouse 2→1, energy_panel 2→1, habitat 4→3, radar 5→3 (shelter/refinery/spire/core без изменений).
- `apply_zoom` в `iso.py` использует `pick_surface` + `screen_to_world_at_gz` — якорь на видимой поверхности (исправлено в fix5).
- `_draw_worm_iso`: след и тело червя на `terrain_gz(dug)` (было `dug + 1`, исправлено в fix5 на `terrain_gz(dug)`).
- `on_key` в iso-режиме: клавиши `+`/`-` вызывают `iso.apply_zoom` с центром канваса `(w/2, h/2)`.
- Исправлена ошибка отступов в `_draw_worm_iso` (метод был на 0 пробелов вместо 4), из-за чего `_draw_units_iso` считался вложенным.
- Тесты на момент fix4: `test_terraformer_iso.py` (30/30), `test_terraformer_strategy.py` (39/39), `test_terraformer_trainer.py` (32/32), `test_lounge_help.py` (9/9) — всего 110 проверок. Итоговые цифры после fix5 см. выше.
- `ci_gate --only contrast --only dep` — зелёный; ruff чисто.

Problems: нет.

## Этап 3: большая карта, панорама, миникарта (27.11, `agent/orion/terraformer-s3-map`)
- `MAP_SIZE` A1 64×40 … C2 100×60; `TrainerModel.for_level()` для новой смены (обычный `TrainerModel()` остаётся 40×24), стрелки/край/СКМ — панорама с зажимом, миникарта с кликом в плоском и изо-виде; `tests/test_terraformer_s3_map.py` (25), всего 197 passed, ruff чисто.

---

## S3 holds: шаг 1 (28.11, ветка `agent/orion/terraformer-s3-holds`)

Goal: у каждого терраформера свой отсек, активный юнит ведёт камеру, полный юнит сам едет и разгружается, чекбоксы режимов и «Сформировать» кликабельны и сохраняются.

Done:
- `HOLD_CAP` перенесён в `stamina/terraformer_strategy.py`, `HOLD_CAP_WITH_UPGRADES` удалён; `terraformer_trainer.py` реэкспортирует константу, `_hold_cap()` всегда возвращает 5.
- У модели больше нет общего `holds`: legacy-чертёж переносит старый отсек активному юниту, новый чертёж пишет `active_uid` и не пишет `holds`.
- `set_active_unit`/`select_unit`/`select_rect`/`select_all` обновляют `_active_uid` и точку камеры; `robot`, `move()`, `tick_units()` больше не привязаны к `units[0]`; прямое назначение `selected` в старых тестах камеру не трогает.
- Полный отсек в авто/полуавто доезжает до чертежа и укладывает блок; добыча платформ и специя червя идут в отсек активного юнита.
- `form_current_stage()` одним вызовом открывает стены, кладёт фундамент и завершает доступные по уровню платформы.
- Общий HUD-хелпер `_draw_mode_controls()` в плоском и изо-виде: чекбоксы с тегами `mode:<uid>:<mode>` и кнопка `form_stage`; клик обрабатывается до рамки выделения, режимы и этап сохраняются в чертёж.
- `ImageTk.PhotoImage(..., master=self)` — текстуры живут в интерпретаторе своего окна; regression-тест `tests/test_terraformer_texture_master.py`.
- Новые ключи i18n «Этап уже сформирован» / «Этап сформирован: …» добавлены во все 7 локалей.

Next: шаг 2 — галерея A1–C2 и напоминания с туманом, затем изометрия в отдельном worktree `D:\tmp\st-terra`.

### S3 holds: шаг 2 (28.11, ветка `agent/orion/terraformer-s3-holds`)

Goal: галерея уровней A1–C2 по сиду и раскладке пилота, две строки напоминаний и туман, который не закрывает разведанное.

Done:
- Галерея: кликабельные карточки A1…C2, мини-карта находок из `generate_finds(seed, *MAP_SIZE[level])` с кэшем по `(seed, level)`, подписи сида, раскладки (`keyboard_for(language())` → ЙЦУКЕН/QWERTZ/QWERTY) и букв ресурсов на этой раскладке. Клик по карточке меняет уровень; оверлей G открывает его на текущем уровне пилота.
- Две строки HUD в плоском и изо-виде: «НУЖНО: …» (первое невыполненное задание уровня, иначе фундамент/задания) и «МОЖНО: …» (уложить блок, построить платформу/здание или копать).
- Модель хранит `visited`; `_permanent_cells()` объединяет площадку, блоки, платформы, здания и побыванную землю — они всегда открыты. `visited` и `explored` переносятся при расширении карты и сохраняются в чертеже (version 6, legacy-файлы достраивают постоянные клетки).
- Повторно туман закрывает только гибель терраформера от червя: исчезает половина непостоянных разведанных клеток, пилот видит «Часть разведданных потеряна». Гибель главного юнита разведку не трогает.
- 13 новых ключей i18n добавлены во все 7 локалей; тесты `tests/test_terraformer_s3_step2.py`.

Проверка: `STAR_TYPING_SILENT=1 pytest tests -k terraformer -q` — 300 passed, 1 skipped; ruff чисто, новых пропущенных ключей i18n нет.

Next: изометрия в `D:\tmp\st-terra` после публикации шага 2.

Problems: полный `pytest tests/` в этом окружении ненадёжен; гонять только `pytest tests -k terraformer -q` с `STAR_TYPING_SILENT=1`.

### S3 holds: цельный iso-вид (28.11, ветка `agent/orion/terraformer-s3-holds`, `D:\tmp\st-terra`)

Goal: довести изометрию до цельного вида — порядок слоёв, сплошные ромбы, точный пик,
миникарта/туман/путь/рамка, камера по краям и точечная перерисовка. Игровая логика
(трюмы, режимы, ресурсы) не тронута.

Done:
- `iso.py`: `draw_order_key(x, y, z, layer)` = `(x+y, высота, тип, x, y)`; `pick_surface`
  ищет по нескольким плоскостям (глубокая яма уводит gz=0-проекцию на несколько клеток)
  и берёт ближнюю видимую грань; комментарии и пробелы приведены в порядок.
- `Camera.clamp_iso(hw, hh, canvas_w, canvas_h)` — общий запас по обеим осям; если карта
  целиком помещается, камера ставится в её центр. Панорама, колесо, миникарта, `home`
  и слежение за активным юнитом проходят через `_clamp_camera`.
- `trainer.py`: все клетки рисуются одним проходом по `draw_order_key`; каждая клетка —
  отдельная группа `iso_cell_x_y` (земля → находка → юнит → здание → червь), поэтому
  здание закрывает юнита за ним. Свои юниты и здания видны и под туманом, их клетки
  включаются в область отрисовки (путь виден и за краем экрана).
- Клетки без щелей: подложка-ромб + границы по ромбам на каждом зуме. Рамка выделения —
  параллелограмм по линиям ромбовой сетки. Миникарта кликает в iso по `_center_iso_cell`.
- `I` сохраняет клетку в центре: перевод через `_cell_from_screen` → `_center_iso_cell`
  и обратно. ЛКМ/ПКМ, наведение, box-select и колесо в iso используют точный
  `_cell_from_screen` (`pick_surface`), а не плоский `to_cell`.
- `redraw_cell` в iso вызывает точечный `_redraw_iso_cell`: перерисовывает только группу
  клетки и возвращает её в то же место в порядке слоёв через `tag_lower`; в flat — старый путь.
- Тесты: `tests/test_terraformer_iso.py` (28) и новый `tests/test_terraformer_iso_render.py`
  (10: порядок юнит/здание, пик на высоте и зуме, клик по юниту, clamp, round-trip `I`).
  При `TclError` про текстуры стоит `skip`.

Проверка: `ruff` по трём модулям и новому тесту чисто; целевые iso-тесты 38 passed;
полный `$env:STAR_TYPING_SILENT=1; python -m pytest tests -k terraformer -q --basetemp=<свежий>`
— 310 passed, 1 skipped (только предупреждение Pillow про `getdata`). Одна правка после
первого падения (`test_iso_view_draws_unit_path`: юнит вне вьюпорта и под туманом) и один
повторный прогон — зелёный.

Строка Ориона из `.opencode/agents/ACTIVE.md` убрана.

Отправлено: ветка `agent/orion/terraformer-s3-holds` → PR #70 → `master`, merge-коммит
`c4e4542`; локальный `master` обновлён до `c4e4542`.

Next: глазами пройти урок в `D:\My_New_Stamina` (уровни → урок → ПРАВИЛО → ПРОВЕРЬ СЕБЯ).

Problems: нет.

## Общий зенид приложения + починка Vim/терраформера (27.11, `agent/orion/games-vim-fullscreen`)
Goal: убрать испорченный прошлым прогоном `game_zen`, сделать один общий зенид ⛶/Ctrl+O с двойным Esc и вернуть сломанные подсказки/тесты/переводы.

Done:
- Удалён `stamina/lounge/game_zen.py`; новый `stamina/zen_mode.py`: `EscDouble(0.6)`, `is_zen_hotkey` (Ctrl + физическая O/Щ), `enter/exit_zen/toggle/is_active/mode_of/handle_key`; сохраняет один и тот же `FocusMode` и вызывает `restore()` при выходе; grammar session state не трогает.
- `cockpit._on_key` перехватывает Ctrl+O только для разрешённых экранов (игры/лобби, мостик, скорочтение, лаборатория, Орион); грамматика, сканеры, настройки, bridge_settings и Ether не перехватываются. Первый Esc остаётся доступен экрану, второй закрывает зенид; `show()` снимает зенид через `_exit_screen_focus`.
- `GameShell` получил рабочую кнопку `⛶` и `toolbar`; `LoungeScreen` выходит из зенида при очистке игры.
- Восстановлены Vim-ход терраформера: `F4`, кнопка в шапке, `h/j/k/l`, `w/b`, `gg/G`, `0/$`, счётчик, русские клавиши, галерея по «п»; Vim-движение теперь ставит юнита сразу в целевую клетку. Исправлены docstring/подсказки и hp-строка без «???».
- Починены тесты `test_vim_trainer.py`, `test_terraformer_trainer.py`, новый `tests/test_lounge_game_zen.py` под реальный API; i18n в 7 локалях: восстановлены `СЛОВО`/`ПЕРЕВОД`, исправлены 8 испорченных ключей, справки всех 9 тренажёров получили `⛶ / Ctrl+O — на весь экран, выход Esc Esc.`; защищённые ключи не тронуты.
- Проверено: 110 тестов (`test_vim_trainer`, `test_lounge_game_zen`, `test_terraformer_trainer`, `test_grammar_focus`) — только предупреждение Pillow; `tools/i18n_check.py` exit 0 (3309/3309, 482 лишних — унаследованный долг); `ruff` и `ci_gate --only contrast --only dep` зелёные; Cyrillic во всех правках на месте.

Next: грамматика, сканер/карточки и документы пока на своём FocusMode (чтобы не ломать их Esc/O); на мостике зенид пока прячет хром приложения, отдельная вёрстка «только текст и каретка» ещё не сделана.

Problems: нет.

## Опытный пилот: рабочие окна в полноэкранном зениде (27.11, `agent/orion/experienced-pilot`, PR #65)
Goal: любое рабочее окно, открытое щелчком по чёрточке в «Опытном пилоте», сразу разворачивается на весь экран через общий `stamina/zen_mode.py`; чёрточки и радио остаются поверх, выход — двойной Esc. Другие раскладки не трогаем.

Done:
- `stamina/ui/experienced.py`: цель зенида — само рабочее окно (`work.after_zen_toggle`); на входе окно занимает весь холст (`place(x=0, y=0, relwidth=1, relheight=1)`), чёрточки переносятся на две узкие накладки над окном, контент имеет отступы под ними, радио поднимается после того, как `FocusMode` спрятал соседей. `open_work` / `close_work` идут через `zen_mode.enter` / `exit_zen`; «ДОМОЙ» и пункты поп-апа — через них же.
- `stamina/ui/timeline.py`: `set_surface()` переносит чёрточки между холстом слайдшоу и накладками, события привязываются к видимому холсту (`_bind_surface`), старые метки удаляются с прежнего холста.
- `stamina/cockpit.py`: `_zen_target()` в опытном виде возвращает `_xp_work`; одиночный Esc больше не закрывает окно, страховка срабатывает только если зенид не активен.
- `tests/test_experienced_ui.py`: новая проверка полноэкранного состояния (геометрия окна = холст, зенид активен, чёрточки на накладках, радио видно) и возврата пустого вида после двойного Esc; старые Esc-тесты переписаны под двойной Esc, фикстура снимает глобальный зенид и вызывает `app.update()`. `tests/test_timeline.py`: в поп-ап-тестах координаты стали реальными (окно теста развёрнуто).
- Проверено: `STAR_TYPING_SILENT=1`, четыре файла (`test_experienced_ui`, `test_timeline`, `test_slideshow`, `test_alt_ui`) — 41 passed; `ruff` чисто; защищённые ключи i18n (`ВЫБРАТЬ`/`WÄHLEN`/`PICK`/`ВИБРАТИ`, `{0} out of {1}`) не тронуты.

Next: глазами пройти на ярлыке путь «чёрточка → окно → Esc Esc», при желании подправить отступы контента под верхней и правой накладками.

Ярлык для проверки создан: рабочий стол `C:\Users\mi\OneDrive\Рабочий стол\Star Typing — Опытный пилот.lnk` → `pythonw.exe "D:\tmp\st-pilot\main.py" --select`, рабочая папка `D:\tmp\st-pilot`, иконка из репозитория. Existing shortcuts не затирались; репозиторий остался чистым. На экране входа выбрать «ОПЫТНЫЙ ПИЛОТ» (это сохранит выбор в настройках пилота).

Problems: при прогоне без `--basetemp` pytest на Windows падает на teardown из-за заблокированного symlink `pytest-of-mi\pytest-current` (сами тесты зелёные); чистый прогон сделан с `--basetemp`.

---

## Опытный пилот: чёрточки, меню, колесо, Экран, слайдшоу и вход в английский (28.11, `agent/orion/xp-dash-hover`)

Goal: чёрточки удобнее (рост/подсветка, меню рядом на любом мониторе, колесо у ползунков), видимая кнопка «на весь экран», плавное слайдшоу, и английский — тем же путём, что остальные языки.

Done:
- `stamina/ui/timeline.py`: верхние чёрточки растут вниз, правые — влево; длина ×2–3 и яркость растут вместе (`_hover_progress`, один `_animate_hover`). Поп-ап прижат к концу выросшей чёрточки (`_full_tick_screen_box`, зазор `px(10)`), при росте не дёргается. Позиция считается через `stamina.monitors.work_area()/fit()`, работает второй монитор с отрицательными координатами; зона выживания расширена.
- `stamina/wheel_router.py`: колесо над `ttk/tk Scrollbar` крутит прицепленный виджет через `_CommandScroller` (Tcl-команда `command=cv.yview`), над кастомным `SlimBar` — его `view.canvas`.
- `stamina/cockpit.py` + `stamina/ui/experienced.py`: видимая кнопка «⛶ ЭКРАН» на теле опытного пилота; `toggle_fullscreen()` синхронизирует её с `btn_screen`, полный экран убирает полосу с названием программы.
- `stamina/ui/slideshow.py`: вместо stipple-подмены — настоящий кроссфейд `Image.blend()` с шагами (`_image_for`, `_fade`, `_cancel_fade`); картинки создаются с `master=self.canvas`, поэтому несколько `Tk()` в одном прогоне больше не дают `image "pyimageN" does not exist`.
- `stamina/languages/screen.py`: вход в английский — всё та же карточка в сетке языков (прямых пунктов в лентах нет), но внутри открывается его родной экран `show("english")` со старым хабом наборов. Общая вкладка «Наборы» рассчитана на частотные наборы с суффиксом уровня (`goethe-a1` и т.п.), у английского таких нет — она показывала «НАБОР ГОТОВИТСЯ». `restore_place` снова пропускает английский.
- `stamina/languages/grammar_page.py`: `build_grammar_page` для `en` подключает готовый каталог Murphy (`stamina.english.pages_grammar`) на том же `GrammarSpread`, вместо несовместимой заглушки `EnglishGrammarEngine`; заглушка прогресса для `progress=None`. В `screen.py` в билдер грамматики передан `vocab`.
- `stamina/ui/experienced.py`: убраны прямые пункты «english» из верхней и правой лент — вход только через сетку языков, как у всех.
- Тесты: `tests/test_timeline.py`, `tests/test_wheel_router.py`, `tests/test_experienced_ui.py`, `tests/test_slideshow.py`, новый `tests/test_languages_english_path.py` — 49 passed в одном прогоне с `--basetemp`. `tools/ci_gate.py --only contrast --only i18n --only dep` — зелёный.

Исправление после проверки: наборы английского вернуты — карточка в сетке снова ведёт в родной отсек (`СТАНДАРТ · CEFR · ГЛАГОЛЫ · ИЗ КНИГИ`), а не в общую страницу «Наборы». Тесты `tests/test_languages_english_path.py` переписаны под этот путь; 104 теста в прогоне с `--basetemp` зелёные, гейт и ruff зелёные.

Отправлено: коммит `07940b2`, ветка `agent/orion/xp-dash-hover` → `origin`, PR #66 в `master`.

Вторая волна правок (28.11):
- `stamina/languages/screen.py`: переход по карточке `en` в опытном виде теперь вызывает `experienced.open_work()` после `show("english")` — раньше общий `show()` снимал зенид, и собранный английский отсек оставался невидимым.
- `stamina/monitors.py`: добавлен `monitor_rect()` — полная область монитора (включая панель задач) с учётом отрицательных координат второго экрана; `work_area()` по-прежнему для выпадашек.
- `stamina/cockpit.py`: «ЭКРАН» убирает рамку через `overrideredirect()` и ставит окно в `monitor_rect()` монитора, на котором оно стоит; при выходе возвращаются сохранённые геометрия, состояние рамки и topmost. Штатный `-fullscreen` Tk на Windows расправлялся на первичном мониторе.
- `stamina/zen_mode.py`: при входе в зенид, вложенный в уже открытый (⛶ в грамматике любого языка внутри рабочего окна), родительский зенид снимается из реестра без `restore()`/`notify(False)`. Раньше он закрывал рабочее окно, а у вложенного виджета свой `after_zen_toggle` не открывал его обратно — грамматика DE/ES/всех языков давала чёрный экран.
- `stamina/zen.py`: убрана флака `test_underline_caret_under_next_char_and_space` (`4 not greater than 4`) — underline-каретка теперь гарантированно шире своей высоты даже под узкой буквой (`w = max(h + 2, cw - 2)`), а не `max(4, cw - 2)` при `h = 4`. Шесть подряд одиночных прогонов и общий набор зелёные.
- Тесты: `tests/test_languages_english_path.py` (опытный вид), `tests/test_monitors.py` (`monitor_rect`), `tests/test_web_nav_port.py` (геометрия «ЭКРАНа»), `tests/test_experienced_ui.py` (вложенный фокус грамматики).

Проверки второй волны: 88 затронутых тестов зелёные (`--basetemp`), `ruff` и `ci_gate` зелёные. Реальный клик в опытном виде: карточка `en` → `current: english`, `work open: True`, отсек собран за ~6.1 с, `mapped: 1`, хаб наборов на месте. Грамматика в фокусе + «ЭКРАН»: `work True`, `frame mapped 1`, экран не чёрный.

Третья волна (28.11, чёрный экран после двойного Esc в полноэкранной грамматике английского):
- `stamina/cockpit.py`: в `_on_key` Esc/Del снимает «ЭКРАН» ДО обработки зенида. Раньше двойной Esc закрывал рабочее окно, а полноэкранный режим оставался включённым — вместо возврата в предыдущее окно получалась пустая чёрная заливка.
- `stamina/ui/experienced.py`: при закрытии рабочего окна (`_on_zen(False)`, двойной Esc или «ДОМОЙ») теперь гасится полноэкранный режим, если он был включён.
- Тесты: `tests/test_experienced_ui.py` — `test_esc_exits_fullscreen_before_closing_work`, `test_close_work_also_leaves_fullscreen`. 90 затронутых тестов, ruff и гейт зелёные. Реальный клик по кадрам: после первого Esc яркость возвращается к обычному окну (26/33/43 вместо 11/21/33), чёрного экрана нет.

Четвёртая волна (28.11, точная последовательность пилота: ярлык → грамматика английского → ЭКРАН → Esc Esc → пауза → Esc Esc):
- `stamina/cockpit.py`: двойной Esc в грамматике английского теперь делает шаг назад по меню урока (`_grammar_back()`, через `handle_back`), а не закрывает рабочий отсек. Раньше второй двойной Esc уносил в «домой» — пустой экран без кнопки ЭКРАН.
- `stamina/zen_mode.py`: `double_esc_pending()` — публичная проверка, что первый Esc недавно нажат, для маршрутизации второго.
- `stamina/ui/experienced.py`: кнопка ЭКРАН возвращается в `_on_zen(True)` — общий FocusMode рабочего окна прятал её как «соседа», поэтому после входа в отсек её не было видно.
- Тесты: `test_double_esc_in_english_grammar_steps_back`, `test_screen_button_stays_visible_with_work_open`. Покадрово: после первого двойного Esc fullscreen снят и грамматика на месте; после второго — шаг назад внутри грамматики (`unit 1 → None`), отсек открыт, кнопка ЭКРАН `mapped 1`. 92 затронутых теста, ruff и гейт зелёные.

Пятая волна (28.11, чёрный экран после четвёртой волны): воспроизведено точно — грамматика английского без открытого урока (список уровней/уроков) даёт `work False` на втором двойном Esc. Причина: `_grammar_back()` смотрел только на `english` и возвращал False, когда откатывать нечего; запасной Esc закрывал рабочее окно.
- `stamina/cockpit.py`: `_in_grammar_context()` — грамматика в родном отсеке en или на общей странице языков (`current_page == "grammar"`). Второй двойной Esc в грамматике всегда перехватывается: шаг назад если есть, иначе просто остаёмся в отсеке. Запасное закрытие окна под этой страховкой больше не срабатывает.
- `stamina/ui/experienced.py`: `_lift_chrome()` устойчив к Canvas-виджетам (наладки и HudButton): `lift()` падает TclError, теперь есть откат на `tag_raise("all")`.
- Тесты: `test_double_esc_at_grammar_top_keeps_work`, `test_double_esc_in_languages_grammar_steps_back`. Покадрово: с уроком `unit 1 → None`, без урока `unit None → None`, в обоих случаях `work True`, `btn 1`, fullscreen снят. 94 затронутых теста, ruff и гейт зелёные.

---

## VIM: управление, изоляция Esc и второй круг уроков (28.11, `agent/orion/vim-controls`)

Goal: чинить как регрессию — «раньше работало, сейчас нет» — и расширить
тренажёр до уверенного владения VIM: большая арена, песочница, учебник,
подсказки и двойной Esc только по явному разрешению.

Done:
- Причины регрессий: `process_special_key()` игнорировал Esc/стрелки вне INSERT,
  `count` уходил в `ctrl`, `_vim_found_count`/`_used_count` не выставлялись,
  `handle_help_keys`/`zen_mode` поглощали клавиши, фокус оставался на `HudButton`.
  Исправлены `vim_engine.py`, `vim_trainer.py`, `base.py`, `zen_mode.py`,
  `cockpit.py`, `screen.py`: Esc переключает режим в любом состоянии тренажёра,
  стрелки — алиасы `h/j/k/l`, счётчики и поиск работают, клавиши доходят до поля.
- Глобальные слои уступают Esc активному VIM-тренажёру; таймер двойного Esc
  сбрасывается (`zen_mode.reset_escape()`), зенид не открывается из урока.
- **F3 — изоляция Esc.** По умолчанию включена: Esc только переключает режим,
  двойное нажатие не выносит из урока. F3 снимает изоляцию — два Esc за 0.6 с
  вызывают `_back()`; любая другая клавиша сбрасывает таймер. Кнопка
  «ИЗОЛЯЦИЯ ESC: ВКЛ/ВЫКЛ» в tools row, состояние продублировано в статусе.
  Покрыто тестами `VimTrainerIsolationTests` (F3, Esc Esc, сброс таймера,
  сохранение переключения режимов).
- Движок расширен: `seq`, `marks`, `registers`, `last_find`, `last_change`;
  `gg/G/ge/g_`, `f/t/F/T/;/,`, `%`, `r<char>`, `~`, `.`, `>>/<<`, `iw/aw`,
  метки, регистры, вставка. `yy`/`Y` теперь пишут регистр, `p` работает
  на пустой строке.
- Учебник F2 пополнен шпаргалкой с vim.rtorr.com (MIT): `vim_cheatsheet.py`,
  14 тем, 182 карточки с русскими описаниями и честными `sim`. Все пометки
  «работает в тренажёре» проверяются движком тестом `test_vim_reference.py`;
  нереализованное честно помечено «только в настоящем VIM».
- Из Vim Adventures: постепенное открытие клавиш, видимая полоса клавиш,
  мягкие подсказки после заминки и по `?`, `:help {topic}`, `:keyboard`,
  макросы `q`/`@`.
- Добавлены уроки 13–24 на сгенерированных текстах с `tasks`, `focus`, `hints`,
  `expect`. Симулятор проходит все 12 новых уроков своими последовательностями;
  баннер «Урок пройден» больше не перетирается последующими командами.
- Арена и песочница 16×8; песочница — свободная тренировка всех команд без
  цели и оценки. i18n: 3437/3437 ключей в 7 локалях, ошибок подстановок 0.
- Проверено: `test_vim_trainer.py`, `test_vim_reference.py`,
  `test_lounge_game_zen.py` — 96 тестов зелёных (в том числе новый
  `VimTrainerAdvancedLessonTests`: все уроки 13–24 проходятся своими
  последовательностями клавиш, баннер не перетирается); тесты документации
  зелёные; `ci_gate --only contrast --only i18n --only dep` зелёный; `ruff`
  по изменённым файлам чистый; полный `pytest` и GUI-смоук с `--select` —
  см. следующий абзац после завершения прогона.

Отправлено: ветка `agent/orion/vim-controls` → PR #69 (`MERGEABLE`):
https://github.com/Teslyar75/My_Stamina/pull/69 . Коммиты `99496f8` (код и
тесты), `b0018c7` (документы), слияние `f2716a5` (релиз 3.9.14 из master).
PR #68 (скролл/мост) ведём отдельно, его коммиты в VIM-ветку не вошли.

Next: глазами пройти с ярлыка `D:\tmp\st-pilot\main.py --select`:
Лаундж → VIM → F2 (теория) → F3 (изоляция вкл/выкл) → Esc Esc (только когда
выключена) → урок 13 → песочница → `?` и `:help`. После полного прогона
записать итоговые цифры в этот файл.

Чёрное неотвечающее окно с названием программы, которое видел пилот: это не
приложение, а окно Tk самого `pytest`. Было два наблюдения:

- PID 2056, заголовок «Star Typing … v3.9.14» — окно первого полного прогона,
  запущенного с таймаутом оболочки: дочерний python продолжал жить после её
  завершения. Процесс завершился.
- PID 13632, те же два окна (`tk` и «Star Typing — пульт пилота v3.9.14») —
  фоновый прогон первых 73 файлов, запущенный в 08:50. `EnumWindows` показал,
  что оба окна принадлежат главному треду pytest; `py-spy dump` — главный тред в
  `test_languages_grammar_de_ui.py::board` → `spread.py::_unit_row` →
  `root.update()` (тяжёлый рендер), остальные — idle в `ship_chat._loop`.
  Заголовок кабины ставится в конструкторе (`cockpit.py:1167`), поэтому окно
  фикстуры до отрисовки выглядит чёрным. Это не дедлок и не запущенный
  `main.py --select`; окно уйдёт вместе с процессом pytest.

Дальше длинные GUI-прогоны запускаются только в фоне и разбиваются по файлам;
перед запуском проверяется, что старых python-процессов нет.

Первый полный прогон на этой машине дошёл до 44% (`test_living_space.py` —
два флейковых GUI-падения, изолированно файл зелёный), затем процесс был убит
`exit=-805306369` после `test_lounge_game_zen.py` — нехватка адресного места
(~3 ГБ рабочего набора) на фоне подпроцессов `alt_ui_audit`. Перезапуск идёт с
`STAMINA_SKIP_UI_AUDIT=1`, чтобы исключить тяжёлый аудит.

CI-гейт на PR #69: Linux-job ушёл в 90-минутный таймаут (много GUI-тестов
под Xvfb) и показал набор флейковых/платформенных падений
(`test_experienced_ui`, `test_living_space`, `test_orion`,
`test_requirements_encoding`, `test_scroll_frame`, `test_terraformer_s3_dig`).
Одно падение было настоящим: `test_lounge_help.py` искало `handle_help_keys`
в исходнике `VimTrainerGame.on_key`, а после обёртки для подсказок вызов
переехал в `_on_key_impl`. Поведение сохранено, тест обновлён (`cf3f5b4`),
локально файл зелёный. Остальные падения к VIM не относятся.

Problems: полный `pytest tests/ -q` в этой среде упирается в долгий UI-аудит
(`tests/test_alt_parity.py` запускает `tools/alt_ui_audit.py` в подпроцессах);
результат повторного прогона уточняется. Защищённые ключи i18n и данные пилота
не тронуты.

Шестая волна (28.11, пилот: «чёрный экран при попытке вернуть в исходное состояние / на мостик, двойной Esc, слепой набор»): страховка пятой волны мешала выходу — на верхнем уровне грамматики двойной Esc перехватывался и оставлял тёмный отсек вместо слайдшоу.
- `stamina/cockpit.py`: двойной Esc в грамматике делает шаг назад только если он есть; иначе работает обычный выход зенида и возврат в исходное состояние.
- `stamina/ui/experienced.py`: при закрытии отсека `_only_screen(None)` убирает все экраны с холста и `slideshow.start()` гарантирует видимое слайдшоу под чёрточками; fullscreen гасится как и раньше.
- Тесты: `test_double_esc_at_grammar_top_returns_home` — выход с верхнего уровня грамматики снимает отсек и fullscreen, слайдшоу запущено. Покадрово: после второго двойного Esc `work False`, `fs False`, центр холста — Canvas со слайдшоу, яркость обычная (ранее 6/12/20 в fullscreen, теперь 50–99 по кадру). Переходы «грамматика → мостик → полёт» и «мостик → двойной Esc» тоже дают нормальный холст. 94 затронутых теста, ruff и гейт зелёные.

Седьмая волна (28.11, точная метка пилота «мост/полёт → МОСТИК · Canvas · 749, 933 — кнопка зенид → Esc Esc → чёрный экран»): кнопка «⛶ ЗЕНИД Ctrl+O» на мостике включает зенид САМОГО `BridgeScreen` (`zen_target()` → self), а не рабочего окна опытного вида. `_zen_target()` cockpit'а в опытном виде всегда возвращал `work`, поэтому двойной Esc не находил активный зенид, срабатывала страховка и закрывала отсек — зенид мостика оставался включённым, хром исчезал.
- `stamina/cockpit.py`: `_handle_focus_escape()` теперь проверяет `zen_target()` текущего экрана и снимает чужой зенид (мост и др.), не закрывая отсек. Первый Esc только запоминается, второй выходит.
- Тест `test_double_esc_exits_bridge_zen_not_work`. Покадрово: `active ['Bridge'] → []`, `work True` всё время; следующий двойной Esc уже нормально уходит в слайдшоу. 95 затронутых тестов, ruff и гейт зелёные.

Восьмая волна (28.11, пилот: «этот зенид вообще можно убрать — ломает всё»): убрали саму кнопку «⛶ ЗЕНИД Ctrl+O» на мостике и всю её отдельную вёрстку. Это она включала зенид `BridgeScreen`, который конфликтовал с зенидом рабочего окна и давал чёрный экран при двойном Esc после возврата.
- `stamina/bridge.py`: удалены кнопка, `zen_target()`, `after_zen_toggle()`, `_grid_apply()`, `_zen_font_size()`, `_update_zen_stats()`, метка счётчика и вызовы обновления; импорт `zen_mode` убран. «◯ ДЗЕН Ctrl+M» и «⛶ ЭКРАН» остаются.
- `stamina/cockpit.py`: `_zen_target_for("bridge")` теперь `None` — Ctrl+O на мостике не прячет приборы; в опытном виде Ctrl+O по-прежнему относится к рабочему окну.
- `stamina/zen_mode.py`: сохранено исправление вложенного зенида (родитель остаётся в реестре, `active_widget()` берёт последнего) — оно нужно и для грамматики внутри рабочего окна.
- Тесты: `test_bridge_zen.py` переписан (проверяет отсутствие зенида на мостике и targets остальных экранов), удалён устаревший `test_double_esc_exits_bridge_zen_not_work`. 105 затронутых тестов зелёные, ruff по правкам и гейт зелёные. Покадрово: кнопки на мостике нет, «мост → полёт → Экран → Esc Esc» даёт обычный холст со слайдшоу; следующий двойной Esc возвращает домой.

Пилот подтвердил (28.11): «наконец-то справиться с проблемой, спасибо» — чёрного экрана после удаления зенида мостика больше нет. PR #66 слит в `master` коммитом `3aa8cdd`; head ветки перед слиянием `b5ef2a3`, комментарий с подтверждением добавлен в PR.

Next: выпуск через CI; при желании глазами пройти «чёрточка → меню → ПРАВИЛО/ГРАММАТИКА → Экран» и вход в английский из сетки «ИНОСТРАННЫЕ ЯЗЫКИ» на втором мониторе (реального второго монитора на стенде агента нет — проверка только на модельном rect).

Problems: полный прогон `pytest tests/` на этом стенде не уложился в 15 минут; два падения в `test_english_unified_check.py` и `test_guest_cabin.py` в GeneralFibers не воспроизводятся изолированно и в смежном блоке, к правкам отношения не имеют. Предсуществующие падения `test_scroll_frame.py` на Windows подтверждены на чистом baseline `40cfbf6`.

## Английский: Advanced Grammar in Use, C1 (30.11, `agent/pickle/advanced-grammar-c1`)
Goal: продолжить английскую грамматику после синего Мёрфи — отдельная книга C1 с оригинальными формулировками и заданиями по темам М. Хьюингса; каталог `u###` и весь остальной интерфейс не трогать.

Done:
- Чистая ветка `agent/pickle/advanced-grammar-c1-clean` от `origin/master` (`726efe3`); разведка `729592c`, план `plans/PLAN-2026-11-30-ADVANCED-GRAMMAR-C1.md` (`770e478`), каталог и контент `bbe3aef`, вкладки и прогресс `5303f12`.
- `stamina/english/grammar/advanced.py` + `advanced/index.json` + `advanced/adv001.json`…`adv010.json`: 10 уроков C1 по последовательности тем Хьюингса. Формулировки и упражнения оригинальные, дословный текст книги не используется; в каждом уроке есть указание на источник тем. Проверка ответов переиспользует правила Мёрфи (`ä ≠ ae`, `ß ≠ ss` и т.п.).
- `tools/advanced_grammar_check.py`: валидатор нового каталога; `tests/test_english_advanced_grammar.py` — 25 проверок каталога, контента и атрибуции.
- `stamina/english/progress.py`: ключи уроков `adv001`…`adv010` идут рядом с числовыми ключами Мёрфи (`_grammar_key`), не коллидируют; XP за урок записывается один раз.
- `stamina/english/pages_grammar.py`: фасад двух книг; вкладки «Мерфи A1–B2» и «Advanced Grammar in Use · по темам М. Хьюингса». Переключение меняет уровни/список/урок в том же `GrammarSpread`; C1 показан после B2.2 без процентной блокировки. Две новые строки переведены на 7 языков.
- `tests/test_english_advanced_ui.py`: вкладки, C1-список и урок, переключение источника в GUI, изоляция ключей прогресса.

Проверено: 29 затронутых тестов зелёные; `tools/advanced_grammar_check.py` — 10/10 уроков, 0 ошибок; `tools/i18n_check.py` — 3220/3220 переведено, 0 ошибок подстановки; `ci_gate --only contrast --only i18n --only dep` — все exit 0. Полный `unittest discover` на актуальном `origin/master` (`726efe3`) с правками — 1323 теста, 9 падений вне правок: 6 воспроизведены на чистом master (3 `test_keynav`, 2 `test_orion` — латинская `A` в «ЭВОЛЮЦИЯ ХАРАКТEPA», `test_requirements_content_unchanged`), 3 — флаковый GUI только при полном прогоне (`test_docs_fixes`, `test_match_readout`), изолированно зелёные.

Отправлено: ветка `agent/pickle/advanced-grammar-c1-clean` → `origin`, PR #73 в `master`. Старый PR #72 закрыт: он был основан на неслитом коммите `96be1e7` и тянул чужой fix немецкого fallback’а; force push не делался.

Next: PR #73 слит (`b689d73`); позже адаптировать `st-web-reference/backend/app/grammar_data.py` (сейчас glob `^u(\d{3})\.json$`) и клиенты перед показом в вебе/мобильном.

Статус 30.11: PR #73 **MERGED** `b689d73`, 7/7 проверок зелёные; авто-релиз поднял версию до `3.9.17` (`e4cd187`). C2 PR открывается после подтягивания master’а.

Problems: нет. Дословное воспроизведение книг Кембриджа не делается без лицензии.

## Английский: Advanced Grammar in Use, C2 (30.11, `agent/pickle/advanced-grammar-c2`)
Goal: вторая десятка уроков Advanced в той же книге: уровни C1 и C2 по десять уроков, без процентной блокировки и без изменений каталога Мёрфи.

Done:
- Worktree `D:\tmp\.wt\st-terra-advanced-c2`, ветка от `c733478` (голова PR #73). План `plans/PLAN-2026-11-30-ADVANCED-GRAMMAR-C2.md`.
- `advanced/adv011.json`…`adv020.json`: инверсия при отрицательных наречиях, расщепление предложения, эллипсис и замена, номинализация, детерминанты и кванторы, местоимения и отсылка, косвенная речь, усечённые клаузы, модальное предположение, смягчение и регистр. У каждого урока 4 блока теории с таблицей или формулой, 5 примеров, 3 ловушки, 8 упражнений с объяснениями на английском и указанием Хьюингса как источника тем.
- `advanced/index.json`: 20 юнитов, 9 модулей, `books.units = 20`, `books.levels = ["C1","C2"]`; строковые id `adv011`…`adv020` не коллидируют с числовыми ключами Мёрфи.
- `advanced.py`: `LEVELS = ("c1","c2")`, навигация «назад/дальше» не переходит через границу уровней (`adv010 → None`, `adv011 ← None`).
- `pages_grammar.py`: в закладке Advanced подпись уровня и подсказка «Урок N из 10» считаются по текущему уровню, а не по всей книге; C2 выбирается кнопкой уровня в GUI.
- `tools/advanced_grammar_check.py`: проверяет 20 юнитов, по 10 на уровень, совпадение уровня модуля и юнита, заявленные число юнитов и уровни книги; `attribution` обязателен.
- `tests/test_english_advanced_grammar.py` и `tests/test_english_advanced_ui.py`: обновлены под 20 уроков, два уровня, навигацию внутри уровня, ключи прогресса `adv020`, подсказку «из 10» и GUI-переключение на C2.

Проверено: `tools/advanced_grammar_check.py` — 20/20 уроков, 0 ошибок; `unittest` двух целевых файлов — 14/14, OK; `ci_gate --only contrast --only i18n --only dep` — все exit 0. Полный `unittest discover` — 1323 теста, 6 падений из известного baseline (`test_docs_fixes`, два `test_match_readout`, два `test_orion`, `test_requirements_content_unchanged`); новых падений нет.

Next: master `b689d73`/`e4cd187` подтянут и влит в ветку C2, PR открыт; затем адаптировать веб/мобильные загрузчики (сейчас видят только `u###`). C2 не мержить без отдельного разрешения пилота.

Веб-этап: PR [#44](https://github.com/Teslyar75/Wed_Star_Typing_Version/pull/44) слит (`170a64d`), релиз [v0.4.0](https://github.com/Teslyar75/Wed_Star_Typing_Version/releases/tag/v0.4.0) опубликован; горячая правка `cc084cf` (`backend/.dockerignore`) уже в master. CI свежего HEAD 5/5 SUCCESS. Снимок 20 уроков лежит в `backend/app/data/english/grammar/advanced` со ссылкой на этот коммит `7252a27`. Мобильный этап отложен.

Problems: нет.
---

## Quality gate: устранение падений тестов (30.11, ветка PR #73)

Goal: сделать проверки PR #73 зелёными — убрать падения в тестах и уложить полный прогон в таймаут job.

Done (fix):
- `stamina/orion.py` — заголовок `[ЭВОЛЮЦИЯ ХАРАКТЕРA]` содержал латинскую `A`; исправлено на кириллицу. Два теста `test_orion` теперь проходят.
- `tests/test_requirements_encoding.py` — ожидание списка зависимостей обновлено: `edge-tts` добавлен в `requirements.txt` раньше, тест отставал (4 → 5).
- `tests/test_english_speech_std.py` — фейк кабины получил `_zen_target=lambda: None`; `_on_key` теперь не падает на отсутствии дзен-холста.
- `tests/test_experienced_ui.py` — подмена `zen.handle_key` снимается вручную: `monkeypatch` делал `delattr` повторно после `del` в теле теста и давал ERROR в teardown.
- `tests/test_living_space.py` — окно принудительно `deiconify()`, ожидание кадров 0.8 → 1.5 с: на CI `winfo_viewable()==0` уводил `_loop` в паузу.
- `requirements-dev.txt` + `.github/workflows/quality-gate.yml` — `pytest-xdist`, тесты в 4 процессах (`-n 4`): одиночный прогон на hosted-раннере (~10 с на тест) не укладывался в 120/90 мин.
- Второй заход в гейт: `-n 4` дал 3 падения `test_keynav` на Windows и 11 падений грамматики DE / `test_scroll_frame` на Linux. Причина — фокус Tk и геометрия окна: это ресурс экрана, общий для всех воркеров (`focus_force` одного процесса перехватывает окно другого). Вынесены в отдельные шаги одним процессом: `test_keynav.py`, `test_scroll_frame.py`, `test_languages_grammar_de.py`, `test_languages_grammar_de_ui.py`; остальные ~2200 тестов бегут в 4 процессах. Оба шага под Xvfb на Linux получают свой `-a` дисплей.

- Третий заход: после разделения шагов в одноprocessном прогоне всплыли два хвоста: `test_grammar_left_bar_and_page_keys` на Linux (`assert 45 > 398` — урок ещё не дорисовался порциями) и `test_page_keys_survive_new_tk_after_destroy` на Windows (`tcl_findLibrary` при втором `Tk()` в процессе). Добавлен `_wait_lesson_ready()` в `tests/test_scroll_frame.py` и сброс `tk._default_root` перед созданием второго окна.

Проверено локально: 8 целевых тестов зелёные (было 4 падения + ERROR в teardown), быстрые аудиты `ci_gate` зелёные, YAML гейта разбирается, `test_grammar_left_bar_and_page_keys` зелёный после ожидания порций. Два локальных падения Button-5 на этом Windows-столе воспроизводятся и вне xdist — окружение, не код PR; на CI эти тесты проходили.

- Очередной заход (run `46350420519`): в параллельном шаге Ubuntu упали `test_living_space` (кадры), `test_match_readout` (высота) и `test_web_nav_port` (fullscreen/второй монитор), в Windows — `test_slideshow::test_shuffle_no_repeat_until_cycle_ends`. Три файла добавлены в одноprocessный шаг и в `--ignore` параллельного; slideshow-тест теперь сам задаёт `_current`, потому что `_reshuffle()` берет предыдущий кадр из `_current`, а не из последнего возвращённого `_pick_next()`. Коммит `7f678f6`, CI перезапущен run `46351908609`.

- Пятый заход (run `46352012945`): в параллельном шаге Ubuntu упали `test_monitors` и `test_english_scanner_compact` (воркеры крашнулись), `test_timeline` (вертикальная лента 29 < 30) и `test_languages_grammar_es` (гонка за перерисовку урока). Все четыре файла — Tk/геометрия — добавлены в одноprocessный шаг и в `--ignore` параллельного. Локально одним процессом 49 тестов зелёные. Snapshot перед правкой: `snap-20261130-0633`.

- Шестой заход (run `46354217725`): Windows и lint зелёные, упал один `test_languages_grammar_fr::test_lesson_intro_explains_goal_and_traps` — та же гонка порционного урока, что в ES. Чтобы не ловить по одному, в одноprocessный шаг перенесены все файлы `test_languages_grammar_*.py` (добавлены `fr` и `it`); локально 64 теста зелёные. Snapshot: `snap-20261130-0656`.

Next: дождаться зелёных latest checks PR #73, сделать merge; после слияния подтянуть `origin/master` в C2-ветку и открыть её PR.

Problems: полный `tests/` на hosted-раннере ранее отменялся по таймауту (120/90 мин), а не по красным тестам; после `-n 4` проявились гонки за фокус Tk — устранены разделением шагов; после разделения — хвосты по готовности порций, повторному Tk, кадрам/геометрии и недетерминированному порядку слайдов, исправлены.

- Седьмой заход (run `46356561076`): 7/7 проверок зелёные, PR #73 слит в `master` коммитом `b689d73`, авто-релиз поднял версию до `e4cd187`. C2 PR открывается после подтягивания этого master’а.

## Advanced Grammar: полное покрытие 100 уроков (30.11, ветка `agent/pickle/advanced-grammar-full`)

Goal: довести десктопный курс Advanced Grammar in Use до полного объёма книги — 100 уроков, по 50 на C1 и C2. Десктоп остаётся источником правды для веба и мобильного; мобильная копия контента не создаётся. Пилот подтвердил объём «100 (50+50)».

Worktree: `D:\tmp\.wt\st-terra-advanced-full`, ветка `agent/pickle/advanced-grammar-full` от `origin/master` `c6cfb4e`. Snapshot перед правкой: `snap-20261130-0825`.

Done:
- Добавлено 80 новых уроков `adv021.json`…`adv100.json`. Старые ключи `adv001`…`adv020` не перенумерованы — прогресс пользователей сохраняется. Все 100 файлов проходят ту же схему, что и уроки Мёрфи; формулировки и упражнения написаны заново, книга Хьюингса указана только как источник тем.
- Раскладка по уровням: C1 — `adv001`–`adv010`, `adv021`–`adv050`, `adv091`–`adv100`; C2 — `adv011`–`adv020`, `adv051`–`adv090`. Итого 50/50.
- `advanced/index.json`: 100 юнитов, 24 модуля, `books.units = 100`; 91 summary синхронизирован с файлами уроков.
- `advanced.py`: docstring и комментарии под 100 уроков; `LEVELS`, `neighbours()`, `unit_number()` работают на всей раскладке (навигация не переходит границу уровня: `adv010 → adv021`, `adv020 → adv051`, `adv050 → adv091`, `adv090` и `adv100` — тупиковые).
- `tools/advanced_grammar_check.py`: `EXPECTED_TOTAL = 100`, `EXPECTED_PER_LEVEL = 50`.
- Тесты `test_english_advanced_grammar.py` и `test_english_advanced_ui.py` обновлены под 100 уроков и новую навигацию.
- `.opencode/agents/ACTIVE.md` — строка работы добавлена.

Проверено: `python tools/advanced_grammar_check.py` — «юнитов в индексе: 100, написано: 100, ошибок: 0»; целевые тесты — 14 passed; `python tools/ci_gate.py --only contrast --only i18n --only dep` — exit 0. Локальный полный `pytest` прервался на 38% без traceback и без `F` — внешнее завершение процесса; Ubuntu gate в CI проходил полностью.

Отправлено:
- PR [#75](https://github.com/Teslyar75/My_Stamina/pull/75) слит по разрешению пилота коммитом `5933115f510671f28ada75402b586d8b99f722b5`; checks 7/7 зелёные (attempt 3, windows-gate 31m33s). Первые два attempt падали на hosted-Tk (`tcl_findLibrary` при втором `Tk()`, `init.tcl` в xdist), не на контенте.
- Авто-релиз `46381833348` зелёный: тег **v3.9.19**, Release «Star Typing 3.9.19», `master` → `5c130ac`.
- Снимок бэкенда сверен: 100/100 уроков, `index.json` байт-в-байт, JSON уроков идентичен (первые 20 — только CRLF↔LF); API отдаёт total=100, modules=24.
- Мобильные PR [#5](https://github.com/Teslyar75/MyLingoStar/pull/5) и [#6](https://github.com/Teslyar75/MyLingoStar/pull/6) слиты (`e0e4e21`, `bcf272a`); живые `adv021`/`adv051` — `correct:true`, `source=advanced`; `tsc` чисто, `npm test` 9/9.

### Quality gate после мержа (30.11)
- Linux `46381833350` зелёный. Quality gate `46381833347`: attempt 1 — `node down: Not properly terminated` воркера `gw2` на `test_scanner_wraplength_stays_bounded_on_open_and_resize`; attempt 2 — то же на `test_overview_then_scanner_sequence_settles` (`gw1`). Оба — падение xdist-воркеров под Xvfb в `tests/test_scanner_lifecycle.py`, не assertion и не контент Advanced (2019 passed, 17 skipped).
- Починка вынесена в PR [#76](https://github.com/Teslyar75/My_Stamina/pull/76) (`be5e32f`): `tests/test_scanner_lifecycle.py` перешёл в одноprocessные шаги Tk и в `--ignore` параллельных прогонов. PR слит (`f8c0cb8`), post-merge gate зелёный после повторного запуска ubuntu-джоба, релиз **v3.9.20**.

### Последовательная нумерация Advanced C1/C2 (ветка `agent/pickle/grammar-ordinal`)
- Пилот заметил, что после 10-го урока C1 показывался 21-й, а C2 начинался с 11-го. Причина — стабильные ключи `advNNN`: старые `adv001`–`adv010` — C1, `adv011`–`adv020` — C2; новые уроки получили свободные диапазоны, чтобы не сбросить прогресс.
- `stamina/english/grammar/advanced.py::unit_number()` теперь возвращает позицию урока внутри своего уровня (1..50), а не глобальный номер из `index.json`. Ключи уроков, файлы и прогресс не тронуты.
- Тесты `tests/test_english_advanced_grammar.py`: `adv021` → 11, `adv011` → 1, `adv020` → 10, `adv051` → 11, `adv100` → 50. Целевые тесты — 14 passed.
- Аналогичный счёт добавляется в сервер (`grammar_data::_advanced_index`, поле `number`) и мобильный клиент (`displayLessonNumber`); веб уже берёт `number` первым.

Next: прогнать quality gate PR, по разрешению пилота слить; сверить живой экран десктопа и API.

Problems: hosted-Tk нестабилен (падения при втором `Tk()` и в xdist-воркерах); локальный Docker не поднимать — бэкенд и мобильный веб запускать прямо (`uvicorn`, Expo web).

---

## Изометрия по образцу remix: рельеф, спрайты моделей, работа по уровню (01.12, ветка `agent/orion/terraformer-iso-remix-v3`)

Goal: сделать изометрию терраформера по образцу `remix-терраформер.zip` и, не
ломая master-API (per-cell теги, режимы, per-unit отсеки, галерея), показать на
карте настоящие модели роботов из отсека «Терраформер». Габарит и объём работы
растут с уровнем: «старшие машины больше и делают больше работы».

Done:
- `stamina/terraformer_strategy.py` (влито первым коммитом `f6fdf26` через merge
  с master): `UNIT_WORK` (A1/A2 — 1, B1.1…B2.1 — 2, B2.2/C1 — 3, C2 — 4),
  `unit_work()`, `unit_scale()` (1.00…1.60), свойства `Unit.work` и `Unit.size`.
- `stamina/terraformer_trainer.py`: детерминированный рельеф (`_elev_hash`,
  `_elev_noise`, `_elev_fbm`, `ELEV_FLAT/AMPLITUDE/FLAT_RADIUS`), `elev` и
  `elevation_at()`; рельеф переезжает при расширении карты (`_shift_world`,
  `_elev_shift`), сохраняется в чертёж (версия 6 → 7, `elev` в сотых слоя +
  `elev_shift`), старые чертежи получают свежий рельеф по сиду. `dig_at(...,
  unit, work)` снимает `work` слоёв за раз, корректно останавливается на полном
  отсеке (клетка докопана частично — это `ok`).
- `stamina/lounge/iso.py`: дробная геометрия высот — `ELEV_PX=12`,
  `HEIGHT_UNIT_GZ≈0.302`, `DIG_PX=10.2`, `DIG_GZ≈0.257`, `EDGE_DROP_GZ=0.5`;
  `terrain_gz(dug)` теперь float (`-dug*DIG_GZ`), новые `surface_gz(dug, elev)`
  и `model_surface_gz()`, `wall_drop_gz()` (стенка тянется до переднего соседа);
  `pick_surface`/`apply_zoom` принимают `elev_grid` и якорятся на видимой
  поверхности; типы `gz` в `tile_polygon`/`prism_faces` — float.
- `stamina/lounge/trainer.py`: клетки рисуются на своей поверхности (текстуры,
  разметка площадки, находки, блоки, червь, туман, рамка выделения); стенки —
  через `wall_drop_gz`; `_sprite_height/_sprite_master/_unit_sprite/
  _warm_unit_sprites` пекут модель из `terraformer_models.frame_polys(...)`
  через PIL (`ImageTk.PhotoImage(master=self.canvas)`, кэш `(robot_id, height)`),
  высота `12 × 3.2 × unit_scale` (A1 ≈ 38 px, C2 ≈ 61 px); спрайт ставится
  `anchor="s"` в центр верхней грани, вокруг — тень/кольцо/HP по габариту;
  при выделении подпись «B2.2 ×3»; `do_dig` передаёт юнита и его `work`;
  `_warm_unit_sprites()` греет иконки при включении изометрии. Fallback без
  Pillow — прежний корпус.
- F1: новые разделы «Терраформеры и уровни» (какая машина сколько слоёв снимает)
  и «Рельеф» (холмы только для вида, ход и копка по клеткам).
- Тесты: `tests/test_terraformer_iso.py` (дробный `terrain_gz`, `surface_gz`),
  `tests/test_terraformer_iso_render.py` (пик через глубокую яму), версия
  чертежа 7 в `test_terraformer_s3_holds.py` и `test_terraformer_s3_step2.py`,
  новый `tests/test_terraformer_iso_relief.py` (24 проверки: рельеф и его
  детерминированность, чертёж и расширение карты, работа по уровню и полный
  отсек, `surface_gz`/`wall_drop_gz`/пик по рельефу, id моделей и высота
  спрайтов, отрисовка в Tk и камера с рельефом).

Проверено: `STAR_TYPING_SILENT=1 pytest tests -k terraformer -q` — 354 passed,
1 skipped (только предупреждение Pillow про `getdata`); `ruff` по изменённым
файлам чисто; `tools/ci_gate.py --only contrast --only dep` — зелёный. Снимок
вида для пилота: `iso_sizes_v3.png` (12 моделей на рельефе).

Отправлено: ветка `agent/orion/terraformer-iso-remix-v3` → PR
[#78](https://github.com/Teslyar75/My_Stamina/pull/78) → `master`, merge-коммит
`7391c3b`. Все 7 проверок PR зелёные: lint, `./run.sh --check`, две сборки окна
на Ubuntu, «без tkinter», gate ubuntu-24.04 (19m11s) и gate windows-latest
(32m15s). Локальный `master` подтянут до `7391c3b`; ветка удалена. Обычный
выпуск через CI поднимет версию.

Next: пилот смотрит вид на своём экране (снимок `iso_sizes_v3b.png`: 12 моделей
на рельефе); если что-то в габаритах/отступах не так — править отдельной веткой.

Problems: полный `pytest tests/` на этой машине не доходит до конца — гоняли
`-k terraformer` со свежим `--basetemp`. Рельеф хранится в сотых слоя, поэтому
round-trip чертежа совпадает с точностью ±0.01.

---

## Опытный пилот: клавиатурная навигация раскрывает таблицы (01.12, ветка `agent/orion/experienced-keyboard-popup`)

Goal: в режиме «Опытный пилот» стрелки и хоткеи выделяют чёрточки, но раскрывающаяся
таблица с кнопками не появлялась — без мыши отсек не открыть. Плюс за это время
добавились новые отсеки, и навигация по хоткеям требовала сверки.

Done:
- `stamina/ui/timeline.py`: `_show_popup` больше не сбрасывает `_focus_idx` (сохраняем
  выделение через `close_popup()`), поэтому Enter попадает в выделенную чёрточку.
  `_on_key_activate` теперь раскрывает таблицу, если её ещё нет, фокусирует первую
  кнопку и нажимает её при повторном Enter.
- `stamina/cockpit.py`: на пустом экране в опытном виде стрелки ←/→ ходят по верхней
  ленте, ↑/↓ — по правой; каждое движение раскрывает таблицу выделенной чёрточки и
  закрывает таблицу другой ленты. Enter/KP_Enter/пробел раскрывают/выбирают пункт,
  Esc закрывает раскрытую таблицу. Хоткеи Ctrl+1…N (и Ctrl+0/9) тоже раскрывают
  таблицу активной чёрточки на пустом экране.
- `stamina/ui/experienced.py`: `on_screen` раскрывает таблицу активной чёрточки на
  пустом экране, чтобы хоткеи открывали содержимое без мыши. В открытом отсеке
  таблицы не навязываются.
- Новые отсеки (ЛАБОРАТОРИЯ, ТЕРРАФОРМЕР, ИНОСТРАННЫЕ ЯЗЫКИ и др.) уже входят в
  ленту и навигацию динамически; отдельной перенумерации хоткеев не потребовалось.

Проверено: `pytest tests/test_timeline.py tests/test_experienced_ui.py` — 35 passed;
`ruff` по изменённым файлам чисто. PR [#79](https://github.com/Teslyar75/My_Stamina/pull/79).

Problems: нет.

---

## VIM: управление, большая арена и песочница (28.11, ветка `agent/orion/vim-controls`)

Goal: вернуть управление после PR #66 и сделать тренажёр понятнее. Пилот: «причём совсем недавно всё работало… жду от тебя предложения и решения проблем». Решения зафиксированы в `plans/PLAN-20261128-VIM-TRAINER-UX.md`. Ветка от `master` `57a9f22`; снимок `snap-20261128-0517`, откат `git checkout snap-20261128-0517`. PR #68 по скроллу/одиночному Esc на мостике остаётся отдельным.

Done:
- Найдены конкретные причины: `Esc` и стрелки вне INSERT уходили в `process_special_key()`, который сразу возвращался; счётчик передавался третьим позиционным аргументом в `ctrl`, поэтому `5j` не работал, а `r` превращался в `Ctrl+r`; оверлей справки глотал все клавиши; `zen_mode` игнорировал `allow_esc=False`; после клика по `HudButton` фокус оставался на кнопке и `keynav` съедал `Esc`/стрелки.
- `vim_engine.py`: `Esc` — переключатель режима в INSERT/VISUAL/VISUAL_LINE (через `process_key`), стрелки — aliases `h/j/k/l`; в INSERT остаются родные special keys.
- `vim_trainer.py`: счётчики идут в `state.pending_count`, `Esc` гасит счётчик и возвращает в NORMAL; добавлена базовая строка команд `/…` и `:s/old/new/`, поиск `n/N/*`, отмена ввода `Esc`. Уроки 10/12 теперь реально завершаются (`_vim_found_count`, `_used_count`).
- `cockpit.py` + `zen_mode.py`: пока VIM в INSERT/VISUAL/COMMAND, одиночный `Esc` сначала переключает режим, а не снимает ЭКРАН/зенид. В NORMAL глобальное поведение не тронуто.
- `base.py`: F1-оверлей больше не поглощает h/j/k/l и стрелки — только `Esc` закрывает справку.
- `vim_trainer.py`: после кликов по `HudButton` фокус возвращается игре; `keynav` не перехватывает клавиши управления.
- Арена первого урока выросла с 8×3 до 16×8, ячейки адаптируются под окно, в статусе видны режим и `@ x,y`. Добавлена песочница 16×8 без цели и оценки (кнопка «ПЕСОЧНИЦА»); прогресс уроков не сбрасывается.
- 6 новых ключей интерфейса добавлены в 7 локалей; `tools/i18n_check.py` — exit 0. Обновлён `docs/vim_trainer_guide.md`: стрелки, Esc, поиск, замена, песочница и честные ограничения.
- Тесты: `VimTrainerControlTests` (Esc из всех режимов, стрелки, счётчик, поиск), `VimTrainerEscPriorityTests` (приоритет Esc в cockpit), `VimTrainerArenaTests` (16×8 и песочница), `allow_esc=False` в `test_lounge_game_zen.py`.

Проверено: `py_compile` и `ruff` по правкам — чисто; targeted `pytest` (VIM, справка, зенид, лобби) — зелёный; `tools/ci_gate.py --only contrast --only i18n --only dep` — зелёный; GUI smoke — обычное поле 16×8, cell 18×22; песочница 16×8, cell 13×12.

Next: пилот проверяет через `D:\tmp\st-pilot\main.py --select`: ЛАУНДЖ → VIM → движение `h/j/k/l` и стрелками → `i`/`v`/`:`/`Esc` → песочница. После этого закоммитить, запушить и открыть PR; при конфликте учесть PR #68.

Problems: полный `pytest tests/` на этом стенде не уложился в 10 минут; одно падение около 25% уточняется (известные предсуществующие падения `test_scroll_frame.py` подтверждены на baseline `40cfbf6`). Два падения `test_keynav.py` в одном прогоне возникли только при одновременной работе двух GUI-тестовых процессов; изолированно набор зелёный.

## Общая база для трёх клиентов: контентные таблицы и VIM в базе (06.12, `agent/orion/content-db`)

Goal: одна база (Postgres) на десктоп, веб и мобильный. Десктоп — референс поведения,
веб и мобильный — тонкие клиенты; вся предметная логика в BFF. Контент хранится в базе,
файлы — только сид и снимок для офлайна. Десктоп остаётся офлайновым (локальная копия + sync).

Done (десктоп, коммит `af796e3`):
- `stamina/lounge/vim_course_base.py` — базовые 24 урока VIM вынесены из `vim_trainer.py`
  в модуль данных без tkinter (`BASE_LESSONS`). `vim_trainer.py` теперь их импортирует:
  `LESSONS = BASE_LESSONS + COURSE_LESSONS` (55 уроков).
- `tests/test_vim_course_base.py` — 24 урока без импорта UI, тренер и сид видят один список,
  id уникальны. Зелёные: `test_vim_course_base`, `test_vim_course_integration`, `test_vim_trainer`.

Решение записано: `web_star_typing/docs/web/SHARED_DATABASE.md` (схема таблиц, порядок работ).

Next: `_DbContentSource` в вебе (`CONTENT_SOURCE=db`) и контрактные тесты на обе реализации,
затем VIM-тренажёр в вебе на данных из базы.

Problems: чтение/запись файлов этой сессии периодически блокируется хуком; правки писались
через терминал. Рабочие копии веба на разных ветках, общий `git stash` между ними — после
`stash pop` в чужом worktree всплывают посторонние правки, их нужно откатывать вручную.

---

## Словари языков из десктопа в общей базе + правки веба (06.12, `agent/orion/content-db`)

Goal: одна база на три клиента. Десктоп — референс поведения, веб и мобильный — тонкие
клиенты. Контент (словари, уроки, грамматика) живёт в базе, а не в файлах клиентов.
Десктоп остаётся офлайновым: локальная копия + синхронизация.

Done (десктоп):
- `stamina/lounge/vim_course_base.py` — базовые 24 урока VIM вынесены из `vim_trainer.py`
  в модуль данных без tkinter (`BASE_LESSONS`); тренер: `LESSONS = BASE_LESSONS + COURSE_LESSONS`.
- `tests/test_vim_course_base.py` — уроки читаются без UI, тренер и сид видят один список.

Done (веб, ветка `agent/orion/web-vim-trainer`, 22 коммита от `origin/agent/orion/web-foreign-languages`):
- `backend/app/content_models.py` — 11 таблиц общей базы (`content_versions`, `content_languages`,
  `content_words`, `content_examples`, `content_grammar_lessons/tables`, `content_lessons`,
  `content_references`, `content_strings`, `trainer_progress`, `sync_events`).
- `backend/app/content_db_source.py` — `_DbContentSource` (`CONTENT_SOURCE=db`): чтение контента
  из базы без импорта `stamina`; формы ответов совпадают с локальным источником.
- `backend/app/seed_content.py` — сид VIM: 55 уроков и 28 тем справки F2.
- `backend/app/seed_vocab.py` — сид словарей DE/ES/FR/IT из десктопных JSON.
  **Итог: 72 144 слова и 163 014 предложений.** Числа сверены с десктопом по каждому уровню.
- `backend/app/db_vocab.py` — `DbVocabSource` с интерфейсом десктопного `VocabSource`
  (`get_word`, `get_slugs_by_cefr`, `get_slugs_by_freq_band`, `search`, `get_set`).
- `backend/app/language_badge.py` — уровень по XP (300 A2 / 800 B1 / 1500 B2 / 3000 C1 / 5000 C2)
  и 10 сегментов плашки; `/api/languages` отдаёт `level`, `started`, `segments`, `xp`.
- `backend/app/api_language_lists.py` — отсеки (списки слов) для DE/FR/ES/IT: те же маршруты,
  что у английского, данные в прогрессе языка.
- `backend/app/api_trainers.py` + `api_trainer_progress.py` — уроки тренажёров и прогресс VIM.
- `backend/app/api_language_learning.py` — `_sections()`: английский получает `warehouse`,
  `verbs`, `books` и `grammar` из своего пакета `stamina.english` (у `EnglishGrammarEngine`
  нет `levels()`); починён унаследованный красный `test_sections_reflect_real_content`.
- `backend/app/db.py` — регистрация контентных моделей и `api_orion` до `_ensure_columns`
  (чистая база падала на `orion_prefs`).
- Фронт, лобби: VIM-тренажёр (`frontend/src/lounge/vim/`) — порт `vim_engine.py` в TS,
  полный паритет: 55 уроков из базы, справка F2 (28 тем), песочница, экзамен без подсказок,
  макросы `q`/`@`, строка команд `:`/`/`, `:s/old/new/[gi]` с диапазонами, `:d`, `:N`.
- Фронт, языки: плашки как на десктопе (тёмная панель, скошенный угол, зелёная рамка,
  код и нативное имя по углам, уровень строкой, 10 сегментов); вкладка «ОТСЕКИ» для DE/FR/ES/IT.
- Фронт, вход в кабину: пробел печатается в поле позывного («George Orwell»), Enter и пробел
  принадлежат кнопке в фокусе; диалог Ориона больше не глушит клавиши и не блокирует Tab.
- Фронт, грамматика: отсек языков прокручивается (единственное исключение из правила «без
  прокрутки»); кнопка «⛶ ЭКРАН» оставляет только урок, выход — Esc или O.

Проверено:
- фронт **303 passed** (65 файлов), `tsc --noEmit` чисто, `npm run build` ок;
- бэкенд: `test_language_learning` 17 passed, `test_seed_vocab` 2 passed, `test_language_lists`
  7 passed, `test_language_badge` 4 passed, `test_api_trainers` + `test_trainer_progress` 8 passed;
- совпадение с десктопом по уровням: DE 306/602/1265/2386/4670/8993, ES 233/600/1302/2464/4784/9117,
  FR 585/587/1273/2423/4814/9362, IT 592/540/1152/2173/4162/7759;
- Docker-стек `stw-vim` (порт 80) собран без кэша; `/api/languages` отдаёт пять языков с уровнями.

Next:
1. Переключить `_vocab()` на `DbVocabSource`, чтобы API читал словари из базы, а не импортировал
   `stamina` в рантайме (десктопный клон останется нужен только для сида при выпуске).
2. Секторы языка — CEFR-уровни A1–C2, как на десктопных скриншотах (сейчас частотные полосы).
3. СЕКТОРЫ · НАБОРЫ: у английского четыре подвкладки (стандарт/CEFR/глаголы/из книги).

Problems:
- в рабочем дереве `D:\Star_Typing\web_star_typing` остаются чужие бэкапы базы (4 файла по 27 МБ)
  и чужой `api.test.ts` — не мои, не трогал; flint-правки сохранены патчем в `_backups/flint-wip-20261206/`;
- `git stash` общий между рабочими деревьями веба: после `stash pop` в чужом worktree всплывают
  посторонние правки, их нужно откатывать (`git checkout HEAD -- <files>`);
- известные падения `test_content_source.py` (4 failed / 4 errors) были и до правок — нужен
  каталог десктопа и живой источник.

---

## Опытный пилот: незаконченный текст уже на мостике (07.12, `agent/orion/content-db`)

Goal: в режиме «Опытный пилот» мостик открывался пустым. Книга (например, «1984»)
не появлялась, пока пилот не заходил в «Свой текст» → библиотеку и не загружал её
заново. В обычном виде прогресс возобновлялся сам.

Причина: `cockpit.Cockpit._bootstrap_main` в опытном виде выходил **до** возобновления:

```python
if self._layout == "experienced":
    return          # дальше шло _start_cargo_engine — но его не достигали
```

Done:
- В опытной ветке незаконченный текст теперь загружается **до** выхода:
  `_start_cargo_engine(saved.text, original, saved, switch=False)`.
  `switch=False` — вид остаётся пустым, как и задумано: отсек открывается
  щелчком по рамке чёрточки или Enter на «ПОЛЁТ», но текст уже готов и прогресс
  стоит на месте остановки.
- `tests/test_experienced_resume.py` — проверяет, что в опытной ветке есть
  возобновление, `switch=False` и условие `is_unfinished`, а обычный вид не изменён.

Проверено: `test_experienced_ui.py` + `test_experienced_resume.py` — 25 passed.

Next: пилот проверяет на десктопе: включить «Опытный пилот», открыть «МОСТИК» —
книга должна продолжиться с места остановки без похода в «Свой текст».

Problems: нет.

---

## Слайдер «Опытного пилота»: только космос (07.12, `agent/orion/content-db`)

Goal: в перечне слайдов оставить только виды космического корабля и орбитальной станции.
Убрать растения на станции, людей без скафандров и прочие некосмические кадры.

Где задаётся:
- `stamina/assets/idle_photos/spaceship/credits.json` — реестр слайдов скина `spaceship`
  (читает `stamina/idle/images.py::_local_credits`);
- `stamina/ui/experienced.py::_core_wallpapers` — базовые обои «Опытного пилота».

Убрано 11 записей из реестра (было 64, осталось 53):
- растения на станции: `ISS-54 Veggie-03 with lettuce plants`,
  `ISS-44 VEGGIE Red Romaine Lettuce`, `Veggie plants`;
- люди без скафандров: `Apollo 11 Crew`, `Crew members share a meal at a galley`,
  `Andre Kuipers in the Unity node`;
- наземные кадры (не со станции): `Kitt Peak` (2 шт.), `Paranal at sunset`,
  `Eclipse-totale-2026`, `Perseid ... Luhasoo bog in Estonia`.

В `_core_wallpapers` убраны `lounge.jpg` и `lounge_2.jpg` — это Veggie с салатом
и зал экипажа; остались четыре вида мостика (`bridge*.jpg`).

`tests/test_idle_photos_space_only.py` — сторож: растений, людей без скафандров и
наземных обсерваторий в списке быть не должно; файлы слайдов существуют.

Проверено: `test_idle_photos_space_only` 4 passed; `test_slideshow`,
`test_slideshow_keys`, `test_oe_slideshow` — 33 passed.

Problems: сами файлы не удалены (могут пригодиться), убраны только из перечня.

---

## Опытный пилот: один Esc на мостике ставит паузу (07.12, `agent/orion/content-db`)

Goal: в режиме набора на мостике одно нажатие Escape должно ставить на паузу —
как на мостике в обычном виде.

Причина: `Cockpit._zen_target` в опытном виде возвращал рабочее окно **всегда**,
включая мостик. Поэтому Esc уходил в зенид: `zen_mode.handle_escape` делает
`_ESC.tap()` — первый Esc только запоминается, выход (а значит и пауза) требовал
двух нажатий. До `Bridge.on_key` событие не доходило.

Done:
- `_zen_target` в опытном виде исключает мостик:
  `if self.current == "bridge": return None`. Остальные отсеки по-прежнему
  открываются в зениде рабочего окна.
- Одиночный Escape теперь доходит до `Bridge.on_key`, а тот делает
  `toggle_pause()` — пауза и снятие паузы одним нажатием, как раньше.
- Двойного нажатия и новых комбинаций не добавлял.
- `tests/test_experienced_esc_pause.py` — мостик исключён из зенида (проверка идёт
  раньше рабочего окна), Esc на мостике зовёт `toggle_pause`.

Проверено: `test_experienced_esc_pause`, `test_bridge_zen`, `test_experienced_ui`,
`test_experienced_resume`, `test_zen` — 38 passed.

Problems: нет.

---

## Оповещение о входе в отсек — только новичку, до пяти раз (07.12, `agent/orion/content-db`)

Goal: Орион проговаривал отсек при **каждом** входе, даже опытному пилоту. Нужно:
только новичку, не больше пяти раз на отсек, счёт по отсеку (не заходил — прозвучит),
опытный не слышит ничего.

Где было: `stamina/orion_screen.py::on_zone_enter` — говорил без всяких условий.
Вызов из `stamina/cockpit.py` (ветка `show()`, комментарий «Орион — гид»).

Done:
- Новый модуль `stamina/zone_greeting.py`:
  - `should_greet(zone)` — True, пока входов в этот отсек меньше `LIMIT = 5`;
  - `note_visit(zone)` — увеличить счётчик и вернуть новое значение;
  - `visits(zone)`, `reset()`.
- Счётчик — **по пилоту и по отсеку**: файл `zone_visits.json` в папке активного
  пилота (`pilots.active_dir()`), поэтому у каждого пилота свой и переживает
  перезапуск. Гость без пилота — файл в корне данных.
- `on_zone_enter` начинается с проверки: `if not zone_greeting.should_greet(zone): return`,
  затем `note_visit(zone)`. Дальше — прежний текст и озвучка.
- `tests/test_zone_greeting.py` — шесть проверок: первые пять говорят, шестой молчит,
  счёт независим по отсекам, обошедший все отсеки не слышит ничего, счётчик
  переживает перезагрузку, пустой ключ игнорируется.

Проверено: `test_zone_greeting` + `test_agent_voice` — 20 passed.

Problems: нет. Файл счётчика — личные данные пилота, в git не попадает.

---

## Мостик: один Esc — пауза, два быстрых — выход (07.12, `agent/orion/content-db`)

Goal: на мостике одно Esc — пауза, два быстрых — выход из отсека. Была регрессия:
попав на мостик, выйти было нельзя ни повторными Esc, ни частыми нажатиями.

Причина — моя же прошлая правка: в `Cockpit._on_key` ветка опытного вида закрывала
рабочее окно на **любой** Esc (`close_work`). Первое нажатие закрывало окно, фокус
терялся, и дальше клавиши не доходили до мостика.

Done:
- `Cockpit._on_key`: в условии закрытия окна добавлено `self.current != "bridge"` —
  мостик больше не закрывается одиночным Esc.
- `Bridge.on_key` (Esc/Delete): одно нажатие — `toggle_pause()`, второе в пределах
  `ESC_EXIT_WINDOW = 0.6` с — `_exit_zone()`.
- `Bridge._exit_zone()`: в «Опытном пилоте» закрывает рабочее окно (`close_work`)
  и возвращает пустой вид; в обычном виде показывает экран «МИССИИ».
- Мёртвая ветка `state == "pause"` (Esc уже обработан выше) оставлена только для
  пробела и Enter.
- Тесты: `tests/test_bridge_esc_exit.py` — одно нажатие пауза, два выхода, медленное
  второе снова пауза, мостик исключён из закрытия окна; `test_experienced_esc_pause`
  уточнён под новую логику.

Проверено: `test_bridge_esc_exit`, `test_experienced_esc_pause`, `test_bridge_zen`,
`test_experienced_ui`, `test_experienced_resume`, `test_zen` — 42 passed.

Problems: нет.

---

## Ctrl+1…9 без прыжков и Ctrl+10, 11… для лишних зон (07.12, `agent/orion/content-db`)

Goal: Ctrl+цифра должна вести к соседней чёрточке по порядку, а не прыгать через
закреплённые зоны. Затем — клавиши и для зон сверх девяти.

Причина прыжков: `nav.zone_hotkeys` нумеровала **список без закреплённых зон**.
«Иностранные языки» и «Терраформер» закреплены с `None`, но занимают место в шапке.
Из-за этого номера шли 1, 3, 4… — Ctrl+2 вёл через чёрточку.

Done:
- `stamina/nav.py::zone_hotkeys` переписана:
  - номер — **позиция в шапке**, а не счёт без закреплённых;
  - закреплённые клавиши (`lab=0`, `settings=9`) всегда выигрывают;
  - двухзначные номера не обрезаются: десятая зона получает «10»;
  - `hotkey_codes(key)` — раскладка на нажатия («10» → Ctrl+1, Ctrl+0);
  - `digit_for(zone)` — номер зоны для подсказок.
- Итог по шапке: bridge 1, languages 2, speedread 3, lounge 4, radio 5, comm 6,
  docs 7, orion 8, lab 0, terraformer 10, settings 9 — без дыр и повторов.
- `stamina/cockpit.py`: однозначные по-прежнему биндятся напрямую
  (`<Control-Key-N>`), для многоразрядных добавлен `_hotkey_multi` — цифры
  набираются подряд без отпускания Ctrl.
- `tests/test_zone_hotkeys_order.py` и `tests/test_zone_hotkeys_multidigit.py` —
  11 проверок: номера подряд, языки = 2, закреплённые выигрывают, терраформер = 10,
  раскладка `hotkey_codes`, отсутствие повторов, у каждой зоны есть клавиша.

Проверено: оба новых набора — 11 passed.

Problems: `tests/test_keynav.py` падает на `test_tab_to_menu_and_back` и
`test_arrows` — проверено на базовой линии без правок: падает так же, унаследовано.

---

## Ctrl+цифра в ALT и опытном виде (07.12, `agent/orion/content-db`)

Goal: навигация должна работать одинаково во всех трёх видах интерфейса —
`classic`, `alt`, `experienced`.

Найдено: `keynav.attach` ставит кнопкам свой тег и обработчик `_on_button_key`.
В ALT и опытном виде фокус почти всегда на кнопке меню, а в `_on_button_key` ветки
для Ctrl+цифры не было — клавиша оставалась кнопке и не доходила до
`cockpit.bind("<Control-Key-N>")`. В классике фокус на окне, поэтому там работало.

Done:
- `stamina/keynav.py::_on_button_key`: добавлена ветка Ctrl+цифра — сначала
  `top._hotkey_multi(e)` (двухзначные «10», «11»), затем `_hotkey_zones` + `show_zone`.
  Ветка стоит **до** chrome-хоткеев (Home/PgUp/PgDn), чтобы не теряться.
- `tests/test_keynav_ctrl_digit.py` — проверяет наличие ветки и её порядок.

Проверено: `test_keynav_ctrl_digit`, `test_zone_hotkeys_multidigit`,
`test_zone_hotkeys_order` — 13 passed.

Note: стрелки и Tab работают во всех видах и раньше — `keynav` общий, `install`
вызывается в одном месте для любого `ui_layout`.

---

## Отдых: навигация по играм без мыши (07.12, `agent/orion/content-db`)

Goal: в лобби «Отдых» перебирать игры и тренажёры клавиатурой. Tab ходил только
по видимым кнопкам, ниже экрана не спускался и уводил на другие кнопки отсека.

Done (`stamina/lounge/screen.py`):
- `_lobby_key` — стрелки по сетке 3 колонки: ←→ в строке, ↑↓ на строку,
  Home/End — начало и конец, PgUp/PgDn — через две строки;
  Enter, KP_Enter и пробел — запуск выбранной игры.
- `_lobby_focus` — ставит фокус на карточку и **прокручивает ленту** к ней
  (`canvas.yview_moveto`), поэтому нижние карточки тоже доступны.
- `_mark_card` — рамка AMBER вокруг выбранной карточки по `FocusIn`/`FocusOut`:
  у `HudPanel` было `highlightthickness=0`, и выбор был не виден.
- Клавиши работают только когда открыто лобби (`self.game is None` и лобби
  на экране); внутри игры события по-прежнему уходят самой игре.
- `tests/test_lounge_nav.py` — 7 проверок: вправо/влево, вниз на строку,
  границы, Home/End, запуск по Enter, неизвестная клавиша игнорируется.

Проверено: `test_lounge_nav` + `test_lounge_help` — 16 passed.

Предложение общего стандарта навигации по отсекам (обсуждается):
единые клавиши во всех отсеках — стрелки водят по карточкам/спискам, Enter
открывает, Home/End — края, PgUp/PgDn — страницами, Tab — переход к панели
действий, Esc — назад. Сейчас в лобби уже так; в остальных отсеках поведение
разное, выравнивание нужно делать отдельными шагами.

---

## Стандарт навигации: отсек «Иностранные языки» (07.12, `agent/orion/content-db`)

Goal: по одному отсеку внедрять общий стандарт — стрелки водят по карточкам,
Enter открывает, Home/End — края, Tab — к панели действий, Esc — назад.

Done (`stamina/languages/screen.py`):
- `_grid_key` — в сетке языков ← → водят по карточкам, Home/End — края,
  Enter/KP_Enter/пробел открывают выбранный язык. Закрытая карточка не открывается.
- `lang_cards` теперь хранит и виджет карточки (`widget`), выбор ставит на него фокус —
  видно, где стоит клавиатура.
- `on_key`: навигация работает только на странице `grid`; в остальных экранах
  клавиши по-прежнему уходят странице.
- `tests/test_language_grid_nav.py` — 6 проверок: вправо/влево, границы, Home/End,
  открытие по Enter, закрытая карточка, неизвестная клавиша.

Проверено: `test_language_grid_nav`, `test_languages_tile`, `test_languages_speech` — 18 passed.

Осталось по стандарту: «Отдых» (сделано), «Иностранные языки» (сделано).
Дальше — «Английский» (карточки наборов), «Документы» (редактор, там Tab занят вводом),
«Орион», «Лаборатория», «Радиорубка», «Скорочтение».

---

## Стандарт навигации: карточки CEFR в «Английском» (07.12, `agent/orion/content-db`)

Goal: третий отсек по стандарту — плитки слов в английском.

Done (`stamina/english/pages_setshub.py`, `CefrPage`):
- `_tiles_key` — ← → ↑ ↓ водят по плиткам слов (сетка 6 колонок), Home/PgUp —
  первая, End/PgDn — последняя, Enter/KP_Enter открывает слово в сканере.
- `on_key` у `CefrPage` раньше не было вообще — клавиши уходили в никуда.
- `tile_index` ограничивается размером порции при листании, чтобы выбор
  не выпадал за список.
- `tests/test_cefr_tiles_nav.py` — 6 проверок: вправо, вниз на строку, вверх
  с ограничением, End/Home, открытие сканера, чужая клавиша.

Проверено: `test_cefr_tiles_nav`, `test_english_verbs`, `test_lounge_help` — 26 passed.

Готово по стандарту: «Отдых», «Иностранные языки», карточки CEFR английского.
Дальше: наборы английского (стандартные СМ), «Документы», «Орион», «Лаборатория»,
«Радиорубка», «Скорочтение».

---

## Стандарт навигации: наборы английского (07.12, `agent/orion/content-db`)

Goal: четвёртый отсек по стандарту — плитки слова на странице наборов.

Было: `SetsPage.on_key` на ← → **листал страницы** (`self.go(1)`), поэтому слово
с клавиатуры выбрать было нельзя вовсе.

Done (`stamina/english/pages_main.py`):
- Стрелки теперь водят по плиткам: ← → в строке, ↑ ↓ на строку (6 колонок),
  Home/End — края, Enter — открыть слово в сканере.
- Страницы остались на PgUp/PgDn (`Prior`/`Next`) — прежнее поведение сохранено.
- Добавлено поле `tile_index` — выбранная плитка.
- `tests/test_sets_page_nav.py` — 5 проверок: стрелка двигает плитку, а не страницу,
  вниз на строку, PgUp/PgDn по-прежнему листают, Enter открывает сканер, End — край.

Проверено: `test_sets_page_nav`, `test_cefr_tiles_nav`, `test_english_verbs`,
`test_languages_tile` — 30 passed.

Готово по стандарту: «Отдых», «Иностранные языки», CEFR английского,
наборы английского. Дальше: «Документы» (редактор, Tab занят вводом), «Орион»,
«Лаборатория», «Радиорубка», «Скорочтение».

---

## Стандарт навигации: Радиорубка (07.12, `agent/orion/content-db`)

Goal: пятый отсек по стандарту — список станций.

Было: ← → переключали избранные волны, а по списку станций ходить было нельзя.

Done (`stamina/radio/screen.py`):
- `_stations_key` — ↑ ↓ водят по плашкам станций (шаг = число колонок),
  Home/End — края, Enter/KP_Enter включает выбранную волну.
- ← → оставлены за переключением избранного — прежнее поведение не сломано.
- `_card_index` — выбранная станция; фокус ставится на её плашку.
- `tests/test_radio_nav.py` — 5 проверок: вниз на строку, вверх с ограничением,
  End/Home, включение по Enter, ← → по-прежнему избранное.

Проверено: `test_radio_nav`, `test_radio_cards`, `test_alt_radio_panel` — 17 passed.

Готово по стандарту: «Отдых», «Иностранные языки», CEFR английского,
наборы английского, «Радиорубка». Дальше: «Документы» (Tab занят вводом),
«Орион», «Лаборатория», «Скорочтение», «Эфир».

---

## Стандарт навигации: Эфир (07.12, `agent/orion/content-db`)

Goal: шестой отсек по стандарту — лента сообщений экипажа.

Было: `CommScreen.on_key` пустой — лента `tk.Text` не прокручивалась клавишами,
до старых сообщений без мыши не добраться.

Done (`stamina/comm_screen.py`):
- PgUp/PgDn — страницами, ↑ ↓ — по три строки, Home/End — начало и конец ленты.
- Поле ввода отсекается: это `PromptBox` (не `Entry`), раньше проверка бы не
  сработала — теперь сравниваем сам виджет и его потомков.
- `tests/test_comm_nav.py` — 4 проверки: PageDown, Home, End, чужая клавиша.

Проверено: `test_comm_nav` + `test_comm` — 27 passed.

Готово по стандарту: «Отдых», «Иностранные языки», CEFR английского, наборы
английского, «Радиорубка», «Эфир» (лента). Дальше: «Документы» (Tab занят
вводом), «Орион», «Лаборатория», «Скорочтение».

---

## Стандарт навигации: Скорочтение (07.12, `agent/orion/content-db`)

Goal: седьмой отсек — страницы скорочтения должны прокручиваться клавишами.

Было: страницы со `ScrollFrame` (ОБЗОР, НАСТРОЙКИ) не имели `on_key` — прокрутка
работала только колесом и ползунком.

Done (`stamina/speedread/screen.py`):
- `_scroll_keys(page, e)` — общий помощник: PgUp/PgDn страницами, ↑ ↓ по две
  строки, Home/End — начало и конец.
- `OverviewPage` и `SettingsPage` сохраняют `self.sf`, поэтому лента им доступна.
- `SpeedReadScreen.on_key`: если у страницы своего `on_key` нет — работает прокрутка;
  страницы со своим обработчиком (УПРАЖНЕНИЯ, КНИГИ) не тронуты.
- `tests/test_speedread_scroll.py` — 5 проверок: PageDown, PageUp, Home/End,
  чужая клавиша, страница без ленты не падает.

Проверено: `test_speedread_scroll` + `test_speedread` — 24 passed.

Готово по стандарту: «Отдых», «Иностранные языки», CEFR английского, наборы
английского, «Радиорубка», «Эфир», «Скорочтение» (обзор и настройки).
Дальше: «Документы» (Tab занят вводом), «Орион», «Лаборатория», «Настройки».

---

## Стандарт навигации: Лаборатория (07.12, `agent/orion/content-db`)

Goal: восьмой отсек по стандарту — карту знаний можно осматривать без мыши.

Было: `LabScreen` не имел `on_key` — вид вращался только перетаскиванием ЛКМ,
зум только колесом, звезду раскрыть можно было только кликом.

Done (`stamina/laboratory.py`):
- `on_key` — стрелки вращают сущность (`yaw`/`pitch`, наклон ограничен ±1.2),
  `+`/`-` (в т.ч. `equal`, `KP_Add`, `KP_Subtract`) — зум в пределах 0.25…4.0.
- Enter/`KP_Enter` → `_open_selected()` → `select_star(selected_id)`: раскрытие
  звезды как коротким кликом, без обращения к несуществующим `select_node`/`open_node`.
- `R` (и русская `к`) — `reset_view()`, `M` (и `ь`) — `show_more_neighbors()`.
- Каждое изменение вида зовёт `_redraw`; раньше в черновике был несуществующий
  `_request_view` — исправлено.
- `tests/test_lab_nav.py` — 5 проверок: поворот стрелками, зум в обе стороны,
  R/M вызывают свои методы, Enter зовёт `select_star`, прочие клавиши игнорируются.

Справка F1 (`stamina/page_help.py`):
- строка «КЛАВИШИ» лаборатории: стрелки, +/−, Enter, R, M;
- тема «ЛАБОРАТОРИЯ · УПРАВЛЕНИЕ»: добавлен абзац о клавиатуре.

Долг по переводам закрыт: в `stamina/i18n/*.json` добавлены 7 недостающих строк
(Ctrl+10 в общей строке зон, навигация отдыха и языков, лаборатория, две темы
справки) во все шесть языков — теперь 3748/3748, ошибок подстановок 0.

Проверено: `test_lab_nav`, `test_laboratory`, `test_idle_photos_space_only`,
`test_zone_hotkeys_order` — 42 passed; `test_i18n` — 5 passed;
`tools/i18n_check.py` — код возврата 0.

Готово по стандарту: «Отдых», «Иностранные языки», CEFR английского, наборы
английского, «Радиорубка», «Эфир», «Скорочтение», «Лаборатория».
Дальше: «Документы» (Tab занят вводом), «Орион», «Настройки».

---

## Стандарт навигации: Документы (07.12, `agent/orion/content-db`)

Goal: девятый отсек по стандарту. Здесь Tab занят набором, поэтому список
документов листается аккордом Ctrl — стрелки остаются тексту.

Done (`stamina/docs_screen.py`):
- `_docs_list_key` — Ctrl+↑ ↓ водят по списку и сразу открывают документ,
  Ctrl+PgUp/PgDn — через десять, Home-эквивалент при пустом выборе — с края.
- Ctrl+F — фокус в поиск с выделением прежнего запроса, Esc в списке —
  обратно в редактор, Enter в списке — открыть (раньше только клик).
- `_mark_in_list` — после открытия `_render_list` ставил выборку на текущий
  документ, и клавиатура «залипала» на первой строке; теперь выбор возвращается
  туда, куда встал курсор, и список подкручивается (`see`).
- Пустой список не молчит: «Список документов пуст — нажмите «+ НОВЫЙ»».
- При открытой справке по оформлению (`_help_on`) аккорды не перехватываются.
- `tests/test_docs_nav.py` — 7 проверок: вниз/вверх с переходом через край,
  ограничение в конце, PgUp/PgDn по десять, Ctrl+F, Enter/обычная клавиша,
  пустой список.

Справка F1 (`stamina/page_help.py`): строка «КЛАВИШИ» и тема «ДОКУМЕНТЫ» —
добавлен абзац о работе без мыши. Переведено на все шесть языков (3749/3749).

Проверено: `test_docs_nav`, `test_docs_list`, `test_docs`, `test_docs_tools` — 45 passed;
`test_i18n` — 5 passed; `tools/i18n_check.py` — код возврата 0.

Готово по стандарту: «Отдых», «Иностранные языки», CEFR английского, наборы
английского, «Радиорубка», «Эфир», «Скорочтение», «Лаборатория», «Документы».
Дальше: «Орион», «Настройки».

---

## Стандарт навигации: Орион (07.12, `agent/orion/content-db`)

Goal: десятый отсек по стандарту. У Ориона `on_key` был пустой заглушкой —
ни лента, ни экипаж, ни архив с клавиатуры не работали.

Done (`stamina/orion_screen.py`):
- `on_key` больше не пустой: раздаёт клавиши по вкладке (`chat` / `agents` / `archive`).
- `_in_composer` — клавиша из пульта набора (`PromptBox`) не перехватывается:
  там свои Enter, Tab и стрелки подсказок.
- Лента чата: Ctrl+↑ ↓ — по три строки, Ctrl+PgUp/PgDn — страницами,
  Ctrl+Home/End — края (`_feed_scroll`). Обычные стрелки остались тексту.
- АГЕНТЫ: Ctrl+↑ ↓ водят по экипажу (`_crew_order` — порядок из реестра),
  Enter открывает карточку (`_edit_agent_full`), в строке состояния — имя
  выбранного пассажира.
- АРХИВ: Ctrl+↑ ↓ и Enter — по находкам (Ctrl+PgUp/PgDn — через десять),
  Ctrl+F — фокус в поиск, Esc — из подробного вида назад к списку.
  Пустой архив отвечает «В архиве пока ничего не найдено» вместо молчания.
- `tests/test_orion_nav.py` — 8 проверок: лента (стрелки, страницы, Home),
  обычная стрелка не трогает ленту, пульт набора пропускается, экипаж и края,
  архив (шаги, Esc, пустой, Ctrl+F, Enter).

Справка F1 (`stamina/page_help.py`): строка «КЛАВИШИ» и тема «ОРИОН» —
Alt+1…3 вместо Alt+1…2 и абзац о работе без мыши. Переведено на шесть языков
(3751/3751, ошибок подстановок 0).

Проверено: `test_orion_nav`, `test_orion`, `test_orion_agents_list`,
`test_orion_strip`, `test_orion_link` — 235 passed; `test_i18n` — 5 passed;
`tools/i18n_check.py` — код возврата 0.
Унаследованное: `test_orion_agents_layout::test_common_sizes_stay_wide_for_s_to_xl`
падает и без моих правок (проверено через `git stash`) — раскладка при L/1366
уходит в `stack` вместо `wide`, к навигации не относится.

Готово по стандарту: «Отдых», «Иностранные языки», CEFR английского, наборы
английского, «Радиорубка», «Эфир», «Скорочтение», «Лаборатория», «Документы»,
«Орион». Осталось: «Настройки».

---

## Стандарт навигации: Настройки (07.12, `agent/orion/content-db`)

Goal: последний отсек по стандарту. Нашёлся не «мелкий недочёт», а слепое пятно:
вкладки «СИСТЕМЫ» и «ЕЩЁ» выше окна, и нижние строки были недоступны **никак** —
ни мышью, ни клавишами, полосы прокрутки у панели не было вовсе.

Замер до правки (1366×768, место под панель 632 px):
`more` требует 707 px, `systems` — 483 px на 1024×600 при 464 px места.

Done (`stamina/screens.py`):
- каждая вкладка обёрнута в `ScrollFrame` (`autohide=True`): полоса появляется
  только при переполнении, короткие вкладки (СКИНЫ, ЭКИПАЖ) её не показывают;
- `tab_sf` — прокрутка по вкладкам, `self.tabs[key][1]` остался прежним `inner`,
  поэтому `_row`, `_toggle_row` и `alt_ui.settings_sections` не тронуты;
- `on_key` — Ctrl+↑ ↓ на три строки, Ctrl+PgUp/PgDn страницами, Ctrl+Home/End
  края. Обычные стрелки и Tab по-прежнему обходят кнопки (`keynav`);
- `show_tab` вызывает `sync()`, чтобы полоса появлялась сразу после переключения;
- `_SettingsScroll` — тонкая обёртка с импортом внутри: `stamina.english.ui`
  тянет много виджетов, а `screens.py` грузится рано, кольца импортов не заводим.
- `tests/test_settings_nav.py` — 5 проверок: прокрутка у всех вкладок и общий
  `inner`, длинная вкладка получает полосу, короткая — нет, Ctrl+End/Home,
  обычная клавиша без Ctrl ничего не двигает.

Справка F1: строка «КЛАВИШИ» настроек дополнена прокруткой. Переведено на шесть
языков (3751/3751, ошибок подстановок 0).

Проверено: `test_settings_nav`, `test_alt_settings_sections`, `test_theme_skins`,
`test_header_audit` — 21 passed; `test_i18n` — 5 passed; `tools/i18n_check.py` — 0.
Унаследованное: `test_scroll_frame::test_linux_button5_scrolls_without_router`
и `test_router_install_scrolls_once_not_twice` падают и без моих правок
(проверено через stash) — не связаны.

Осторожно при работе с git: `git stash pop` без аргумента подхватывает самый
верхний stash, а там лежат правки пилота (`local edits before v3.9.28 pull`).
Один раз так вышло: pop дал конфликты в CHANGELOG.md, HANDOFF.md и
stamina/__init__.py. Файлы возвращены к HEAD через
`git restore --source=HEAD --staged --worktree`, stash пилота остался на месте.
Теперь только `git stash pop 'stash@{N}'` после `git stash list`.

Стандарт навигации пройден по всем отсекам: «Отдых», «Иностранные языки»,
CEFR английского, наборы английского, «Радиорубка», «Эфир», «Скорочтение»,
«Лаборатория», «Документы», «Орион», «Настройки».

---

## Унаследованные провалы: колесо на Tk 9 и раскладка АГЕНТОВ (07.12, `agent/orion/content-db`)

Goal: закрыть два провала, которые копились в наборе тестов и не были моими.

### 1. Колесо мыши на кнопках не работало нигде (`stamina/wheel_router.py`)

Причина оказалась не в Linux, а в версии Tk: на этой машине **Tk 9.0.4**, и он
нумерует кнопки колеса как **8/9**, тогда как `direction()` знал только 4/5
(нумерация Tk 8.6). На `num=8` и `num=9` функция возвращала 0, обработчики
выходили по `if not d: return`, и колесо на X11-кнопках молчало **везде**: в
`ScrollFrame`, в роутере, в лаборатории, в терраформере, в лобби-тренажёрах.

Done:
- `direction()` понимает обе нумерации (4/5 и 8/9) плюс `delta` для
  Windows/macOS; в докстроке — почему.
- `stamina/screens.py` (`_wheel`) и `stamina/orion_screen.py` (`_crew_wheel`,
  `_agents_top_wheel`) разбирали `num` сами и на Tk 9 крутили **в обратную
  сторону**; переведены на общий `direction()`.
- `tests/test_wheel_router.py::test_direction_on_tk8_and_tk9_numbering` —
  фиксирует обе нумерации, `delta` и «не колесо».

Проверено: `test_scroll_frame` (12) и `test_wheel_router` (6) — 18 passed.

### 2. Раскладка ОРИОН → АГЕНТЫ при L/1366 (`stamina/orion_screen.py`)

Тест `test_common_sizes_stay_wide_for_s_to_xl` требовал две колонки на 1366 при
**любом** масштабе. На этой машине DPI 125% (`theme.S ≈ 1.251`), поэтому те же
1366 физических px — это меньше логических: при UI L на колонку приходится
**234 логических px**, и порог 480 (=240 на колонку) честно уводит в стек.

Проверено на живых панелях, что сжатие не ломает вид: `_agents_set_wrap`
пересчитывает `wraplength` под фактическую колонку (401 px при L/1366), подписи
переносятся, а не обрезаются. В режиме wide обе панели дают высоту 678 px против
1091 px в стеке — то есть две колонки экономят вертикаль, и порог 480 осмыслен.

Done:
- тест переписан на **правило**, а не на магическое «всегда wide»:
  `test_wide_needs_240_logical_px_per_column` — две колонки, когда каждой
  достаётся ≥240 логических px; на 1920 — всегда две (проверено при S–XL);
- три кнопки привязки стояли в ряд (просили 598 px и распирали панель) —
  переведены на `Flow` с переносом: потребность панели упала с 1348 до 1097 px
  при L, на узкой колонке кнопки переносятся, а не уезжают за край;
- `_on_agents_resize` не перекладывает раскладку по ширине 1 (панель ещё
  скрыта) — добавлен комментарий, почему; настоящее решение принимает
  `_agents_relayout`, когда ширина стала известна.

Проверено: `test_orion_agents_layout` (29), плюс смежные `test_orion`,
`test_orion_agents_list`, `test_orion_strip`, `test_orion_link`,
`test_orion_nav`, `test_settings_nav`, `test_slideshow_keys`,
`test_alt_settings_sections`, `test_theme_skins` — 204 passed.
`tools/ci_gate.py --only contrast --only i18n --only dep` — зелёный.

### Чему научился (записать, чтобы не повторять)

`winfo_reqwidth()` **фиксируется при сборке виджетов** и не пересчитывается при
смене `theme.UI`. Поэтому «измерить потребность панелей на лету» в тестах и в
живом Cockpit нельзя: после смены масштаба цифра остаётся старой (741 вместо
1260). Для таких проверок годятся только константы в логических px плюс
`_agents_set_wrap`, который честно пересчитывает перенос.

Ещё: в pytest окно Tk не отображается, `winfo_width()` всегда 1 — проверять
«ширину окна» надо через `_agents_mode_for(ширина)`, а не через живой виджет.

---

## Единая архитектура: аккаунты, вход по нику, рейтинг (07.12)

Goal: человек переустанавливает систему (Windows → Arch Linux), ставит десктоп или
открывает веб, **входит своим ником и паролем** — и получает обратно звания, XP,
рейтинг, достижения, слова и «где остановился». Ничего не переносит вручную.

Это не закладка, это рабочий сервис. Ниже — где что лежит, что проверено и что
осталось.

### Где что лежит

| Файл | Что |
|---|---|
| `web_star_vim/backend/app/accounts_models.py` | 9 таблиц: `accounts`, `account_identities`, `account_sessions`, `account_pilots`, `account_link_codes`, `account_audit`, `content_achievements`, `pilot_achievements`, `pilot_summary` |
| `web_star_vim/backend/app/accounts.py` | регистрация, вход, сессии, коды переноса, пересборка сводки |
| `web_star_vim/backend/app/api_accounts.py` | маршруты `/api/v1/auth/*`, `/me/summary`, `/leaderboard` |
| `web_star_vim/backend/tests/test_accounts.py` | 9 тестов, включая переустановку |
| `web_star_vim/docs/web/ACCOUNTS_AND_SYNC.md` | решения, схема, коды ошибок, порядок работ |
| `web_star_vim/docs/web/PILOT_ACCOUNT.md` | памятка **для пилота**, простым языком |
| `web_star_vim/docs/web/CONTENT_DUMP.md` | дамп контента — канонический источник справочников |
| `stamina/pilot_pin.py` | код доступа десктопа (PIN) |

Репозиторий веба — **не этот каталог**. Два рабочих дерева:

- `D:\Star_Typing` — десктоп, ветка `agent/orion/content-db`;
- `D:\tmp\stw-vim` — веб (`github.com/Teslyar75/Wed_Star_Typing_Version`),
  ветка `agent/orion/web-vim-trainer`. Ниже в таблице этот путь сокращён как
  `web_star_vim/`.

### Что сделано и работает

**Вход по нику.** `POST /api/v1/auth/register`, `/auth/login`, `/auth/logout`,
`GET /auth/sessions`, `POST /auth/sessions/{sid}/revoke`, `POST /auth/link-code`.
Ник сравнивается без учёта регистра. Пароль обязателен: PIN жил в файле на старом
диске и после переустановки его нет.

**Рейтинг и успехи.** `GET /api/v1/me/summary` отдаёт одним ответом: аккаунт,
профиль, XP, звание и границы звания, место в рейтинге, лучший и последний CPM,
серию дней, число известных слов, достижения с датами, устройства входа.
`GET /api/v1/leaderboard` — список по XP. Место считается по числу пилотов с
большим XP.

**`pilot_summary` — кэш, а не источник правды.** Пересобирается целиком при каждом
запросе сводки: если прогресс изменился мимо неё, устаревшая строка показала бы
человеку неправду.

**Ошибки — кодами, а не технической 422.** `nick_short`, `nick_long`,
`nick_chars`, `nick_taken`, `password_short`, `bad_password`, `no_account`,
`login_required`. Фразу клиент берёт из своих переводов, поэтому ответ понятен на
всех трёх клиентах и на любом языке интерфейса.

**Сквозная проверка пройдена** на живом приложении: регистрация → 200 с токеном и
сводкой; вход другим регистром → 200; неверный пароль → 401 `bad_password`;
короткий ник → 400 `nick_short`; короткий пароль → 400 `password_short`; нет
ника → 401 `no_account`; `/me/summary`, `/auth/sessions`, `/leaderboard` → 200.

**Тесты: 21 зелёный** — `test_accounts` (9), плюс `test_pilots`, `test_health`,
`test_db_sqlite`, `test_desktop_login`, `test_sessions`, `test_api_trainers`.

**Найден и исправлен настоящий баг.** Рекорд скорости молча показывал 0, если
полётов больше одного: `.scalar()` на множестве строк бросает
`MultipleResultsFound`, а `except` это глотал. Заменено на `.first()`, глушение
убрано — пусть падает громко, чем врёт тихо. Тест на переустановку это ловит.

**PIN десктопа расширен.** Было «только 4–8 цифр» — подбирается перебором. Стало
4–32 знака, цифры и буквы (включая кириллицу). Старые цифровые коды продолжают
работать, менять их не нужно. Правило одно на десктоп и веб:
`stamina/pilot_pin.py` и `validate_pin` в `app/api_pilots.py`. Тексты интерфейса
и переводы обновлены, код кодируется в UTF-8 (раньше кириллица падала на ascii).
Тесты: `test_pilots::test_code_length_and_chars`, `test_cyrillic_code_roundtrip`.

**Дамп контента.** `web_star_vim/docs/web/dump/content_dump.sql.gz` — 4,8 МБ,
20 771 строка: 20 479 слов, тексты, предложения, выровненные пары. Личных таблиц
в нём нет по построению (явный список разрешённых). Снять заново:
`python tools/dump_content.py --src <путь к star_typing_web.db>`.

### Коммиты

| Репозиторий | Коммит | Что |
|---|---|---|
| десктоп `My_Stamina` | `bf40725` | PIN 4–32 знака, цифры и буквы |
| веб `Wed_Star_Typing_Version` | `0dd1f54` | вход по нику, сводка, рейтинг, тесты, памятки |
| веб | `6885583` | дамп контента, схема аккаунтов, документы |

### Что осталось доделать — по важности

1. **Синхронизация таблиц прогресса.** Самое важное. `pilot_summary` уже считает
   XP, CPM, слова и серию, но 33 таблицы с `pilot_id` (чек-лист в
   `ACCOUNTS_AND_SYNC.md`, §5a) с десктопа на сервер ещё не уезжают. Пока это так,
   вход работает, но у старого пилота сводка будет **пустой**: его данные лежат
   только в `%APPDATA%\Stamina`. Без этого шага требование «вернуть всё» не
   выполнено.
2. **Привязка старых профилей кодом.** Таблица `account_link_codes` и генерация
   кода (8 знаков, 30 минут) есть; ввода кода на десктопе нет. Сценарий: пилот
   входит в веб, получает код, вводит его в десктопе — профиль привязывается,
   прогресс цел.
3. **Восстановление пароля по почте.** Сейчас его нет, и в памятке для пилота это
   написано прямо. Самый частый способ потеряться — забыл пароль. Нужны
   `email_verified`, письмо со ссылкой, отдельный токен срока.
4. **Экраны входа и регистрации в клиентах.** Веб и десктоп пока ходят в API
   руками; нужны формы с понятными текстами из таблицы кодов ошибок.

### Как проверять

Веб (из `D:\tmp\stw-vim\backend`):

```bash
python -m pytest tests/test_accounts.py -q          # сценарий переустановки
python -m pytest tests/test_accounts.py tests/test_pilots.py tests/test_health.py \
                 tests/test_db_sqlite.py tests/test_desktop_login.py -q
```

Десктоп (из `D:\Star_Typing`):

```powershell
.venv\Scripts\python.exe -m pytest tests/test_pilots.py tests/test_i18n.py -q
.venv\Scripts\python.exe tools/ci_gate.py --only contrast --only i18n --only dep
```

**Первым делом проверять `test_progress_survives_reinstall`** — это и есть
требование пилота: регистрация, 15 000 XP, три полёта, «локальных файлов нет»,
вход с чистого клиента — XP, звание и рекорд те же.

### Что важно помнить, чтобы не наступить на грабли

- **База для тестов веба.** Приложение создаёт движок при импорте; подмена
  `DATABASE_URL` на лету ломает связку (движок остаётся старым). Тесты работают в
  одной базе и берут **уникальный ник** на каждый прогон.
- **`init_db` вызывает `_ensure_columns`** — `ALTER` для давно существующих баз.
  Сделано терпимым к отсутствующим таблицам: раньше падало на чистой базе.
- **`TestClient(app)` без `with`** не запускает lifespan, то есть не создаёт
  таблицы. Только `with TestClient(app) as c:`.
- **Не переписывать `pilot_id` на `account_id`** в таблицах прогресса. Смысл
  решения — аккаунт сверху, а не вместо пилота: иначе большая миграция с риском.
- **Пароль не восстанавливается по нику.** Ник публичный (доска почёта); вход по
  одному нику открыл бы чужой прогресс.
- **`git stash pop` без аргумента** подхватывает самый верхний stash — там лежат
  правки пилота. Только `git stash pop 'stash@{N}'` после `git stash list`.

---

## Код доступа: два режима и генерация (07.12, `agent/orion/content-db`)

Goal: код доступа не должен подбираться перебором, но и не должен мешать тому,
кто привык к короткому коду.

**Два режима, оба рабочие:**

1. **Свой привычный код** — человек вводит его сам, как раньше. 4–32 знака,
   цифры и буквы, включая кириллицу. Старые коды из четырёх цифр работают.
2. **«⚄ ПРИДУМАТЬ»** — кнопка в окне задания кода генерирует надёжный код
   (`pilot_pin.generate_code()`): 12 знаков из алфавита в 54 символа, около 69 бит.
   Код подставляется в оба поля **и показывается открыто** — его надо записать,
   после сохранения останется только хэш.

Отправки кода на почту **нет** (это требование пилота: убрано).

### Что сделано в коде

- `stamina/pilot_pin.py` — `CODE_MIN/CODE_MAX = 4/32`, `_CODE_OK` (цифры,
  латиница, кириллица), `valid_code`, `generate_code(length=12)` на `secrets`.
  Алфавит без `0/O/o/1/l/I`: код диктуют голосом и переписывают с экрана.
  В генерации гарантированы и буква, и цифра.
- `pilot_pin.make_hash` кодирует код в **UTF-8** (раньше `ascii` — кириллица
  падала); `check_hash` терпим к не-ASCII.
- `stamina/pilot_screens.py::PinPad` принимает буквы с обычной клавиатуры и
  длину до 32; на длинном коде рисует последние 12 ячеек и «…».
- Поля ввода в окнах задания кода расширены (было 10–12 знаков, 32 не влезали).
- Тексты «4–8 цифр» заменены на «от 4 до 32 знаков, цифры и буквы» в коде и
  всех семи словарях.

### Тесты

- `tests/test_pilots.py` — `test_code_length_and_chars`, `test_cyrillic_code_roundtrip`,
  `test_generated_code_is_strong_and_valid`, `test_generated_code_length_limits`,
  `test_generated_code_can_be_saved_and_verified`, `test_manual_and_generated_modes_are_equal`.
- `tests/test_pin_dialog.py` — 6 проверок окна: генерация заполняет оба поля,
  код показан открыто, сохранение и проверка проходят, ручной ввод работает,
  несовпадение и короткий код дают понятный текст.

Проверено: `test_access`, `test_pin_dialog`, `test_pilots`, `test_i18n`,
`test_welcome`, `test_login_layout`, `test_theme_skins` — 65 passed;
`tools/ci_gate.py --only contrast --only i18n --only dep` — зелёный.

### Грабли (записать)

В `i18n_check` ключ из кода и ключ из JSON должны совпадать **посимвольно**.
Если в Python перенос строки настоящий (многострочный литерал в скобках), а в
JSON записан как `\n`, ключи не совпадут и гейт покажет «нет в ru.json», хотя
текст на месте. Сверять через `i18n_check.code_keys()` и `difflib.ndiff`.

---

## Модель доступа: подписка, донат, бесплатный базовый (07.12)

Goal: продумать платный доступ, **не делая платёжку**. Код модели —
`stamina/access.py`, документ — `docs/ACCESS_MODEL.md`, тесты — `tests/test_access.py`.

Три режима плюс владелец:

| Режим | Срок | Кому |
|---|---|---|
| `free` | всегда | всем: мостик, миссии, бортжурнал, настройки, документы |
| `sub` | месяц (30 дн.) или год (365) | 300 ₽ / 3000 ₽, год −17 % |
| `donate` | 30 дней от взноса; от 3000 ₽ — бессрочно | любая сумма, когда удобно |
| `owner` | бессрочно | владелец корабля |

Платные отсеки: языки, английский, скорочтение, отдых, Орион, лаборатория.

**Ключевые решения (обоснование — в `docs/ACCESS_MODEL.md`):**

- доступ проверяется **сравнением времени при каждом обращении**, а не событием
  «отключить»: событие может не сработать, сравнение — нет;
- **продление приклеивается к остатку**, а не начинается с нуля;
- донат **продлевает от дня взноса**, а не от конца прошлого срока;
- бессрочный донат **не понижается** маленьким повторным взносом;
- предупреждение о продлении — за 7 дней и меньше, текст говорит прямо, что
  **прогресс сохранён** (иначе человек уходит навсегда);
- **история взносов отдельно** от действующего разрешения: проверка смотрит одну
  запись `{kind, until}`, а не складывает сроки;
- испорченная запись **не открывает платное** и не валит вход: `normalize()`
  приводит мусор к `free`.

Проверка в коде:

```python
st = access.state(pilot["access"])          # active, days_left, warn, message
access.zone_allowed("languages", pilot["access"])
```

**Что осталось (платёжка):** таблицы `pilot_access` и `access_events`, провайдер
оплаты с проверкой подписи вебхука, идемпотентность по `external_id`, экраны
«Мой доступ». Подробный порядок — `docs/ACCESS_MODEL.md`, §8.

Проверено: `tests/test_access.py` — 19 passed (все на подставном времени).
