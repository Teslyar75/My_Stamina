# Тренажёр Docker (Док-станция)

**Идентификатор узла:** `trainer_docker`  
**Путь в коде:** `stamina/lounge/docker_trainer.py`  
**Базовый класс:** `GameShell` (`stamina/lounge/base.py`)  
**Симулятор:** `docker_sim.py` (чистый Python, без Tk)  
**Справочник:** `docker_reference.py` + `docker_ref_panel.py` (панель F2)  
**Тесты:** `tests/test_docker_trainer_input.py`, `tests/test_docker_sim.py`  
**Прогресс:** хранится в `store` под ключом `docker_trainer`

---

## Назначение

Интерактивный тренажёр командной строки **Docker** для обучения работе с контейнерами, образами, томами, сетями и docker-compose. Реализован как последовательность из 13 миссий (9 базовых + 4 добавленные позже) с встроенным справочником (F2), режимом песочницы и сохранением состояния симулятора.

---

## Архитектура

```
docker_trainer.py  →  DockerTrainerGame (GameShell)
    ├── docker_sim.py         — чистый симулятор Docker CLI
    ├── docker_reference.py   — данные справочника: 11 тем, 103 команды
    └── docker_ref_panel.py   — UI панели F2 (общая для Docker/Linux/PowerShell)
```

**Наследование:** `DockerTrainerGame` наследует `GameShell` → `tk.Frame`.  
**Игровой цикл:** `tick_ms() = 100`, `tick()` пустой.  
**Рендеринг:** полный перерисовка в `redraw()` на Canvas.

---

## Симулятор Docker (`docker_sim.py`)

**Класс:** `DockerSimulator` — чистый Python, без зависимостей от Tk.

### Состояние
```python
images: dict[str, Image]        # образы: id, tags, size, created
containers: dict[str, Container] # контейнеры: id, name, image, status, ports, volumes, network, env, cmd
networks: dict[str, Network]    # сети: bridge, host, none, custom
volumes: dict[str, Volume]      # тома: name, driver, mountpoint
```

### Поддерживаемые команды
| Команда | Описание |
|---------|----------|
| `docker pull <image>[:tag]` | загрузка образа |
| `docker images` / `docker image ls` | список образов |
| `docker run [opts] <image> [cmd]` | запуск контейнера |
| `docker ps` / `docker ps -a` | список контейнеров |
| `docker start/stop/restart <name|id>` | управление жизненным циклом |
| `docker rm <name|id>` | удаление контейнера |
| `docker rmi <image>` | удаление образа |
| `docker logs <name|id>` | логи контейнера |
| `docker exec -it <name|id> <cmd>` | выполнение в запущенном |
| `docker port <name|id>` | проброшенные порты |
| `docker inspect <name|id>` | детали (JSON-подобный вывод) |
| `docker build -t <tag> <path>` | сборка образа (упрощённо) |
| `docker volume create/ls/rm` | управление томами |
| `docker network create/ls/rm/connect/disconnect` | управление сетями |
| `docker compose up/down/ps/logs` | docker-compose (упрощённый парсер YAML) |
| `docker system prune` | очистка неиспользуемых ресурсов |

### Особенности реализации
- **Парсер аргументов `docker run`** — обрабатывает `-d`, `-p`, `-v`, `-e`, `--name`, `--network`, `--rm`, `-it`, `--entrypoint`
- **Detached режим (`-d`)** — контейнер сразу в статусе `running`, вывод — только ID
- **Ошибки:** дубликаты имён/портов, неизвестные образы, несуществующие контейнеры/тома/сети
- **Compose-сервисы** — парсинг минимального `docker-compose.yml` (services, image, ports, volumes, environment, depends_on)
- **Сериализация:** `to_dict()` / `from_dict()` — полное сохранение состояния для песочницы

### API
```python
sim = DockerSimulator()
out, code = sim.execute("docker run -d -p 8080:80 nginx")
# out — строки вывода, code — 0 (успех) или 1 (ошибка)

sim.to_dict() -> dict      # для сохранения
DockerSimulator.from_dict(data) -> DockerSimulator  # восстановление
```

---

## Миссии (13 штук)

