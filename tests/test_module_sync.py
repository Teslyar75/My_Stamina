"""Слияние прогресса «десктоп ↔ сервер»: чистые правила (stamina/mobile_module/sync.py)."""
from __future__ import annotations

import copy

from stamina.mobile_module import sync


def server(**kw) -> dict:
    return {"known": [], "not_known": [], "tr": {}, "cards": {}, "lists": [], "done": {}, "scores": {},
            "phrasal": [], "phrasal_reps": {}, "wf": [], "wf_reps": {}, "grammar": [], "xp": 0, **kw}


def local(**kw) -> dict:
    return {"words": {}, "cards": {}, "lists": [], "xp": {"total": 0, "by_day": {}, "awarded": {}}, **kw}


def known(data) -> set:
    return {s for s, w in data["words"].items() if w.get("known")}


def test_first_exchange_unites_both_sides() -> None:
    d = local(words={"cat": {"known": True}})
    changed, push, snap = sync.merge_lang("en", d, server(known=["dog"]), {})
    assert changed and known(d) == {"cat", "dog"}
    assert push["known"] == ["cat"] and "unmark" not in push
    assert snap["known"] == ["cat", "dog"]
    assert d["xp"]["awarded"]["known:dog"]           # второй раз опыт за слово не начислят


def test_unmark_travels_both_ways_but_only_when_explicit() -> None:
    base = {"known": ["cat", "dog", "owl"]}
    d = local(words={"cat": {"known": False}, "dog": {"known": True}})   # owl просто отсутствует
    _, push, snap = sync.merge_lang("en", d, server(known=["cat", "owl"], not_known=["dog"]), base)
    assert known(d) == {"owl"} and push["unmark"] == ["cat"] and "known" not in push
    assert snap["known"] == ["owl"]


def test_wiped_side_never_erases_the_other() -> None:
    words = {f"w{i}": {"known": True} for i in range(50)}
    ph = [f"p{i}" for i in range(10)]
    base = {"known": list(words), "phrasal": ph}
    d = local(words=copy.deepcopy(words), phrasal_known=list(ph))
    _, push, _ = sync.merge_lang("en", d, server(), base)
    assert len(known(d)) == 50 and len(push["known"]) == 50 and push["phrasal"] == sorted(ph)
    empty = local()
    _, push, _ = sync.merge_lang("en", empty, server(known=list(words), phrasal=ph), base)
    assert len(known(empty)) == 50 and len(empty["phrasal_known"]) == 10
    assert "unmark" not in push and "phrasal_unmark" not in push


def test_single_phrasal_unmark_travels() -> None:
    ph = ["a", "b", "c", "d", "e"]
    d = local(phrasal_known=["a", "b", "c", "d"])
    _, push, _ = sync.merge_lang("en", d, server(phrasal=ph), {"phrasal": ph})
    assert push["phrasal_unmark"] == ["e"]


def test_cards_take_the_changed_side() -> None:
    old = {"ef": 2.5, "interval": 6, "reps": 2, "due": "2026-12-01"}
    failed = {"ef": 2.3, "interval": 1, "reps": 0, "due": "2026-12-24"}
    base = {"cards": {"cat": [2.5, 6, 2, "2026-12-01"]}}
    # в вебе ответили неверно: повторов меньше, но это более свежее состояние
    d = local(cards={"cat": {"slug": "cat", **old, "last": None, "lapses": 1, "created": "2026-01-01"}})
    _, push, _ = sync.merge_lang("en", d, server(cards={"cat": failed}), base)
    assert d["cards"]["cat"]["interval"] == 1 and d["cards"]["cat"]["lapses"] == 1
    assert d["cards"]["cat"]["last"] == "2026-12-23" and "cards" not in push
    # изменил десктоп
    d = local(cards={"cat": {"slug": "cat", **failed}})
    changed, push, _ = sync.merge_lang("en", d, server(cards={"cat": old}), base)
    assert not changed and push["cards"]["cat"]["interval"] == 1


