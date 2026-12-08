# Orion Link (`stamina/orion_link.py`)

## Назначение
Утилита для генерации ссылок-приглашений (deep links) для быстрого подключения к агентам Ориона. Используется в UI для кнопок «Пригласить», «Поделиться сессией», QR-кодов и внешних интеграций.

## Публичный API

### `generate_agent_link(agent_name: str, pilot_id: str, access: AccessLevel = AccessLevel.CREW) -> str`
Создаёт URL-ссылку для запуска чата с конкретным агентом.

**Параметры:**
- `agent_name` — имя агента из реестра `OrionCore`.
- `pilot_id` — идентификатор пилота (из настроек профиля).
- `access` — требуемый уровень доступа (по умолчанию `CREW`).

**Формат ссылки:**
```
stamina://orion/agent/<agent_name>?pilot=<pilot_id>&access=<access_value>
```

**Пример:**
```
stamina://orion/agent/engineer?pilot=cmdr_ivanov&access=commander
```

### `generate_session_link(session_id: str, pilot_id: str) -> str`
Создаёт ссылку для продолжения существующей сессии.

**Формат:**
```
stamina://orion/session/<session_id>?pilot=<pilot_id>
```

### `parse_link(url: str) -> dict | None`
Разбирает `stamina://orion/...` ссылку и возвращает словарь параметров.

**Возвращает:**
```python
{
    "type": "agent" | "session",
    "agent_name": "engineer",        # для type="agent"
    "session_id": "sess_abc123",     # для type="session"
    "pilot_id": "cmdr_ivanov",
    "access": AccessLevel.COMMANDER
}
```
Возвращает `None` при невалидном формате.

### `create_qr_code(url: str, size: int = 256) -> ImageTk.PhotoImage`
Генерирует QR-код для ссылки (использует `qrcode` + `PIL`). Возвращает объект, готовый для вставки в `tk.Label`.

## Схемы URL

| Схема | Назначение | Пример |
|-------|------------|--------|
| `stamina://orion/agent/<name>` | Запуск чата с агентом | `stamina://orion/agent/navigator?pilot=...` |
| `stamina://orion/session/<id>` | Продолжение сессии | `stamina://orion/session/sess_abc?pilot=...` |

Параметры запроса:
- `pilot` (обязательный) — ID пилота.
- `access` (опциональный) — `commander`, `observer`, `crew`.

## Интеграция с UI

### `orion_screen.py` (вкладка «Агенты»)
- Кнопка «Пригласить» рядом с каждым агентом → `generate_agent_link` → копия в буфер обмена / QR-код в тултипе.
- Контекстное меню → «Скопировать ссылку», «Показать QR».

### `ship_chat.py`
- Кнопка «Поделиться сессией» в чате → `generate_session_link` → диалог с QR и копированием.

### `agent_connect.py` (модальное окно подключения)
- Поле ввода ссылки / сканирование QR → `parse_link` → валидация → `OrionCore.start_session` / `continue_session`.

### `comm_screen.py`
- Входящие ссылки из внешних источников (Email, мессенджеры) → `parse_link` → авто-переход в Орион.

## Безопасность
- Ссылки **не содержат** секретов/токенов — только публичные идентификаторы.
- Проверка прав доступа выполняется серверной стороной (`OrionCore.can_access`) при реальном подключении.
- `pilot_id` используется для аудита и привязки сессии к профилю.

## Тестирование
Файл: `tests/test_orion_link.py`

Покрываемые сценарии:
- Генерация ссылок обоих типов.
- Парсинг валидных ссылок.
- Отклонение невалидных схем (`http://`, `stamina://other/...`).
- Генерация QR-кода (проверка размера, типа возвращаемого объекта).
- Round-trip: `generate → parse → generate` даёт эквивалентный URL.

## Зависимости
- `qrcode[pil]` — генерация QR (в `requirements.txt`).
- `PIL.ImageTk` — обёртка для Tkinter.
- `urllib.parse` — разбор/сборка URL (stdlib).