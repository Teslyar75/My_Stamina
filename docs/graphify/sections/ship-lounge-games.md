# ship-lounge-games — Аркадные игры
> Сверено по desktop commit `084520a` (3.9.32); карта обновлена 2026-12-16.

## Роль

Три короткие игры в комнате отдыха: Tetris, Snake и Breakout. В лобби они стоят первыми, перед Терраформером и четырьмя тренажёрами. Каждая игра наследует общую оболочку `GameShell`; личный рекорд хранится через `stamina/lounge/store.py`.

## Файлы desktop

| Путь | Роль |
|---|---|
| `stamina/lounge/tetris.py` | Поле 10×20, фигуры, падение, поворот, очистка линий и очки |
| `stamina/lounge/snake.py` | Сетка 20×20, движение, рост, еда и столкновения |
| `stamina/lounge/breakout.py` | Отражатель, мяч, блоки и счёт |
| `stamina/lounge/screen.py` | Карточки лобби, превью и запуск по `game_id` |
| `stamina/lounge/base.py` | Общие счёт, рекорд, пауза, перезапуск, выход и игровое поле |
| `stamina/lounge/store.py` | `best()` / `set_best()` для рекордов пилота |

`screen.py` регистрирует аркадные игры с id `tetris`, `snake`, `breakout`; карточки идут именно в этом порядке. Их превью рисуются на Canvas и не запускают игровой цикл.

## Web-сверка

| Desktop | Web |
|---|---|
| `tetris.py` | `frontend/src/lounge/TetrisGame.tsx` |
| `snake.py` | `frontend/src/lounge/SnakeGame.tsx` |
| `breakout.py` | `frontend/src/lounge/BreakoutGame.tsx` |
| `base.py` | `frontend/src/lounge/GameShell.tsx` |
| `store.py` | `frontend/src/lounge/LoungePanel.tsx` → `/api/lounge/scores` |

Все три игры есть в вебе. Лобби теперь повторяет desktop-порядок и содержит восемь карточек; общая web-оболочка также показывает `?` и `⛶`. Рекорды читаются из API, localStorage используется как резервный источник в браузере.

## Данные

Правила игры остаются в игровом движке, рекорды — в Lounge store на desktop и в API/БД веба. Не копировать в веб отдельные наборы игрового контента; сверять конкретную механику непосредственно с указанными файлами.
