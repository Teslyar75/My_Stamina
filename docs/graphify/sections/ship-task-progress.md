# Task Progress (`stamina/task_progress.py`)

## Назначение
Система отслеживания и отображения прогресса долгих задач агентов Ориона (рефакторинг, генерация кода, анализ проекта, обучение моделей). Предоставляет единый API для запуска фоновых задач, получения обновлений прогресса и уведомления пилота.

## Архитектура
- `TaskManager` — синглтон, управляет пулом задач.
- `Task` — датакласс, описывающий одну задачу.
- `TaskProgress` — объект прогресса, обновляемый задачей.
- UI: всплывающий тост, индикатор в строке состояния, детальная панель в `CommScreen` / `OrionScreen`.

---

## Ключевые классы

### `TaskStatus` (enum)
```python
class TaskStatus(Enum):
    PENDING = "pending"       # в очереди
    RUNNING = "running"       # выполняется
    PAUSED = "paused"         # на паузе (по запросу пилота)
    COMPLETED = "completed"   # успешно завершена
    FAILED = "failed"         # ошибка
    CANCELLED = "cancelled"   # отменена пилотом
```

### `TaskType` (enum)
```python
class TaskType(Enum):
    AGENT_INVOKE = "agent_invoke"       # вызов агента (invoke_agent)
    REFACTOR = "refactor"               # рефакторинг через Bridge
    CODE_GEN = "code_gen"               # генерация кода
    ANALYSIS = "analysis"               # анализ проекта
    TEST_RUN = "test_run"               # запуск тестов
    BUILD = "build"                     # сборка проекта
    MODEL_TRAIN = "model_train"         # обучение модели
    DATA_PROCESS = "data_process"       # обработка данных
    CUSTOM = "custom"                   # пользовательская
```

### `TaskProgress` (датакласс, обновляется в реальном времени)
```python
@dataclass
class TaskProgress:
    task_id: str
    current: int = 0           # текущий шаг
    total: int = 100           # всего шагов (или 0 для неопределённого)
    message: str = ""          # текущее сообщение
    stage: str = ""            # название этапа
    metadata: dict = field(default_factory=dict)
    # metadata примеры:
    #   {"files_processed": 42, "current_file": "src/main.py"}
    #   {"tokens_used": 15000, "model": "nemotron-3-ultra"}
    
    @property
    def percent(self) -> float:
        return (self.current / self.total * 100) if self.total > 0 else 0.0
    
    @property
    def is_indeterminate(self) -> bool:
        return self.total == 0
```

### `Task` (датакласс)
```python
@dataclass
class Task:
    id: str                          # UUID
    type: TaskType
    title: str                       # заголовок для UI
    description: str = ""            # подробное описание
    agent_name: str = ""             # если AGENT_INVOKE
    session_id: str = ""             # ID сессии Ориона
    status: TaskStatus = TaskStatus.PENDING
    progress: TaskProgress = field(default_factory=lambda: TaskProgress(task_id=""))
    created_at: float = field(default_factory=time.time)
    started_at: float = 0.0
    finished_at: float = 0.0
    error: str = ""                  # сообщение об ошибке при FAILED
    result: Any = None               # результат при COMPLETED
    cancellable: bool = True         # можно ли отменить
    priority: int = 0                # приоритет в очереди
    tags: list[str] = field(default_factory=list)  # для фильтрации
```

---

## `TaskManager` — основной класс

### Синглтон
```python
TaskManager.instance()
```

### Публичные методы

| Метод | Описание |
|-------|----------|
| `submit(task: Task) -> str` | Добавить задачу в очередь, вернуть task_id. Запускает worker если пул свободен. |
| `submit_async(coro, task: Task) -> str` | Для async-функций (asyncio.create_task). |
| `get_task(task_id: str) -> Task \| None` | Получить задачу по ID. |
| `get_all_tasks() -> list[Task]` | Все задачи (включая завершённые, до 100 последних). |
| `get_active_tasks() -> list[Task]` | Только RUNNING + PAUSED. |
| `cancel_task(task_id: str) -> bool` | Отмена (ставит флаг, задача должна проверить). |
| `pause_task(task_id: str) -> bool` | Пауза (ставит флаг). |
| `resume_task(task_id: str) -> bool` | Возобновление. |
| `remove_task(task_id: str)` | Удаление из истории (только COMPLETED/FAILED/CANCELLED). |
| `clear_completed()` | Очистить все завершённые. |

### События (observer pattern)
```python
def on_task_started(task: Task) -> None
def on_task_progress(task: Task, progress: TaskProgress) -> None
def on_task_finished(task: Task) -> None  # COMPLETED/FAILED/CANCELLED
def on_task_removed(task_id: str) -> None
```

### Worker pool
- `ThreadPoolExecutor(max_workers=3)` для CPU-bound задач.
- `asyncio` event loop для async задач.
- Очередь с приоритетом (`heapq` по `priority`, затем FIFO).
- Авто-очистка завершённых задач старше 24 часов (настройка).

---

## Запуск задач из кода

