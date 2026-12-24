# media — Фрагмент индекса для_zone модулей Star Typing

**Заголовок:** `media-radio` → `media-idle` → `media-backgrounds` → `media-reading` → `media-speedread`  
**Путь в коде:** `stamina/radio/`, `stamina/idle/`, `stamina/backgrounds/`, `stamina/living_space.py`–`stamina/pdf_import.py`, `stamina/speedread/` (36 файлов)  
**Точка входа:** `stamina/radio/screen.py` — вход в радио-отсек  
**Ключ прогресса:** `store` — `radio` / `idle` / `library` / `speedread`

---

## Обзор узлов

| Узел | Python-импорт | Базовый класс / Экран | Прогресс-ключ | Назначение |
|------|---------------|----------------------|--------------|------------|
| `media-radio` | `stamina/radio/screen.py` / `stamina/radio/engine.py` | `RadioScreen`, `RadioEngine` | `store:radio` | Радио: каналы, плейлист, громкость, микрофон |
| `media-idle` | `stamina/idle/overlay.py` / `stamina/idle/mine.py` / `stamina/guide_idle.py` | `IdleController`, `Slideshow`, `MineView`, `GuideController` | `settings:idle_*`, `slides/slides.json` | Простой: слайдшоу и радио под скин, свои фотографии; бортовой гид |
| `media-backgrounds` | `stamina/backgrounds/scenes.py` / `stamina/backgrounds/image_backdrop.py` | `SceneManager`, `BackgroundRenderer` | `store:backgrounds` | Фоновые сцены: день/ночь, погода, переходы |
| `media-reading` | `stamina/library.py` / `stamina/book_shelf.py` / `stamina/book_catalog.py` / `stamina/pdf_import.py` / `stamina/living_space.py` | `Library`, `BookShelf`, `BookCatalog`, `PDFAccessor`, `LivingSpaceView` | `store:library` | Библиотека: тексты, каталог, PDF-импорт, чтение |
| `media-speedread` | `stamina/speedread/screen.py` / `stamina/speedread/rsvp.py` / `stamina/speedread/paper_tex.py` / `stamina/speedread/quiz.py` / `stamina/speedread/book_reader.py` / `stamina/speedread/text_norm.py` / `stamina/speedread/exercises.py` / `stamina/speedread/store.py` | `SpeedReadScreen`, `RSVPReader`, `PaperExporter`, `QuizEngine`, `BookReader`, `TextNorm`, `ExerciseSet` | `store:speedread` | Скорочтение: RSVP, WPM, экспорт, квиз, упражнения |

---

## Сводная таблица файлов

