# lang-word-card — карточка слова: перевод и «Знаю / Не знаю»

> Сверено по ветке `agent/claude/word-sorting-panels` (от 3.9.55), 31.12.2026.

## Файлы

| Десктоп | Роль | Сайт | Сверка |
|---|---|---|---|
| `stamina/english/word_pick.py` | слово из текста → начальная форма → запись словаря | `frontend/src/words/lemma.ts`, `wordApi.ts` | совпало; те же правила в New_MyLingoStar `src/books/bookText.ts` |
| `stamina/word_card.py` `SortRow` | кнопки «✓ ЗНАЮ» и «✕ НЕ ЗНАЮ» | `frontend/src/words/WordPopup.tsx` | совпало |
| `stamina/word_card.py` `Holder`, `attach` | удержание слова 420 мс в отсеке языка | `frontend/src/words/useWordHold.tsx` | совпало |
| `stamina/word_card.py` `settle` | карточка целиком на экране | `placeCard` в `WordPopup.tsx` | совпало |
| `stamina/speedread/book_tools.py` `on_word` | карточка слова в «Книге», правая кнопка | `frontend/src/speedread/BookTools.tsx` `WordCard` | совпало |

## Поведение

- Отметка — `Progress.set_mark`: те же разделы, что «Наборы» и «Мобильный модуль», и они синхронизируются. Повторное нажатие возвращает слово в основной список.
- Сначала ищется само слово, затем начальная форма (только английский). Карточка пишет «Начальная форма: run».
- Слова нет в словаре языка — кнопки выключены. Похожее слово вместо него не берётся.
- Книга на языке, которого нет в отсеке «Языки» (русская, украинская), — без кнопок.
- В «Языках» перевод из словаря, нет его — UPLINK. Кнопки, поля ввода и плитки удержание не перехватывает.
- Правая кнопка в «Языках» — пометка для Ориона, как и раньше.
- Прогресс берётся в момент нажатия (`mobile_module.service._load`): открытый отсек и книга не затирают друг друга.
- Сайт: гость отмечает английские слова, для остальных языков нужен вход.

## Тесты

`tests/test_word_card.py`, `tests/test_book_tools.py`; сайт — `frontend/src/words/words.test.tsx`; GO — `TestLLProgressIsolation`.
