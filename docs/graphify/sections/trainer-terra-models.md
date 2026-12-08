# trainer-terra-models — Модели роботов
> Карта по commit 2fe2496 (My_Stamina 3.9.26)
## Что это
Справочник 3D- моделей роботов: каждая из 8 моделей CEFR (A1–C2) имеет уникальную форму, габариты и цветовую палитру. Модели используются в изометрическом рендере для отображения юнитов на картеterraformer, с учетом уровня и высоты здания.

## Файлы десктопа
| Путь | Роль | Ключевые классы/функции | Строк |
|------|------|-------------------------|-------|
| stamina/terraformer_models.py | Dataclass Robot + функции рисования | `Robot`, `frame_polys()`, `palette()` | 87 |
| stamina/lounge/iso.py | `terrain_gz()`, `surface_gz()`, загрузка текстур | `ELEV_PX=12`, `HEIGHT_UNIT_GZ` | 44 |

## Точки входа
- Открывается при включении изометрического вида (`I`) в тренажёре терраформера
- Создаются при инициализации `TrainerModel` через `terraformer_models.frame_polys()`
- Кэшируются в `_warm_unit_sprites()` при первом запуске iso-режима

## Поведение
- Каждый робот имеет `id, line, level, name, caption, palette`
- `frame_polys(robot_id, yaw, pitch, width, height, scale)` возвращает конвеxoидальные примитивы для рисования
- Высота спрайта: `12 × 3.2 × unit_scale` (A1 ≈ 38 px, C2 ≈ 61 px)
- При выделении показывается подпись с уровнем и счётчиком работы
- Фолбэк без Pillow — отрисовка обычного прямоугольного корпуса

## Тексты и i18n
- Встроенные строки: названия роботов на русском (A1–C2), описание габаритов
- Ключи i18n: `РОБОТ__{0}` (название), `ГАБАРИТ__{0}` (размеры)
- Жестко зашитые: числа масштаба `unit_scale`, коэффициент высоты `3.2`

## Данные и ресурсы
- Модели хранятся в `stamina/terraformer_models.py` — два ряда: `cefr` (8 шт) и `freq` (4 шт)
- Цветовая палитра по уровням: A1–A2 — тёмно-синий, B1–B2 — синий, C1–C2 — светло-синий/фиолетовый
- Текстуры пекутся через `ImageTk.PhotoImage(master=self.canvas)`, кэш по `(robot_id, height)`
- Создаются в `%APPDATA%\Stamina` при первом запуске: `terraformer_models_cache.json`

## Связи
- graphify explain `trainer-terra-models` → `stamina/terraformer_models.py`
- graphify explain `trainer-terra-iso` → `stamina/lounge/iso.py`
- graphify explain `trainer-terra-trainer` → `stamina/lounge/trainer.py`

## Тесты
- `tests/test_terraformer_iso.py` — 32 проверки: константы, round-trip, polygon order, picking, zoom, surface
- `tests/test_terraformer_iso_render.py` — 10 проверок: порядок юнита/здания, пик на высоте, клик по юниту
- `tests/test_terraformer_models.py` — 53 проверки: модели, кадры, высота спрайтов

## Веб-аналог
- Путь в Wed_Star_Typing_Version: ищется через `grep` по ключам `terraformer_models`, `unit_sprite`
- Статус: есть (базовая структура перенесена), но веб-рендерер использует Three.js вместо Tk/Pillow
- чего не хватает: полноценный кэш спрайтов, детерминированный порядок отрисовки по высоте

## На что обратить внимание при порте
- Размеры спрайтов зависят от `unit_scale`, который привязан к уровню — при пересчёте нужна пересчетная формула
- Текстуры должны кэшироваться по `(robot_id, height)`, иначе при зуме будет пересоздаваться каждый кадр
- Высота `12 × 3.2 × unit_scale` — float-арифметика, округление до целых при отрисовке