| № | ID | Название | Ключевые команды | XP |
|---|-----|----------|------------------|----|
| 1 | `mission_1` | Первые шаги | `docker pull`, `docker images` | 50 |
| 2 | `mission_2` | Запуск контейнера | `docker run -d -p`, `docker ps` | 50 |
| 3 | `mission_3` | Логи и остановка | `docker logs`, `docker stop`, `docker rm` | 50 |
| 4 | `mission_4` | Порты и inspect | `docker port`, `docker inspect` | 40 |
| 5 | `mission_5` | Тома | `docker volume create`, `docker run -v` | 50 |
| 6 | `mission_6` | Сети | `docker network create`, `docker run --network` | 50 |
| 7 | `mission_7` | Сборка образа | `docker build -t`, `docker run` | 60 |
| 8 | `mission_8` | Docker Compose | `docker compose up`, `docker compose ps` | 60 |
| 9 | `mission_9` | Том для данных БД | `docker volume create`, `docker run -v` (postgres) | 50 |
| 10 | `mission_10` | Переменные окружения | `docker run -e`, `docker inspect` | 40 |
| 11 | `mission_11` | Порт контейнера | `docker port`, `docker run -p` | 30 |
| 12 | `mission_12` | Сборка с тегом | `docker build -t`, `docker images` | 40 |
| 13 | `mission_13` | Compose down | `docker compose down`, `docker ps -a` | 40 |
| 14 | `sandbox` | Свободный полёт | любые команды | 30 |

**Прогрессия:** линейная, следующая миссия открывается после успешной проверки текущей.  
**Проверка миссии:** функция `check(sim, output) -> bool` анализирует состояние симулятора и вывод.  
**Песочница:** разблокируется после миссии 13 (галочка «Песочница · без миссий»). В песочнице миссии не проверяются, состояние симулятора сохраняется между сессиями.

---

## Справочник (F2) — `docker_reference.py` + `docker_ref_panel.py`

**Структура:** 11 тем → команды в теме → карточка команды.

### Темы (11)
1. **Образы** — pull, images, rmi, build, tag, history
2. **Контейнеры: запуск** — run, create, start, stop, restart, rm, wait
3. **Контейнеры: инспекция** — ps, logs, inspect, top, stats, port, exec, attach, cp
4. **Тома** — volume create/ls/rm/inspect/prune, bind mounts
5. **Сети** — network create/ls/rm/inspect/connect/disconnect/prune
6. **Docker Compose** — compose up/down/ps/logs/build/pull/push/config
7. **Сборка образов** — build, commit, tag, push, save, load, import, export
8. **Очистка** — system prune, image prune, container prune, volume prune, network prune, builder prune
9. **Отладка** (добавлена позже) — events, diff, export, save, load, history
10. **Данные и переменные** (добавлена позже) — env-file, config, secret, volume drivers
11. **Реестры** — login, logout, search, manifest, trust

### Поля команды
```python
{
    "cmd": "docker run -d -p 8080:80 nginx",
    "desc": "запуск в фоне с пробросом порта",
    "example": "docker run -d -p 8080:80 myapp",
    "sim": True,     # True — работает в симуляторе; False — только в настоящем Docker
}
```

**Пометка `sim`:** зелёным в UI отмечены команды, реализованные в `DockerSimulator`; остальные — «только в настоящем Docker».

### UI панели (`docker_ref_panel.py`)
- **Левая колонка:** список тем (`_ScrollList`)
- **Центральная колонка:** команды выбранной темы с поиском + **теория темы** (`blurb` + 3 тезиса `theory`)
- **Правая колонка:** карточка команды (cmd, desc, example, статус sim, кнопки **«→ В СТРОКУ»** / **«▶ ВЫПОЛНИТЬ»**)
- **Клавиши:** `F2` — открыть/закрыть, `Esc` — закрыть, `F2` в игре — toggle

---

## Игровой интерфейс (`docker_trainer.py`)

### Элементы экрана
1. **Заголовок** — название миссии
2. **Терминал** — область вывода с прокруткой (колесиком мыши, ▲/▼)
3. **Строка ввода** — 3 строки моноширинный шрифт 14px, поддерживает перенос строк
4. **Подсказка** — цель текущей миссии
5. **Панель инструментов** (tools_row):
   - Кнопка **«УЧЕБНИК F2»** — открыть `docker_ref_panel`
   - Галочка **«Песочница · без миссий»**
