# Ship Chat (`stamina/ship_chat.py`)

## Назначение
Модель данных и утилиты для хранения истории чата Ориона в удобном для UI виде. Работает поверх `OrionCore.AgentSession`, предоставляет дополнительные методы форматирования, поиска, экспорта и синхронизации с диском.

## Ключевые классы

### `ChatMessage`
Одна запись в истории диалога (датакласс):
```python
@dataclass
class ChatMessage:
    role: Literal["user", "assistant", "system", "tool"]
    content: str
    timestamp: float          # epoch seconds
    turn: int                 # номер хода в сессии
    metadata: dict = field(default_factory=dict)
    # metadata может содержать:
    #   - "tool_calls": list[dict] для role="assistant"
    #   - "tool_result": dict для role="tool"
    #   - "error": str для ошибочных сообщений
```

### `ChatHistory`
Контейнер сообщений одной сессии с методами работы.

#### Поля
- `session_id: str` — ID сессии из `OrionCore`.
- `agent_name: str` — имя агента.
- `messages: list[ChatMessage]` — упорядоченная история.
- `created_at: float` — время создания сессии.
- `updated_at: float` — время последнего изменения.

#### Методы

| Метод | Описание |
|-------|----------|
| `add_message(role, content, turn, **metadata) -> ChatMessage` | Добавить сообщение, обновить `updated_at`. |
| `get_messages(since_turn: int = 0) -> list[ChatMessage]` | Получить сообщения от указанного хода. |
| `last_user_message() -> ChatMessage \| None` | Последнее сообщение пилота. |
| `last_assistant_message() -> ChatMessage \| None` | Последний ответ агента. |
| `turn_count() -> int` | Количество завершённых ходов (пар user+assistant). |
| `to_dict() -> dict` | Сериализация для JSON/диска. |
| `@classmethod from_dict(data: dict) -> ChatHistory` | Десериализация. |
| `to_markdown() -> str` | Экспорт в Markdown (заголовки ## User / ## Assistant, код в ```). |
| `to_html() -> str` | Экспорт в HTML (таблица с цветной раскраской ролей). |
| `search(query: str, case_sensitive: bool = False) -> list[ChatMessage]` | Поиск по содержимому. |
| `trim(max_turns: int)` | Удалить старые ходы, оставить только последние N. |

### `ChatStore`
Синглтон-хранилище всех историй чатов (персистентность).

#### Методы
- `save(history: ChatHistory)` — запись в `~/.config/StarTyping/orion_chats/<session_id>.json`.
- `load(session_id: str) -> ChatHistory \| None` — чтение с диска.
- `delete(session_id: str)` — удаление файла истории.
- `list_all() -> list[ChatHistory]` — загрузка всех сохранённых историй (лениво, по требованию).
- `get_recent(limit: int = 10) -> list[ChatHistory]` — последние N сессий по `updated_at`.
- `cleanup_older_than(days: int)` — удаление историй старше N дней.

#### Путь хранения
```
%APPDATA%\StarTyping\orion_chats\        (Windows)
~/.config/StarTyping/orion_chats/        (Linux/macOS)
```
Файлы: `<session_id>.json` (UTF-8, indent=2).

## Формат JSON на диске
```json
{
  "session_id": "sess_abc123",
  "agent_name": "engineer",
  "created_at": 1700000000.123,
  "updated_at": 1700000060.456,
  "messages": [
    {
      "role": "user",
      "content": "Как сделать рефакторинг?",
      "timestamp": 1700000000.123,
      "turn": 1,
      "metadata": {}
    },
    {
      "role": "assistant",
      "content": "Вот план...",
      "timestamp": 1700000010.789,
      "turn": 1,
      "metadata": {"tool_calls": [{"tool": "read", "args": {"path": "foo.py"}}]}
    }
  ]
}
```

## Интеграция с `OrionCore` и UI

### `OrionCore.start_session()` → `ChatHistory`
```python
session = core.start_session("engineer", AccessLevel.COMMANDER)
history = ChatHistory(
    session_id=session.id,
    agent_name="engineer",
    created_at=session.created_at
)
ChatStore.instance().save(history)
```

### `OrionCore.continue_session()` → добавление сообщений
```python
history = ChatStore.instance().load(session_id)
history.add_message("user", user_text, turn=session.turn_count + 1)
# ... после ответа агента ...
history.add_message("assistant", response, turn=session.turn_count, metadata={...})
ChatStore.instance().save(history)
```

### `orion_screen.py` (ChatTab)
- При открытии сессии: `ChatStore.load(session_id)` → рендер в `ScrolledText`.
- При отправке: `history.add_message("user", ...)` → UI обновляется мгновенно.
- При получении ответа: `history.add_message("assistant", ...)` → UI append.
- Кнопка «Экспорт» → `history.to_markdown()` → `filedialog.asksaveasfilename`.

## Форматирование для UI (`ship_chat.format_for_display`)

```python
def format_for_display(msg: ChatMessage, compact: bool = False) -> tuple[str, str]:
    """
    Возвращает (prefix, formatted_text) для вставки в ScrolledText.
    prefix — тег для стиля: "user", "assistant", "system", "tool", "error".
    """
```

### Теги стилей (настраиваются в теме)
| Тег | Цвет (светлая тема) | Цвет (тёмная тема) |
|-----|---------------------|---------------------|
| `user` | `#0066CC` | `#4DA6FF` |
| `assistant` | `#2E7D32` | `#81C784` |
| `system` | `#666666` | `#AAAAAA` |
| `tool` | `#E65100` | `#FFB74D` |
| `error` | `#C62828` | `#EF5350` |
| `code` | `monospace`, фон `#F5F5F5` / `#2D2D2D` |

## Тестирование
Файл: `tests/test_ship_chat.py`

Покрываемые сценарии:
- Создание `ChatMessage` / `ChatHistory`.
- Сериализация/десериализация JSON (round-trip).
- Экспорт в Markdown / HTML.
- Поиск по истории.
- Обрезка старых ходов (`trim`).
- `ChatStore`: save/load/delete/list, cleanup.
- Конкурентный доступ (многопоточность) — блокировки на уровне файлов.

## i18n ключи (фрагмент)
| Ключ | RU | EN |
|------|-----|-----|
| `ЧАТ ОРИОНА` | ЧАТ ОРИОНА | ORION CHAT |
| `ЭКСПОРТ В MARKDOWN` | ЭКСПОРТ В MARKDOWN | EXPORT TO MARKDOWN |
| `ЭКСПОРТ В HTML` | ЭКСПОРТ В HTML | EXPORT TO HTML |
| `ОЧИСТИТЬ ИСТОРИЮ` | ОЧИСТИТЬ ИСТОРИЮ | CLEAR HISTORY |
| `ПОИСК В ЧАТЕ` | ПОИСК В ЧАТЕ | SEARCH IN CHAT |
| `СООБЩЕНИЕ НЕ НАЙДЕНО` | СООБЩЕНИЕ НЕ НАЙДЕНО | MESSAGE NOT FOUND |