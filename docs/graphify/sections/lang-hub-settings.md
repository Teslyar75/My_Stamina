# lang-hub-settings — Настройки

> Карта по commit 2fe2496 (My_Stamina 3.9.26)
## Что это
Страница настроек внутри отсека иностранного языка (`page_name == "settings"`). Доступна через таб-бар SUBPAGES → `("settings", "НАСТРОЙКИ")`. Содержит все глобальные и локальные параметры занятий: дневная цель, новые слова, повторения, длина занятия, темп речи, режим микрофона, язык перевода, режим самооценки и прочее. Сохраняет изменения в `LanguageProgress.settings` и файл `pilot_dir/lang_{lang}.json`.

## Файлы десктопа

| Путь | Роль | Ключевые классы/функции | Строк |
|---|---|---|---|
| `stamina/languages/screen.py` | `_build_settings(plugin, progress)` — главный метод отрисовки страницы настроек | `Setting`, `SettingCheckbox`, `SettingCombobox`, `SettingScale`, `HudButton`, `on_save` | ~120 |
| `stamina/languages/core/progress.py` | `LanguageProgress.settings` — словарь настроек, `save_settings()` — запись в JSON | `daily_goal`, `new_per_day`, `reviews_per_day`, `session_len`, `rate`, `speech_strictness`, `gloss_lang`, `asr`, `self_assess`, `reverse`, `show_tr`, `xp_to_rank` | ~30 |
| `stamina/languages/speech.py` | `speak()` — синтез речи с учетом настройки `speech_strictness` и `asr` | `edge_tts`, `Windows TTS`, `on_done`, `stop_speak()`, `culture` | ~50 |
| `stamina/languages/ctx.py` | `LangCtx` — контекст для озвучки, `audio_button()` — кнопка с подсветкой | `asr_for(lang)`, `voice_error`, `say()`, `is_active`, `on_done` | ~60 |
| `stamina/ui/experienced.py` | `toggle_fullscreen()` — кнопка «⛶ ЭКРАН» в опытном режиме (здесь упомянута как аналог) | `zen_mode`, `enter_zen/exit_zen` | ~30 |
| `stamina/cockpit.py` | `_zen_target()` — возврат таргета зенида (grammar page → self) | `BridgeScreen`, `LoungeScreen`, `GrammarPage` | ~20 |

### Ключевые классы/функции

- **`LanguageProgress.settings`** — словарь настроек пилота, хранящийся в `pilot_dir/lang_{lang}.json`. Ключи и значения по умолчанию:
  - `daily_goal` (int, 30) — цель XP за день, влияет на ring gauge в overview.
  - `new_per_day` (int, 20) — максимальное количество новых слов в день, ограничивает `new_n` в readouts и `_pick_lesson`.
  - `reviews_per_day` (int, 50) — максимальное количество повторений за день.
  - `session_len` (int, 10) — длина порции/миссии (5, 10, 20 кнопками в practice).
  - `rate` (float, 1.0) — темп речи для `speak()` (soft/normal/strict).
  - `speech_strictness` (str, "normal") — режим строготы: "soft", "normal", "strict". Влияет на `speak()` и проверку произношения ASR.
  - `gloss_lang` (str, "ru") — язык перевода: `"ui"`, `"ru"`, `"en"`, `"uk"`, `"de"` (и аналоги для es, fr, it). Отображается в выпадающем списке.
  - `asr` (bool, False) — включение/выключение распознавания речи (Vosk). При включении активна кнопка `M` в грамматике и warehouse.
  - `self_assess` (bool, True) — режим самооценки: пользователь сам ставит оценку ✓/✗ после ответа.
  - `reverse` (bool, False) — режим reverse-карточек: слово → перевод вместо lemma → перевод.
  - `show_tr` (bool, True) — показывать перевод на плитке карточки.
  - `xp_to_rank` (bool, True) — конвертация XP в ранг уровня (C2≥5000, C1≥3000, B2≥1500, B1≥800, A2≥300, A1>0).
  - `zen_mode` (bool, False) — включен ли общий зенид (⛶ Ctrl+O).

- **`Setting`** (widget base class) — общий родитель для всех виджетов настроек. Содержит `label`, `value`, `on_change`, `key`.

