"""Настройки тренировки портала (Ctrl+M): значения, программы, поведение набора, переводы."""
import json
from pathlib import Path

import pytest

from stamina import portal_stats, zen_options as z
from stamina.zen_engine import PortalTest


def run(words, text, step=0.1, **opts):
    te = PortalTest(words, limit=len(words), opts=z.normalize(opts))
    for i, ch in enumerate(text):
        te.type_char(ch, 100 + i * step)
    return te


def test_defaults_change_nothing():
    a, b = PortalTest(["ab", "cd"]), run(["ab", "cd"], "")
    for te in (a, b):
        for i, ch in enumerate("ax cd"):
            te.type_char(ch, 1 + i)
    assert a.inputs == b.inputs and a.finished and b.finished and not b.failed
    assert z.program_of({}) == "usual" and z.normalize({"stop": "junk", "min_acc": True}) == z.DEFAULTS


def test_programs_and_exclusive_settings():
    mine = z.change({}, "caret", "block")
    for pid, _n, about, extra in z.PROGRAMS:
        got = z.with_program(mine, pid)
        assert about and z.program_of(got) == pid and got["caret"] == "block"
        assert all(got[k] == v for k, v in extra.items())
    both = z.change(z.change({}, "stop", "word"), "confidence", "max")
    assert both["stop"] == "off" and z.change(both, "stop", "letter")["confidence"] == "off"


def test_stop_on_error():
    te = run(["ab", "cd"], "axb cd", stop="letter")
    assert te.finished and te.inputs == ["ab", "cd"] and te.acc() < 100 and te.wrong_words() == ["ab"]
    te = run(["ab", "cd"], "ax ", stop="word")
    assert te.wi == 0 and te.note == "word"
    te.backspace()
    for ch in "b cd":
        te.type_char(ch, 101)
    assert te.finished and te.wi == 1


def test_no_going_back():
    te = run(["ab", "cd"], "ax c", confidence="on")
    te.backspace()
    te.backspace()
    assert te.wi == 1 and te.inputs[1] == ""
    te = run(["ab", "cd"], "ax", confidence="max")
    te.backspace()
    assert te.inputs == ["ax"]


def test_strictness_and_limits():
    assert run(["ab", "cd"], "ax ", difficulty="expert").failed == "word"
    assert run(["ab", "cd"], "ax", difficulty="master").failed == "key"
    words = ["abcd"] * 9
    assert run(words, "axxd " * 6, min_acc=95).failed == "acc"
    assert run(words, "abcd " * 4, step=1.0, min_wpm=40).failed == "wpm"
    good = run(words, " ".join(words), min_acc=98, min_wpm=60)
    assert good.finished and not good.failed


def test_wrong_shift_is_an_error_and_not_entered():
    te = PortalTest(["Ab"], opts=z.normalize({"opp_shift": True}))
    te.type_char("A", 1, shift_ok=False)
    assert te.inputs == [""] and te.note == "shift" and te.acc() == 0
    te.type_char("A", 2)
    assert te.inputs == ["A"] and te.note == ""


def test_pace():
    te = PortalTest(["abcd", "efgh"])
    assert te.pace_at(60) is None
    te.type_char("a", 10)
    assert te.pace_at(60, 11) == (1, 0) and te.pace_at(60, 11.4) == (1, 2) and te.pace_at(60, 99) is None
    res = [{"mode": "words", "mode2": 10, "wpm": 40}, {"mode": "time", "mode2": 30, "wpm": 70},
           {"mode": "words", "mode2": 10, "wpm": 50}]
    pace = lambda kind: portal_stats.pace_for(kind, "words", 10, {"results": res})   # noqa: E731
    assert (pace("average"), pace("plus"), pace("best"), pace("last")) == (53, 58, 50, 50)
    assert portal_stats.pace_for("best", "words", 10, {"results": []}) is None


def _texts():
    for group, rows in z.GROUPS:
        yield group
        for _k, title, about, choices in rows:
            yield from (title, about, *(lab for _v, lab in choices if not lab[0].isdigit() and lab != "+5"))
    for _i, name, about, _e in z.PROGRAMS:
        yield from (name, about)
    yield from z.FAILS.values()


@pytest.mark.parametrize("lang", ["uk", "en", "de", "fr", "es", "it"])
def test_every_setting_is_explained_in_every_language(lang):
    d = json.loads((Path(z.__file__).parent / "i18n" / f"{lang}.json").read_text(encoding="utf-8"))
    missing = [s for s in _texts() if s not in d]
    assert not missing
    if lang != "uk":        # кириллица в латинских языках — забытый перевод
        assert not [s for s in _texts() if any("а" <= c <= "я" for c in d[s].lower())]


def test_own_colours_keep_the_rest_readable():
    from stamina import zen_colors as c
    from stamina.zen import SERIKA_DARK as base
    assert c.paint(base, None) == base and c.paint(base, {"bg": "red", "x": "#000000"}) == base
    light = c.paint(base, {"bg": "#FFFFFF", "text": "#2c2e31"})
    assert light["bg"] == "#ffffff" and light["main"] == base["main"]
    assert c.contrast(light["sub"], light["bg"]) >= 2 and c.contrast(light["error"], light["bg"]) >= 2.5
    red = c.paint(base, {"bg": "#d03a3a"})
    assert red["error"] != base["error"] and c.contrast(red["error"], red["bg"]) >= 2.5
    assert c.paint(base, {"main": "#3d9bff"})["caret"] == "#3d9bff"
    assert c.weak(base) == "" and c.weak(c.paint(base, {"bg": "#d1d0c5"})) == c.WEAK["text"]
    assert c.weak(c.paint(base, {"main": "#323437"})) == c.WEAK["main"]
    for name, *three in c.THEMES:
        p = c.paint(base, dict(zip(("bg", "text", "main"), three)))
        assert c.contrast(p["text"], p["bg"]) >= 7 and c.contrast(p["main"], p["bg"]) >= 3, name
        assert c.contrast(p["sub"], p["bg"]) >= 2 and c.contrast(p["error"], p["bg"]) >= 2.5, name
        assert c.theme_of({k: p[k] for k in ("bg", "text", "main")}) == name
    for role, swatches in c.SWATCHES.items():       # первый образец — цвет «serika dark»
        assert swatches[0] == base[role] and len(set(swatches)) == 8 and c.normalize({role: swatches[1]})
