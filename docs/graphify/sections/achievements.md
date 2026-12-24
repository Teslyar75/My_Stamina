# achievements — достижения

> Commit reference: `f162de9` + ветка `agent/claude/module-integration` (version 3.9.38)
> Составлено по исходникам; граф `graph.json` этой веткой не обновлялся.

## Summary
Один каталог на десктоп и сайт: печать, чтение, постоянство, звания и пять языков.
Решает сервер; без сети десктоп показывает новое сразу и сверяет при связи.

## Files
| Путь | Роль | Ключевые имена |
|----|------|-----------------|
| stamina/achievements.py | правила и подсчёт; побайтно тот же, что в вебе | rules, check, Tally, view |
| stamina/pilot_achievements.py | файл пилота, факты с диска, обмен | feed, update, grant, exchange, Watcher |
| stamina/achievements_page.py | экран и сетка карточек | AchievementsScreen, grid |
| stamina/journal.py | передаёт каждое занятие в счётчики, отправляет полученное | _append, Sender |
| stamina/pilot_stats.py | доска почёта берёт общий список | — |

## Entry Points
- Меню пилота → «Достижения»; бортжурнал → «☆ ДОСТИЖЕНИЯ»; «Языки» → «ЖУРНАЛ»
- Данные — `pilots/<id>/achievements.json`

## Правила
- Ключ общий (`cpm_200`) или с языком (`de:known_100`).
- Полученное не отбирается; из двух дат берётся более ранняя; пустая дата — «получено раньше».
- «Уровень пройден» выдаёт «Путь», «Свой текст» — программа: сервер этого не видит и помечает «device».
- Рода в английском нет, поэтому нет и достижения.

## Testing
- `tests/test_achievements.py`, `tests/test_achievements_ui.py`, `tests/test_journal.py`

## Web Version Parallels
| Десктоп | Веб | Сверка |
|----|----|----|
| achievements.py | backend/app/achievements.py | совпало: один файл, проверяет тест веба |
| pilot_achievements.py | backend/app/api_achievements.py | совпало; факты сервер берёт из своих таблиц |
| achievements_page.py | frontend/src/achievements/ | в вебе ещё общий рейтинг по желанию и «Скачать мои данные» |
