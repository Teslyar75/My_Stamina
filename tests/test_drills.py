"""Тренажёры «Диктант» и «Род и артикль»: задания, проверка по буквам, род из проверенного списка, повтор ошибок."""
from __future__ import annotations

import collections
from types import SimpleNamespace

import pytest

from stamina.english import langpack
from stamina.english.progress import Progress
from stamina.languages import drills, drills_data, path_data


def _course(tmp_path, code="en"):
    pack = langpack.get(code)
    if code == "en":
        prog = Progress(path=tmp_path / "english.json")
    else:
        prog = pack.make_progress(None)
        prog.path = tmp_path / f"lang_{code}.json"
    return drills_data.DrillCourse(path_data.course(SimpleNamespace(lang=pack, progress=prog)))


# -------------------------------------------------------------------- диктант
def test_letters_are_compared_without_case_and_punctuation():
    assert drills.check("Das Haus ist groß.", "das haus ist groß")["score"] == 100
    assert drills.check("A well-known man", "a well known man!")["score"] == 100
    assert drills.check("C’est l’eau.", "c'est l'eau")["score"] == 100
    got = drills.check("Ich gehe zur Straße.", "ich gehe zur strase")
    assert got["words"] == ["Straße"] and got["score"] < 100 and got["ok"]
    assert ["ß", "wrong"] in got["marks"]
    lost = drills.check("Hello there my friend", "hello my friend")
    assert lost["words"] == ["there"] and "".join(t for t, s in lost["marks"] if s != "extra") == "Hello there my friend"
    more = drills.check("I am here", "I am not here")
    assert any(s == "extra" for _t, s in more["marks"]) and more["score"] < 100
    assert drills.check("Ab cd", "") == {"score": 0, "ok": False, "marks": [["Ab cd", "miss"]], "words": ["Ab", "cd"]}


def test_one_wrong_letter_is_never_a_full_score():
    text = "Wir haben heute einen wirklich schönen Abend zusammen verbracht und danach noch lange über alles geredet"
    text = f"{text} {text.lower()}"
    assert drills.check(text, text.replace("schönen", "schonen", 1))["score"] == 99


def test_gaps_are_stable_and_checked_one_by_one():
    it = {"id": "x1", "text": "Der Hund schläft heute unter dem alten Tisch.", "word": "Hund", "slug": "hund-noun"}
    spans = drills.gaps(it)
    words = [it["text"][a:b] for a, b in spans]
    assert "Hund" in words and 1 <= len(words) <= 5 and spans == drills.gaps(it)
    assert drills.check_gaps(it, words)["score"] == 100
    bad = drills.check_gaps(it, ["Hnd" if w == "Hund" else w for w in words])
    assert bad["words"] == ["Hund"] and drills.missed_slugs(it, bad["words"], []) == ["hund-noun"]
    assert drills.check_gaps(it, [])["score"] == 0


@pytest.mark.parametrize("code", ["en", "de", "es", "fr", "it"])
def test_every_level_has_sentences(tmp_path, code):
    c = _course(tmp_path, code)
    for level in c.levels:
        rows = c.cards(level, drills.DICTATION)
        assert len(rows) > 300 and len({x["key"] for x in rows}) == len(rows), (code, level)
        for x in rows[:200]:
            assert drills.gaps(x) and not any(ch.isdigit() for ch in x["text"])


# ---------------------------------------------------------------- род и артикль
def test_gender_list_is_clean():
    for lang, rows in drills._genders().items():
        assert len(rows) > 1400 and set(rows.values()) <= {g if len(g) == 1 else g[-1] for g, _a in drills.OPTIONS[lang]
                                                          if g != "lo"}
        for slug, gender in rows.items():
            word = slug[:-5]
            option = drills.option_of(lang, word, gender)
            assert option in dict(drills.OPTIONS[lang]), (lang, word)      # французские h — все разобраны
    assert drills.gender_of("de", "film-noun") == "m" and drills.gender_of("de", "see-noun") == ""
    assert drills.gender_of("es", "mano-noun") == "f" and drills.gender_of("fr", "je-noun") == ""


def test_ending_rules_hold_on_the_list():
    for lang, rows in drills._genders().items():
        hit = collections.defaultdict(collections.Counter)
        for slug, gender in rows.items():
            rule = drills.hint(lang, slug[:-5])
            if rule:
                hit[rule["end"]][rule["gender"] == gender] += 1
        for end, c in hit.items():
            assert c[True] / (c[True] + c[False]) >= 0.86, (lang, end, dict(c))


@pytest.mark.parametrize("lang,word,gender,full", [
    ("de", "Mädchen", "n", "das Mädchen"), ("fr", "homme", "m", "l’homme"), ("fr", "héros", "m", "le héros"),
    ("fr", "école", "f", "l’école"), ("it", "studente", "m", "lo studente"), ("it", "zio", "m", "lo zio"),
    ("it", "amico", "m", "l’amico"), ("it", "acqua", "f", "l’acqua"), ("it", "sole", "m", "il sole"),
    ("es", "agua", "f", "el agua"), ("es", "mano", "f", "la mano")])
