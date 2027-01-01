"""«Капсула»: назвал вещь на изучаемом языке — она появилась на планете. Без Tk.

По «Книге пилота»: «Я произношу слово на выученном языке — и долина отвечает светом». Первыми приходят
слова, чьи звёзды в Лаборатории потускнели. Мир берёт черты прочитанных книг, после перерыва в нём туман.
"""
from __future__ import annotations

import random
from pathlib import Path

from stamina import planet_model as pm, planet_words

COLS = ("en", "de", "fr", "es", "it", "ru", "uk")
#: Вещь → слово на языках COLS. Через «/» — равноправные варианты, первый показываем.
THINGS: dict[str, tuple[str, ...]] = {k: tuple(row.split("|")) for k, row in {
    "tree": "tree|Baum|arbre|árbol|albero|дерево|дерево",
    "flower": "flower|Blume|fleur|flor|fiore|цветок|квітка",
    "grass": "grass|Gras|herbe|hierba|erba|трава|трава",
    "water": "water|Wasser|eau|agua|acqua|вода|вода",
    "river": "river|Fluss|rivière/fleuve|río|fiume|река|річка",
    "sun": "sun|Sonne|soleil|sol|sole|солнце|сонце",
    "moon": "moon|Mond|lune|luna|luna|луна|місяць",
    "star": "star|Stern|étoile|estrella|stella|звезда|зірка",
    "cloud": "cloud|Wolke|nuage|nube|nuvola|облако|хмара",
    "rain": "rain|Regen|pluie|lluvia|pioggia|дождь|дощ",
    "bird": "bird|Vogel|oiseau|pájaro|uccello|птица|птах",
    "fish": "fish|Fisch|poisson|pez/pescado|pesce|рыба|риба",
    "mountain": "mountain|Berg|montagne|montaña|montagna|гора|гора",
    "stone": "stone|Stein|pierre|piedra|pietra|камень|камінь",
    "road": "road|Straße/Weg|route|carretera/camino|strada|дорога|дорога",
    "apple": "apple|Apfel|pomme|manzana|mela|яблоко|яблуко",
    "wind": "wind|Wind|vent|viento|vento|ветер|вітер",
    "snow": "snow|Schnee|neige|nieve|neve|снег|сніг",
    "butterfly": "butterfly|Schmetterling|papillon|mariposa|farfalla|бабочка|метелик",
    "island": "island|Insel|île|isla|isola|остров|острів",
    "duck": "duck|Ente|canard|pato|anatra|утка|качка",
    "frog": "frog|Frosch|grenouille|rana|rana|лягушка|жаба",
    "lemon": "lemon|Zitrone|citron|limón|limone|лимон|лимон",
    "cat": "cat|Katze|chat|gato|gatto|кошка|кішка",
    "dog": "dog|Hund|chien|perro|cane|собака|собака",
    "horse": "horse|Pferd|cheval|caballo|cavallo|лошадь|кінь",
    "cow": "cow|Kuh|vache|vaca|mucca|корова|корова",
    "sheep": "sheep|Schaf|mouton|oveja|pecora|овца|вівця",
    "pig": "pig|Schwein|cochon/porc|cerdo|maiale|свинья|свиня",
    "rabbit": "rabbit|Kaninchen/Hase|lapin|conejo|coniglio|кролик|кролик",
    "bear": "bear|Bär|ours|oso|orso|медведь|ведмідь",
    "sand": "sand|Sand|sable|arena|sabbia|песок|пісок",
    "clay": "clay|Ton/Lehm|argile|arcilla|argilla|глина|глина",
    "earth": "earth/soil|Erde|terre|tierra|terra|земля|земля",
    "hill": "hill|Hügel|colline|colina|collina|холм|пагорб",
    "valley": "valley|Tal|vallée|valle|valle|долина|долина",
    "cave": "cave|Höhle|grotte|cueva|grotta|пещера|печера",
    "root": "root|Wurzel|racine|raíz|radice|корень|корінь",
    "seed": "seed|Samen|graine|semilla|seme|семя|насінина",
    "lake": "lake|See|lac|lago|lago|озеро|озеро",
    "sea": "sea|Meer|mer|mar|mare|море|море",
    "wave": "wave|Welle|vague|ola|onda|волна|хвиля",
    "pear": "pear|Birne|poire|pera|pera|груша|груша",
    "nut": "nut|Nuss|noix|nuez|noce|орех|горіх",
    "bush": "bush|Busch/Strauch|buisson|arbusto|cespuglio|куст|кущ",
    "leaf": "leaf|Blatt|feuille|hoja|foglia|лист|листок",
    "berry": "berry|Beere|baie|baya|bacca|ягода|ягода",
    "mushroom": "mushroom|Pilz|champignon|hongo|fungo|гриб|гриб",
}.items()}
SKY = ("sun", "moon", "star", "cloud", "rain", "bird", "wind", "snow", "butterfly")
#: У каждого сектора своя тема: восемь вещей, из которых складывается долина.
THEMES = {
    "a1-1": ("tree", "flower", "grass", "stone", "mountain", "river", "road", "sun"),
    "a1-2": ("moon", "star", "cloud", "rain", "snow", "wind", "bird", "butterfly"),
    "a1-3": ("water", "fish", "lake", "sea", "island", "duck", "wave", "frog"),
    "a1-4": ("earth", "sand", "clay", "hill", "valley", "cave", "root", "seed"),
    "a1-5": ("apple", "lemon", "pear", "nut", "bush", "leaf", "berry", "mushroom"),
    "a1-6": ("cat", "dog", "horse", "cow", "sheep", "pig", "rabbit", "bear"),
}
PER_FLIGHT = 8
PLAN = (1, 1, 1, 2, 2, 2, 3, 3)     # ступени приказов: контрольная усложняется постепенно
REPORT = 3                  # предложений в докладе о построенном
REPORT_POINTS = 2
FULL = sum(PLAN) + REPORT * REPORT_POINTS      # баллов за безошибочную контрольную
GOALS = (10, 16, 19)        # баллов на 1, 2 и 3 звезды
GUESTS = 2                  # потускневшие слова прежних секторов приходят в гости
RECALL = 2                  # столько раз назвал сам — подсказки больше нет
HEARD_OK = 80               # оценка произношения, с которой слово засчитано


