# typing_docs — Фрагмент документации зоны набора
> Карта фрагмента по commit 2fe2496 (My_Stamina 3.9.26)
## Узлы документации

Фрагмент `typing_docs` охватывает зону «Документация» репозитория My_Stamina (десктопная версия 3.9.26). Всего 7 узлов, каждый описывает отдельный модуль или группу модулей zona files.

| ID узла | Файл/модуль | Описание |
|---------|-------------|----------|
| `docs-system` | `stamina/docs*.py` (13 файлов) | Модуль документов: .stdoc формат, сохранение, загрузка, списки, версии, экспорт в TXT/MD/HTML/DOCX/PDF, корзина, снимки. Связанные модули: docs_undo.py, docs_tools.py, docs_templates.py, docs_screen.py, docs_preview.py, docs_open.py, docs_import.py, docs_imgdrag.py, docs_hook.py, docs_format.py, docs_dialogs.py, docs_visual.py |
| `monkeytype` | `stamina/monkeytype.py` | Интеграция с Monkeytype: получение профиля по нику, результаты, кэширование locally, автосинхронизация, сводка статистики, формула уровня, average_pace, activity |
| `zen-mode` | `stamina/zen.py`, `stamina/zen_engine.py` | Дзен-режим (Ctrl+M): слепая печать, режим набора (time/words/custom/quote/zen), двойной Esc для выхода, цветовые схемы (serika dark/skin), шрифт Roboto Mono, метрики WPM/acc/raw, интеграция с Monkeytype |
| `text-processing` | `stamina/text_processing.py` | Адаптация текста для тренировки: нормализация, определение языка (цирриллица/латынь), разбиение на слова, фильтрация по клавишам, генерация миссий, упражнения по слабым клавишам, подсчёт XP и званий |
| `prompt-box` | `stamina/prompt_box.py` | Пульт набора в чате Oriana: multi-line поле ввода (3 строки), история last 20, кнопка «▶ Отправить», горячие клавиши (Tab/Ctrl+Enter/Esc), подсказки (Suggester), командная строка (Ctrl+Shift+P), мостовая панель навигации |
| `missions` | `stamina/missions.py` | Система миссий (уроки): 86 миссий (41 en + 45 ru), 8 рангов от Kaadet до Admiral Fleet, XP формула, генерация текста по клавишам, словари WORDS_EN/RU, detect_lang, repair-text по слабым клавишам |
| `suggest` | `stamina/suggest.py` | Подсказчики пульта: Dictionary с словами/фразами и частотами, Suggester который выдает варианты (Suggestion kind='phrase'|'word'), словари с частотами, match_case для регистра, phrases_of для continuation контекста |

## Связи между узлами
- `docs-system` ↔ `docs-schemes`: схема в документе — картинка с источником (`stamina/docs_scheme.py`, `stamina/scheme_*.py`)
- `docs-system` ↔ `monkeytype` ↔ `zen-mode`: обмен данными XP/уровень/статистика
- `text-processing` используется всеми тренажёрами: `vim_reference.py`, `terminal_sim.py`, `docker_trainer.py`, `languages/scanner.py`
- `prompt-box` ↔ `suggest`: Tab вызывает Suggester подсказки
- `missions` ↔ `text-processing`: `generate_mission_text()` берет слова из WORDS_EN/RU
- `suggest` ↔ `missions`: словарь наполняется из истории миссий
- `zen-mode` ↔ `monkeytype`: уровень, XP, personal bests из профиля Monkeytype

## Веб-аналоги
Все узлы имеют веб-аналоги в репозитории `Wed_Star_Typing_Version`, функционал переносится с учетом различий в платформе (веб использует `<textarea>`, localStorage вместо файлов, собственные системы подсказок вместо Suggester).

## На что обратить внимание при порте
- Модуль полностью без Tk (кроме zen-mode который heavily uses Tk — требует переработки для веба)
- Форматы файлов и кэширование отличаются между десктопом и вебом
- XP формула и звания уникальны для десктопной шкалы
- Regex для слов, определение языка и генерация текста адаптированы под каждый платформу