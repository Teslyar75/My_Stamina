import tkinter as tk

import pytest

from stamina import wheel_router


@pytest.fixture
def root():
    try:
        r = tk.Tk()
    except tk.TclError:
        pytest.skip("нет дисплея")
    r.geometry("300x200")
    yield r
    r.destroy()


def _scroller(parent):
    cv = tk.Canvas(parent, height=100, yscrollincrement=10)
    sb = tk.Scrollbar(parent, command=cv.yview)
    cv.configure(yscrollcommand=sb.set)
    inner = tk.Frame(cv)
    cv.create_window(0, 0, window=inner, anchor="nw")
    for i in range(40):
        tk.Label(inner, text=f"row {i}").pack()
    inner.update_idletasks()
    cv.configure(scrollregion=cv.bbox("all"))
    cv.pack(fill=tk.BOTH, expand=True)
    return cv, inner


def test_routes_to_nearest_scrollable_ancestor(root):
    wheel_router.install(root)
    cv, inner = _scroller(root)
    root.update()
    lbl = inner.winfo_children()[3]
    assert wheel_router.target(lbl, 1) is cv
    lbl.event_generate("<MouseWheel>", delta=-120)
    root.update()
    assert cv.yview()[0] > 0


def test_at_edge_and_own_binding(root):
    cv, inner = _scroller(root)
    root.update()
    lbl = inner.winfo_children()[0]
    assert wheel_router.target(lbl, -1) is None          # вверх некуда
    lbl.bind("<MouseWheel>", lambda e: "break")
    assert wheel_router._own_wheel(lbl)
    assert wheel_router.direction(type("E", (), {"num": 5, "delta": 0})()) == 1


def test_direction_on_tk8_and_tk9_numbering():
    """X11-колесо: Tk 8.6 нумерует кнопки 4/5, Tk 9 — 8/9.

    На Tk 9 (Windows-сборка этой машины — 9.0.4) прежний разбор знал только 4/5,
    поэтому колесо на кнопках не крутило НИГДЕ: ни ScrollFrame, ни роутер.
    """
    def ev(**kw):
        kw.setdefault("delta", 0)
        return type("E", (), kw)()

    # Tk 8.6: колесо приходит как Button-4 / Button-5
    assert wheel_router.direction(ev(num=4)) == -1
    assert wheel_router.direction(ev(num=5)) == 1
    # Tk 9: те же физические кнопки, но номера 8 / 9
    assert wheel_router.direction(ev(num=8)) == -1
    assert wheel_router.direction(ev(num=9)) == 1
    # Windows/macOS: MouseWheel с delta
    assert wheel_router.direction(ev(num="??", delta=120)) == -1
    assert wheel_router.direction(ev(num="??", delta=-120)) == 1
    # не колесо
    assert wheel_router.direction(ev(num=1, delta=0)) == 0


def test_wheel_over_scrollbar_scrolls_attached_text(root):
    """Колесо над ползунком должно крутить поле, к которому он прицеплен."""
    wheel_router.install(root)
    text = tk.Text(root, height=5)
    bar = tk.Scrollbar(root, command=text.yview)
    text.configure(yscrollcommand=bar.set)
    bar.pack(side=tk.RIGHT, fill=tk.Y)
    text.pack(fill=tk.BOTH, expand=True)
    for i in range(40):
        text.insert("end", f"row {i}\n")
    root.update()

    target = wheel_router.target(bar, 1)
    assert target is not None
    before = text.yview()[0]
    e = type("E", (), {"widget": bar, "delta": -120, "num": 0})()
    wheel_router.route(e)
    root.update()
    assert text.yview()[0] > before


def test_wheel_over_slim_bar_uses_owner_canvas(root):
    wheel_router.install(root)
    cv, inner = _scroller(root)
    root.update()
    bar = tk.Canvas(root, width=10)
    bar.view = type("View", (), {"canvas": cv})()
    bar.pack(side=tk.RIGHT, fill=tk.Y)

    assert wheel_router.target(bar, 1) is cv
    before = cv.yview()[0]
    e = type("E", (), {"widget": bar, "delta": -120, "num": 0})()
    wheel_router.route(e)
    root.update()
    assert cv.yview()[0] > before


def test_install_survives_new_tk_after_destroy():
    """После destroy() новый Tk() снова "." — роутер должен повеситься заново."""
    try:
        first = tk.Tk()
    except tk.TclError:
        pytest.skip("нет дисплея")
    first.geometry("300x200")
    wheel_router.install(first)
    assert wheel_router.installed(first)
    first.destroy()
    nxt = tk.Tk()
    nxt.geometry("300x200")
    try:
        assert not wheel_router.installed(nxt)
        wheel_router.install(nxt)
        assert wheel_router.installed(nxt)
        cv, inner = _scroller(nxt)
        nxt.update()
        inner.winfo_children()[3].event_generate("<MouseWheel>", delta=-120)
        nxt.update()
        assert cv.yview()[0] > 0
        inner.winfo_children()[3].event_generate("<Button-5>")
        nxt.update()
        assert cv.yview()[0] > 0
    finally:
        nxt.destroy()


def test_fast_wheel_and_touchpad_on_tk9(root):
    """Tk 9: сдвиг не в один щелчок приходит как <TouchpadScroll> — раньше он терялся."""
    if root.tk.call("info", "commands", "tk::PreciseScrollDeltas") == "":
        pytest.skip("Tk 8.6")
    wheel_router.install(root)
    wheel_router._rest = 0
    cv, inner = _scroller(root)
    root.update()
    lbl = inner.winfo_children()[3]

    def turn(dy):
        lbl.event_generate("<TouchpadScroll>", delta=dy & 0xFFFF)
        root.update()
        return cv.canvasy(0)
    two = turn(-240)
    assert two > 0
    assert turn(-50) == two and turn(-50) == two         # щелчок ещё не набран
    assert turn(-50) > two
    assert turn(240) < two
