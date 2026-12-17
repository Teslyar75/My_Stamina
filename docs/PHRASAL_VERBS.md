# Фразовые глаголы

Единственный источник данных: `stamina/english/data/phrasal_verbs.json`.

- 20 базовых глаголов, 152 связки. 34 связки (give 9, look 7, take 10, come 8) — с карточек
  easy_english_academmy (`source: "easy_english_academmy"`), остальные — подборка Star Typing (`source: "star_typing"`).
- Формат: `{"version": 1, "verbs": [{"verb", "ru", "entries": [{"id", "phrase", "particles", "meaning_ru", "level", "examples": [{"en", "ru"}], "source"}]}]}`.

## Кто читает

| Клиент | Как |
| --- | --- |
| Десктоп | `stamina/english/phrasal.py` → вкладка `pages_phrasal.py` |
| Веб (Wed_Star_Typing_Version) | копия файла в `backend/app/data/english/` через `scripts/sync-english-data.sh`, маршрут `GET /api/english/phrasal-verbs[?verb=give]` |
| Мобильный (MyLingoStar) | только API веба, своей копии нет |

Правки данных — только здесь, затем `sync-english-data.sh` в вебе.

## Экран

```
[☰ ГЛАГОЛЫ]  ФРАЗОВЫЕ ГЛАГОЛЫ [⛶] · GIVE — давать
[поиск]  [ВСЕ A1 A2 B1 B2 C1 C2]
+ БАЗОВЫЕ ГЛАГОЛЫ (20) + give — давать · Связок: 9 +
| give · давать  9     | карточки: фраза (частицы цветом), CEFR, значение, EN/RU, 🔊 |
```

☰ сворачивает левый список, ⛶ — зенид (`stamina.zen_mode`), как у «Грамматики».
