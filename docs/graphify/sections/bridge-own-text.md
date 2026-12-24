# bridge-own-text — Свой текст: предложения из карточек и язык перевода

> Карта по ветке `agent/claude/module-integration` (основа — master 4fb4104)

## Файлы десктопа

| Путь | Роль |
|---|---|
| `stamina/screens.py` | экран «Свой текст»: кнопка «ИЗ КАРТОЧЕК СЛОВ», `_open_cards`, `_cards_text` |
| `stamina/english/typing_cards.py` | источники слов, выбор предложений, память «предложение → язык и перевод» (`cargo_cards.json`) |
| `stamina/english/typing_cards_dialog.py` | окно выбора |
| `stamina/english/glossing.py` | перевод слов и предложений на язык интерфейса |
| `stamina/bridge.py`, `stamina/translator.py` | перевод под набором: `Segments(known=…)`, `Translator.put_many` |

## Поведение

- Источники: «Изучаемые» («Не знаю» + проверка систем + снятое со склада), «Не знаю», «Проверка систем»,
  «Склад карточек», «Знаю» и отсеки пилота. Порядок: по частоте, у проверки — по сроку.
- На слово 1, 2, 3 или 5 предложений; на странице 10, 20, 50 или 100; повторы убраны.
- «Заменить текст» или «Добавить в конец». Каждое предложение — отдельная строка с точкой на конце.
- Под набором — перевод из карточки, сеть не нужна. Текст считается карточным, если из карточек
  не меньше половины строк. Для неанглийских карточек «Не оставлять срощенные слова» не применяется.
- Язык перевода — язык интерфейса. Источник — русский перевод словаря, запасной — английский. Если пилот
  учит язык интерфейса, остаётся исходный перевод. Свой перевод пилота не меняется.
- Переводится только показанное на экране; результат хранится в `cache/glosses.json`. При отказе сети пауза
  растёт от 2 до 60 секунд.

## Веб-аналог

| Десктоп | Веб | Сверка |
|---|---|---|
| `typing_cards.py` | `backend/app/api_typing_cards.py`, `frontend/src/cargo/cardSentences.ts` | совпало; память — в браузере, 1500 предложений вместо 3000 |
| `typing_cards_dialog.py` | `frontend/src/cargo/CardSentencesModal.tsx` | совпало |
| `glossing.py` | `backend/app/localize.py`, `frontend/src/i18n/lazyTr.tsx` | кэш общий для всех пилотов, в таблице `translations` |
| `Segments(known=…)` | `frontend/src/bridge/uplinkSegments.ts` | совпало |

## Тесты

`tests/test_typing_cards.py`, `tests/test_glossing.py`; веб — `test_typing_cards.py`, `test_localize.py`,
`cardSentences.test.tsx`, `lazyTr.test.tsx`.
