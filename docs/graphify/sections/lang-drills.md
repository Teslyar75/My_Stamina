# lang-drills — «Тренажёры»: диктант, род и артикль

> Commit reference: `186fe40` + ветка `agent/claude/module-integration` (version 3.9.38)
> Составлено по исходникам; граф `graph.json` этой веткой не обновлялся.

## Summary
Вкладка «ТРЕНАЖЁРЫ» отсека языков: карточки упражнений со словами выбранного уровня или урока «Пути».
«Диктант» — все пять языков, «Род и артикль» — немецкий, французский, испанский, итальянский.

## Files
| Путь | Роль | Ключевые имена |
|----|------|-----------------|
| stamina/languages/drills.py | задания, порядок, проверка по буквам, правила окончаний; побайтно тот же, что в вебе | session, check, check_gaps, answer, pick |
| stamina/languages/genders.json | род слов из совпавших словарей; побайтно тот же, источники и лицензии внутри | — |
| stamina/languages/drills_data.py | слова курса, запись прогресса, повторение, журнал | DrillCourse |
| stamina/languages/drills_page.py | экран вкладки | DrillsPage |
| stamina/english/screen.py | вкладка и ленивая сборка | _ensure_drills, open_drill |
| stamina/languages/path_page.py | кнопки «Тренажёры урока» | _draw_drills |

## Entry Points
- «Языки» → язык → «ТРЕНАЖЁРЫ»; «ПУТЬ» → урок → «Тренажёры урока»
- Записи — в `path.json` пилота: `<язык>:d:<хеш>` (диктант), `<язык>:a:<slug>` (род); уровень — `drill_level`

## Navigation
Enter — проверить и дальше · 1…5 — артикль · Esc — к списку · ⛶ — фокус.

## Правила
- Порядок захода: ошибки → начатые → новые → усвоенные. Диктант — 10 заданий, род — 20.
- Диктант зачтён от 80% букв; регистр и знаки не считаются, é, ü, ß считаются.
- Род усвоен после двух верных ответов подряд; ошибка ставит слово в конец списка.
- Слова без проверенного рода не показываются: род не угадываем.

## Testing
- `tests/test_drills.py`, `tests/test_drills_ui.py`, `tests/test_lang_nav_groups.py`

## Web Version Parallels
| Десктоп | Веб | Сверка |
|----|----|----|
| drills.py, genders.json | backend/app/ | совпало: одни файлы, проверяет `tests/test_drills.py` веба |
| drills_data.py | backend/app/api_drills.py | совпало; у веба ответы проверяет сервер |
| drills_page.py | frontend/src/languages/DrillsPage.tsx, drills.css | совпало |
| i18n/*.json | frontend/src/i18n/setup.ts (`drill_*`) | совпало |
