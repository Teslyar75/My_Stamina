from stamina.languages.lesson_builder import split_into_lessons, load_verbs_pool, load_phrasal_pool, load_formation_pool
from stamina.languages.plugins.de import GermanPlugin

print('Testing imports...')
plugin = GermanPlugin()
vocab = plugin.load_vocab()
print('Vocab loaded')
words_a1 = vocab.get_slugs_by_cefr('A1')
print('A1 words:', len(words_a1))
# Get actual WordEntry objects
words_a1_entries = [vocab.get_word(slug) for slug in words_a1]
words_a1_entries = [w for w in words_a1_entries if w is not None]
drafts = split_into_lessons('A1', words_a1_entries)
print('A1 drafts:', len(drafts))
for d in drafts[:5]:
    print('  {} ({} words)'.format(d.title, len(d.words)))

verbs = load_verbs_pool('A1')
print('Verbs for A1:', len(verbs))
phrasal = load_phrasal_pool('A1')
print('Phrasal for A1:', len(phrasal))
formation = load_formation_pool('A1')
print('Formation for A1:', len(formation))

print('All tests passed!')