### Пример: вызов агента с прогрессом
```python
from stamina.task_progress import TaskManager, Task, TaskType, TaskProgress
from stamina.orion import OrionCore

def run_agent_with_progress(agent_name: str, question: str, session_id: str):
    task = Task(
        id=str(uuid.uuid4()),
        type=TaskType.AGENT_INVOKE,
        title=f"Орион: {agent_name}",
        description=question[:100],
        agent_name=agent_name,
        session_id=session_id,
        cancellable=True,
    )
    
    def worker(t: Task):
        t.status = TaskStatus.RUNNING
        t.started_at = time.time()
        TaskManager.instance()._notify_progress(t, TaskProgress(t.id, 0, 3, "Подготовка...", "init"))
        
        core = OrionCore.instance()
        session = core.get_session(session_id)
        
        TaskManager.instance()._notify_progress(t, TaskProgress(t.id, 1, 3, "Вызов агента...", "invoke"))
        response = core.invoke_agent(session, question)
        
        TaskManager.instance()._notify_progress(t, TaskProgress(t.id, 2, 3, "Обработка ответа...", "process"))
        # ... парсинг ...
        
        TaskManager.instance()._notify_progress(t, TaskProgress(t.id, 3, 3, "Готово", "done"))
        t.status = TaskStatus.COMPLETED
        t.result = response
        t.finished_at = time.time()
    
    TaskManager.instance().submit(task)
    # worker запустится в пуле потоков
    return task.id
```

### Пример: долгая генерация с этапами
```python
task = Task(
    id=str(uuid.uuid4()),
    type=TaskType.CODE_GEN,
    title="Генерация API клиента",
    description="OpenAPI spec → Python client",
    total_stages=5,
)

def worker(t: Task):
    stages = [
        ("Скачивание spec", download_spec),
        ("Парсинг", parse_spec),
        ("Генерация моделей", gen_models),
        ("Генерация клиента", gen_client),
        ("Проверка типов", type_check),
    ]
    for i, (name, fn) in enumerate(stages):
        t.progress = TaskProgress(t.id, i, len(stages), name, name.lower())
        TaskManager.instance()._notify_progress(t, t.progress)
        fn()
    t.status = TaskStatus.COMPLETED
```

---

## UI интеграция

### Индикатор в строке состояния (всегда виден при активных задачах)
- Спиннер + количество активных задач: `⟳ 2`.
- Клик → открыть `TaskProgressPanel` (модалка или боковая панель).

### `TaskProgressPanel` (детальная панель)
- Список активных задач с прогресс-барами.
- Для каждой: название, этап, % прогресса, кнопки «Пауза», «Отмена», «Детали».
- Детали: полный лог сообщений прогресса, метаданные, ошибка (если FAILED).
- Авто-обновление каждые 500мс через `after()`.

### `CommScreen` — канал «Агенты»
- Сообщения `task_complete` / `task_failed` с кнопкой «Показать прогресс».
- История завершённых задач.

### Тост-уведомления
- При завершении: «Задача "Генерация API" завершена» (зелёный/красный).
- Настройка: показывать тосты / только в панели / не показывать.

---

## Персистентность (опционально)
- Активные задачи сохраняются в `%APPDATA%\StarTyping\task_progress.json` каждые 10 сек.
- При перезапуске приложения: восстановление PENDING задач, RUNNING → PENDING (требуют ручного возобновления).

---

## Тестирование
Файл: `tests/test_task_progress.py`

Покрываемые сценарии:
- Создание задач всех типов.
- Submit / cancel / pause / resume.
- Прогресс: determinate / indeterminate, этапы, метаданные.
- Observer notifications (start/progress/finish).
- Worker pool: последовательное выполнение, приоритеты.
- UI панель: рендер прогресс-баров, кнопки управления.
- Персистентность: save/load, восстановление после рестарта.
- Очистка старых задач.

---

## i18n ключи (фрагмент)
| Ключ | RU | EN |
|------|-----|-----|
| `ЗАДАЧИ` | ЗАДАЧИ | TASKS |
| `АКТИВНЫЕ ЗАДАЧИ` | АКТИВНЫЕ ЗАДАЧИ | ACTIVE TASKS |
| `ВЫПОЛНЯЕТСЯ` | ВЫПОЛНЯЕТСЯ | RUNNING |
| `НА ПАУЗЕ` | НА ПАУЗЕ | PAUSED |
| `ЗАВЕРШЕНО` | ЗАВЕРШЕНО | COMPLETED |
| `ОШИБКА` | ОШИБКА | FAILED |
| `ОТМЕНЕНО` | ОТМЕНЕНО | CANCELLED |
| `ПРОГРЕСС` | ПРОГРЕСС | PROGRESS |
| `ЭТАП` | ЭТАП | STAGE |
| `ПАУЗА` | ПАУЗА | PAUSE |
| `ОТМЕНИТЬ` | ОТМЕНИТЬ | CANCEL |
| `ДЕТАЛИ` | ДЕТАЛИ | DETAILS |
| `ОЧИСТИТЬ ЗАВЕРШЁННЫЕ` | ОЧИСТИТЬ ЗАВЕРШЁННЫЕ | CLEAR COMPLETED |
| `НЕТ АКТИВНЫХ ЗАДАЧ` | НЕТ АКТИВНЫХ ЗАДАЧ | NO ACTIVE TASKS |