# Orion Core (`stamina/orion.py`)

> **Актуально (23.12.2026), сверено с `stamina/orion.py`.** Классов `AccessLevel`, `AgentSpec`, `AgentSession`, `OrionCore`, описанных ниже, в коде нет — опирайтесь на этот блок.
> - Агент — словарь в `agents.json` (`registry`, `agents`, `active`, `set_active`, `upsert`, `remove`); виды `opencode | openai_compat | github_bridge`; доступ `commander | observer | crew`.
> - Запрос: `run_profile` → `_run_once` (один агент) → при сбое `ask_spares`. Порядок запасных — `spares`: назначенный (`fallback`, `set_spare`), затем остальные готовые (`can_answer`), если включена `auto_switch`. Активный агент не меняется; ответ подписан `Result.agent_name` и полем `by` в истории.
> - Веб-аналог: `backend/app/api_orion.py` (`chat`, `_spares`, `_ask_agent`, `/auto-switch`, `/agents/{id}/spare`), `frontend/src/orion/` (`sparesOf`, `AgentsPage`, `OrionPanel`). Ключи запасных идут из браузера заголовком `X-Orion-Spare-Keys` и не сохраняются.

## Назначение
Модуль-ядро подсистемы «Орион» — реестр агентов, управление сессиями диалога, вызов CLI `opencode` и контроль доступа (командир / наблюдатель / команда).

## Ключевые сущности

### `AccessLevel` (enum)
Уровни доступа пилота:
- `COMMANDER` — полный доступ: может запускать агентов, читать/писать историю, менять настройки.
- `OBSERVER` — чтение истории и просмотр статуса агентов.
- `CREW` — базовый доступ: только просмотр списка агентов.

### `AgentSpec`
Спецификация агента (датакласс):
```python
@dataclass
class AgentSpec:
    name: str              # уникальное имя, напр. "orion", "navigator"
    role: str              # роль: "coder", "analyst", "reviewer" и др.
    description: str       # краткое описание для UI
    model: str             # модель LLM (например "freellmapi/nemotron-3-ultra-550b")
    tools: list[str]       # разрешённые инструменты (bash, read, write, grep, task, webfetch)
    system_prompt: str     # системный промпт агента
    max_turns: int         # лимит ходов диалога (по умолчанию 10)
    working_dir: str       # рабочая директория агента
```

### `AgentSession`
Активная сессия диалога с агентом:
```python
@dataclass
class AgentSession:
    agent_name: str
    history: list[dict]    # сообщения в формате {"role": "user|assistant", "content": "..."}
    created_at: float      # timestamp создания
    last_activity: float   # timestamp последней активности
    turn_count: int        # количество ходов в текущем диалоге
```

### `OrionCore` — основной класс
Синглтон-менеджер подсистемы.

#### Публичные методы

| Метод | Описание |
|-------|----------|
| `register_agent(spec: AgentSpec)` | Добавить агента в реестр |
| `unregister_agent(name: str)` | Удалить агента из реестра |
| `get_agent(name: str) -> AgentSpec \| None` | Получить спец. агента по имени |
| `list_agents() -> list[AgentSpec]` | Список всех зарегистрированных агентов |
| `can_access(pilot_access: AccessLevel, required: AccessLevel) -> bool` | Проверка прав доступа |
| `start_session(agent_name: str, pilot_access: AccessLevel) -> AgentSession \| None` | Начать новый диалог с агентом |
| `continue_session(session_id: str, message: str, pilot_access: AccessLevel) -> AgentSession \| None` | Продолжить существующую сессию |
| `get_session(session_id: str) -> AgentSession \| None` | Получить сессию по ID |
| `list_sessions() -> list[AgentSession]` | Список всех активных сессий |
| `close_session(session_id: str)` | Завершить сессию |
| `invoke_agent(session: AgentSession, message: str) -> str` | Вызвать CLI `opencode` и вернуть ответ |

#### Приватные методы
- `_build_cli_args(spec: AgentSpec, history: list[dict], message: str) -> list[str]` — формирует аргументы для `opencode run`.
- `_run_opencode(args: list[str], cwd: str) -> str` — запускает подпроцесс, таймаут 300 с, возвращает stdout.
- `_parse_response(output: str) -> str` — извлекает ответ ассистента из вывода CLI.

#### Конфигурация по умолчанию
В `_DEFAULT_AGENTS` зарегистрированы базовые агенты:
- `orion` — главный координатор (роль `commander`), модель `freellmapi/nemotron-3-ultra-550b`, все инструменты.
- `navigator` — навигатор по коду (роль `analyst`), инструменты: read, grep, glob, task.
- `engineer` — инженер (роль `coder`), инструменты: read, write, edit, bash, task.
- `reviewer` — ревьюер (роль `reviewer`), инструменты: read, grep, glob.
- `architect` — архитектор (роль `architect`), инструменты: read, write, task, webfetch.

## Взаимодействие с остальной подсистемой
- `orion_screen.py` — UI вызывает `start_session`, `continue_session`, `list_agents`.
- `orion_link.py` — генерирует ссылки-приглашения для агентов.
- `ship_chat.py` — хранит историю сообщений в удобном для UI виде.
- `agent_dialog.py` / `agent_connect.py` — модальные окна подключения/диалога.
- `task_progress.py` — отслеживает прогресс долгих задач агентов.
- `roles.py` — мапинг ролей на доступы.

## Тестирование
Файл: `tests/test_orion.py`

Покрываемые сценарии:
- Регистрация/удаление агентов.
- Проверка прав доступа (`can_access`).
- Создание и продолжение сессий.
- Вызов `invoke_agent` с моком `subprocess.run`.
- Лимит ходов `max_turns`.
- Очистка старых сессий.

## Точки расширения
- Добавление новых агентов через `register_agent` (плагины, пользовательские агенты).
- Смена модели LLM через `AgentSpec.model`.
- Кастомные системные промпты.
- Интеграция с другими CLI-агентами (не только `opencode`).