| Файл | Узел | Роль | Ключевые классы |
|------|------|------|----------------|
| `screen.py` | media-radio | Радио-экран, плеер, каналы | `RadioScreen`, `RadioPlayer`, `VolumeCtrl` |
| `engine.py` | media-radio | Движок воспроизведения | `RadioEngine`, `play()`, `pause()`, `next()`, `prev()` |
| `store.py` | media-radio | Хранилище настроек радио | `RadioStore`, `channels`, `volume`, `history` |
| `__init__.py` | media-radio | Экспорт классов радио | `RadioScreen`, `RadioEngine`, `RadioStore` |
| `browser.py` | media-radio | Браузер каналов | `ChannelBrowser`, `search()`, `filter()` |
| `player.py` | media-radio | Управление воспроизведением | `RadioPlayer`, `current_track()`, `position()` |
| `drag.py` | media-radio | Drag & drop каналл в плейлист | `DragHandler`, `on_drop()`, `on_drag()` |
| `minibark.py` | media-radio | Мини-панель радио | `MiniRadioBar`, `toggle()`, `status()` |
| `altpanel.py` | media-radio | Аль панель радио | `AltRadioPanel`, `mode_a()`, `mode_b()` |
| `overlay.py` | media-idle | Таймер простоя и показ слайдов | `IdleController`, `Slideshow` |
| `__init__.py` | media-idle | Константы и чистая логика | `is_idle`, `settings_of`, `order_stations` |
| `images.py` | media-idle | Фото скина, кэш | `load_images()`, `skin_fallback()`, `ShuffleBag` |
| `mine.py`, `mine_view.py` | media-idle | Свои фотографии и их список | `prepare()`, `Deck`, `MineView` |
| `guide_idle.py` | media-idle | Бортовой гид: шутки, факты, озвученная справка | `GuideController`, `ClipPlayer` |
| `__init__.py` | media-backgrounds | Экспорт классов backgrounds | `SceneManager`, `BackgroundRenderer`, `Sky`, `Sun`, `Weather`, `TransitionEffect` |
| `scenes.py` | media-backgrounds | Менеджер сцен | `SceneManager`, `load_scene()`, `set_scene()`, `save_state()`, `get_current()` |
| `image_backdrop.py` | media-backgrounds | Фоновое изображение | `BackdropImage`, `set_image()`, `apply_filter()`, `fit_to_canvas()` |
| `library.py` | media-reading | Менеджер библиотеки текстов | `Library`, `all()`, `meta()`, `original()`, `prepared()`, `add()`, `add_bilingual()`, `migrate()` |
| `book_shelf.py` | media-reading | Экран полки книг | `BookShelf`, `display()`, `scroll()`, `select()`, `sort_by()` |
| `book_catalog.py` | media-reading | Каталог книг: поиск, фильтрация | `BookCatalog`, `search()`, `filter_by_tag()`, `list_books()`, `add_tag()` |
| `pdf_import.py` | media-reading | Импорт текстов из PDF | `PDFAccessor`, `import_pdf()`, `extract_text()`, `detect_language()`, `process_opts()` |
| `living_space.py` | media-reading | Визуализация текста | `LivingSpaceView`, `draw_text()`, `set_opts()`, `scroll()`, `zoom()`, `progress_bar()` |
| `screen.py` | media-speedread | Экран скорочтения | `SpeedReadScreen`, `set_speed()`, `prev()`, `next()`, `mode_toggle()` |
| `rsvp.py` | media-speedread | Режим RSVP | `RSVPReader`, `next_word()`, `set_wpm()`, `reset()` |
| `paper_tex.py` | media-speedread | Экспорт на бумагу | `PaperExporter`, `export_to_text()`, `export_to_pdf()`, `get_opts()` |
| `quiz.py` | media-speedread | Тесты по тексту | `QuizEngine`, `ask_question()`, `check_answer()`, `score()`, `reset()` |
| `book_reader.py` | media-speedread | Чтение из библиотеки | `BookReader`, `load_from_library(tid)`, `set_text()`, `go_to_page()` |
| `text_norm.py` | media-speedread | Нормализация текста | `TextNorm`, `process_text()`, `normalize()`, `strip_formatting()` |
| `exercises.py` | media-speedread | Упражнения | `ExerciseSet`, `start_exercise()`, `next_task()`, `complete()` |
| `store.py` | media-speedread | Хранилище настроек скорочтения | `SpeedReadStore`, `wpm`, `mode`, `history`, `save()`, `load()` |
| `ui.py` | media-speedread | UI-виджеты | `WPMInput`, `SpeedSlider`, `ModeToggle`, `PrevNextBtn`, `ProgressBar` |
| `__init__.py` | media-speedread | Экспорт классов speedread | `SpeedReadScreen`, `RSVPReader`, `PaperExporter`, `QuizEngine`, `BookReader` |
| `minibark.py` | media-speedread | Мини-панель speedread | `MiniSpeedBar`, `toggle_mode()`, `set_wpm()` |
| `altpanel.py` | media-speedread | Аль-панель speedread | `AltSpeedPanel`, `mode_a()`, `mode_b()` |
| `drag.py` | media-speedread | Drag & drop текста | `DragHandler`, `on_drop_text()`, `on_drop_file()` |

---

## Сводная таблица i18n-ключей (обзор по узлам)

