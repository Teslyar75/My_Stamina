# trainer-terra-trainer — Основной игровой цикл
> Карта по commit 2fe2496 (My_Stamina 3.9.26)
## Что это
Ядро тренажёра: модель состояния, camera, событийная лента, тики (земля, юниты, червь, доход), перерисовка и HUD. Содержит полную логику одной партии: отdig до победы/поражения.

## Файлы десктопа
| Путь | Роль | Ключевые классы/функции | Строк |
|------|------|-------------------------|-------|
| stamina/lounge/trainer.py | TrainerGame — главный виджет | `TrainerGame`, `on_key()`, `_on_lmb_down()`, `redraw()`, `tick()` | 312 |
| stamina/terraformer_trainer.py | TrainerModel — состояние игры | `dig_at()`, `try_place_block()`, `tick_units()`, `tick_worm()`, `tick_income()` | 224 |

## Точки входа
- Создаётся при входе в секцию «Терраформер» из лобби
- `on_key()` перехватывает все горячие клавиши: движение, digging, placing, iso toggle, Vim mode, gallery
- `tick()` вызывается в главном цикле Tkinter (`after(1)`) — обновляет модель и перерисовывает
- `reset()` возвращает игру в начальное состояние (уровень A1, пустая карта)

## Поведение
- **Game Loop**: `tick()` → `model.tick()` → `camera.update()` → `redraw()` → `after(1)`
- **Dig**: ЛКМ по клетке — `dig_at(x, y)` снимает 1 слой грунта (с учётом `unit_work` юнита)
- **Place block**: ЛКМ на пустой клетке — `try_place_block()` кладёт фундамент (доступно с уровня B1.1)
- **Units**: `tick_units()` движет юнитами, проверяет достижение целей миссий
- **Worm**: `tick_worm()` — двигатель червяка: каждые 3Ticks移动, поиск земли, атака
- **Income**: `tick_income()` — платформа генерирует кредиты каждый тик, зависит от уровня
- **Missions**: `evaluate_missions()` — проверка условий выполнения заданий уровня
- **Standing**: `refresh_standing()` — отслеживает прогресс по уровням (80% threshold для unlock)
- **Iso toggle**: `I` key → `_toggle_iso_view()` — переключение между плоским и изометрическим видом
- **Zoom**: колесо с Ctrl → `zoom_at()`, без Ctrl → панорама по краям экрана
- **Gallery**: выбор варианта платформы перед началом игры

## Тексты и i18n
- Встроенные строки: кнопки действий (ДОКАПАТЬ, ПОКЛАДЫВАТЬ, ЗАДАНИЯ, СТРОЙКА), HUD
- Ключи i18n: `ДОБАВЛЕНО · {0}` (доступно золота), `УРОВЕНЬ · {0}` (текущий уровень)
- Жестко зашитые: `'after(1)'` — интервал тика, `Ctrl+Wheel` — зум, `I` — изо

## Данные и ресурсы
- `TrainerModel` хранит: `dug`, `finds`, `blocks`, `platform_blocks`, `site_cells`, `buildings`, `units`, `worm`
- Сохранение: `save_blueprint()` / `load_blueprint()` или `archive_blueprint()` — версия 6→7 с elevation
- `dug` grid сохраняет глубину копки per-cell (отрицательные значения — сколько слоёв снято)
- `worm` state: `position, trail, spice_chance, damage` — сохраняется в blueprint
- Создаётся в `%APPDATA%\Stamina` при сохранении: `terraformer_blueprint.json` (версия 7 с elevation grid)

## Связи
- graphify explain `trainer-terra-trainer` → `stamina/lounge/trainer.py` (главный файл)
- graphify explain `trainer-terra-strategy` → `stamina/terraformer_trainer.py` (использует модель)
- graphify explain `trainer-terra-iso` → `stamina/lounge/iso.py` (redraw переключает режим)

## Тесты
- `tests/test_terraformer_trainer.py` — integration tests: dig, place, missions, income, worm, iso toggle
- `tests/test_terraformer_iso.py` — 32 проверки geometry и surface picking (фундамент для trainer tests)
- `tests/test_terraformer_s3_holds.py` — проверки чертёжа и отсеков

## Веб-аналог
- Путь в Wed_Star_Typing_Version: ищется через `grep` по ключам `trainer-terra-trainer`, `TrainerGame`
- Статус: частично — core loop перенесен, но camera math (edge-scrolling, zoom_at) адаптирован под Canvas/React
- чего не хватает: inertia-based camera movement, painter's order redraw, tk-specific `after(1)` loop

## На что обратить внимание при порте
- `after(1)` — цикл Tkinter, в вебе аналог `requestAnimationFrame` с delta-time
- `tick_units()` и `tick_worm()` — детерминированные обновления, в вебе нужно сохранять тот же порядок
- `dig_at()` с `unit_work` — снимает разное кол-во слоёв в зависимости от уровня юнита
- Iso toggle (`I`) сохраняет `_iso_view` флаг и перестраивает redraw pipeline полностью
- HUD напоминания «НУЖНО: …» / «МОЖНО: …» — рендер зависит от состояния модели