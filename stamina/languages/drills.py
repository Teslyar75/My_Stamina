"""Тренажёры языков: «Диктант», «Род и артикль», «Звуки», «Смысл фразы», «Повтор за диктором». Подбор заданий, проверка ответа, запись прогресса.

Файл общий: My_Stamina `stamina/languages/drills.py` и Star Typing Web `backend/app/drills.py`
совпадают байт в байт (как lesson_path.py), рядом с каждым лежат одинаковые
genders.json и contrasts.json.
Только чистые функции: слова уровня подаёт «Путь» (lesson_path), прогресс хранит вызывающая сторона.

Ключи прогресса: d:<номер предложения>, a:<слово>, s:<пара звуков>, m:<номер фразы>, v:<номер предложения>; у других языков впереди код языка («de:a:film-noun»).
Запись — та же, что у карточек «Пути»: known — усвоено, sortUnknown — вернуть на повтор, wordBest, at.
"""
from __future__ import annotations

import hashlib
import json
import re
import unicodedata
from functools import lru_cache
from pathlib import Path
from typing import Any, Iterable

try:
    from . import lesson_path as lp
except ImportError:                      # веб запускают и как пакет app, и из папки backend
    from app import lesson_path as lp

DICTATION, GENDER = "dictation", "gender"
SOUNDS, MEANING, SHADOW = "sounds", "meaning", "shadow"
SIZE = {DICTATION: 10, GENDER: 20, SOUNDS: 20, MEANING: 10, SHADOW: 8}
#: в этих ответ выбирают; ошибка возвращает задание в конец захода, усвоено — со второго верного подряд
CHOICE = (GENDER, SOUNDS, MEANING)
MODES = ("full", "gaps")
PASS = 80


def names(lang: str, lesson: int = 0) -> tuple[str, ...]:
    """Тренажёры языка: у английского рода нет. «Звуки» и «Смысл» от слов урока не зависят — в уроке их нет."""
    out = (DICTATION, SHADOW) if lang == "en" else (DICTATION, SHADOW, GENDER)
    return out if lesson else (*out, SOUNDS, MEANING)


def words_of(lessons: Iterable[dict], n: int = 0) -> list[dict]:
    """Слова уровня (или одного урока) без повторов, частые впереди."""
    seen: dict[str, dict] = {}
    for x in lessons:
        if n and x["index"] != n:
            continue
        for b in x["blocks"]:
            if b["kind"] == "words":
                for it in b["items"]:
                    seen.setdefault(it["slug"], it)
    return sorted(seen.values(), key=lambda it: it["rank"] or 10 ** 9)


# --------------------------------------------------------------------- сеанс
def session(cards: list[dict], recs: dict[str, dict], name: str) -> list[dict]:
    """Задания на один заход: сначала возвращённые и ещё не закреплённые, потом новые, в конце — усвоенные."""
    size = SIZE[name]
    again, once, new, known = [], [], [], []
    for c in cards:
        r = recs.get(c["key"])
        if not r:
            new.append(c)
        else:
            (known if r.get("known") else again if r.get("sortUnknown") else once).append(c)
    for rows in (again, once, known):
        rows.sort(key=lambda c: lp.num(recs[c["key"]].get("at")))
    third = size // 3
    out = again[:third] + once[:third]
    out += new[:size - len(out)]
    for rest in (again[third:], once[third:], known):
        out += rest[:size - len(out)]
    return out


def stats(cards: list[dict], recs: dict[str, dict]) -> dict:
    mine = [recs[c["key"]] for c in cards if recs.get(c["key"])]
    known = sum(bool(r.get("known")) for r in mine)
    again = sum(bool(r.get("sortUnknown")) and not r.get("known") for r in mine)
    return {"total": len(cards), "known": known, "again": again, "started": len(mine)}


def record(rec: dict | None, name: str, score: float, at: int | None = None) -> dict:
    """Ошибка возвращает задание на повтор. Диктант и повтор зачтены с 80%, выбор ответа — со второго раза подряд."""
    old, good = rec or {}, score >= PASS
    sure = name not in CHOICE or (lp.num(old.get("wordBest")) >= PASS and not old.get("sortUnknown"))
    return {**old, "examples": old.get("examples") or {}, "wordBest": max(lp.num(old.get("wordBest")), score),
            "known": good and (sure or bool(old.get("known"))), "sortUnknown": not good, "at": at or lp.now_ms()}


