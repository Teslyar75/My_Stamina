"""Экран «МАГАЗИН»: полки с карточками и страница приложения со снимками и QR-кодом."""
from __future__ import annotations

import tkinter as tk
import webbrowser

from stamina import theme
from stamina.adapt import bind_wraplength
from stamina.hud import HudButton, HudPanel
from stamina.i18n import t as _t
from stamina.shop import catalog
from stamina.speedread.ui import ScrollFrame
from stamina.theme import px

ALL = "all"
WIDE = 680          # уже — карточки в один столбец, на странице приложения всё друг под другом

SIDE = 340          # столько занимает справа рамка с QR-кодом


def _photo(master, path, width: int):
    """Картинка нужной ширины; нет Pillow или файла — место просто не занимаем."""
    try:
        from PIL import Image, ImageTk
        img = Image.open(path)
        size = (width, round(img.height * width / img.width))
        return ImageTk.PhotoImage(img.resize(size, Image.LANCZOS), master=master)
    except (ImportError, OSError):
        return None


def _label(master, text: str, size: int, *, bold=False, fg=None, wrap=True, **pack) -> tk.Label:
    w = tk.Label(master, text=text, bg=master["bg"], fg=fg or theme.TEXT, font=theme.font(size, bold),
                 justify="left", anchor="w")
    w.pack(**({"fill": tk.X, "anchor": "w"} | pack))
    if wrap:
        bind_wraplength(w, master, margin=8)
    return w


def price(a: dict) -> str:
    return a.get("price") or _t("Бесплатно")


