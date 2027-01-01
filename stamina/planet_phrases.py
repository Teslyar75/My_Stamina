"""Приказы терраформеру: три ступени сложности на пяти языках и их значение на языке интерфейса. Без Tk.

1. «Plant a tree.»  2. «Go to the hill and plant a tree.»  3. «Go to the hill, plant a tree and come back.»
Машина делает ровно то, что сказано: едет к вещи, которая уже стоит на планете, строит рядом, возвращается.

Артикли, роды и падежи строятся по таблицам: готовых фраз нет, поэтому любая пара вещей даёт верный приказ.
"""
from __future__ import annotations

from difflib import SequenceMatcher
from functools import lru_cache

from stamina.planet_valley import THINGS, plain_words, word

LEVELS = (1, 2, 3)              # ступень и есть её баллы
POND = "water"                  # озеро есть на площадке с самого начала
#: Что терраформер делает с вещью.
VERBS = {
    "plant": ("tree", "flower", "grass", "seed", "root", "bush"),
    "build": ("road",),
    "dig": ("lake", "valley", "cave"),
    "make": ("river", "mountain", "hill", "island", "sea", "wave", "cloud", "rain", "snow", "wind"),
    "show": ("sun", "moon", "star"),
    "bring": ("water", "stone", "earth", "sand", "clay", "apple", "lemon", "pear", "nut", "leaf", "berry", "mushroom", "bird", "butterfly", "fish", "duck", "frog",
              "cat", "dog", "horse", "cow", "sheep", "pig", "rabbit", "bear"),
}
VERB_OF = {t: v for v, things in VERBS.items() for t in things}
_VERB = {
    "en": {"plant": "plant", "build": "build", "dig": "dig", "make": "make", "show": "show", "bring": "bring"},
    "de": {"plant": "pflanze", "build": "baue", "dig": "grab", "make": "mach", "show": "zeig", "bring": "bring"},
    "fr": {"plant": "plante", "build": "construis", "dig": "creuse", "make": "fais", "show": "montre", "bring": "apporte"},
    "es": {"plant": "planta", "build": "construye", "dig": "cava", "make": "haz", "show": "muestra", "bring": "trae"},
    "it": {"plant": "pianta", "build": "costruisci", "dig": "scava", "make": "fai", "show": "mostra", "bring": "porta"},
    "ru": {"plant": "посади", "build": "построй", "dig": "вырой", "make": "сделай", "show": "покажи", "bring": "принеси"},
    "uk": {"plant": "посади", "build": "побудуй", "dig": "вирий", "make": "зроби", "show": "покажи", "bring": "принеси"},
}
#: Род в de, fr, es, it.
_GENDER = {
    "tree": "mmmm", "flower": "fffm", "grass": "nfff", "water": "nfff", "river": "mfmm",
    "sun": "fmmm", "moon": "mfff", "star": "mfff", "cloud": "fmff", "rain": "mfff", "bird": "mmmm", "fish": "mmmm",
    "mountain": "mfff", "stone": "mfff", "road": "ffff",
    "apple": "mfff", "wind": "mmmm", "snow": "mfff", "butterfly": "mmff", "island": "ffff", "duck": "fmmf",
    "frog": "mfff", "lemon": "fmmm",
    "cat": "fmmm", "dog": "mmmm",
    "horse": "nmmm", "cow": "ffff", "sheep": "nmff", "pig": "nmmm", "rabbit": "nmmm", "bear": "mmmm",
    "sand": "mmff", "clay": "mfff", "earth": "ffff", "hill": "mfff", "valley": "nfmf", "cave": "ffff", "root": "ffff", "seed": "mffm", "lake": "mmmm", "sea": "nfmm", "wave": "ffff", "pear": "ffff", "nut": "ffff", "bush": "mmmm", "leaf": "nfff", "berry": "ffff", "mushroom": "mmmm"
}
#: Одно на всех или не считается штуками: с определённым артиклем.
_THE = {"sun", "moon", "water", "grass", "rain", "snow", "wind", "earth", "sand", "clay"}
#: Русский: род, винительный, дательный («к дому»). Украинский: род, винительный, родительный («до будинку»).
_RU = {k: tuple(v.split()) for k, v in {
    "tree": "n дерево дереву", "flower": "m цветок цветку", "grass": "f траву траве", "water": "f воду воде",
    "river": "f реку реке", "sun": "n солнце солнцу",
    "moon": "f луну луне", "star": "f звезду звезде", "cloud": "n облако облаку", "rain": "m дождь дождю",
    "bird": "f птицу птице", "fish": "f рыбу рыбе",
    "mountain": "f гору горе", "stone": "m камень камню",
    "road": "f дорогу дороге", "apple": "n яблоко яблоку", "wind": "m ветер ветру",
    "snow": "m снег снегу", "butterfly": "f бабочку бабочке", "island": "m остров острову", "duck": "f утку утке",
    "frog": "f лягушку лягушке",
    "lemon": "m лимон лимону",

    "cat": "f кошку кошке", "dog": "f собаку собаке", "horse": "f лошадь лошади", "cow": "f корову корове",
    "sheep": "f овцу овце", "pig": "f свинью свинье", "rabbit": "m кролика кролику", "bear": "m медведя медведю",
    "sand": "m песок песку", "clay": "f глину глине", "earth": "f землю земле", "hill": "m холм холму", "valley": "f долину долине", "cave": "f пещеру пещере", "root": "m корень корню", "seed": "n семя семени", "lake": "n озеро озеру", "sea": "n море морю", "wave": "f волну волне", "pear": "f грушу груше", "nut": "m орех ореху", "bush": "m куст кусту", "leaf": "m лист листу", "berry": "f ягоду ягоде", "mushroom": "m гриб грибу"}.items()}
