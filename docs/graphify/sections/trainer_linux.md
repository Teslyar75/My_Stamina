# Тренажёр Linux (Bash терминал)

**Идентификатор узла:** `trainer_linux`  
**Путь в коде:** `stamina/lounge/linux_trainer.py`  
**Базовый класс:** `GameShell` (`stamina/lounge/base.py`)  
**Симулятор:** `terminal_sim.py` → `FakeTerminalSimulator` (фейковый вывод)  
**Справочник:** `linux_reference.py` + `docker_ref_panel.py` (панель F2, общая с Docker/PowerShell)  
**Тесты:** `tests/test_terminal_trainers.py`, `tests/test_linux_compat.py`  
**Прогресс:** хранится в `store` под ключом `linux_trainer`

---

## Назначение

Интерактивный тренажёр командной строки **Linux (Bash)** для обучения базовой и продвинутой работе в терминале: навигация, файлы, процессы, сеть, systemd, права доступа, архивы, конвейеры, cron, journalctl, SSH. Реализован как последовательность из 12 миссий + песочница с встроенным справочником (F2) и сохранением состояния симулятора.

---

## Архитектура

```
linux_trainer.py  →  LinuxTrainerGame (GameShell)
    ├── terminal_sim.py       — FakeTerminalSimulator (фейковый вывод команд)
    ├── linux_reference.py    — данные справочника: 10 тем, команды с теорией
    └── docker_ref_panel.py   — UI панели F2 (общая для Docker/Linux/PowerShell)
```

**Наследование:** `LinuxTrainerGame` наследует `GameShell` → `tk.Frame`.  
**Игровой цикл:** `tick_ms() = 100`, `tick()` пустой.  
**Рендеринг:** полный перерисовка в `redraw()` на Canvas.

---

## Симулятор терминала (`terminal_sim.py` → `FakeTerminalSimulator`)

**Класс:** `FakeTerminalSimulator` — чистый Python, без зависимостей от Tk.

### Особенности
- **Не настоящий шелл** — возвращает заранее заготовленные выводы для известных команд
- **Поддерживает конвейеры (`|`)** — вывод левой команды реально передаётся в правую
- **Поддерживает `&&` и `;`** — последовательное выполнение
- **Состояние:** текущая директория, файловая система (упрощённая), процессы, службы, cron, journalctl, архивы, переменные окружения
- **Сериализация:** `to_dict()` / `from_dict()` — сохранение состояния для песочницы

### Поддерживаемые команды (основные)
| Команда | Описание |
|---------|----------|
| `pwd`, `whoami`, `id` | базовая информация |
| `ls`, `cd`, `cat` | навигация и чтение файлов |
| `find`, `grep` | поиск файлов и строк |
| `ps`, `kill` | процессы |
| `ss`, `ping`, `curl` | сеть |
| `systemctl` | управление службами |
| `chmod`, `chown` | права доступа |
| `tar`, `df`, `du` | архивы и диск |
| `grep \| wc -l` | конвейеры |
| `crontab` | планировщик |
| `journalctl` | журналы служб |
| `ssh` | удалённый доступ (эмуляция) |

### API
```python
sim = FakeTerminalSimulator()
out, code = sim.execute("cd /var/log && cat syslog")
# out — строки вывода, code — 0/1

sim.to_dict() -> dict
FakeTerminalSimulator.from_dict(data) -> FakeTerminalSimulator
```

---

## Миссии (13 штук: 12 обучающих + песочница)

