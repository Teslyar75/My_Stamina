from stamina.languages.plugins.de import GermanPlugin

plugin = GermanPlugin()
vocab = plugin.load_vocab()
print('Total words in vocab:', len(vocab._words))
# Check A1 words
a1_words = [w for w in vocab._words.values() if w.cefr_level == 'A1']
print('A1 words in vocab:', len(a1_words))
# Check topics
topics = {}
for w in a1_words:
    t = w.topic_id
    topics[t] = topics.get(t, 0) + 1
for t, c in sorted(topics.items(), key=lambda x: -x[1]):
    print(f'  {t}: {c}')