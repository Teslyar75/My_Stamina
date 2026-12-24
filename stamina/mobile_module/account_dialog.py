"""Окно «Аккаунт»: на каком сервере живёт прогресс пилота и под каким ником."""
from __future__ import annotations

import tkinter as tk
import webbrowser
from tkinter import messagebox

from stamina.hud import HudButton
from stamina.i18n import t as _t
from stamina.mobile_module import account, service
from stamina.pilot_screens import L, Modal, entry
from stamina.theme import AMBER, CYAN, GREEN, MUTED, PANEL, RED, px

ERRORS = {
    "empty": _t("Введите адрес сервера."),
    "bad": _t("Такого адреса не бывает. Пример: star.example.com"),
    "http": _t("Этот адрес без шифрования (http): пароль могли бы прочитать по дороге. Нужен адрес с https."),
    "bad_credentials": _t("Ник или пароль не подходят."),
    "bad_code": _t("Код не подходит или уже истёк. Возьмите на сайте новый."),
    "too_many": _t("Слишком много попыток. Подождите 15 минут."),
}


def error_text(exc: Exception) -> str:
    if isinstance(exc, account.AddressError):
        return ERRORS[str(exc)]
    if isinstance(exc, service.SyncError):
        if exc.code in ERRORS:
            return ERRORS[exc.code]
        if exc.status == 0:
            return _t("Сервер не отвечает. Проверьте адрес и интернет.")
        if exc.status == 404:
            return _t("По этому адресу нет сервера Star Typing или он старой версии.")
        return _t("Сервер ответил ошибкой {0}.").format(exc.status)
    return str(exc)


