# media-idle — Простой: слайдшоу, радио под скин, свои фотографии; бортовой гид

**Идентификатор узла:** `media-idle`  
**Путь в коде:** `stamina/idle/` + `stamina/guide_idle.py`  
**Сверено с кодом:** 24.12.2026 (прежняя страница описывала классы, которых в коде нет)

## Что это

Если пилот не трогает клавиатуру `idle_minutes` минут, поверх окна открывается слайдшоу в стиле скина и включается радио той же тематики. То же по кнопке «СЛАЙДЫ» и PgUp. Отдельно `guide_idle.py` — бортовой гид: заранее записанные шутки, факты и озвученная справка окон; со слайдшоу он не связан.

## Файлы десктопа

| Путь | Роль | Главное |
|------|------|---------|
| `stamina/idle/__init__.py` | Константы и чистая логика | `IDLE_MINUTES` (0/1/3/5), `SLIDE_MS` 12 с, `XFADE_MS`, `is_idle`, `settings_of`, `order_stations`, `start_index` |
| `stamina/idle/overlay.py` | Таймер и показ | `IdleController` (touch / `_tick` / open), `Slideshow` (`_load`, `_got`, `_frames`, `_next`, `_caption`, `_key`, радио, плашка волны) |
| `stamina/idle/images.py` | Фото скина | `skin_fallback` (офлайн), `load_images` (Wikimedia, кэш `idle_cache/<скин>`), `merge_pool`, `ShuffleBag` |
| `stamina/idle/mine.py` | Свои фотографии: файлы и список | `prepare`, `load/save`, `add/update/move/remove`, `slides`, `mode_of`, `Deck`, `fit_whole` |
| `stamina/idle/mine_view.py` | Настройки → СЛАЙДЫ | `MineView`: добавление потоком, карточки 4×2 со страницами |
| `stamina/screens.py` | Вкладка «СЛАЙДЫ» (Alt+5) | «Какие фотографии показывать», «Мои фотографии», «Простой», «Радио под скин» |
| `stamina/guide_idle.py` | Бортовой гид | `GuideController`, `ClipPlayer`, `GuideState`, `pick`, `interval_ms` |

## Поведение

- **Показ:** только у скинов с `slideshow`, при активном окне, не в безопасном режиме. Слайд 12 с, плавная смена, медленный «проплыв», GIF до 60 кадров.
- **Клавиши:** ← → волна, ↑ ↓ громкость, M — звук, щелчок — следующая волна; другая клавиша — выход и в набор не попадает.
- **Свои фото, добавление:** системный выбор нескольких файлов → поток делает копию (длинная сторона ≤ 2560, JPEG, повёрнута, без EXIF) и миниатюру 240×135 → запись в конец списка. Повтор узнаётся по sha1 исходника, предел 200; нечитаемые файлы названы в итоге. Исходный файл не меняется.
- **Свои фото, правка:** подпись, ◀ ▶ порядок, показ / скрыто, ✕ с подтверждением.
- **`idle_photos`:** `skin` | `mix` (по умолчанию: своё и снимок скина через один) | `mine` (только свои, по порядку списка). Нет включённых своих — показ как `skin`.
- **Кадр:** заполняет экран; если обрезка съела бы больше 30 % (портрет), своё фото показывается целиком на размытом фоне.

## Данные

- Настройки: `idle_minutes`, `idle_radio`, `idle_after`, `idle_provider`, `idle_photos`.
- Свои фото: `<папка пилота>/slides/<id>.jpg`, `<id>_s.jpg`, `slides.json` (`id`, `name`, `on`; порядок строк = порядок показа).
- Тексты: `stamina/i18n/*.json`, 7 языков; справка F1 — `page_help.py`, ключ `settings.slides`.

## Тесты

`test_idle_mine.py`, `test_idle_overlay.py`, `test_idle_skins.py`, `test_idle_photos_space_only.py`, `test_slideshow_keys.py`, `test_guide_idle.py`.

## Веб-аналог и сверка

| Десктоп | Веб | Итог |
|---------|-----|------|
| `idle/overlay.py` | `frontend/src/idle/IdleSlideshow.tsx`, `idleLogic.ts` | совпадает |
| `idle/images.py` | `backend/app/api_slideshow.py` | в вебе дополнительно Unsplash по ключу |
| `idle/mine.py` | `backend/app/api_slides.py`, `frontend/src/idle/slidesApi.ts` | копию готовит браузер, хранение в БД; предел 100 (место на сервере) |
| `idle/mine_view.py` | `frontend/src/idle/MySlides.tsx` | совпадает |
| вкладка «СЛАЙДЫ» в `screens.py` | `idle/IdleSettings.tsx` в `settings/SettingsHub.tsx` | в вебе ещё «Источник картинок» |

Списки десктопа и веба пока раздельные: между собой фотографии не синхронизируются.
