from stamina.languages.lesson_builder import load_verbs_pool

verbs = load_verbs_pool('A1')
print('Verbs for A1:', len(verbs))
if verbs:
    print('  First verb:', verbs[0].get('lemma'))

# Check all verbs levels
all_verbs = load_verbs_pool('A1') + load_verbs_pool('A2') + load_verbs_pool('B1') + load_verbs_pool('B2') + load_verbs_pool('C1') + load_verbs_pool('C2')
print('Total verbs loaded:', len(all_verbs))