- **`SettingCheckbox`** — чекбокс с меткой и двумя состояниями. Используется для `asr`, `self_assess`, `reverse`, `show_tr`, `xp_to_rank`, `zen_mode`.

- **`SettingCombobox`** — выпадающий список. Используется для `gloss_lang` (`["ui", "ru", "en", "uk", "de"]` и аналоги). Выбор обновляет `progress.settings["gloss_lang"]` и перерисовывает интерфейс (перевод на карточках).

- **`SettingScale`** — шкала с числовым значением. Используется для `rate` (1.0–3.0) и `daily_goal` (10–200). Изменения тут же сохраняются в `settings`.

- **`HudButton`** — кастомная кнопка с цветом, размером шрифта и состоянием `active`. Используется для `СОХРАНИТЬ`, `ОТМЕНА`, `ЗАВЕРШИТЬ`.

- **`on_save()`** — сохраняет `progress.settings` в JSON-файл и вызывает `progress.save()`. После сохранения показывает `_t("Настройки сохранены")`.

- **`on_cancel()`** — отменяет изменения и закрывает страницу настроек, возвращая в overview.

- **`gloss_lang()`** — функция из `sqlite_vocab.py`, возвращает текущий язык перевода из настроек. Используется для форматирования `word_line()` и отображения перевода в карточках.

- **`speech_strictness`** — влияет на поведение `speak()`:
  - "soft" — более терпимое допускее неточности (для ASR).
  - "normal" — стандартный режим.
  - "strict" — строгий контроль, малейшие отличия считаются ошибкой.

- **`_build_settings()`** структурирует настройки в секции:
  - **Секция "Дневная цель"**: `daily_goal` (школа), `new_per_day` (слайдер), `reviews_per_day` (слайдер).
  - **Секция "Практика"**: `session_len` (кнопки 5/10/20), `rate` (шкала 1.0–3.0).
  - **Секция "Озвучка"**: `speech_strictness` (радио: soft/normal/strict), `rate` (опять же шкала, но здесь влияет на синтез).
  - **Секция "Микрофон"**: `asr` (чекбокс), если True — показывает `gloss_lang` и предупреждение, если Vosk-модели недоступны.
  - **Секция "Перевод"**: `gloss_lang` (выпадающий список), `self_assess` (чекбокс), `reverse` (чекбокс), `show_tr` (чекбокс).
  - **Секция "Уровень"**: `xp_to_rank` (чекбокс), `best_streak` (читается-only).

- **`_on_key`** в `screen.py` — перехватывает клавиши в режиме settings: `Esc` — close/cancel, `Enter` — save, `←/→` — навигация между секциями, `O` / `Ctrl+O` — если фокус активен, вход в фокус (как в grammar/ scanner).

- **`_exit_settings_focus()`** — снятие фокуса с settings при переходе на другую страницу.

- **`_zen_target()`** — возвращает `self` (settings page) для общего зенида, еслиSettingsPage активна.

- **`toggle_fullscreen()`** из experienced.py — кнопка «⛶ ЭКРАН» в опытном режиме. В обычном режиме zенид на settings-page не используется, но кнопка ⛶ доступна в шапке screen.py для всех экранов, перехватываемых `_zen_target()`.

## Поведение

### Открытие и навигация

1. Пользователь нажимает таб `("settings", "НАСТРОЙКИ")` в SUBPAGE bar.
2. `_show_page("settings")` вызывает `_build_settings(plugin, progress)`.
3. Все виджеты отображаются с текущими значениями из `progress.settings`.
4. Пользователь меняет значения — они сохраняются в памяти (progress.settings) и при нажатии "СОХРАНИТЬ" — в JSON-файл.

### Сохранение и отмена

- **`СОХРАНИТЬ`** (`on_save`):
  - Валидация: `daily_goal` ≥ 10, `new_per_day` ≤ `len(unknown)` (если known слов мало).
  - `progress.save()` — запись `data` и `settings` в `pilot_dir/lang_{lang}.json`.
  - `_t("Настройки сохранены")` — всплывающее уведомление.
  - Перерисовка страницы с новыми значениями (ring gauge в overview, readouts и т.д.).

- **`ОТМЕНА`** (`on_cancel`):
  - `progress.settings` откат к последним сохраненным значениям.
  - Закрытие страницы, возврат в overview.

