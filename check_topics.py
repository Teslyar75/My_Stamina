import sys
sys.path.insert(0, '.')

from stamina.languages.plugins.de import GermanPlugin

plugin = GermanPlugin()
vocab = plugin.load_vocab()

topics = {}
for w in vocab._words.values():
    t = getattr(w, 'topic_id', '') or 'NO_TOPIC'
    topics[t] = topics.get(t, 0) + 1

for t, count in sorted(topics.items(), key=lambda x: -x[1])[:50]:
    print(f'{t}: {count}')