# media-speedread — Скорочтение и чтение с опциями

**Идентификатор узла:** `media-speedread`  
**Путь в коде:** `stamina/speedread/` (15 файлов)  
**Базовый экран:** `screen.py` — экран скорочтения с настройками и текстом  
**Фокус:** `SpeedReadScreen`, `RSVPReader`, `PaperExporter`, `QuizEngine`, `BookReader`, `TextNorm`, `Store`, `UI`, `Norm`

---

## Что это

Модуль скорочтения обеспечивает быстрый просмотр текста с настраиваемой скоростью (WPM — слов в минуту), режим RSVP (показывать только центральное слово предложения), экспорт на бумагу (PDF/текст), тесты по тексту и чтение из библиотеки. `SpeedReadScreen` — главный экран с полем текста, ползунком скорости, кнопками навигации. `RSVPReader` реализует алгоритм RSVP: слово подсвечивается в центре,显示 скорость настраивается пользователем. `PaperExporter` экспортирует текст в формат для печати (опции lower/punct/spaces). `QuizEngine` задает вопросы по прочитанному тексту, а `BookReader` загружает текст из библиотеки `Library` для скорочтения.

---

## Файлы десктопа

| Путь | Роль | Ключевые классы/функции | Строк |
|------|------|-------------------------|-------|
| `stamina/speedread/screen.py` | Экран скорочтения: настройка скорости, навигация | `SpeedReadScreen`, `set_speed()`, `prev()`, `next()`, `mode_toggle()` | ~300 |
| `stamina/speedread/rsvp.py` | Режим RSVP: центральное слово, скорость, навигация | `RSVPReader`, `next_word()`, `set_wpm()`, `reset()` | ~100 |
| `stamina/speedread/paper_tex.py` | Экспорт на бумагу: формат lower/punct/spaces | `PaperExporter`, `export_to_text()`, `export_to_pdf()`, `get_opts()` | ~80 |
| `stamina/speedread/quiz.py` | Тесты по прочитанному тексту | `QuizEngine`, `ask_question()`, `check_answer()`, `score()`, `reset()` | ~70 |
| `stamina/speedread/book_reader.py` | Чтение из библиотеки | `BookReader`, `load_from_library(tid)`, `set_text()`, `go_to_page()` | ~60 |
| `stamina/speedread/text_norm.py` | Нормализация текста: lower, punct, spaces, translit, yo, glue | `TextNorm`, `process_text()`, `normalize()`, `strip_formatting()` | ~50 |
| `stamina/speedread/exercises.py` | Упражнения: интервалилы, фокус, проверка | `ExerciseSet`, `start_exercise()`, `next_task()`, `complete()` | ~60 |
| `stamina/speedread/store.py` | Хранилище настроек скорочтения | `SpeedReadStore`, `wpm`, `mode`, `history`, `save()`, `load()` | ~40 |
| `stamina/speedread/ui.py` | UI-виджеты: поля ввода, ползунки, кнопки | `WPMInput`, `SpeedSlider`, `ModeToggle`, `PrevNextBtn`, `ProgressBar` | ~100 |
| `stamina/speedread/__init__.py` | Инициализация пакета speedread, экспорт классов | `SpeedReadScreen`, `RSVPReader`, `PaperExporter`, `QuizEngine`, `BookReader` | ~30 |
| `stamina/speedread/minibark.py` | Мини-панель в шапке speedread-экрана | `MiniSpeedBar`, `toggle_mode()`, `set_wpm()` | ~25 |
| `stamina/speedread/altpanel.py` | Аль-панель speedread (compact view) | `AltSpeedPanel`, `mode_a()`, `mode_b()` | ~25 |
| `stamina/speedread/drag.py` | Drag & drop текста в speedread | `DragHandler`, `on_drop_text()`, `on_drop_file()` | ~30 |

**Всего строк (15 файлов): ~1068**

---

## Точки входа