# ------------------------------------------------------------------- диктант
_LIMIT = {"A1": (12, 45), "A2": (12, 60), "B1": (18, 80), "B2": (22, 100)}
_WORD = re.compile(r"[^\W\d_]+(?:['’\-][^\W\d_]+)*['’]?")
_BAD = re.compile(r"[^\w\s.,!?¿¡;:'’\"«»„“”…()\-–—]|[\d_]")
#: буквы, которых нет на обычной клавиатуре, — кнопками под строкой ответа
LETTERS = {"de": "äöüß", "fr": "éèêëàâçîïôùûœ", "es": "áéíóúüñ", "it": "àèéìòù"}


def _dictation_id(text: str) -> str:
    return hashlib.sha1(text.encode("utf-8")).hexdigest()[:12]


def sentences(lang: str, level: str, words: list[dict], kind: str = "d") -> list[dict]:
    """Предложения из примеров: сначала по одному на слово, потом остальные. Слишком короткие, длинные и с цифрами не берём."""
    least, most = _LIMIT.get(lp.base_level(level), (22, 120))
    out: dict[str, dict] = {}
    for i in range(max((len(w["examples"]) for w in words), default=0)):
        for w in words:
            if i >= len(w["examples"]):
                continue
            text = " ".join(w["examples"][i]["en"].split())
            if not least <= len(text) <= most or _BAD.search(text) or len(_WORD.findall(text)) < 3 or text.isupper():
                continue
            if text.lower() not in out:
                sid = _dictation_id(text)
                out[text.lower()] = {"id": sid, "key": f"{lp.prefix(lang)}{kind}:{sid}", "text": text,
                                     "ru": w["examples"][i]["ru"], "slug": w["slug"], "word": w["label"]}
    return list(out.values())


def _fold(ch: str) -> str:
    return "'" if ch in "’‘`´" else ch.lower()


def _letters(text: str) -> list[tuple[str, int]]:
    """Что сравниваем: буквы без регистра и пробелы между словами; у каждой — место в исходной строке."""
    out: list[tuple[str, int]] = []
    for i, ch in enumerate(text):
        ch = _fold(ch)
        if ch.isalnum() or ch == "'":
            out += [(c, i) for c in ch]
        elif (ch.isspace() or ch in "-–—") and out and out[-1][0] != " ":
            out.append((" ", i))
    while out and out[-1][0] == " ":
        out.pop()
    return out


def _align(a: str, b: str) -> list[tuple[int, int]]:
    """Наилучшее совмещение строк: пары номеров, −1 — буквы нет. Пробел с буквой не меняем."""
    n, m = len(a), len(b)
    cost = [[0] * (m + 1) for _ in range(n + 1)]
    for i in range(n + 1):
        for j in range(m + 1):
            if not i or not j:
                cost[i][j] = i + j
                continue
            x, y = a[i - 1], b[j - 1]
            swap = 0 if x == y else 3 if " " in (x, y) else 1
            cost[i][j] = min(cost[i - 1][j - 1] + swap, cost[i - 1][j] + 1, cost[i][j - 1] + 1)
    out, i, j = [], n, m
    while i or j:
        if i and j:
            x, y = a[i - 1], b[j - 1]
            if cost[i][j] == cost[i - 1][j - 1] + (0 if x == y else 3 if " " in (x, y) else 1):
                i, j = i - 1, j - 1
                out.append((i, j))
                continue
        if i and cost[i][j] == cost[i - 1][j] + 1:
            i -= 1
            out.append((i, -1))
        else:
            j -= 1
            out.append((-1, j))
    return out[::-1]


def check(text: str, typed: str) -> dict:
    """Сверка по буквам: {score, ok, marks, words}. Регистр и знаки препинания не считаются.

    marks — [[кусок, ok | wrong | miss | extra], …] в порядке исходного предложения; words — слова с ошибками.
    """
    typed = unicodedata.normalize("NFC", typed)
    a, b = _letters(text), _letters(typed)
    state = ["ok"] * len(text)
    extra: dict[int, str] = {}
    good = bad = 0
    place = 0                                        # перед какой буквой образца стоит лишняя
    for i, j in _align("".join(c for c, _ in a), "".join(c for c, _ in b)):
        if i < 0:
            bad += 1
            extra[place] = extra.get(place, "") + (typed[b[j][1]] if b[j][0] != " " else "␣")
            continue
        ch, at = a[i]
        place = at + 1
        if j >= 0 and ch == b[j][0]:
            good += ch != " "
        else:
            bad += 1
            state[at] = "miss" if j < 0 else "wrong"
    marks: list[list[str]] = []

    def put(part: str, st: str) -> None:
        if marks and marks[-1][1] == st:
            marks[-1][0] += part
        else:
            marks.append([part, st])
    for i, ch in enumerate(text):
        if i in extra:
            put(extra[i], "extra")
        put(ch, state[i])
    if len(text) in extra:
        put(extra[len(text)], "extra")
    words = [m.group() for m in _WORD.finditer(text)
             if any(s != "ok" for s in state[m.start():m.end()])
             or any(m.start() <= p <= m.end() for p in extra)]
    score = round(100 * good / (good + bad)) if good + bad else 0
    if bad:
        score = min(score, 99)
    return {"score": score, "ok": score >= PASS, "marks": marks, "words": words}