_UK = {k: tuple(v.split()) for k, v in {
    "tree": "n дерево дерева", "flower": "f квітку квітки", "grass": "f траву трави", "water": "f воду води",
    "river": "f річку річки", "sun": "n сонце сонця",
    "moon": "m місяць місяця", "star": "f зірку зірки", "cloud": "f хмару хмари", "rain": "m дощ дощу",
    "bird": "m птаха птаха", "fish": "f рибу риби",
    "mountain": "f гору гори", "stone": "m камінь каменя",
    "road": "f дорогу дороги", "apple": "n яблуко яблука", "wind": "m вітер вітру",
    "snow": "m сніг снігу", "butterfly": "m метелика метелика", "island": "m острів острова", "duck": "f качку качки",
    "frog": "f жабу жаби",
    "lemon": "m лимон лимона",

    "cat": "f кішку кішки", "dog": "m собаку собаки", "horse": "m коня коня", "cow": "f корову корови",
    "sheep": "f вівцю вівці", "pig": "f свиню свині", "rabbit": "m кролика кролика", "bear": "m ведмедя ведмедя",
    "sand": "m пісок піску", "clay": "f глину глини", "earth": "f землю землі", "hill": "m пагорб пагорба", "valley": "f долину долини", "cave": "f печеру печери", "root": "m корінь кореня", "seed": "f насінину насінини", "lake": "n озеро озера", "sea": "n море моря", "wave": "f хвилю хвилі", "pear": "f грушу груші", "nut": "m горіх горіха", "bush": "m кущ куща", "leaf": "m листок листка", "berry": "f ягоду ягоди", "mushroom": "m гриб гриба"}.items()}


def _vowel(w: str) -> bool:
    return plain_words(w)[0][0] in "aeiou" or w == "herbe"


def _gender(thing: str, lang: str) -> str:
    return _GENDER[thing][("de", "fr", "es", "it").index(lang)]


def _what(thing: str, lang: str) -> str:
    """Что сделать: «a tree», «einen Baum», «дерево»."""
    w, the = word(thing, lang), thing in _THE
    if lang in ("ru", "uk"):
        return (_RU if lang == "ru" else _UK)[thing][1]
    if lang == "en":
        return (f"the {w}" if thing in ("sun", "moon") else w) if the else f"{'an' if _vowel(w) else 'a'} {w}"
    g = _gender(thing, lang)
    if lang == "de":
        if the:                         # «mach Regen», но «zeig die Sonne»
            return f"{ {'m': 'den', 'f': 'die', 'n': 'das'}[g]} {w}" if thing in ("sun", "moon") else w
        return f"{ {'m': 'einen', 'f': 'eine', 'n': 'ein'}[g]} {'Bären' if thing == 'bear' else w}"
    if lang == "fr":
        if the:                         # «montre le soleil», «fais du pain»
            if thing in ("sun", "moon"):
                return {"m": "le ", "f": "la "}[g] + w
            return ("de l'" if _vowel(w) else {"m": "du ", "f": "de la "}[g]) + w
        return {"m": "un ", "f": "une "}[g] + w
    if the:
        return {"m": "el " if lang == "es" else "il ", "f": "la "}[g] + w if thing in ("sun", "moon") else w
    if lang == "es":
        return {"m": "un ", "f": "una "}[g] + w
    return {"m": "un ", "f": "un'" if _vowel(w) else "una "}[g] + w


