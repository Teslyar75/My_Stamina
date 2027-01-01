"""Команды терраформеру на изучаемом языке: что показать, что сказать и как понять набранное."""
from __future__ import annotations

import re
import unicodedata

ACTIONS = ("left", "right", "up", "down", "dig", "plant")

#: Действие → (полная команда, слова, по которым её узнаём). Первое слово — то, что ищем среди выученных.
COMMANDS: dict[str, dict[str, tuple[str, tuple[str, ...]]]] = {
    "en": {"left": ("go left", ("left",)), "right": ("go right", ("right",)), "up": ("go up", ("up",)),
           "down": ("go down", ("down",)), "dig": ("dig", ("dig",)), "plant": ("plant", ("plant",))},
    "de": {"left": ("geh nach links", ("links",)), "right": ("geh nach rechts", ("rechts",)),
           "up": ("geh nach oben", ("oben", "hoch")), "down": ("geh nach unten", ("unten", "runter")),
           "dig": ("grabe", ("graben", "grabe", "grab")), "plant": ("pflanze", ("pflanzen", "pflanze"))},
    "fr": {"left": ("va à gauche", ("gauche",)), "right": ("va à droite", ("droite",)),
           "up": ("va en haut", ("haut", "monte")), "down": ("va en bas", ("bas", "descends")),
           "dig": ("creuse", ("creuser", "creuse")), "plant": ("plante", ("planter", "plante"))},
    "es": {"left": ("ve a la izquierda", ("izquierda",)), "right": ("ve a la derecha", ("derecha",)),
           "up": ("ve arriba", ("arriba", "sube")), "down": ("ve abajo", ("abajo", "baja")),
           "dig": ("cava", ("cavar", "cava")), "plant": ("planta", ("plantar", "planta"))},
    "it": {"left": ("vai a sinistra", ("sinistra",)), "right": ("vai a destra", ("destra",)),
           "up": ("vai su", ("su", "sali")), "down": ("vai giù", ("giù", "scendi")),
           "dig": ("scava", ("scavare", "scava")), "plant": ("pianta", ("piantare", "pianta"))},
}
FILLERS = {"en": "go move turn to the steps step", "de": "geh gehe fahr fahre nach schritte schritt",
           "fr": "va vas a en pas", "es": "ve a la hacia pasos paso", "it": "vai va a in passi passo"}
NUMBERS = {"en": "one two three four five", "de": "eins zwei drei vier funf", "fr": "un deux trois quatre cinq",
           "es": "uno dos tres cuatro cinco", "it": "uno due tre quattro cinque"}
MAX_STEPS = 5
#: Русская раскладка поверх латинской: «вшп» — это «dig».
_RU = dict(zip("йцукенгшщзхъфывапролджэячсмитьбю", "qwertyuiop[]asdfghjkl;'zxcvbnm,."))


def plain(text: str) -> str:
    """Нижний регистр без знаков над буквами: «Giù!» → «giu»."""
    text = "".join(_RU.get(c, c) for c in text.lower())
    text = "".join(c for c in unicodedata.normalize("NFD", text) if not unicodedata.combining(c))
    return " ".join(re.findall(r"[a-z]+|\d+", text))


def phrase(lang: str, action: str) -> str:
    return COMMANDS[lang][action][0]


def understand(lang: str, text: str) -> tuple[str, int] | None:
    """(действие, сколько раз) или None. «go left», «left three», «3 left»."""
    skip, numbers = set(FILLERS[lang].split()), NUMBERS[lang].split()
    keys = {plain(w): a for a, (_p, words) in COMMANDS[lang].items() for w in words}
    action, count = None, None
    for word in plain(text).split():
        n = numbers.index(word) + 1 if word in numbers else int(word) if word.isdecimal() else None
        if n is not None:
            if count is not None or not 1 <= n <= MAX_STEPS:
                return None
            count = n
        elif word in keys:
            if action is not None:
                return None
            action = keys[word]
        elif word not in skip:
            return None
    if action is None or (count or 1) > 1 and action in ("dig", "plant"):
        return None
    return action, count or 1


def learned(lang: str, action: str, said: int, known: set[str]) -> bool:
    """Усвоила ли сущность команду: слово выучено в отсеке языка или пять раз верно набрано здесь."""
    from stamina.planet_model import LEARNED
    words = {w.lower() for w in COMMANDS[lang][action][1]}
    return said >= LEARNED or bool(words & {k.lower() for k in known})
