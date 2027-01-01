"""«Оживи планету»: правила вылазки, энергия за учёбу, команды словами и общая с Лабораторией сущность."""
import json
import tkinter as tk
from datetime import date, timedelta
from itertools import product
from types import SimpleNamespace

import pytest

from stamina import lab_data, pilots, planet_model as pm, planet_words as words

STEP = {"l": "left", "r": "right", "u": "up", "d": "down", "D": "dig", "P": "plant"}
#: Найденные перебором решения на три звезды, без лишних ходов за успехи.
SOLVED = {"a1-1": "PDlDlDlDdD", "a1-2": "PDlDdDdDdDrD", "a1-3": "PDdDdDdDdDdDrD", "a1-4": "PrDuDrrrrDrD",
          "a1-5": "uPDrDrDrDdDdDdDdDlP", "a1-6": "DuPDlDrddDrDdDrDrPDrDldD"}
TODAY = date(2026, 12, 31)


@pytest.mark.parametrize("sector", pm.SECTORS, ids=lambda s: s.id)
def test_three_stars_are_reachable(sector):
    assert len(sector.rows) == pm.SIZE and all(len(r) == pm.SIZE for r in sector.rows)
    assert sector.goals == tuple(sorted(sector.goals))
    run = pm.Expedition(sector)
    assert run.stars() == 0
    for ch in SOLVED[sector.id]:
        assert run.act(STEP[ch]) == "ok"
    assert run.stars() == 3 and run.over
    while run.grow():
        pass
    assert run.green == run.forecast() and len(run.green) >= sector.goals[2]


def test_refused_move_costs_nothing():
    run = pm.Expedition(pm.SECTORS[0])
    moves = run.moves
    assert run.act("left") == "ok" and run.act("up") == "spring" and run.act("down") == "ok"
    assert run.act("down") == "ok" and run.act("plant") == "dry"
    assert run.act("dig") == "ok" and run.act("dig") == "dug" and run.act("plant") == "dug"
    assert run.moves == moves - 4
    assert run.robot not in run.water, "русло без источника остаётся сухим"


def test_moves_run_out():
    run = pm.Expedition(pm.SECTORS[0])
    for i in range(run.moves):
        assert run.act("left" if i % 2 else "right") == "ok"
    assert run.over and run.act("left") == "over" and run.stars() == 0


def test_energy_comes_only_from_study():
    state = {}
    assert pm.settle(state, {}, TODAY) == pm.WELCOME
    assert pm.settle(state, {TODAY.isoformat(): 49}, TODAY) == pm.WELCOME
    assert pm.settle(state, {TODAY.isoformat(): 120}, TODAY) == pm.WELCOME + 2
    assert pm.settle(state, {TODAY.isoformat(): 120}, TODAY) == pm.WELCOME + 2, "за одни баллы дважды не платят"
    state["energy"] = 0
    assert pm.settle(state, {TODAY.isoformat(): 5000}, TODAY) == 1, "не больше трёх в день"


def test_energy_is_kept_and_capped():
    state = {"energy": 4, "day": (TODAY - timedelta(days=3)).isoformat(), "counted": 0}
    days = {(TODAY - timedelta(days=i)).isoformat(): 150 for i in range(4)}
    assert pm.settle(state, days, TODAY) == pm.ENERGY_CAP
    assert pm.settle(state, days, TODAY + timedelta(days=60)) == pm.ENERGY_CAP, "за перерыв ничего не отнимается"
    assert pm.xp_to_next({TODAY.isoformat(): 70}, TODAY) == 30 and pm.xp_to_next({TODAY.isoformat(): 150}, TODAY) == 0


def test_every_language_has_every_command():
    for lang in pm.LANGS:
        assert set(words.COMMANDS[lang]) == set(words.ACTIONS)
        for action in words.ACTIONS:
            assert words.understand(lang, words.phrase(lang, action)) == (action, 1), (lang, action)
            for w in words.COMMANDS[lang][action][1]:
                assert words.understand(lang, w) == (action, 1), (lang, w)


@pytest.mark.parametrize("lang, text, want", [
    ("en", "Go left three!", ("left", 3)), ("en", "2 up", ("up", 2)), ("en", "вшп", ("dig", 1)), ("en", "dig 2", None),
    ("en", "left right", None), ("en", "fly", None), ("en", "", None), ("en", "go left 9", None),
    ("de", "geh zwei Schritte nach links", ("left", 2)), ("it", "vai giu", ("down", 1)), ("fr", "va a gauche", ("left", 1)),
])
def test_understand(lang, text, want):
    assert words.understand(lang, text) == want


@pytest.fixture
def pilot(tmp_path, monkeypatch):
    monkeypatch.setattr(pilots, "active_dir", lambda: tmp_path)
    monkeypatch.setattr(pilots, "is_captain", lambda *_a: False)
    today = date.today().isoformat()
    (tmp_path / "english.json").write_text(json.dumps(
        {"words": {"dig": {"known": True}}, "xp": {"total": 60, "by_day": {today: 60}}}), encoding="utf-8")
    (tmp_path / "lang_de.json").write_text(json.dumps(
        {"words": {"links-adv": {"known": True}, "Haus-noun": {"known": True}, "neu-adj": {"known": False}},
         "xp": {"total": 40, "by_day": {today: 40}, "best_streak": 0, "awarded": {}}}), encoding="utf-8")
    return tmp_path


def test_entity_grows_from_every_language(pilot):
    full = lab_data.collect(pilot)
    assert full.other_words == 2 and full.counts()["en"] == 3
    assert full.entity()["growth"] == pytest.approx(1.386, abs=0.001)        # ln(1 + 3)
    assert pm.known_words(pilot, "de") == {"links", "Haus"} and pm.main_lang(pilot) == "en"
    assert pm.xp_by_day(pilot)[date.today().isoformat()] == 100


@pytest.fixture
def game(pilot):
    from stamina.lounge.planet import PlanetGame
    try:
        root = tk.Tk()
    except tk.TclError:
        pytest.skip("нет дисплея")
    root.geometry("1100x700")
    g = PlanetGame(root, on_back=lambda: None, app=None)
    g.pack(fill="both", expand=True)
    root.update()
    yield g
    g.stop()
    root.destroy()


def _type(g, text):
    for ch in text:
        g.on_key(SimpleNamespace(keysym="space" if ch == " " else ch, char=ch, state=0))
    g.on_key(SimpleNamespace(keysym="Return", char="\r", state=0))


