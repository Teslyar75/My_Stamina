# CLI-тренажёры — Обзор

> Карта по commit 2fe2496 (My_Stamina 3.9.26)

## Что это
Набор терминальных тренажёров в лобби: Docker, Linux (Bash), PowerShell, Vim. Все основаны на общем базовом классе `GameShell`. Каждый тренажёр имеет симулятор команд, миссии с проверкой, справочник F2 и песочницу. Прогресс сохраняется в `lounge.json` под ключами `docker_trainer`, `linux_trainer`, `powershell_trainer`, `vim_trainer`.

## Файлы десктопа
| Путь | Роль | Ключевые классы/функции | Строк |
|----|------|-------------------------|-------|
| `stamina/lounge/base.py` | Базовый класс для всех CLI-игр | `GameShell`, `tick_ms()`, `redraw()`, `on_key()`, `start()`, `stop()` | ~300 |
| `stamina/lounge/store.py` | Сохранение прогресса | `LoungeStore`, `load()`, `save()`, `save_progress()` | ~150 |
| `stamina/lounge/screen.py` | Лобби с сеткой карточек | `LoungeScreen`, `build_trainer_cards()`, `mission_count` | ~250 |
| `stamina/lounge/ref_list.py` | Прокручиваемый список (общий) | `_ScrollList` | ~80 |
| `stamina/lounge/docker_ref_panel.py` | Панель справочника F2 (Docker/Linux/PowerShell) | `DockerReferencePanel` | ~400 |
| `stamina/lounge/vim_ref_panel.py` | Панель справочника F2 (Vim) | `VimReferencePanel` | ~200 |
| `stamina/lounge/terminal_sim.py` | Симулятор терминала | `FakeTerminalSimulator` | ~350 |
| `stamina/lounge/docker_sim.py` | Симулятор Docker CLI | `DockerSimulator` | ~500 |
| `stamina/lounge/vim_engine.py` | Симулятор Vim | `VimEngine` | ~400 |

## Точки входа
- `stamina/screen.py:LoungeScreen` — сетка 3×2, карточка «Docker», «BASH ТЕРМИНАЛ», «СИСТЕМНЫЙ ИНТЕРФЕЙС», «VIM ТРЕНАЖЁР»
- Клик → `LoungeScreen._start_trainer()` → конкретный `GameShell`
- Хоткий: `Ctrl+1…N` для зоны

## Поведение
- **UI**: Canvas с терминалом (прокрутка колесом), строка ввода (3 строки), подсказка, кнопка F2, галочка «Песочница»
- **Ввод**: печать символов → команда, `Enter` → выполнить, `↑/↓` → история
- **Автодополнение**: `Tab` из справочника + хардкодный список
- **F2**: открыть/закрыть справочник с темами, командами, теорией
- **F1**: справка по клавишам
- **Esc**: пауза (если игра окончена)
- **Песочница**: после определённой миссии — свободный режим без проверки

## Тексты и i18n
- Файлы: `stamina/help_texts/docker_trainer.json`, `linux_trainer.json`, `powershell_trainer.json`, `vim_trainer.json`
- Ключи: `ДОК-СТАНЦИЯ`, `BASH ТЕРМИНАЛ`, `СИСТЕМНЫЙ ИНТЕРФЕЙС`, `VIM ТРЕНАЖЁР`, `УЧЕБНИК F2`, `ПЕСОЧНИЦА · без миссий`, `Миссия {0}/{1}`, `XP: {0}`
- Локализации: ru, uk, en, de, es, fr, it

## Данные и ресурсы
- Прогресс: `%APPDATA%\Stamina\lounge.json` → `{docker_trainer, linux_trainer, powershell_trainer, vim_trainer}`
- Состояние симулятора: сохраняется в `sandbox_state` внутри ключа
- Команды справочника: JSON в `*_reference.py`

## Связи
| Откуда | Куда | Тип связи |
|--------|------|-----------|
| `lounge_screen` | `trainer_cli-overview` | Карточки → конкретные тренажёры |
| `docker_sim` | `docker_trainer` | Симулятор Docker |
| `terminal_sim` | `linux_trainer`, `powershell_trainer` | Общий симулятор терминала |
| `vim_engine` | `vim_trainer` | Симулятор Vim |
| `docker_ref_panel` | `docker_trainer`, `linux_trainer`, `powershell_trainer` | Общая панель F2 |
| `vim_ref_panel` | `vim_trainer` | Специфичная панель F2 |
| `store` | `lounge.json` | Сохранение прогресса |

## Тесты
- `tests/test_docker_sim.py` — 48 тестов симулятора
- `tests/test_docker_trainer_input.py` — ввод, клавиши, Backspace, миссии
- `tests/test_terminal_trainers.py` — Linux + PowerShell
- `tests/test_vim_trainer.py` — VIM: уроки, справка, честность

## Веб-аналог
- `D:\tmp\stw-graphify/frontend/` — экраны `linux_trainer`, `powershell_trainer`, `docker_screen`
- Статус: частично (core loop перенесён, но UI-виджеты отличаются)
- Не хватает: drag & drop файлов, сложных сцен обработки команд

## На что обратить внимание при порте
- Симуляторы чисто на Python (без Tk) — легко портировать на WASM/JS
- Панель F2 использует `_ScrollList` — нужно адаптировать под виртуальный скролл
- История команд (`↑/↓`) требует локального хранилища или Redux
- Автодополнение Tab берёт команды из JSON-данных справочника