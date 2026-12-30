"""Поле «Мой перевод» сканера не зацикливает раскладку.

Колонки сканера — grid с uniform. Когда запрошенная ширина переходит через ширину окна, Tk делит
остаток иначе и последняя колонка меняется на 1 пиксель. Поле подбирало кегль ровно по ширине:
у́же на пиксель → кегль меньше → запрос меньше → колонка шире на пиксель → кегль больше → …
Всё это отложенные задачи, поэтому update_idletasks() не возвращался никогда.
"""
import tkinter as tk

import pytest

LIMIT = 60          # подгонок на одну раскладку: обычно 2–4


@pytest.fixture
def root():
    try:
        r = tk.Tk()
    except tk.TclError:
        pytest.skip("нет дисплея")
    r.geometry("760x120")
    yield r
    r.destroy()


def _columns(root, width):
    """Три колонки сканера 6:7:9 (ScannerPage._build_compact); возвращает последнюю."""
    wb = tk.Frame(root, width=width, height=100)
    wb.grid_propagate(False)
    wb.place(x=0, y=0)
    for col, weight in ((0, 6), (1, 7), (2, 9)):
        wb.grid_columnconfigure(col, weight=weight, uniform="sc", minsize=0)
        cell = tk.Frame(wb)
        cell.grid(row=0, column=col, sticky="nsew")
    return cell


def _counted(monkeypatch):
    """Счётчик подгонок; после LIMIT подгонка выключается, чтобы тест упал, а не завис."""
    from stamina.english.ui import WrapEntry
    calls = {"n": 0}
    orig = WrapEntry._fit

    def fit(self):
        calls["n"] += 1
        if calls["n"] <= LIMIT:
            orig(self)
    monkeypatch.setattr(WrapEntry, "_fit", fit)
    return calls


def test_translation_field_settles_when_column_breathes(root, monkeypatch):
    from stamina.english.ui import WrapEntry
    calls = _counted(monkeypatch)
    loops, tried = [], 0
    for width in range(500, 511):               # разный остаток от деления ширины на веса
        cell = _columns(root, width)
        row = tk.Frame(cell)
        row.pack(fill=tk.X)
        label = tk.Frame(row, width=80, height=10)      # подпись «Мой перевод»
        label.pack(side=tk.LEFT)
        field = WrapEntry(row, size=10)
        field.pack(side=tk.LEFT, fill=tk.X, expand=True)
        for text in ("0000000i", "0000000t", "0000000n", "0000000"):
            field.delete(0, "end")
            field.insert(0, text)
            for pad in range(60, 160):          # поле проходит через «текст влез ровно»
                calls["n"] = 0
                label.configure(width=pad)
                root.update_idletasks()
                tried += 1
                if calls["n"] > LIMIT:
                    loops.append((width, text, pad))
                    break
        cell.master.destroy()
    assert tried > 1000
    assert not loops, f"подгонка поля зациклилась (ширина, текст, подпись): {loops}"


def test_field_still_shrinks_and_grows_back(root):
    from stamina.english.ui import WrapEntry
    box = tk.Frame(root, width=300, height=60)
    box.pack_propagate(False)
    box.place(x=0, y=0)
    field = WrapEntry(box, size=10)
    field.pack(fill=tk.X)
    field.insert(0, "перевод слова")
    root.update()
    assert field._cur == 10
    import tkinter.font as tkfont
    from stamina import theme
    need = tkfont.Font(font=theme.font(10)).measure(field.get())
    extra = 2 * (int(field.cget("padx")) + 1) + theme.px(4)      # поля самого виджета
    box.configure(width=need + extra - 1)       # на пиксель меньше нужного
    root.update()
    assert field._cur < 10, "кегль должен уменьшиться, чтобы текст остался в одну строку"
    box.configure(width=need + extra + 20)
    root.update()
    assert field._cur == 10, "место появилось — кегль возвращается"
    box.configure(width=need + extra)           # новый текст меряется без запаса
    field.delete(0, "end")
    field.insert(0, "перевод слова")
    root.update()
    assert field._cur == 10