def test_expedition_spends_energy_once_until_a_star(game):
    assert game.state["energy"] == pm.WELCOME + 2
    assert not game.open_sector(1), "второй сектор закрыт, пока в первом нет звезды"
    assert game.open_sector(0) and game.state["energy"] == pm.WELCOME + 2, "вход ничего не стоит"
    game.do("left")
    assert game.state["energy"] == pm.WELCOME + 1
    game.open_sector(0)
    game.do("left")
    assert game.state["energy"] == pm.WELCOME + 1, "без звезды повтор бесплатный"
    game.open_sector(0)
    for ch in SOLVED["a1-1"]:
        game.do(STEP[ch])
    while game.run.grow():
        pass
    game._finish()
    assert game.done["stars"] == 3 and game.is_open(1) and not game.state["paid"]
    from stamina.lounge import passed, store
    assert passed.of(type(game), store.load())[0] == 0, "пройденное считают по капсуле"


def test_no_energy_sends_to_study(game):
    game.state["energy"] = 0
    assert not game.open_sector(0) and game.run is None and "XP" in game.msg


def test_typed_commands_teach_the_entity(game):
    game.open_sector(0)
    moves = game.run.moves
    assert game.learned("dig") and not game.learned("left"), "слово, выученное в отсеке, сущность уже знает"
    _type(game, "fly")
    assert game.run.moves == moves
    for text in ("left", "go right", "left", "right", "left"):
        _type(game, text)
    assert game.run.moves == moves - 5 + 1, "пятая верная команда даёт ход"
    game.state["said"]["en:left"] = pm.LEARNED
    assert game.learned("left")
    game.next_lang()
    assert game.lang == "de" and game.learned("left") and not game.learned("dig")


def test_entity_look_follows_knowledge(game):
    from stamina.entity_view import EntityView, thread_count
    assert thread_count(0) < thread_count(4) < thread_count(7) <= thread_count(50)
    view = EntityView(game.canvas, "probe")
    view.place(100, 100, 12, 1.0, {"growth": 2.0, "vitality": 0.5}, {"en": 5})
    few = len(view.items)
    view.place(100, 100, 12, 1.1, {"growth": 6.0, "vitality": 0.5}, {"en": 400})
    assert len(view.items) > few and len(game.canvas.find_withtag("probe")) == len(view.items)


# -- капсула: вид из шлема ---------------------------------------------------------------------
from stamina import planet_valley as pv  # noqa: E402


def test_every_thing_has_a_name_in_every_language():
    assert all(len(row) == len(pv.COLS) and all(row) for row in pv.THINGS.values())
    for lang in pm.LANGS:
        names = [a.lower() for t in pv.THINGS for a in pv.answers(t, lang)]
        assert len(names) == len(set(names)), lang


@pytest.mark.parametrize("thing, lang, typed, want", [
    ("tree", "en", " Tree ", True), ("tree", "en", "екуу", True), ("tree", "fr", "arbre", True), ("star", "fr", "etoile", True),
    ("hill", "de", "huegel", True), ("hill", "de", "hugel", True), ("road", "de", "strasse", True), ("road", "de", "Weg", True),
    ("tree", "en", "three", False), ("tree", "en", "", False), ("tree", "en", "a tree", False),
])
def test_typed_name(thing, lang, typed, want):
    assert pv.matches(thing, lang, typed) is want


def test_sectors_cover_every_thing_once():
    assert list(pv.THEMES) == [s.id for s in pm.SECTORS]
    all_ = [t for theme in pv.THEMES.values() for t in theme]
    assert len(all_) == len(set(all_)) == 48 and set(all_) == set(pv.THINGS)
    assert all(len(t) == pv.PER_FLIGHT for t in pv.THEMES.values())


def test_flight_is_the_theme_and_faded_guests():
    assert sorted(pv.choose("en", "a1-2", {"sun"}, {}, {"sun": 0.3})) == sorted(pv.THEMES["a1-2"]), "сначала вся новая тема"
    said = {f"en:{t}": pv.RECALL for t in pv.THEMES["a1-2"]}
    got = pv.choose("en", "a1-2", {"sun", "tree", "river"}, said, {"sun": 0.3, "tree": 0.95, "river": 0.5})
    assert len(set(got)) == pv.PER_FLIGHT and {"sun", "river"} <= set(got) and "tree" not in got
    assert pv.faded("en", "a1-1", {"sun"}, {"sun": 0.3}) == []


def test_world_takes_after_the_last_known_book(tmp_path):
    def read(*titles):
        (tmp_path / "speedread.json").write_text(json.dumps({"sessions": [{"title": t} for t in titles]}), encoding="utf-8")
        return pv.world_of(tmp_path)
    assert pv.world_of(tmp_path / "нет") == ("desert", "")
    assert read("Дюна", "Гарри Поттер", "Сборник задач") == ("towers", "Гарри Поттер")
    assert read("Treasure Island") == ("ocean", "Treasure Island") and read("Полесье") == ("desert", "")


def test_fog_gathers_slowly_and_never_hides_the_world():
    assert pv.fog({"quiet_days": 2}) == 0 == pv.fog({"quiet_days": -1})
    assert 0 < pv.fog({"quiet_days": 5}) < pv.fog({"quiet_days": 12}) <= pv.fog({"quiet_days": 300}) == 0.7


def _key(game, name):
    game.on_key(SimpleNamespace(keysym=name, char="", state=0))


def _orders(cap, level=0):
    """Отдать все приказы верно и досмотреть, как машина их выполняет."""
    while not cap.flight.built:
        cap.submit(cap.phrase(max(level, cap.level_now)))
    cap.finish_job()


def _tell(cap):
    while not cap.flight.over:
        cap.submit(cap.phrase())


def test_control_work_from_orders_to_report(game):
    assert not game.open_capsule(1), "второй сектор ждёт первого"
    energy = game.state["energy"]
    assert game.open_capsule(0) and game.state["energy"] == energy
    cap = game.capsule
    first = cap.flight.thing
    assert cap.hint() == "" and cap.task().startswith("Max, "), "на экране приказ, а не ответ"
    _type(game, "plant zzz")
    assert cap.flight.thing == first and cap.flight.misses == 1 and game.state["energy"] == energy
    _type(game, pv.word(first, "en"))
    assert cap.flight.misses == 1 and cap.flight.thing == first, "одно слово — не ошибка, но и не приказ"
    _key(game, "Tab")
    assert cap.flight.thing != first and cap.flight.queue[-1] == first
    levels = []
    while not cap.flight.built:
        levels.append(cap.level_now)
        _type(game, f"Max, {cap.phrase()}")
    assert tuple(levels) == pv.PLAN, "сложность растёт постепенно"
    assert cap.flight.points == sum(pv.PLAN) and game.state["energy"] == energy - 1
    cap.finish_job()
    assert [k for k, _t in cap.report] == ["see", "near", "green"]
    _tell(cap)
    assert cap.flight.points == pv.FULL and cap.flight.percent() == 100 and cap.stars == 3
    assert game.valley("a1-1") == 3 and game.total() == pv.FULL and not game.state["paid"] and "100" in cap.orion
    _key(game, "Return")
    assert game.capsule is None and game.index == 1, "выбран следующий сектор"
    from stamina.lounge import passed, store
    assert passed.of(type(game), store.load()) == (1, len(pm.SECTORS))


