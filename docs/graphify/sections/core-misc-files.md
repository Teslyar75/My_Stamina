# core-misc-files — Прочие файлы stamina/ (корневой уровень)

> Инвентарь файлов сверён по commit `084520a` (3.9.32); описания узлов обновляются выборочно.

## Что это
Сводная страница для файлов модуля `stamina/` на корневом уровне, которые не вошли в другие разделы карты (core-main, core-themes, core-screens). Содержит описание ролей и ключевых компонентов непокрытых файлов.

## Файлы десктопа
| Путь | Роль | Ключевые классы/функции | Строк |
|----|------|-------------------------|-------|
| `stamina/access.py` | Решение о доступе к отсекам и сроках | `state`, `zone_allowed`, `grant_subscription`, `grant_donation`, `grant_owner`, `revoke` | ~250 |
| `stamina/adapt.py` | Модуль адаптации UI | `layout_of`, `is_alt_like`, `make_content` | ~300 |
| `stamina/alt2_ui.py` | Альтернативный UI-режим "опытный" | `layout_of`, `is_alt_like`, `make_content`, `SlimBar`, `HScrollStrip` | ~300 |
| `stamina/avatars.py` | Avatars в интерфейсе | `Avatar`, `AvatarFrame` | ~150 |
| `stamina/backups.py` | Резервные копии | `backup_cargo`, `BackupThread` | ~100 |
| `stamina/bilinguis_catalog.py` | Каталог билингвенных карточек | `BilingualCatalog`, `load_catalog` | ~200 |
| `stamina/book_check.py` | Проверка книг/учебников | `check_book`, `validate_lessons` | ~150 |
| `stamina/chat_md.py` | Markdown-чат | `ChatMarkdown`, `parse_chat` | ~100 |
| `stamina/clip_html.py` | HTML-класс для буфера | `ClipHtml` | ~50 |
| `stamina/clipboard.py` | Работа с буфером обмена | `clipboard_get`, `clipboard_set` | ~80 |
| `stamina/comm.py` | Местная лента «Эфира» (`comm.json`), узел `ship-comm-screen` | `messages`, `send`, `unread`, `mark_read` | ~155 |
| `stamina/comm_hook.py` | Врезка отсека «Эфир» | `load_class`, `create` | ~50 |
| `stamina/compose.py` | Составление сообщений/commands | `compose_message`, `compose_command` | ~100 |
| `stamina/deps.py` | Проверка зависимостей | `check_deps`, `ensure_deps` | ~80 |
| `stamina/doc_translate.py` | Перевод документов | `translate_doc`, `detect_language` | ~120 |
| `stamina/english_hook.py` | Хук для английского раздела | `install_english_hook` | ~50 |
| `stamina/guests.py` | Работа с гостями/пользователями | `GuestManager`, `is_guest` | ~100 |
| `stamina/guide_settings.py` | Настройки пошаговых подсказок | `GuideSettings`, `load_guide_settings` | ~50 |
| `stamina/hotkeys.py` | Управление горячими клавишами | `register_hotkey`, `unregister_hotkey` | ~100 |
| `stamina/image_viewer.py` | Просмотр изображений | `ImageViewer`, `open_image` | ~150 |
| `stamina/keynav.py` | Навигация по клавишам | `KeyNav`, `navigate_keys` | ~200 |
| `stamina/lab_data.py` | Данные лаборатории | `LabData`, `load_lab_data` | ~50 |
| `stamina/lab_demo.py` | Демонстрация лаборатории | `LabDemo`, `run_demo` | ~50 |
| `stamina/lab_hook.py` | Хук для лаборатории | `install_lab_hook` | ~50 |
| `stamina/laboratory.py` | Лаборатория (эксперименты) | `Laboratory`, `run_experiment` | ~200 |
| `stamina/langdetect.py` | Определение языка | `detect_language`, `get_text_lang` | ~100 |
| `stamina/languages_hook.py` | Хук для языкового раздела | `install_languages_hook` | ~50 |
| `stamina/launch_check.py` | Проверка перед запуском | `launch_check`, `validate_launch` | ~50 |
| `stamina/lounge_hook.py` | Хук для лобби | `install_lounge_hook` | ~50 |
| `stamina/mailer.py` | Рассылка писем | `send_email`, `compose_mail` | ~100 |
| `stamina/marks.py` | Метки/баллы | `MarkManager`, `calculate_score` | ~80 |
| `stamina/mt_panel.py` | Панель машинного перевода | `MTPanel`, `translate_text` | ~150 |
| `stamina/nav.py` | Навигация | `Nav`, `go_to` | ~100 |
| `stamina/ontop.py` | "Поверх всех окон" | `set_ontop`, `clear_ontop` | ~50 |
| `stamina/orion_hook.py` | Хук для Ориона | `install_orion_hook` | ~50 |
| `stamina/owner_key.py` | Работа с ключами владельца | `get_owner_key`, `validate_key` | ~50 |
| `stamina/pdf_dialog.py` | Диалог PDF | `PdfDialog`, `open_pdf` | ~50 |
| `stamina/pilot_migrate.py` | Миграция пилота | `migrate_pilot`, `update_profile` | ~100 |
| `stamina/pilot_pin.py` | Пин пилота | `pin_pilot`, `unpin_pilot` | ~50 |
| `stamina/pilot_screens.py` | Экраны пилота | `PilotEntryScreen`, `PilotLoginScreen` | ~400 |
| `stamina/pilot_stats.py` | Статистика пилота | `PilotStats`, `get_stats` | ~50 |
| `stamina/radio_hook.py` | Хук для радио | `install_radio_hook` | ~50 |
| `stamina/safe_mode.py` | Безопасный режим | `safe_mode_check`, `enter_safe_mode` | ~50 |
| `stamina/screens.py` | Экранные классы (альтернатива screen.py) | `ScreenBase`, `create_screen` | ~200 |
| `stamina/shot_editor.py` | Редактор "шотов" | `ShotEditor`, `edit_shot` | ~200 |
| `stamina/shots.py` | Кадры/шоты | `Shot`, `ShotManager`, `capture` | ~150 |
| `stamina/sounds.py` | Звуки/Аудио | `play_sound`, `load_sound` | ~100 |
| `stamina/speedread_hook.py` | Хук для скорочтения | `install_speedread_hook` | ~50 |
| `stamina/terraformer_bay.py` | Причал терраформера | `TerraformerBay`, `load_bay` | ~100 |
| `stamina/terraformer_hook.py` | Хук для терраформера | `install_terraformer_hook` | ~50 |
| `stamina/terraformer_render.py` | Рендеринг терраформера | `render_terraformer`, `draw_landscape` | ~100 |
| `stamina/tk_gc.py` | GC для Tk | `TkGC`, `create_gc` | ~50 |
| `stamina/tts_edge.py` | TTS через edge-tts | `speak_edge`, `stop_edge` | ~100 |
| `stamina/typing_style.py` | Стиль набора | `TypingStyle`, `get_style` | ~50 |
| `stamina/updater.py` | Обновление приложения | `check_update`, `download_update` | ~150 |
| `stamina/wheel_router.py` | Маршрутизация колеса | `WheelRouter`, `bind_wheel` | ~100 |
| `stamina/zone_greeting.py` | Лимит приветствий при входе в отсек, счётчик по пилоту | `visits`, `should_greet`, `note_visit`, `reset` | ~80 |