def gaps(item: dict) -> list[list[int]]:
    """Пропуски: примерно треть слов (от 1 до 5), всегда одни и те же; слово урока — среди них."""
    text = item["text"]
    spans = [m.span() for m in _WORD.finditer(text)]
    pool = [s for s in spans if s[1] - s[0] >= 3] or spans
    want = min(5, max(1, round(len(spans) / 3)))
    main = [s for s in pool if _same_word(item["word"], text[s[0]:s[1]])][:1]
    rest = sorted((s for s in pool if s not in main), key=lambda s: _dictation_id(f"{item['id']}{s[0]}"))
    return [list(s) for s in sorted((main + rest)[:want])]


def check_gaps(item: dict, answers: list[str]) -> dict:
    """Проверка пропусков: оценка — по буквам пропущенных слов, остальное предложение показано как есть."""
    text, at = item["text"], 0
    marks: list[list[str]] = []
    words, good, total = [], 0.0, 0
    for k, (x, y) in enumerate(gaps(item)):
        got = check(text[x:y], answers[k] if k < len(answers) else "")
        if x > at:
            marks.append([text[at:x], "given"])
        marks += got["marks"]
        words += got["words"]
        good += got["score"] * (y - x)
        total += y - x
        at = y
    if at < len(text):
        marks.append([text[at:], "given"])
    score = int(good / total + 0.5) if total else 0
    if words:
        score = min(score, 99)
    return {"score": score, "ok": score >= PASS, "marks": marks, "words": words}


def _same_word(word: str, form: str) -> bool:
    """Форма того же слова: совпадает целиком или началом (Haus → Hauses), в том числе после l’ и d’."""
    a, b = word.lower().replace("’", "'"), form.lower().replace("’", "'")
    b = b if "'" in a else b.rsplit("'", 1)[-1] or b
    return a == b or (len(a) >= 4 and b.startswith(a[:max(4, len(a) - 2)]) and len(b) <= len(a) + 3)


def missed_slugs(item: dict, wrong: list[str], words: list[dict]) -> list[str]:
    """Какие карточки вернуть в повторение: слово предложения и слова уровня, написанные с ошибкой."""
    out = [item["slug"]] if any(_same_word(item["word"], w) for w in wrong) else []
    bad = {w.lower().replace("’", "'") for w in wrong}
    bad |= {w.rsplit("'", 1)[-1] for w in bad}
    out += [w["slug"] for w in words if w["label"].lower() in bad and w["slug"] not in out]
    return out[:6]


# ------------------------------------------------------------- род и артикль
OPTIONS = {
    "de": (("m", "der"), ("f", "die"), ("n", "das")),
    "es": (("m", "el"), ("f", "la")),
    "fr": (("m", "le"), ("f", "la"), ("lm", "l’"), ("lf", "l’")),
    "it": (("m", "il"), ("lo", "lo"), ("f", "la"), ("lm", "l’"), ("lf", "l’")),
}
_VOWELS = "aeiouàâäáæèéêëìíîïòóôöœùúûü"
# французское h: перед одним артикль сокращается (l’homme), перед другим нет (le héros)
_H_FULL = set("""hache haine hall hamster hanche handicap hangar harcèlement haricot harnais hasard hauteur haut-parleur
 hernie héros hibou hic hiérarchie hobby hockey hold-up homard honte horde hurlement hâte""".split())
_H_SILENT = set("""habileté habit habitant habitude haleine hallucination hameçon harmonie hébreu hélicoptère hématome
 hémorragie hépatite herbe hercule héritage héritier héroïsme herpès hésitation heure hippopotame histoire hiver
 holocauste hologramme hommage homme homosexualité honneur honnêteté hôpital horaire horizon horloge horreur
 hospice hospitalité hostilité hosto hôte hôtel huile huissier humanité humeur humidité humiliation humilité
 humour hydrogène hygiène hypocrisie hypothèque hypothèse""".split())
