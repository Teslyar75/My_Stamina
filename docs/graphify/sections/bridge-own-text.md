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

- Окно всегда открывается на «Текущем уроке»: урок, на котором пилот стоит в «Пути» (`path_data.current_lesson`,
  место — `path_place` языка; ещё не заходил — первый непройденный). Берутся предложения слов, глаголов, фразовых
  глаголов и словообразования урока (`typing_cards.lesson_words`). Перешёл на другой урок — набор другой.
- Остальные источники: «Изучаемые» («Не знаю» + проверка систем + снятое со склада), «Не знаю», «Проверка систем»,
  «Склад карточек», «Знаю» и отсеки пилота. Порядок: по частоте, у проверки — по сроку.
- На слово 1, 2, 3 или 5 предложений; на странице 10, 20, 50 или 100; повторы убраны.
- «Заменить текст» или «Добавить в конец». Каждое предложение — отдельная строка с точкой на конце.
- Под набором — перевод из карточки, сеть не нужна. Текст считается карточным, если из карточек
  не меньше половины строк. Для неанглийских карточек «Не оставлять срощенные слова» не применяется.
- Язык перевода — язык интерфейса. Источник — русский перевод словаря, запасной — английский. Если пилот
  учит язык интерфейса, остаётся исходный перевод. Свой перевод пилота не меняется.
- Переводится только показанное на экране; результат хранится в `cache/glosses.json`. При отказе сети пауза
  растёт от 2 до 60 секунд.

## Место печати книги

- Набор из карточек разовый: `typing_cards.is_cards` → `Bridge.start(keep=False)`. `session.json`, `cargo*.txt` и
  библиотека не меняются, книга остаётся на борту с местом и оригиналом для перевода.
- Карточным набор считается, когда из карточек не меньше половины знаков: книга с дописанными предложениями — книга.
- Смена книги или своего текста: `Library.keep_typing_place` переносит место в `positions.typing` на полке.
  Текст набран до конца — `Library.finish_typing` ставит место в начало.
- Вернуться: «Продолжить с N%» в «Своём тексте» (и когда в поле другой текст), «Миссии», «Полка книг»
  («Набрано N%»), «Продолжить книгу» в отчёте после карточек.
- `Library._sync_index`: список перечитывается, если его изменил другой отсек.

## Веб-аналог

| Десктоп | Веб | Сверка |
|---|---|---|
| `typing_cards.py` | `backend/app/api_typing_cards.py`, `frontend/src/cargo/cardSentences.ts` | совпало; память — в браузере, 1500 предложений вместо 3000 |
| `path_data.current_lesson`, `lesson_words` | `api_typing_cards.py` `_lesson`, место из `pathApi.ts` `readPlace` | совпало; место в «Пути» у браузера и десктопа своё, между ними не переносится |
| `typing_cards_dialog.py` | `frontend/src/cargo/CardSentencesModal.tsx` | совпало |
| `glossing.py` | `backend/app/localize.py`, `frontend/src/i18n/lazyTr.tsx` | кэш общий для всех пилотов, в таблице `translations` |
| `is_cards`, `Bridge.start(keep=…)` | `cardSentences.ts` `isCardsText`, признак `cards` в `BridgeScreen.tsx` | совпало |
| `Library.keep_typing_place`, `positions.typing` | `processText.ts` `st_cargo_places`, `typingPlace` | место хранится в браузере, до 200 текстов; между устройствами не переносится |
| `ShelfPanel` «Набрано N%» | паспорт текста в `LibraryPanel.tsx`, строка «ПЕЧАТЬ» | отличается место показа |
| `Segments(known=…)` | `frontend/src/bridge/uplinkSegments.ts` | совпало |

## Тесты

`tests/test_typing_cards.py`, `tests/test_book_place.py`, `tests/test_glossing.py`; веб — `test_typing_cards.py`, `test_localize.py`,
`cardSentences.test.tsx`, `bookPlace.test.tsx`, `lazyTr.test.tsx`.
