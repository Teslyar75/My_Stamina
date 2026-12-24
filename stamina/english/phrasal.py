"""Загрузчик и поисковик базы фразовых глаголов."""
import json
import os
from typing import TypedDict, List, Optional, Tuple

from . import glossing

class Example(TypedDict):
    en: str
    ru: str

class Entry(TypedDict):
    id: str
    phrase: str
    particles: List[str]
    meaning_ru: str
    level: str
    examples: List[Example]
    source: str

class VerbGroup(TypedDict):
    verb: str
    ru: str
    entries: List[Entry]

class PhrasalData(TypedDict):
    version: int
    title: str
    lang: str
    description: str
    verbs: List[VerbGroup]

class PhrasalDB:
    def __init__(self, data_path: str):
        self.data_path = data_path
        self._data: Optional[PhrasalData] = None
        self._flat_entries: List[Entry] = []
        self._verb_index: dict[str, List[Entry]] = {}

    def _load(self):
        if self._data is None:
            if os.path.exists(self.data_path):
                with open(self.data_path, 'r', encoding='utf-8') as f:
                    self._data = json.load(f)
                    for group in self._data['verbs']:
                        self._flat_entries.extend(group['entries'])
                        self._verb_index[group['verb']] = group['entries']
            else:
                self._data = {"version": 0, "title": "", "lang": "en", "description": "", "verbs": []}

    def search(self, query: str) -> List[Entry]:
        self._load()
        if not query:
            return self._flat_entries
        
        query = query.lower()
        results = []
        for entry in self._flat_entries:
            matched = False
            if query in entry['phrase'].lower():
                matched = True
            if any(query in p.lower() for p in entry.get('particles', [])):
                matched = True
            if any(query in ex['en'].lower() or query in ex['ru'].lower() for ex in entry.get('examples', [])):
                matched = True
            if not matched and query in entry['meaning_ru'].lower():
                matched = True
            if matched:
                results.append(entry)
        return results

    def get_all(self) -> List[Entry]:
        self._load()
        return self._flat_entries

    def verbs(self) -> List[Tuple[str, str, int]]:
        """Список базовых глаголов: (verb, ru, count) в порядке файла."""
        self._load()
        if self._data is None:
            return []
        return [(g['verb'], glossing.tr(g['ru']), len(g['entries'])) for g in self._data['verbs']]

    def by_verb(self, verb: str) -> List[Entry]:
        """Записи для конкретного базового глагола."""
        self._load()
        return self._verb_index.get(verb, [])
