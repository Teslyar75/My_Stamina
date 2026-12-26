# homework — задания и кабинет учителя

> Commit reference: ветка `agent/claude/module-integration` (version 3.9.38)
> Составлено по исходникам; граф `graph.json` этой веткой не обновлялся.

## Summary
Задания выдаёт, проверяет и считает сервер. Десктоп показывает доску ученика и кабинет учителя,
а без сети даёт работать дальше: ответы ложатся в очередь и уходят, когда появится связь.

## Files
| Путь | Роль | Ключевые имена |
|----|------|-----------------|
| stamina/homework.py | копия заданий, очередь ответов, проверка на месте, фоновый обмен | tasks, put, flush, exchange, check, Watcher |
| stamina/homework_page.py | экран «ЗАДАНИЯ»: доска, выполнение, свои группы | Desk, Board, HomeworkScreen |
| stamina/teacher_page.py | кабинет учителя | Cabinet, parse_day |
| stamina/cockpit.py | экран `homework`, сообщение о новом задании | _new_homework |

## Entry Points
- Бортжурнал → «✎ ЗАДАНИЯ»; меню пилота → «Задания»
- Данные — `pilots/<id>/homework.json`, `homework_answers.jsonl`

## Правила
- Ответ сначала в файл, потом в сеть; `event_id` не даёт засчитать его дважды.
- Копия и очередь помнят аккаунт: на другой сервер они не уходят.
- Слова, предложения и глаголы проверяются и на месте; урок — только на сервере.
- Попытки по заданию в общий журнал пишет сервер: `journal.add` здесь не зовём, иначе они удвоятся.
- Срез (`kind: check`): один ответ на пункт, правильные ответы сервер до ответа не присылает (`exam`), итог — `result` в процентах.
- Вкладка «Учитель» видна, только если сервер подтвердил права.

## Testing
- `tests/test_homework.py`, `tests/test_homework_ui.py`

## Web Version Parallels
| Десктоп | Веб | Сверка |
|----|----|----|
| homework.check | backend/app/practice_check.py | те же правила для слова, предложения и глагола |
| homework_page.Board | frontend/src/teacher/TaskBoard.tsx, TaskRunner.tsx | совпало |
| teacher_page.Cabinet | frontend/src/teacher/TeacherCabinet.tsx | совпало, кроме писем: их настраивают на сайте |
