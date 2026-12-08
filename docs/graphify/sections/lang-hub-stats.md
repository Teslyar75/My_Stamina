# lang-hub-stats — Статистика и трекинг

> Карта по commit 2fe2496 (My_Stamina 3.9.26)
## Что это
Страница статистики внутри отсека иностранного языка (`page_name == "stats"`). Показывает детальные метрики прогресса пилота по каждому изученному языку: уровни (A1–C2), XP за день/серию, изучено/известно слов, прогресс SM2, журналAttempts и графики. Доступна через таб-бар SUBPAGES → `("stats", "СТАТИСТИКА")`.

## Файлы десктопа

| Путь | Роль | Ключевые классы/функции | Строк |
|---|---|---|---|
| `stamina/languages/screen.py` | `_build_stats(plugin, progress)` — главный метод отрисовки страницы stats | `HudPanel`, `HudButton`, `Readouts`, `Chart`, `canvas`, `on_back` | ~100 |
| `stamina/languages/core/progress.py` | `LanguageProgress` — все методы для статистики: `current_streak()`, `best_streak()`, `get_due_cards()`, `recent_attempts()`, `is_known()`, `is_learned()`, `xp.total`, `xp.by_day` | `xp`, `data`, `settings`, `cards`, `words`, `attempts` | ~120 |
| `stamina/languages/sqlite_vocab.py` | `count_band()`, `gloss_lang()`, `glosses()`, `word_line()` — функции для подсчета и форматирования | `freq_band`, `interval`, `e_factor`, `correct` | ~60 |
| `stamina/languages/words_page.py` | `WordsPage` — статистика сектора: `known_total()`, `_known_in_band()` | `level_set()`, `PORTION`, `frequency_band` | ~80 |
| `stima/graph/` | VitualChart / Matplotlib-графики (опционально) — если включен `xp_to_rank` или `show_tr` | `Figure`, `Axes`, `plot()`, `bar()` | ~40 |

### Ключевые классы/функции

- **`LanguageProgress`** — предоставляет методы для всей статистики на странице:
  - `current_streak()` — текущая серия дней занятий (вычисляется из `data` полей `ts` timestamps).
  - `best_streak()` — лучшая серия из всех данных (`max` по дням).
  - `xp.total` — общий XP пилота, определяет ранг уровня (C2≥5000, C1≥3000, B2≥1500, B1≥800, A2≥300, A1>0).
  - `xp.by_day[date.isoformat()]` — XP за каждый день (словарь `date_str → int`).
  - `get_due_cards(cards, limit)` — карточки, готовые к повторению (SM2 scheduler).
  - `mistakes(7)` — список слов с ошибками за 7 дней.
  - `is_known(slug)`, `is_learned(slug)` — проверка статуса слова.
  - `recent_attempts(60)` — последние 60 попыток с полями `ts`, `slug`, `correct`, `mode`, `quality`.
  - `record_attempt(slug, ok, mode, quality=quality)` — запись результата попытки.
  - `get_card(slug)` — карточка с интервалом и данными SM2 (`interval`, `e_factor`).
  - `known_total()` — общее количество известных+выученных слов (из `cards` и `words` словарей).
  - `_known_in_band(progress, vocab, band_id)` —Known words within a specific frequency band.
  - `level_distribution()` — распределение слов по уровням (A1, A2, B1, B2, C1, C2) на основе `vocab.freq_sets`.

- **`known_total()`** — возвращает число: `len([s for s, c in progress.data.get("cards", {}).items() if c.get("learned")]) + len([s for s, c in progress.data.get("words", {}).items() if c.get("known")])`.

- **`level_distribution()`** — возвращает словарь `{ "A1": n, "A2": n, "B1": n, "B2": n, "C1": n, "C2": n }` — сколько слов каждого уровня в vocab.