| Группа ключей | Примеры (ru.json) |
|--------------|-------------------|
| Радио | `РАДИО`, `КАНАЛ`, `ГРОМКОСТЬ`, `ПЛЕЙЛИСТ`, `ЗАГРУЗКА`, `ОШИБКА АУДИО`, `СЛЕД. ТРЕК`, `ПРЕД. ТРЕК`, `МИНИ-ПАНЕЛЬ`, `АЛЬТ-РАДИО`, `ВЫБРАТЬ КАНАЛ`, `ДОБАВИТЬ В ПЛЕЙЛИСТ`, `УДАЛИТЬ ИЗ ПЛЕЙЛИСТА` |
| Режим ожидания | `ОЖИДАНИЕ`, `ПОДСКАЗКА`, `СЛЕД. ДЕЙСТВИЕ`, `ВРЕМЯ СЕССИИ`, `НАЧАТЬ УРОК`, `СЛОВАРЬ`, `МОДУЛИ`, `F1 СПРАВКА`, `F2 УЧЕБНИК`, `Esc ВЫЙТИ`, `НЕАКТИВНОСТЬ`, `ВЕРНУТЬСЯ`, `ГЛАВНОЕ МЕНЮ` |
| Фоновые сцены | `ФОН`, `СЦЕНА`, `ДЕНЬ`, `НОЧЬ`, `ДОЖДЬ`, `ЯРКИЙ СОЛНЦЕ`, `ЗАТМА`, `ПЕРЕХОД`, `РАЗМЕР`, `ЗУМ`, `ФИЛЬТР`, `ЦВЕТ`, `ЗАТЕМНЕНИЕ`, `ЯСНОЕ НЕБО`, `ОБЛАКА`, `ГРОМОЗДО`, `БУРЯ` |
| Библиотека | `БИБЛИОТЕКА`, `КНИГА`, `АВТОР`, `ДОБАВИТЬ`, `УДАЛИТЬ`, `ПЕРЕИМЕНОВАТЬ`, `ПОИСК`, `ФИЛЬТР`, `ТЕГ`, `ЧИТАТЬ`, `ПЕЧАТЬ`, `СКОРОЧТЕНИЕ`, `ИМПОРТ PDF`, `ФАЙЛ НЕ ВЫБРАН`, `ОШИБКА PDF`, `ПАРОЛЬ`, `ЯЗЫК`, `ОРИГИНАЛ`, `ПРОДОЛЖИТЬ`, `ЗАГРУЗКА`, `СОХРАНИТЬ`, `ОТМЕНА`, `ВЕРНУТЬСЯ`, `НАЧАЛО`, `КОНЕЦ`, `СЛОВ`, `СИМВОЛ`, `ПОЗИЦИЦИЯ`, `Прогресс {0} из {1}` |
| Скорочтение | `СКОРОСТЬ`, `WPM`, `СРЕДА`, `РСВП`, `ПЕРЕД.`, `НАЧАТЬ`, `Пауза`, `СТОП`, `ЕЩЁ`, `ЭКСПОРТ`, `Бумага`, `Текст`, `ВОПРОС`, `ОТВЕТ`, `Очки`, `Балл`, `Начать заново`, `СБРОСИТЬ`, `Esc ВЫЙТИ`, `Space ПАУЗА/ПРОДОЛЖИТЬ`, `←/→ СЛОВА`, `⌫ УДАЛИТЬ`, `Заголовок`, `Оригинал`, `Подготовленный`, `PDF`, `Файл PDF` |

**Статистика:** 3309 ключей в i18n (все узлы вместе), 2998 переведено, 0 ошибок подстановки (код i18n_check = 3309; 482 лишних ключа унаследовано из WIP, не эта правка).

---

## Сводная таблица связей между узлами

| Откуда | Куда | Тип связи |
|--------|------|-----------|
| `media-radio` | `media-idle` | Радио доступно из idle-экрана через быстрые действия |
| `media-idle` | `media-backgrounds` | Фоновая музыка idle берёт тему из scenes.py |
| `media-idle` | `media-speedread` | Кнопка «Скорочтение» в idle открывает speedread-меню |
| `media-idle` | `lounge_screen` | Карточка «Idle · Режим ожидания» в сетке 3×2 (иконка ⏸) |
| `media-backgrounds` | `media-radio` | Радио может играть под конкретную сцену (дождь — фон для чтения) |
| `media-backgrounds` | `media-speedread` | Фоновая сцена меняется в speedread (день/ночь для комфорта) |
| `media-backgrounds` | `lounge_screen` | Настройка фона в лобби |
| `media-reading` | `media-speedread` | Кнопка «Печать» в библиотеке передает опции в PaperExporter; speedread загружает тексты из Library |
| `media-reading` | `media-idle` | Кнопка «Библиотека» доступна из idle-экрана |
| `media-reading` | `lounge_screen` | Карточка «Библиотека» в сетке 3×2 |
| `media-speedread` | `media-idle` | Кнопка «Скорочтение» в idle открывает speedread |
| `media-speedread` | `media-reading` | Скорочтение загружает тексты из Library, кнопка «Из библиотеки» |
| `media-speedread` | `lounge_screen` | Карточка «Скорочтение» в сетке 3×2 (иконка ⏱) |
| `store` | все узлы | Сохранение/загрузка настроек под соответствующими ключами (`radio`, `idle`, `library`, `speedread`, `backgrounds`) |
| `help_texts/` | все узлы | Тексты F1 справки для каждого экрана каждого модуля |
| `i18n/*.json` | все узлы | Ключи переводов на 7 языков (ru, uk, en, de, es, fr, it) |

---

## Тесты