def word(thing: str, lang: str) -> str:
    row = THINGS[thing]
    return row[COLS.index(lang if lang in COLS else "en")].split("/")[0]


def answers(thing: str, lang: str) -> tuple[str, ...]:
    return tuple(THINGS[thing][COLS.index(lang)].split("/"))


def plain_words(text: str) -> list[str]:
    """Слова без регистра, знаков препинания и знаков над буквами."""
    return planet_words.plain(text.lower().replace("ß", "ss").replace("œ", "oe").replace("’", "'")).split()


def _key(text: str) -> str:
    return "".join(c for c in "".join(plain_words(text)) if c.isalpha())


def matches(thing: str, lang: str, typed: str) -> bool:
    """Набрано верно; регистр, знаки над буквами и русская раскладка не мешают."""
    got = _key(typed)
    return bool(got) and got in {_key(a) for a in answers(thing, lang)} | {
        _key(a.replace("ä", "ae").replace("ö", "oe").replace("ü", "ue")) for a in answers(thing, lang)}


def faded(lang: str, sector: str, known: set[str], fresh: dict[str, float]) -> list[str]:
    """Вещи прежних секторов, чьи звёзды в Лаборатории потускнели; самые тусклые первыми."""
    low = {k.lower() for k in known}
    old = [t for s in list(THEMES)[:list(THEMES).index(sector)] for t in THEMES[s]]
    dim = [(fresh.get(word(t, lang).lower(), 1.0), t) for t in old if word(t, lang).lower() in low]
    return [t for f, t in sorted(dim) if f < 0.6][:GUESTS]