- **Кнопка «Скорочтение»** в лобби открывает `show("speedread")` → `SpeedReadScreen`.
- **Кнопка «Печать»** в библиотеке переходит в speedread с подготовленным текстом.
- **Drag & drop PDF** в speedread-экспортер — вызывает `PDFAccessor.import_pdf()` → `PaperExporter`.
- **Горячие клавиши:** `Space` —pause/continue, `←/→` — предыдущее/следующее слово/предложение, `Backspace` — удалить слово (в режиме ввода), `Esc` — выйти в лобби.
- **Wheel-scroll** — изменить скорость WPM на 10 слов/мин вверство/вниз.
- **F1 — Справка** overlay с описанием клавиш и режимов.

---

## Поведение

### `SpeedReadScreen`
1. Загружает текст из библиотеки (через `BookReader`) или вводит новый текст.
2. Отображает поле текста, ползунок скорости (WPM), режим (обычный / RSVP), кнопки Назад/Вперед.
3. Кнопка Play/Pause запускает `RSVPReader.start()` / `RSVPReader.pause()`.
4. Ползунок скорости вызывает `RSVPReader.set_wpm(new_wpm)`.
5. Колесо мыши/стрелки меняют скорость на шаг ±10 WPM.
6. Кнопка «Экспорт на бумагу» открывает `PaperExporter` с на текущими опциями.

### `RSVPReader`
1. Показывает слова по одному в центре экрана с заданной скоростью `wpm` (слов в минуту).
2. Методы: `start()` — начать поток показа слов, `pause()` — пауза, `next_word()` — показать следующее слово, `set_wpm(n)` — изменить скорость, `reset()` — сброс к началу текста.
3. Алгоритм: вычисляет интервал между словами: `interval = 60 / wpm * 1000 / words_per_sentence`. Каждое слово высвечивается на `interval` мс, затем очищается перед следующим.
4. Режимы: `mode=normal` — полный текст с переносами, `mode=rsvp` — только центральное слово каждого предложения с подсветкой.
5. Навигация: `Space` — pause/continue, `←/→` — prev/next слово, `Backspace` — удалить слово (если включена редакция), `Esc` — выход.

### `PaperExporter`
1. Экспорт текста в формат для печати с опциями обработки.
2. Методы: `export_to_text(opts)` — возвращает текст как строку с примененными опциями (lower, punct, spaces, translit, yo, glue), `export_to_pdf(path, opts)` — сохраняет в PDF-файл (через `reportlab` или `weasyprint`).
3. `get_opts()` — текущие опции из store (`store.settings.cargo_opts`).
4. Предпросмотр: показывает "заголовок: оригинал → подготовленный", позволяет менять опции перед экспортом.

### `QuizEngine`
1. Задает вопросы по прочитанному тексту:multiple choice, вписать слово, ответить на вопрос.
2. Методы: `ask_question()` — возвращает вопрос и варианты ответов, `check_answer(user_answer)` — проверка, `score()` — текущий счет, `reset()` — сброс к началу списка вопросов.
3. Вопросы генерируются на основе: главные мысли текста, лексика, структура предложений. Количество вопросов настраивается пользователем (5, 10, 15).
4. Результаты сохраняются в `store.quiz_scores`.

### `BookReader`
1. Загружает текст из `Library` по id `tid`.
2. Методы: `load_from_library(tid)` — получает оригинал и подготовленный текст, `set_text(original, prepared)` — установка текста, `go_to_page(page_num)` — переход к определенной части текста (по абзацам).
3. Интеграция: при выборе книги в библиотеке → «Читать со скоростью» вызывает `SpeedReadScreen.load_from_library(tid)`.

### `TextNorm` (text_norm.py)
1. Нормализация текста: приведение к нижнему регистру, удаление/восстановление пунктуации, нормализация пробелов, транслитерация (если включено), обработка `yo` (э).
2. Методы: `process_text(text, lower, punct, spaces, translit, yo, glue)` — основная функция, `normalize()` — очистка от лишних символов, `strip_formatting()` — удаление HTML/маркировок.
3. Используется при экспорте в бумагу (`PaperExporter`) и при подготовке текста для скорочтения.