def _go(anchor: str, lang: str) -> str:
    """«go to the house», «fahr zum Haus», «поезжай к дому»."""
    w = word(anchor, lang)
    if lang == "ru":
        return f"поезжай к {_RU[anchor][2]}"
    if lang == "uk":
        return f"їдь до {_UK[anchor][2]}"
    if lang == "en":
        return f"go to the {w}"
    g = _gender(anchor, lang)
    if lang == "de":
        return f"fahr {'zur' if g == 'f' else 'zum'} {'Bären' if anchor == 'bear' else w}"
    if lang == "fr":
        return "va " + ("à l'" if _vowel(w) else {"m": "au ", "f": "à la "}[g]) + w
    if lang == "es":
        return f"ve {'al' if g == 'm' or anchor == 'water' else 'a la'} {w}"
    return "vai " + ("all'" if _vowel(w) else {"m": "al ", "f": "alla "}[g]) + w


_AND = {"en": "and", "de": "und", "fr": "et", "es": "y", "it": "e", "ru": "и", "uk": "і"}
_BACK = {"en": "come back", "de": "komm zurück", "fr": "reviens", "es": "vuelve", "it": "torna", "ru": "вернись", "uk": "повернись"}


def sentence(thing: str, lang: str, level: int, anchor: str = POND) -> str:
    """Приказ ступени level. anchor — вещь, что уже стоит на планете."""
    do = f"{_VERB[lang][VERB_OF[thing]]} {_what(thing, lang)}"
    if level >= 3:
        do = f"{_go(anchor, lang)}, {do} {_AND[lang]} {_BACK[lang]}"
    elif level == 2:
        do = f"{_go(anchor, lang)} {_AND[lang]} {do}"
    return do[0].upper() + do[1:] + "."


#: Родительный по-русски: «возле дома». Украинский родительный — третье слово в _UK.
_RU_NEAR = dict(zip(*[iter("""
    tree дерева flower цветка grass травы water воды river реки   sun солнца
    moon луны star звезды cloud облака rain дождя bird птицы fish рыбы
      mountain горы stone камня road дороги apple яблока  wind ветра
    snow снега butterfly бабочки island острова duck утки  frog лягушки
      lemon лимона
    cat кошки dog собаки horse лошади cow коровы sheep овцы pig свиньи rabbit кролика bear медведя
    sand песка clay глины earth земли hill холма valley долины cave пещеры root корня seed семени lake озера sea моря wave волны pear груши nut ореха bush куста leaf листа berry ягоды mushroom гриба
""".split())] * 2))


def _the(thing: str, lang: str) -> str:
    """Вещь как подлежащее: «the house», «das Haus», «дом»."""
    w = word(thing, lang)
    if lang in ("ru", "uk"):
        return w
    if lang == "en":
        return f"the {w}"
    g = _gender(thing, lang)
    if lang == "de":
        return {"m": "der ", "f": "die ", "n": "das "}[g] + w
    if lang == "es":
        return ("el " if g == "m" or thing == "water" else "la ") + w
    return ("l'" if _vowel(w) else {"m": "le " if lang == "fr" else "il ", "f": "la "}[g]) + w


def _near(thing: str, lang: str) -> str:
    """«near the house», «neben dem Haus», «возле дома»."""
    w = word(thing, lang)
    if lang == "ru":
        return f"возле {_RU_NEAR[thing]}"
    if lang == "uk":
        return f"біля {_UK[thing][2]}"
    if lang == "en":
        return f"is near the {w}"
    g = _gender(thing, lang)
    if lang == "de":
        return f"ist neben {'der' if g == 'f' else 'dem'} {'Bären' if thing == 'bear' else w}"
    if lang == "fr":
        return "est près " + ("de l'" if _vowel(w) else {"m": "du ", "f": "de la "}[g]) + w
    if lang == "es":
        return f"está cerca {'del' if g == 'm' or thing == 'water' else 'de la'} {w}"
    return "è vicino " + ("all'" if _vowel(w) else {"m": "al ", "f": "alla "}[g]) + w


_SEE = {"en": "I see", "de": "Ich sehe", "fr": "Je vois", "es": "Veo", "it": "Vedo", "ru": "Я вижу", "uk": "Я бачу"}
_GREEN = {"en": "The planet is green and beautiful.", "de": "Der Planet ist grün und schön.", "fr": "La planète est verte et belle.",
          "es": "El planeta es verde y bonito.", "it": "Il pianeta è verde e bello.",
          "ru": "Планета зелёная и красивая.", "uk": "Планета зелена і гарна."}


