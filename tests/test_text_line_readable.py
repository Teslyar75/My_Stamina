"""Строка набора читается в любом скине: ровная подложка вместо фото, нужная буква выделена."""
import tkinter as tk

import pytest

from stamina import theme
from stamina.alt_ui import contrast


@pytest.fixture()
def root():
    try:
        r = tk.Tk()
    except tk.TclError:
        pytest.skip("нет дисплея")
    r.geometry("900x260+10+10")
    yield r
    theme.load_theme("spaceship", root=r)
    r.destroy()


@pytest.mark.parametrize("sight", [True, False])
@pytest.mark.parametrize("skin", ["zen_garden", "scriptorium"])
def test_current_letter_stands_out_over_photo(root, skin, sight):
    theme.load_theme(skin, root=root)
    from stamina import hud
    v = hud.Viewport(root)
    v.pack(fill="both", expand=True)
    root.update()
    v.living = True
    v.set_style({"sight": sight})
    v.set_state(text="house fund", index=3, mode="run")
    items = v.find_withtag("txt")
    sheet = items[0]
    assert v.type(sheet) == "rectangle" and v.itemcget(sheet, "fill") == theme.BG2
    assert v.coords(sheet)[2] >= v.winfo_width() - 1
    letter = next(i for i in items if v.type(i) == "text" and v.itemcget(i, "text") == "s")
    x, y = v.coords(letter)
    plate = [i for i in v.find_overlapping(x, y, x, y) if v.type(i) == "rectangle"][-1]
    assert v.itemcget(plate, "fill") == theme.AMBER
    assert contrast(v.itemcget(letter, "fill"), theme.AMBER) >= 4.5