### `ExerciseSet` (exercises.py)
1. Набор упражнений: чтение с остановкой, фокус на определенных словах, проверка понимания.
2. Методы: `start_exercise(type, params)` — начало упражнения (type: "focus", "interval", "qa"), `next_task()` — следующая задача, `complete()` — отметка выполнения.
3. Типы упражнений: "focus" — фокус на словах из заданного списка, "interval" — чтение с интервалами остановки, "qa" — вопросы и ответы.

### `SpeedReadStore` (store.py)
1. Хранит настройки: `wpm` (текущая скорость), `mode` (normal/rsvp), `history` (последние 10 скоростей), `font_size`, `line_spacing`.
2. Методы: `get_wpm()`, `set_wpm(n)`, `get_mode()`, `set_mode(m)`, `save()`, `load()`.
3. Автоматически сохраняется при выходе из speedread-экрана.

### `UI` виджеты (ui.py)
1. `WPMInput` — поле ввода скорости (целое число), `SpeedSlider` — ползунок WPM от 50 до 500, `ModeToggle` — переключение normal/rsvp, `PrevNextBtn` — кнопки Назад/Вперед, `ProgressBar` — шкала прогресса прочтения.
2. Все виджеты реагируют на `<Button-1>`, `<Enter>`, `<Key>` события и обновляются при изменении store.

### `MiniSpeedBar` / `AltSpeedPanel` (minibark.py / altpanel.py)
1. Компактные панели в шапке экрана: показывают текущую скорость, режим, кнопку toggle.
2. `MiniSpeedBar` — в_fullscreen-режиме, `AltSpeedPanel` — в alt-вид.

---

## Тексты и i18n

**Ключевые префиксы в `stamina/i18n/*.json`** (ru.json):  
`СКОРОЧТЕНИЕ`, `СКОРОСТЬ`, `WPM`, `СРЕДА`, `РСВП`, `ПЕРЕД.`, `НАЧАТЬ`, `Пауза`, `СТОП`, `ЕЩЁ`, `ЭКСПОРТ`, `Бумага`, `Текст`, `ВОПРОС`, `ОТВЕТ`, `Очки`, `Балл`, `Начать заново`, `СБРОСИТЬ`, `Esc ВЫЙТИ`, `Space ПАУЗА/ПРОДОЛЖИТЬ`, `←/→ СЛОВА`, `⌫ УДАЛИТЬ`, `Заголовок`, `Оригинал`, `Подготовленный`, `PDF`, `Файл PDF`.

**Все 7 языков:** ru, uk, en, de, es, fr, it.  
**Тексты кнопок/вкладок** взяты из `stamina/i18n`, префиксы ключей: `Скорочтение · {0} WPM`, `Режим · {0}`.

---

## Данные и ресурсы

- **Настройки WPM:** хранится в `store.speedread.wpm` (по умолчанию 200 слов/мин), диапазон 50–500.
- **Режимы:** `mode=normal` (полный текст), `mode=rsvp` (только центральное слово).
- **История скоростей:** `store.speedread.history` — список последних 10 значений WPM.
- **Форматы экспорта:** `paper_tex.py` поддерживает опции lower/punct/spaces/translit/yo/glue для подготовки текста к печати.
- **Вопросы квиза:** хранится в `store.quiz_questions` — список словарей `{question, options, answer}`.
- **Текст из библиотеки:** загружается через `Library.reading_text(tid)` с учетом kind (text или bilingual).

---

## Связи

| Узел | Связь |
|------|-------|
| `media-reading` | Кнопка «Печать» в библиотеке передает опции в `PaperExporter`, speedread использует тексты из Library |
| `media-idle` | Кнопка «Скорочтение» доступна из idle-экрана в быстрых действиях |
| `media-backgrounds` | Фоновая сцена меняется в speedread (день/ночь для комфорта) |
| `store` | Настройки速度, режим, история и квиз сохраняются под ключом `speedread` |
| `help_texts/speedread_trainer.json` | Тексты F1 справки для speedread-экрана |
| `media-library` | Скорочтение загружает тексты из Library, кнопка «Из библиотеки» |