class ShopScreen(tk.Frame):
    def page_help_key(self) -> str:
        return "shop"

    def __init__(self, master, app) -> None:
        super().__init__(master, bg=theme.BG)
        self.app = app
        self.current = ALL
        self.cards: dict[str, HudPanel] = {}
        self._cols = 0
        head = tk.Frame(self, bg=theme.BG)
        head.pack(fill=tk.X, padx=px(16), pady=(px(10), px(4)))
        self.btn_back = HudButton(head, _t("← К ВИТРИНЕ"), lambda: self.show(ALL), height=32, font_size=9)
        self.lbl_title = tk.Label(head, text=_t("МАГАЗИН"), bg=theme.BG, fg=theme.AMBER, font=theme.font(18, True))
        self.lbl_title.pack(side=tk.LEFT)
        hbox = tk.Frame(head, bg=theme.BG)      # своя рамка: иначе alt-шапка считает «?» вкладкой
        hbox.pack(side=tk.RIGHT)
        HudButton(hbox, "?", lambda: self.app.open_help(), height=32, font_size=12, width=36,
                  color=theme.AMBER).pack()
        self.view = ScrollFrame(self)
        self.view._alt_nocompact = True          # «Пульт-кабина» не складывает карточки и QR-код друг под друга
        self.view.pack(fill=tk.BOTH, expand=True, padx=(px(12), px(4)), pady=(0, px(8)))
        self.view.canvas.bind("<Configure>", self._on_width, add="+")
        self._fill()

    # -- показ ---------------------------------------------------------------------------
    def show(self, key: str) -> None:
        """Витрина («all») или страница приложения."""
        if key != ALL and catalog.app(key) is None:
            return
        if key != self.current:
            self.current = key
            self._fill()
            self.app.focus_set()
        if getattr(self.app, "_xp_side", None) is not None:
            from stamina.ui.experienced import sync_leaf
            sync_leaf(self.app)

    def on_key(self, e) -> str | None:
        if e.keysym == "Escape" and self.current != ALL:
            self.show(ALL)
            return "break"
        if e.keysym in ("Up", "Down", "Prior", "Next"):
            self.view.canvas.yview_scroll(1 if e.keysym in ("Down", "Next") else -1,
                                          "pages" if e.keysym in ("Prior", "Next") else "units")
            return "break"
        return None

    def _on_width(self, e) -> None:
        if e.width > 1 and self._columns(e.width) != self._cols:
            self.after_idle(self._fill)

    def _columns(self, width: int) -> int:
        return 2 if width >= px(WIDE) else 1

    def _fill(self) -> None:
        if not self.winfo_exists():
            return
        width = self.view.canvas.winfo_width()
        self._cols = self._columns(width if width > 1 else px(WIDE))
        self.view.clear()
        self.cards = {}
        a = catalog.app(self.current)
        if a is None:
            self.btn_back.pack_forget()
            self._shelves(self.view.inner)
        else:
            self.btn_back.pack(side=tk.LEFT, padx=(0, px(12)), before=self.lbl_title)
            self._product(self.view.inner, a)

    # -- витрина -------------------------------------------------------------------------
    def _shelves(self, host) -> None:
        _label(host, _t("Приложения Star Typing: выберите, посмотрите снимки и поставьте себе по QR-коду."), 11,
               fg=theme.MUTED, padx=px(6))
        for title, apps in catalog.shelves():
            _label(host, title, 13, bold=True, fg=theme.CYAN, padx=px(6), pady=(px(12), px(4)))
            grid = tk.Frame(host, bg=theme.BG)
            grid.pack(fill=tk.X)
            for c in range(self._cols):
                grid.grid_columnconfigure(c, weight=1, uniform="shop")
            for i, a in enumerate(apps):
                self._card(grid, a).grid(row=i // self._cols, column=i % self._cols, sticky="nsew", padx=px(6), pady=px(6))

    def _head(self, host, a: dict, icon: int, size: int) -> None:
        row = tk.Frame(host, bg=host["bg"])
        row.pack(fill=tk.X, pady=(px(6), px(8)))
        img = _photo(self, catalog.icon(a), px(icon))
        if img is not None:
            pic = tk.Label(row, image=img, bg=row["bg"], bd=0)
            pic.image = img
            pic.pack(side=tk.LEFT, padx=(0, px(12)), anchor="n")
        col = tk.Frame(row, bg=row["bg"])
        col.pack(side=tk.LEFT, fill=tk.X, expand=True)
        _label(col, catalog.text(a["title"]), size, bold=True, fg=getattr(theme, a["color"]))
        _label(col, " · ".join((a["name"], *a["platforms"], price(a))), 9, bold=True, fg=theme.MUTED)
        _label(col, catalog.text(a["tagline"]), 11)

    def _shots(self, host, a: dict, width: int) -> None:
        row = tk.Frame(host, bg=host["bg"])
        row.pack(anchor="w", pady=(0, px(10)))
        for path in catalog.shots(a):
            img = _photo(self, path, width)
            if img is None:
                continue
            pic = tk.Label(row, image=img, bg=theme.LINE, bd=0, padx=1, pady=1)
            pic.image = img
            pic.pack(side=tk.LEFT, padx=(0, px(8)))

    def _card(self, host, a: dict) -> HudPanel:
        card = self.cards[a["id"]] = HudPanel(host, "", accent=getattr(theme, a["color"]))
        self._head(card.body, a, 64, 16)
        room = max(self.view.canvas.winfo_width(), px(400)) // self._cols - px(50)
        self._shots(card.body, a, min(px(112), room // max(1, a["shots"]) - px(8)))
        row = tk.Frame(card.body, bg=card.body["bg"])
        row.pack(side=tk.BOTTOM, fill=tk.X, pady=(0, px(4)))
        row._alt_nocompact = True
        HudButton(row, _t("ПОДРОБНЕЕ"), lambda: self.show(a["id"]), height=36, font_size=10,
                  color=getattr(theme, a["color"])).pack(side=tk.LEFT)
        self._get_button(row, a).pack(side=tk.LEFT, padx=px(8))
        for w in (card.body, *card.body.winfo_children()[:2]):
            w.configure(cursor="hand2")
            w.bind("<Button-1>", lambda _e: self.show(a["id"]))
        return card

    def _get_button(self, row, a: dict) -> HudButton:
        if a["id"] in catalog.QR:
            return HudButton(row, _t("📲 НА ТЕЛЕФОН"), lambda: self._to_phone(a["id"]), height=36, font_size=10,
                             color=theme.CYAN)
        return HudButton(row, _t("СКАЧАТЬ"), lambda: webbrowser.open(catalog.link(a)), height=36, font_size=10,
                         color=theme.CYAN)

    def _to_phone(self, app_id: str) -> None:
        from stamina.mobile_module import phone
        phone.open_dialog(self.app, app_id)

    # -- страница приложения ---------------------------------------------------------------
    def _product(self, host, a: dict) -> None:
        from stamina.languages.screen import open_mobile_module
        self._head(host, a, 96, 22)
        page = tk.Frame(host, bg=theme.BG)
        page.pack(fill=tk.X)
        side = tk.Frame(page, bg=theme.BG)
        main = tk.Frame(page, bg=theme.BG)
        if self._cols > 1:             # рамка ставится первой: ей места хватает всегда
            side.pack(side=tk.RIGHT, anchor="n", padx=(px(14), px(6)))
            main.pack(side=tk.LEFT, fill=tk.BOTH, expand=True)
        else:
            main.pack(fill=tk.X)
            side.pack(fill=tk.X)
        room = max(self.view.canvas.winfo_width(), px(WIDE)) - px(SIDE) if self._cols > 1 else px(420)
        self._shots(main, a, max(px(100), min(px(170), room // max(1, a["shots"]) - px(10))))
        _label(main, catalog.text(a["about"]), 12, pady=(0, px(8)))
        _label(main, _t("Что умеет"), 12, bold=True, fg=theme.CYAN)
        for row in a["features"]:
            _label(main, "• " + catalog.text(row), 11, pady=px(1))
        facts = [(_t("Система"), ", ".join(a["platforms"])), (_t("Цена"), price(a))]
        if a.get("size_mb"):
            facts.append((_t("Размер для Android"), _t("около {0} МБ").format(a["size_mb"])))
        langs = _t("7 языков") if a.get("ui_langs", 7) == 7 else _t("русский")
        facts.append((_t("Язык приложения"), langs))
        _label(main, _t("О приложении"), 12, bold=True, fg=theme.CYAN, pady=(px(10), 0))
        for name, value in facts:
            _label(main, f"{name}: {value}", 11, pady=px(1))
        _label(main, catalog.text(a.get("note")), 10, fg=theme.MUTED, pady=(px(6), px(10)))

        box = HudPanel(side, _t("УСТАНОВИТЬ"), accent=theme.CYAN)
        box.pack(anchor="w")
        if a["id"] in catalog.QR:
            from stamina.mobile_module import phone
            qr = tk.Canvas(box.body, highlightthickness=0, bg="#ffffff")
            qr.living_skip = True
            phone.draw_qr(qr, a["id"])
            qr.pack(pady=(px(4), px(6)))
            for n, text in enumerate(phone.STEPS, 1):
                tk.Label(box.body, text=f"{n}. {text}", bg=box.body["bg"], fg=theme.TEXT, font=theme.font(10),
                         justify="left", anchor="w", wraplength=px(250)).pack(anchor="w", pady=px(1))
        keys = tk.Frame(box.body, bg=box.body["bg"])
        keys.pack(fill=tk.X, pady=(px(8), px(4)))
        keys._alt_nocompact = True
        if a["id"] in catalog.QR:
            HudButton(keys, _t("▶ ПОПРОБОВАТЬ ЗДЕСЬ"), lambda: open_mobile_module(self.app, a["id"]), height=36,
                      font_size=10, color=theme.GREEN).pack(fill=tk.X, pady=(0, px(6)))
        HudButton(keys, _t("Открыть страницу"), lambda: webbrowser.open(catalog.link(a)), height=34,
                  font_size=10, color=theme.CYAN).pack(fill=tk.X)