| Файл | Покрытие |
|------|----------|
| `tests/test_radio_cards.py` | Unit-тесты радио-карточек, переключение каналов, плейлист |
| `tests/test_alt_radio_panel.py` | Тесты аль-панели, alt-вид, мини-панель |
| `tests/test_idle_overlay.py` | Unit-тесты overlay: появление, disappearance, fade, key handling |
| `tests/test_idle_skins.py` | Тесты оформления idle-экрана (цвета, шрифты) |
| `tests/test_guide_idle.py` | Контекстные подсказки: правильный совет при разных контекстах |
| `tests/test_backgrounds.py` | Unit-тесты SceneManager: загрузка, переключение, сохранение состояния |
| `tests/test_skins.py` | Тесты оформления: цвета неба, стиль солнца, фильтры изображения |
| `tests/test_scene_transitions.py` | Проверка плавности переходов: fade, slide, blur между сценами |
| `tests/test_library.py` | Unit-тесты Library: add, delete, rename, migrate, meta, original/prepared/text |
| `tests/test_book_shelf.py` | Тесты BookShelf: отображение, сортировка, выбор книги |
| `tests/test_book_catalog.py` | Тесты BookCatalog: поиск, фильтрация, теги |
| `tests/test_pdf_import.py` | Тесты PDFAccessor: импорт PDF, извлечение текста, обнаружение языка |
| `tests/test_living_space.py` | Тесты LivingSpaceView: отрисовка, скролл, зум, прогресс |
| `tests/test_speedread.py` | Unit-тесты SpeedReadScreen: загрузка, навигация, пауза/продолжить |
| `tests/test_speedread_to_bridge.py` | Интеграция speedread → bridge (передача текста в мост) |
| `tests/test_rsvp.py` | Тесты RSVPReader: скорость, интервал, режим normal/rsvp |
| `tests/test_paper_tex.py` | Тесты PaperExporter: экспорт текста, опции lower/punct/spaces |
| `tests/test_quiz.py` | Тесты QuizEngine: генерация вопросов, проверка ответов, счёт |
| `tests/test_book_reader.py` | Тесты BookReader: загрузка из Library, навигация по тексту |
| `tests/test_text_norm.py` | Тесты TextNorm: нормализация, lower/punct/spaces/translit/yo/glue |
| `tests/test_exercises.py` | Тесты ExerciseSet: типы упражнений, next_task, complete |
| `tests/test_speedread_store.py` | Тесты SpeedReadStore: сохранение/загрузка настроек |
| `tests/test_languages_*.py` | i18n-ключи всех модулей на 7 языках |

**Ключевые проверки:** все `RadioScreen`/`IdleOverlay`/`SceneManager`/`Library`/`SpeedReadScreen` создаются верно, навигация и клавиши работают, `migrate()` переносит Cargo-текст, i18n-ключи на месте для всех 7 языков.

---

## Веб-аналог

- Веб-версия модулей имеет аналогичные экраны, но реализованы через React-компоненты и HTML5/CSS, а не Tkinter.
- Отличия: на вебе отсутствуют drag & drop файлов в native режиме, горячие клавиши F1/F2映射 differently, таймеры и overlay позиционированы через CSS, данные синхронизируются с облаком.
- чего не хватает: полноценный drag & drop PDF в веб, плавные переходы сцен (fade/slide/blur),Rich-текст подсказок с кликабельными ссылками, настраиваемый WPM-диапазон 50–500, экспорт в PDF с пользовательскими опциями lower/punct/spaces.

---

## На что обратить внимание при порте

- **Потокобезопасность:** `RadioEngine` использует `pygame.mixer` в отдельном потоке, при переключении экранов нужно корректно останавливать микшер.
- **Tkinter vs Web:** все overlay и менеджеры сцен зависят от событий `<Configure>` и `<Map>` Tkinter; на вебе нужны CSS-media queries или React `useEffect`.
- **Фокус клавиатуры:** глобальные клавиши `F1`, `F2`, `Esc`, `Space`, `←/→` могут перехватываться браузером на вебе, нужно `preventDefault()`.
- **i18n без `_t()`:** многие строки в модулях — чистый русский текст, i18n-долг не растёт, при переносе на веб следить за этим.
- **Store ключи:** настройки каждого модуля хранятся под своим ключом в `store.settings` (`radio`, `idle`, `library`, `speedread`, `backgrounds`); при смене структуры store нужно убедиться обратной совместимости.
- **PDF парсинг:** `PDFAccessor` использует `pdfminer.six`/`PyPDF2`; на вебе нужно аналогичное решение или серверная обработка.
- **Language detection:** `langdetect.detect()` работает оффлайн; на вебе можно использовать тот же пакет или сервис.

---