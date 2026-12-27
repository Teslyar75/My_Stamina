from stamina.languages.core.json_vocab import load_vocab_file
from pathlib import Path

path = Path("D:/Star_Typing/stamina/languages/plugins/de/vocab_a1.json")
words = load_vocab_file(path)
print('Loaded from file:', len(words))
# Check topics
topics = {}
for w in words.values():
    t = w.topic_id
    topics[t] = topics.get(t, 0) + 1
for t, c in sorted(topics.items(), key=lambda x: -x[1]):
    print(f'  {t}: {c}')