6. **Строка статуса** — «Миссия X/Y», «XP: N», индикатор «ПЕСОЧНИЦА», точки прогресса миссий

### Управление
| Клавиша | Действие |
|---------|----------|
| Печатаемые символы | Ввод в командную строку (через `event.char`) |
| `Enter` | Выполнить команду |
| `↑/↓` | История команд |
| `Tab` | Автодополнение (из справочника + список популярных) |
| `Backspace` | Удаление символа (если включена галка Backspace в настройках лобби) |
| `F1` | Справка по клавишам |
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

**Ключ в store:** `docker_trainer`
```json
{
  "completed": [0, 1, 2, ...],        // индексы пройденных миссий
  "current_mission": 3,                // индекс текущей
  "score": 450,                        // общее XP
  "sandbox_state": { ... }             // полное состояние DockerSimulator (если песочница)
}
```

---

## Тесты

| Файл | Покрытие |
|------|----------|
| `tests/test_docker_sim.py` | 48 unit-тестов симулятора: образы, контейнеры, порты, тома, сети, compose, build, prune, сериализация, ошибки |
| `tests/test_docker_trainer_input.py` | Ввод символов, служебные клавиши, Backspace, store, миссии, учебник, панель, песочница |

---

## Особенности реализации

1. **Симулятор полностью изолирован** — `docker_sim.py` не зависит от Tk, тестируется отдельно.
2. **Единый UI справочника** — `docker_ref_panel.py` используется и в Linux, и в PowerShell тренажёрах.
3. **Полноценная песочница** — состояние симулятора (образы, контейнеры, тома, сети) сохраняется и восстанавливается между сессиями.
4. **Автодополнение Tab** — берёт команды из справочника + хардкодный список популярных флагов/аргументов.
5. **Миссия 1 проверяет по образу `ship/radio`** — исправлено (раньше сравнивали с несуществующим «ship_radio»).

---

## Связи с другими узлами

| Узел | Связь |
|------|-------|
| `trainer_linux` | Общий базовый класс `GameShell`, общая панель F2 (`docker_ref_panel`), схема миссий/песочницы, `FakeTerminalSimulator` |
| `trainer_powershell` | То же |
| `trainer_vim` | Общий `GameShell`, общая панель F2 (наследует паттерн), схема миссий/песочницы |
| `lounge_screen` | Карточка «Док-станция» в сетке 3×2 «Отдыха» |
| `store` | Сохранение прогресса между сессиями |
| `help_texts/docker_trainer.json` | Текст справки F1 (миссии, приветствие, клавиши) |

---

## Файлы (для веб-порта)

| Файл | Роль |
|------|------|
| `stamina/lounge/docker_trainer.py` | Основной класс игры, UI, логика миссий |
| `stamina/lounge/docker_sim.py` | Чистый симулятор Docker CLI (порт на WASM/JS возможен) |
| `stamina/lounge/docker_reference.py` | Данные справочника (JSON-совместимы) |
| `stamina/lounge/docker_ref_panel.py` | UI панели справочника (Tk-specific, общий для 3 тренажёров) |
| `stamina/lounge/base.py` | Базовый `GameShell` (общий для всех терминальных тренажёров) |
| `stamina/lounge/ref_list.py` | Общий компонент прокручиваемого списка |
| `stamina/lounge/terminal_sim.py` | `FakeTerminalSimulator` (используется Linux/PowerShell) |
| `tests/test_docker_sim.py` | Эталон поведения симулятора для веб-версии |
| `tests/test_docker_trainer_input.py` | Эталон поведения UI для веб-версии |

---

## Не проверено / требует уточнения

- Точный формат `docker-compose.yml` парсера в `docker_sim.py` (подмножество YAML)
- Детали `check` функций каждой миссии (логика в `docker_trainer.py`)
- Поддержка `docker build` — что именно эмулируется (Dockerfile парсится частично)
- Наличие/отсутствие анимаций при выполнении команд