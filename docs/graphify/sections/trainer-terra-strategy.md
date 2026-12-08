# trainer-terra-strategy — Стратегический слой
> Карта по commit 2fe2496 (My_Stamina 3.9.26)
## Что это
Архитектура уровней, размеров карты, свойств юнитов и worm logic. Определяет, какие уровни доступны, как растёт карта и какие возможности у каждого юнита.

## Файлы десктопа
| Путь | Роль | Ключевые классы/функции | Строк |
|------|------|-------------------------|-------|
| stamina/terraformer_strategy.py | Уровни, MAP_SIZE, HOLD_CAP, STRUCTURES | `LEVELS`, `MAP_SIZE`, `unit_work()`, `unit_scale()`, `STRUCTURES` | 156 |
| stamina/terraformer_trainer.py | PROGRESSION_TIERS, standing(), evaluate_missions() | `PROGRESSION_TIERS`, `refresh_standing()` | 67 |

## Точки входа
- Загружается при создании `TrainerModel` — задаёт стартовый уровень A1 и размеры карты 64×40
- `set_active_unit()` выбирает юнит и инициализирует его `work` и `speed` из конфига уровня
- `tick_worm()` и `tick_units()` вызываются в игровом цикле `trainer.py`
- `set_developer_mode()` переключает `_DEV` флаг (только через `STAR_TYPING_DEV=1`)

## Поведение
- 8 CEFR уровней: A1 → A2 → B1.1 → B1.2 → B2.1 → B2.2 → C1 → C2
- `MAP_SIZE`: A1=64×40, C2=100×60 — растёт с уровнем
- `unit_work`: A1/A2 — 1 слой за действие, B1.1–B2.1 — 2 слоя, B2.2/C1 — 3 слоя, C2 — 4 слоя
- `unit_scale`: 1.00 (A1) → 1.60 (C2) — влияет на размер спрайта
- `HOLD_CAP`: 5 единиц грунта наterraformer
- Worm: Every 3 ticks移动, трал LEFT/RIGHT, 28% chance spice, damage 34 on sand
- Структуры: 8 зданий с ценой, доходом и требуемым уровнем (greenhouse 1→2, energy_panel 1→2 и т.д.)

## Тексты и i18n
- Встроенные строки: названия уровней (Высадка, Лагерь, Посёлок, Станция, Город, Агломерация, Колония, Цивилизация)
- Ключи i18n: `УРОВЕНЬ__{0}` (название уровня), `СЛОТЫ_ХРАНЕНИЯ` (HOLD_CAP)
- Жестко зашитые: формулы прогрессии `PROGRESSION_TIERS`, порог unlock 80%

## Данные и ресурсы
- `LEVELS` tuple хранится в памяти, не изменяется во время игры
- `MAP_SIZE` вычисляется из `LEVELS[index]`
- `STRUCTURES` — список из 8 зданий, сохраняется в чертеже (blueprint v4+)
- `HOLD_CAP` переносится в blueprint при сохранении чертёжа
- Создаются в `%APPDATA%\Stamina` при первом запуске: `terraformer_strategy.json` (только конфиг, без карты)

## Связи
- graphify explain `trainer-terra-strategy` → `stamina/terraformer_strategy.py`
- graphify explain `trainer-terra-trainer` → `stamina/terraformer_trainer.py` (использует `PROGRESSION_TIERS`)
- graphify explain `trainer-terra-iso` → `stamina/lounge/iso.py` (MAP_SIZE влияет на viewport)

## Тесты
- `tests/test_terraformer_strategy.py` — 39 проверок: уровни, MAP_SIZE, unit_work, unit_scale, HOLD_CAP, worm logic, structures
- `tests/test_terraformer_models.py` — 53 проверки (частично пересекается с моделями)

## Веб-аналог
- Путь в Wed_Star_Typing_Version: ищется через `grep` по ключам `terraformer_strategy`, `PROGRESSION_TIERS`
- Статус: есть (базовые константы перенесены), веб использует свою систему уровней
- чего не хватает: разделение на под-уровни (B1.1, B1.2), worm logic в вебе не реализован

## На что обратить внимание при порте
- `PROGRESSION_TIERS` связывает уровни с платформами/роботами — при добавлении новых уровней нужно обновить и эту таблицу
- `unit_scale` влияет на размеры всех виджетов — при изменении количества уровней нужна пересscale-формала
- `HOLD_CAP` в 5 слотов — при проектировании инвентаря важно не ломать это число
- Worm behavior (every 3 ticks, spice chance) уникален для терраформера, в вебе отсутствует