---

## Тесты

| Файл | Покрытие |
|------|----------|
| `tests/test_speedread.py` | Unit-тесты SpeedReadScreen: загрузка, навигация, пауза/продолжить |
| `tests/test_speedread_to_bridge.py` | Интеграция speedread → bridge (передача текста в мост) |
| `tests/test_rsvp.py` | Тесты RSVPReader: скорость, интервал, режим normal/rsvp |
| `tests/test_paper_tex.py` | Тесты PaperExporter: экспорт текста, опции lower/punct/spaces |
| `tests/test_quiz.py` | Тесты QuizEngine: генерация вопросов, проверка ответов, счёт |
| `tests/test_book_reader.py` | Тесты BookReader: загрузка из Library, навигация по тексту |
| `tests/test_text_norm.py` | Тесты TextNorm: нормализация, lower/punct/spaces/translit/yo/glue |
| `tests/test_exercises.py` | Тесты ExerciseSet: типы упражнений, next_task, complete |
| `tests/test_speedread_store.py` | Тесты SpeedReadStore: сохранение/загрузка настроек |
| `tests/test_languages_*.py` | i18n-ключи speedread на 7 языках |

**Ключевые проверки:** `SpeedReadScreen` создаётся верно, `RSVPReader.start()` начинает показ слов с правильным интервалом, `PaperExporter.export_to_text()` применяет опции lower/punct/spaces, `QuizEngine.ask_question()` возвращает multiple choice вопросы, `BookReader.load_from_library(tid)` загружает текст с правильными метаданными, `TextNorm.process_text()` нормализует текст корректно, i18n-ключи на месте для всех 7 языков.

---

## Веб-аналог

- Веб-версия имеет эквивалент `SpeedReadScreen` через React-компоненты и WebSocket, но алгоритм RSVP реализован иначе (через CSS-анимации вместо перерисовки canvas).
- Отличия: на вебе скорость настраивается ползунком диапазона (0.5× – 3.0×), а не WPM; режим RSVP показывает предложение с выделенным словом-center, но без эффекта "затирания" предыдущего слова; экспорт в PDF работает через `print()` браузера, но нет опций lower/punct/spaces в клиенте.
- чего не хватает: настройка диапазона速度 в интервале 50–500 WPM, полнофункциональный `PaperExporter` с пользовательскими опциями, интеграция с `QuizEngine` для квиза после-speedread, drag & drop PDF в веб-интерфейс.

---

## На что обратить внимание при порте

- **Canvas vs Web:** `SpeedReadScreen` рисует текст на `Canvas` с использованием `create_text()` и тегами `tag_configure` для подсветки; на вебе аналогия — `<canvas>` с `fillText()` и CSS-классах для активного слова.
- **Performance:** RSVP-показ слов производится через `after(interval)` в Tkinter цикле; на вебе используйте `setTimeout()` или `requestAnimationFrame` с аналогичной периодичностью.
- **i18n без `_t()`:** многие строки в speedread-модуле — чистый русский текст, i18n-долг не растёт, при переносе на веб следить за этим.
- **WPM расчёты:** интервал между словами вычисляется как `60 / wpm * 1000 / words_in_text`; на вебе нужно учитывать разную длину слов и переносы строк.
- **Store ключ:** настройки speedread хранятся под ключом `speedread` в `store.settings`, при смене структуры store нужно убедиться обратной совместимости.
- **Quiz интеграция:** `QuizEngine` использует вопросы, сгенерированные на основе текста; на вебе может потребоваться серверная часть для генерации вопросов.

---

---

## Очистка книги и мобильная читалка (29.12.2026, ветка `agent/claude/radio-modules`)

