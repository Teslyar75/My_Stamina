# -*- coding: utf-8 -*-
"""Тесты для раздела «Словообразование»."""
from __future__ import annotations

import json
from pathlib import Path

from stamina.english import word_formation


DATA = Path(__file__).resolve().parents[1] / "stamina" / "english" / "data" / "word_formation.json"


def test_word_formation_json_loads_and_has_categories():
    d = json.loads(DATA.read_text(encoding="utf-8"))
    assert d["lang"] == "en"
    cats = {c["id"] for c in d["categories"]}
    assert {"affix", "conversion", "compound", "family"} <= cats
    assert len(d["entries"]) >= 200


def test_word_formation_entries_have_required_fields():
    d = json.loads(DATA.read_text(encoding="utf-8"))
    required = {"id", "category", "base", "derived", "rule", "meaning_ru", "level", "example_en"}
    levels = {"A1", "A2", "B1", "B2", "C1", "C2"}
    ids = []
    for e in d["entries"]:
        missing = required - set(e)
        assert not missing, (e.get("id"), missing)
        assert e["category"] in {"affix", "conversion", "compound", "family"}
        assert e["level"] in levels
        assert e["derived"]
        assert e["meaning_ru"]
        ids.append(e["id"])
    assert len(ids) == len(set(ids))


def test_word_formation_covers_required_kinds():
    d = json.loads(DATA.read_text(encoding="utf-8"))
    affix = [e for e in d["entries"] if e["category"] == "affix"]
    prefixes = {e["affix"] for e in affix if e.get("subkind") == "prefix"}
    suffixes = {e["affix"] for e in affix if e.get("subkind") == "suffix"}
    assert {"un-", "re-", "dis-", "mis-", "over-"} <= prefixes
    assert {"-ness", "-ly", "-tion", "-ment", "-able", "-ful", "-less", "-ous", "-ity", "-er"} <= suffixes
    conv = [e for e in d["entries"] if e["category"] == "conversion"]
    assert any(e["derived"] == "water" for e in conv)
    comp = [e for e in d["entries"] if e["category"] == "compound"]
    assert any(e["derived"] == "blackboard" for e in comp)
    fam = [e for e in d["entries"] if e["category"] == "family"]
    assert any(e["base"] == "create" and e["derived"] == "creative" for e in fam)


def test_word_formation_db_search_and_filters():
    db = word_formation.WordFormationDB(str(DATA))
    assert len(db.all_entries()) >= 200
    by_cat = db.by_category("affix")
    assert by_cat
    assert all(e["category"] == "affix" for e in by_cat)
    subs = dict(db.subkinds("affix"))
    assert subs.get("prefix", 0) > 0
    assert subs.get("suffix", 0) > 0
    hits = db.search("happiness")
    assert any(e["derived"] == "happiness" for e in hits)
    empty = db.search("zzzz-no-such-word")
    assert empty == []