def test_failed_control_work_names_the_lesson_and_repeats_free(game):
    game.open_capsule(0)
    cap = game.capsule
    while not cap.flight.over:
        cap.submit("no")
        cap.submit("no")
        cap.submit(cap.phrase())
    assert cap.stars == 0 and "«" in cap.orion and game.state["paid"] == ["valley:a1-1"]
    energy = game.state["energy"]
    _key(game, "Return")
    assert game.index == 0 and not game.is_open(1)
    game.open_capsule(0)
    game.capsule.submit(game.capsule.phrase())
    assert game.state["energy"] == energy


def test_order_can_be_raised_but_not_lowered(game):
    game.open_capsule(0)
    cap = game.capsule
    game.known = {pv.word(cap.flight.thing, "en")}
    _key(game, "Down")
    assert cap.level_now == 1
    _key(game, "Up")
    _key(game, "Up")
    assert cap.level_now == 3
    assert not cap.submit(cap.phrase(1)), "простой фразой сложный приказ не отдать"
    cap.submit(cap.phrase(3))
    assert cap.flight.points == 2 and cap.level_now == 1, "сложный после ошибки: 3 - 1"


def test_hint_costs_a_point(game):
    game.open_capsule(0)
    cap = game.capsule
    game.known = set()
    _key(game, "F3")
    assert cap.hint() == cap.phrase(), "незнакомое слово показано сразу"
    cap.submit(cap.phrase())
    assert cap.flight.points == 0 and cap.flight.done
    game.known = {pv.word(cap.flight.thing, "en")}
    _key(game, "F3")
    assert "____" in cap.hint()


def test_terraformer_drives_digs_and_builds(game):
    from stamina import planet_scene as ps
    game.open_capsule(0)
    cap = game.capsule
    start = cap.pos
    thing, level = cap.flight.thing, 2
    cap.submit(cap.phrase(level))
    job = cap.job
    assert job["go"][0] == ps.HOME and len(job["go"]) > 3 and thing not in cap.shown, "сначала дорога, потом постройка"
    assert all(abs(a[0] - b[0]) + abs(a[1] - b[1]) == 1 for a, b in zip(job["go"], job["go"][1:]))
    cap._stand(job["t0"] + job["times"][0] / 2)
    assert cap.pos != start, "едет"
    job["t0"] -= job["times"][0] + 5
    cap.animate()
    cap.animate()
    assert cap.job is None and cap.shown == [thing] and cap.pos == tuple(map(float, job["stop"]))
    assert set(job["go"]) - ps.LAKE_CELLS <= cap.dug, "за машиной остался канал"
    cap.submit(cap.phrase(3))
    cap.finish_job()
    assert cap.pos == tuple(map(float, ps.HOME)), "по приказу вернулся"


def test_water_reaches_only_joined_canals():
    from stamina import planet_scene as ps
    x, y = min(ps.LAKE_CELLS)
    assert ps.watered({(x - 1, y), (x - 2, y), (1, 20)}) == {(x - 1, y), (x - 2, y)}
    assert not set(ps.GROUND) & ps.LAKE_CELLS and ps.HOME not in ps.LAKE_CELLS
    assert ps.HOME in ps.watered({ps.HOME}), "канал начинается у берега"


def test_capsule_hears_the_microphone(game):
    game.open_capsule(0)
    cap = game.capsule
    cap.asr = SimpleNamespace(poll=lambda: events.pop() if events else [], stop=lambda: None)

    def said(text):
        return [[("final", [text] if text else [])]]
    events = [[("level", 0.05), ("partial", "max"), ("final", ["max " + cap.phrase().lower().strip(".")])]]
    cap.animate()
    assert len(cap.flight.done) == 1 and cap.flight.points == 1 and "100 %" in cap.msg
    events = said("")
    cap.animate()
    assert cap.flight.misses == 0, "тишина — не ошибка"
    events = said("completely wrong")
    cap.animate()
    assert cap.flight.misses == 1
    other = next(t for t in pv.THEMES["a1-1"] if t != cap.flight.thing and pp.VERB_OF[t] == pp.VERB_OF[cap.flight.thing]) \
        if cap.flight.thing in ("tree", "flower", "grass", "river", "mountain") else "hill"
    events = said(pp.sentence(other, "en", 1).lower().strip("."))
    cap.animate()
    assert cap.flight.misses == 2, "чужая вещь не засчитана"
    cap.set_level(2)
    events = said(cap.phrase(2).lower().strip("."))
    cap.animate()
    assert cap.flight.misses == 3, "без «вернись» полный приказ не отдан"


def test_name_of_the_terraformer(game):
    assert game.set_name("nova") and game.name == "Nova" and not game.set_name("Макс") and not game.set_name("x")
    game.open_capsule(0)
    assert game.capsule.task().startswith("Nova, ")
    assert pp.without_name("Nova, plant a tree", "Nova") == ("plant a tree", True)
    assert pp.without_name("plant a tree", "Nova") == ("plant a tree", False)


def test_every_language_and_sector_goes_through(game):
    for lang in pm.LANGS:
        game.lang = lang
        for i in (0, 1, 2):
            game.captain = True
            game.open_capsule(i)
            _orders(game.capsule)
            _tell(game.capsule)
            assert game.capsule.stars == 3, (lang, i)


# -- приказы и доклад --------------------------------------------------------------------------
from stamina import planet_lessons as pl, planet_phrases as pp  # noqa: E402


@pytest.mark.parametrize("args, want", [
    (("hill", "es", 1), "Haz una colina."), (("water", "fr", 1), "Apporte de l'eau."), (("sun", "de", 1), "Zeig die Sonne."),
    (("tree", "de", 2, "road"), "Fahr zur Straße und pflanze einen Baum."), (("sand", "it", 1), "Porta sabbia."),
    (("cloud", "fr", 3, "hill"), "Va à la colline, fais un nuage et reviens."), (("island", "it", 1), "Fai un'isola."),
    (("apple", "en", 2), "Go to the water and bring an apple."), (("cave", "de", 1), "Grab eine Höhle."), (("clay", "fr", 1), "Apporte de l'argile."), (("wave", "it", 1), "Fai un'onda."), (("tree", "es", 2), "Ve al agua y planta un árbol."),
    (("tree", "ru", 3, "hill"), "Поезжай к холму, посади дерево и вернись."),
    (("cat", "uk", 2, "cave"), "Їдь до печери і принеси кішку."), (("bear", "de", 1), "Bring einen Bären."),
])
def test_order(args, want):
    assert pp.sentence(*args) == want


