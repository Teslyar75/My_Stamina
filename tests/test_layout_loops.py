"""Петли раскладки: карточки не должны бесконечно подгонять свою ширину и мигать."""
import tkinter as tk

import pytest

from stamina import theme


@pytest.fixture()
def root():
    try:
        win = tk.Tk()
    except tk.TclError:
        pytest.skip("нет дисплея")
    theme.init(win)
    win.geometry("900x500+0+0")
    yield win
    win.destroy()


def settle(win, n=30):
    for _ in range(n):
        win.update()


def test_scroll_width_survives_zero_event(root):
    """Tk присылает холсту и событие с шириной 0: содержимое оставалось без ширины."""
    from stamina.english.ui import ScrollFrame
    sf = ScrollFrame(root)
    sf.pack(fill=tk.BOTH, expand=True)
    tk.Label(sf.inner, text="слово").pack()
    settle(root)
    width = sf.canvas.winfo_width()
    assert width > 100
    sf._on_canvas(type("E", (), {"width": 0, "height": 0})())
    settle(root)
    assert int(float(sf.canvas.itemcget(sf._win, "width"))) == width


def test_wrapped_label_does_not_shrink_step_by_step(root):
    """В рамке «по содержимому» подпись ужималась по 4 точки за проход, десятки раз."""
    from stamina.languages.path_page import wrap
    box = tk.Frame(root)
    box.place(x=0, y=0)
    label = wrap(tk.Label(box, text="смотреть, наблюдать, следить; часы, охрана " * 3))
    label.pack(fill=tk.X)
    changes = []
    label.bind("<Configure>", lambda e: changes.append(e.width), add="+")
    settle(root)
    assert len(changes) <= 6, changes


@pytest.mark.parametrize("orientation", ["horizontal", "vertical"])
def test_bubble_ribbon_shows_one_dot_per_item(root, orientation, monkeypatch):
    from stamina import skinkit
    from stamina.ui.timeline import Timeline
    get = skinkit.get
    monkeypatch.setattr(skinkit, "get", lambda name: "bubble" if name == "dash" else get(name))
    canvas = tk.Canvas(root, width=400, height=300)
    canvas.pack()
    settle(root, 3)
    ribbon = Timeline(root, orientation=orientation, surface=canvas, region=lambda: (0, 0, 300, 250), tag="r")
    ribbon.set_items([{"id": f"i{n}", "label": str(n)} for n in range(5)])
    ribbon.set_active("i2")
    centres = []
    for n in range(5):
        items = canvas.find_withtag(f"i{n}")
        assert len(items) == 1, "один пункт — одна точка"
        x0, y0, x1, y1 = canvas.coords(items[0])
        centres.append(((x0 + x1) / 2, (y0 + y1) / 2))
    axis = 1 if orientation == "horizontal" else 0
    assert len({round(c[axis], 1) for c in centres}) == 1, "точки стоят на одной линии"


def test_vocab_cache_is_shared_between_copies(tmp_path):
    from stamina.english import vocab_lazy
    a, b = tmp_path / "a", tmp_path / "b"
    for folder, text in ((a, "[1]"), (b, "[1]")):
        folder.mkdir()
        (folder / "vocab.json").write_text(text, encoding="utf-8")
    assert vocab_lazy.source_stamp(a / "vocab.json") == vocab_lazy.source_stamp(b / "vocab.json")
    (b / "vocab.json").write_text("[2]", encoding="utf-8")
    assert vocab_lazy.source_stamp(a / "vocab.json") != vocab_lazy.source_stamp(b / "vocab.json")
