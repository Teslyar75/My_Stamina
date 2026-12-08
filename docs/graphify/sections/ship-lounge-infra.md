# ship-lounge-infra — Инфраструктура отсека
> Карта по commit 2fe2496 (My_Stamina 3.9.26)
## Что это
Общие утилиты отсека: хранение рекордов per-pilot, базовый游戏-обёртка, help overlay, scrollable списки и игровой экран/сетка. Эти файлы используются всеми другими отсеками (игрami, тренажёрами) как слой абстракции.

## Файлы десктопа
| Путь | Роль | Ключевые классы/функции | Строк |
|---|---|---|---|
| `stamina/lounge/store.py` | Рекорды per-pilot: `lounge.json` под `%APPDATA%\Stamina\pilots\<id>\`, retirement старого общего файла | `_retire_shared()`, `_path()`, `load()`, `save()` (не показано, но используется везде), `LEGACY_NAME`, `LEGACY_RENAMED` | 80 |
| `stamina/lounge/base.py` | Базовый_game wrapper: HUD header, score, pause, exit to lobby, GameShell класс | `GameShell`, `game_id`, `title`, `set_hint()`, `pause()`, `exit_to_lobby()`, HUD с score | 200 |
| `stamina/lounge/help_overlay.py` | Help overlay: три секции (цель/шаги, смысл, интерфейс), показывается F1/«?», пауза во время открытия | `HelpOverlay`, `show()`, `hide()`, три текстовые блоки, `pause_while_open` | 120 |
| `stamina/lounge/ref_list.py` | Общий scrollable список для учебных панелей: canvas с scrollbar, используется VIM/Docker/Linux/PowerShell | `_ScrollList`, `ScrollFrame`, пере scrolling, bindings `<Configure>`, `<Mousewheel>` | 130 |
| `stamina/lounge/screen.py` | Экран лобби/отсека: грид выборки игр, предпросмотр, фокус, wheel bindings, `LoungeScreen` | `LoungeScreen`, `grid_selection()`, `_on_key`, wheel bindings,focus handling | 250 |

## Точки входа
- `LoungeScreen` (из `__init__.py`) создаёт_grid_selection с кнопками для всех отсеков: VIM, Терминал, Docker, игры, Терраформер и др.
- При клике на отсек создаётся соответствующий класс игры (`TetrisGame`, `LinuxTrainer`, `DockerTrainer` и др.) и добавляется на холст.
- `HelpOverlay` показывается по F1 или кнопке `«?»` — приостанавливает игру, рисует три секции текста.
- `store.py` иницируется при первом обращении, `_retire_shared()` вызывается при каждом `_path()` — миграция старого `lounge.json` в per-pilot папку.

## Поведение
- **Store**:每个 pilot имеет свой `lounge.json`. Старый общий файл переименовывается в `lounge.json.shared-old` (один раз, без удаления). `active_dir()` возвращает путь к текущему пилоту.
- **GameShell**: базовый класс для всех игр. Содержит `game_id`, `title`, `set_hint()` для подсказок внизу экрана, `pause()` для паузы, `exit_to_lobby()` для возврата в меню. HUD показывает счёт/прогресс.
- **HelpOverlay**: при `F1` или `«?»` накладывается полупрозрачный фрейм с тремя блоками: «Цель», «Что делать», «Управление». При закрытии игра продолжается.
- **ref_list `_ScrollList`**: общий виджет прокручиваемого списка. Используется в `vim_ref_panel`, `docker_ref_panel`, `linux/reference` и других — везде одинаковый canvas с scrollbar, одинаковые binding'ы.

## Тексты и i18n
- Ключи в `stamina/i18n/*.json` (7 локалей): `{0} · миссий: {1}`, `ГОВОРИТЕ M` (микрофон), общие действия
- Внутренние строки: `_t("{0} · миссий: {1}")`, `_t("ГОВОРИТЕ M")`, `_t("← → двигать")`
- `store.py` ключи: `lounge.json` — не локализуется (имя файла), `shared-old` — тоже нет
- Help overlay тексты частично через `t()`, частично жестко зашиты (инструкции по управлению)

## Данные и ресурсы
- `store.py` путь: `%APPDATA%\Stamina\pilots\<id>\lounge.json`
- Legacy retirement: `%APPDATA%\Stamina\lounge.json` → `lounge.json.shared-old`
- `help_texts/__init__.py` — модульный init, делает `help_texts` пакет импортируемым; содержит реэкспорт данных из `docker_trainer.json`, `linux_trainer.json` и т.д.
- `_ScrollList` настройки: canvas размер, scrollbar, bindings `<Button-1>`, `<Mousewheel>`, `<Enter>`, `<Leave>`
- `LoungeScreen` геометрия: грид с кнопками,cada кнопка имеет `game_id` и текст_title
- `GameSP` HUD: `score`, `level`, `progress` шкала (разные игры имеют свои поля)

## Веб-аналог
В `D:\tmp\stw-graphify` веб-версия имеет аналогичную инфраструктуру: `store` использует `localStorage` под тем же ключом `lounge.json`, миграцияlegacy файла делается один раз при первом входе. `GameShell` аналог — `Screen` класс с `set_hint()`. `HelpOverlay` переносится как модальный диалог с тремя секциями. `_ScrollList` веб-версия использует `div` с `overflow: scroll` вместо canvas. `LoungeScreen` веб-версия имеет ту же_grid_selection но с веб-кнопками.

## На что обратить внимание при порте
- `store` миграция: при первом запуске веб-версии проверять наличие старого `lounge.json` и переименовывать, иначе рекорды всех пилотов будут смешаны
- `GameShell` HUD: поля score/level/progress различаются между играми, на вебе нужно обеспечивать гибкий шаблон хинта
- `HelpOverlay`: кнопка F1 должна работать во всех экранах, не ломать горячие клавиши игр (особенно VIM и терминальные тренажёры)
- `_ScrollList`: на вебе использовать `div` с `max-height` и `overflow: scroll`, сохранять ту же логику `<Enter>` навигации и `<Mousewheel>` прокрутки
- `LoungeScreen` грид: количество кнопок и их размер может отличаться на разных разрешениях, использовать responsive layout

---
*Автоматически сгенерировано на основе кода stamina/lounge/ (25 файлов, ~13 тыс. строк)*