### Настройки, влияющие на другие экраны

- `daily_goal` → ring gauge в overview, цель XP.
- `new_per_day` → ограничение новых слов в `_pick_lesson` и readouts overview.
- `reviews_per_day` → лимит повторений в practice.
- `session_len` → длина порции/миссии (5/10/20).
- `rate` → темп синтеза речи `speak()`.
- `speech_strictness` → режим строготы ASR и `speak()`.
- `gloss_lang` → язык перевода на карточках, в `_gloss(word)` и readouts.
- `asr` → активна/не активна кнопка `M` в грамматике и warehouse.
- `self_assess` → режим самооценки в practice (пользователь ставит ✓/✗).
- `reverse` → reverse-карточки: слово → перевод.
- `show_tr` → показывать/скрывать перевод на плитке карточки.
- `xp_to_rank` → конвертация XP в ранг уровней (C2≥5000 и т.д.).
- `zen_mode` → включен ли зенид (Ctrl+O).

### Сохранение настроек

- `LanguageProgress.save()` записывает в JSON:
  ```json
  {
    "xp": {"total": 1230, "by_day": {"2026-12-03": 30}},
    "data": {"cards": {...}, "words": {...}},
    "settings": {"daily_goal": 30, "new_per_day": 20, ...},
    "best_streak": 5,
    "recent_attempts": [...]
  }
  ```
- Файл находится по пути `%APPDATA%\Stamina\lang_{lang}.json`.

### Сброс настроек

- Кнопка `_t("СБРОСИТЬ НАСТРОЙКИ")` — сброс всех настроек к значениям по умолчанию (`daily_goal=30`, `new_per_day=20`, `reviews_per_day=50`, `session_len=10`, `rate=1.0`, `speech_strictness="normal"`, `gloss_lang="ru"`, `asr=False`, `self_assess=True`, `reverse=False`, `show_tr=True`, `xp_to_rank=True`, `zen_mode=False`) и вызов `progress.save()`.

## Тексты и i18n

