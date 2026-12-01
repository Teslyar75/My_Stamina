# Сравнительная таблица: Desktop vs Web версия Star Typing

> **Правило:** Desktop (`D:\Star_Typing\stamina\`) — эталон. Web (`D:\Star_Typing\web_star_typing\`) должен достичь парности или превосходить там, где веб-паттерны дают преимущество (вкладки, пагинация, ленивая загрузка, SSR/SEO, PWA).

---

## 1. Архитектура и общие возможности

| Возможность | Desktop (эталон) | Web | Статус | Примечания |
|---|---|---|---|---|
| **Мультиязычный интерфейс** | 7 языков (ru/uk/en/de/es/fr/it) через `stamina/i18n/*.json` | 7 языков через `/api/i18n/{code}` | ✅ Парность | Web читает те же JSON из desktop репо |
| **Офлайн-режим** | Полный (всё локально) | Нет (требует сервер) | ❌ Web ограничение | PWA + Service Worker — будущее улучшение |
| **Мультимониторность** | `stamina/monitors.py` — работа с несколькими экранами, отрицательные координаты | Нет | ❌ Отсутствует | Не применимо в браузере (кроме `screen.orientation`) |
| **Полноэкранный «Зенид» (Ctrl+O / ⛶)** | `stamina/zen_mode.py` — общий фокус, двойной Esc, вложенные зениды | Нет | ❌ Отсутствует | Можно сделать через Fullscreen API + клавиатурные хуксы |
| **Рабочие окна в опытном пилоте** | `stamina/ui/experienced.py` — вложенные окна с черточками, радио, слайдшоу | Нет | ❌ Отсутствует | Уникальная desktop-фича, веб-аналог — модальные панели/сайдбары |
| **Голосовое управление (микрофон)** | Vosk (офлайн) + `voice/stt.py`, `voice/mic.py` | Web Speech API (только онлайн) | ⚠️ Частично | Web: `SpeechRecognition` — только Chrome/Edge, требует HTTPS |
| **Озвучка (TTS)** | `stamina/tts_edge.py` — edge-tts → SAPI fallback, подсветка кнопок | `/api/tts` — edge-tts в контейнере | ✅ Парность | Web использует тот же edge-tts через API |
| **Автообновление** | `stamina/updater.py` — проверка релизов GitHub, кнопка «Обновить сейчас» | Нет | ❌ Отсутствует | PWA self-update возможен |
| **Хранилище настроек/прогресса** | JSON в `%APPDATA%\Stamina` + SQLite | PostgreSQL (общий аккаунт) + localStorage | ✅ Парность | Web: синхронизация между устройствами — преимущество |

---

## 2. Раздел «АНГЛИЙСКИЙ» (11 подвкладок)

| Подраздел | Desktop (`stamina/english/pages_*.py`) | Web (`frontend/src/english/*.tsx`) | Статус | Детали |
|---|---|---|---|---|
| **Обзор (Overview)** | `EnglishOverview` — XP, ранг, книга, быстрые действия | `EnglishOverview.tsx` | ✅ Парность | Web: лучше — пагинация, skeleton loaders |
| **Наборы (Sets / Star Maps)** | `SetsHubPage` — 4 таба: Стандарт / CEFR / Глаголы / Из книги | `SetsHubPage.tsx` | ✅ Парность | Web: вкладки вместо переключателей, бесконечный скролл |
| **Сканер (Scanner)** | `ScannerPage` — карточки, фокус (O/Ctrl+O), перевод (T), озвучка (S), автоподгонка шрифта | `ScannerPage.tsx` | ✅ Парность | Web: `ResizeObserver` вместо `<Configure>`, лучше UX |
| **Миссии (Practice)** | `MissionsPage` — 4 режима, ASR, микрофон, таймер | `MissionsPage.tsx` | ✅ Парность | Web: Web Speech API вместо Vosk |
| **Проверка (Review)** | SM-2, обратные карточки, озвучка | `ReviewPage.tsx` | ✅ Парность | |
| **Склад (Warehouse)** | Этапы выучивания, прогресс-бары | `WarehousePage.tsx` | ✅ Парность | |
| **Из книги (Book / From Book)** | `FromBookPage` + `pages_book.py` — сегменты, озвучка | `FromBookPage.tsx` | ✅ Парность | |
| **Грамматика (Grammar)** | `pages_grammar.py` — Мёрфи A1–B2 + Advanced C1/C2 (100 уроков), вкладки, ПРАВИЛО/ПРОВЕРЬ СЕБЯ | `GrammarPage.tsx` — две книги, вкладки, theory/drills, check API | ✅ Парность | Web: ленивая загрузка уроков, лучше навигация |
| **Списки (Lists)** | `ListsPage` — тематические, пользовательские | `ListsPage.tsx` | ✅ Парность | |
| **Журнал (Log)** | `LogPage` — ошибки, повтор, миссии по ошибкам | `LogPage.tsx` | ✅ Парность | |
| **Настройки (Settings)** | `SettingsPage` — TTS, ASR, длина миссии, цели | `SettingsPage.tsx` | ✅ Парность | |

**Итог по Английскому:** 🟢 **Полная парность** (все 11 подвкладок реализованы). Web в некоторых местах лучше (пагинация, ленивая загрузка, SSR-готовность).

---

## 3. Раздел «ИНОСТРАННЫЕ ЯЗЫКИ» (DE/FR/ES/IT)

| Подраздел | Desktop (`stamina/languages/*.py`) | Web (`frontend/src/languages/*.tsx`) | Статус | Детали |
|---|---|---|---|---|
| **Сетка языков (Overview)** | `LanguagesScreen._show_language_grid` — карточки с флагами, уровнем XP | `LanguagesOverview.tsx` | ✅ Парность | Web: грид-верстка, responsive |
| **Наборы (Sets)** | Частотные полосы + CEFR уровни, поиск, «знаю» | `LanguagesSetsPage.tsx` | ✅ Парность | Web: пагинация 24/стр, debounced поиск |
| **CEFR уровни** | `CefrPage` — слова по уровням A1–C2 | (в Sets) | ✅ Парность | Web: объединено во вкладки Sets |
| **Сканер (Scanner)** | `ScannerPage` — фокус, перевод, озвучка, автоподгонка | `LanguagesScannerPage.tsx` | ✅ Парность | Web: использует общий `/api/tts` |
| **Миссии (Practice)** | 4 режима: random/speaking/reading/questions | `LanguagesPracticePage.tsx` | ✅ Парность | |
| **Чтение (Reading)** | `ReadingPage` — тексты, перевод, подсветка слов | `LanguagesReadingPage.tsx` (заглушка) | ⚠️ **Частично** | Desktop: полноценные тексты; Web: только каркас |
| **Проверка (Review)** | SM-2 адаптированный под плагин | `LanguagesReviewPage.tsx` | ✅ Парность | |
| **Склад (Warehouse)** | Этапы выучивания слов плагина | `LanguagesWarehousePage.tsx` | ✅ Парность | |
| **Из книги (Book)** | Тексты из плагина (есть не у всех) | `LanguagesBookPage.tsx` (заглушка) | ⚠️ **Частично** | Desktop: плагин может предоставлять тексты; Web: UI есть, контент зависит от плагина |
| **Журнал (Log)** | Ошибки, повтор | `LanguagesLogPage.tsx` | ✅ Парность | |
| **Настройки (Settings)** | Языко-специфичные настройки | `LanguagesSettingsPage.tsx` | ✅ Парность | |
| **Грамматика (Grammar)** | `GrammarPage` — уровни A1–C2, уроки, теория (блоки/таблицы/примеры), упражнения (choice/fill/reorder/transform), bridges, traps, ПРАВИЛО/ПРОВЕРЬ СЕБЯ | `LanguagesGrammarPage.tsx` | 🟡 **В разработке** | Backend API готов (`/api/languages/{code}/grammar/*`), UI: структура есть, нужны: theory blocks rendering, tables, exercises с проверкой, ПРАВИЛО/ПРОВЕРЬ СЕБЯ, прогресс worked/known |

**Итог по Иностранным языкам:** 🟡 **80% готово**. Блокер — **Грамматика** (нужен полноценный UI как у English GrammarPage). Reading/Book — зависят от контента плагинов.

---

## 4. Лаунж / Отдых — Терминальные тренажёры

| Тренажёр | Desktop (`stamina/lounge/*_trainer.py`) | Web (`frontend/src/lounge/`) | Статус | Сложность |
|---|---|---|---|---|
| **Docker Trainer** | 13 миссий + песочница, терминал UI, справочник F2 (11 тем, 103 команды), симулятор (образы, контейнеры, порты, тома, сети, compose, build, prune) | ❌ Отсутствует | 🔴 **Нет** | Высокая (порт `docker_sim.py` → TS + терминал UI) |
| **Linux Trainer** | 12 миссий + песочница (права, архивы, конвейеры, cron, ssh) | ❌ Отсутствует | 🔴 **Нет** | Высокая (порт `terminal_sim.py` → TS) |
| **PowerShell Trainer** | 13 миссий + песочница (конвейеры, Where-Object, Measure-Object, JSON, порт) | ❌ Отсутствует | 🔴 **Нет** | Высокая (порт `terminal_sim.py` → TS) |
| **VIM Trainer** | Модальный редактор (Normal/Insert/Visual/Command), 12 уроков на сетке, F2 панель (14 тем, 95 клавиш, честные пометки sim/partial/false, кнопка «К уроку») | ❌ Отсутствует | 🔴 **Нет** | Очень высокая (порт `vim_engine.py` + Canvas рендер) |
| **Общий терминальный симулятор** | `terminal_sim.py` — FS (права, владелец, cwd, архивы, cron, env), парсер `&&` `;` `|` (pipe) | ❌ Отсутствует | 🔴 **Нет** | База для всех трёх выше |

**Итог по Лаунжу:** 🔴 **Полное отсутствие**. Это **Приоритет 2** в `PLAN_WEB_PARITY.md` (7-9 недель). Требует порта Python симуляторов в TypeScript + Canvas/terminal UI.

---

## 5. Лаунж / Отдых — Терраформер (Стратегия)

| Компонент | Desktop (`stamina/terraformer_*.py`, `stamina/lounge/trainer.py`) | Web | Статус | Сложность |
|---|---|---|---|---|
| **Изометрический рендер** | `iso.py` — ромбические тайлы 2:1, дробные высоты, рельеф (FBM), `tile_polygon`, `pick_surface`, `apply_zoom` с якорем на поверхности | ❌ Отсутствует | 🔴 **Нет** | Очень высокая (Canvas/WebGL, порт `iso.py` → TS) |
| **Рельеф** | Детерминированный FBM шум, `elev` в чертеже v7, стены (`wall_drop_gz`) | ❌ Отсутствует | 🔴 **Нет** | Высокая |
| **Юниты с масштабом по уровню** | A1=1.0 … C2=1.6, спрайты из `terraformer_models.frame_polys` через PIL | ❌ Отсутствует | 🔴 **Нет** | Высокая (спрайты → PNG/JSON, рендер на Canvas) |
| **Туман войны** | `explored`/`visited`, расширение карты, гибель червя = потеря 50% разведанного | ❌ Отсутствует | 🔴 **Нет** | Средняя |
| **Здания / экономика** | 8 зданий с высотой/ценой/доходом/уровнем, связи, тики | ❌ Отсутствует | 🔴 **Нет** | Средняя |
| **Песчаный червь** | След, специя, обход месторождений, атака юнитов | ❌ Отсутствует | 🔴 **Нет** | Средняя |
| **Миссии (24, 3 на уровень)** | Alert/Mission/MissionBook, HUD, оверлеи | ❌ Отсутствует | 🔴 **Нет** | Средняя |
| **Галерея уровней A1–C2** | Мини-карты находок по сиду, раскладки клавиатур | ❌ Отсутствует | 🔴 **Нет** | Низкая (данные есть в API) |
| **Управление** | ПКМ-рамка, ЛКМ клик/приказ, СКМ панорама, Ctrl+колесо зум, клавиатура (VIM-ходы h/j/k/l, w/b, gg/G) | ❌ Отсутствует | 🔴 **Нет** | Высокая |

**Итог по Терраформеру:** 🔴 **Полное отсутствие**. **Приоритет 3** (4-6 недель). Требует полного порта игровой логики + Canvas/WebGL рендера.

---

## 6. Лаунж / Отдых — Аркадные игры (уже есть в Web)

| Игра | Desktop | Web (`frontend/src/lounge/`) | Статус |
|---|---|---|---|
| **Breakout** | `breakout.py` | `BreakoutGame.tsx` | ✅ Парность |
| **Snake** | `snake.py` | `SnakeGame.tsx` | ✅ Парность |
| **Tetris** | `tetris.py` | `TetrisGame.tsx` | ✅ Парность |

---

## 7. Опытный пилот (Expert Mode)

| Возможность | Desktop (`stamina/ui/experienced.py`, `stamina/ui/timeline.py`) | Web | Статус |
|---|---|---|---|
| **Черточки (дашборд)** | Верхняя/правая ленты, ховер-рост, попап-таблицы | ❌ Нет | 🔴 |
| **Клавиатурная навигация** | ←/→ верхняя, ↑/↓ правая, Enter открывает, Esc закрывает, Ctrl+1…N хоткеи | ❌ Нет | 🔴 |
| **Рабочие окна в зениде** | Открытие по черточке → полноэкранное окно, черточки/радио поверх, двойной Esc выход | ❌ Нет | 🔴 |
| **Слайдшоу на пустом экране** | Кроссфейд картинок, `Image.blend` | ❌ Нет | 🔴 |
| **Кнопка «ЭКРАН» (F11/overrideredirect)** | Нативный полноэкранный режим на конкретном мониторе | ❌ Нет | 🔴 |
| **Вложенный зенид (грамматика в окне)** | `zen_mode.py` реестр, родительский не закрывается | ❌ Нет | 🔴 |

**Итог:** 🔴 **Уникальная desktop-фича**. Веб-аналог — другое UX (сайдбары, модалки, командая палитра). Не переносить 1-в-1, а переосмыслить для веба.

---

## 8. Скорочтение / Чтение / Лаборатория / Орион / Другие отсеки

| Отсек | Desktop | Web | Статус |
|---|---|---|---|
| **Скорочтение (Speedread)** | `speedread_hook.py`, `pages_misc.py` | `frontend/src/speedread/` | ✅ Парность (проверено) |
| **Чтение (Reader/Guide)** | `docs_screen.py`, `guide_idle.py` | `frontend/src/reader/`, `frontend/src/guide/` | ✅ Парность |
| **Лаборатория** | `laboratory.py`, `lab_data.py` | `frontend/src/lab/` | ✅ Парность |
| **Орион (персонаж/прогресс)** | `orion.py`, `orion_screen.py`, `orion_link.py` | `frontend/src/orion/` | ✅ Парность |
| **Радио** | `radio_hook.py`, `radio_browser.py` | `frontend/src/radio/` | ✅ Парность |
| **Миссии (общие)** | `missions.py` | `frontend/src/missions/` | ✅ Парность |
| **Карго / Полёт** | `cargo` + `flightlog` | `frontend/src/cargo/`, `frontend/src/flightlog/` | ✅ Парность |

---

## 9. Backend API готовность (для Web)

| API раздел | Статус | Файл |
|---|---|---|
| **Языки (плагины DE/FR/ES/IT)** | ✅ Готов | `api_languages.py`, `api_language_learning.py` |
| **Английский (все подсистемы)** | ✅ Готов | `api_english.py` (130 KB) |
| **Терминальные тренажёры** | ❌ Нет | Нужен порт симуляторов + API |
| **Терраформер** | ❌ Нет | Нужен порт стратегии + API |
| **TTS (edge-tts)** | ✅ Готов | `api_tts.py` |
| **i18n** | ✅ Готов | `api_languages.py::_table()` |
| **Прогресс / XP / Known** | ✅ Готов | `course_progress.py`, `LanguageWordProgress` |
| **Грамматика (плагины)** | ✅ Готов | `api_language_learning.py::grammar_*` |

---

## 10. Приоритеты доделки Web (из `PLAN_WEB_PARITY.md`)

| Приоритет | Область | Оценка | Блокеры |
|---|---|---|---|
| **1** | **Иностранные языки — Грамматика UI** | 1 неделя | `LanguagesGrammarPage.tsx` — нужен рендер theory blocks, tables, exercises, ПРАВИЛО/ПРОВЕРЬ СЕБЯ |
| **1** | **Иностранные языки — Reading/Book контент** | Зависит от плагинов | Плагины DE/FR/ES/IT должны предоставлять тексты |
| **2** | **Терминальные тренажёры (Docker/Linux/PS/VIM)** | 7-9 недель | Порт `terminal_sim.py`, `docker_sim.py`, `vim_engine.py` → TypeScript + Canvas терминал |
| **3** | **Терраформер (изометрия + стратегия)** | 4-6 недель | Порт `iso.py`, `terraformer_strategy.py`, `terraformer_trainer.py` → Canvas/WebGL |
| **4** | **Доработка English парности** | 1 неделя | Микрофон (Web Speech API vs Vosk), озвучка синхронизация |

---

## 11. Технический долг / Улучшения Web над Desktop

| Область | Desktop подход | Web улучшение |
|---|---|---|
| **Навигация** | Вкладки в Tkinter (переключение фреймов) | React Router + Deep linking + Browser history |
| **Загрузка данных** | Синхронная / `after(1)` порции | Suspense + React Query + пагинация + бесконечный скролл |
| **Состояние** | Глобальные переменные, `app` объект | Zustand/Redux + React Context + URL state |
| **Тесты** | `pytest` + Tkinter (нужен дисплей) | `vitest` (unit) + `playwright` (e2e) — headless CI |
| **Развёртывание** | `.venv` + `install.bat` | Docker Compose + GitHub Actions + Vercel/Cloudflare Pages |
| **Обновления** | Ручная проверка GitHub | PWA auto-update + Service Worker |
| **Доступность** | Базовая (Tkinter) | WCAG 2.1 AA — семантика, ARIA, клавиатурная навигация |
| **SEO / Социальные** | Нет | SSR/SSG (Next.js миграция — опционально) для лендинга |

---

## 12. Итоговая сводка

| Категория | Парность | Комментарий |
|---|---|---|
| **Английский (11 табов)** | 🟢 **100%** | Готово, качество высокое |
| **Иностранные языки (DE/FR/ES/IT)** | 🟡 **~80%** | Грамматика UI — основной долг; Reading/Book — зависит от контента плагинов |
| **Аркадные игры (Breakout/Snake/Tetris)** | 🟢 **100%** | Готово |
| **Терминальные тренажёры** | 🔴 **0%** | Приоритет 2, 7-9 недель, сложнейший порт |
| **Терраформер (стратегия)** | 🔴 **0%** | Приоритет 3, 4-6 недель, Canvas/WebGL |
| **Опытный пилот** | 🔴 **0%** | Desktop-специфика, веб-аналог нужен другой |
| **Остальные отсеки (Орион, Лаб, Радио, Скорочтение)** | 🟢 **100%** | Готово |
| **Backend API** | 🟢 **Готов для языков** | Для тренажёров/терраформера — нет |

---

## Рекомендуемый следующий шаг

1. **Доделать `LanguagesGrammarPage.tsx`** — это разблокирует 100% парности по разделам «Иностранные языки». Backend API уже готов, нужны только React компоненты: theory blocks, tables, exercises (choice/fill/reorder/transform), кнопки ПРАВИЛО/ПРОВЕРЬ СЕБЯ, прогресс worked/known.
2. **Проверить Reading/Book** для DE/FR/ES/IT — если плагины отдают тексты через API, UI уже есть (`LanguagesReadingPage`, `LanguagesBookPage`).
3. **Терминальные тренажёры** — отдельный большой эпик, начинать с порта `terminal_sim.py` → TypeScript (общая база для Docker/Linux/PS).
4. **Терраформер** — после терминалов, так как использует отдельный стек (Canvas/WebGL).

---

*Таблица актуальна на 01.12.2026. Desktop реф: `master` `7391c3b` (включает terraformer iso v3, experienced keyboard popup). Web реф: `web_star_typing` HEAD.*