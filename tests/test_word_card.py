"""Карточка слова: начальная форма, «Знаю / Не знаю», место на экране; удержание в отсеке языка."""
from __future__ import annotations

import time
import tkinter as tk
import types

import pytest

from stamina import word_card
from stamina.english import word_pick
from stamina.ui.experienced import open_leaf
from tests.test_book_tools import pump
from tests.test_experienced_ui import xp_app  # noqa: F401

WORDS = [{"word": w, "slug": w.lower(), "rank": i} for i, w in enumerate(["run", "child", "try", "Haus", "make", "good"], 1)]


def vocab(*extra):
    return types.SimpleNamespace(words=[*WORDS, *extra], ready=True)


@pytest.mark.parametrize("raw, want", [
    ("running", "run"), ("Children’s", "child"), ("tried", "try"), ("making", "make"), ("“", None),
    ("best", "good"), ("run", "run"), ("nothing", None),
])
def test_base_form_is_found(raw, want):
    rec = word_pick.find(vocab(), raw)
    assert (rec and rec["word"]) == want


def test_other_languages_use_the_word_itself():
    v = vocab()
    assert word_pick.find(v, "haus", "de")["word"] == "Haus"
    assert word_pick.find(v, "running", "de") is None
    v.words.append({"word": "running", "slug": "running", "rank": 9})       # словарь дополнился после поиска
    assert word_pick.find(v, "running", "de")
    assert word_pick.find(vocab({"word": "case", "slug": "dev:case", "rank": 1}), "case") is None


@pytest.fixture
def root():
    try:
        r = tk.Tk()
    except tk.TclError:
        pytest.skip("нет дисплея")
    r.geometry("700x400+0+0")
    yield r
    r.destroy()


@pytest.mark.parametrize("opts", [
    {}, {"wraplength": 180}, {"wraplength": 180, "justify": "left", "anchor": "w"}, {"anchor": "ne", "padx": 9, "pady": 7},
])
def test_word_under_the_pointer(root, opts):
    """Каждое слово подписи находится там, где Tk его рисует (сверяем с Text того же вида)."""
    text = "The old ferryman lit a lantern\nand sat down by the water, tired."
    lab = tk.Label(root, text=text, font=("Segoe UI", 12), **opts)
    lab.place(x=0, y=0, width=300, height=170)
    root.update()
    seen = []
    for y in range(3, lab.winfo_height(), 9):           # строка выше 9 точек, буква «a» шире 5
        for x in range(0, lab.winfo_width(), 5):
            w = word_card.word_at(lab, x, y)[0]
            if w and (not seen or seen[-1] != w):
                seen.append(w)
    assert set(seen) == {"The", "old", "ferryman", "lit", "a", "lantern", "and", "sat", "down", "by", "the", "water", "tired"}
    assert word_card.word_at(lab, 1, 1)[0] in ("", "The")
    assert word_card.word_at(tk.Label(root, text="Привет всем"), 5, 5)[0] == ""


def test_card_never_leaves_the_visible_part(root):
    tall = tk.Frame(root, width=700, height=2000)        # экран с прокруткой выше окна
    tall.place(x=0, y=0)
    card = tk.Frame(tall, bg="red")
    line = tk.Label(card, text="перевод", wraplength=200)
    line.pack()
    root.update()
    word_card.settle(card, tall, 690, 390)
    root.update()
    line.configure(text="очень длинный перевод " * 9)    # ответ переводчика пришёл позже
    root.update()
    assert card.winfo_height() > 100
    assert card.winfo_y() >= 0 and card.winfo_y() + card.winfo_height() <= root.winfo_height()
    assert card.winfo_x() + card.winfo_width() <= root.winfo_width()


def test_hold_in_a_language_section(xp_app, monkeypatch):  # noqa: F811
    app = xp_app(slides=False)
    app.geometry("1280x800+0+0")
    open_leaf(app, "english:overview")
    scr = app.screens["english"]
    end = time.time() + 60
    while time.time() < end and not scr._built:
        pump(app, 0.1)
    assert scr._built
    monkeypatch.setattr(app, "get_translator", lambda: types.SimpleNamespace(
        request=lambda *a, **k: None, cached=lambda *a: "UPLINK", poll=lambda: []))
    lab = tk.Label(scr, text="She was making some bread", font=("Segoe UI", 14))
    lab.place(x=200, y=scr.winfo_height() - 60)
    pump(app, 0.3)
    holder = app._word_holder
    x = next(x for x in range(lab.winfo_width()) if word_card.word_at(lab, x, 12)[0] == "making")
    at = {"x": x + 3, "y": 12, "rootx": lab.winfo_rootx() + x + 3, "rooty": lab.winfo_rooty() + 12}
    lab.event_generate("<ButtonPress-1>", **at)
    lab.event_generate("<ButtonRelease-1>", **at)
    pump(app, 0.6)
    assert holder.card is None                            # короткое нажатие ничего не открывает
    lab.event_generate("<ButtonPress-1>", **at)
    pump(app, 0.7)
    card = holder.card
    slug = word_card.word_pick.find(scr.vocab, "making")["slug"]
    assert card is not None and card.sort.slug == slug
    assert card.winfo_rooty() + card.winfo_height() <= app.winfo_rooty() + app.winfo_height()
    card.sort.sort("unknown")
    assert scr.progress.mark(slug) == "unknown"
    card.sort.sort("known")
    assert scr.progress.mark(slug) == "known"
    card.sort.sort("known")
    assert scr.progress.mark(slug) == ""
    holder.close()
    assert holder.card is None


def test_word_from_a_book_goes_to_the_language(xp_app, monkeypatch):  # noqa: F811
    from stamina.mobile_module.service import _load
    from stamina import storage
    app = xp_app(slides=False)
    app._typing_vocab = {"en": vocab()}
    holder = tk.Frame(app)
    row = word_card.SortRow(holder, app, "en", "running", bg="#000", fg="#fff")
    assert row.slug == "run" and "run" in row.note.cget("text")
    row.sort("unknown")
    assert _load(app, storage.DATA_DIR, "en")[1].mark("run") == "unknown"
    lost = word_card.SortRow(holder, app, "en", "zzzz", bg="#000", fg="#fff")
    assert not lost.slug and not lost.btns["known"]._enabled and lost.note.cget("text")


def test_hold_survives_a_skin_change(root):
    """Смена скина возвращает окну исходные обработчики: новый экран должен подключить удержание заново."""
    screen = tk.Frame(root)
    word_card.attach(screen)
    first = root._word_holder
    word_card.attach(tk.Frame(root))
    assert root._word_holder is first
    root.bind("<ButtonPress-1>", "")
    word_card.attach(tk.Frame(root))
    assert root._word_holder is not first and root._word_holder.alive()


def test_teardown_goes_on_when_a_command_dies_midway(root):
    from stamina import reskin
    box = tk.Frame(root)
    late = [tk.Label(box, text=str(i)) for i in range(3)]
    names = [w.register(lambda: None) for w in late]

    class Killer(tk.Frame):
        def destroy(self):                     # сосед по пути снимает чужие таймеры
            for n in names:
                self.tk.deletecommand(n)
            super().destroy()
    first = Killer(box)
    box.children = {first._name: first, **{k: w for k, w in box.children.items() if w is not first}}
    reskin.tear_down(root, box.destroy)
    assert not box.winfo_exists() and not any(w.winfo_exists() for w in late)