@pytest.mark.parametrize("args, want", [
    (("see", "en", ("lake", "apple", "bear")), "I see a lake, an apple and a bear."), (("near", "de", ("road", "cave")), "Die Straße ist neben der Höhle."),
    (("near", "es", ("cave", "water")), "La cueva está cerca del agua."), (("near", "fr", ("tree", "bush")), "L'arbre est près du buisson."),
    (("near", "ru", ("hill", "lake")), "Холм возле озера."), (("green", "it"), "Il pianeta è verde e bello."),
])
def test_report(args, want):
    assert pp.report(*args) == want


def test_genders_agree_with_the_checked_list():
    """languages/genders.json собран там, где совпали два словаря."""
    from pathlib import Path
    raw = json.loads((Path(pv.__file__).parent / "languages" / "genders.json").read_text(encoding="utf-8"))
    checked = 0
    for i, lang in enumerate(("de", "fr", "es", "it")):
        book = {w: g for g, row in raw[lang].items() for w in row.split()}
        for thing in pv.THINGS:
            got = book.get(pv.word(thing, lang).lower())
            if got:
                checked += 1
                assert got == pp._GENDER[thing][i], (lang, thing, got)
    assert checked > 100


@pytest.mark.parametrize("lang, want, typed, ok", [
    ("en", "Go to the house and plant a tree.", "drive to the house and plant a tree", True),
    ("en", "Plant a tree.", "plant tree", False), ("en", "Bring an egg.", "bring a egg", False),
    ("de", "Baue eine Brücke.", "bau eine bruecke", True), ("de", "Pflanze einen Baum.", "pflanze ein baum", False),
    ("fr", "Apporte de l'eau.", "apporte de l’eau", True), ("fr", "Apporte un œuf.", "apporte un oeuf", True),
    ("it", "Vai alla casa e pianta un albero.", "va alla casa e pianta un albero", True),
    ("es", "Haz una nube.", "crea una nube", True),
])
def test_answer_is_checked_with_its_articles(lang, want, typed, ok):
    assert pp.same(want, typed, lang) is ok


def test_first_wrong_word_is_named():
    assert pp.wrong_word("Pflanze einen Baum.", "pflanze ein Baum") == "ein"
    assert pp.wrong_word("Plant a tree.", "plant a") == ""


# -- уроки -------------------------------------------------------------------------------------
def test_lessons_exist():
    from pathlib import Path
    from stamina.english.grammar import lessons
    units = {str(u["n"]) for u in lessons.units()}
    root = Path(pv.__file__).parent / "languages" / "plugins"
    for lang, rows in pl.LESSONS.items():
        ids = units if lang == "en" else {x["id"] for x in _rows(root / lang / "grammar" / "a1.json")}
        assert set(rows) == set(pp.LEVELS) and {lid for lid, _n in rows.values()} <= ids, lang


def _rows(path):
    d = json.loads(path.read_text(encoding="utf-8"))
    return d if isinstance(d, list) else d["lessons"]


def test_path_and_grammar_reach_the_capsule(pilot):
    from zlib import crc32
    from stamina.languages.core.progress import LanguageProgress
    baum = crc32(b"baum-noun") & 0x7FFFFFFF
    (pilot / "path.json").write_text(json.dumps({"v": 1, "progress": {
        f"de:w:{baum}": {"wordBest": 91}, "w:tree": {"examples": {"0": {"best": 85}}}, "w:river": {"wordBest": 40},
        "g:murphy:u108": {"known": True}}}), encoding="utf-8")
    assert "baum" in pl.known_words(pilot, "de") and "fluss" not in pl.known_words(pilot, "de")
    en = pl.known_words(pilot, "en")
    assert {"dig", "tree"} <= en and "river" not in en
    assert pl.passed_levels(pilot, "en") == {2} and pl.passed_levels(pilot, "de") == set()
    LanguageProgress(pilot, "de").record_grammar("a1-14-trennbare-verben", 9, 10)
    assert pl.passed_levels(pilot, "de") == {3}


@pytest.mark.parametrize("sector", pm.SECTORS, ids=lambda s: s.id)
def test_every_sector_draws(game, sector):
    game.captain = True
    assert game.open_capsule(pm.SECTORS.index(sector))
    cap = game.capsule
    _orders(cap)
    _tell(cap)
    game.winfo_toplevel().update()
    assert game.canvas.find_all() and cap.stars == 3


def test_scene_grows_greener():
    pytest.importorskip("PIL")
    from stamina import planet_scene as ps
    def green(n):
        img = ps.paint(320, 200, "desert", list(ps.GROUND[:n]), set(), n / 8, 0.0)
        return sum(g > r + 15 and g > b + 15 for r, g, b in img.get_flattened_data()) if hasattr(img, "get_flattened_data") \
            else sum(g > r + 15 and g > b + 15 for r, g, b in img.getdata())
    assert green(0) < green(3) < green(8)


# -- разговор с Орионом ------------------------------------------------------------------------
class _Voice:
    def __init__(self):
        self.said = []

    def speak(self, text, **_k):
        self.said.append(text)
        return True

    def stop(self): ...

    def speaking(self):
        return False


def _talk(game, reply):
    """Капсула с подставным агентом. Возвращает (капсула, запросы, голос)."""
    from stamina.planet_talk import Talk
    game.open_capsule(0)
    cap, asked, voice = game.capsule, [], _Voice()

    def ask(_rec, prompt):
        asked.append(prompt)
        if isinstance(reply, Exception):
            raise reply
        return SimpleNamespace(reply=reply() if callable(reply) else reply, session="", agent_name="", error="")
    cap.talk = Talk(cap, ask=ask, agent=lambda: {"id": "orion"})
    cap.talk.connected = lambda: True
    cap.talk.call._tts = voice
    return cap, asked, voice


def _wait(game, done):
    import time
    end = time.time() + 5
    while time.time() < end and not done():
        game.update()
        time.sleep(.01)
    assert done()


def test_question_reaches_orion_with_the_facts(game):
    cap, asked, voice = _talk(game, "Перед гласной ставят an, например an egg.")
    game.known = {pv.word(cap.flight.thing, "en")}
    _type(game, "plant zzz")
    points = cap.flight.points, cap.flight.misses
    _type(game, "? почему an")
    _wait(game, lambda: "an egg" in cap.orion and any("an egg" in x for x in voice.said))
    prompt = asked[0]
    assert cap.task() in prompt and "plant zzz" in prompt and "почему an" in prompt and "НЕ показан" in prompt
    assert (cap.flight.points, cap.flight.misses) == points and cap.helped == 0, "вопрос — не ответ и баллов не меняет"


