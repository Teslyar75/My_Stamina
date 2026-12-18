"""Загрузчик данных раздела «Словообразование»."""
from __future__ import annotations

import json
import os
from typing import Any

DATA_PATH = os.path.join(os.path.dirname(__file__), "data", "word_formation.json")


class WordFormationDB:
    def __init__(self, data_path: str = DATA_PATH):
        self.data_path = data_path
        self._data: dict[str, Any] | None = None
        self._entries: list[dict[str, Any]] = []
        self._by_category: dict[str, list[dict[str, Any]]] = {}
        self._by_subkind: dict[tuple[str, str], list[dict[str, Any]]] = {}

    def _load(self) -> None:
        if self._data is not None:
            return
        if os.path.exists(self.data_path):
            with open(self.data_path, "r", encoding="utf-8") as f:
                self._data = json.load(f)
        else:
            self._data = {"version": 0, "title": "", "lang": "en", "categories": [], "entries": []}
        self._entries = list(self._data.get("entries") or [])
        self._by_category = {}
        self._by_subkind = {}
        for e in self._entries:
            cat = e.get("category") or "other"
            sub = e.get("subkind") or "other"
            self._by_category.setdefault(cat, []).append(e)
            self._by_subkind.setdefault((cat, sub), []).append(e)

    @property
    def categories(self) -> list[dict[str, Any]]:
        self._load()
        return list((self._data or {}).get("categories") or [])

    def all_entries(self) -> list[dict[str, Any]]:
        self._load()
        return list(self._entries)

    def by_category(self, category: str) -> list[dict[str, Any]]:
        self._load()
        return list(self._by_category.get(category, []))

    def subkinds(self, category: str) -> list[tuple[str, int]]:
        self._load()
        seen: dict[str, int] = {}
        for e in self._by_category.get(category, []):
            sub = e.get("subkind") or "other"
            seen[sub] = seen.get(sub, 0) + 1
        return list(seen.items())

    def by_subkind(self, category: str, subkind: str) -> list[dict[str, Any]]:
        self._load()
        return list(self._by_subkind.get((category, subkind), []))

    def search(self, query: str) -> list[dict[str, Any]]:
        self._load()
        q = (query or "").strip().lower()
        if not q:
            return list(self._entries)
        out = []
        for e in self._entries:
            hay = " ".join([
                str(e.get("base", "")),
                str(e.get("derived", "")),
                str(e.get("meaning_ru", "")),
                str(e.get("base_ru", "")),
                str(e.get("rule", "")),
                str(e.get("affix", "")),
                " ".join(e.get("family") or []),
                str(e.get("example_en", "")),
                str(e.get("example_ru", "")),
            ]).lower()
            if q in hay:
                out.append(e)
        return out