#: испанские слова женского рода, которые в единственном числе говорят с el
_EL_AGUA = set("""agua águila ala alba alga alma alza ama ancla arca área arma arpa asa asma aula ave acta aura habla hacha
 hada hambre haya""".split())
_IT_LO = re.compile(r"^(?:s[^aeiouhàèéìòù]|z|gn|ps|pn|x|y|i[aeiou])")
_IT_HARD_I = re.compile(r"^(?:i[aeiou]|j|w|y)")


@lru_cache(maxsize=1)
def _genders() -> dict[str, dict[str, str]]:
    raw = json.loads(Path(__file__).with_name("genders.json").read_text(encoding="utf-8"))
    return {lang: {f"{w}-noun": g for g, line in raw[lang].items() for w in line.split()} for lang in OPTIONS}


def gender_of(lang: str, slug: str) -> str:
    """m | f | n; пусто — слова нет в проверенном списке, тогда не показываем его вовсе."""
    return _genders().get(lang, {}).get(slug, "")


def option_of(lang: str, word: str, gender: str) -> str:
    """Какой артикль верный; пусто — не знаем наверняка."""
    w = word.lower()
    if lang == "fr":
        if w[0] == "h":
            short = True if w in _H_SILENT else False if w in _H_FULL else None
            return "" if short is None else f"l{gender}" if short else gender
        return f"l{gender}" if w[0] in _VOWELS and w != "onze" else gender
    if lang == "it":
        if gender == "m" and _IT_LO.match(w):
            return "lo"
        if (w[0] in _VOWELS or w[0] == "h") and not _IT_HARD_I.match(w):
            return f"l{gender}"
    return gender


def with_article(lang: str, word: str, option: str) -> str:
    if lang == "es" and option == "f" and word.lower() in _EL_AGUA:
        return f"el {word}"
    article = dict(OPTIONS[lang])[option]
    return article + word if article.endswith("’") else f"{article} {word}"


#: окончание → обычный род. Взяты только окончания, верные для 86–100% слов genders.json (проверяет тест)
ENDINGS = {
    "de": {"f": "ung heit keit schaft tion ion tät ik ei enz ie age e", "m": "ling ismus or eur ang",
           "n": "chen ment"},
    "es": {"f": "ción sión dad tad tud ía a", "m": "aje or ismo r o"},
    "fr": {"f": "tion sion té ette ure ence ance ade esse ille elle ise ine ière aine ude ie ée",
           "m": "age ment eau isme oir et ier al eil er in i u"},
    "it": {"f": "zione sione tà a", "m": "ore ale o"},
}


@lru_cache(maxsize=8)
def _rules(lang: str) -> list[tuple[str, str]]:
    rows = [(e, g) for g, line in ENDINGS.get(lang, {}).items() for e in line.split()]
    return sorted(rows, key=lambda x: -len(x[0]))


def hint(lang: str, word: str) -> dict | None:
    """Подсказка по окончанию: {end, article} — «на -ung обычно die»."""
    w = word.lower()
    for end, gender in _rules(lang):
        if w.endswith(end) and len(w) > len(end) + 1:
            return {"end": end, "gender": gender, "article": dict(OPTIONS[lang])[gender]}
    return None


def nouns(lang: str, words: list[dict]) -> list[dict]:
    """Карточки «Рода»: только слова из проверенного списка. ru — перевод, без него помогает пример."""
    out = []
    for w in words:
        gender = gender_of(lang, w["slug"])
        option = option_of(lang, w["label"], gender) if gender else ""
        if option:
            ex = next((x for x in w["examples"] if re.search(rf"\b{re.escape(w['label'])}\b", x["en"])),
                      {"en": "", "ru": ""})      # пример именно с этим словом: Fest, а не fest
            out.append({"id": w["slug"], "key": f"{lp.prefix(lang)}a:{w['slug']}", "word": w["label"], "ru": w["ru"],
                        "example": ex, "gender": gender, "option": option})
    return out


def answer(lang: str, card: dict, option: str) -> dict:
    """Ответ на карточку рода. exception — слово против правила окончания; el — «el agua», хотя род женский."""
    rule = hint(lang, card["word"])
    full = with_article(lang, card["word"], card["option"])
    return {"ok": option == card["option"], "option": card["option"], "gender": card["gender"], "full": full,
            "hint": rule, "exception": bool(rule) and rule["gender"] != card["gender"],
            "el": lang == "es" and card["gender"] == "f" and full.startswith("el ")}


