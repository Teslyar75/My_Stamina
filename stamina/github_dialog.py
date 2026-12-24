"""Окно «Права разработчика»: войти через GitHub и проверить, соавтор ли пилот My_Stamina."""
from __future__ import annotations

import tkinter as tk
import webbrowser

from stamina import github_login, pilots, roles
from stamina.hud import HudButton
from stamina.i18n import t as _t
from stamina.mobile_module import service
from stamina.pilot_screens import L, Modal
from stamina.theme import AMBER, CYAN, GREEN, MUTED, PANEL, RED, px

ERRORS = {
    "off": _t("Вход через GitHub в этой версии ещё не подключён."),
    "down": _t("GitHub не отвечает. Проверьте интернет и попробуйте ещё раз."),
    "expired": _t("Код устарел. Получите новый."),
    "denied": _t("Вход на сайте GitHub отменён."),
}


class GithubDialog(Modal):
    def __init__(self, master, app, pid: str) -> None:
        super().__init__(master, _t("Права разработчика"), CYAN)
        self.app, self.pid = app, pid
        self.box = tk.Frame(self.body, bg=PANEL)
        self.box.pack(fill=tk.BOTH, expand=True)
        self.draw()

    def draw(self, note: str = "", color: str = RED) -> None:
        for w in self.box.winfo_children():
            w.destroy()
        login, ok = roles.github_state(self.pid)
        L(self.box, _t("Все разделы и уровни сразу открыты соавторам репозитория My_Stamina. Владелец даёт и "
                       "забирает эти права на GitHub; проверка — раз в сутки."),
          fg=MUTED, size=9, wraplength=px(520), justify="left").pack(anchor="w", pady=(0, px(8)))
        row = tk.Frame(self.box, bg=PANEL)
        if login:
            L(self.box, "GitHub: " + login, size=14, bold=True).pack(anchor="w")
            L(self.box, _t("Права разработчика есть.") if ok else
              _t("Этот пользователь не соавтор My_Stamina: уровни открываются по порядку."),
              fg=GREEN if ok else AMBER, size=9, bold=True, wraplength=px(520), justify="left").pack(anchor="w")
        row.pack(fill=tk.X, pady=(px(8), 0))
        self.btn = HudButton(row, _t("ВОЙТИ ЗАНОВО") if login else _t("ВОЙТИ ЧЕРЕЗ GITHUB"), self.begin,
                             color=AMBER, height=38)
        self.btn.pack(side=tk.LEFT)
        if login:
            HudButton(row, _t("ОТВЯЗАТЬ"), self.forget, color=MUTED, height=38).pack(side=tk.LEFT, padx=px(6))
        HudButton(row, _t("ЗАКРЫТЬ  ESC"), self.cancel, height=38).pack(side=tk.LEFT, padx=px(6))
        self.msg = L(self.box, note, fg=color, size=9, bold=True, wraplength=px(520), justify="left")
        self.msg.pack(anchor="w", pady=(px(8), 0))

    def _failed(self, exc: Exception) -> None:
        self.draw(ERRORS.get(str(exc), ERRORS["down"]))

    def begin(self) -> None:
        self.btn.set_enabled(False)
        self.msg.configure(text=_t("Соединяюсь…"), fg=MUTED)

        def ready(res, exc) -> None:
            if not self.winfo_exists():
                return
            if exc is not None:
                return self._failed(exc)
            self.clipboard_clear()
            self.clipboard_append(res["code"])
            self.msg.configure(text=_t("Код {0} скопирован. Вставьте его на открывшейся странице GitHub и "
                                       "подтвердите вход.").format(res["code"]), fg=CYAN)
            webbrowser.open(github_login.PAGE)
            self.after(res["interval"] * 1000, lambda: self.wait(res["secret"]))

        service.run(self.app, github_login.start, ready)

    def wait(self, secret: str) -> None:
        def work():
            login, pause = github_login.poll(secret)
            return (roles.prove(self.pid, login), 0) if login else (None, pause)

        def ready(res, exc) -> None:
            if not self.winfo_exists():
                return
            if exc is not None:
                return self._failed(exc)
            if res[1]:
                self.after(res[1] * 1000, lambda: self.wait(secret))
            else:
                self.draw()

        if self.winfo_exists():
            service.run(self.app, work, ready)

    def forget(self) -> None:
        roles.unlink_github(self.pid)
        self.draw()


def open_dialog(app) -> None:
    p = pilots.active()
    if p is not None:
        GithubDialog(app, app, p["id"]).run()
