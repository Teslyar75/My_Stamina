# trainer-terra-iso — Изометрический вид
> Карта по commit 2fe2496 (My_Stamina 3.9.26)
## Что это
Модуль изометрической проекции: конвертация миро-экранных координат, painter's order рендеринга, поверхностный зум, отрисовка тайлов с высотой и текстур. Полная замена плоского redraw на isometric rendering при нажатии `I`.

## Файлы десктопа
| Путь | Роль | Ключевые классы/функции | Строк |
|------|------|-------------------------|-------|
| stamina/lounge/iso.py | Модуль проекции (без Tk) | `world_to_screen()`, `screen_to_world()`, `tile_polygon()`, `pick_tile()`, `zoom_at()`, `apply_zoom()`, `visible_cell_bounds()`, `pick_surface()`, `terrain_gz()`, `surface_gz()`, `wall_drop_gz()` | 143 |
| stamina/lounge/trainer.py | `_draw_iso()`, `_draw_iso_cell()`, `_ensure_textures()` | `_iso_view`, `_iso_zoom`, `redraw()` (выбор между flat и iso) | 312 |

## Точки входа
- Переключается клавишей `I` в `TrainerGame.on_key()`
- `on_wheel()` с Ctrl → `apply_zoom()` (surface-aware с учётом `dug_grid`)
- `pick_surface()` вызывается при клике для определения целевой клетки в iso-режиме
- `_center_iso_cell()` — перевод центра экрана в координаты клетки для `I` клавиши

## Поведение
- **Проекция**: `world_to_screen(x, y, z)` → screen coords, `screen_to_world(sx, sy)` → world coords (gz=0 fallback)
- **`screen_to_world_at_gz(sx, sy, gz, m)`**: straight inverse projection on given ground level
- **`pick_surface(sx, sy, m, dug_grid, w, h)`**: находит верхнюю видимую поверхность под курсором — ищет в окрестности seed-клетки, сортирует кандидаты front-to-back, возвращает `(gx, gy, top_gz)` где `top_gz = terrain_gz(dug) + 1`
- **`apply_zoom(direction, sx, sy, canvas_w, canvas_h, cam, zoom, dug_grid, w, h)`**: surface-aware zoom — якорь на `pick_surface`, иначе fallback на `gz=0`
- **`draw_order_key(x, y, z, layer)`**: `(x+y, height, тип, x, y)` — сортировка для painter's order
- **Тайлы**: ромбические (2:1), прорисовка: далекие → ближние, за исключением зданий (здание закрывает юнита за ним)
- **Спрайты юнитов**: пекут из `terraformer_models.frame_polys()`, высота `12 × 3.2 × unit_scale`, anchor="s" в центре верхней грани, вокруг — тень/кольцо/HP
- **Червь**: `terrain_gz(dug)` (без +1), след и тело наsurface такой же, какая и у юнитов
- **Стенки**: через `wall_drop_gz()` — тянется до переднего соседа
- **Клетки без щелей**: подложка-ромб + границы по ромбам на каждом зуме
- **Ракетка выделения**: параллелограмм по линиям ромбовой сетки

## Тексты и i18n
- Встроенные строки: подсказки iso-режима (ключ `I`, колесо с Ctrl)
- Ключи i18n: `ИЗО · {0}` (состояние вида), `ЗУМ · {0}` (уровень зума)
- Жестко зашитые: числа `ZOOM_MIN=0.5`, `ZOOM_MAX=3.0`, `ZOOM_STEP=1.25`, `ELEV_PX=12`

## Данные и ресурсы
- `_iso_view` флаг в `TrainerGame` — переключается один раз, сохраняется в blueprint
- `_iso_zoom` отдельный зум-состояние для iso-режима
- Текстуры кэшируются в `_ensure_textures()`: `ImageTk.PhotoImage(master=self.canvas)`, кэш по `(robot_id, height)`
- Elevation grid `elev` сохраняется в blueprint (версия 7, `elev` в сотых слоя + `elev_shift`)
- Создаётся в `%APPDATA%\Stamina` при первом включении iso: `terraformer_iso_settings.json` (zoom, view mode)

## Связи
- graphify explain `trainer-terra-iso` → `stamina/lounge/iso.py` (чистый математик)
- graphify explain `trainer-terra-trainer` → `stamina/lounge/trainer.py` (интеграция: `_draw_iso`, `on_key I`)
- graphify explain `trainer-terra-strategy` → `stamina/terraformer_strategy.py` (MAP_SIZE, unit_scale влияют на iso)

## Тесты
- `tests/test_terraformer_iso.py` — 32 проверки: константы, round-trip, polygon order, picking, zoom, surface
- `tests/test_terraformer_iso_render.py` — 10 проверок: порядок юнита/здания, пик на высоте, клик по юниту
- `tests/test_terraformer_iso_relief.py` — 24 проверки: рельеф и его детерминированность, чертёж и расширение карты, работа по уровню и полный отсек
- `tests/test_terraformer_iso.py` — также проверяет `pick_surface`, `apply_zoom` с `dug_grid`

## Веб-аналог
- Путь в Wed_Star_Typing_Version: ищется через `grep` по ключам `trainer-terra-iso`, `apply_zoom`, `pick_surface`
- Статус: есть (базовая математика перенесена), веб-рендерер использует свою систему координат
- чего не хватает: surface-aware zoom (веб использует gz=0 всегда), painter's order с высоко-LOW culling, kэш текстур по высоте

## На что обратить внимание при порте
- `pick_surface` учитывает `dug_grid` — при переносе в веб нужно передавать глубину копки каждого клетки
- `apply_zoom` с якорём на поверхность — в вебе zoom always unprojects to gz=0, нужна адаптация
- `draw_order_key(x, y, z, layer)` = `(x+y, height, type, x, y)` — в веб нужен аналогичный сортировкой ключ для painter's order
- Спрайты юнитов в iso ставлятся `anchor="s"` в центре верхней грани — в веб CSS-transform иначе
- `terrain_gz(dug)` возвращает float — в вебе целые числа, могут быть rounding errors