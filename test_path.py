import json
from pathlib import Path

# Check the path used in lesson_builder
DATA_DIR = Path(__file__).resolve().parents[1].parents[1] / "english" / "data"
print('DATA_DIR from __file__:', DATA_DIR)
print('Exists:', DATA_DIR.exists())

freq_path = DATA_DIR / "verbs" / "frequent_1000.json"
print('freq_path:', freq_path)
print('freq_path exists:', freq_path.exists())