| № | ID | Название | Подзаголовок | Ключевая команда | XP |
|---|-----|----------|--------------|------------------|----|
| 1 | `mission_1` | Первые шаги в Bash | pwd, whoami, id | `pwd`, `whoami`, `id` | 50 |
| 2 | `mission_2` | Файлы и каталоги | ls, cd, cat | `cd /var/log && cat syslog` | 50 |
| 3 | `mission_3` | Поиск и фильтрация | find, grep | `grep -i error /var/log/syslog` | 40 |
| 4 | `mission_4` | Процессы | ps, kill | `ps aux` | 40 |
| 5 | `mission_5` | Сеть | ss, ping, curl | `ss -tulpn` | 50 |
| 6 | `mission_6` | Службы systemd | systemctl | `systemctl status orion` | 50 |
| 7 | `mission_7` | Права доступа | chmod, chown | `chmod 640 /var/log/syslog` | 50 |
| 8 | `mission_8` | Архивы и место на диске | tar, df, du | `tar -czf /tmp/logs.tar.gz /var/log` | 50 |
| 9 | `mission_9` | Конвейеры | \| и wc | `grep -i error /var/log/syslog \| wc -l` | 50 |
| 10 | `mission_10` | Планировщик cron | crontab | `echo "0 3 * * * /usr/local/bin/backup.sh" \| crontab -` | 50 |
| 11 | `mission_11` | Журнал службы | journalctl | `journalctl -u orion -n 20 --no-pager` | 40 |
| 12 | `mission_12` | Удалённый узел | ssh | `ssh orion@10.0.0.5 uptime` | 40 |
| 13 | `sandbox` | Свободный полёт | любые команды | — | 30 |

**Прогрессия:** линейная, следующая миссия открывается после успешной проверки текущей.  
**Проверка миссии:** функция `check(sim, output) -> bool` анализирует состояние симулятора и вывод.  
**Песочница:** разблокируется после миссии 12 (галочка «Песочница · без миссий»). В песочнице миссии не проверяются, состояние симулятора сохраняется между сессиями.

---

## Справочник (F2) — `linux_reference.py` + `docker_ref_panel.py`

**Структура:** 10 тем → команды в теме → карточка команды.

### Темы (10)
1. **Базовые команды** — pwd, whoami, id, echo, date, cal, uptime, uname, hostname
2. **Навигация и файлы** — ls, cd, cat, head, tail, less, more, file, stat, tree
3. **Поиск** — find, locate, grep, rg, ack, which, whereis, type
4. **Процессы** — ps, top, htop, kill, pkill, killall, jobs, fg, bg, nohup
5. **Сеть** — ss, netstat, ping, curl, wget, nc, telnet, dig, host, ip, ifconfig
6. **Systemd** — systemctl, journalctl, service, chkconfig, update-rc.d
7. **Права и владельцы** — chmod, chown, chgrp, umask, stat, getfacl, setfacl, sudo, su, passwd
8. **Архивы и диск** — tar, gzip, gunzip, zip, unzip, df, du, lsblk, mount, umount, fdisk
9. **Конвейеры и перенаправление** — \|, >, >>, <, 2>, &>, tee, xargs, wc, sort, uniq, cut, awk, sed
10. **Автоматизация** — crontab, at, batch, systemd-timers, anacron, watch, timeout

### Поля команды
```python
{
    "cmd": "grep -i error /var/log/syslog",
    "desc": "поиск ошибок без учёта регистра",
    "example": "grep -i error /var/log/syslog",
    "sim": True,     # True — работает в FakeTerminalSimulator
    "theory": [      # 3 тезиса теории для отображения в панели
        "grep ищт строки в файлах или stdin",
        "-i игнорирует регистр",
        "вывод можно передать в конвейер"
    ],
    "blurb": "Краткое описание темы для заголовка панели"
}
```

**Поля `theory` и `blurb`** — уникальны для Linux/PowerShell справочников (в Docker справочнике только `blurb` у темы).

### UI панели (`docker_ref_panel.py` — общая)
- **Левая колонка:** список тем (`_ScrollList`)
- **Центральная колонка:** команды выбранной темы с поиском + **теория темы** (`blurb` + 3 тезиса `theory`)
- **Правая колонка:** карточка команды (cmd, desc, example, статус sim, кнопки **«→ В СТРОКУ»** / **«▶ ВЫПОЛНИТЬ»**)
- **Клавиши:** `F2` — открыть/закрыть, `Esc` — закрыть

---

## Игровой интерфейс (`linux_trainer.py`)

