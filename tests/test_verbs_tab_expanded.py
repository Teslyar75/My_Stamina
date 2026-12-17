# -*- coding: utf-8 -*-
"""Вкладка «ГЛАГОЛЫ · 12 ВРЕМЁН»: расширенный список (все неправильные + правильные)."""
from stamina.english import conjugation as cj
from stamina.english import verbs


def _old_list() -> list[str]:
    pool = sorted(verbs.irregular(), key=lambda v: v.get("rank") or 10 ** 6)[:verbs.TAB_LIMIT]
    return [v["lemma"] for v in pool]


def test_expanded_tab_keeps_old_verbs_first():
    slugs = [v["slug"] for v in verbs.entries()]
    old = _old_list()
    assert slugs[:len(old)] == old            # прежние 60 на своих местах, прогресс по леммам не затронут


def test_expanded_tab_has_all_ready_irregular_and_regular():
    slugs = [v["slug"] for v in verbs.entries()]
    ready_irr = {v["lemma"] for v in verbs.irregular() if v.get("ru") and v.get("status", "ok") == "ok"}
    assert ready_irr <= set(slugs)
    assert set(verbs.REGULAR_TAB) <= set(slugs)
    assert len(slugs) == len(ready_irr) + len(verbs.REGULAR_TAB)
    assert len(slugs) >= 250
    for lemma in ("learn", "teach", "grow", "swim", "like", "want", "work", "download", "delete"):
        assert lemma in slugs, lemma


def test_expanded_tab_no_duplicates_and_schema():
    ents = verbs.entries()
    slugs = [v["slug"] for v in ents]
    assert len(slugs) == len(set(slugs))
    for v in ents:
        for key in ("base", "past", "pp", "ing"):
            assert v["forms"][key], (v["slug"], key)
        assert v["ru"].strip()
        pack = v["pack"]
        assert pack.get("status", "ok") == "ok", v["slug"]
        assert pack.get("v2") and pack.get("v3") and pack.get("s") and pack.get("ing"), v["slug"]


def test_regular_tab_verbs_conjugate_regularly():
    by = {v["slug"]: v for v in verbs.entries()}
    for lemma in verbs.REGULAR_TAB:
        v = by[lemma]
        f = v["forms"]
        assert f["past"] == cj.regular_past(lemma), lemma
        assert f["pp"] == cj.regular_past(lemma), lemma
        assert f["ing"] == cj.ing_form(lemma), lemma
        assert v["pack"]["s"] == cj.third_person(lemma), lemma
        sents = {s["key"]: s["en"] for s in verbs.sentences(v)}
        assert len(sents) == 12
        assert sents["past_simple"] == f"I {f['past']}"
        assert sents["present_perfect"] == f"I have {f['pp']}"
        assert sents["present_continuous"] == f"I am {f['ing']}"


def test_new_irregular_verbs_use_their_forms():
    sents = {s["key"]: s["en"] for s in verbs.sentences(verbs.find("teach"))}
    assert sents["past_simple"] == "I taught" and sents["present_perfect"] == "I have taught"
    sents = {s["key"]: s["en"] for s in verbs.sentences(verbs.find("swim"))}
    assert sents["past_simple"] == "I swam" and sents["present_perfect"] == "I have swum"