## Точки входа
- Загружаются динамически через механизм хуков (`*_hook.py`) при инициализации соответствующих отсеков

## Поведение
- **Хуки**: большинство файлов являются хуками, устанавливающими функционал в определённый момент жизненного цикла приложения
- **Адаптация**: `adapt.py` и `alt2_ui.py` отвечают за переключение между классическим и альтернативным UI-режимами

## Тексты и i18n
- Некоторые файлы используют `_t()` для переводов, ключи хранятся в `stamina/i18n/*.json`

## Данные и ресурсы
- Настройки хранятся в `store.settings` и `%APPDATA%\Stamina\settings.json`
- Кэш и промежуточные данные могут храниться в `stamina/cache/`

## Связи
- Хуки вызываются из `cockpit.py` через lazy-loading механизм
- `nav.py` используется в навигационных компонентах
- `pilot_screens.py`, `pilot_entry.py`, `pilot_account.py` — связанные с экранами входа/учётной записи

## Тесты
- `tests/test_alt_ui.py` — тесты альтернативного UI
- `tests/test_monitors.py` — тесты навигации и геометрии
- `tests/test_lounge_store.py` — тесты хранилища

## Веб-аналог
- Веб-версия использует аналогичную архитектуру с хуками и адаптацией UI
- Некоторые файлы (например, `mailer.py`, `online_checker.py`) могут отсутствовать на вебе

## На что обратить внимание при порте
- Хуки должны быть перенесены в правильные места инициализации
- Адаптивный UI требует переписывания на CSS-медиа-запросы
- Работа с буфером обмена и файловой системой отличается на вебе