- **`recent_attempts(60)`** — список последних 60 попыток. Каждая попытка — словарь:
  - `ts` — timestamp (epoch или `datetime.isoformat()`).
  - `slug` — slug слова.
  - `correct` — `True`/`False` (была ли оценка ✓/✗).
  - `mode` — режим: "set", "due", "mistakes".
  - `quality` — оценка quality 0-5 (для SM2).

- **`SM2Scheduler.next_interval(card, quality)`** — алгоритм SM2 (см. vocab.md). Хранится в `card.interval` и `card.e_factor`.

- **`Chart` / `Figure` / `Axes`** — виджеты для построения графиков (опционально, если включен matplotlib в зависимостях):
  - `plot(xp.by_day)` — линия XP за дни.
  - `bar(level_distribution)` — столбцы слов по уровням.
  - `pie(current_streak, best_streak)` — круговая диаграмма серий.
  - `canvas` — tk.Canvas для рисования.

- **`HudButton`** — кнопки: `НАЗАД`, `ОБНОВИТЬ`, `СБРОСИТЬ`.

- **`Readouts`** — виджет с 3 строками текста для KYC (Know/Need/Know) внизу страницы.

## Поведение

### Страница статистики

1. Вызывается из `_show_page("stats")` или через таб SUBPAGES → `("stats", "СТАТИСТИКА")`.
2. `_build_stats(plugin, progress)` создает `StatsPage` с виджетов.
3. Все метрики читаются из `progress` (`LanguageProgress`).
4. При изменении настроек (в settings) — stats автоматически обновляется при следующем показе.

### Виджеты и их контент

- **Левая колонка (вертикальный список)**:
  - **`current_streak`** — "Серия дней: {streak}" (например, "Серия дней: 7").
  - **`best_streak`** — "Лучшая серия: {best}" (например, "Лучшая серия: 14").
  - **`xp.total`** — "Всего XP: {total}" (например, "Всего XP: 1230").
  - **`xp.by_day`** — "XP за последние 7 дней" + график линией.
  - **`known_total`** — "Изучено слов: {n}" (например, "Изучено слов: 842").
  - **`level_distribution`** — "Слова по уровням: A1=50, A2=87, B1=123, B2=210, C1=89, C2=34".
  - **`due_cards`** — "К повтору: {n}" (например, "К повтору: 23").

- **Центральная область (графики)**:
  - **Линия XP за дни** — `plot(xp.by_day)` — проходит по датам от стартаpilota до сегодня, показывает дневной прирост XP.
  - **Столбцы слов по уровням** — `bar(level_distribution)` — каждый уровень A1–C2 — свой столбик высотой proportional to count.
  - **Круглая диаграмма серий** — `pie(current_streak, best_streak)` — показывает, какая доля от всех дней пришла в текущую серию.

- **Правая колонка (журналAttempts)**:
  - **Список последних 60 попыток**:
    - Строка формата: `f"{when}  {'✓' if ok else '✗'}  {title}  ·  {mode}"`
    - `when` — `time.strftime("%d.%m %H:%M", time.localtime(attempt.get("ts", 0)))`.
    - `ok` — `bool(attempt.get("correct"))`.
    - `title` — `word.lemma if word else attempt.get("slug", "")`.
    - `mode` — `attempt.get("mode", "")`.
  - **Шаголовок**: `_t("Попыток: {0} · ошибок: {1}")` — общий счетчик.
  - **ЕслиAttempts пуст**: `_t("Записей пока нет")`.

- **Нижняя строка (Readouts)**:
  - Три строки: `_t("К ПОВТОРЕНИЮ")`, `_t("НОВЫЕ ДОСТУПНО")`, `_t("СЕРИЯ ДНЕЙ / ЛУЧШАЯ")` — аналогичные overview, но на основе текущих данных stats.

- **Кнопки**:
  - **`НАЗАД`** — возврат в overview.
  - **`ОБНОВИТЬ`** — перечитать данные из файла (на случай, если pilot изменил что-то externally).
  - **`СБРОСИТЬ НАСТРОЙКИ`** — сброс всех настроек к defaults (как в settings page, но здесь как быстрая кнопка).

