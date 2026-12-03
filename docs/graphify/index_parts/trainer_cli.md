# CLI-тренажёры (Терминальные игры)

**Раздел:** `lounge` → «Отдых»  
**Общий базовый класс:** `GameShell` (`stamina/lounge/base.py`)  
**Экран входа:** `LoungeScreen` (`stamina/lounge/screen.py`) — сетка 3×2 карточек  
**Сохранение прогресса:** `stamina/lounge/store.py` (ключи: `docker_trainer`, `linux_trainer`, `powershell_trainer`, `vim_trainer`)

---

## Обзор

Четыре тренажёра командной строки, объединённые общей архитектурой:
- **Docker** — `docker_trainer.py` + `docker_sim.py` (симулятор Docker CLI)
- **Linux (Bash)** — `linux_trainer.py` + `terminal_sim.py` (FakeTerminalSimulator)
- **PowerShell** — `powershell_trainer.py` + `terminal_sim.py` (тот же симулятор)
- **Vim** — `vim_trainer.py` + `vim_engine.py` (собственный движок Vim)

Все наследуют `GameShell`, используют общую панель справочника `docker_ref_panel.py` (кроме Vim — свой `vim_ref_panel.py` на той же основе), имеют схожую структуру: миссии → проверка → песочница, сохранение прогресса в `store`.

---

## Сравнительная таблица

| Характеристика | Docker | Linux (Bash) | PowerShell | Vim |
|----------------|--------|--------------|------------|-----|
| **Файл игры** | `docker_trainer.py` | `linux_trainer.py` | `powershell_trainer.py` | `vim_trainer.py` |
| **Симулятор** | `docker_sim.py` (DockerSimulator) | `terminal_sim.py` (FakeTerminalSimulator) | `terminal_sim.py` (FakeTerminalSimulator) | `vim_engine.py` (VimEngine) |
| **Справочник** | `docker_reference.py` | `linux_reference.py` | `powershell_reference.py` | `vim_reference.py` |
| **Панель F2** | `docker_ref_panel.py` | `docker_ref_panel.py` | `docker_ref_panel.py` | `vim_ref_panel.py` |
| **Тем в справочнике** | 11 | 10 | 8 | 14 |
| **Команд в справочнике** | 103 | ~80 | ~70 | 95+ (14 тем, vim_cheatsheet) |
| **Уроков / Миссий** | 13 (12 + sandbox) | 13 (12 + sandbox) | 14 (13 + sandbox) | 55 (24 базовых + 30 курсивных + 1 экзамен) |
| **Ключ прогресса** | `docker_trainer` | `linux_trainer` | `powershell_trainer` | `vim_trainer` |
| **XP за урок/миссию** | 30–60 | 30–50 | 30–60 | ~50 |
| **Песочница** | Да (сохраняет состояние симулятора) | Да (сохраняет состояние симулятора) | Да (сохраняет состояние симулятора) | Да (режим без уроков) |
| **Автодополнение Tab** | Да (из справочника + список) | Да (из справочника + список) | Да (из справочника + список) | Да (из справочника) |
| **История команд (↑/↓)** | Да | Да | Да | Да (в командной строке движка) |
| **Прокрутка вывода** | Колесико мыши | Колесико мыши | Колесико мыши | Нет (буфер движка) |
| **Теория в справочнике** | `blurb` у темы | `blurb` + 3 `theory` | `blurb` + 3 `theory` | `blurb` + 3 `theory` |
| **Честность sim** | `sim: true/false` | `sim: true` | `sim: true` | `sim: true / "partial" / false` (проверяется тестом) |

---

## Общая архитектура (`GameShell`)

**Файл:** `stamina/lounge/base.py`

