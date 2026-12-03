# lang-hub-overview — Обзор и прогресс

> Карта по commit 2fe2496 (My_Stamina 3.9.26)
## Что это
Страница обзора (`page_name == "overview"`), покащаяй текущий статус занятия: дневная цель, XP, серия дней, известные слова, слова дня и сектора уровней. Находится по умолчанию при входе в отсек языка (`_show_page("overview")`).

## Файлы десктопа

| Путь | Роль | Ключевые классы/функции | Строк |
|---|---|---|---|
| `stamina/languages/screen.py` | `_build_overview(plugin, progress, vocab)` — главный метод отрисовки overview | `HudPanel`, `RingGauge`, `Readouts`, `HudButton`, `today`, `body`, `acts`, `left`, `tel`, `sig`, `sb` | ~150 |
| `stamina/languages/core/progress.py` | `LanguageProgress` — чтение/запись прогресса пилота, `get_due_cards`, `current_streak`, `get_card`, `recent_attempts`, `record_attempt`, `is_known`, `is_learned`, `settings` | `xp`, `data`, `settings`, `progress_file` | ~120 |
| `stamina/languages/speech.py` | `speak()` — синтез речи для слова дня, fallback на TTS edge или голос Windows | `edge_tts`, `Windows TTS`, `culture="de-*"` и аналоги | ~50 |

### Ключевые классы/функции

- **`_build_overview()`** — собирает всю информацию на overview-странице:
  - **`today`** (HudPanel) — "КУРС НА СЕГОДНЯ": goals XP, ring gauge с прогрессом `min(100, 100 * xt / goal)`, где `xt` — XP за сегодня, `goal` — дневная цель из settings (по умолчанию 30).
  - **`ring`** (RingGauge) — визуальный индикатор прогресса цели: `ring.set(min(100.0, 100 * xt / goal), f"{xt} / {goal} XP")`.
  - **`body`** (слева) — Readouts с тремя строками: "К ПОВТОРЕНИЮ" (due_n), "НОВЫХ ДОСТУПНО" (new_n), "СЕРИЯ ДНЕЙ / ЛУЧШАЯ" (streak / best).
  - **`acts`** (справа) — две кнопки: "▶ НАЧАТЬ ЗАНЯТИЕ" → `_start_today()`, "БЫСТРАЯ МИССИЯ · 10" → `_start_quick()`.
  - **`left`** (левый столбец) — сектора уровней (A1–C2), каждый с частотой, общим количеством и известными словами.
  - **`tel`** (телеметрия справа) — "ТЕЛЕМЕТРИЯ ПИЛОТА": всего XP, серия дней, изучено слов, известных слов.
  - **`sig`** (сигнал слово дня) — случайное слово из пула unknown или words, с мета-данными (частотный ранг, часть речи), кнопка "🔊 ГОЛОС" (`speak(w.lemma, plugin.code)`), галочка перевода, кнопка "СКАНИРОВАТЬ" (_scan_word).

- **`LanguageProgress`** — чтение файла `pilot_dir/lang_{lang}.json`:
  - `xp.total` — общий XP, определяет уровень (C2 ≥5000, C1 ≥3000, B2 ≥1500, B1 ≥800, A2 ≥300, A1 >0).
  - `xp.by_day[date.isoformat()]` — XP за текущий день.
  - `data.cards` / `data.words` — словари_slugs и их данные.
  - `settings` — dict: `daily_goal`, `new_per_day`, `reviews_per_day`, `session_len`, `rate`, `speech_strictness`, `gloss_lang`, `asr`, `self_assess`, `reverse`, `show_tr`, `xp_to_rank`.
  - `get_due_cards(cards, limit)` — карточки, готовые к повторению (SM2 scheduler).
  - `current_streak()` — текущая серия дней занятий.
  - `best_streak` — лучшая серия из данных.
  - `recent_attempts(60)` — последние 60 попыток (для журнала).
  - `is_known(slug)`, `is_learned(slug)` — проверка статуса слова.

- **`Readouts`** (hud) — виджет с 3 строками текста, `ro.set([(label1, value1, color1), ...])`. Используется для отображения KYC (Know/Need/Know).

