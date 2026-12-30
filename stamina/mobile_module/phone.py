"""«На телефон»: окно с QR-кодом страницы установки — одно на все мобильные приложения."""
from __future__ import annotations

import json
import tkinter as tk
import webbrowser
from pathlib import Path

from stamina import i18n, theme
from stamina.hud import HudButton
from stamina.i18n import t as _t
from stamina.theme import px

APPS = json.loads((Path(__file__).resolve().parent / "phone_apps.json").read_text(encoding="utf-8"))
TITLES = (("radio", _t("Мобильное радио")), ("player", _t("Проигрыватель")),
          ("reader", _t("Мобильная читалка")),
          ("courses", _t("Справочник по курсам")), ("languages", _t("Иностранные языки")))


STEPS = (_t("Наведите камеру телефона на код."), _t("Откроется страница: нажмите «Установить»."),
         _t("Android скачает приложение, iPhone добавит его на экран «Домой»."))


def qr_rows(app_id: str) -> list[str]:
    """Строки кода из «0» и «1»: в файле это шестнадцатеричные числа шириной size бит."""
    a = APPS[app_id]
    return [format(int(row, 16), f"0{a['size']}b") for row in a["rows"]]


def draw_qr(canvas: tk.Canvas, app_id: str) -> None:
    """Нарисовать код приложения; холст принимает нужный размер."""
    rows, cell, edge = qr_rows(app_id), max(4, px(6)), 4       # поле в 4 клетки требует стандарт
    side = (len(rows) + 2 * edge) * cell
    canvas.configure(width=side, height=side)
    canvas.delete("all")
    for y, row in enumerate(rows):
        for x, bit in enumerate(row):
            if bit == "1":
                x0, y0 = (x + edge) * cell, (y + edge) * cell
                canvas.create_rectangle(x0, y0, x0 + cell, y0 + cell, fill="#000000", width=0)


class PhoneDialog(tk.Toplevel):
    def __init__(self, app, app_id: str) -> None:
        super().__init__(app, bg=theme.PANEL)
        self.title(_t("На телефон"))
        self.transient(app)
        self.resizable(False, False)
        body = tk.Frame(self, bg=theme.PANEL)
        body.pack(padx=px(18), pady=px(14))
        tk.Label(body, text="📲 " + _t("На телефон"), bg=theme.PANEL, fg=theme.AMBER,
                 font=theme.font(13, True)).pack(anchor="w")
        tabs = tk.Frame(body, bg=theme.PANEL)
        tabs.pack(fill=tk.X, pady=(px(8), px(10)))
        self.tabs = {}
        for key, title in TITLES:
            b = HudButton(tabs, title, lambda k=key: self.show(k), height=30, font_size=9)
            b.pack(side=tk.LEFT, padx=(0, px(6)))
            self.tabs[key] = b
        self.qr = tk.Canvas(body, highlightthickness=0, bg="#ffffff")
        self.qr.pack()
        for n, text in enumerate(STEPS, 1):
            tk.Label(body, text=f"{n}. {text}", bg=theme.PANEL, fg=theme.TEXT, font=theme.font(10),
                     justify="left", anchor="w", wraplength=px(430)).pack(anchor="w", pady=(px(8) if n == 1 else px(2), 0))
        row = tk.Frame(body, bg=theme.PANEL)
        row.pack(fill=tk.X, pady=(px(12), 0))
        HudButton(row, _t("Открыть страницу"), self._open, height=32, color=theme.CYAN).pack(side=tk.LEFT)
        HudButton(row, _t("Закрыть"), self.destroy, height=32, color=theme.MUTED).pack(side=tk.RIGHT)
        self.bind("<Escape>", lambda _e: self.destroy())
        self.show(app_id)
        self.update_idletasks()
        x = app.winfo_rootx() + max(0, (app.winfo_width() - self.winfo_reqwidth()) // 2)
        y = app.winfo_rooty() + max(0, (app.winfo_height() - self.winfo_reqheight()) // 2)
        self.geometry(f"+{x}+{y}")
        self.focus_set()

    def show(self, app_id: str) -> None:
        self.app_id = app_id
        for key, b in self.tabs.items():
            b.set_active(key == app_id)
        draw_qr(self.qr, app_id)

    def _open(self) -> None:
        webbrowser.open(f"{APPS[self.app_id]['url']}&lang={i18n.language()}")


_dialog: PhoneDialog | None = None


def open_dialog(app, app_id: str = "radio") -> PhoneDialog:
    global _dialog
    if _dialog is not None and _dialog.winfo_exists():
        _dialog.show(app_id)
        _dialog.lift()
        _dialog.focus_set()
    else:
        _dialog = PhoneDialog(app, app_id)
    return _dialog
