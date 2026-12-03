# Тренажёр PowerShell

**Идентификатор узла:** `trainer_powershell`  
**Путь в коде:** `stamina/lounge/powershell_trainer.py`  
**Базовый класс:** `GameShell` (`stamina/lounge/base.py`)  
**Симулятор:** `terminal_sim.py` → `FakeTerminalSimulator` (тот же, что у Linux)  
**Справочник:** `powershell_reference.py` + `docker_ref_panel.py` (панель F2, общая с Docker/Linux)  
**Тесты:** `tests/test_terminal_trainers.py`  
**Прогресс:** хранится в `store` под ключом `powershell_trainer`

---

## Назначение

Интерактивный тренажёр **Windows PowerShell** для обучения работе с объектным конвейером, управлению процессами/службами, файлами, сетью, модулями, JSON и системными настройками. Реализован как последовательность из 13 миссий + песочница с встроенным справочником (F2) и сохранением состояния симулятора.

---

## Архитектура

```
powershell_trainer.py  →  PowerShellTrainerGame (GameShell)
    ├── terminal_sim.py          — FakeTerminalSimulator (общий с Linux)
    ├── powershell_reference.py  — данные справочника: 8 тем, команды с теорией
    └── docker_ref_panel.py      — UI панели F2 (общая для Docker/Linux/PowerShell)
```

**Наследование:** `PowerShellTrainerGame` наследует `GameShell` → `tk.Frame`.  
**Игровой цикл:** `tick_ms() = 100`, `tick()` пустой.  
**Рендеринг:** полный перерисовка в `redraw()` на Canvas.

---

## Симулятор терминала (`terminal_sim.py` → `FakeTerminalSimulator`)

**Тот же класс, что и для Linux тренажёра.** Отличается только набор заготовленных ответов под PowerShell-синтаксис (объектный вывод, свойства `Name`, `Status`, `CPU`, `Id` и т.д.).

### Особенности
- **Объектный вывод** — команды возвращают структурированные данные (таблицы со свойствами)
- **Конвейеры (`|`)** — передают объекты, а не текст; `Where-Object`, `Sort-Object`, `Select-Object`, `Measure-Object` работают со свойствами объектов
- **Поддерживает `&&` и `;`** — последовательное выполнение
- **Сериализация:** `to_dict()` / `from_dict()` — сохранение состояния для песочницы

### Поддерживаемые команды (основные)
| Команда | Описание |
|---------|----------|
| `Get-Process` | список процессов с свойствами CPU, Id, Name |
| `Get-Service` | службы со статусом Running/Stopped |
| `Get-Content` | чтение файлов (`-Tail`, `-Head`) |
| `Get-ChildItem` | перечисление файлов (`-Filter`, `-Recurse`) |
| `Test-NetConnection` | проверка TCP порта (`TcpTestSucceeded`) |
| `Get-Command` | каталог команд с `CommandType` |
| `Stop-Process` / `Start-Process` | управление процессами по имени |
| `Get-Module` / `Get-PSVersion` | модули и версия PowerShell |
| `Where-Object` | фильтрация по свойству (`Status -eq Running`) |
| `Sort-Object` / `Select-Object` | сортировка и выборка |
| `Measure-Object` | подсчёт `Count`, `Sum`, `Average` |
| `ConvertTo-Json` / `ConvertFrom-Json` | работа с JSON |
| `Get-NetTCPConnection` | соединения с `OwningProcess` |

---

## Миссии (14 штук: 13 обучающих + песочница)

| № | ID | Название | Подзаголовок | Ключевая команда | XP |
|---|-----|----------|--------------|------------------|----|
| 1 | `mission_1` | Первые команды | Get-Process | `Get-Process` | 50 |
| 2 | `mission_2` | Службы и их состояние | Get-Service | `Get-Service` | 50 |
| 3 | `mission_3` | Файлы и содержимое | Get-Content, Get-ChildItem | `Get-Content -Path C:\ship\app.log -Tail 10` | 40 |
| 4 | `mission_4` | Сеть и доступность | Test-NetConnection | `Test-NetConnection -ComputerName localhost -Port 8080` | 50 |
| 5 | `mission_5` | Команды и справка | Get-Command | `Get-Command` | 30 |
| 6 | `mission_6` | Остановка и перезапуск | Stop-Process | `Stop-Process -Name pwsh` | 40 |
| 7 | `mission_7` | Модули и версии | Get-Module, Get-PSVersion | `Get-PSVersion` | 30 |
| 8 | `mission_8` | Конвейер | \| и Sort-Object | `Get-Process \| Sort-Object CPU -Descending \| Select-Object -First 3` | 60 |
| 9 | `mission_9` | Фильтр по свойству | Where-Object | `Get-Service \| Where-Object Status -eq Running` | 50 |
| 10 | `mission_10` | Подсчёт объектов | Measure-Object | `Get-Process \| Measure-Object -Property CPU -Sum` | 40 |
| 11 | `mission_11` | Файлы с фильтром | Get-ChildItem -Filter | `Get-ChildItem C:\ship -Filter *.log` | 40 |
| 12 | `mission_12` | Объекты в JSON | ConvertTo-Json | `Get-Service \| ConvertTo-Json -Depth 2` | 50 |
| 13 | `mission_13` | Кто занял порт | Get-NetTCPConnection | `Get-NetTCPConnection -LocalPort 8080` | 40 |
| 14 | `sandbox` | Свободный полёт | любые команды | — | 30 |