def test_answer_told_by_orion_costs_as_a_hint(game):
    cap, _asked, _voice = _talk(game, lambda: f"Скажите так: {game.capsule.phrase()}")
    _type(game, "? как сказать")
    _wait(game, lambda: "Скажите так" in cap.orion)
    assert cap.helped == 2
    cap.submit(cap.phrase())
    assert cap.flight.points == 0


def test_silent_agent_does_not_stop_the_test(game):
    cap, _asked, _voice = _talk(game, RuntimeError("сеть"))
    _type(game, "? почему")
    _wait(game, lambda: cap.talk.call.state == "error")
    assert cap.submit(cap.phrase()) and cap.flight.points == 1
    game.show_map()
    assert not cap.talk.call.active()


def test_spare_agent_is_enough_to_talk(game, monkeypatch):
    from stamina import orion
    game.open_capsule(0)
    monkeypatch.setattr(orion, "active", lambda: {"id": "orion"})
    monkeypatch.setattr(orion, "can_answer", lambda _r: False)
    monkeypatch.setattr(orion, "spares", lambda _r: [{"id": "b"}])
    assert game.capsule.talk.connected()
    monkeypatch.setattr(orion, "spares", lambda _r: [])
    assert not game.capsule.talk.connected()


def test_without_agent_orion_says_what_to_connect(game):
    game.open_capsule(0)
    cap = game.capsule
    cap.talk.connected = lambda: False
    _key(game, "F4")
    assert "ИИ-агента" in cap.orion and not cap.talk.call.active()


# -- экзаменационный лист: тема «Человек и семья» ----------------------------------------------
from stamina import planet_exam as exam  # noqa: E402


def _prompts():
    from stamina.lounge.planet_sheet import prompts
    return prompts()


@pytest.mark.parametrize("theme", exam.THEMES)
@pytest.mark.parametrize("lang", pm.LANGS)
def test_every_task_accepts_its_own_answer(lang, theme):
    for seed in range(4):
        for part in exam.PARTS:
            tasks = exam.paper(part, lang, "uk", _prompts(), seed, theme)
            assert 2 <= len(tasks) <= 12, part
            for t in tasks:
                if t.kind == "open":
                    if t.answers:
                        mark = exam.judge(t, t.answer)
                        assert all(mark.points) and mark.score() >= 9, (part, mark)
                    continue
                assert t.right(" ".join(t.answer) if t.kind == "spell" else t.answer, lang), t
                assert t.kind != "say" or exam.quality(t.answers, t.answer, lang) == 100
                assert t.kind != "choice" or len(set(t.options)) == len(t.options) and t.answer in t.options


@pytest.mark.parametrize("lang, answer, typed, ok", [
    ("en", "{My name is;I am} Anna", "I'm Anna!", True), ("en", "I am {28;twenty eight} years old", "i am twenty-eight years old", True),
    ("en", "I have two brothers.", "I have 2 brothers", True), ("en", "I have two brothers.", "I have two brother", False),
    ("de", "Ich habe zwei Brüder.", "ich habe zwei brueder", True), ("de", "Ich habe keine Kinder.", "ich habe nicht kinder", False),
    ("fr", "J'ai deux frères.", "j’ai 2 freres", True), ("it", "{;Io} ho due fratelli.", "ho due fratelli", True),
])
def test_exact_answer(lang, answer, typed, ok):
    assert exam.same(exam.expand(answer), typed, lang) is ok


def test_heard_words_may_be_split():
    want = ["Buonasera. Un tavolo per due, per favore."]
    assert exam.quality(want, "buona sera un tavolo per due per favore", "it") == 100
    assert exam.quality(want, "un tavolo per due per favore", "it") == 0


def test_letters_and_numbers():
    assert exam.spelled("Anna", "A, N, N, A") and not exam.spelled("Anna", "Anna") and not exam.spelled("Anna", "a n a")
    assert exam.digits("four seven two nine", "en") == "4729" == exam.digits("47 29", "de")
    assert exam.digits("un deux", "fr") == "12" and exam.digits("de huit zéro quatre six", "fr") == "28046"


def test_story_is_marked_by_content_length_and_language():
    task = exam.paper("story", "en", "ru", _prompts(), 0)[0]
    short = exam.judge(task, "My name is Anna. I am 28.")
    assert sum(short.points) == 2 and short.score() < 5
    full = exam.judge(task, task.answer)
    full.language = 1
    assert full.score() == 8, "содержание 6, объём 1, язык 1"
    assert exam.read_grade('Вот: {"language": 2, "comment": "Хорошо"}') == (2, "Хорошо")
    assert exam.read_grade("не знаю") is None and exam.read_grade('{"language": 9}') is None


def test_letter_points():
    task = exam.paper("letter", "de", "ru", _prompts(), 0)[-1]
    text = "Hallo Paul! Meine Mutter ist Lehrerin und mein Bruder ist zehn Jahre alt. Wie geht es deiner Familie? Hast du Geschwister? Bis bald, Anna"
    assert all(exam.judge(task, text).points)
    assert not exam.judge(task, "Ich habe einen Hund.").points[0]


def test_topic_closes_only_after_spaced_reviews():
    row = exam.sheet({}, "en")
    assert not exam.is_open(row, "test")
    for part in exam.PARTS[:-1]:
        exam.record(row, part, 80, TODAY)
    assert exam.is_open(row, "test")
    exam.record(row, "test", 70, TODAY)
    exam.record(row, "test", 100, TODAY)
    assert row["stage"] == 1 and row["due"] == (TODAY + timedelta(days=1)).isoformat(), "в тот же день повтор не засчитан"
    day = TODAY
    for wait in exam.REPEAT:
        day += timedelta(days=wait)
        assert not exam.closed(row)
        exam.record(row, "test", 65, day)
    assert exam.closed(row) and (day - TODAY).days == 38


def _part(game, part, reply=None):
    """Часть листа с подставным ИИ (reply) или без него."""
    from stamina.planet_talk import Talk
    game.captain = True
    assert game.open_part(exam.PARTS.index(part))
    cap = game.capsule
    if reply is not None:
        cap.talk = Talk(cap, ask=lambda _r, _p: SimpleNamespace(reply=reply), agent=lambda: {"id": "orion"})
    cap.talk.connected = lambda: reply is not None
    return cap


def _do(cap):
    task = cap.flight.task
    if task.kind == "open":
        cap.submit(task.answer or "Hi! " + "My mother and my father like tea. " * 6)
    else:
        cap.submit(" ".join(task.answer) if task.kind == "spell" else task.answer if task.kind != "choice" else str(task.options.index(task.answer) + 1))


@pytest.mark.parametrize("theme", list(exam.THEMES)[1:])
def test_samples_cover_the_whole_task(theme):
    for lang in pm.LANGS:
        for part in ("story", "letter"):
            for task in exam.paper(part, lang, "ru", _prompts(), 0, theme):
                if task.kind == "open":
                    mark = exam.judge(task, task.answer)
                    assert all(mark.points) and mark.words >= task.minimum, (lang, part, mark)


