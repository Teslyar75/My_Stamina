"""Окно личной переписки: висит над кораблём и остаётся при переходе из отсека в отсек.

Диалоги, права и согласие на перевод — те же, что на вкладке «Личные» (`comm_online.OnlineChat`).
Окно отдельное, поэтому набор в нём не попадает в тренажёр под ним.
"""
from __future__ import annotations

import tkinter as tk

from stamina import monitors, theme
from stamina.hud import HudButton
from stamina.i18n import t as _t
from stamina.theme import AMBER, BG, CYAN, TEXT, px

SETTING = "comm_mini"                 # {"open", "room", "x", "y", "w", "h"} в настройках пилота
W, H = 380, 480


class MiniChat(tk.Toplevel):
    def __init__(self, app, room: int = 0) -> None:
        from stamina.comm_online import OnlineChat    # здесь, а не сверху: кнопка в шапке не должна грузить экран
        super().__init__(app, bg=BG)
        self.withdraw()
        self.app = app
        self.title(_t("Личные"))
        self.transient(app)               # всегда над кораблём, сворачивается вместе с ним
        self.minsize(px(300), px(300))
        bar = tk.Frame(self, bg=BG)
        bar.pack(fill=tk.X, padx=px(8), pady=(px(6), 0))
        self.back_btn = HudButton(bar, "‹", self._back, width=30, height=28)
        self.name = tk.Label(bar, text="", bg=BG, fg=TEXT, font=theme.font(11, True), anchor="w")
        self.name.pack(side=tk.LEFT, fill=tk.X, expand=True)
        self.chat = OnlineChat(self, app, self._changed, compact=True)
        self.chat.pack(fill=tk.BOTH, expand=True, padx=px(8), pady=(px(4), px(8)))
        self.protocol("WM_DELETE_WINDOW", self.close)
        self.bind("<Escape>", lambda _e: self.close())
        self._place(app)
        self.chat.open_room(room or int(self._saved().get("room") or 0))
        self.deiconify()

    def _saved(self) -> dict:
        got = self.app.store.settings.get(SETTING)
        return got if isinstance(got, dict) else {}

    def _place(self, app) -> None:
        s = self._saved()
        w, h = int(s.get("w") or px(W)), int(s.get("h") or px(H))
        x = int(s["x"]) if "x" in s else app.winfo_rootx() + app.winfo_width() - w - px(24)
        y = int(s["y"]) if "y" in s else app.winfo_rooty() + app.winfo_height() - h - px(60)
        # монитор могли отключить: окно возвращаем на видимый
        x, y = monitors.fit(x, y, w, h, monitors.work_area(app, x + w // 2, y + h // 2))
        self.geometry(f"{w}x{h}+{x}+{y}")

    def _changed(self) -> None:
        chat = self.chat.chat
        d = chat.dm() if chat else None
        self.name.configure(text=d["pilot"]["callsign"] if d else "✉ " + _t("Личные"))
        if d and not self.back_btn.winfo_manager():
            self.back_btn.pack(side=tk.LEFT, padx=(0, px(8)), before=self.name)
        elif not d:
            self.back_btn.pack_forget()
        if chat and chat.state:
            self.app.comm_counts(chat.unread, chat.dm_unread)

    def _back(self) -> None:
        self.chat.back()

    def remember(self, opened: bool = True) -> None:
        self.app.store.settings[SETTING] = {
            "open": opened, "room": self.chat.last.get("dm", 0), "x": self.winfo_x(), "y": self.winfo_y(),
            "w": self.winfo_width(), "h": self.winfo_height()}
        self.app.store.save_settings()

    def close(self) -> None:
        self.remember(opened=False)
        self.app.mini_chat = None
        self.destroy()


def add_button(app, parent, *, make=HudButton, height: int = 36, side=tk.RIGHT) -> None:
    """Кнопка «✉» в шапке корабля; горит, когда есть непрочитанное личное."""
    app.btn_chat = make(parent, "✉", app.toggle_mini_chat, height=height, width=38, font_size=11,
                        color=AMBER if app.comm_dm_unread else CYAN)
    app.btn_chat.pack(side=side, padx=px(4))
