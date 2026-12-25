# Lounge: desktop → web сверка

Сверено по desktop commit `084520a` (3.9.32) и текущим исходникам веб-репозитория.
Карта описывает интерфейсы; «общая БД» отмечает фактический источник данных, а не желаемую архитектуру.

| id | Desktop: файлы и поведение | Web: текущие файлы/API | Отличие / данные |
|---|---|---|---|
| `ship-lounge-infra` | `stamina/lounge/screen.py`, `base.py`, `help_overlay.py`, `store.py`, `ref_list.py`; 3-колоночное прокручиваемое лобби, превью/рекорд/«Играть», Pause/Restart/Lobby/Help/Zen | `frontend/src/lounge/LoungePanel.tsx`, `GameShell.tsx`, `gameShell.css`; `backend/app/api_lounge.py` | Web-лобби теперь восемь карточек, desktop-порядок и внутреннюю прокрутку; Help/F1 и Zen/⛶ доступны. Рекорды идут через API БД с локальным fallback. |
| `ship-lounge-games` | `tetris.py`, `snake.py`, `breakout.py`; карточки идут Tetris, Snake, Breakout | `frontend/src/lounge/{TetrisGame,SnakeGame,BreakoutGame}.tsx`; `/api/lounge/scores` | Три игры есть; веб-лобби теперь совпадает с desktop по порядку карточек. |
| `ship_lounge-vim` | `vim_trainer.py`, `vim_engine.py`, `vim_reference.py`, `vim_ref_panel.py`; уроки, арена, песочница, F2 | `frontend/src/lounge/vim/{VimGame,VimTrainer}.tsx`, `GameShell.tsx`; `/api/lounge/trainers/vim/{lessons,references,progress}` | Уроки и справка читаются через общую content-БД; пауза сохраняет состояние урока, Help/Zen доступны. |
| `ship-lounge-docker` | `docker_trainer.py`, `docker_sim.py`, `docker_reference.py`, `docker_ref_panel.py`; миссии, терминал, песочница и справка | `frontend/src/lounge/TerminalTrainer.tsx`; `backend/app/api_lounge.py`, `backend/app/lounge_sim/` | Web использует BFF и БД для состояния/прогресса, но тексты миссий и справки пока загружаются из backend-модулей, не из `content_lessons`/`content_references`. |
| `ship-lounge-terminal` | `linux_trainer.py`, `powershell_trainer.py`, `terminal_sim.py`, справочники | `TerminalTrainer.tsx`; тот же API `/api/lounge/terminal/{kind}/…` | Общий экран вместо двух desktop-классов; Help/Zen controls добавлены. Тексты миссий/справки пока в backend-коде, прогресс симулятора — в БД. |
| `ship-lounge-terraformer` | `stamina/lounge/trainer.py`, `stamina/terraformer_strategy.py`, `stamina/terraformer_trainer.py`; карточка «Терраформер · Стратегия планеты» в лобби | `frontend/src/terraformer/{TerraformerPanel,TerraformerStrategy,isoEngine}.tsx`; `LoungePanel.tsx` запускает стратегию | Карточка Lounge добавлена; Help/Zen есть. Стратегия и её состояние/задания остаются отдельной web-реализацией, не общей content-БД. |

Порядок desktop-карточек: **Tetris → Snake → Breakout → Terraformer → VIM → Docker → Linux → PowerShell**.
Не переносить контент в React-константы: текущий VIM получает уроки/справку через API; для terminal и Terraformer миграция контента в общую БД остаётся отдельным пробелом.
