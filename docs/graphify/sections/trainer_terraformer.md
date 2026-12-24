# Терраформер — Стратегия на планете

> Карта по commit 2fe2496 (My_Stamina 3.9.26)

## Что это
Терраформер — стратегический тренажёр в лобби, где пилот управляет отрядом роботов для колонизации планеты. Включает изометрический вид, миссии с квестами, сбор ресурсов, строительство и битву с песчаным червём. Все данные сохраняются в `%APPDATA%\Stamina\terraformer.json`.

## Файлы десктопа
| Путь | Роль | Ключевые классы/функции | Строк |
|----|------|-------------------------|-------|
| `stamina/lounge/trainer.py` | Основной игровой цикл | `TrainerGame`, `TrainerEngine`, `TrainerModel`, `zoom_in/out`, `_draw_iso`, `_draw_units_iso`, `_draw_worm_iso` | ~800 |
| `stamina/terraformer_trainer.py` | Логика миссий, модели | `LEVELS`, `STRUCTURES`, `Mission`, `Unit`, `Sandworm`, `build_terraformer()`, `form_current_stage()` | ~400 |
| `stamina/terraformer_strategy.py` | Стратегический слой | `MissionBook`, `Mission`, `Alert`, `Unit`, `Sandworm`, `find_for_cell()`, `community_snapshot()` | ~150 |
| `stamina/lounge/iso.py` | Изометрическая проекция | `tile_metrics`, `world_to_screen`, `screen_to_world`, `pick_tile`, `zoom_at`, `visible_cell_bounds`, `draw_order_key()` | ~300 |
| `stamina/terraformer_models.py` | Модели роботов | `UNIT_WORK`, `unit_work()`, `unit_scale()`, `UNIT_TYPES`, `UNIT_SIZES` | ~200 |
| `stamina/lounge/store.py` | Сохранение прогресса | `terraformer` ключ в `lounge.json` | ~100 |

## Точки входа
- `stamina/screen.py:LoungeScreen` — карточка «Терраформер» в сетке 3×2
- Клик → `LoungeScreen._start_trainer()` → `TrainerGame`
- Хоткий: `Ctrl+1…N` для зоны, `Ctrl+Shift+T` (если настроен)

## Поведение
- **Запуск**: 3×2 сетка лобби, клик по карточке → игра
- **Камера**: мышь у краем экрана → панорама, колесо → зум, `Home` → центр
- **Режимы**: обычный (плоский) → изо-вид (`I`), фокус (`O/Ctrl+O`)
- **Миссии**: 24 задания (3 на уровень A1-C2), цепочка квестов
- **Отряд**: выбор юнита рамкой, двойной клик → приказ идти, ПКМ → приказ к точке
- **Туман**: неизведанные клетки закрыты, разведка → `visited`
- **Стройка**: требует уровень юнита, высота платформы, ресурсы
- **Червь**: появляется через 5 миссий, атакует случайные клетки

## Тексты и i18n
- Файлы: `stamina/i18n/*.json` (7 языков)
- Ключи: `ТЕРРАФОРМЕР`, `МИССИЯ {0}/{1}`, `XP: {0}`, `ПЕСОЧНИЦА`, `↑/↓ — история · Tab — дописать · F1 — помощь · F2 — учебник · Esc — пауза`
- Тексты миссий/справки — на русском без `_t()`

## Данные и ресурсы
- Прогресс: `%APPDATA%\Stamina\lounge.json` → ключ `terraformer`
- Состояние: `terraformer_state.json` (позиции юнитов, червя, построек)
- Модели: встроенные в `terraformer_models.py` (JSON-строки)
- Словари: `stamina/lexicon/` для поиска слов

## Связи
| Откуда | Куда | Тип связи |
|--------|------|-----------|
| `lounge_screen` | `trainer_terraformer` | Карточка «Терраформер» в сетке |
| `trainer_terraformer` | `trainer_terraform_strategy` | Миссии берут данные из стратегии |
| `terraformer_strategy` | `terraformer_models.py` | Модели и уровни для юнитов |
| `iso.py` | `trainer.py` | Изометрическая проекция и рендер |
| `store` | `terraformer.json` | Сохранение прогресса |

## Тесты
- `tests/test_terraformer_strategy.py` — модель, миссии, уровни
- `tests/test_terraformer_trainer.py` — игровой цикл, камера
- `tests/test_terraformer_iso.py` — изометрика, проекции
- `tests/test_terraformer_iso_render.py` — рендер юнитов/зданий
- `tests/test_terraformer_s3_holds.py` — отсеки, перенос

## Веб-аналог
Сверено с My_Stamina 3.9.38. Веб — `frontend/src/terraformer/` репозитория Wed_Star_Typing_Version.

| Десктоп | Веб | Сверка |
|---|---|---|
| `stamina/terraformer_strategy.py` | `strategy.ts` | совпало: уровни, задания, здания, червь, находки по сиду |
| `stamina/terraformer_trainer.py` | `model.ts`, `pyRandom.ts` | совпало: правила и чертёж v7; отличается: блок забирает и глину с металлом, автомат не расширяет карту |
| `stamina/lounge/iso.py` | `scene.ts` | совпало: угол, высоты, выбор клетки с рельефом |
| `stamina/lounge/trainer.py` | `TerraformerStrategy.tsx` | совпало: клавиши, приказы, режимы, окна; отличается: действия — нижней панелью |
| `stamina/terraformer_bay.py`, `terraformer_models.py` | `TerraformerBay.tsx`, `robots.ts` | отличается: вместо полигонов — готовые кадры рендера десктопа (`tools/export_terraformer.py`), чтобы работало на слабом компьютере |
| `terraformer_trainer.json` | `backend/app/api_terraformer.py` | тот же формат; автоматического обмена с десктопом пока нет |

## На что обратить внимание при порте
- Изометрическая математика сложная: `world_to_screen` с учётом высоты
- Порядок отрисовки важен: юниты > здания > фон
- Состояние симуляции нужно сериализовать для песочницы
- Миссии имеют разные типы проверки (строительство, атака, поиск)