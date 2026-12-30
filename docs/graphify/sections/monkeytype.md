# monkeytype — Интеграция с Monkeytype
> Карта по commit 2fe2496 (My_Stamina 3.9.26)
## Что это
Модуль для импорта статистики профиля пилота с сайта Monkeytype. Читает публичный профиль по нику (GET /users/<name>/profile), кэширует результаты locally (файл `monkeytype_cache.json`), не отправляет результаты на сайт (API это не разрешает). Основной путь: профиль без ключа, подробные результаты — только при ApeKey (жесткий лимит ~30 запросов/сутки, кэшируются).

## Файлы десктопа
| Путь | Роль | Ключевые классы/функции | Строк |
|------|------|-------------------------|-------|
| `stamina/monkeytype.py` | Клиент Monkeytype: профиль, результаты, кэш, автосинхронизация | `Client`, `profile()`, `results()`, `summarize()`, `average_pace()`, `level()`, `activity()`, `cache_path()`, `load_cache()`, `refresh()`, `auto_sync()`, `best_of()`, `level()`, `average_pace()` | 264 |
| `stamina/storage.py` | Хранение кэша (методы `read_json`, `write_json`) | `DATA_DIR`, `cache_path`, `load_cache`, `write_json` | — |

## Точки входа
Открывается через меню «Monkeytype» в лобби/профиле пилота → вызов `stamina.monkeytype.refresh(username, ape_key)` или `Client.profile()`, `Client.results()`. Также доступно через настройки пилота (ввод никнейма и опционального ApeKey).

## Поведение
- Получение профиля: `Client.profile()` — запрос `GET /users/<username>/profile`, возвращает словарь с данными XP, уровня, статистикой тестов, званиями, streak и т.д.
- Получение результатов: `Client.results(limit=N)` — запрос `GET /results?limit=N` с авторизацией (требует ApeKey), возвращает список последних результатов
- Автосинхронизация: `auto_sync(username, ape_key)` — фоновая refresh с интервалом 5 минут, backoff после ошибок 429/479 (15 минут)
- Кэширование: локальный файл `monkeytype_cache.json` в папке данных пилота, обновляется при ручной или автоматической синхронизации
- Сводка: `summarize(profile, results)` — сводный словарь: name, xp, level, tests, started, hours, streak, max_streak, pbs (личные best), lbs (личные best по языкам/режимам), activity (тесты по дням), recent (последние WPM)
- Уровень: `level(xp)` — формула `1 + (√(392·xp + 22801) − 151) / 98`, целое число
- Средний темп: `average_pace(data, mode, mode2)` — округленное WPM по выбранным режимам и длине
- Активность: `activity(ta, days)` — список `(date, count)` за последние `days` дней
- Монитор кэша: `cache_path()` — возврат Path к файлу кэша

## Тексты и i18n
Внутренние строки (без `_t()` оберток):
- API = "https://api.monkeytype.com"
- TIMEOUT = 10
- RESULTS_LIMIT = 10
- KEY_ERRORS = {470: t("Неверный ApeKey"), 471: t("ApeKey отключен"), 472: t("Срок ApeKey истёк")}
- MonkeytypeError с полем message и status
- "Лимит запросов Monkeytype — попробуйте позже" (для 479/429)
- "Пилот Monkeytype не найден" (для 404)
- "Нет связи с Monkeytype (офлайн?)"
- "Неверный ApeKey", "ApeKey отключен", "Срок ApeKey истёк"
- "Monkeytype: ошибка {0}" с сообщением из body

## Данные и ресурсы
- APIendpoint: `https://api.monkeytype.com/users/<username>/profile` и `.../results`
- Кэш хранится в `%APPDATA%\Stamina\monkeytype_cache.json`
- Username и ApeKey сохраняются в настройках пилота (`store.settings`)
- Данные профиля: XP, уровень, streak, max_streak, статистика тестов, personal bests, lastDay (타임스탬п в мс)
- Результаты: wpm, acc (accuracy), mode (time/words/custom/quote/zen), mode2 (длина для time/words), language, raw, consistency, characters (correct/incorrect/extra/missed), Monkeytype personal best

## Связи
- Интегрирован с `stamina/zen_mode.py` — zen-портал подтягивает уровень и XP через `mt_data()`
- Связь с `stamina/pilots.py` — имя пилота отображается в интерфейсе
- Используется в `stamina/cockpit.py` — панель профиля Monkeytype
- Результаты тестов пишутся локально через `stamina/portal_stats.py`

## Тесты
- `tests/test_monkeytype.py` — unit-тесты модуля monkeytype.py (моки HTTP запросов)
- Покрытие: `profile()`, `results()`, `summarize()`, `average_pace()`, `level()`, `activity()`, `cache_path`, `load_cache`, `refresh`, `auto_sync`, `best_of`
- Тесты используют `unittest.mock` для имитации HTTP responses
- Валидация ошибок: статусы 470, 471, 472, 479, 429, 404

## Веб-аналог
- В веб-репозитории `Wed_Star_Typing_Version` интеграция с Monkeytype реализована в `frontend/` и `backend/`
- Веб-version использует те же API endpoints (`/users/<name>/profile`, `/results`)
- Ник и профиль пилота — на сервере: `portal_state` (таблица и мостик) и `pilot_portal` (ApeKey, вкладка), сервер держит их одинаковыми. Панель «Бортжурнала» — `frontend/src/flightlog/MonkeytypePanel.tsx`
- ApeKey веб-версии вводится в настройках аккаунта
- Отправка результатов на сайт заблокирована API, веб-версия не делает этого

## На что обратить внимание при порте
- Модуль полностью без Tk — легко переносится на веб
- Кэш в файле `%APPDATA%\Stamina\monkeytype_cache.json` — десктопная особенность
- Автосинхронизация с интервалом 5 минут — может потребовать адаптации для веба
- Формула уровня `1 + (√(392·xp + 22801) − 151) / 98` уникальна для десктопной шкалы
- Ошибки Monkeytype (коды 470/471/472) — специфические дляdesktop-клиента
- Интеграция с zen-mode: вынос уровня и XP в отдельный модуль `mt_data()` облегчает port