**Прогрессия:** линейная, следующая миссия открывается после успешной проверки текущей.  
**Проверка миссии:** функция `check(sim, output) -> bool` анализирует состояние симулятора и вывод. Особенность: проверка миссии 8 и 13 смотрит в `sim.calls` (историю вызовов).  
**Песочница:** разблокируется после миссии 13 (галочка «Песочница · без миссий»). В песочнице миссии не проверяются, состояние симулятора сохраняется между сессиями.

---

## Справочник (F2) — `powershell_reference.py` + `docker_ref_panel.py`

**Структура:** 8 тем → команды в теме → карточка команды.

### Темы (8)
1. **Базовые командлеты** — Get-Process, Get-Service, Get-Command, Get-Help, Get-Member, Get-Location, Set-Location, Get-ChildItem, Get-Item, Get-Content, Set-Content, Add-Content, Clear-Content
2. **Файловая система** — New-Item, Remove-Item, Copy-Item, Move-Item, Rename-Item, Join-Path, Split-Path, Test-Path, Resolve-Path, Get-ChildItem (подробнее), Get-Content (подробнее)
3. **Процессы и службы** — Start-Process, Stop-Process, Wait-Process, Get-Process (подробнее), Start-Service, Stop-Service, Restart-Service, Suspend-Service, Resume-Service, Get-Service (подробнее)
4. **Сеть** — Test-NetConnection, Get-NetTCPConnection, Resolve-DnsName, Invoke-WebRequest, Invoke-RestMethod, New-Object Net.Sockets.TcpClient
5. **Конвейер и объекты** — \|, Where-Object, ForEach-Object, Select-Object, Sort-Object, Group-Object, Measure-Object, Compare-Object, Tee-Object, Select-String
6. **Форматы данных** — ConvertTo-Json, ConvertFrom-Json, Export-Csv, Import-Csv, Export-Clixml, Import-Clixml, ConvertTo-Html, ConvertTo-Xml
7. **Система и окружение** — Get-Module, Import-Module, Remove-Module, Get-PSVersion, Get-ComputerInfo, Get-Date, Set-Date, Get-Variable, Set-Variable, Remove-Variable, Get-Environment, [Environment]::GetEnvironmentVariable
8. **Справка и обнаружение** — Get-Help, Get-Command, Get-Member, Get-Alias, Set-Alias, New-Alias, Export-Alias, Import-Alias, Show-Command, Update-Help, Save-Help

### Поля команды
```python
{
    "cmd": "Get-Process | Sort-Object CPU -Descending | Select-Object -First 3",
    "desc": "топ-3 процесса по CPU",
    "example": "Get-Process | Sort-Object CPU -Descending | Select-Object -First 3",
    "sim": True,     # True — работает в FakeTerminalSimulator
    "theory": [      # 3 тезиса теории для отображения в панели
        "Конвейер | передаёт объекты, не текст",
        "Sort-Object сортирует по свойству",
        "Select-Object -First N ограничивает вывод"
    ],
    "blurb": "Краткое описание темы для заголовка панели"
}
```

**Поля `theory` и `blurb`** — как в Linux справочнике, уникальны для терминальных тренажёров.

### UI панели (`docker_ref_panel.py` — общая)
- **Левая колонка:** список тем (`_ScrollList`)
- **Центральная колонка:** команды выбранной темы с поиском + **теория темы** (`blurb` + 3 тезиса `theory`)
- **Правая колонка:** карточка команды (cmd, desc, example, статус sim, кнопки **«→ В СТРОКУ»** / **«▶ ВЫПОЛНИТЬ»**)
- **Клавиши:** `F2` — открыть/закрыть, `Esc` — закрыть

---

## Игровой интерфейс (`powershell_trainer.py`)

### Элементы экрана
1. **Заголовок** — название миссии
2. **Терминал** — область вывода с прокруткой (колесиком мыши, ▲/▼ индикаторы)
3. **Строка ввода** — 3 строки моноширинный шрифт 14px, поддерживает перенос строк
4. **Подсказка** — цель текущей миссии (циановым цветом)
5. **Панель инструментов** (tools_row):
   - Кнопка **«УЧЕБНИК F2»** — открыть `docker_ref_panel` с `powershell_reference`
   - Галочка **«Песочница · без миссий»**
