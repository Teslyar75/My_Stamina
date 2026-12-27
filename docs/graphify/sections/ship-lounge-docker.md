# ship-lounge-docker — Docker-тренажёр
> Сверено по desktop commit `084520a` (3.9.32); карта обновлена 2026-12-16.

## Файлы desktop

| Путь | Роль |
|---|---|
| `stamina/lounge/docker_trainer.py` | Тренажёр, миссии, панель и управление песочницей |
| `stamina/lounge/docker_sim.py` | Безопасная симуляция Docker-команд и состояния |
| `stamina/lounge/docker_reference.py` | Темы, команды, примеры и отметка поддержки симулятором |
| `stamina/lounge/docker_ref_panel.py` | Поиск и показ справочных команд |
| `stamina/lounge/base.py` | Общая GameShell, дополнительный ряд кнопок и Backspace |
| `stamina/lounge/help_texts/docker_trainer.json` | Обзор и описания миссий |

В `screen.py` тренажёр зарегистрирован как карточка `docker_trainer`; число миссий вычисляется из его списка заданий без режима `sandbox`. Детали проверок и состава заданий сверять с текущим `docker_trainer.py`, не с прежними числовыми сводками.

## Web-сверка

Веб использует `frontend/src/lounge/TerminalTrainer.tsx` с `kind="docker"`. Панель содержит Help/Zen controls и работает в общем terminal layout. Команды выполняются только симулятором в `backend/app/lounge_sim/`; состояние и прогресс пилота хранятся через `backend/app/api_lounge.py`. Справочник и миссии пока поставляются backend-модулями, а не из таблиц общей content-БД.

Web-экран отличается от desktop-композиции: общий терминальный компонент вместо отдельной Docker-панели. В лобби он должен занимать позицию Docker после VIM, как в desktop-порядке.
