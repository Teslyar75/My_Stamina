# ship-lounge-terminal — Терминальные тренажёры (Linux/PowerShell)
> Карта по commit 2fe2496 (My_Stamina 3.9.26)
## Что это
Два симулятора terminal-тренажёров (Linux и PowerShell) с фейковым выводом команд, учебными миссиями и фейковым терминалом. Игрок вводит команды, симулятор отвечает «боевым» выводом: правами файлов, владельцем, списком процессов, переменными окружения, crontab и логами. Конвейеры (`|`) и цепочки (`&&`, `||`) работают по-настоящему: вывод слева уходит в команду справа.

## Файлы десктопа
| Путь | Роль | Ключевые классы/функции | Строк |
|---|---|---|---|
| `stamina/lounge/terminal_sim.py` | Фейковый симулятор: FILE_CONTENTS, `&&`/`||`/`|`, права/владелец, cron, env vars | `FILE_CONTENTS` dict (6 файлов), `SimTerminal`, `process_command`, `isprintable` | 200 |
| `stamina/lounge/linux_trainer.py` | Linux тренажёр: 12+misiones, F2 учебник, sandbox, Backspace editing | `LinuxTrainer`, `LEVELS` (12+песочница), `_on_key`, missions (rights, archives, pipelines, cron, journalctl, ssh) | 600 |
| `stamina/lounge/linux_reference.py` | Linux справочник: темы с commands, theory, examples, `theory` field | `LEVELS`, `topics()`, `theory` (3 тезиса per тема), `blurb` per тема | 300 |
| `stamina/lounge/powershell_trainer.py` | PowerShell тренажёр: 13+misiones, sandbox, pipeline, Where-Object, JSON, порт | `PowerShellTrainer`, `LEVELS` (13+песочница), missions (pipeline, WOM, Measure-Object, JSON, порт) | 600 |
| `stamina/lounge/powershell_reference.py` | PowerShell справочник: темы с theory/blurb, конвейерная логика | `LEVELS`, topics с `theory` (3 тезиса), `blurb`, `PANEL_TITLE` | 300 |

## Точки входа
Открываются из лобби через кнопку «Терминальный тренажёр» или F2 внутри игры. `LinuxTrainer`/`PowerShellTrainer` создаются → `_build()` → `_fill_topics()` → список команд с кнопками. F2 переключает справочную панель. Ввод команды передаётся в `process_command()` → `sim_terminal()` → проверка `isprintable` → сборка вывода из `FILE_CONTENTS` или симулированной логики.

## Поведение
- Linux: 12 основных миссий + песочница. Команды: `ls`, `chmod`, `sudo`, `crontab`, `ssh`, `journalctl`, конвейеры (`|`), цепочки (`&&`)
- PowerShell: 13 основных миссий + песочница. Команды: конвейер (`|`), `Where-Object`, `Measure-Object`, фильтры, JSON, `docker port`, `pushd/popd`
- Backspace в тренажёре: если включена галка `backspace_edits` — стирает текст в поле ввода; если выключена — глобальное поведение не меняется
- `isprintable` фильтр: пробел, `-`, `/`, `:` набираются normally, служебные клавиши отсекаются
- Sandy box mode (песочница): отключает проверку миссий, команды можно тестировать сколько угодно
- Mиссии завершаются вводом точной команды из списка ожидаемых
- XP начисляется за завершение миссий, один раз на урок

## Тексты и i18n
- Ключи в `stamina/i18n/*.json` (7 локалей): `ЛАБОРАТОРИЯ`, `LINUX · CEFR · ГЛАГОЛЫ · ИЗ КНИГИ`, `POWERSHELL · CEFR · ГЛАГОЛЫ · ИЗ КНИГИ`, `ДОК-СТАНЦИЯ`, `BASH ТЕРМИНАЛ`, `{0} · миссий: {1}`, приветствия тренажёров
- Внутренние строки: `_t("УЧЕБНИК LINUX")`, `_t("УЧЕБНИК POWERSHELL")`, `_t("ДОК-СТАНЦИЯ")`, `_t("{0} · миссий: {1}")`
- Help texts: `help_texts/linux_trainer.json` (12 миссий), `help_texts/powershell_trainer.json` (13 миссий)
- Подписи интерфейса переведены: 12 ключей в 7 языках

## Данные и ресурсы
- `FILE_CONTENTS` в `terminal_sim.py`: `/var/log/syslog`, `/var/log/auth.log`, `/var/log/app.log`, `/etc/os-release`, `/etc/hostname`, `/home/orion/.bashrc`
- Миссии Linux: права/владелец (`chmod`/`sudo`), архивы (`tar`), конвейеры (`|`), cron (`crontab -l`), `journalctl`, `ssh`
- Миссии PowerShell: конвейер (`|`), `Where-Object`, `Measure-Object`, JSON-фильтры, работа с портами, `pushd`/`popd`
- `stamina/lounge/help_texts/` — JSON с описанием шагов каждого урока
- `store.py` — сохранение прогресса миссий под ключом `docker_trainer` (также используется линксом для терминальных)

## Веб-аналог
В `D:\tmp\stw-graphify` веб-версия имеет похожую структуру: `linux_trainer` и `powershell_trainer` экраны с теми же миссиями. Web-версия использует другой рендерер вывода (не Tk), но та же схема `FILE_CONTENTS` и симуляция команд. Панель F2 переносится через общий `ref_list` виджет.

## На что обратить внимание при порте
- `isprintable` фильтр: пробел и `-`, `/`, `:` должны набираться, иначе тесты ввода проваливаются
- Конвейеры (`|`) и цепочки (`&&`, `||`) оцениваются как «вывод левой команды идёт в правую» — важно для тестов
- Backspace behavior зависит от галаки `backspace_edits` в store — при переносе проверять, не сломалась ли логика ввода
- Sandy box mode: при переносе на веб сохранять возможность тестировать команды без проверки миссий
- 12/13 миссий Linux/PowerShell имеют уникальные команды — не комбинировать с другими уровнями

---
*Автоматически сгенерировано на основе кода stamina/lounge/ (25 файлов, ~13 тыс. строк)*