@pytest.mark.parametrize("ui", ["ru", "uk", "en", "de", "fr", "es", "it"])
def test_prompts_never_show_the_markup(ui):
    for lang, theme, part, seed in product([x for x in pm.LANGS if x != ui], exam.THEMES, exam.PARTS, (0, 1)):
        for t in exam.paper(part, lang, ui, _prompts(), seed, theme):
            card = exam.card_text(t.text[5:], ui) if t.text.startswith("card:") else ""
            assert not set("{}") & set("".join([t.prompt, t.line, card, *t.options, *t.answers])), t


@pytest.mark.parametrize("theme", list(exam.THEMES)[1:])
@pytest.mark.parametrize("part", exam.PARTS)
def test_every_part_of_the_next_topics_can_be_flown(game, part, theme):
    game.open_sheet()
    at = list(exam.THEMES).index(theme)
    game.open_theme(theme)
    assert game.theme == theme and at
    cap = _part(game, part)
    while not cap.flight.over:
        _do(cap)
        game.redraw()
    assert exam.sheet(game.state, "en", theme)["best"][part] == cap.flight.percent() >= 90
    assert not exam.sheet(game.state, "en")["best"], "результат другой темы не тронут"
    _key(game, "Return")
    assert game.tab == "ship" and game.theme == theme and not game.reading, "после разговора — к его теме"


@pytest.mark.parametrize("part", exam.PARTS)
def test_every_part_can_be_flown(game, part):
    cap = _part(game, part)
    game.winfo_toplevel().update()
    while not cap.flight.over:
        _do(cap)
        game.redraw()
    row = exam.sheet(game.state, "en")
    assert row["best"][part] == cap.flight.percent() >= (exam.PASS if part != "letter" else 50) and "%" in cap.result
    _key(game, "Return")
    assert game.capsule is None and game.tab == "ship"


def test_exam_is_fuel_and_puts_nothing_on_the_planet(game):
    game.state["energy"] = 0
    assert game.open_part(1), "учёба открыта и без энергии"
    for want in (1, 1):
        cap = game.capsule
        while not cap.flight.over:
            _do(cap)
            game.redraw()
            assert not (cap.shown or cap.places or cap.job or cap.dug), "темы разговоров на планету не попадают"
        assert game.state["energy"] == want, "сданная часть заправляет один раз"
        game.open_part(1)
    assert not game.state["paid"]


def test_exam_is_a_talk_with_orion(game):
    cap = _part(game, "interview")
    line = cap.flight.task.line
    assert cap.asked() == line
    _do(cap)
    texts = [game.canvas.itemcget(i, "text") for i in game.canvas.find_all() if game.canvas.type(i) == "text"]
    assert any("Маргарет: " + line in t and "ПИЛОТ: " in t for t in texts), "говорит кто-то из поселенцев, сказанное остаётся на линии"
    cap = _part(game, "words")
    assert cap.asked().startswith("Как сказать: «")


def test_fuel_never_exceeds_the_tank(game):
    game.state["energy"] = pm.ENERGY_CAP
    cap = _part(game, "read")
    while not cap.flight.over:
        _do(cap)
    assert game.state["energy"] == pm.ENERGY_CAP


@pytest.mark.parametrize("lang, want, heard", [
    ("en", "I like fish", "i do not like fish"), ("en", "I live with my wife", "i live with my parents"), ("en", "I am going in July", "i am going in may"),
    ("en", "I drink coffee with milk", "he drinks coffee with milk"), ("en", "I buy food at the market", "i buy food at the supermarket"),
    ("de", "Wann fahren Sie?", "wohin fahren sie"), ("es", "Me gusta el pescado", "no me gusta el pescado"), ("it", "Mi piace il pesce", "non mi piace il pesce"),
])
def test_voice_does_not_take_another_meaning(lang, want, heard):
    assert exam.quality([want], heard, lang) == 0 and exam.quality([want], want.lower(), lang) == 100


def test_free_phrase_is_decided_by_orion(game):
    cap = _part(game, "rule", '{"accept": true, "comment": "Хорошо сказано."}')
    first = cap.flight.task
    cap.submit("something in my own words")
    assert cap.flight.misses == 1 and "F6" in cap.msg and cap.flight.task is first
    _key(game, "F6")
    _wait(game, lambda: (cap._poll(), cap.flight.i)[1] == 1)
    assert cap.flight.misses == 0 and cap.flight.points == exam.WORTH and "Хорошо" in cap.orion


def test_orion_can_refuse_a_free_phrase(game):
    cap = _part(game, "rule", '{"accept": false, "comment": "Смысл другой."}')
    cap.submit("I like tea")
    _key(game, "F6")
    _wait(game, lambda: (cap._poll(), "Смысл" in cap.orion)[1])
    assert cap.flight.i == 0 and cap.flight.misses == 1 and not cap.flight.points


def test_free_order_in_the_capsule_is_decided_too(game):
    from stamina.planet_talk import Talk
    game.open_capsule(0)
    cap = game.capsule
    cap.talk = Talk(cap, ask=lambda _r, _p: SimpleNamespace(reply='{"accept": true, "comment": ""}'), agent=lambda: {"id": "orion"})
    cap.talk.connected = lambda: True
    cap.submit("could you kindly do it")
    _key(game, "F6")
    _wait(game, lambda: (cap._poll(), len(cap.flight.done))[1] == 1)
    assert cap.flight.points == 1 and cap.flight.misses == 0


def test_story_graded_by_orion(game):
    cap = _part(game, "story", '{"language": 3, "comment": "Отлично."}')
    cap.submit(cap.flight.task.answer)
    assert cap.waiting and cap.flight.i == 0
    _wait(game, lambda: (cap._poll(), cap.flight.i)[1] == 1)
    assert cap.flight.points == 10 and cap.orion == "Отлично."


def test_languages_do_not_mix(game):
    game.state["valleys"]["a1-1"] = 3
    exam.record(exam.sheet(game.state, "en"), "words", 90)
    assert game.studied() == ["en", "de"], "только те, что пилот учит"
    game.next_lang()
    assert game.lang == "de" and game.valley("a1-1") == 0 and not exam.sheet(game.state, "de")["best"]
    game.next_lang()
    assert game.lang == "en" and game.valley("a1-1") == 3
    game.save()
    from stamina.lounge.planet import load_state
    assert load_state()["langs"]["en"]["valleys"] == {"a1-1": 3} and load_state()["langs"]["de"]["valleys"] == {}