### Навигация

- `←/→` (←/→) — переключение между языками, если открыто несколько (на англ. экране — только текущий).
- `Esc` — закрытие страницы, возврат в overview.
- `Enter` — при fokus в строке поиска — фильтрацияAttempts по дате/слову.
- `O` / `Ctrl+O` — если фокус активен, вход в фокус (как в grammar/scanner), иначе игнорируется.

### Обновление

- StatsPage читает `progress` при инициализации (`self.progress = progress`).
- При каждом показе страницы (`_show_page("stats")`) данные обновляются автоматически, так как `progress` — это ссылка на объект `LanguageProgress`, который всегда указывает на текущий JSON-файл.
- Кнопка `ОБНОВИТЬ` вызывает `self.progress.reload()` — перечитывает JSON с диска (полезно, если pilot редактировал файл в блокноте).

## Тексты и i18n

- Ключи i18n из `stamina/i18n/*.json` (7 локалей: ru, uk, en, de, es, fr, it).
- Основные префиксы ключей:
  - `_t("СТАТИСТИКА")` — заголовок страницы.
  - `_t("Серия дней")`, `_t("Лучшая серия")` — метрики серий.
  - `_t("Всего XP")` — общий XP.
  - `_t("XP за последние {0} дней")` — временной период.
  - `_t("Изучено слов")` — общее количество изученных слов.
  - `_t("Слова по уровням")` — заголовок распределения по уровням.
  - `_t("A1")`, `_t("A2")`, `_t("B1")`, `_t("B2")`, `_t("C1")`, `_t("C2")` — имена уровней.
  - `_t("К ПОВТОРЕНИЮ")`, `_t("N шт")` — количество карточек к повторению.
  - `_t("Попыток: {0} · ошибок: {1}")` — строка заголовкаAttempts.
  - `_t("Последнее занятие")`, `_t("Дни с активностью")` — подписи графиков.
  - `_t("Нет записей пока нет")` — еслиAttempts пуст.
  - `_t("✓")`, `_t("✗")` — галочки вAttempts.
  - `_t("НАЗАД")`, `_t("ОБНОВИТЬ")`, `_t("СБРОСИТЬ НАСТРОЙКИ")` — кнопки.
  - `_t("Ошибка: нет голоса Windows de-*")` — из speech.py.

- Жестко зашитые строки (без `_t()`):
  - `f"{streak}"` — текущая серия.
  - `f"{best}"` — лучшая серия.
  - `f"{total_xp}"` — общий XP.
  - `f"{today_xp}"` — XP за сегодня (из `xp.by_day[date.isoformat()]`).
  - `f"{known_total}"` — изучено слов.
  - `f"{count} · {label}"` — формат level distribution (например, "50 · A1").
  - `f"{interval} дн"` — интервал SM2 (например, "21 дн").
  - `f"{e_factor:.2f}"` — e-factor карточки.
  - `f"{quality}"` — оценка 0-5.
  - `f"{mode}"` — режим попытки.
  - `time.strftime("%d.%m %H:%M", ...)` — формат даты вAttempts.
  - `attempt.get("ts", 0)` — timestamp.
  - `word.lemma` — лемма слова.

## Данные и ресурсы

- JSON файл прогресса: `%APPDATA%\Stamina\lang_{lang}.json` — полный объект `LanguageProgress`.
- `xp.total` — определяет ранг уровня (C2≥5000, C1≥3000, B2≥1500, B1≥800, A2≥300, A1>0).
- `xp.by_day` — словарь `{"2026-12-03": 30, "2026-12-02": 25, ...}`.
- `data.cards` — словарь карточек SM2: `{slug: {"interval": 21, "e_factor": 2.55, "last_review": "2026-12-02", ...}, ...}`.
- `data.words` — словарь слов: `{slug: {"known": True/False, "learned": True/False, "pos": "noun", ...}, ...}`.
- `data.attempts` — списокAttempts: `[{"ts": 1733126400, "slug": "haus", "correct": True, "mode": "due", "quality": 3}, ...]`.
- `settings` — словарь настроек (см. settings page).
- `best_streak` — сохраняется в JSON при `save()`.
- `sqlite_vocab_path()` — путь к SQLite базе для Nemцкого (`.sqlite` файл).