6. **Строка статуса** — «Миссия X/14», «XP: N», индикатор «ПЕСОЧНИЦА», точки прогресса миссий (14 точек)

### Управление
| Клавиша | Действие |
|---------|----------|
| Печатаемые символы | Ввод в командную строку (через `event.char`) |
| `Enter` | Выполнить команду |
| `↑/↓` | История команд |
| `Tab` | Автодополнение (из справочника + хардкодный список популярных команд/параметров PowerShell) |
| `Backspace` | Удаление символа (если включена галка Backspace в настройках лобби) |
| `F1` | Справка по клавишам (overlay) |
| `F2` | Открыть/закрыть справочник |
| `Esc` | Пауза / рестарт (если игра окончена) |
| `Ctrl+l` | Очистить терминал |
| `Ctrl+c` | Сбросить текущую строку ввода (`^C`) |
| Колесико мыши | Прокрутка вывода терминала |

### Настройка Backspace
- Глобальная настройка в `lounge.json → settings.backspace_edits` (по умолчанию `true`)
- В лобби: чекбокс «⌫ Backspace — стирать» в панели настроек
- Когда включено: Backspace стирает символ в командной строке
- Когда выключено: Backspace работает как глобальный «Назад» (выход в лобби)

---

## Сохранение прогресса

**Ключ в store:** `powershell_trainer`
```json
{
  "completed": [0, 1, 2, ...],        // индексы пройденных миссий
  "current_mission": 3,                // индекс текущей
  "score": 450,                        // общее XP
  "sandbox_state": { ... }             // полное состояние FakeTerminalSimulator (если песочница)
}
```

---

## Тесты

| Файл | Покрытие |
|------|----------|
| `tests/test_terminal_trainers.py` | Все миссии PowerShell проходятся своими командами, у каждой темы есть теория, панель показывает теорию выбранной темы, лобби считает миссии сам |

---

## Особенности реализации

1. **Общий симулятор с Linux** — `FakeTerminalSimulator` из `terminal_sim.py` используется обоими тренажёрами, различается только набор ответов.
2. **Объектный конвейер** — симулятор эмулирует передачу объектов по `|`: `Where-Object`, `Sort-Object`, `Select-Object`, `Measure-Object` работают со свойствами (`Name`, `Status`, `CPU`, `Id` и др.).
3. **Единый UI справочника** — `docker_ref_panel.py` используется и в Docker, и в Linux тренажёрах.
4. **Полноценная песочница** — состояние симулятора сохраняется и восстанавливается между сессиями.
5. **Автодополнение Tab** — берёт команды из справочника (`reference.completions()`) + хардкодный список популярных командлетов/параметров/флагов PowerShell.
6. **Миссии на русском** — все описания, подсказки, тексты миссий на русском без `_t()` (i18n-долг не растёт). Только подписи интерфейса переведены (12 ключей в 7 языках).

---

## Связи с другими узлами

| Узел | Связь |
|------|-------|
| `trainer_docker` | Общий базовый класс `GameShell`, общая панель F2 (`docker_ref_panel`), схема миссий/песочницы |
| `trainer_linux` | То же + общий `FakeTerminalSimulator` |
| `trainer_vim` | Общий `GameShell`, общая панель F2 (наследует паттерн), схема миссий/песочницы |
| `lounge_screen` | Карточка «СИСТЕМНЫЙ ИНТЕРФЕЙС» в сетке 3×2 «Отдыха» |
| `store` | Сохранение прогресса между сессиями |
| `help_texts/powershell_trainer.json` | Текст справки F1 (миссии, приветствие, клавиши) |

---

## Файлы (для веб-порта)

| Файл | Роль |
|------|------|
| `stamina/lounge/powershell_trainer.py` | Основной класс игры, UI, логика миссий |
| `stamina/lounge/terminal_sim.py` | `FakeTerminalSimulator` (чистый Python, порт на WASM/JS возможен) |
| `stamina/lounge/powershell_reference.py` | Данные справочника (JSON-совместимы, с `theory`/`blurb`) |
| `stamina/lounge/docker_ref_panel.py` | UI панели справочника (Tk-specific, общий для 3 тренажёров) |
| `stamina/lounge/base.py` | Базовый `GameShell` (общий для всех терминальных тренажёров) |
| `stamina/lounge/ref_list.py` | Общий компонент прокручиваемого списка |
| `tests/test_terminal_trainers.py` | Эталон поведения для веб-версии |

---

## Не проверено / требует уточнения

- Полный список команд, поддерживаемых `FakeTerminalSimulator` для PowerShell (в коде много `if cmd.startswith(...)` веток)
- Детали `check` функций каждой миссии (логика в `powershell_trainer.py`, некоторые смотрят в `sim.calls`)
- Формат сохраняемого `sandbox_state` (структура `FakeTerminalSimulator.to_dict()`)
- Точная эмуляция объектного конвейера: какие свойства объектов доступны для фильтрации/сортировки