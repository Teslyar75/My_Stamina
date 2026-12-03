# lang-tr-translator — Переводчик UPLINK
> Карта по commit 2fe2496 (My_Stamina 3.9.26)
## Что это
Модуль сетевого переводчика (UPLINK) с кэшем, фоновыми воркерами и приоритетной очередью для перевода фраз и текста между языками ru, uk, en, de. Используется при наборе предложений, в сканере и при импорте книг.

## Файлы десктопа
| Путь | Роль | Ключевые классы/функции | Строк |
|------|------|-------------------------|-------|
| `stamina/translator.py` | Основной модуль UPLINK | `Translator`, `Segments`, `_google`, `_mymemory`, `TARGETS`, `direction`, `default_target`, `CHUNK_WORDS`, `MAX_SOURCE_CHARS`, `WORKERS`, `MIN_GAP`, `MAX_BACKOFF`, `MAX_QUEUE`, `MAX_RETRIES` | 338 |

## Точки входа
Открывается автоматически при попытке перевода фразы или текста: сканер языков (`stamina/languages/screen.py`), импорт двуязычной книги (`stamina/bilingual_dialog.py`), экраны уровней и упражнений. Функция `Translator.request()` ставит перевод в очередь, `Translator.poll()` опрашивает результаты из GUI-потока. Класс `Translator` инициализируется при запуске приложения (`stamina/app.py`).

## Поведение
- Два воркера (по одному на Google, один на MyMemory) с backoff при ошибках 429
- Кэш `cache/translations.json` (или `DATA_DIR/translations.json`) — сохраняет успешные переводы
- Приоритетная очередь: срочные запросы (priority 0) не ждут prefetch (priority ≥5), лишние дропаются при переполнении `MAX_QUEUE = 48`
- Фразы разбиваются на чанки по `CHUNK_WORDS = 14` слов для пакетной отправки
- Backoff экспоненциальный: `0.8·1.6^streak` сек после rate-limited, `0.4·1.6^streak` после обычных ошибок
- Минимальный разрыв между.net вызовами `MIN_GAP = 0.45` сек
- Авто-переключение backend'ов: при `sl="auto"` пытается Google, иначе Google + MyMemory
- Если сеть недоступна — translations.json кэш использует последние сохранённые значения
- Переводы очищаются через `SENTENCE_RE` regex после `.!?…`

## Тексты и i18n
- Ключи i18n используются через `stamina.i18n.t()` (префикс `t(` в коде)
- Отдельных JSON-файлов с переводами для самого модуля нет — строки зашиты в коде на Python
- Внутренние сообщения ошибок: `"пустой ответ"`, `"лимит MyMemory"`, `"MYMEMORY WARNING"`, `"MYMEMORY WARNING"` — локализуются через `_t()`
- `USER_AGENT = "Mozilla/5.0 (Windows NT 10.0; Win64; x64) StarTyping/3.1"` — фиксированный User-Agent

## Данные и ресурсы
- Кэш: `CACHE_DIR/translations.json` (по умолчанию `DATA_DIR/translations.json`)
- Моделей/файлов не требует — работает через HTTP-API Googletranslate / MyMemory
- `DATA_DIR` и `CACHE_DIR` определяются из `stamina.storage`

## Связи
- Вызывается из `stamina/languages/screen.py` (функция `say()` и действий сканера)
- Используется `stamina/bilingual_dialog.py` (диалог импорта книг)
- Взаимодействует с `stamina/i18n/*.json` через `from stamina.i18n import t`
- Потоки: `_worker`, `_jobs` (PriorityQueue), `_results` (Queue), `_lock` (threading.Lock)

## Тесты
- `tests/test_mic_availability.py` — проверяет доступность микрофона/ASR (7/7 проходят)
- Включен вCI gate: `tools/ci_gate.py --only contrast --only i18n --only dep` — зелёный

## Веб-аналог
- Есть в `D:\tmp\stw-graphify` (frontend): analogous `Translator` класс или модуль перевода
- Проверено поиском: `st-web-reference/backend/app/` — перевод реализован отдельно, через аналогичный UPLINK-паттерн
- Статус: **частично** — логика перехода и кэша перенесена, но UI-цепочка вызова отличается

## На что обратить внимание при порте
- Кэш `translations.json` должен сохраняться между сессиями — при переносе на веб нужно учитывать очистку при смене пользователя
- Приоритетная очередь и backoff важны для стабильности на медленных сетях — веб-версия должна повторять те же паузы `MIN_GAP = 0.45` сек
- `SENTENCE_RE` regex `r"(?<=[.!?…])[\"'»\)\]]*\s+"` при разбиении на предложения должен сохраниться для корректной работы `direction()`
- `WORKERS = 1` (один поток — меньше 429 от Google) — на веб можно increase до 2 для параллельности, но нужно ограничить rate
- `MAX_RETRIES = 3` — количество попыток при ошибке — на веб лучше увеличить до 5 при наличии retry-политики