## Связи

- `progress.xp.total` → отображение "Всего XP" в stats.
- `progress.current_streak()` → "Серия дней".
- `progress.best_streak()` → "Лучшая серия".
- `progress.known_total()` → "Изучено слов".
- `progress.level_distribution()` → "Слова по уровням".
- `progress.get_due_cards()` → "К повтору".
- `progress.recent_attempts(60)` → журналAttempts.
- `progress.settings` → некоторые метрики (например, `xp_to_rank`).
- `speak()` → может вызываться из stats для озвучки леммы выбранного слова (через `ctx.say()`).
- `on_save()` из settings → сохраняет изменения в JSON, stats автоматически обновляются при следующем показе.
- `RingGauge` из overview → не используется в stats (тут другие графики).
- `Chart` / `Figure` — опционально, если matplotlib установлен.

## Тесты

- `tests/test_languages_core.py` — `LanguageProgress`, `current_streak`, `best_streak`, `known_total`, `level_distribution`.
- `tests/test_languages_sqlite.py` — SQLitevocab и сохранение (включая xp, settings, attempts).
- `tests/test_i18n.py` — проверка ключей i18n (3309/3309 переведено).
- `tests/test_languages_vocab.py` — тесты vocabs, подсчета по freq band.
- `tests/test_mic_availability.py` — 7/7 проверок микрофона (включает проверку данных stats).
- `tests/test_docs.py`, `tests/test_docs_format.py` — аудит формата страниц документации.
- `tests/test_english_grammar.py` — английская грамматика (тесты проверяют статистику через `progress`).
- `tests/test_terraformer_trainer.py` — terraformer trainer (использует `current_streak`, `best_streak` из progress).
- `tests/test_experienced_ui.py` — опытный пилот (на.metrics в stats).

## Веб-аналог

- `D:\tmp\stw-graphify/` — веб-версия.
- Веб-страница статистики реализована через общий `StatsPage` component, а не через `_build_stats` из `screen.py`.
- **Сходства**: `LanguageProgress` структура (xp, data, settings, best_streak, current_streak, known_total, level_distribution, recent_attempts), `recentAttempts` формат (`"{when} {'✓' if ok else '✗'} {'lemma' · mode}"`), `level_distribution` по A1–C2, `xp.total` и `xp.by_day`, `HudButton`-аналоги для Назад/Обновить/Сброс, `Chart`/`Figure` аналоги (React charts или D3), `Readouts`-аналоги для KYC строк.

- **Различия**:
  - Web `StatsPage` использует `useSelector` / `useState` для чтения прогресса из Redux store, а не прямые вызовы методов `LanguageProgress` с чтением JSON файлов.
  - Web `xp.by_day` график линией может строиться на библиотеке recharts или d3, а не на Matplotlib `plot()`. Точность временных меток (date strings vs epoch) может отличаться.
  - Web `level_distribution` столбцы могут отображаться как прогресс-бары процентами, а не как абсолютные числа с подписями "A1=50".
  - Web `current_streak` и `best_streak` вычисляются на бэкенде (Node/Python) из timestamp-сериализованных данных, а не из `data` полей JSON файла.
  - Web `known_total` может не разделять `cards` и `words`, а показывать общее число уникальных slugs из store.
  - Web `recentAttempts` список может иметь иные поля (например, `user_id`, `session_id`), а не только `ts`, `slug`, `correct`, `mode`, `quality`.
  - **Чего не хватает**: `SM2Scheduler` с хранением `interval` и `e_factor` в каждой карточке, `level_distribution` с точными числами A1–C2, `current_streak`/`best_streak` вычисление из последовательности дат, `known_total` разделение на-known и -learned, `RingGauge`-аналог circular gauge, `HudButton`/widgets из Tkinter, `Readouts` с тремя строками KYC.
  - Web `best_streak` может сохраняться в localStorage с ключом `"best_streak_{lang}"`, а не в JSON файле.
  - Web `xp.to rank` конвертация XP → ранг уровней может отсутствовать entirely, ранг рассчитывается через API или жесткие пороги на фронте.
  - Web `gloss_lang` влияет на отображениеAttempts (перевод lemma), но на вебе mapper leseeither mapper lese тот же механизм через i18n, или.mapper lese на постоянный английский перевод.
  - Web `session` графика XP может не иметь `by_day` granularity, а показывать только общую сумму и дату последнего обновления.

