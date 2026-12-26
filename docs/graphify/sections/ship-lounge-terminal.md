# ship-lounge-terminal — Linux и PowerShell
> Сверено по desktop commit `084520a` (3.9.32); карта обновлена 2026-12-16.

## Роль

Два учебных терминала: Linux и PowerShell. Задания, команды и их симулированный вывод рассчитаны на тренировку внутри приложения; они не запускают команды операционной системы.

## Файлы desktop

| Путь | Роль |
|---|---|
| `stamina/lounge/linux_trainer.py` | Linux-тренажёр: миссии, ввод и запуск симулятора |
| `stamina/lounge/linux_reference.py` | Справочник команд Linux |
| `stamina/lounge/powershell_trainer.py` | PowerShell-тренажёр: миссии, ввод и запуск симулятора |
| `stamina/lounge/powershell_reference.py` | Справочник команд PowerShell |
| `stamina/lounge/terminal_sim.py` | Данные терминальной среды и обработка команд |
| `stamina/lounge/base.py` | Общие кнопки игры и, при необходимости, Backspace/tools row |

Число карточек-миссий для лобби вычисляется по списку `missions` класса; элемент `sandbox` не считается миссией. Подробные задания и ввод проверять по текущим классам и `help_texts/`.

## Desktop UI

Обе игры входят в общую сетку `LoungeScreen`. Игровая оболочка показывает счёт/рекорд, паузу, перезапуск, возврат, справку и Zen. Терминальное поле остаётся частью игры; учебник/панели команд используют общий scroll-list.

## Web-сверка

`frontend/src/lounge/TerminalTrainer.tsx` обслуживает Linux, Docker и PowerShell одним компонентом. Общая панель включает Pause/Restart/Lobby, Help (кнопка `?`/F1), Zen (`⛶`) и справочник F2. Компонент загружает состояние и справочник через:

- `GET /api/lounge/terminal/{kind}/state`
- `GET /api/lounge/terminal/{kind}/reference`
- `POST /api/lounge/terminal/{kind}/exec`
- `POST /api/lounge/terminal/{kind}/reset`

Маршруты реализованы в `backend/app/api_lounge.py`; симулятор и данные находятся в `backend/app/lounge_sim/`. Состояние/прогресс терминала сохраняется в БД, но определения миссий и справочники на момент сверки читаются из backend-модулей, а не из `content_lessons`/`content_references`.

## Граница безопасности

Это учебная симуляция. Не подключать поле ввода к shell ОС и не выполнять введённые команды на сервере.