class AccountDialog(Modal):
    def __init__(self, master, app) -> None:
        super().__init__(master, _t("Аккаунт"), CYAN)
        self.app = app
        self.pilot, self.folder = service.SyncService.pilot()
        self.box = tk.Frame(self.body, bg=PANEL)
        self.box.pack(fill=tk.BOTH, expand=True)
        self.busy = False
        self.draw()

    def _clear(self) -> None:
        for w in self.box.winfo_children():
            w.destroy()

    def draw(self, note: str = "", color: str = GREEN) -> None:
        self._clear()
        acc = account.load(self.folder)
        if acc is not None and account.token(self.folder):
            self._signed(acc)
        else:
            self._form(acc)
        self.msg = L(self.box, note, fg=color, size=9, bold=True, wraplength=px(520), justify="left")
        self.msg.pack(anchor="w", pady=(px(8), 0))

    def _signed(self, acc: dict) -> None:
        L(self.box, acc["nick"], size=16, bold=True).pack(anchor="w")
        L(self.box, acc["url"], fg=MUTED, size=9).pack(anchor="w")
        L(self.box, _t("Слова, уроки, статистика и достижения пилота «{0}» общие с этим сервером. Обмен идёт сам, "
                       "пока есть связь; без неё всё работает как обычно.").format(self.pilot["callsign"]),
          fg=MUTED, size=9, wraplength=px(520), justify="left").pack(anchor="w", pady=px(8))
        row = tk.Frame(self.box, bg=PANEL)
        row.pack(fill=tk.X)
        self.btn = HudButton(row, _t("⇅ ОБМЕНЯТЬСЯ СЕЙЧАС"), self.sync, color=GREEN, height=36)
        self.btn.pack(side=tk.LEFT)
        HudButton(row, _t("ОТКРЫТЬ САЙТ"), lambda: webbrowser.open(acc["url"]), height=36).pack(
            side=tk.LEFT, padx=px(6))
        HudButton(row, _t("ВЫЙТИ ИЗ АККАУНТА"), self.leave, color=MUTED, height=36).pack(side=tk.LEFT)

    def _form(self, acc: dict | None) -> None:
        L(self.box, _t("Войдите, и прогресс будет общим на всех ваших устройствах, а после переустановки "
                       "системы вернётся сам. Без аккаунта программа работает как раньше."),
          fg=MUTED, size=9, wraplength=px(520), justify="left").pack(anchor="w", pady=(0, px(8)))
        g = tk.Frame(self.box, bg=PANEL)
        g.pack(anchor="w")
        self.fields = {}
        for i, (key, title, value) in enumerate((
                ("url", _t("СЕРВЕР"), acc["url"] if acc else ""),
                ("nick", _t("НИК"), acc["nick"] if acc else self.pilot["callsign"]),
                ("password", _t("ПАРОЛЬ"), ""),
                ("code", _t("ИЛИ КОД С САЙТА"), ""))):
            L(g, title, fg=MUTED, size=9, bold=True).grid(row=i, column=0, sticky="w", pady=px(4))
            e = entry(g, width=32, size=12, show="●" if key == "password" else None, mono=key in ("password", "code"))
            e.insert(0, value)
            e.grid(row=i, column=1, padx=px(10), sticky="ew")
            e.bind("<Return>", lambda _e: self.enter())
            self.fields[key] = e
        L(self.box, _t("Входите через Google или не помните пароль? Возьмите код на сайте: «Аккаунт» → «Код "
                       "для другого устройства»."),
          fg=MUTED, size=8, wraplength=px(520), justify="left").pack(anchor="w", pady=(px(2), px(8)))
        row = tk.Frame(self.box, bg=PANEL)
        row.pack(fill=tk.X)
        self.btn = HudButton(row, _t("✓ ВОЙТИ  ENTER"), self.enter, color=AMBER, height=38)
        self.btn.pack(side=tk.LEFT)
        HudButton(row, _t("НЕТ АККАУНТА ИЛИ ЗАБЫЛИ ПАРОЛЬ?"), self.site, height=38, font_size=9).pack(
            side=tk.LEFT, padx=px(6))
        HudButton(row, _t("ОТМЕНА  ESC"), self.cancel, height=38).pack(side=tk.LEFT)
        self.fields["url" if not acc else "password"].focus_set()

    def _say(self, text: str, color: str = RED) -> None:
        self.msg.configure(text=text, fg=color)

    def _url(self) -> str:
        """Адрес из поля; ошибка — сразу под формой."""
        try:
            return account.clean_url(self.fields["url"].get())
        except account.AddressError as exc:
            self._say(error_text(exc))
            self.fields["url"].focus_set()
            return ""

    def site(self) -> None:
        url = self._url()
        if url:
            webbrowser.open(url)

    def enter(self) -> None:
        url = "" if self.busy else self._url()
        if not url:
            return
        nick, password, code = (self.fields[k].get().strip() if k != "password" else self.fields[k].get()
                                for k in ("nick", "password", "code"))
        if not code and not (nick and password):
            self._say(_t("Введите ник и пароль или код с сайта."))
            return
        self._work(lambda: account.sign_in_by_code(url, code) if code else account.sign_in(url, nick, password),
                   lambda reply: self._entered(url, reply))

    def _work(self, work, done) -> None:
        self.busy = True
        self.btn.set_enabled(False)
        self._say(_t("Соединяюсь…"), MUTED)

        def ready(res, exc) -> None:
            self.busy = False
            if not self.winfo_exists():
                return                           # окно закрыли, пока ждали: вход не запоминаем
            self.btn.set_enabled(True)
            if exc is not None:
                self._say(error_text(exc))
            else:
                done(res)

        service.run(self.app, work, ready)

    def _entered(self, url: str, reply: dict) -> None:
        theirs = account.callsign_of(reply)
        if theirs.casefold() != self.pilot["callsign"].casefold() and not messagebox.askyesno(
                _t("Аккаунт"),
                _t("В аккаунте пилот «{0}», а здесь — «{1}». Объединить их прогресс? Разъединить потом нельзя.")
                .format(theirs, self.pilot["callsign"]), parent=self):
            token = reply["token"]
            service.run(self.app, lambda: account.sign_out(url, token), lambda *_: None)
            self._say("")
            return
        kept = account.link(self.folder, url, reply)
        self.draw(_t("Готово. Прогресс объединяется.") if kept else
                  _t("Готово, но хранилища паролей в системе нет: после перезапуска программы нужно войти снова."),
                  GREEN if kept else AMBER)
        self.sync(quiet=True)

    def sync(self, quiet: bool = False) -> None:
        if not quiet:
            self._say(_t("Обмен…"), MUTED)

        def state(s: str) -> None:
            if quiet or not self.winfo_exists() or s == "run":
                return
            self._say(_t("Готово: прогресс общий.") if s == "ok" else
                      _t("Не получилось. Проверьте интернет или войдите заново."), GREEN if s == "ok" else RED)

        service.SyncService(self.app, state).request()

    def leave(self) -> None:
        acc, token = account.load(self.folder), account.token(self.folder)
        account.unlink(self.folder)
        if acc and token:
            service.run(self.app, lambda: account.sign_out(acc["url"], token), lambda *_: None)
        self.draw(_t("Вы вышли. Прогресс на этом компьютере остался."))


def open_dialog(app) -> None:
    if service.SyncService.pilot() is not None:
        AccountDialog(app, app).run()
