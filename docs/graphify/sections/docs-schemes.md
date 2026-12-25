# docs-schemes — блок-схемы и макеты сайтов
> Сверено по ветке `agent/claude/docs-diagrams`, 26.12.2026.

## Файлы desktop

| Путь | Роль |
|---|---|
| `stamina/scheme_core.py` | Формат, проверка чужих данных `clean`, раскладка, PNG, SVG, архив страниц, «схема из списка». Без Tk |
| `stamina/scheme_model.py` | Правки: выделение, отмена, выравнивание, стрелки, страницы и блоки. Без Tk |
| `stamina/scheme_templates.py` | 7 заготовок, новые блоки, подписи фигур, блоков и цветов |
| `stamina/scheme_editor.py` | `FlowEditor`, `SiteEditor`, `ListDialog`, `NameDialog` |
| `stamina/docs_scheme.py` | `SchemeMixin`: создать, вставить, править, выгрузить; подмешан в `DocsScreen` |

## Данные
- Схема: `{"v":1,"kind":"flow","nodes":[{id,shape,x,y,w,h,text,color}],"edges":[{id,from,to,text,fs?,ts?,dash?,arrow?}]}`.
  Фигуры: `start step if io db service user note frame`. id фигур и стрелок — из одного набора.
- Макет: `{"v":1,"kind":"site","accent","pages":[{id,name,blocks:[{id,type,title,text,items:[{text,note,to}]}]}]}`.
  Блоки: `header menu hero text image cards form buttons footer`; `to` — id страницы, внешних адресов нет.
- Пределы: 1000 фигур, 2000 стрелок, 30 страниц, 60 блоков, 24 пункта.

## Как устроено
- `flow_scene` и `page_scene` дают список простых фигур с цветами-ролями. На экране схема — в цветах скина, в файле — светлая; макет всегда светлый.
- Шрифт моноширинный (Roboto Mono), буква — 0,6 кегля: переносы одинаковы в Tk, Pillow и браузере.
- Стрелка без указанных сторон выбирает их сама; из восьми путей берётся самый дешёвый. Когда фигур × стрелок больше 200 000, посторонние фигуры не обходятся.
- Картинка схемы перерисовывается при выходе из редактора, перед просмотром и выгрузкой; источник сохраняется сразу.
- SVG только создаём, чужой не читаем.

## Клавиши
Схема: Tab — по фигурам и стрелкам, стрелки — сдвиг на 10 (Shift — на 1), 1–9 — фигура, N — следующий шаг, C — стрелка, Enter — надпись,
Ctrl+Z/Y/A/D/C/X/V, + − 0 — масштаб, Delete, Esc. Макет: ↑ ↓, Alt+↑ ↓, 1–9, Enter, Ctrl+D, Delete, Esc.

## Веб-аналог

| Десктоп | Веб | Сверка |
|---|---|---|
| `scheme_core.py` | `backend/app/docs_shared/scheme_core.py` | совпало: копия, `tools/sync_docs.py --check` |
| `flow_scene`, `page_scene`, `fit_height` | `frontend/src/docs/scheme/scene.ts` | совпало: общие примеры `tests/data/scheme_cases.json` |
| `scheme_model.py` | `scheme/model.ts` | совпало: одинаковые случаи в тестах |
| `scheme_editor.py` | `FlowEditor.tsx`, `SiteEditor.tsx` | отличается вид: SVG вместо Tk Canvas, есть касания и щипок |
| `scheme_templates.py` | `GET /api/docs/scheme/templates` | совпало: надписи переводит клиент |

**Меняете раскладку:** правка здесь → `python tests/test_scheme_core.py` → `sync_docs.py` в вебе → та же правка в `scene.ts` → тесты обоих.

## Тесты
`tests/test_scheme_core.py`, `tests/test_scheme_model.py`, `tests/test_docs_scheme.py`; веб — `backend/tests/test_docs_files.py`,
`scheme/scene.test.ts`, `scheme/model.test.ts`, `e2e/s2-docs-schemes.spec.ts`.
