# CLI-тренажёры — desktop → web сверка

Сверено по desktop commit `084520a` (3.9.32), 2026-12-16. Подробные узлы: [`ship-lounge-infra`](../sections/ship-lounge-infra.md), [`ship-lounge-docker`](../sections/ship-lounge-docker.md), [`ship-lounge-terminal`](../sections/ship-lounge-terminal.md), [`ship_lounge-vim`](../sections/ship_lounge-vim.md).

## Карточки desktop

`LoungeScreen.GAMES` задаёт восемь карточек в порядке: Tetris, Snake, Breakout, Terraformer, VIM, Docker, Linux, PowerShell. Три колонки и прокрутка; число миссий вычисляется из класса тренажёра, `sandbox` исключается. Все игры используют `GameShell`; конкретные дополнительные панели определяет каждый тренажёр.

| Тренажёр | Desktop entry | Web component/API | Источник содержимого веба на момент сверки |
|---|---|---|---|
| VIM | `vim_trainer.py` | `frontend/src/lounge/vim/VimTrainer.tsx`; `/api/lounge/trainers/vim/*` | `content_lessons` и `content_references` общей БД |
| Docker | `docker_trainer.py` | `frontend/src/lounge/TerminalTrainer.tsx`; `/api/lounge/terminal/docker/*` | Backend-модули; прогресс симулятора в БД |
| Linux | `linux_trainer.py` | `TerminalTrainer.tsx`; `/api/lounge/terminal/linux/*` | Backend-модули; прогресс симулятора в БД |
| PowerShell | `powershell_trainer.py` | `TerminalTrainer.tsx`; `/api/lounge/terminal/powershell/*` | Backend-модули; прогресс симулятора в БД |

Терминальные команды исполняются только симуляторами, не системным shell. Web-лобби теперь показывает восемь карточек в desktop-порядке; VIM pause/help/zen и terminal help/zen controls повторяют общую оболочку. До полного паритета контент Linux/Docker/PowerShell и Terraformer ещё нужно перевести на общие content-таблицы; не создавать его копии во frontend.