- **`RingGauge`** — Circular gauge widget, `pack(side=tk.LEFT)`, показывает процент и значение `"{xt} / {goal} XP"`.

- **`_study_words(plugin, vocab)`** — возвращает первую порцию A1 слов: из `level_set(plugin, "A1")` берются `portion_slugs(vocab, freq.id, 0, min(freq.size, PORTION))` (PORTION = 10默认). Используется для слова дня и старта порции.

- **`level_set(plugin, level)`** — из `stamina.languages.words_page` возвращает `FreqSet` для уровня (A1, A2, B1, B2, C1, C2) на основе `plugin.freq_sets`.

- **`random.Random(dt.date.today().toordinal())`** — генератор случайности для слова дня завязан на текущую дату, чтобы каждое слово было уникальным на день.

## Поведение

### Состояния экрана

1. **Если нет прогресса** (`progress is None`): показывает `_t("Прогресс не загружен")` и возвращается рано.

2. **Обычный режим**: все виджеты рисуются (ring, readouts, acts, left sectors, tel, sig). Кнопка "▶ НАЧАТЬ ЗАНЯТИЕ" вызывает `_start_today()`.

3. **Слово дня**: `sig.body` содержит случайное слово `word` из пула `unknown or words`. Если пул пуст — показывается `_t("Нет слов в наборе")`. Иначе:
   - `meta = f"#{word.frequency_rank or 0} · {(word.pos or '').upper()}"`
   - Кнопка "🔊 ГОЛОС" → `lambda w=word: speak(w.lemma, plugin.code)` — озвучка lemma.
   - `self._gloss(word)` — перевод в выбранном языке.
   - Кнопка "СКАНИРОВАТЬ" → `_scan_word(w, progress, plugin.code)` — вход в сканер слова.

4. **Настройка дневной цели**: `goal = int(progress.settings.get("daily_goal", 30)) или 30`. Если пользователь установил свою цель, она используется, иначе 30 по умолчанию.

5. **Настройка новых слов в день**: `new_n = min(int(progress.settings.get("new_per_day", 20)), len(unknown))` — ограничено количеством неизвестных слов.

6. **Серии дней**: `streak = progress.current_streak()` — вычисляется из данных; `best = int(progress.data.get("xp", {}).get("best_streak", 0))` — лучшая серия сохраняется в файле.

### Навигация и события

- Кнопка "▶ НАЧАТЬ ЗАНЯТИЕ" (`_start_today`):
  - `due = progress.get_due_cards(list(progress.data.get("cards", {})), 200)` — карточки на повторение.
  - `fresh = self._pick_lesson(plugin, progress, vocab, int(progress.settings.get("new_per_day", 20)))` — новые слова из порции.
  - `have = set(due)` — чтобы не дублировать.
  - `slugs = due + [s for s in fresh if s not in have]` — объединение.
  - Если `slugs` пуст — повторный вызов `_pick_lesson` с `session_len`.
  - `_start_portion(slugs, "▶ НАЧАТЬ ЗАНЯТИЕ")` — переход к practice.

- Кнопка "БЫСТРАЯ МИССИЯ · 10" (`_start_quick`):
  - `n = int(progress.settings.get("session_len", 10))`.
  - `_start_portion(self._pick_lesson(plugin, progress, vocab, n), "БЫСТРАЯ МИССИЯ · {0}").format(n)`.

- Сектора уровней в левой колонке кликабельные: `open_level(lv=level)` → `_open_sets(lv)` → `_show_page("sets")`.

- Кнопка "СКАНИРОВАТЬ" на слове дня → `_scan_word(word, progress, plugin.code)` → вход в `WordScanner`.

- Случайность слова дня завязана на `dt.date.today().toordinal()`, при смене даты слово меняется.

### Настройки, влияющие на overview

