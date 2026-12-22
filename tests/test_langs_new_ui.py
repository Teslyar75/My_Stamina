"""Немецкий, испанский, итальянский и французский — в вёрстке английского отсека.

Пилот: «примени этот новый интерфейс для всех остальных языков отсека, включая работу с карточками».
Каждый язык открывается из «Иностранных языков» тем же экраном, что английский (EnglishScreen(lang=…)):
те же вкладки, хаб «Наборы» со сканером, склад карточек, «учить карточками», «миссия по набору»,
отметки «знаю» / «в отсек». Меняются только данные языка (stamina/english/langpack.py).
"""
import json
import os
import tempfile
import time
import tkinter as tk
from pathlib import Path

import pytest

LANGS = ["de", "es", "it", "fr"]
SUBS = ["overview", "lessons", "sets", "practice", "review", "warehouse", "book", "lists", "log", "settings", "grammar"]


# -- данные языка (без окна) ------------------------------------------------------------
@pytest.mark.parametrize("code", LANGS)
def test_lang_pack_data(code):
    from stamina.english import langpack
    pack = langpack.get(code)
    assert pack.code == code and not pack.is_english
    assert "verbs" not in pack.hub_tabs and {"std", "cefr", "book"} <= set(pack.hub_tabs)
    vocab = pack.make_vocab()
    vocab.load()
    assert not vocab.error, vocab.error
    assert len(vocab.words) > 5000
    assert len(vocab.by_slug) == len(vocab.words), "слово не должно двоиться"
    levels = pack.cefr.available()
    assert levels == ["A1", "A2", "B1", "B2", "C1", "C2"]
    for lv in levels:
        ws = pack.cefr.prepared_view(lv)
        assert ws, lv
        assert all(1 <= len(w["sentences"]) <= 5 for w in ws), lv
        assert vocab.in_set(pack.cefr.SET_ID[lv]), lv
    a1 = pack.cefr.prepared_view("A1")
    # Перевод слова есть не у всех (у it/fr в данных плагина мало глоссов), но у примеров — перевод на RU.
    assert any(w["ru"] for w in a1), "у слов A1 нет ни одного перевода"
    assert sum(1 for w in a1 if any(s["ru"] for s in w["sentences"])) >= len(a1) * 0.9,         "у примеров A1 должен быть перевод"
    assert pack.sets and all(vocab.in_set(s[0]) for s in pack.sets), "пустой частотный набор на экране"
    data = pack.cefr.load("A1")
    assert data["source"]["name"] and data["words"]


@pytest.mark.parametrize("code", LANGS)
def test_lang_progress_keeps_old_file(code, tmp_path):
    """Прогресс — в том же lang_<code>.json, что вёл прежний экран; старые карточки читаются."""
    from stamina.english import langpack
    pack = langpack.get(code)
    path = tmp_path / f"lang_{code}.json"
    path.write_text(json.dumps({
        "words": {"x-noun": {"known": True}},
        "cards": {"y-noun": {"interval": 3, "ease_factor": 2.4, "repetitions": 2,
                             "due_date": "2000-01-01", "last_review": "1999-12-29"}},
        "grammar": {"a1-01": {"score": 0.9}},
        "settings": {"current_set": "top-1000"},
    }), encoding="utf-8")
    cls = langpack.plugin_progress_class()
    p = cls(path, code, pack.all_sets)
    assert p.lang_code == code and p.is_known("x-noun")
    assert p.card("y-noun")["due"] == "2000-01-01" and p.due_cards() == ["y-noun"]
    assert p.grammar_done("a1-01")
    assert p.settings["current_set"] == pack.all_sets[0][0]


# -- экран ----------------------------------------------------------------------------------
def _app():
    from stamina import pilots
    tmp = tempfile.mkdtemp()
    pilots.reset_root(Path(tmp))
    os.environ["APPDATA"] = tmp
    from stamina.cockpit import Cockpit
    try:
        app = Cockpit()
    except tk.TclError:
        pytest.skip("нет дисплея")
    try:
        app.guide.stop()
    except Exception:
        pass
    return app