def test_articles(lang, word, gender, full):
    card = {"word": word, "gender": gender, "option": drills.option_of(lang, word, gender)}
    got = drills.answer(lang, card, card["option"])
    assert got["ok"] and got["full"] == full and got["el"] == (word == "agua")
    assert not drills.answer(lang, card, "?")["ok"]


def test_exception_to_the_ending():
    card = {"word": "mano", "gender": "f", "option": "f"}
    got = drills.answer("es", card, "m")
    assert got["exception"] and got["hint"]["article"] == "el"


# ------------------------------------------------------------- порядок и прогресс
def test_mistakes_come_first_then_new_then_known():
    cards = [{"key": f"k{i}"} for i in range(40)]
    recs = {"k1": {"sortUnknown": True, "at": 5}, "k2": {"sortUnknown": True, "at": 1}, "k3": {"wordBest": 100, "at": 1},
            "k4": {"known": True, "at": 1}}
    got = [c["key"] for c in drills.session(cards, recs, drills.GENDER)]
    assert got[:4] == ["k2", "k1", "k3", "k0"] and len(got) == 20 and "k4" not in got
    small = [c["key"] for c in drills.session(cards[:6], recs, drills.GENDER)]
    assert sorted(small) == [f"k{i}" for i in range(6)] and small[-1] == "k4"
    assert drills.stats(cards, recs) == {"total": 40, "known": 1, "again": 2, "started": 4}


def test_gender_needs_two_right_answers():
    once = drills.record(None, drills.GENDER, 100, 1)
    assert not once["known"] and not once["sortUnknown"]
    assert drills.record(once, drills.GENDER, 100, 2)["known"]
    wrong = drills.record(once, drills.GENDER, 0, 2)
    assert wrong["sortUnknown"] and not drills.record(wrong, drills.GENDER, 100, 3)["known"]
    assert drills.record(None, drills.DICTATION, 80, 1)["known"]


# ------------------------------------------------------------------- десктоп
def test_dictation_mistake_goes_to_review_and_to_the_file(tmp_path):
    c = _course(tmp_path, "de")
    card = c.cards("A1", drills.DICTATION)[0]
    got = c.check("A1", card, "full", "")
    assert not got["ok"] and got["missed"]
    progress = c.course.progress
    assert all(progress.has_card(s) for s in got["missed"])
    assert path_data.Store(tmp_path).progress[card["key"]]["sortUnknown"] is True
    assert c.session("A1", drills.DICTATION)[0]["key"] == card["key"]
    assert c.check("A1", card, "full", card["text"])["score"] == 100
    assert c.stats("A1", drills.DICTATION)["known"] == 1


def test_gender_answer_and_lesson_words(tmp_path):
    c = _course(tmp_path, "fr")
    card = c.cards("A2", drills.GENDER)[0]
    assert c.answer(card, card["option"])["ok"]
    assert c.stats("A2", drills.GENDER)["started"] == 1
    part = c.cards("A2", drills.GENDER, 1)
    assert part and len(part) < len(c.cards("A2", drills.GENDER))
    assert drills.GENDER not in _course(tmp_path, "en").names


# ------------------------------------------------------- звуки, смысл фразы, повтор
@pytest.mark.parametrize("lang", ["en", "de", "fr", "es", "it"])
def test_sounds_and_meanings_are_clean(lang):
    cards = drills.sounds(lang)
    assert len(cards) >= 50 and len({c["key"] for c in cards}) == len(cards)
    for c in cards:
        a, b = c["options"]
        assert a != b and all(c["means"]) and c["text"] == c["options"][c["right"]]
    half = len(cards) // 2
    assert len({tuple(c["options"]) for c in cards[:half]}) == half, "в первом круге пара встречается один раз"
    keys: set[str] = set()
    for level in ("A1", "A2", "B1", "B2"):
        rows = drills.meanings(lang, level)
        assert len(rows) >= 10 and not keys & {c["key"] for c in rows}
        keys |= {c["key"] for c in rows}
        for c in rows:
            assert c["options"][0] != c["options"][1] and c["options"][1 - c["right"]] == c["mate"]["ru"]
            assert c["text"] != c["mate"]["text"] and c["text"][-1] in ".?" and c["why"].endswith(".")
        assert {c["right"] for c in rows} == {0, 1}, "верный ответ не всегда на одном месте"
    assert drills.meanings(lang, "C1") == drills.meanings(lang, "B2")


def test_card_does_not_give_the_answer_away():
    for name, cards in ((drills.SOUNDS, drills.sounds("de")), (drills.MEANING, drills.meanings("de", "A1"))):
        assert not {"right", "why", "mate"} & set(drills.public("de", name, cards[0], None))


def test_the_best_variant_of_speech_counts():
    got = drills.heard("Der Hund schläft hier.", ["der und", "der hund schläft hier", ""])
    assert got["ok"] and got["score"] == 100 and got["heard"] == "der hund schläft hier"
    assert drills.heard("Der Hund schläft hier.", []) == {"score": 0, "ok": False, "heard": "", "words": []}
    assert not drills.heard("Der Hund schläft hier.", ["zzz"])["ok"]


def test_lesson_has_no_sounds():
    assert drills.names("en", 1) == (drills.DICTATION, drills.SHADOW)
    assert drills.SOUNDS in drills.names("en")