# ------------------------------------------------------- звуки и смысл фразы
@lru_cache(maxsize=1)
def _contrasts() -> dict[str, Any]:
    return json.loads(Path(__file__).with_name("contrasts.json").read_text(encoding="utf-8"))


def _coin(text: str) -> int:
    """0 или 1, всегда одинаково для одного текста: порядок ответов нельзя предсказать, но он не скачет."""
    return hashlib.sha1(text.encode("utf-8")).digest()[0] & 1


def _two_rounds(pairs: list[tuple[dict, dict]]) -> list[dict]:
    """Из каждой пары — два задания. Сначала по одному от каждой, потом второе: сосед не подсказывает ответ."""
    first = [p[_coin(p[0]["id"])] for p in pairs]
    return first + [p[1 - _coin(p[0]["id"])] for p in pairs]


def sounds(lang: str) -> list[dict]:
    """Слово на слух и два похожих варианта; контрасты идут вперемешку. От уровня не зависят."""
    groups = _contrasts()["sounds"].get(lang, [])
    pairs = []
    for i in range(max((len(g["pairs"]) for g in groups), default=0)):
        for g in groups:
            if i < len(g["pairs"]):
                a, ru_a, b, ru_b = g["pairs"][i]
                pairs.append(tuple({"id": f"{a}|{b}|{n}", "key": f"{lp.prefix(lang)}s:{a}|{b}|{n}", "text": (a, b)[n],
                                    "options": [a, b], "means": [ru_a, ru_b], "right": n, "title": g["title"]}
                                   for n in (0, 1)))
    return _two_rounds(pairs)


def meanings(lang: str, level: str) -> list[dict]:
    """Фраза и два толкования: выбрать верное можно, только заметив форму. mate — фраза-двойник для сравнения."""
    levels = _contrasts()["meaning"].get(lang, {})
    pairs = []
    for rule in levels.get(lp.base_level(level)) or levels.get("B2", []):
        for a, ru_a, b, ru_b in rule["pairs"]:
            swap = _coin(a + b)
            both = ((a, ru_a), (b, ru_b))
            options = [both[swap][1], both[1 - swap][1]]
            pairs.append(tuple({"id": _dictation_id(both[n][0]), "key": f"{lp.prefix(lang)}m:{_dictation_id(both[n][0])}",
                                "text": both[n][0], "options": options, "right": n ^ swap, "why": rule["why"],
                                "mate": {"text": both[1 - n][0], "ru": both[1 - n][1]}} for n in (0, 1)))
    return _two_rounds(pairs)


def choose(card: dict, option: str) -> dict:
    """Ответ «Звуков» и «Смысла»: option — номер варианта «0» или «1»."""
    return {"ok": option == str(card["right"]), "right": card["right"]} | {k: card[k] for k in ("why", "mate") if k in card}


# -------------------------------------------------------- повтор за диктором
def heard(text: str, variants: list[str]) -> dict:
    """Лучший из вариантов распознавания: {score, ok, heard, words}. words — что прозвучало иначе."""
    best = {"score": 0, "ok": False, "heard": "", "words": []}
    for v in variants:
        got = check(text, v)
        if v.strip() and (got["score"] > best["score"] or not best["heard"]):
            best = {"score": got["score"], "ok": got["ok"], "heard": v.strip(), "words": got["words"]}
    return best


def pick(lang: str, level: str, name: str, words: list[dict]) -> list[dict]:
    """Все задания тренажёра для слов уровня или урока."""
    if name == SOUNDS:
        return sounds(lang)
    if name == MEANING:
        return meanings(lang, level)
    return nouns(lang, words) if name == GENDER else sentences(lang, level, words, "d" if name == DICTATION else "v")


def public(lang: str, name: str, card: dict, rec: dict[str, Any] | None = None) -> dict:
    """Карточка для экрана: где ответ выбирают — без ответа. В «Звуках» text нужен голосу, на экране его нет."""
    seen = {"again": bool((rec or {}).get("sortUnknown")), "known": bool((rec or {}).get("known"))}
    if name == GENDER:
        return {k: card[k] for k in ("id", "word", "ru", "example")} | seen | {"hint": hint(lang, card["word"])}
    if name in CHOICE:
        return {k: card[k] for k in ("id", "text", "options", "means", "title") if k in card} | seen
    return {k: card[k] for k in ("id", "text", "ru")} | seen | ({"gaps": gaps(card)} if name == DICTATION else {})
