"""«МАГАЗИН»: каталог, экран, меню отсеков, которое прокручивается колесом."""
from __future__ import annotations

import tkinter as tk

import pytest

from stamina import i18n, nav
from stamina.hud import HScrollStrip, VScrollStrip
from stamina.shop import catalog
from tests.test_reskin import app, pump  # noqa: F401 — фикстура


def test_catalog_is_complete():
    assert {a["id"] for a in catalog.APPS} == set(catalog.QR) == {"radio", "player", "reader", "courses", "languages"}
    kinds = {k["id"] for k in catalog.CATALOG["kinds"]}
    for a in catalog.APPS:
        assert a["kind"] in kinds and catalog.icon(a).is_file()
        for value in (a["title"], a["tagline"], a["about"], a["note"], *a["features"]):
            assert set(value) == set(i18n.LANGS) and all(v.strip() for v in value.values())
        for lang in a["shot_langs"]:
            assert all((catalog.MEDIA / f"{a['id']}-{lang}-{n}.jpg").is_file() for n in range(1, a["shots"] + 1))


def test_shots_follow_the_language(monkeypatch):
    radio, player = catalog.app("radio"), catalog.app("player")
    monkeypatch.setattr(i18n, "_lang", "uk")
    assert "-ru-" in catalog.shots(radio)[0].name
    monkeypatch.setattr(i18n, "_lang", "de")
    assert "-en-" in catalog.shots(radio)[0].name and "-ru-" in catalog.shots(player)[0].name
    assert catalog.link(radio).endswith("?app=radio&lang=de")


def test_ribbon_lists_the_showcase():
    assert [i for i, _ in nav.leaves("shop")] == ["shop:all", *(f"shop:{a['id']}" for a in catalog.APPS)]


def _texts(w):
    out = []
    for ch in w.winfo_children():
        for name in ("text",):
            try:
                out.append(str(ch.cget(name)))
            except tk.TclError:
                out.append(str(getattr(ch, "_text", "")))
        out += _texts(ch)
    return out


def _key(name):
    e = tk.Event()
    e.keysym = name
    return e


def test_showcase_and_product_page(app, monkeypatch):  # noqa: F811
    from stamina.languages import screen as lang_screen
    from stamina.mobile_module import phone
    app.show_zone("shop")
    pump(app)
    scr = app.screens["shop"]
    assert list(scr.cards) == [a["id"] for a in catalog.APPS]
    asked = []
    monkeypatch.setattr(phone, "open_dialog", lambda _app, i: asked.append(i))
    monkeypatch.setattr(lang_screen, "open_mobile_module", lambda _app, i: asked.append("try " + i))
    scr._to_phone("reader")
    scr.show("radio")
    pump(app)
    texts = _texts(scr.view.inner)
    assert any(catalog.text(catalog.app("radio")["about"]) == t for t in texts)
    assert nav.current_leaf("shop", scr) == "shop:radio"
    find = lambda w: [w] if getattr(w, "_text", "") == "▶ ПОПРОБОВАТЬ ЗДЕСЬ" else [x for c in w.winfo_children() for x in find(c)]
    find(scr.view.inner)[0].invoke()
    assert asked == ["reader", "try radio"]
    assert scr.on_key(_key("Escape")) == "break" and scr.current == "all"
    assert scr.on_key(_key("Escape")) is None, "с витрины Esc принадлежит кабине"
    assert not app.test_errors


def test_other_goods_get_their_own_shelf(app, monkeypatch):  # noqa: F811
    lang = dict.fromkeys(i18n.LANGS, "Программа")
    extra = dict(catalog.app("radio"), id="desk", kind="pc", title=lang, price="5 €", url="https://example.com/a", shots=0)
    monkeypatch.setattr(catalog, "APPS", [*catalog.APPS, extra])
    monkeypatch.setitem(catalog.CATALOG, "kinds", [*catalog.CATALOG["kinds"], {"id": "pc", "title": lang}])
    app.show_zone("shop")
    scr = app.screens["shop"]
    pump(app)
    assert len(catalog.shelves()) == 2 and "desk" in scr.cards
    scr.show("desk")
    pump(app)
    texts = _texts(scr.view.inner)
    assert any("5 €" in t for t in texts) and not any("QR" in t for t in texts)
    assert catalog.link(extra) == "https://example.com/a"
    assert not app.test_errors


@pytest.mark.parametrize("cls,size", [(HScrollStrip, "200x60"), (VScrollStrip, "100x120")])
def test_long_menu_scrolls_with_the_wheel(cls, size):
    try:
        root = tk.Tk()
    except tk.TclError:
        pytest.skip("нет дисплея")
    try:
        root.geometry(size)
        strip = cls(root)
        strip.pack(fill=tk.BOTH, expand=True)
        rows = []
        for i in range(12):
            b = tk.Label(strip.inner, text=f"ОТСЕК {i}")
            b.pack(side=tk.TOP if strip.vertical else tk.LEFT)
            strip.wire(b)
            rows.append(b)
        root.update()
        assert strip._view()[0] == 0 and strip._more[1].winfo_manager() and not strip._more[0].winfo_manager()
        e = tk.Event()
        e.delta = -120
        assert strip._on_wheel(e) == "break"
        assert strip._view()[0] > 0 and strip._more[0].winfo_manager()
        strip.see(rows[-1])
        assert strip._view()[1] > 0.98
        strip.see(rows[0])
        assert strip._view()[0] == 0
        root.geometry("2000x900")
        root.update()
        e.delta = -120
        strip._on_wheel(e)
        assert strip._view()[0] == 0 and not any(x.winfo_manager() for x in strip._more), "всё на виду — лента стоит"
    finally:
        root.destroy()
