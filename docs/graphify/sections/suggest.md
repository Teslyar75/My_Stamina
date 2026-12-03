# suggest — Подсказчики для пульта набора
> Карта по commit 2fe2496 (My_Stamina 3.9.26)
## Что это
Модуль чистой логики подсказок: «что дописать», когда пилот набрал часть слова или фразы. Здесь только алгоритм — словарь слов и фраз с частотами, Suggester, который выдает варианты (Suggestion). Как показать подсказку и как принять (Tab, стрелки, Esc) решает пульт набора `stamina/prompt_box.py`. Подсказки локальные — ничего не уходит в сеть.

## Файлы десктопа
| Путь | Роль | Ключевые классы/функции | Строк |
|------|------|-------------------------|-------|
| `stamina/suggest.py` | Логика подсказок: Dictionary, Suggester, словари, фразы | `Suggestion`, `Dictionary`, `Suggester`, `words_of()`, `phrases_of()`, `match_case()`, `best()`, `suggestions()`, `_word_hints()`, `_phrase_hints()`, `_match_phrases()`, `_next_after()`, `dictionary_from()` | 233 |
| `stamina/i18n.py` | i18n обертка `t()` | `t` |

## Точки входа
Используется пультом набора (prompt_box.py) и тренажёрами через импорт `from stamina.suggest import ...`:
- `Dictionary(words)` — класс для хранения слов и фраз с частотами
- `Suggester(dictionary, min_prefix, limit, phrase_limit)` — генератор подсказок
- `Suggestion.kind`, `Suggestion.tail`, `Suggestion.label` — структура подсказки
- `Suggester.suggestions(text, cursor)` — основной вход: фразы потом слова
- `Suggester.best(text, cursor)` — лучшая подсказка
- `words_of(text)` — слова текста в порядке появления
- `phrases_of(text, max_words)` — куски фраз 2..max_words слов
- `match_case(prefix, candidate)` — сохранение регистра пилота

## Поведение
- **Dictionary**: хранение пар `word/phrase → count` (Counter). Добавление слов через `add_word()`, текста через `add_text()` (разбор на слова и фразы). Обрезка (`trim()`) когда словарь растёт выше лимита.
- **Suggester**: генерация подсказок для текста до курсора. Сначала фразы (`_phrase_hints`), потом слова (`_word_hints`).
- **Фразы**: подсказкиcontinuing контекстом предыдущих слов («найди сращ» → «ивания слов»). Учитывает контекст из 1–3 предыдущих слов.
- **Слова**: подсказка следующего слова, начинающегося с префикса («пр» → «проверить»). Сортировка: частота (−count, алфавит).
- **Регистр**: `match_case(prefix, candidate)` — если первая букваprefix заглавная, то и candidate — заглавная.
- **Логика**: `_next_after(context)` — чем чаще всего продолжается context в фразах словара («проверь» → «тесты»).

## Тексты и i18n
Внутренние строки (без `_t()` оберток):
- `WORD_RE = re.compile(r"[\w\u0400-\u04FF][\w\u0400-\u04FF'\u2019\-]*...")` — regex слов
- `SENT_SPLIT = re.compile(r"[.!?…\n;•]+")` — разбиение на предложения
- `MIN_WORD = 2`, `MAX_PHRASE = 4`, `DEFAULT_LIMIT = 6`, `DEFAULT_MIN_PREFIX = 2`
- `"word"` / `"phrase"` — kind подсказки
- `"fраз"` — русская форма (в поле label)
- `Counter` — для подсчёта частот
- `" ".join(...)` — склейка слов в фразу

## Данные и ресурсы
- Словарь хранит: `self.words: Counter` (слова) и `self.phrases: Counter` (фразы)
- Лимиты: `min_word >= 2` (короткие предлоги/мусор не берём), `max_phrase <= 4` (максимум 4 слова в фразе), `limit <= 20000` (общий размер), `phrase_limit <= 3` (сколько фраз возвращать)
- Кэширование: словарь живет в памяти, можно сохранять/загружать из JSON
- Источники: `dictionary_from(texts)` — сбор из истории чата, журнала диктовки, тем
- Частотность: чем чаще слово/фраза набирали — тем выше она в подсказках

## Связи
- Интегрирован с `stamina/prompt_box.py` — Suggester вызывается из виджета prompt box при нажатии Tab
- Интегрирован с `stamina/missions.py` — словарь могут наполнять миссии
- Интегрирован с `stamina/text_processing.py` — `words_of()`, `phrases_of()` используются в модуле обработки текста
- Интегрирован с `stamina/zen_mode.py` — подсказки в дзен-режиме (Tab)
- Интегрирован с `stamina/languages/scanner.py` — подсказки в сканере языков

## Тесты
- `tests/test_suggest.py` — unit-тесты модуля suggest.py
- Покрытие: `Dictionary.__init__`, `add_word`, `add_text`, `add_many`, `size`, `trim`, `Dictionary.size`, `Suggester.__init__`, `suggestions`, `best`, `_word_hints`, `_phrase_hints`, `_match_phrases`, `_next_after`, `words_of`, `phrases_of`, `match_case`, `dictionary_from`
- Тесты проверяют работу с пустым словарем, добавлением слов/текстов, обрезкой, подсказками с префиксами, пападением регистра, генерацией фраз из контекста

## Веб-аналог
- В веб-репозитории `Wed_Star_Typing_Version` подсказки в `frontend/suggest/`
- Словарь слов веб-версии хранится в localStorage, а не в памяти Python
- Suggester логика переносится как класс с теми же методами (suggestions, best, dictionary)
- `Tab` в вебе использует `onKeyDown` + `shiftKey` для навигации по списку
- `phrases_of` веб-версии разбивает по предложениям по- другому (DOM API vs regex)
- `match_case` переносится как функция lowercase/uppercase первой буквы

## На что обратить внимание при порте
- Модуль полностью без Tk — легко переносится на веб
- Regex `WORD_RE` — учитывает Unicode (cirillic/latin), веб-версии адаптированы под DOM API
- `Counter` для частот — можно перенести в localStorage/IndexedDB для веба
- `MIN_WORD = 2` — десктопная настройка, веб может использовать другое значение
- `MAX_PHRASE = 4` — ограничение длины фraz, веб использует свою логику
- `phrase_limit <= 3` — сколько фраз возвращать, веб решает самим
- `dictionary_from(texts)` — сбор из истории, веб использует API чата или localStorage
- `SENT_SPLIT` — разбиение на предложения, веб использует собственные regex для DOM