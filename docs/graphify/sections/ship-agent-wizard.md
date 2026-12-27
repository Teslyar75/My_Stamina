# ship-agent-wizard — мастер «Заселить ИИ-агента»

> Commit reference: `16d23e0` + ветка `agent/claude/agent-onboarding` (27.12.2026)
> Составлено по исходникам; граф `graph.json` этой веткой не обновлялся.

## Summary
Новый пилот получает ИИ-агента без терминов: три варианта, одна главная кнопка на экране, проверка
ответа до заселения. Открывается после создания пилота (`welcome.py`, `LoginScreen.add`), по F4 в окне
входа и кнопкой в чате Ориона. «ПОЗЖЕ» закрывает мастер на любом шаге.

## Файлы

| Десктоп | Что делает | Веб |
|---|---|---|
| `stamina/agent_wizard.py` | Окно: `home` → `subscription`/`setup`, `online`/`keys`/`key_page` → `rights` → `done` | `frontend/src/orion/AgentWizard.tsx`, `agentWizardStore.ts` |
| `stamina/agent_cli.py` | Codex CLI, Claude Code, OpenCode: найти, установить, войти, спросить | нет: сайт не запускает программы пилота, ведёт к скачиванию |
| `stamina/openrouter_login.py` | Вход OpenRouter (OAuth PKCE), ключ → хранилище ОС | `openrouterLogin.ts`, ключ → localStorage пилота |
| `stamina/model_backup.py` | Модель не ответила → другая модель того же сервиса | `api_orion.py`: `backup_models`, `_ask_agent` |
| `stamina/character_dialog.py`, `orion.default_character` | Характер обычным текстом, три готовых | «Манеры агента» в `AgentsPage.tsx`, `default_manners` |
| `stamina/orion_guide.py`, `assets/orion_guide.json` | «Как это работает», 5 страниц | `OrionGuide.tsx`, `orionGuide.json` |
| `LoginScreen._pick_lang` | Язык интерфейса в окне входа, без перезапуска | `CockpitEntry.tsx` (`LANG_LIST`) |

## Поведение
- Вид агента `cli` с полем `cli`: `codex` или `claude`. Запрос идёт через stdin.
- Права: `level_for` берёт меньшее из прав прохода и прав агента. `crew` — без файлов (Codex — пустая
  папка и `read-only`), `observer` — чтение, `commander` — правка. Мастер даёт `commander` сразу: копия
  на компьютере пилота — его. Если задан код владельца (`owner_key`), мастер и карточка его спрашивают.
  `own_copy.py` отмечает изменённую копию, и автообновление её не перезаписывает.
- Порядок ответа: выбранная модель → до трёх других бесплатных → запасной агент (`ask_spares`).
  Платная модель на другую не меняется. После работы инструментов повтора нет. Два лимита подряд —
  лимит сервиса. Молчащую модель ждём 90 секунд, если есть замена.
- Лимит OpenCode виден только в журнале (`--print-logs`): без него программа молча повторяет запрос.
- Роль Ориона (`.opencode/agents/orion-*.md`) и документ характера получает каждый вид агента.

## Отличия веба
Подписка и правка программы — только на десктопе. FreeLLMAPI и Ollama недоступны: они на компьютере
пилота. Гид один раз предлагает заселить агента (`GuideEvents.tsx`, `agent_invite`).

## Тесты
`tests/test_agent_wizard.py`, `tests/test_model_backup.py`; веб — `agentWizard.test.ts`, `test_orion.py`.
