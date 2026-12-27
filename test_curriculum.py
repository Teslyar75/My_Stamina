from stamina.languages.lesson_builder import build_level_curriculum
from stamina.languages.plugins.de import GermanPlugin

plugin = GermanPlugin()
vocab = plugin.load_vocab()

print('Building A1 curriculum...')
curriculum = build_level_curriculum(plugin, vocab, 'A1')
print('Curriculum built!')
print('Level:', curriculum.level)
print('Title:', curriculum.title)
print('Lessons:', len(curriculum.lessons))
for lesson in curriculum.lessons[:5]:
    print(f'  Lesson {lesson.index}: {lesson.title}')
    for block in lesson.blocks:
        print(f'    {block.kind}: {len(block.items)} items')

# Test verbs
from stamina.languages.lesson_builder import load_verbs_pool
verbs = load_verbs_pool('A1')
print('Verbs for A1:', len(verbs))
if verbs:
    print('  First verb:', verbs[0].get('lemma'))