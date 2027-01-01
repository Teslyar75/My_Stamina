# docs-system — отсек «Документы»
> Сверено по ветке `agent/claude/docs-diagrams` (от `e045e6f`), 26.12.2026. Прежний узел называл веб-аналогом несуществующую
> папку `backend/app/documents/`, а `docs_visual.py` — «диаграммами»; заменён целиком. Схемы и макеты — узел `docs-schemes`.

## Файлы desktop

| Путь | Роль |
|---|---|
| `stamina/docs_hook.py` | Врезка отсека: `KEY="docs"`, `load_class`, `create`; сбой — в `docs_error.log`. Экран грузится при первом входе |
| `stamina/docs_screen.py` | `DocsScreen`: список, редактор, автосохранение (1,2 с), компактный вид, экспорт, печать, письмо |
| `stamina/docs.py` | Формат `.stdoc`, `Document`, список и поиск, корзина, версии, TXT, MD, PDF |
| `stamina/docs_export.py` | Word и HTML байтами, без Tk — общий с вебом |
| `stamina/docs_docx.py` | Чтение `.docx`, предел распаковки архива `check_zip` — общий с вебом |
| `stamina/mdlite.py` | Markdown: `runs`, `paragraphs`, `blocks` (таблица одним блоком), `to_html`, `safe_url` — общий с вебом |
| `stamina/docs_import.py`, `docs_open.py` | Открыть файл (.txt, .md, .docx, .stdoc), недавние, запись обратно в исходный файл |
| `stamina/docs_format.py` | Лента оформления, подсветка Markdown, поиск и замена, справка слева |
| `stamina/docs_visual.py` | Прячет маркеры Markdown везде, кроме строки с курсором (Ctrl+Shift+M) |
| `stamina/docs_tools.py` | Диктовка, перевод, проверка Орионом, чтение вслух |
| `stamina/docs_undo.py`, `docs_imgdrag.py` | Отмена с картинками; размер картинки за уголок |
| `stamina/docs_preview.py`, `docs_dialogs.py`, `docs_templates.py` | Просмотр; окна подтверждения, корзины, версий; 9 заготовок |
| `stamina/docs_scheme.py` | Схемы внутри отсека — см. `docs-schemes` |

## Формат `.stdoc` (format 2)
Zip: `document.json`, `images/*`, `schemes/*.json`. В `document.json`: `title`, `created`, `modified`, `segments`, при необходимости
`source`, `kind` (`flow` | `site`), `scheme_text` (надписи схем для поиска). Сегмент — `{"t": текст}` или
`{"img": "images/1.png", "w": ширина}`; у схемы ещё `"scheme": "schemes/1.json"` и `"stale": true`, если картинка отстала от источника.
Прежняя программа видит схему обычной картинкой, но при сохранении источник теряет. Формат 1 → 2: ширины картинок из экранных в логические.

## Поведение
- «+ НОВЫЙ», ▾ — заготовки и схемы; «ОТКРЫТЬ»; «УБРАТЬ» — в `.trash`; 🕘 — версии (раз в 10 минут, 20 штук); 🗑 — корзина, «насовсем» с вопросом.
- Поиск — по заголовку, тексту и надписям схем. Порядок: изменён, название, создан.
- Экспорт: Word, Markdown, HTML, TXT, PDF. Таблицы — настоящими таблицами; макет из нескольких страниц — картинка на страницу.
- Ссылки с `javascript:`, `data:`, `file:` в HTML и Word не попадают. DTD в `.docx` не разбирается.
- Клавиши: Ctrl+↑ ↓ — по списку, Ctrl+F — поиск, F9 — диктовка, Ctrl+P — печать, Ctrl+O — фокус.

- «◧ ПАНЕЛЬ» — убрать список слева (`toggle_side`, настройка `docs_side`); справка и Ctrl+F показывают его на время. Сайт — `shell/SideToggle.tsx`, `st_side_docs`, только в широком окне.

## Веб-аналог
`backend/app/api_docs.py` (список, правка с `rev`, корзина, версии, экспорт), `docs_files.py` (картинки и схемы), `docs_io.py`
(файлы), `docs_shared/` (копия модулей десктопа, `tools/sync_docs.py`), `frontend/src/docs/DocsPanel.tsx`. Описание — `docs/web/DOCS_WEB.md`.

| Десктоп | Веб | Сверка |
|---|---|---|
| `docs.py` формат | `docs_io.py` | совпало: файл открывается и там, и там |
| `docs_export.py`, `docs_docx.py`, `mdlite.py` | `docs_shared/` | совпало: копия |
| `docs_templates.py` | `docsTemplates.ts` | совпало |
| PDF через fpdf2 | печать браузера той же HTML-страницы | отличается: на сервере нет fpdf2 |
| Markdown со снимками — папка рядом | архив `.zip` | отличается: браузер скачивает один файл |
| Перевод, проверка Орионом, диктовка | нет | не переносилось |

## Тесты
`tests/test_docs*.py` — по файлу на процесс, нужен дисплей.
