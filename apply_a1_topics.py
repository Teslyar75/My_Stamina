"""Применить topic_id к vocab_a1.json на основе эвристик."""
import json
from pathlib import Path
from stamina.languages.plugins.de.a1_topics import A1_TOPICS, TOPIC_RULES, DEFAULT_TOPIC

VOCAB_PATH = Path(__file__).parent / "stamina" / "languages" / "plugins" / "de" / "vocab_a1.json"
BACKUP_PATH = Path(__file__).parent / "stamina" / "languages" / "plugins" / "de" / "vocab_a1.json.backup"

# Загрузить оригинал
data = json.loads(VOCAB_PATH.read_text(encoding="utf-8"))
words = data.get("words", [])

# Подготовка правил: скомпилировать списки лемм в множества для быстрого поиска
lemma_rules = []
pos_rules = []
for topic_id, keywords in TOPIC_RULES:
    lemmas = {k.lower() for k in keywords if not k.startswith("pos:")}
    pos_tags = {k.replace("pos:", "").lower() for k in keywords if k.startswith("pos:")}
    if lemmas:
        lemma_rules.append((topic_id, lemmas))
    if pos_tags:
        pos_rules.append((topic_id, pos_tags))

def assign_topic(word_obj: dict) -> str:
    lemma = word_obj.get("lemma", "").lower()
    pos = word_obj.get("pos", "").lower()

    # 1. Проверка по леммам
    for topic_id, lemmas in lemma_rules:
        if lemma in lemmas:
            return topic_id

    # 2. Проверка по POS
    for topic_id, pos_tags in pos_rules:
        if pos in pos_tags:
            return topic_id

    # 3. Эвристика по POS
    if pos in ("noun",):
        return "lex_nouns"
    elif pos in ("verb",):
        return "lex_verbs"
    elif pos in ("adj", "adjective"):
        return "lex_adj"
    elif pos in ("adv", "adverb"):
        return "lex_adv"
    elif pos in ("pron", "det", "conj", "prep", "art", "part", "num"):
        return "lex_function"

    return DEFAULT_TOPIC

# Применить
updated = 0
for word in words:
    topic = assign_topic(word)
    word["topic_id"] = topic
    updated += 1

# Сохранить бэкап
VOCAB_PATH.rename(BACKUP_PATH)

# Записать обновлённый
data["words"] = words
VOCAB_PATH.write_text(json.dumps(data, ensure_ascii=False, indent=2), encoding="utf-8")

print(f"Обновлено слов: {updated}")
print(f"Бэкап сохранён: {BACKUP_PATH}")

# Статистика по темам
from collections import Counter
cnt = Counter(w["topic_id"] for w in words)
for topic, count in cnt.most_common():
    name = A1_TOPICS.get(topic, topic)
    print(f"  {topic} ({name}): {count}")