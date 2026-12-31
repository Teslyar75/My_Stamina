# Bridge (`stamina/bridge.py`, `stamina/bridge_settings.py`)

## Назначение
Подсистема «Мостик» — мост между пилотом и агентами Ориона для передачи контекста (файлы, выделение, ошибки, терминал) и получения структурированных ответов (патчи, команды, объяснения). Настройки моста хранятся в `bridge_settings.py`.

---

## `bridge.py` — Основной модуль

### Ключевые классы

#### `BridgeContext`
Контейнер контекста, передаваемого агенту (датакласс):
```python
@dataclass
class BridgeContext:
    files: list[FileContext]      # открытые/выделенные файлы
    selection: SelectionContext   # выделение в редакторе
    terminal: TerminalContext     # последняя команда + вывод
    errors: list[ErrorContext]    # ошибки из панели проблем
    git: GitContext               # статус репо, diff
    language: str                 # язык интерфейса пилота
    pilot_access: AccessLevel     # права текущего пилота
```

##### Вложенные контексты
```python
@dataclass
class FileContext:
    path: str
    content: str          # полное содержимое (если < 50 KB) или превью
    language: str         # определяется по расширению
    cursor_line: int      # позиция курсора
    selection: tuple[int, int] | None  # (start_line, end_line)

@dataclass
class SelectionContext:
    text: str             # выделенный текст
    file_path: str        # файл-источник
    start_line: int
    end_line: int

@dataclass
class TerminalContext:
    last_command: str
    output: str           # последние 5000 символов
    cwd: str
    exit_code: int | None

@dataclass
class ErrorContext:
    file: str
    line: int
    column: int
    message: str
    severity: Literal["error", "warning", "info"]
    source: str           # "lsp", "linter", "compiler"

@dataclass
class GitContext:
    repo_root: str
    branch: str
    status: str           # вывод git status --short
    diff: str             # git diff HEAD (последние 10 KB)
```

#### `Bridge` — основной класс
Синглтон, управляет сбором контекста и вызовом агентов.

##### Публичные методы
| Метод | Описание |
|-------|----------|
| `collect_context() -> BridgeContext` | Собрать полный контекст из текущего состояния приложения. |
| `ask_agent(agent_name: str, question: str, context: BridgeContext \| None = None) -> BridgeResponse` | Задать вопрос агенту с контекстом. |
| `request_patch(agent_name: str, instruction: str, context: BridgeContext) -> PatchResponse` | Запросить патч (рефакторинг, исправление). |
| `request_command(agent_name: str, goal: str, context: BridgeContext) -> CommandResponse` | Запросить команду для терминала. |
| `explain_error(agent_name: str, error: ErrorContext, context: BridgeContext) -> ExplanationResponse` | Объяснить ошибку и предложить фикс. |
| `register_handler(event: str, callback: Callable)` | Подписка на события моста. |

##### События (для `register_handler`)
- `context_collected(context: BridgeContext)` — после сбора контекста.
- `agent_invoked(agent_name: str, question: str)` — перед вызовом агента.
- `response_received(response: BridgeResponse)` — после получения ответа.
- `patch_applied(patch: PatchResponse)` — после применения патча.
- `error_occurred(error: Exception)` — при любой ошибке.

#### `BridgeResponse` (базовый)
```python
@dataclass
class BridgeResponse:
    agent_name: str
    content: str              # текстовый ответ
    metadata: dict            # доп. данные
    timestamp: float
```

#### Специализированные ответы
```python
@dataclass
class PatchResponse(BridgeResponse):
    patches: list[Patch]      # список патчей в unified diff формате
    files_to_create: dict[str, str]  # path -> content
    files_to_delete: list[str]

@dataclass
class CommandResponse(BridgeResponse):
    command: str              # команда для выполнения
    explanation: str          # что делает команда
    requires_confirmation: bool

@dataclass
class ExplanationResponse(BridgeResponse):
    explanation: str          # человеческое объяснение
    suggested_fixes: list[str]  # варианты исправления
    related_docs: list[str]   # ссылки на документацию
```

### Сбор контекста (`_collect_*`)
- `_collect_files()` — открытые вкладки редактора + выделение в проекте.
- `_collect_selection()` — активное выделение в фокусном виджете текста.
- `_collect_terminal()` — история терминала (последняя сессия).
- `_collect_errors()` — панель проблем (LSP + линтеры).
- `_collect_git()` — `git status`, `git diff` в корне проекта.

### Интеграция с `OrionCore`
```python
def ask_agent(self, agent_name: str, question: str, context: BridgeContext = None):
    if context is None:
        context = self.collect_context()
    session = OrionCore.instance().start_session(agent_name, context.pilot_access)
    # добавляем контекст в системное сообщение
    enriched_question = self._inject_context(question, context)
    response = OrionCore.instance().continue_session(session.id, enriched_question, ...)
    return self._parse_response(response, response_type)
```

---

## `bridge_settings.py` — Настройки моста