def _pump(app, seconds):
    t0 = time.time()
    while time.time() - t0 < seconds:
        app.update()
        time.sleep(0.01)


def _visible_content(page):
    out = []

    def walk(w, depth):
        for c in w.winfo_children():
            if c.winfo_ismapped() and c.winfo_height() > 20 and c.winfo_width() > 20:
                out.append(c)
                if depth < 6:
                    walk(c, depth + 1)
    walk(page, 0)
    return out


@pytest.mark.parametrize("code", LANGS)
def test_lang_opens_english_layout_with_cards(code):
    old = os.environ.get("APPDATA")
    app = _app()
    try:
        from stamina.english import warehouse as wh
        from stamina.english.screen import SUBPAGES, EnglishScreen
        app.show("languages")
        ls = app.screens["languages"]
        ls._select_language(code)
        scr = ls.lang_screen
        assert isinstance(scr, EnglishScreen) and scr.lang.code == code
        t0 = time.time()
        while not scr._built and time.time() - t0 < 90:
            _pump(app, 0.1)
        assert scr._built, f"отсек {code} не собрался"
        assert scr.progress.path.name == f"lang_{code}.json"
        assert list(scr.nav) == [n for n, _t in SUBPAGES], "вкладки — как у английского"
        _pump(app, 1.0)
        assert scr.current == "overview"
        assert len(_visible_content(scr.pages["overview"])) >= 3, "ОБЗОР пустой"
        for name in SUBS[1:]:
            scr.show(name)
            _pump(app, 0.8)
            page = scr.pages[name]
            assert page.winfo_ismapped(), f"{code}: вкладка {name} не показана"
            assert len(_visible_content(page)) >= 3, f"{code}: вкладка {name} пустая"
        assert ls.snapshot_place().sub == "grammar"

        # хаб «Наборы»: СТАНДАРТ, CEFR, ИЗ КНИГИ (ГЛАГОЛЫ — пак времён английского)
        scr.show("sets")
        hub = scr.pages["sets"]
        assert list(hub.tab_btns) == ["std", "cefr", "book"]
        for tab in hub.tab_btns:
            hub.show_tab(tab)
            _pump(app, 0.8)
            assert len(_visible_content(hub.pages[tab])) >= 3, f"{code}: вкладка хаба {tab} пустая"

        # сканер: слово из частотного набора языка
        sid = scr.lang.sets[0][0]
        word = scr.vocab.in_set(sid)[0]
        slug = word["slug"]
        scr.open_scanner(slug)
        _pump(app, 0.8)
        split = hub.standard
        assert hub.current == "std" and split.scanner is not None
        assert split.scanner.slug == slug, "сканер не показал слово"
        assert any(w["slug"] == slug for w in scr.vocab.search(word["word"])), "поиск сканера не нашёл слово"

        # «знаю» и «в отсек»
        p = scr.progress
        split._toggle_known(slug)
        assert p.is_known(slug)
        assert wh.count_cards(p, scr.vocab) >= 1, "«знаю» не отправило карточку на склад"
        scr._toggle_list("favorites", slug, None)
        assert "favorites" in p.lists_of(slug)
        scr.show("warehouse")
        _pump(app, 0.8)
        assert len(_visible_content(scr.pages["warehouse"])) >= 3

        # «учить карточками» и «миссия по набору» на CEFR
        hub.open_cefr("A1")
        _pump(app, 1.5)
        assert hub.cefr.items, f"{code}: в блоке A1 нет слов"
        hub.cefr.learn()
        _pump(app, 0.8)
        assert scr.current == "practice"
        assert len(_visible_content(scr.pages["practice"])) >= 3
        scr.show("sets")
        hub.open_cefr("A1")
        _pump(app, 0.5)
        hub.cefr.mission()
        _pump(app, 0.8)
        assert scr.current == "practice"
        # файл прогресса языка на диске
        scr.progress.save()
        assert scr.progress.path.exists()
        ls._show_language_grid()
        assert ls.lang_screen is None
    finally:
        app.destroy()
        if old is None:
            os.environ.pop("APPDATA", None)
        else:
            os.environ["APPDATA"] = old