def test_list_items_removed_on_one_side_do_not_return() -> None:
    base = {"lists": {"n:Кухня": ["pan", "pot"]}}
    d = local(lists=[{"id": "l1", "name": "Кухня", "slugs": ["pan"]}])
    _, push, _ = sync.merge_lang("en", d, server(lists=[{"name": "Кухня", "fav": False, "slugs": ["pan", "pot", "cup"]}]), base)
    assert d["lists"][0]["slugs"] == ["pan", "cup"] and "lists" not in push
    d = local(lists=[])                               # отсек удалён на десктопе
    sync.merge_lang("en", d, server(lists=[{"name": "Кухня", "fav": False, "slugs": ["pan"]}]), base)
    assert d["lists"] == []


def test_verb_marks_take_the_changed_side() -> None:
    base = {"marks": {"go": "known", "be": "unknown", "do": "known", "have": "known"}}
    d = local(verb_marks={"go": "unknown", "be": "unknown", "do": "known"})          # go переставлен, have снят
    _, push, snap = sync.merge_lang(
        "en", d, server(marks={"go": "known", "be": "known", "have": "known"}), base)  # be переставлен, do снят
    assert d["verb_marks"] == {"go": "unknown", "be": "known"} == snap["marks"]
    assert push["marks"] == {"go": "unknown", "have": ""}
    d = local(verb_marks=dict(base["marks"]))
    _, push, _ = sync.merge_lang("en", d, server(), base)                            # сервер стёрт
    assert d["verb_marks"] == base["marks"] == push["marks"]


def test_scores_reps_grammar_and_xp_only_grow() -> None:
    d = local(verb_scores={"go:past_simple": 70, "be:past_simple": 95}, wf_reps={"x": 3},
              grammar={"units": {"7": {"done": True}}})
    d["xp"]["total"] = 100
    _, push, _ = sync.merge_lang(
        "en", d, server(scores={"go:past_simple": 90}, wf_reps={"x": 5}, grammar=["u012", "adv001"], xp=130),
        {"known": []})
    assert d["verb_scores"] == {"go:past_simple": 90, "be:past_simple": 95} and d["wf_reps"]["x"] == 5
    assert push["scores"] == {"be:past_simple": 95} and push["grammar"] == ["u007"]
    assert d["grammar"]["units"]["12"]["done"] and d["grammar"]["units"]["adv001"]["done"]
    assert d["xp"]["total"] == 130 and list(d["xp"]["by_day"].values()) == [30]


def test_other_languages_use_lesson_ids() -> None:
    d = local(grammar={"units": {}, "articles_definite": {"score": 0.9, "done": True}})
    _, push, _ = sync.merge_lang("de", d, server(grammar=["possessivartikel"]), {})
    assert push["grammar"] == ["articles_definite"]
    assert d["grammar"]["possessivartikel"]["score"] >= 0.8


def test_stats_runs_are_not_duplicated() -> None:
    run = {"mode": "cargo", "chars": 100, "typed": 100, "errors": 1, "cpm": 200.0, "elapsed": 30.0, "ts": 10}
    web = {**run, "chars": 50, "ts": 20}
    st = {"xp": 10, "runs": [run], "missions": {"ru-01": {"stars": 2}}, "keys": {"a": [5, 1]},
          "total_time": 30.0, "total_chars": 100}
    srv = {"xp": 25, "runs": [run, web], "missions": {"ru-01": 1, "ru-02": 3}, "keys": {"a": [4, 3]}}
    changed, push = sync.merge_stats(st, srv)
    assert changed and st["xp"] == 25 and st["runs"] == [run, web] and st["total_chars"] == 150
    assert push["missions"] == {"ru-01": 2} and push["keys"] == {"a": [5, 3]} and "runs" not in push


def test_second_exchange_is_quiet() -> None:
    d = local(words={"cat": {"known": True, "tr": "кот"}},
              cards={"cat": {"slug": "cat", "ef": 2.6, "interval": 6, "reps": 2, "due": "2027-01-01"}},
              lists=[{"id": "favorites", "name": "Избранное", "slugs": ["cat"]}])
    _, push, snap = sync.merge_lang("en", d, server(), {})
    after = server(known=push["known"], tr=push["tr"], cards=push["cards"],
                   lists=[{"name": "Favorites", "fav": True, "slugs": ["cat"]}])
    changed, push, _ = sync.merge_lang("en", d, after, snap)
    assert not changed and push == {}
