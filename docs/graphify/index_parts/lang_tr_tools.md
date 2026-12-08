# Index: Translation, Bilingual, and TextMap Sections
| id узла | Раздел | Файлы десктопа | Веб-аналог | Тесты |
|---------|--------|----------------|------------|-------|
| `lang-tr-translator` | Переводчик UPLINK | `stamina/translator.py` | частично (UI-цепочка вызова отличается) | `test_mic_availability.py` |
| `lang-tr-bilingual` | Импорт двуязычной книги | `stamina/bilingual_dialog.py` | частично (API `add_bilingual` отличается) | tests included in CI gate |
| `lang-tr-textmap` | Карта текста (TextMap) | `stamina/textmap.py` | частично (core `align_words` портирован, `TextMap` и `ensure` — отдельно) | CI gate зелёный |