def test_sheet_page_keys(game):
    _key(game, "Tab")
    assert game.tab == "ship" and game.reading
    game.show_frame(1)
    _key(game, "Return")
    assert not game.reading and game.theme == "family"
    _key(game, "Down")
    _key(game, "Return")
    assert game.capsule.part == exam.PARTS[1]
    game.open_sheet()
    game.part_index = len(exam.PARTS) - 1
    _key(game, "Return")
    assert game.capsule is None and "60" in game.msg, "проверка закрыта, пока не сданы части"
    _key(game, "BackSpace")
    assert game.tab == "ship" and game.reading, "с темы — к комиксу"
    _key(game, "BackSpace")
    assert game.tab == "planet"


# -- вкладки игры ------------------------------------------------------------------------------
def test_each_tab_keeps_its_own_work(game):
    game.captain = True
    game.open_capsule(0)
    planet = game.capsule
    planet.buf = "plant a"
    game.show_tab("ship")
    assert game.capsule is None and "●" in game.tab_buttons["planet"]._text
    game.open_part(1)
    talk = game.capsule
    _do(talk)
    game.show_tab("planet")
    assert game.capsule is planet and planet.buf == "plant a"
    _key(game, "F7")
    assert game.tab == "ship" and game.capsule is talk and talk.flight.i == 1
    game.show_tab("ship")
    assert game.capsule is None, "повторный щелчок по своей вкладке — к её началу"
    game.show_tab("planet")
    assert game.capsule is planet, "экзамен не сбрасывает вылазку"


def test_hangar_and_laboratory_live_in_tabs(game):
    game.winfo_toplevel().update()
    for tab, kind in (("hangar", "TerraformerBayScreen"), ("lab", "LabScreen")):
        game.show_tab(tab)
        game.winfo_toplevel().update()
        room = game.rooms[tab]
        assert type(room).__name__ == kind and room.winfo_manager() and not game.canvas.winfo_manager()
    game.show_tab("hangar")
    before = game.rooms["hangar"].index
    _key(game, "Right")
    assert game.rooms["hangar"].index != before
    game.show_tab("planet")
    assert game.canvas.winfo_manager() and not game.rooms["lab"].winfo_manager() and not game._room_live


def test_navigation_points_to_the_tabs():
    from stamina import nav
    assert not {"lab", "terraformer"} & set(nav.ZONE_ORDER)
    assert set(nav.GAME_TABS.values()) <= {n for n, _t in nav.PLANET_TABS}
    assert [i for i, _t in nav.sub("lounge:planet")] == ["lounge:planet/planet", "lounge:planet/ship", "lounge:planet/hangar", "lounge:planet/lab"]


def test_game_belongs_to_the_starship_skin(monkeypatch):
    from stamina import nav, theme
    assert nav.fits_skin("planet") and [i for i, _t in nav.sub("lounge:exams")] == ["lounge:planet"]
    assert "lounge:exams" in [i for i, _t in nav.leaves("lounge")]
    monkeypatch.setattr(theme, "theme_id", lambda: "zen_garden")
    assert not nav.fits_skin("planet") and nav.fits_skin("tetris")
    assert not nav.sub("lounge:exams") and "lounge:exams" not in [i for i, _t in nav.leaves("lounge")] and not nav.has_sub("lounge:planet")


def test_other_skins_do_not_open_the_game(monkeypatch):
    import tkinter as tk
    from stamina import theme
    from stamina.lounge.planet import open_from
    from stamina.lounge.screen import LoungeScreen
    said = []
    try:
        root = tk.Tk()
    except tk.TclError:
        pytest.skip("нет дисплея")
    try:
        monkeypatch.setattr(theme, "theme_id", lambda: "old_england")
        app = SimpleNamespace(show=lambda _n: None, screens={}, set_status=lambda text, _c=None: said.append(text), pilot=None, current="lounge")
        app.screens["lounge"] = lounge = LoungeScreen(root, app)
        lounge.show_part("exams")
        assert lounge.part == "games" and not lounge.part_btns["exams"].winfo_manager(), "пустой вкладки в другом скине нет"
        assert "planet" not in [r["id"] for r in lounge._shown] and lounge._shown
        open_from(app, "lab")
        assert lounge.game is None and "Звездолёт" in said[-1]
    finally:
        root.destroy()


# -- комикс «Пилот звездолёта» -----------------------------------------------------------------
from stamina import planet_frames as pf, planet_story as story  # noqa: E402

UIS = ("ru", "uk", "en", "de", "fr", "es", "it")


def _canvas_text(game) -> str:
    return "\n".join(game.canvas.itemcget(i, "text") for i in game.canvas.find_all() if game.canvas.type(i) == "text")


def test_every_topic_is_told_in_every_language():
    from stamina.lounge.planet_sheet import theme_name
    assert list(story.CHAPTERS) == list(exam.THEMES) and set(pf.SPEAKERS) == set(exam.PARTS) and set(pf.SPEAKERS.values()) == set(pf.CAST) - {"captain", "orion"}, "капитан — сам пилот, Орион помогает всем"
    assert pf.speaker("service", "scene") == "betty", "у врача говорит врач"
    assert pf.speaker("study", "scene") == "margaret", "урок ведёт учительница"
    for ch in story.CHAPTERS.values():
        assert {k: len(v) for k, v in ch.items()} == {"title": 7, "start": 7, "signal": 5, "done": 7, "reply": 5, "planet": 7}
    assert set(exam.THEMES) <= {t for t, _w in pf.FRAMES}, "в каждую тему можно войти из комикса"
    assert all(theme_name(t) for t, _w in pf.FRAMES)
    for ui in UIS:
        assert story.prologue(ui) and all(story.name(w, ui) and story.about(w, ui) for w in pf.CAST)


def test_frames_lie_on_their_pages():
    Image = pytest.importorskip("PIL.Image")
    from stamina.lounge.planet_comic import page_file
    for n, boxes in enumerate(pf.BOXES):
        with Image.open(page_file(n)) as img:
            assert img.width * 4 == img.height * 3
        for x1, y1, x2, y2 in boxes:
            assert 0 <= x1 < x2 <= pf.PAGE[0] and 0 <= y1 < y2 <= pf.PAGE[1]


def test_every_hero_has_a_portrait():
    Image = pytest.importorskip("PIL.Image")
    from stamina.lounge.planet_comic import ART
    for who in pf.CAST:
        with Image.open(ART / f"cast_{who}.webp") as img:
            assert img.width == img.height >= 500


