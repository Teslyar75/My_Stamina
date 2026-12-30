# lang-mobile-module — «Мобильный модуль» и обмен прогрессом

> Commit reference: `4fb4104` + ветка `agent/claude/module-integration` (version 3.9.38)
> Составлено по исходникам; граф `graph.json` этой веткой не обновлялся.

## Summary
Плавающая панель раздела «Языки» с веб-сборкой New_MyLingoStar. Модуль входит тем же
пилотом, берёт тему и язык программы, прогресс ходит в обе стороны через сервер :8000.
Подробно: [INTEGRATION.md](../../mobile-module/INTEGRATION.md).

Экраны модуля: «Сегодня», «Путь», «Наборы» (с книгами и чтением вслух), «Задания» (у учителя — группы, срез и отчёты), «Профиль» (с «Курсами рядом»).
Сборка — New_MyLingoStar `59ab411` (26.12.2026).

## Files
| Путь | Роль | Ключевые классы |
|----|------|-----------------|
| stamina/mobile_module/panel.py | панель, выбор адреса, запуск сервера | MobileModulePanel, start_backend |
| stamina/mobile_module/webview_host.py | WebView2 внутри Tk, очередь сообщений | EmbeddedBrowser |
| stamina/mobile_module/bridge.py | протокол v1: вход, тема, язык, сигнал о прогрессе | Bridge, parse |
| stamina/mobile_module/service.py | билет, сеть, копии, запись | SyncService, issue_ticket, backup_pilot |
| stamina/mobile_module/sync.py | правила слияния без Tk и сети | merge_lang, merge_stats |
| stamina/mobile_module/account.py | аккаунт: адрес сервера, вход паролем или кодом, токен в хранилище ОС | clean_url, sign_in, sign_in_by_code, link, unlink |
| stamina/mobile_module/account_dialog.py | окно «Аккаунт» | AccountDialog, open_dialog |
| stamina/journal.py | журнал занятий: файл пилота, фоновая отправка | add, add_run, history, flush, Sender |
| stamina/mobile_module/bundle/ | сборка модуля (одинаковая с вебом) | — |

## Entry Points
- «Языки» → кнопка «Мобильный модуль» (выбор языка и шапка каждого языка) → `MobileModulePanel`
- «Настройки» → «Экипаж» → «Аккаунт и сервер» → `AccountDialog`. Без аккаунта обмен идёт с
  сервером этого компьютера по билету, с аккаунтом — с выбранным сервером по токену.
- Файлы пилота: `server.json` (адрес, ник, позывной; токена там нет), `web_ticket.json`, `web_sync.json`, `backups/web-sync/`,
  `journal.jsonl` (ждёт отправки), `journal.json`

## Navigation
Панель открыта → обмен → модуль сообщает `ready` → программа шлёт `context` и `ticket` →
модуль сообщает `progress` → обмен → панель закрыта → последний обмен.

## Testing
- `tests/test_module_sync.py`, `tests/test_module_bridge.py`, `tests/test_mobile_module_bundle.py`,
  `tests/test_journal.py`, `tests/test_account.py`

## Web Version Parallels
- `frontend/src/mobileModule/` (MobileModuleWidget, moduleBridge, useModuleBridge),
  `backend/app/api_integration.py`, `backend/app/desktop_sync.py`
- Аккаунт: `backend/app/api_accounts.py`, `frontend/src/account/`
- Журнал занятий: `backend/app/study_log.py`, `backend/app/api_journal.py`,
  `frontend/src/journal/StudyLine.tsx`
- Отличия: в вебе билет не нужен (общая cookie сайта); тема и язык применяются сразу,
  без перезапуска и вопроса.

## Сборка и «Все приложения» (30.12.2026)

- Сборку делает `build-module.sh <папка>` в New_MyLingoStar. Результат один и тот же здесь (`bundle/`), на сайте (`frontend/public/mobile-module`) и в ядре GO. Файлы из `node_modules` он кладёт в `assets/libs`: иначе шрифт значков теряют `.gitignore` и Go.
- «Профиль» → «Все приложения» и «Поделиться» видны и внутри программы. Окна общие для пяти приложений: `shared/star` в My_Lab_Star_GO, раскладывает `shared/sync.sh`. Код программы для компьютера — `desktop.json`.