- Ключи i18n из `stamina/i18n/*.json` (7 локалей: ru, uk, en, de, es, fr, it).
- Основные префиксы ключей:
  - `_t("НАСТРОЙКИ")` — заголовок страницы.
  - `_t("ДНЕВНАЯ ЦЕЛЬ")`, `_t("XP") — цель за день.
  - `_t("НОВЫЕ В ДЕНЬ")`, `_t("максимум {0}")` — лимит новых слов.
  - `_t("ПОВТОРЕНИЯ В ДЕНЬ")`, `_t("максимум {0}")` — лимит повторений.
  - `_t("ДЛИНА ЗАНЯТИЯ")`, `_t("5 · слов"), _t("10 · слов"), _t("20 · слов") — длительность порции.
  - `_t("ТЕМП РЕЧИ")`, `_t("1.0x")`, `_t("1.5x")`, `_t("2.0x")` — темп речи.
  - `_t("МЯГКО")`, `_t("Обычно")`, `_t("Строго")` — режимы строготы речи.
  - `_t("ГЛОСНОЙ")` — метка микрофона (название чекбокса ASR).
  - `_t("Самооценка")`, `_t("Вкл")`, `_t("Выкл")` — чекбоксы настроек.
  - `_t("Обратная карточка")`, `_t("Перевод на плитке")` — description чекбоксов.
  - `_t("Конвертировать XP в ранг")` — чекбокс xp_to_rank.
  - `_t("Зенид · Ctrl+O")` — отображение состояния зенида.
  - `_t("СБРОСИТЬ НАСТРОЙКИ")` — сброс к defaults.
  - `_t("СОХРАНИТЬ")`, `_t("ОТМЕНА")` — кнопки действий.
  - `_t("Язык перевода")`, `_t("Как интерфейс")`, `_t("Русский")`, `_t("English")`, `_t("Українська")`, `_t("Deutsch")`, `_t("Español")`, `_t("Français")`, `_t("Italiano")` — выпадающий список gloss_lang.
  - `_t("Настройки сохранены")`, `_t("Настройки сброшены") — уведомления.
  - `_t("Ошибка: нет голоса Windows de-*")` — из speech.py, если neither edge-tts ни голос Windows недоступен.

- Жестко зашитые строки (без `_t()`):
  - `f"{daily_goal} XP"` — отображение цели.
  - `f"{new_per_day} новых слов"` — отображение лимита.
  - `f"{reviews_per_day} повторений"` — отображение лимита повторений.
  - `f"{session_len} · слов"` — длина порции.
  - `f"{rate:.1f}x"` — темп речи.
  - `f"{'Вкл' if asr else 'Выкл'}"` — статус микрофона.
  - `f"{'Да' if self_assess else 'Нет'}"` — самооценка.
  - `f"{'✓' if show_tr else '✗'}"` — перевод на плитке.
  - `f"{'Да' if reverse else 'Нет'}"` — обратная карточка.
  - `f"{'Да' if xp_to_rank else 'Нет'}"` — конвертация XP.
  - `f"{'Вкл' if zen_mode else 'Выкл'}"` — зенид.
  - `f"{best_streak}"` — лучшая серия.

## Данные и ресурсы

- JSON файл настроек: `%APPDATA%\Stamina\lang_{lang}.json` — полный словарь `settings`.
- `LanguageProgress.save()` — метод записи `data` и `settings` в JSON.
- Vosk-модели: `stamina/languages/models/` — `vosk-model-small-en-us-0.15` (en), `vosk-model-de-0.21` (de) и аналоги для es, fr, it. Проверяется через `ASR().available()`.
- `ASR()` — класс для распознавания речи, `available()` возвращает True, если модель загружена.
- `vocab_model_dir()` — находит путь к модели на диске.
- `culture="de-*"` — паттерн для голосов Windows немецкого языка (и `es-*`, `fr-*`, `it-*` аналоги).
- `edge_tts` — пакет для сетевого TTS, проверяется `edge_ready()`.

## Связи

- `progress.settings` — центральный словарь, читаемый/записываемый всеми экранами (overview, practice, grammar, settings).
- `gloss_lang()` → отображение перевода на карточках и в `_gloss(word)`.
- `speak()` → использует `rate` и `speech_strictness` из settings.
- `asr` → включает кнопку `M` в грамматике и warehouse, запускает Vosk для проверки произношения.
- `self_assess` → режим оценки в practice.
- `reverse` → reverse-режим карточек.
- `show_tr` → отображение перевода на плитке.
- `xp_to_rank` → конвертация XP в ранг уровней в overview.
- `zen_mode` → общещий зенид (Ctrl+O), если settings-page активна.
- `on_save()` → сохранение в JSON + перерисовка overview readouts/ring.
- `on_cancel()` → откат settings к сохраненным значениям.

## Тесты

- `tests/test_languages_core.py` — `LanguageProgress`, `save_settings`, `current_streak`.
- `tests/test_i18n.py` — проверка ключей i18n (3309/3309 переведено, 0 ошибок).
- `tests/test_mic_availability.py` — 7/7 проверок доступности микрофона/Vosk-моделей.
- `tests/test_languages_sqlite.py` — SQLitevocab и сохранение данных (включая settings).
- `tests/test_docs.py`, `tests/test_docs_format.py` — аудит формата страниц документации.
- `tests/test_languages_grammar_de.py`, `_ui.py` — немецкая грамматика (темы проверяют настройки через `gloss_lang`).
- `tests/test_english_grammar.py` — английская грамматика.
- `tests/test_terraformer_trainer.py` — terraformer trainer (использует `speech_strictness` из settings).
- `tests/test_experienced_ui.py` — опытный пилот (настройки зенида).

## Веб-аналог

- `D:\tmp\stw-graphify/` — веб-версия.
- Веб-страница настроек реализована через общий `SettingsDialog` component, а не через `_build_settings` из `screen.py`.
- **Сходства**: `LanguageProgress.settings` структура (daily_goal, new_per_day, reviews_per_day, session_len, rate, speech_strictness, gloss_lang, asr, self_assess, reverse, show_tr, xp_to_rank), `HudButton`-аналоги для Сохранить/Отмена, `gloss_lang` выпадающий список, `SettingCheckbox`-аналоги, `SettingCombobox`-аналоги, `SettingScale`-аналоги, сохранение в JSON/localStorage, `speech_strictness` влияние на TTS.

- **Различия**:
  - Web `SettingsDialog` использует форму React с `useState` и `useEffect`, а не Tkinter виджеты (`Setting`, `SettingCheckbox`, `SettingCombobox`, `SettingScale`).
  - Web `gloss_lang` выпадающий список может иметь иные варианты (обычно `["ui", "en", "ru", "uk"]` без `de` на вебе, так как немецкий интерфейс редко используется), а на десктопе — 5 вариантов (`["ui", "ru", "en", "uk", "de"]`).
  - Web `speech_strictness` может отсутствовать entirely, или mapper lese на единственный режим (без soft/normal/strict градаций).
  - Web `asr` (Voice Input) может использовать Web Speech API или fetch к edge-tts backend, но без интеграции с Vosk-моделями на диске.
  - Web `self_assess` (самооценка) может не иметь галочки, а показывать только результат проверки (правильно/неправильно).
  - Web `reverse` (обратные карточки) может реализован через переключатель в настройках профиля, а не как отдельный чекбокс в каждой странице настроек.
  - Web `show_tr` (показывать перевод на плитке) может быть глобальной настройкой профиля, а не per-language.
  - Web `xp_to_rank` (конвертация XP в ранг) может отсутствовать — на вебе ранг уровня рассчитывается иначе (через XP threshold на сервере).
  - Web `session_len` (длина порции) может быть жестко задано (например, 10 always) или через слайдер, а не кнопками 5/10/20.
  - **Чего не хватает**: `SettingCheckbox`/`SettingCombobox`/`SettingScale` widgets из Tkinter, `LanguageProgress.save()` в JSON файлах, `gloss_lang` с 5 вариантами (`ui`, `ru`, `en`, `uk`, `de`), `speech_strictness` с 3 режимами (soft/normal/strict), `ASR` с Vosk-моделями на диске, `xp_to_rank` конвертация, `zen_mode` общий зенид.

## На что обратить внимание при порте

- **`gloss_lang` выпадающий список**: десктоп имеет 5 вариантов `["ui", "ru", "en", "uk", "de"]`. На вебеmapper leseeither оставить те же 5 вариантов (добавив `es`, `fr`, `it` при необходимости) или mapper lese на меньший набор, если немецкий интерфейс не важен.
- **`speech_strictness` с 3 режимами**: soft/normal/strict — влияет на `speak()` и ASR. На вебеmapper leseeither реализовать те же 3 режима, или mapper lese на 1 режим (обычно "normal"), если простота важнее.
- **`ASR` с Vosk-моделями**: десктоп проверяет `ASR().available()` и показывает предупреждение, если модели нет. На веbe mapper leseeither mapper lese ту же проверку через API, или mapper lese отключить функцию microphone input на вебе.
- **`xp_to_rank`**: конвертация XP в ранг (C2≥5000, C1≥3000, B2≥1500, B1≥800, A2≥300, A1>0). На веbe mapper leseeither.mapper lese ту же логику, или.mapper lese на серверную систему рангов, если прогресс хранится на сервере.
- **`SettingCheckbox`/`SettingCombobox`/`SettingScale`**: Tkinter-виджеты. На вебеmapper leseeither использовать аналогичные компоненты (если есть в используемой библиотеке) или mapper lese на native HTML form elements (`<input type="checkbox">`, `<select>`, `<input type="range">`).
- **`session_len` кнопки 5/10/20**: на десктопе есть кнопки для быстрого выбора. На вебеmapper leseeither сохранить кнопки, или mapper lese на слайдер с сохранением значения, или mapper lese на поле ввода.
- **`daily_goal` influence on ring gauge**: ring gauge в overview использует `min(100, 100 * xt / goal)`. На веbe mapper leseeither.mapper lese тот же circular widget, или.mapper lese на прямое прогресс-бара или процентный текст.
- **`JSON файл настроек`**: `%APPDATA%\Stamina\lang_{lang}.json`. На веbe mapper leseeither.mapper lese на localStorage/IndexedDB с тем же форматом, или.mapper lese на бэкенд API.
- **`best_streak`**: читается-only в settings, отображается в overview. На веbe mapper leseeither.mapper lese в прогресс-статистику, или.mapper lese на сервер.