### Основные возможности
- **Canvas-рендеринг** — полная перерисовка в `redraw()`, координаты в пикселях через `px()`
- **Игровой цикл** — `tick_ms()` + `tick()`, запуск через `start()` / остановка `stop()`
- **Пауза/рестарт** — `toggle_pause()`, `restart()`, overlay «ПАУЗА»
- **Справка F1** — `on_help()` → overlay с клавишами (переопределяется в наследниках)
- **Счёт/XP** — `score`, `add_score()`, `set_score()`, отображение в статус-баре
- **Настройки Backspace** — `text_input = True` + галка в `tools_row` → `backspace_edits` из `store.setting`
- **Инструменты (tools_row)** — вторая строка панели, переопределяется через `build_tools()`

### Ключевые методы для наследников
```python
def __init__(self, master, **kw) -> None:
    super().__init__(master, **kw)
    # инициализация симулятора, миссий, прогресса

def build_tools(self) -> None:
    # создание кнопок во второй строке панели (Ф2, песочница)

def on_key(self, e: tk.Event) -> None:
    # обработка клавиш: F1/F2/Esc/Enter/Tab/Backspace/Ctrl+...

def redraw(self) -> None:
    # полная перерисовка Canvas (вызывается после каждого действия)

def save_progress(self) / load_progress(self):
    # работа с store под своим ключом

def help_level_id(self) -> str | None:
    # ID текущей миссии/урока для контекстной справки F1
```

---

## Общий справочник (`docker_ref_panel.py`)

**Файл:** `stamina/lounge/docker_ref_panel.py`  
**Класс:** `DockerReferencePanel` (tk.Frame, помещается поверх игры `place(relx=0, rely=0, relwidth=1, relheight=1)`)

### Использование
```python
# В DockerTrainerGame / LinuxTrainerGame / PowerShellTrainerGame:
self.ref_panel = DockerReferencePanel(
    self.canvas.master,
    on_insert=self.insert_from_reference,   # команда → в строку ввода
    on_run=self.run_from_reference,         # команда → сразу выполнить
    on_close=self.close_reference,
    ref_source=self.reference,              # модуль: docker_reference / linux_reference / powershell_reference
)
```

### Структура панели (три колонки)
1. **Левая** — `_ScrollList` тем (`ref_source.TOPICS`)
2. **Центральная** — команды выбранной темы с поиском + **теория темы** (`blurb` + `theory[]`)
3. **Правая** — карточка команды: `cmd`, `desc`, `example`, статус `sim`, кнопки **«→ В СТРОКУ»** / **«▶ ВЫПОЛНИТЬ»**

### Данные справочника (интерфейс модуля)
```python
TOPICS = [                    # список тем
    {"id": "images", "title": "Образы", "blurb": "...", "theory": ["...", "...", "..."]},
    ...
]

COMMANDS = {                  # команды по темам
    "images": [
        {"cmd": "docker pull nginx", "desc": "...", "example": "...", "sim": True},
        ...
    ],
    ...
}

def completions() -> list[str]:  # для автодополнения Tab
    return [c["cmd"] for cmds in COMMANDS.values() for c in cmds]

PANEL_TITLE = "УЧЕБНИК DOCKER"   # заголовок панели (i18n)
SIM_HINT = "зелёный = работает в симуляторе"
REAL_HINT = "серый = только в настоящем Docker"
```

---

## Vim-справочник (`vim_ref_panel.py`)

**Файл:** `stamina/lounge/vim_ref_panel.py`  
**Класс:** `VimReferencePanel` — наследует ту же структуру, но с уникальной кнопкой **«▶ К УРОКУ»**.

### Особенности
- Команды имеют поля: `cmd`, `desc`, `example`, `sim` (true/partial/false), `seq`, `needs`, `probe`, `lesson`
- Кнопка **«▶ К УРОКУ»** → `open_lesson(lesson_idx)` в `VimTrainerGame` — переход к соответствующему уроку
- Пометки `sim` проверяются автотестом через реальный `VimEngine` (честность гарантирована)

---

## Симуляторы