### `BridgeSettings` (датакласс, сохраняется в JSON)
```python
@dataclass
class BridgeSettings:
    auto_collect_context: bool = True        # автоматически собирать контекст
    max_file_size_kb: int = 50               # лимит размера файла для полного включения
    max_terminal_output_kb: int = 5          # лимит вывода терминала
    max_git_diff_kb: int = 10                # лимит git diff
    included_file_patterns: list[str] = field(default_factory=lambda: ["*.py", "*.js", "*.ts", "*.json", "*.md", "*.txt"])
    excluded_dirs: list[str] = field(default_factory=lambda: [".git", "__pycache__", "node_modules", ".venv", "dist", "build"])
    default_agent: str = "engineer"          # агент по умолчанию для моста
    auto_apply_patches: bool = False         # авто-применять патчи без подтверждения
    confirm_commands: bool = True            # спрашивать подтверждение команд
    language: str = "ru"                     # язык ответов агента
```

### Путь хранения
```
%APPDATA%\StarTyping\bridge_settings.json
```

### `BridgeSettingsManager` — синглтон менеджер
| Метод | Описание |
|-------|----------|
| `load() -> BridgeSettings` | Загрузить настройки (создаёт дефолт при отсутствии). |
| `save(settings: BridgeSettings)` | Сохранить настройки на диск. |
| `get() -> BridgeSettings` | Получить текущие настройки (кэш). |
| `update(**kwargs)` | Частичное обновление + сохранение. |
| `reset()` | Сброс к дефолтам. |

### UI настроек (`bridge_settings_dialog.py` — отдельный файл, не в зоне)
- Чекбоксы для булевых опций.
- Spinbox для лимитов размера.
- Многострочное поле для паттернов файлов (по одному на строку).
- Комбобокс для агента по умолчанию (из `OrionCore.list_agents()`).
- Выбор языка ответов.

---

## Использование в приложении

### Главное меню / тулбар
- Кнопка «Мостик» (или `Ctrl+Shift+B`) → открывает панель моста (боковая панель или модалка).
- Панель: поле вопроса, выбор агента, чекбокс «Включить контекст», кнопка «Спросить».

### Контекстные меню редактора
- ПКМ → «Спросить у Ориона» → префилл вопроса + текущий файл/выделение в контексте.
- ПКМ на ошибке → «Объяснить ошибку» → `Bridge.explain_error()`.

### Терминал
- ПКМ → «Предложить команду» → `Bridge.request_command()`.

### Git панель
- Кнопка «Ревью изменений» → `Bridge.ask_agent("reviewer", "Сделай код-ревью", context)`.

---

## Тестирование
Файлы: `tests/test_bridge.py`, `tests/test_bridge_settings.py`

Покрываемые сценарии:
- Сбор контекста (файлы, выделение, терминал, ошибки, git).
- Формирование enriched question для агента.
- Парсинг ответов: patch, command, explanation.
- Применение патчей (успех, конфликты, откат).
- Настройки: load/save/update/reset, валидация путей.
- Интеграция с моком `OrionCore`.

---

## i18n ключи (фрагмент)
| Ключ | RU | EN |
|------|-----|-----|
| `МОСТИК` | МОСТИК | BRIDGE |
| `СПРОСИТЬ У ОРИОНА` | СПРОСИТЬ У ОРИОНА | ASK ORION |
| `ОБЪЯСНИТЬ ОШИБКУ` | ОБЪЯСНИТЬ ОШИБКУ | EXPLAIN ERROR |
| `ПРЕДЛОЖИТЬ КОМАНДУ` | ПРЕДЛОЖИТЬ КОМАНДУ | SUGGEST COMMAND |
| `ЗАПРОСИТЬ ПАТЧ` | ЗАПРОСИТЬ ПАТЧ | REQUEST PATCH |
| `РЕВЬЮ ИЗМЕНЕНИЙ` | РЕВЬЮ ИЗМЕНЕНИЙ | REVIEW CHANGES |
| `ВКЛЮЧИТЬ КОНТЕКСТ` | ВКЛЮЧИТЬ КОНТЕКСТ | INCLUDE CONTEXT |
| `АГЕНТ ПО УМОЛЧАНИЮ` | АГЕНТ ПО УМОЛЧАНИЮ | DEFAULT AGENT |
| `АВТО-ПРИМЕНЯТЬ ПАТЧИ` | АВТО-ПРИМЕНЯТЬ ПАТЧИ | AUTO-APPLY PATCHES |
| `ПОДТВЕРЖДАТЬ КОМАНДЫ` | ПОДТВЕРЖДАТЬ КОМАНДЫ | CONFIRM COMMANDS |

---

## «◧ ПАНЕЛЬ» (31.12.2026)

| Десктоп | Сайт |
|---|---|
| `stamina/bridge_layouts.py` `show_side`, `br.side`; `stamina/bridge.py` `toggle_side`; настройка `bridge_side` | `frontend/src/shell/SideToggle.tsx`, класс `no-side` в `theme/kit.css`, `st_side_bridge` |

Убирает приборы по бокам, текст и клавиатура занимают всю ширину. У «Неона» и «Сада» показания идут строкой, прятать нечего — кнопки нет.
Тест — `tests/test_side_panel.py`, все семь компоновок.
