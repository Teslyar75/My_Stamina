# ship_lounge-vim — VIM-тренажёр
> Сверено по desktop commit `084520a` (3.9.32); карта обновлена 2026-12-16.

## Роль и файлы desktop

| Путь | Роль |
|---|---|
| `stamina/lounge/vim_trainer.py` | Игра, уроки, арена, песочница и сохранение прогресса |
| `stamina/lounge/vim_engine.py` | Проверяемые команды и состояние редактора |
| `stamina/lounge/vim_course_base.py` | Базовая часть курса |
| `stamina/lounge/vim_course.py` | Продолжение курса и модули |
| `stamina/lounge/vim_reference.py` | Справочник команд для F2 |
| `stamina/lounge/vim_ref_panel.py` | Панель тем, клавиш и примеров |
| `stamina/lounge/base.py` | Общие кнопки, Help/Zen и игровое поле |

VIM открывается карточкой после Терраформера. В курсе 55 уроков; арена и свободная практика находятся внутри игры. F2 открывает справочник, F3 управляет изоляцией Escape. Точные уроки, подсказки и ожидаемые действия — в исходных данных desktop, не в этой сводке.

## Web-сверка и данные

| Назначение | Web |
|---|---|
| Компонент игры | `frontend/src/lounge/vim/VimGame.tsx`, `VimTrainer.tsx` |
| Движок | `frontend/src/lounge/vim/engine.ts`, `operations.ts`, `lessons.ts` |
| Справка | `frontend/src/lounge/vim/VimReference.tsx` |
| Уроки / справка | `/api/lounge/trainers/vim/lessons`, `/references` |
| Прогресс | `/api/lounge/trainers/vim/progress` и локальный кэш |

Содержание уроков и справки приходит из общей БД через `ContentSource`; клиент не должен заводить собственную копию. Web-пауза теперь сохраняет состояние урока и блокирует ввод; общие Help/Zen controls доступны в оболочке.