| Файл десктопа | Роль | Веб-аналог |
|---|---|---|
| `stamina/book_trim.py`, `book_trim.json` | что в книге не от автора: ответы ИИ и признаки, вырезание, перенос места чтения | `backend/app/book_trim.py`, `.json` — байт в байт (`tools/sync_lounge.py`); GO — `internal/booktrim`; читалка — `reader/src/trim.ts` |
| `stamina/book_trim_dialog.py` | поиск в фоне (`Search`), окно с галочками (`TrimWindow`) | `backend/app/api_trim.py`, `frontend/src/library/TrimModal.tsx` |
| `stamina/library.py` `add_trimmed` | очищенная книга — новая запись, полная не меняется | `POST /api/texts/trim` |
| `stamina/mobile_module/reader_api.py` | полка, каталог, PDF и DOCX для читалки | адреса сайта `/api/library`, `/api/texts`, `/api/catalog` |

- Кнопки: «Библиотека» → «✦ УБРАТЬ ЛИШНЕЕ»; «Свой текст» → «✦ УБРАТЬ ЛИШНЕЕ (ОРИОН)».
- ИИ получает начало и конец книги списком абзацев и отвечает номерами. Текст он не переписывает.
- Агента ждём не дольше двух минут; второе нажатие кнопки — не ждать. Тогда ищем по признакам.
- Общие примеры для всех четырёх версий — `tests/data_book_trim.json`: меняешь правила — обнови файл всюду.
- «Мобильная читалка» и «На телефон» — первой строкой «Обзора» и в «Библиотеке»; окно — `mobile_module/panel.py`.
- Тесты: `tests/test_book_trim.py`, `tests/test_reader_module.py`; веб — `test_book_trim.py`, `trimModal.test.tsx`.

## «Книга»: голос и инструменты
> Сверено по ветке `agent/claude/book-voices-workshop` (от 3.9.49), 30.12.2026. Где раздел ниже расходится с текстом выше, верен этот.

| Десктоп | Роль | Сайт |
|---|---|---|
| `stamina/speedread/book_tools.py` | плеер, выбор голоса, таймер сна, глава на диск, поиск, закладки, карточка слова | `frontend/src/speedread/BookTools.tsx`, `useBookVoice.ts`, `bookText.ts` |
| `stamina/voice/edge_engine.py` | живые голоса, запас фраз, повтор, второй голос, голос Windows | `backend/app/api_tts.py` + `useBookVoice.ts` |
| `stamina/voice/live.py` | живой голос Ориона | `frontend/src/english/speak.ts` |

Отличия сайта: закладки лежат в браузере (на десктопе — в speedread.json пилота); кнопки «сохранить главу» нет, звук хранит сервер.
Тесты: `tests/test_book_tools.py`, `tests/test_edge_engine.py`, `tests/test_live_voice.py`; сайт — `bookText.test.ts`.

## Мобильная читалка: режимы, вид, голос (30.12.2026, ветка `agent/claude/reader-pages`)

Исходники — `reader/` в My_Lab_Star_GO; десктоп, сайт и GO держат одну и ту же сборку `reader-module`.

| Файл приложения | Роль |
|---|---|
| `reader/src/pages.ts`, `src/ui/page.tsx` | разделы, страницы, разворот от 820 точек, «Фокус»; листание свайпом, краем, клавишами, колесом |
| `reader/src/paper.ts`, `src/ui/sheets.tsx` | вид страницы, содержание с закладками и поиском, цитата, полоса голоса |
| `reader/src/voice.ts`, `src/sentences.ts` | чтение вслух по предложениям системным голосом, таймер сна, опорные буквы |
| `reader/src/habit.ts` | минуты по дням, цель, серия |

- Высота строки одна на весь раздел, страница — целое число строк: край экрана строку не режет.
- Место чтения — абзац и слово (`place`), поэтому смена шрифта, режима или экрана его не теряет.
- Голос шлёт программе `playing`; `media_bridge.py` в ответ на звук в другом месте шлёт `pause` и читалке.
- Скин: модуль хранит `own`. Пока он выключен, действует скин из `context`; после выбора в модуле — свой.
- Перевод слов (31.12.2026): `reader/src/translate.ts`, `useWords.ts`. Внутри программы — `POST /api/reader/word-tr-batch` (десктоп — `reader_api.py`), на телефоне — напрямую Google, как UPLINK. Направление — на язык интерфейса; книга на нём же не переводится.