def test_planet_on_the_map_comes_alive_with_the_topics(game, tmp_path, monkeypatch):
    pytest.importorskip("PIL.Image")
    from stamina.lounge import planet as screen, planet_comic as comic
    assert [comic.globe_stage(n) for n in range(11)] == [1, 2, 2, 2, 3, 3, 3, 4, 4, 4, 5], "живой — только после всех десяти тем"
    done, real = [], comic.draw_globe
    monkeypatch.setattr(screen, "draw_globe", lambda *a: done.append(a[-1]) or real(*a))
    game.show_map()
    game.redraw()
    exam.sheet(game.state, "en")["stage"] = 1
    game.redraw()
    assert (done[0], done[-1]) == (0, 1)
    for n in range(11):
        assert comic.draw_globe(game.canvas, 100, 100, 50, n), n
    monkeypatch.setattr(comic, "ART", tmp_path)
    assert comic.draw_globe(game.canvas, 100, 100, 50, 0) is None, "нет рисунка — прежний круг"


def test_every_thing_of_the_planet_has_its_picture(game):
    pytest.importorskip("PIL.Image")
    from stamina import planet_valley as pv
    from stamina.lounge import planet_comic as comic
    things = {t for group in pv.THEMES.values() for t in group}
    assert len(things) == 48
    for t in sorted(things):
        for s in (8, 60):
            assert comic.draw_art(game.canvas, t, 100, 100, s, t in pv.SKY), t
    assert not comic.draw_art(game.canvas, "nothing", 100, 100, 60, False), "без картинки — запасной рисунок"


def test_old_terraformer_is_out_of_sight(game):
    from stamina import nav
    assert "trainer" in nav.HIDDEN and not nav.fits_skin("trainer")
    assert "lounge:trainer" not in [i for i, _t in nav.sub("lounge:games")]


def test_game_card_shows_the_comic_cover(game):
    pytest.importorskip("PIL.Image")
    from stamina.lounge.screen import _card_shot
    shot = _card_shot("planet", game.canvas)
    assert shot and round(shot.width() / shot.height(), 1) == 1.8
    assert _card_shot("tetris", game.canvas) is None


def test_pictures_on_the_screen_stay_in_the_store(game):
    pytest.importorskip("PIL.Image")
    from stamina.lounge import planet_comic as comic
    store = {}
    for n in range(5):
        comic._keep(store, ("old",), lambda: "old", 3)      # она на экране: её берут каждый раз
        comic._keep(store, (n,), lambda: n + 1, 3)
    assert ("old",) in store and len(store) == 3


def test_speaker_face_answers_the_pilot(game, monkeypatch):
    pytest.importorskip("PIL.Image")
    from stamina import planet_frames as pf
    from stamina.lounge import planet_comic as comic, planet_sheet as sheet
    for who in set(pf.SPEAKERS.values()):
        assert (comic.ART / f"mood_{who}.webp").is_file(), who
    game.show_tab("ship")
    game.open_theme("family")
    game.open_part(1)
    talk, seen, real = game.capsule, [], comic.draw_face
    monkeypatch.setattr(sheet, "draw_face", lambda *a: seen.append(a[5] if len(a) > 5 else None) or real(*a))
    talk.submit("zzz")
    assert talk.mood == seen[-1] == "bad", "ошибка — собеседник задумался"
    talk.submit(talk.flight.task.answer)
    assert talk.mood == seen[-1] == "good"
    talk.lit -= sheet.GLAD + 1
    talk.animate()
    assert talk.mood == seen[-1] == "", "порадовался и слушает дальше"


def test_topic_ends_only_after_its_exam():
    state = {}
    start = story.page(state, "de", "family", "ru")
    assert start["signal"].startswith("Hallo") and not start["planet"]
    for part in exam.PARTS:
        exam.record(exam.sheet(state, "de"), part, 80, TODAY)
    end = story.page(state, "de", "family", "ru")
    assert end["text"] != start["text"] and "Kapitän" in end["signal"] and end["planet"]
    assert story.passed(state, "de") == ["family"] and not story.passed(state, "en"), "у каждого языка своя история"
    assert story.threads(state) == 1


@pytest.mark.parametrize("ui", ["ru", "en"])
def test_comic_is_leafed_through_to_the_end(game, monkeypatch, ui):
    monkeypatch.setattr(type(game), "ui", staticmethod(lambda: ui))
    col = exam.fam.LANGS.index(ui)
    game.show_tab("ship")
    seen = []
    for at, (_theme, told) in enumerate(pf.FRAMES):
        assert game.frame_at == at and told[col] in _canvas_text(game), "слова рядом с рисунком на языке пилота"
        seen.append(told[col])
        _key(game, "Right")
    assert len(set(seen)) == len(pf.FRAMES) == 45 and game.frame_at == 44 and game.state["frame"] == 44
    for _ in range(50):
        _key(game, "Left")
    assert game.frame_at == -1 and story.name("margaret", ui) in _canvas_text(game), "перед первым кадром — герои"


def test_frame_is_the_door_to_its_topic(game):
    game.show_tab("ship")
    for at, (theme, _words) in enumerate(pf.FRAMES):
        game.reading = True
        game.show_frame(at)
        _key(game, "Return")
        if theme in exam.THEMES:
            assert not game.reading and game.theme == theme
        else:
            assert game.reading and game.frame_at == min(at + 1, len(pf.FRAMES) - 1), "темы ещё нет — листаем дальше"


def test_topic_opens_on_the_first_talk_not_passed(game):
    exam.record(exam.sheet(game.state, "en"), "interview", 90, TODAY)
    game.show_tab("ship")
    game.open_theme("family")
    assert exam.PARTS[game.part_index] == "words" and "90 %" in _canvas_text(game)


def test_finished_chapter_gives_the_entity_a_thread(pilot):
    from stamina import lab_data
    state = {"exam": {"en:family": {"best": {}, "stage": 1, "due": "", "flown": 1}}}
    (pilot / "lounge.json").write_text(json.dumps({"planet": state}), encoding="utf-8")
    assert lab_data.collect(pilot).entity()["chapters"] == 1


@pytest.mark.parametrize("lang", pm.LANGS)
def test_voice_never_takes_an_order_about_another_thing(lang):
    """«Hund» похоже на «und», «sand» — на «and»: чужой приказ всё равно не засчитан, свой — засчитан."""
    from stamina.lounge.planet_capsule import Capsule

    def heard(text, thing, anchor):
        got = []
        cap = object.__new__(Capsule)
        cap.lang, cap.raised, cap.report = lang, 0, [None]
        cap.game = SimpleNamespace(redraw=lambda: None, name="Max")
        cap.flight = SimpleNamespace(thing=thing, done=[anchor], built=False, over=False, told=0, level=1)
        cap._answered = lambda level, *_a: got.append(level)
        cap.heard(["max " + " ".join(pv.plain_words(text))])
        return got[0]
    for things in pv.THEMES.values():
        for said, want, n in product(things, things, pp.LEVELS):
            anchor = next(a for a in (*things, "stone", "tree", "water") if a not in (said, want) and a not in pv.SKY)
            level = heard(pp.sentence(said, lang, n, anchor), want, anchor)
            assert level == (n if said == want else 0), (said, want, n)
