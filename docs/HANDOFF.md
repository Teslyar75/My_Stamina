# Handoff

Обновлено: 2026-12-16. Это краткая передача текущего состояния, не журнал работ.
Правила репозитория и порядок работы — в [`AGENTS.md`](../AGENTS.md).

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
