"""Экран «ЭФИР»: общий чат, комнаты, личные диалоги и лента этого компьютера.

Сетевые вкладки — `comm_online.OnlineChat` (одна на всех), местная лента — `comm_local.LocalFeed`.
"""
from __future__ import annotations

import tkinter as tk

from stamina import comm, comm_net, theme
from stamina.comm_local import LocalFeed
from stamina.comm_online import OnlineChat
from stamina.hud import HudButton
from stamina.i18n import t as _t
from stamina.theme import AMBER, BG, CYAN, GREEN, MUTED, TEXT, px

LOCAL = "local"


class CommScreen(tk.Frame):
    def __init__(self, master, app) -> None:
        super().__init__(master, bg=BG)
        self.app = app
        self.current_tab = ""
        self._moderator = False
        top = tk.Frame(self, bg=BG)
        top.pack(fill=tk.X, padx=px(14), pady=(px(10), px(4)))
        tk.Label(top, text=_t("ЭФИР — СВЯЗЬ ЭКИПАЖА"), fg=TEXT, bg=BG, font=theme.font(16, True)).pack(side=tk.LEFT)
        self.link = tk.Label(top, text="", fg=MUTED, bg=BG, font=theme.font(9))
        self.link.pack(side=tk.LEFT, padx=px(10))
        HudButton(top, "?", lambda: self.app.open_help(), height=32, font_size=10, width=32, color=AMBER).pack(side=tk.RIGHT)
        self.refresh_btn = HudButton(top, _t("ОБНОВИТЬ"), self._reload, height=32, font_size=10, color=CYAN)
        self.refresh_btn.pack(side=tk.RIGHT, padx=(0, px(8)))
        HudButton(top, _t("Аккаунт").upper(), self._account, height=32, font_size=10, color=CYAN).pack(side=tk.RIGHT, padx=(0, px(8)))
        row = tk.Frame(self, bg=BG)
        row.pack(fill=tk.X, padx=px(14), pady=(0, px(4)))
        self.tab_btns: dict[str, HudButton] = {}
        for key, name in self._names().items():
            self.tab_btns[key] = HudButton(row, name.upper(), lambda k=key: self.show_tab(k), height=32, font_size=10)
            if key != "moderation":
                self.tab_btns[key].pack(side=tk.LEFT, padx=(0, px(6)))
        self.body = tk.Frame(self, bg=BG)
        self.body.pack(fill=tk.BOTH, expand=True)
        self.online = OnlineChat(self.body, app, self._changed)
        self.online.bind("<<CommDm>>", lambda _e: self.show_tab("dm"))
        self._local: LocalFeed | None = None         # собираем, когда вкладку откроют

    @staticmethod
    def _names() -> dict[str, str]:
        return {"general": _t("Общий чат"), "rooms": _t("Комнаты"), "dm": _t("Личные"), LOCAL: _t("Этот компьютер"),
                "moderation": _t("Модерация")}

    @property
    def local(self) -> LocalFeed:
        if self._local is None:
            self._local = LocalFeed(self.body, self.app)
        return self._local

    # -- вкладки (Ctrl+Tab и Alt+1…9 работают через tab_keys/show_tab)
    def tab_keys(self) -> list[str]:
        # не по видимости кнопок: альтернативный вид убирает их ряд в своё меню
        return [k for k in self.tab_btns if k != "moderation" or self._moderator]

    def show_tab(self, key: str) -> None:
        self.current_tab = key
        for k, b in self.tab_btns.items():
            b.set_active(k == key)
        page, other = (self.local, self.online) if key == LOCAL else (self.online, self._local)
        if other is not None:
            other.pack_forget()
        page.pack(fill=tk.BOTH, expand=True, **({} if key == LOCAL else {"padx": px(14), "pady": (0, px(10))}))
        if key == LOCAL:
            page.refresh()
        else:
            page.show(key)
        self._changed()
        self.focus_input()

    def refresh(self) -> None:
        """Вход в раздел. Где не бывали в сети, а рядом написали — открываем местную ленту."""
        key = self.current_tab
        if not key:
            cur = self.online.client.pilot()
            alone = cur and not comm_net.used_before(cur[1]) and comm.unread(cur[0]["id"])
            key = LOCAL if alone else "general"
        self.show_tab(key)

    def _reload(self) -> None:
        self.local.refresh() if self.current_tab == LOCAL else self.online.restart()

    def _account(self) -> None:
        from stamina.mobile_module import account_dialog
        account_dialog.open_dialog(self.app)
        if self.winfo_exists() and self.current_tab != LOCAL:
            self.online.restart()

    def _changed(self) -> None:
        """Счётчики на вкладках и состояние связи."""
        chat, pid = self.online.chat, (self.app.pilot or {}).get("id", "")
        n = {"general": 0, "rooms": 0, "dm": 0, LOCAL: 0 if self.current_tab == LOCAL else comm.unread(pid), "moderation": 0}
        if chat:
            for r in chat.rooms:
                n["general" if r["slug"] == "general" else "rooms"] += r["unread"]
            n["dm"] = sum(d["unread"] for d in chat.dms if not d["blocked"])
        for key, name in self._names().items():
            text = name.upper() + (f" · {n[key]}" if n[key] else "")
            if self.tab_btns[key]._text != text:
                self.tab_btns[key].set_text(text)
        needed = bool(chat and chat.me.get("moderator"))
        if needed != self._moderator:
            self._moderator = needed
            self.tab_btns["moderation"].pack(side=tk.LEFT) if needed else self.tab_btns["moderation"].pack_forget()
        online = chat.online if chat else None
        self.link.configure(text="" if online is None or self.current_tab == LOCAL else _t("На связи") if online else _t("Нет связи"),
                            fg=GREEN if online else AMBER)
        if chat and chat.state:
            self.app.comm_counts(chat.unread, chat.dm_unread)
        self.app.after(30, self._badge)

    def _badge(self) -> None:
        try:
            self.app.update_comm_badge()
        except Exception:  # noqa: BLE001 — окно уже закрывают
            pass

    # -- ввод
    def focus_input(self) -> None:
        (self.local if self.current_tab == LOCAL else self.online).focus_input()

    def page_help_key(self) -> str:
        return "comm"

    def on_key(self, e) -> None:
        """Страницы ленты листаются клавишами на любой вкладке."""
        LocalFeed.on_key(self.local if self.current_tab == LOCAL else self.online, e)
