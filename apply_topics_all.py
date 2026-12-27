"""Применить topic_id ко всем vocab файлам для немецкого языка."""
import json
from pathlib import Path
from stamina.languages.plugins.de.a1_topics import TOPIC_RULES, DEFAULT_TOPIC

# Компилируем правила один раз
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

    for topic_id, lemmas in lemma_rules:
        if lemma in lemmas:
            return topic_id

    for topic_id, pos_tags in pos_rules:
        if pos in pos_tags:
            return topic_id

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

# Обработать все файлы
vocab_dir = Path("stamina/languages/plugins/de")
for vocab_file in sorted(vocab_dir.glob("vocab_*.json")):
    print(f"Обрабатываем {vocab_file.name}...")
    data = json.loads(vocab_file.read_text(encoding="utf-8"))
    words = data.get("words", [])

    updated = 0
    for word in words:
        if "topic_id" not in word:
            word["topic_id"] = assign_topic(word)
            updated += 1

    vocab_file.write_text(json.dumps(data, ensure_ascii=False, indent=2), encoding="utf-8")
    print(f"  Обновлено {updated} слов")