def report(kind: str, lang: str, things: tuple[str, ...] = ()) -> str:
    """Доклад о построенном: see — «вижу дом, дерево и реку», near — «дерево возле дома», green — о планете целиком."""
    if kind == "see":
        *head, last = (_what(t, lang) for t in things)
        return f"{_SEE[lang]} {', '.join(head)} {_AND[lang]} {last}."
    if kind == "near":
        out = f"{_the(things[0], lang)} {_near(things[1], lang)}."
        return out[0].upper() + out[1:]
    return _GREEN[lang]


def frame(thing: str, lang: str, level: int, anchor: str = POND) -> str:
    """То же с пропуском на месте вещи: само слово пилот помнит."""
    full, w = sentence(thing, lang, level, anchor), "Bären" if (thing, lang) == ("bear", "de") else word(thing, lang)
    what = _what(thing, lang)
    return full.replace(what, what.replace(w, "____")) if what in full else full.replace(w, "____")


#: Равноправные обороты сводим к одному. Слова уже без знаков над буквами.
_SAME = {"en": (("i can see ", "i see "), ("next to ", "near "), ("drive to ", "go to "), ("move to ", "go to "), ("create ", "make "), ("return ", "come back "), ("go back ", "come back "), ("show me ", "show ")),
         "de": (("in der nahe von ", "neben "), ("fahre ", "fahr "), ("geh ", "fahr "), ("gehe ", "fahr "), ("bau ", "baue "), ("grabe ", "grab "), ("mache ", "mach "), ("zeige ", "zeig "),
                ("zeig mir ", "zeig "), ("bringe ", "bring "), ("komme zuruck ", "komm zuruck ")),
         "fr": (("cree ", "fais "), ("montre moi ", "montre "), ("retourne ", "reviens ")),
         "es": (("yo veo ", "veo "), ("excava ", "cava "), ("crea ", "haz "), ("muestrame ", "muestra "), ("regresa ", "vuelve "), ("y vuelve ", "y vuelve ")),
         "it": (("io vedo ", "vedo "), ("crea ", "fai "), ("fa ", "fai "), ("mostrami ", "mostra "), ("ritorna ", "torna "), ("va ", "vai "))}


@lru_cache(maxsize=None)
def spoken(lang: str) -> frozenset[str]:
    """Все слова приказов языка: услышанное из них — точно это слово, а не искажённое соседнее («und» — не «Hund»)."""
    return frozenset(w for t in THINGS for n in LEVELS for w in plain_words(sentence(t, lang, n, "stone" if t != "stone" else POND)))


def call(name: str, order: str, lang: str = "") -> str:
    """Приказ по имени: «Max, plant a tree.»"""
    return f"{name}, {order[0].lower()}{order[1:]}"


def without_name(text: str, name: str) -> tuple[str, bool]:
    """(приказ без обращения, было ли обращение). Распознаватель слышит имя неточно, поэтому хватает сходства."""
    first, _sep, rest = text.strip().replace(",", " ").partition(" ")
    a, b = "".join(plain_words(first)), "".join(plain_words(name))
    if rest and a and (a == b or SequenceMatcher(None, a, b).ratio() >= .6):
        return rest.strip(), True
    return text, False


def _norm(text: str, lang: str) -> str:
    out = " " + " ".join(plain_words(text)) + " "
    for a, b in _SAME.get(lang, ()):
        out = out.replace(" " + a, " " + b)         # замены — только целыми словами
    return out.replace(" ", "")


def same(expected: str, typed: str, lang: str) -> bool:
    """Регистр, знаки препинания и знаки над буквами не важны; артикли и окончания важны."""
    got = _norm(typed, lang)
    return bool(got) and got in {_norm(expected, lang), _norm(expected.translate(str.maketrans({"ä": "ae", "ö": "oe", "ü": "ue"})), lang)}


def wrong_word(expected: str, typed: str) -> str:
    """Первое слово пилота, которое расходится с образцом; пусто — не хватает конца."""
    want = plain_words(expected)
    raw = typed.replace("'", " ").replace("’", " ").split()
    for i, w in enumerate(raw):
        if plain_words(w) != want[i:i + 1]:
            return w.strip(".,!?")
    return ""


assert set(_GENDER) == set(_RU) == set(_UK) == set(THINGS) == set(VERB_OF)