- `daily_goal` — влияет на цель XP и кольцо gauge.
- `new_per_day` — ограничивает `new_n` в readouts и при старте порции.
- `speech_strictness` — может влиять на поведение `speak()` (soft/normal/strict), хотя в overview直接使用 `speak()` без передачи strictness.
- `gloss_lang` — язык перевода в `_gloss(word)` и на карточках.
- `rate` — темп речи для `speak()`, но в overview не применяется напрямую.

## Тексты и i18n

- Ключи i18n из `stamina/i18n/*.json` (7 локалей).
- Основные префиксы:
  - `_t("КУРС НА СЕГОДНЯ")`, `_t("ДНЕВНАЯ ЦЕЛЬ")`, `_t("К ПОВТОРЕНИЮ")`, `_t("НОВЫЕ ДОСТУПНО")`, `_t("СЕРИЯ ДНЕЙ / ЛУЧШАЯ")` — телеметрия.
  - `_t("Всего XP")`, `_t("Серия дней")`, `_t("Изучено слов")` — телеметрия tel.
  - `_t("ПЕРЕХВАЧЕН СИГНАЛ · СЛОВО ДНЯ")` — заголовок слова дня.
  - `_t("К ПОВТОРЕНИЮ")`, `_t("НОВЫЕ ДОСТУПНО")` — readouts.
  - `_t("СЛОВО ДНЯ")` — мета-данные слова (в коде через f-стрings с `_t()`).
  - `_t("К ПОВТОРЕНИЮ")` — при клике на миссию.
  - `_t("БЫСТРАЯ МИССИЯ · {0}")` — шапка быстрой миссии.
  - `_t("Нет слов в наборе")` — если пул слов пуст.
  - `_t("К ПОВТОРЕНИЮ")`, `_t("ТРУДНО")`, `_t("ХОРОШО")`, `_t("ЛЕГКО")` — кнопки review.
  - `_t("СНОВА")`, `_t("ТРУДНО")`, `_t("ХОРОШО")`, `_t("ЛЕГКО")` — кнопки grading.
  - `_t("ПОВТОРИТЬ ОШИБКИ")` — из журнала.
  - `_t("ПОПЫТКА: {0} · ошибок: {1}")` — строки журнала.
  - `_t("Записей пока нет")` — еслиAttempts пуст.
  - `_t("Попыток: {0} · ошибок: {1}")` — строка заголовка журнала.
  - `_t("НАЗАД")`, `_t("В МИССИИ")` — навигация.
  - `_t("ВЕРНО")`, `_t("Мимо")` — результаты ответов.
  - `_t("Твой ответ: {0}")`, `_t("Правильный ответ: {0}")` — форматы ответов.
  - `_t("Миссия пройдена")`, `_t("Осталось заданий: {0}")` — summary.
  - `_t("К НЕЗАВЕРШЁННОМУ")`, `_t("⟲ ЕЩЁ РАЗ")` — кнопы перезапуска миссии.
  - `_t("ДНЕВНАЯ ЦЕЛЬ")`, `_t("НОВЫЕ В ДЕНЬ")`, `_t("ПОВТОРЕНИИ В ДЕНЬ")`, `_t("ДЛИНА ЗАНЯТИЯ")`, `_t("ТЕМП РЕЧИ")`, `_t("Мягко")`, `_t("Обычно")`, `_t("Строго")`, `_t("как интерфейс")`, `_t("Русский")`, `_t("English")`, `_t("Українська")`, `_t("Deutsch")` — настройки.
  - `_t("Учите испанский по-английски? Поставьте интерфейс и перевод на English — карточки будут переводиться на английский.")` — справка в settings.
  - `_t("СБРОСИТЬ НАСТРОЙКИ")` — сброс настроек.

- Жестко зашитые строки (без `_t()`):
  - В overview: `f"{xt} / {goal} XP"` (формат прогресса ring), `f"{streak} / {max(streak, best)}"` (серия), `f"{word.frequency_rank or 0}"` (ранг слова), `f"#{word.frequency_rank or 0} · {(word.pos or '').upper()}"` (мета-слово дня). Эти фразы используются как display values и не проходят через `_t()`, но они ожидаются на русском языке так как вся UI десктопа русская.

## Данные и ресурсы