### Элементы экрана
1. **Заголовок** — название миссии
2. **Терминал** — область вывода с прокруткой (колесиком мыши, ▲/▼ индикаторы)
3. **Строка ввода** — 3 строки моноширинный шрифт 14px, поддерживает перенос строк
4. **Подсказка** — цель текущей миссии (циановым цветом)
5. **Панель инструментов** (tools_row):
   - Кнопка **«УЧЕБНИК F2»** — открыть `docker_ref_panel` с `linux_reference`
   - Галочка **«Песочница · без миссий»**
6. **Строка статуса** — «Миссия X/13», «XP: N», индикатор «ПЕСОЧНИЦА», точки прогресса миссий (13 точек)

### Управление
| Клавиша | Действие |
|---------|----------|
| Печатаемые символы | Ввод в командную строку (через `event.char`) |
| `Enter` | Выполнить команду |
| `↑/↓` | История команд |
| `Tab` | Автодополнение (из справочника + хардкодный список популярных команд/флагов) |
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

**Ключ в store:** `linux_trainer`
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
| `tests/test_terminal_trainers.py` | Все миссии Linux проходятся своими командами, у каждой темы есть теория, панель показывает теорию выбранной темы, лобби считает миссии сам |
| `tests/test_linux_compat.py` | Совместимость Linux-специфичных команд |

---

## Особенности реализации

1. **Фейковый симулятор** — `FakeTerminalSimulator` не запускает реальные процессы, возвращает заготовленные строки. Это делает тренажёр быстрым и безопасным.
2. **Конвейеры работают реально** — `|` передаёт вывод левой команды в правую внутри симулятора.
3. **Единый UI справочника** — `docker_ref_panel.py` используется и в Docker, и в PowerShell тренажёрах.
4. **Полноценная песочница** — состояние симулятора (файловая система, процессы, службы, cron) сохраняется и восстанавливается между сессиями.
5. **Автодополнение Tab** — берёт команды из справочника (`reference.completions()`) + хардкодный список популярных команд/флагов/аргументов.
6. **Миссии на русском** — все описания, подсказки, тексты миссий на русском без `_t()` (i18n-долг не растёт). Только подписи интерфейса переведены (12 ключей в 7 языках).

---

## Связи с другими узлами

| Узел | Связь |
|------|-------|
| `trainer_docker` | Общий базовый класс `GameShell`, общая панель F2 (`docker_ref_panel`), схема миссий/песочницы |
| `trainer_powershell` | То же + общий `FakeTerminalSimulator` |
| `trainer_vim` | Общий `GameShell`, общая панель F2 (наследует паттерн), схема миссий/песочницы |
| `lounge_screen` | Карточка «BASH ТЕРМИНАЛ» в сетке 3×2 «Отдыха» |
| `store` | Сохранение прогресса между сессиями |
| `help_texts/linux_trainer.json` | Текст справки F1 (миссии, приветствие, клавиши) |

---

## Файлы (для веб-порта)

| Файл | Роль |
|------|------|
| `stamina/lounge/linux_trainer.py` | Основной класс игры, UI, логика миссий |
| `stamina/lounge/terminal_sim.py` | `FakeTerminalSimulator` (чистый Python, порт на WASM/JS возможен) |
| `stamina/lounge/linux_reference.py` | Данные справочника (JSON-совместимы, с `theory`/`blurb`) |
| `stamina/lounge/docker_ref_panel.py` | UI панели справочника (Tk-specific, общий для 3 тренажёров) |
| `stamina/lounge/base.py` | Базовый `GameShell` (общий для всех терминальных тренажёров) |
| `stamina/lounge/ref_list.py` | Общий компонент прокручиваемого списка |
| `tests/test_terminal_trainers.py` | Эталон поведения для веб-версии |
| `tests/test_linux_compat.py` | Дополнительные проверки совместимости |

---

## Не проверено / требует уточнения

- Полный список команд, поддерживаемых `FakeTerminalSimulator` (в коде много `if cmd.startswith(...)` веток)
- Детали `check` функций каждой миссии (логика в `linux_trainer.py`)
- Формат сохраняемого `sandbox_state` (структура `FakeTerminalSimulator.to_dict()`)
- Наличие/отсутствие табуляции в выводе симулятора (для `ls -la` и др.)