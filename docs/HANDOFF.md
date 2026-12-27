# Handoff

Обновлено: 2026-12-16. Это краткая передача текущего состояния, не журнал работ.
Правила репозитория и порядок работы — в [`AGENTS.md`](../AGENTS.md).

## Скины как разные миры, смена на лету, оболочка пилота (26.12.2026)

Goal: скины отличаются идеей, а не краской; смена без перезапуска и входа; «Опытный пилот» поверх любого скина; навигация занимает меньше места.

Done: `stamina/{live,reskin,skinkit,bridge_layouts,tips}.py`; `kit`, `idea`, `voice`, звания в `themes/*.json`; ключи `pilot_shell`, `nav_collapsed`; F10 — оболочка, F8 — меню; тесты `tests/test_reskin.py`. Описание — `docs/skins/SKINS.md`.

Decisions: оболочка — отдельный ключ, а не третий вид; меню в классике по умолчанию свёрнуто в значки с подписью при наведении; язык интерфейса по-прежнему меняется с перезапуском.

Next: слова пяти новых голосов есть на ru/uk/en/de, для es/fr/it — базовый словарь; веб-версия и узел карты `core-themes` ещё описывают прежние скины.

---

## Курсы и тренажёры «Отдыха» (25.12.2026, ветка `agent/claude/lounge-courses`)

Goal: тренажёры VIM, Docker, Linux, PowerShell действительно учат; новые курсы SQL, MongoDB, Python, Go, Data Science, ML, нейросети, PyTorch.

Done: узел карты `ship-lounge-courses`; курсы — `stamina/lounge/courses/`, экран — `course_game.py`; общий класс терминалов — `terminal_game.py`, миссии — `terminal_missions.py`; стенды `linux_sim.py`, `ps_sim.py`; исправлены движок VIM и потеря прогресса.

Decisions: ответ в условии миссии не пишем; Python ученика — отдельный процесс, библиотеки — только по кнопке в `course_libs`; Go — свой интерпретатор без дженериков.

Problems: семь заданий курса PyTorch не прогонялись — на машине нет `torch`. Тексты курсов только на русском, интерфейс — на семи языках.

Next: слить ветку; прогнать PyTorch после установки `torch`; пересеять контент веба.

---

## Связь с «Мобильным модулем» (23.12.2026, ветка `agent/claude/module-integration`)

Goal: My_Stamina, веб и New_MyLingoStar работают одним пилотом с общим прогрессом.

Done: `stamina/mobile_module/{bridge,service,sync}.py`, новая сборка модуля, тесты, узел карты `lang-mobile-module`, описание `docs/mobile-module/INTEGRATION.md`.

Done (23.12, продолжение): разделы «Основной / Знаю / Не знаю»; «Свой текст» → «Из карточек слов» (`english/typing_cards.py`, `typing_cards_dialog.py`); перевод карточек на языке интерфейса (`english/glossing.py`, кэш `cache/glosses.json`). Узел карты — `bridge-own-text`.

Done (23.12, вечер): 4 группы вкладок в «Языках» (`english/screen.py` `GROUPS`); автосмена агента Ориона (`orion.py`: `spares`, `ask_spares`, `set_spare`, `auto_switch`; тесты `tests/test_orion_auto_switch.py`).

Next: проверить панель на Windows (WebView2); затем этап 2 — собственный экран «Путь» (A1–C2) на десктопе и в вебе; этап 3 — оптимизация, начиная с замеров.

## Текущая точка

- Основной каталог: `D:\Star_Typing`, локальная ветка `master`.
- Локальный `HEAD` `084520a` (13.12.2026) включает merge `agent/orion/sets-scanner`.
  PR/CI на GitHub отдельно не подтверждены.
- Десктопный проект находится здесь. Веб-репозиторий — `D:\Star Typing Web`,
  мобильный клиент — `D:\Star Typing Mobile`.

## Последние изменения

- **Наборы языков (13.12):** DE/FR/IT/ES используют экран английского; выбор
  CEFR остаётся на выбранной вкладке; набор IT Interview включает 579 слов.
  Проверки из `tests/test_cefr_levels_and_dev_set.py` и
  `tests/test_langs_new_ui.py` проходили до локального merge.
- **Веб без Docker (14.12):** ярлыки запуска и остановки используют
  `D:\Star Typing Web\start-web-nodocker.*` и `stop-web-nodocker.*`; локальные API
  и Vite используют порты 8000 и 5173. База — `backend/star_typing_web.db`;
  чтение данных десктопа через `DESKTOP_DATA_DIR` — только для переноса профиля.
  В `content_source.py` кэш контента сохранён между запросами, устранив
  многосекундные задержки карточек.
- **Expo на телефоне (16.12, последнее известное состояние):** ярлык
  «Star Typing Mobile» запускает `D:\Star Typing Mobile\start-mobile-nodocker.cmd`.
  Телефон должен быть в той же Wi-Fi сети; последним известным адресом ПК был
  `192.168.0.104`. API и Expo используют порты 8000 и 5173, правила Windows
  Firewall ограничены локальной сетью `192.168.0.0/24` (профиль Public).
  Сервисы были остановлены после проверки. Если IP изменился, обновить
  `EXPO_PUBLIC_API_URL` и адрес в настройках запуска; не открывать порты всему
  Интернету.

## Незавершённое и важные решения

- Проверить удалённый статус PR #88/#89 и CI: локальный merge есть, GitHub-статус
  не подтверждён.
- План аккаунтов из записи от 07.12 требует перепроверки: синхронизация таблиц
  прогресса, привязка старых профилей кодом, восстановление пароля и формы входа
  в клиентах. Детали в отдельной рабочей копии
  `D:\tmp\stw-vim\docs\web\ACCOUNTS_AND_SYNC.md` и
  `D:\tmp\stw-vim\docs\web\PILOT_ACCOUNT.md`.
- Платёжная часть не реализована; пока есть только модель доступа в
  [`ACCESS_MODEL.md`](ACCESS_MODEL.md). Не считать подписки и платежи работающими.
- Для переноса desktop → web сначала сверяться с картой и правилами в
  `AGENTS.md`; отдельный статус карты — [`graphify/HANDOFF.md`](graphify/HANDOFF.md),
  последняя указанная там дата обновления 04.12.2026.

## Проверки

Для быстрых проверок десктопа:

```powershell
.venv\Scripts\python.exe tools/ci_gate.py --only contrast --only i18n --only dep
.venv\Scripts\python.exe -m pytest tests/ -q
```

Для мобильного подключения запустить ярлык **Star Typing Mobile**; если он
недоступен:

```powershell
powershell -ExecutionPolicy Bypass -File "D:\Star Typing Mobile\start-mobile-nodocker.ps1"
```
