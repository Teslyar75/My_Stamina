# ship_lounge-vim — VIM тренажёр
> Карта по commit 2fe2496 (My_Stamina 3.9.26)
## Что это
Вим-тренажёру с 12 прогрессивными уроками, отображающим motions, edits, modes и visual-mode через интерактивную сеть. Обучает клавишам h/j/k/l, d/c/y, gg/G, w/b, undo/redo и другим VIM-командам с проверкой через движок vim_engine. Есть панель F2 «УЧЕБНИК» с тремя колонками (темы/клавиши/карточка).

## Файлы десктопа
| Путь | Роль | Ключевые классы/функции | Строк |
|---|---|---|---|
| `stamina/lounge/__init__.py` | lazy-экспорт LoungeScreen | `__getattr__`, `__all__` | 14 |
| `stamina/lounge/vim_reference.py` | Данные учебника: темы, команды, theory, sim/partial/real флаги | `PANEL_TITLE`, `SIM_HINT`, `PARTIAL_HINT`, `TOPICS` (95 клавиш, 14 тем) | 900 |
| `stamina/lounge/vim_ref_panel.py` | Панель F2: три колонки (темы → клавиши → карточка) | `VimReferencePanel`, `_build()`, `_fill_topics()`, `_fill_keys()` | 120 |
| `stamina/lounge/vim_engine.py` | Pure-Python VIM движок: motions, operators, undo/redo, state | `VimState`, `_save_state()`, `_clamp_cursor()`, motion functions | 150 |
| `stamina/lounge/vim_trainer.py` | Игра с 12 уроками, F2 переключает панель, Esc выходит | `TrainerGame`, `LESSONS` (12 уроков), `_on_key`, `tick_ms` | 700 |

## Точки входа
Открывается через F2 в лобби (`LoungeScreen`) или кнопкой «УЧЕБНИК» внутри VIM-игры. Создаётся `VimReferencePanel` → `_fill_topics()` → раскрывает списки тем, при клике на клавишу открывает карточку с примером. Esc закрывает панель, возвращает в игру.

## Поведение
- 12 уроков MotionBasic, ChangeMode, DeleteLine, YankLine, PasteBefore, Redo, EndOfLine, BeginningOfLine, NextWordStart, PrevWordStart, BeginningOfFile, EndOfFile
- Каждый урок имеет `id`, `title`, `keys`, `desc`, `target`, `grid`, `goal_pos`, `hint`, `tasks`
- F2 переключает `VimReferencePanel` (3 колонки: темы слева, клавиши по центру, карточка справа)
- Esc всегда возвращает в NORMAL mode, закрывает панель если открыта
- `sim=True` клавиши проверяются движком через `probe` (mode/cursor/grid/undo/redo)
- `"partial"` клавиши (4 шт: P, c, >>, <<) упрощены движком, без регистров
- `sim=False` клавиши работают только в настоящем VIM

## Тексты и i18n
- Ключи в `stamina/i18n/*.json` (7 локалей): `УЧЕБНИК VIM · КЛАВИШИ`, `✓ работает в тренажёре`, `· в тренажере упрощено`, `· только в настоящем VIM`, `темы и клавиши прокручиваются колесом`, `✕ ЗАКРЫТЬ F2`
- Внутренние строки: `PANEL_TITLE = _t("УЧЕБНИК VIM · КЛАВИШИ")`, `SIM_HINT`, `PARTIAL_HINT`, `REAL_HINT`
- Уроковые тексты через `t()` обёртку

## Данные и ресурсы
- `TOPICS` массив в `vim_reference.py` с 14 темами (modes, motions, edits, undo, redo, visual, search, split, join, put, change, delete, yank, paste)
- Каждая тема имеет `blurb`, `theory` (3 тезиса), `commands` массив с `cmd`, `desc`, `example`, `sim`, `seq`, `needs`, `probe`, `lesson`
- `vim_engine.py` не зависит от Tk, чистый Python
- Тестовые данные в `tests/test_vim_reference.py`

## Веб-аналог
В `D:\tmp\stw-graphify` ищите аналогичные файлы в `stamina/english/` и `stamina/languages/`. VIM учебник переносится на веб через `vim_ref_panel` — веб-версия показывает ту же структуру тем и клавиш, но F2 вызывает веб-версию панели вместо Tk.

## На что обратить внимание при порте
- Число `sim` флагов: `True` (38), `"partial"` (4), `False` (53) — честность пометок движком
- Клавиша `c` (change line) имеет `needs: ["i"]` — требует предыстории `i` перед проверкой
- `gg` и `G` — переходы в начало/конец файла, `probe: "cursor"` — проверяют позицию курсора
- `Ctrl+r` — redo, `probe: "redo"`
- При пере포рте на веб сохранять честность `sim` пометок, не склеивать `partial` и `real`

---
*Автоматически сгенерировано на основе кода stamina/lounge/ (25 файлов, ~13 тыс. строк)*