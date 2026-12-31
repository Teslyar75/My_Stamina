"""Слово из текста → карточка словаря языка: начальная форма, поиск, отметка «Знаю / Не знаю».

Без Tk. Правила форм — те же, что в «Мобильном модуле» (New_MyLingoStar, src/books/bookText.ts)
и на сайте (frontend/src/words/lemma.ts): меняешь здесь — меняй и там.
"""
from __future__ import annotations

import re

LANGS = ("en", "de", "fr", "es", "it")

_IRREGULAR = {form: base for base, forms in {
    "go": "went gone", "be": "was were been", "have": "had has", "do": "did does done", "say": "said",
    "make": "made", "come": "came", "take": "took taken", "see": "saw seen", "know": "knew known",
    "get": "got gotten", "give": "gave given", "find": "found", "think": "thought", "tell": "told",
    "become": "became", "leave": "left", "feel": "felt", "bring": "brought", "begin": "began begun",
    "keep": "kept", "hold": "held", "write": "wrote written", "stand": "stood", "hear": "heard",
    "mean": "meant", "meet": "met", "run": "ran", "pay": "paid", "sit": "sat", "speak": "spoke spoken",
    "lead": "led", "grow": "grew grown", "lose": "lost", "fall": "fell fallen", "send": "sent",
    "build": "built", "understand": "understood", "draw": "drew drawn", "break": "broke broken",
    "spend": "spent", "rise": "rose risen", "drive": "drove driven", "buy": "bought", "wear": "wore worn",
    "choose": "chose chosen", "child": "children", "man": "men", "woman": "women", "foot": "feet",
    "tooth": "teeth", "mouse": "mice", "good": "better best", "bad": "worse worst", "eat": "ate eaten",
    "forget": "forgot forgotten", "hide": "hid hidden", "throw": "threw thrown", "catch": "caught",
    "teach": "taught", "fight": "fought", "sell": "sold", "sleep": "slept", "sing": "sang sung",
    "swim": "swam", "fly": "flew flown", "drink": "drank", "win": "won", "wake": "woke woken",
}.items() for form in forms.split()}


def normalize(raw: str) -> str:
    w = (raw or "").lower().replace("’", "'").strip("'-")
    return re.sub(r"'s$", "", w)


def candidates(raw: str, lang: str = "en") -> list[str]:
    """Само слово, затем возможные начальные формы (только у английского)."""
    w = normalize(raw)
    out = [w]
    if lang != "en" or not w:
        return [x for x in out if x]
    out.append(_IRREGULAR.get(w, ""))
    m = re.fullmatch(r"(.+)'(ll|re|ve|d|m|t)", w)
    if m:
        out.append(m[1])
        if m[2] == "t" and m[1].endswith("n"):
            out.append(m[1][:-1])
    n = len(w)

    def stem(base: str) -> None:
        out.extend((base, base + "e"))
        if len(base) > 2 and base[-1] == base[-2]:
            out.append(base[:-1])
    if n > 4 and w.endswith("ies"):
        out.append(w[:-3] + "y")
    if n > 3 and w.endswith("es"):
        out.extend((w[:-2], w[:-1]))
    if n > 3 and w.endswith("s") and not w.endswith("ss"):
        out.append(w[:-1])
    if n > 4 and w.endswith("ied"):
        out.append(w[:-3] + "y")
    if n > 3 and w.endswith("ed"):
        stem(w[:-2])
    if n > 4 and w.endswith("ing"):
        stem(w[:-3])
    if n > 4 and w.endswith("ily"):
        out.append(w[:-3] + "y")
    if n > 4 and w.endswith("ly"):
        out.append(w[:-2])
    if n > 4 and w.endswith("er"):
        out.extend((w[:-2], w[:-1]))
    if n > 5 and w.endswith("est"):
        out.extend((w[:-3], w[:-2]))
    return list(dict.fromkeys(x for x in out if x))


def _index(vocab) -> dict[str, dict]:
    """Написание → запись; словарь пополняется в фоне, поэтому сверяем число слов."""
    words = vocab.words
    n, table = getattr(vocab, "_pick_index", (0, {}))
    if n != len(words):
        table = {}
        for w in list(words):
            if str(w["slug"]).startswith("dev:"):        # «case» из SQL — не то слово, что в книге
                continue
            table.setdefault(w["word"], w)
            table.setdefault(w["word"].lower(), w)
        vocab._pick_index = (len(words), table)
    return table


def find(vocab, raw: str, lang: str = "en") -> dict | None:
    """Запись словаря для слова из текста; None — такого слова в словаре нет."""
    table = _index(vocab)
    clean = (raw or "").replace("’", "'").strip("'-")
    for c in (clean, *candidates(raw, lang)):
        hit = table.get(c)
        if hit is not None:
            return hit
    return None