def choose(lang: str, sector: str, known: set[str], said: dict[str, int], fresh: dict[str, float], seed: int = 0) -> list[str]:
    """Восемь слов вылета: тема сектора и гости. Гость занимает место слова, которое названо чаще всех."""
    rnd = random.Random(f"{lang}:{sector}:{seed}")
    own = list(THEMES[sector])
    rnd.shuffle(own)
    guests = faded(lang, sector, known, fresh)
    # новую тему сначала проходят целиком: гости приходят, когда свои слова уже названы
    spare = [t for t in sorted(own, key=lambda t: -said.get(f"{lang}:{t}", 0)) if said.get(f"{lang}:{t}", 0) >= RECALL]
    for guest, tired in zip(guests, spare):
        own[own.index(tired)] = guest
    return own


class Flight:
    """Контрольная сектора: приказы по плану сложности, затем доклад о построенном."""

    def __init__(self, things: list[str]) -> None:
        self.queue, self.done = list(things), []
        self.size = len(things)
        self.misses = self.tries = 0        # всего и на текущем задании
        self.points = self.told = 0         # баллы и принятые предложения доклада

    @property
    def thing(self) -> str | None:
        return self.queue[0] if self.queue else None

    @property
    def built(self) -> bool:
        """Все приказы отданы, очередь доклада."""
        return not self.queue

    @property
    def over(self) -> bool:
        return self.built and self.told >= REPORT

    @property
    def level(self) -> int:
        """Ступень текущего приказа по плану."""
        return PLAN[min(len(self.done), len(PLAN) - 1)]

    def answer(self, ok: bool, worth: int = 1, shown: int = 0) -> int:
        """Баллы за ответ: ошибка или подсказка снимает один, а показанный целиком ответ — два."""
        got = max(0, worth - max(shown, min(2, self.tries))) if ok else 0
        self.points += got
        if not ok:
            self.misses += 1
            self.tries += 1
            return 0
        self.tries = 0
        if self.queue:
            self.done.append(self.queue.pop(0))
        else:
            self.told += 1
        return got

    def later(self) -> None:
        self.queue.append(self.queue.pop(0))
        self.tries = 0

    def percent(self) -> int:
        return min(100, round(100 * self.points / FULL))

    def stars(self) -> int:
        return sum(self.points >= g for g in GOALS) if self.over else 0


# --------------------------------------------------------------------- мир по книгам
WORLDS = {
    "desert": ("дюн", "dune", "пустын", "desert", "марс", "mars", "sahara", "сахар"),
    "towers": ("поттер", "potter", "магия", "магии", "магическ", "magic", "волшеб", "wizard", "замок", "castle", "hogwarts"),
    "ocean": ("океан", "ocean", "море", "моря", "морск", "sea", "остров", "island", "под водой", "nautilus", "наутилус"),
    "jungle": ("джунгл", "jungle", "лес", "forest", "маугли", "mowgli", "тарзан", "tarzan"),
}


def world_of(folder: Path) -> tuple[str, str]:
    """(облик мира, книга) по последней прочитанной книге с узнаваемой темой; иначе пустыня."""
    from stamina import pilots
    rows = (pilots.read_json(Path(folder) / "speedread.json") or {}).get("sessions")
    for row in reversed(rows if isinstance(rows, list) else []):
        title = str(row.get("title") or "") if isinstance(row, dict) else ""
        starts = " " + "".join(c if c.isalnum() else " " for c in title.lower())
        for world, marks in WORLDS.items():
            if any(" " + m in starts for m in marks):       # начало слова: «лес», но не «полесье»
                return world, title
    return "desert", ""


def fog(entity: dict) -> float:
    """Туман 0…0.7: появляется после двух тихих дней и редеет с каждым названным словом."""
    quiet = entity.get("quiet_days") or 0
    return 0.0 if quiet <= 2 else min(0.7, 0.15 + 0.04 * (quiet - 2))


assert set(pm.LANGS) <= set(COLS)