### DockerSimulator (`docker_sim.py`)
- Полная изоляция от Tk, чистый Python
- Состояние: образы, контейнеры, сети, тома, compose
- Сериализация `to_dict()` / `from_dict()` для песочницы
- 48 unit-тестов в `test_docker_sim.py`

### FakeTerminalSimulator (`terminal_sim.py`)
- Общий для Linux и PowerShell
- Фейковый вывод, не запускает реальные процессы
- Поддерживает конвейеры (`|`), `&&`, `;`
- Объектная модель для PowerShell (свойства объектов)
- Сериализация для песочницы

### VimEngine (`vim_engine.py`)
- Чистый Python, полная реализация Vim-логики
- Режимы: Normal, Insert, Visual, Visual Line, Command
- Motions, operators, text objects, registers, undo/redo, macros, marks
- API: `feed(key)`, `get_screen()`, `get_cursor()`, `get_mode()`, `get_status()`
- Проверяется тестами на честность справочника

---

## Прогресс и сохранение (`store.py`)

**Файл:** `stamina/lounge/store.py` — JSON в `%APPDATA%\Stamina\lounge.json`

### Структура для каждого тренажёра
```json
{
  "docker_trainer": {
    "completed": [0, 1, 2],
    "current_mission": 3,
    "score": 150,
    "sandbox_state": { ... }  // полное состояние симулятора
  },
  "linux_trainer": { ... },
  "powershell_trainer": { ... },
  "vim_trainer": {
    "completed": [0, 1],
    "current_lesson": 2,
    "score": 100,
    "sandbox_state": { ... }  // состояние VimEngine
  }
}
```

### Настройки Backspace (общие)
```json
{
  "settings": {
    "backspace_edits": true
  }
}
```

---

## Лобби (`lounge/screen.py`)

**Класс:** `LoungeScreen` — экран «Отдых» с сеткой 3×2 карточек.

### Карточки тренажёров (в порядке отрисовки)
1. **Док-станция** → `DockerTrainerGame` (иконка 🐳)
2. **BASH ТЕРМИНАЛ** → `LinuxTrainerGame` (иконка 🐧)
3. **СИСТЕМНЫЙ ИНТЕРФЕЙС** → `PowerShellTrainerGame` (иконка 💻)
4. **Терраформер** → `TrainerGame` (отдельный, не CLI)
5. **VIM ТРЕНАЖЁР** → `VimTrainerGame` (иконка 📝)
6. *(пусто / зарезервировано)*

### Подпись миссий
```python
# В LoungeScreen._build_trainer_cards():
mission_count = trainer_class.count_missions()  # считает len(trainer_class.missions)
subtitle = f"{trainer_class.title} · миссий: {mission_count}"
```
**Не хардкод** — количество миссий берётся из класса игры динамически.

---

## Тесты (эталон поведения для веб-порта)

| Файл | Покрытие |
|------|----------|
| `tests/test_docker_sim.py` | 48 тестов симулятора Docker |
| `tests/test_docker_trainer_input.py` | UI Docker: ввод, клавиши, Backspace, миссии, справочник, песочница |
| `tests/test_terminal_trainers.py` | Linux + PowerShell: все миссии, справочник, лобби |
| `tests/test_linux_compat.py` | Linux-специфичные проверки |
| `tests/test_vim_trainer.py` | VIM: уроки 1–55 (базовые + курс), справочник, честность sim, арена, песочница, F3/изоляция |
| `tests/test_vim_reference.py` | справочник, пометки sim/partial/False |
| `tests/test_vim_course_integration.py` | 10 модулей, 10 уроков курса, экзамен, NEXT_KEYS |

---

## i18n (переводы интерфейса)