## На что обратить внимание при порте

- **`current_streak()` / `best_streak()`**: вычисляются из `data` полей `ts` timestamps. На вебеmapper leseeither.mapper lese ту же логику (последовательность дней с активностью), или.mapper lese на серверную функцию, если данные хранятся в БД.
- **`level_distribution()`**: возвращает точные числа по уровням A1–C2. На вебеmapper leseeither.mapper lese те же числа в столбцах/столбцах графика, или.mapper lese на процентное соотношение (если vocab не полный A1–C2).
- **`known_total()`**: разделяет `known` и `learned` из `cards` и `words` словарей. На вебеmapper leseeither.mapper lese ту же семантику (разделение на-known/learned), или.mapper lese на общее число уникальных слов.
- **`recent_attempts(60)`**: формат строки `"{when} ✓/✗ {title} · {mode}"`. На вебеmapper leseeither.mapper lese тот же формат вывода в список, или.mapper lese на формат store/Redux (возможно, с дополнительными полями).
- **`SM2Scheduler`**: `interval` и `e_factor` хранятся в `card` словаре. На вебеmapper leseeither.mapper lese те же поля в карточке модели, или.mapper lese на бэкенд-алгоритм повторения (Redis, DB).
- **`xp.by_day`**: словарь `{"2026-12-03": 30, ...}`. На вебеmapper leseeither.mapper lese тот же формат даты-строка → XP, или.mapper lese на Unix timestamps / epoch ms.
- **`Chart` / `Figure`**: Matplotlib виджеты в Tkinter. На вебеmapper leseeither.mapper lese recharts/d3/chart.js компоненты с тем же данным (xp.by_day, level_distribution, streak pie), или.mapper lese на SVG-графики через серверный рендер.
- **`Readouts`**: 3 строки KYC текста. На вебеmapper leseeither.mapper lese 3 текстовых блока под заголовком, или.mapper lese на эквивалентные компоненты (например, card group с 3 строками).
- **`best_streak` сохранение**: в JSON файле `%APPDATA%\Stamina\lang_{lang}.json`. На вебеmapper leseeither.mapper lese в localStorage с тем же ключом, или.mapper lese на бэкенд API (если прогресс синхронизирован).
- **`xp_to_rank`**: конвертация XP → ранг (C2≥5000, C1≥3000, B2≥1500, B1≥800, A2≥300, A1>0). На вебеmapper leseeither.mapper lese ту же логику, или.mapper lese на серверную систему рангов (если XP хранится на сервере).
- **`gloss_lang` влияние на stats**: настройки языка перевода влияют на отображение `title` вAttempts и, возможно, в заголовках графиков. На вебеmapper leseeither.mapper lese тот же механизм через i18n, или.mapper lese на английский перевод по умолчанию.
- **`JSON файл `%APPDATA%\Stamina\lang_{lang}.json`**: локальный файл настроек и прогресса. На вебеmapper leseeither.mapper lese на localStorage/IndexedDB с тем же форматом JSON, или.mapper lese на бэкенд (если требуется синхронизация между устройствами).
- **`sqlite_vocab_path()`**: `.sqlite` файл только для Nemцкого. На вебеmapper leseeither.mapper lese analogous DB path для других языков, или.mapper lese на общий vocab без SQLite.
