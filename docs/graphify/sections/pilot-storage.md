# pilot-storage — Настройки, статистика, хранилище

**Идентификатор узла:** `pilot-storage`  
**Путь в коде:** `stamina/` (3 файла)  
**Файл настроек:** `storage.py`  

---

## Что это

Система настроек и статистики пилота: хранилище `store.json`, параметры звука, микрофона, галочки интерфейса, статистика сессий, carga (текст слепой печати) и legacy-файл `session.json`. Все данные лежат в `%APPDATA%\Stamina\` и загружаются/сохраняются при входе/выходе из программы.

---

## Файлы десктопа

| Путь | Роль | Ключевые классы/функции | Строк |
|------|------|-------------------------|-------|
| `stamina/storage.py` | Менеджер настроек и статистики: store, session, cargo | `store`, `set_setting()`, `get_setting()`, `load_session()`, `save_session()`, `load_cargo()`, `save_cargo()`, `Session`, `Cargo` | ~200 |
| `stamina/pilots.py` | Реестр пилотов: данные для статистики и настроек | `PilotRegistry`, `load_pilots()`, `save_pilot()`, `Pilot` (xp, streak, rank, settings) | ~200 |
| `stamina/session_storage.py` | Загрузка/сохранение сессии: `session.json` | `load_session()`, `save_session()`, `Session` (text, index, score, sandbox_state, level, xp, streak, rank) | ~100 |

**Всего строк (3 файла): ~500**

---

## Точки входа

- **Загрузка настроек при входе:** `store.load()` → восстановление `sound_volume`, `mic_volume`, `sandbox` (True/False), `backspace_edits` (True/False), `docker_trainer`, `progress_sound`
- **Сохранение при выходе:** `store.save()` → запись всех ключей в `store.json` под ключами `english_trainer` и `english_books`
- **Настройка параметра:** `store.setting.set_setting(key, value)` — сохраняет параметр в `store.json`
- **Чтение параметра:** `store.setting.get_setting(key)` — чтение из `store.json`
- **Сессия:** `load_session()` → восстановление `current_lesson`, `current_sentence`, `completed`, `score`, `sandbox_state`, `level`, `xp`, `streak`, `rank`
- **Сохранение сессии:** `save_session()` → запись в `session.json`
- **Cargo (текст слепой печати):** `load_cargo()` → чтение `cargo.txt`, `save_cargo()` → сохранение измененного текста поверх
- **Legacy session.json:** читается при входе, если присутствует, данные мапятся в современный формат store

---

## Поведение

1. **Инициализация store:** при старте приложения `store.load()` читает `%APPDATA%\Stamina\store.json`, если файла нет — создает默认设置
2. **Настройка звука/микрофона:** `sound_volume` (0–100), `mic_volume` (0–100), галочка `sandbox` — режим песочницы без миссий, `backspace_edits` — стирать текст Backspace при вводе в полях
3. **Сессия обучения:** `current_lesson` — номер текущего урока, `current_sentence` — номер предложения внутри урока, `completed` — список пройденных уроков, `score` — XP за текущую сессию
4. **Серия дней ( streak ):** отсчитывается от даты первого запуска, сброс на 0 если дни не проходят подряд (настройка в `settings.py`), хранение в `session.streak`
5. **Cargo редактирование:** пилот может редактировать текст `cargo.txt` (слепая печать), кнопка «Проверить ИИ» вызывает `glue_fix.py`, сохраняет исправленный текст поверх
6. **Legacy поддержка:** если есть старый `session.json`, данные мапятся: `text` → `session.text`, `index` → `session.index`, остальные поля заполняются по умолчанию

---

## Тексты и i18n

**Ключевые префиксы в `stamina/i18n/*.json`** (ru.json例):  
`Настройки`, `Звук`, `Микрофон`, `Галочка «Песочница · без миссий»`, `Сброс серии`, `Сброс на 0`, `Начать сброс`, `Подтвердите сброс прогресса?`, `Вы уверены, что хотите сбросить весь прогресс по английскому?`, `XP за урок:`, `XP за миссию:`, `XP за предложение:`, `Бонус за серию:`, `Общий XP:`, `Уровень:`, `Серия дней:`, `Ранг:`, `Ниже порога`, `Доступно`, `Достигнут`, `Пройдено уроков:`, `Пройдено миссий:`, `Пропощено предложений:`, `Следующий уровень требует {0} XP`, `Прогресс сохранен`, `Прогресс загружен`, `Ошибка сохранения`, `Ошибка загрузки`, `Сбросить прогресс`, `Сброс серии дней`, `Сброс на 0`, `Сменить скин`, `Журнал борта`, `Портал`, `Показывать медали`

**Все 7 языков:** ru, uk, en, de, es, fr, it.  
**Тексты без `_t()`:** многие строки в `storage.py`, `session_storage.py` — чистый русский, i18n-долг не rast'.

---

## Данные и ресурсы

- **Store JSON:** `store.json` — лежит в `%APPDATA%\Stamina\`, структура: `{english_trainer: {...}, english_books: {...}}`, ключи настраиваются в `storage.py`
- **Session JSON:** `session.json` —legacy формат, лежит в `%APPDATA%\Stamina\<nick>\`, читается при входе, данные мапятся в store
- **Cargo файл:** `cargo.txt` — текст слепой печати, лежит в `%APPDATA%\Stamina\<nick>\`, редактируется pilot'ом, проверка через `glue_fix.py`
- **Настройки store ключи:** `sound_volume`, `mic_volume`, `sandbox` (True/False), `backspace_edits` (True/False), `docker_trainer`, `progress_sound`, `preferred_skin`, `show_medals`
- **Сессия:** `session.json` хранится под тем же именем папки `<nick>`, структура: `{text, index, score, sandbox_state, level, xp, streak, rank}`

---

## Связи

| Узел | Связь |
|------|-------|
| `pilot-storage` | `pilot-entry` — store инициализируется при первом входе, пилот создается |
| `pilot-storage` | `pilot-account` — настройки (скин, медали) аккаунта читаются из store |
| `pilot-storage` | `pilot-screens` — параметры store влияют на поведение отсеков (sandbox, backspace) |
| `pilot-storage` | `lang-hub-main` — выбор языка влияет на настройки store (языковой фокус) |
| `store` | Все узлы — сохранение/загрузка прогресса, настроек под ключами `english_trainer` / `english_books` |
| `settings` | Ключи `sound_volume`, `mic_volume`, `sandbox`, `backspace_edits` читаются из store |
| `glue_fix` | `cargo.txt` проверка и починка сросшихся слов |
| `progress` | XP, уровень, ранг, серия дней хранятся в store/session |

---

## Тесты

| Файл | Покрытие |
|------|----------|
| `tests/test_storage.py` | Unit-тесты: load/store save, set/get setting, load_session/save_session, load_cargo/save_cargo, legacy session.json мапинг |
| `tests/test_pilots.py` | Интеграция: сохранение/загрузка pilots.json, обновление настроек, работа с cargo |
| `tests/test_i18n.py` | i18n проверка: все 7 языков имеют тексты настроек, отсутствие ошибок подстановки |

**Ключевые проверки:** `store.load()` возвращает корректный словарь с defaults, `store.setting.set/get` сохраняет/читает ключи, `load_session()` восстанавливает session данные, `save_session()` записывает в `session.json`, `load_cargo()` читает `cargo.txt`, `save_cargo()` сохраняет исправленный текст, legacy `session.json` мапятся в современный формат без потерь.

---

## Веб-аналог

- `D:\tmp\stw-graphify` (frontend/, backend/) — веб-версия системы настроек и хранилища.
- Статус: **частично** — веб имеет страницу настроек со слайдерами громкости, чекбоксами (sandbox, backspace edits), но `store.json` не используется — данные в localStorage, `session.json` отсутствует (сессия хранится в памяти/Redux), `cargo.txt` и редактирование текста слепой печати не поддерживается, legacy session.json мапятся не требуется (веб изначально использует новый формат),Serie дней ( streak ) считается через localStorage + дата, но логика сброса при промежутке > 24h отличается.
- чего не хватает: `store.json` под ключами `english_trainer` / `english_books`, `session.json` с полным состоянием сессии, `cargo.txt` с редактианием текста, legacy session.json мапинг, strict валидация серии дней сброса > 24h, preferred_skin и show_medals на вебе.

---

## На что обратить внимание при порте

- **Store JSON под двумя ключами:** `english_trainer` (настройки тренажера) и `english_books` (настройки книг), при переносе в веб нужно сохранить ту же структуру в localStorage
- **Серия дней ( streak ):**

  - Отсчитывается от даты первого запуска
  - Сброс на 0 если промежуток между запусками > 24 часа (настройка есть, но поведение默认)
  - Хранение в `session.streak` и `store` под одним ключом
  - На вебе нужна аналогичная логика: localStorage + сохранение даты первого запуска

- **Cargo (текст слепой печати):** `cargo.txt` редактируется pilot'ом, кнопка «Проверить ИИ» вызывает `glue_fix.py` для починки сросшихся слов, сохраняет исправленный текст поверх
- **Legacy session.json:** если старый формат присутствует, данные мапятся: `text` → `session.text`, `index` → `session.index`, остальные поля заполняются по умолчанию, новый формат store не ломает старые файлы
- **Настройки store ключи:** `sound_volume`, `mic_volume`, `sandbox`, `backspace_edits`, `docker_trainer`, `progress_sound`, `preferred_skin`, `show_medals` — все сохраняются в `store.json`, при входе читаются и применяются
- **i18n без `_t()`:** многие строки — чистый русский, следить за этим при переносе в веб
- **Обновление при выходе:** `store.save()` записывает все ключи при выходе из программы, `session.save()` — отдельное сохранение состояния сессии
- **Папка `%APPDATA%\Stamina\<nick>\`:** содержит `store.json`, `session.json`, `cargo.txt`, `settings.json`, все файлы лежат рядом с данными пилота

---