**Ключи (12 общих для всех тренажёров):**
- `LINUX ТРЕНАЖЁР · BASH ТЕРМИНАЛ`
- `POWERSHELL ТРЕНАЖЁР · СИСТЕМНЫЙ ИНТЕРФЕЙС`
- `ДОК-СТАНЦИЯ` (для Docker)
- `VIM ТРЕНАЖЁР` (для Vim)
- `УЧЕБНИК F2` / `УЧЕБНИК LINUX F2` / `УЧЕБНИК POWERSHELL F2` / `УЧЕБНИК DOCKER F2`
- `Песочница · без миссий` / `Песочница · без уроков`
- `Миссия {0}/{1}`
- `XP: {0}`
- `ПЕСОЧНИЦА`
- `↑/↓ — история · Tab — дописать · F1 — помощь · F2 — учебник · Esc — пауза`

**Всего в 7 языках:** ru, uk, en, de, es, fr, it  
**Тексты миссий/справки/приветствий** — на русском без `_t()` (i18n-долг не растёт).  
**Справки F1:** `help_texts/docker_trainer.json`, `linux_trainer.json`, `powershell_trainer.json`, `vim_trainer.json`

---

## Файловая карта (для веб-порта)

```
stamina/lounge/
├── base.py                 # GameShell — базовый класс всех тренажёров
├── store.py                # Сохранение прогресса (JSON)
├── ref_list.py             # _ScrollList — прокручиваемый список (общий)
├── docker_ref_panel.py     # Панель F2 (Docker/Linux/PowerShell)
├── vim_ref_panel.py        # Панель F2 (Vim, с кнопкой «К УРОКУ»)
│
├── docker_trainer.py       # DockerTrainerGame
├── docker_sim.py           # DockerSimulator (чистый Python)
├── docker_reference.py     # Данные справочника Docker
│
├── linux_trainer.py        # LinuxTrainerGame
├── linux_reference.py      # Данные справочника Linux
│
├── powershell_trainer.py   # PowerShellTrainerGame
├── powershell_reference.py # Данные справочника PowerShell
│
├── vim_trainer.py          # VimTrainerGame
├── vim_engine.py           # VimEngine (чистый Python)
├── vim_reference.py        # Данные справочника Vim
├── vim_course.py           # COURSE_MODULES (10 модулей), MODULES/lessons
├── vim_course_a1.py        # LESSONS_A: 24 базовых уроков + экзамен
├── vim_course_a2.py        # LESSONS_A: продолжение
├── vim_course_a3.py        # LESSONS_A: завершение
├── vim_cheatsheet.py       # 180+ клавиш (vim.rtorr.com)
│
├── terminal_sim.py         # FakeTerminalSimulator (Linux/PowerShell)
│
├── screen.py               # LoungeScreen (сетка карточек)
├── help_texts/
│   ├── docker_trainer.json
│   ├── linux_trainer.json
│   ├── powershell_trainer.json
│   └── vim_trainer.json
```

---

## Узлы graphify (разделы)

| Узел | Файл | Описание |
|------|------|----------|
| `trainer_docker` | `docs/graphify/sections/trainer_docker.md` | Тренажёр Docker (Док-станция) |
| `trainer_linux` | `docs/graphify/sections/trainer_linux.md` | Тренажёр Linux (Bash терминал) |
| `trainer_powershell` | `docs/graphify/sections/trainer_powershell.md` | Тренажёр PowerShell |
| `trainer_vim` | `docs/graphify/sections/trainer_vim.md` | Тренажёр Vim |
| `ship_lounge-vim` | `docs/graphify/sections/ship_lounge-vim.md` | VIM тренажёр (детальная карта файлов) |

---

## Не проверено / требует уточнения

- Точный формат `sandbox_state` для каждого симулятора (структура `to_dict()`)
- Детали `check` функций миссий (логика в *_trainer.py)
- Полный набор команд, поддерживаемых `FakeTerminalSimulator` (много веток `if cmd.startswith`)
- Наличие/отсутствие анимаций/звуков при выполнении команд
- Точная эмуляция объектного конвейера в PowerShell (какие свойства доступны)
- Формат `docker-compose.yml` парсера в `docker_sim.py`