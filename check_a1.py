import sys
sys.path.insert(0, '.')

from stamina.languages.plugins.de import GermanPlugin

plugin = GermanPlugin()
vocab = plugin.load_vocab()

# Check A1 words specifically
a1_slugs = vocab.get_slugs_by_cefr('A1')
print(f'A1 words: {len(a1_slugs)}')

for slug in a1_slugs[:10]:
    w = vocab.get_word(slug)
    if w:
        print(f'  {w.slug}: topic_id={getattr(w, "topic_id", "N/A")}, lemma={w.lemma}')