# docs-system — Модуль документов пилота
> Карта по commit 2fe2496 (My_Stamina 3.9.26)
## Что это
Модуль без Tk-интерфейса для работы со стандартными документами пилота (`.stdoc`): формат zip с `document.json` и изображениями, создание/загрузка/экспорт (TXT, MD, DOCX, PDF), списки, версии, корзина и снимки. Проверяется тестами, не требует графического интерфейса.

## Связанные модули (все в stamina/docs*.py)
| Модуль | Роль | Ключевые функции |
|--------|------|------------------|
| `stamina/docs.py` | Основной модуль: Document, save/load, списки, версии, экспорт, импорт | `Document`, `save`, `load`, `list_docs`, `peek`, `sort_items`, `filter_items`, `export_txt`, `export_md`, `import_md`, `export_html`, `export_docx`, `export_pdf`, `cleanup_temp`, `_free_name`, `remove_to_trash`, `list_trash`, `restore_from_trash`, `purge`, `snapshot`, `list_versions` |
| `stamina/docs_undo.py` | История правок (Ctrl+Z/Ctrl+Y) для редактора документов | `DocUndo`, прокси команд Tk, стек отмены с текстом и картинками, `MAX_GROUPS = 500`, `record_resize()` |
| `stamina/docs_tools.py` | Инструменты документов: поиск, замена, массовые операции | — |
| `stamina/docs_templates.py` | Шаблоны документов: стартовые файлы, примеры структур | — |
| `stamina/docs_screen.py` | Экран документов в интерфейсе | `DocsScreen` |
| `stamina/docs_preview.py` | Предпросмотр документов | — |
| `stamina/docs_open.py` | Открытие документов из разных источников | — |
| `stamina/docs_import.py` | Импорт документов из внешних форматов | — |
| `stamina/docs_imgdrag.py` | Drag & drop для документов | — |
| `stamina/docs_hook.py` | Хук документов: события при открытии/сохранении | — |
| `stamina/docs_format.py` | Форматирование документов: стили, шрифты, разметка | — |
| `stamina/docs_dialogs.py` | Диалоги документов: выбор формата, путь, подтверждение | — |
| `stamina/docs_visual.py` | Визуализация документов: диаграммы, структуры | — |

## Точки входа
Открывается через меню «Документы» в главном интерфейсе (кнопка «📄 Документы» на мостике/лобби) → вызов `stamina.docs_screen.DocsScreen` или `show("docs")`. Также доступно через консольную команду и горячую клавишу на клавиатуре.

## Поведение
- Создание нового документа: `new_path(title)` → уникальное имя файла `.stdoc`
- Сохранение: `save(doc)` — атомарная запись во временный файл, затем `replace`
- Загрузка: `load(path)` — чтение zip, миграция старых форматов (format 1 → 2)
- Список документов: `list_docs(by="modified")` — сортировка по дате modificiation, созданию или алфавиту
- Поиск: `filter_items(items, query)` — поиск по заголовку и тексту (регистронезависимый)
- Корзина: файлы перемещают в `documents/.trash`, восстановление — `restore_from_trash`, permanent delete — `purge`
- Версии: автоматическое сохранение раз в 10 минут, максимум 20 версий, ручной снимок — `snapshot(path)`
- Экспорт: TXT (через mdlite), MD (с картинками в отдельную папку), HTML (все в одном файле), DOCX (полное форматирование), PDF (TTF шрифты, картинки)

## Тексты и i18n
Внутренние строки (без `_t()` оберток, так как модуль без Tk):
- SUFFIX = ".stdoc"
- FORMAT = 2
- DOC_JSON = "document.json"
- DIR_NAME = "documents"
- TMP_DIR = ".tmp"
- LEGACY_TMP = (".view", ".send", ".print")
- SORTS = ("modified", "title", "created")
- TRASH_DIR = ".trash"
- VERSIONS_DIR = ".versions"
- VERSION_EVERY = 10 * 60
- VERSION_KEEP = 20

## Данные и ресурсы
- Формат `.stdoc`: zip-архив с `document.json` (заголовок, время, сегменты текста и картинок) и папка `images/` с PNG/JPEG файлами
- Папка документов: `documents/` внутри данных пилота ( `%APPDATA%\Stamina\documents\`)
- Временные файлы: `documents/.tmp/<kind>`, `.view`, `.send`, `.print`
- Корзина: `documents/.trash/`
- Версии: `documents/.versions/<timestamp>_<id>.stdoc`
- Экспорт в HTML/CSS использует встроенную стилизацию (HTML_CSS constant)
- Поиск слов в тексте: `stamina/mdlite.py`

## Связи
- Вызывается из `cockpit.py` через `show("docs")`
- Импортируется в `screen.py` как часть модуля экранов
- Работает с `stamina/archive_view.py` для архивных операций
- Использует `stamina/theme.py` для цветовых схем при экспорте
- Связь с `stamina/portal_stats.py` — статистика тестов не связана (модуль без Tk)

## Тесты
- `tests/test_docs.py` — тесты модуля docs.py (без Tk, чистые unit-тесты)
- Покрытие: создание/сохранение/загрузку документов, списки, поиск, фильтрация, корзина, версии, экспорт в форматы TXT/MD/HTML/DOCX/PDF
- Тесты проверяют миграцию старых форматов (format 1 → 2)

## Веб-аналог
- В веб-репозитории `Wed_Star_Typing_Version` аналогичный функционал реализован в `backend/app/documents/`
- Экспорт в TXT/MD/HTML/DOCX/PDF есть везде
- Формат `.stdoc` (zip) уникален для десктопной версии
- Веб использует собственную систему файлов, совместимость частичная

## На что обратить внимание при порте
- Все функции модуля лишены Tk зависимостей — легко переносятся на веб
- Формат `.stdoc` основан на zip — веб-версии используют другие форматы
- Миграция format 1 → 2 важна для обновления старых документов пилота
- Экспорт в DOCX требует наличия TTF шрифтов с кириллицей — на вебе это не нужно
- Папка `.trash` и `.versions` — десктопная особенность, веб хранит историю иначе
- Оставшиеся модули (docs_undo, docs_tools, и др.) — десктопные утилиты, веб-аналоги реализованы отдельно