- Файл прогресса: `%APPDATA%\Stamina\lang_{lang}.json` — JSON с полями `xp` (total, by_day), `data` (cards, words), `settings`, `best_streak`.
- Vokabularные файлы: `stamina/languages/plugins/\<lang\>/vocab_a1.json`, `vocab_a2.json`, etc. (для Nemецкого); для английского — `stamina.english.vocab.Vocab`.
- Фразы для "слова дня" берутся из `_study_words()` — first A1 порция из freq_sets.
- Random seed: `dt.date.today().toordinal()` — гарантирует уникальное слово на день.
- i18n ключи для настроек хранят значения (например, `gloss_lang: "ru"`), а отображение текста происходит через `_t("Русский")` и аналоги.
- `PORTION` из `stamina.languages.core.sqlite_vocab` — constante = 10, количество слов в первой порции.

## Связи

- `LanguagesScreen._start_today()` → `_start_portion()` → `MissionGenerator` → `practice`.
- `speak(word.lemma, plugin.code)` из `screen.py:465` → `stamina.languages.speech.speak()`.
- `_scan_word()` → `WordScanner` из `stamina/languages/scanner.py`.
- `_gloss(word)` из `screen.py:307` → `stamina.languages.core.sqlite_vocab.gloss_lang()` и `glosses()`.
- `RingGauge` и `Readouts` из `stima.hud`.
- `RingGauge` — circular progress gauge, стандартный виджет Hud.

## Тесты

- `tests/test_languages_core.py` — тесты `LanguageProgress`, `get_due_cards`, `current_streak`, `recent_attempts`.
- `tests/test_i18n.py` — проверка ключей i18n (переводы).
- `tests/test_languages_sqlite.py` — SQLite vocab и сохранение.
- `tests/test_lounge_help.py` —帮助 и журналирование.
- `tests/test_docs.py` — формат документации.
- `tests/test_docs_format.py` — аудит формата doc pages.

## Веб-аналог

- `D:\tmp\stw-graphify/` — веб-версия.
- Веб-обзор (`LanguagesOverview` или аналогичный компонент) показывает схожую структуру: кольцо цели, XP, серия дней, кнопка старта.
- **Сходства**: SUBPAGES (`overview`, `sets`, `practice` и т.д.), использование `progress.settings` для настроек, `speak()` для озвучки, `RingGauge`-аналог для прогресса цели.
- **Различия**:
  - Web не имеет `RingGauge` (circular gauge) — использует прямое прогресс-бара или процентный текст.
  - Web `due_cards` и `new word picking` идет через Redux/actions, а не через прямой вызов `progress.get_due_cards()`.
  - Web `word of the day` может не быть привязан к дате (`toordinal()`), а берётся случайным из всех unknown.
  - Web `settings` имеет иной формат хранения (обычно объекте store, а не JSON-файлу).
  - Web `journal/log` может не иметь SM2 intervals, а показывать только дату и правильность.
  - **Чего не хватает**: `RingGauge` circular widget, `SectorCard`-карточки уровней в колонке, `_pick_lesson` с `portion_slugs`, `speak()` с fallback на Vosk/Windows TTS, `gloss_lang` выпадающий список в телеметрии.

## На что обратить внимание при порте

- **RingGauge**: десктоп использует circular widget из Hud, веб-версии часто не имеет — решать, делать простой текстовый прогресс или подключать тот же widget.
- **`_pick_lesson` + `portion_slugs`**: алгоритм выбора первых A1 слов через `level_set` + `portion_slugs` — на вебе нужен аналогичный выбор из freq bands.
- **`speak()` fallback**: `speech.py` пробует edge-tts, если нет — голос Windows под culture. На вебе TTS API может отличаться (Browser Speech Synthesis или сторонний сервис).
- **`gloss_lang`**: выпадающий список в settings (`["ui", "ru", "en", "uk", "de"]`) — на вебе нужно mapper keys to i18n labels.
- **`current_streak()`**: вычисляется из `data` полей, на вебе может храниться иначе (timestamp-based).
- **`best_streak`**: сохраняется в JSON файле, на вебе — в localStorage/DB.