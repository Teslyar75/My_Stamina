import json
from pathlib import Path

DATA_DIR = Path("D:/Star_Typing/stamina/english/data")

# Check frequent_1000
freq_path = DATA_DIR / "verbs" / "frequent_1000.json"
if freq_path.exists():
    with open(freq_path, encoding="utf-8") as f:
        data = json.load(f)
        print('frequent_1000 keys:', list(data.keys()))
        print('frequent_1000 verbs count:', len(data.get('verbs', [])))
        if data.get('verbs'):
            print('First verb keys:', list(data['verbs'][0].keys()))

# Check irregular
irr_path = DATA_DIR / "verbs" / "irregular.json"
if irr_path.exists():
    with open(irr_path, encoding="utf-8") as f:
        data = json.load(f)
        print('irregular keys:', list(data.keys()))
        print('irregular verbs count:', len(data.get('verbs', [])))