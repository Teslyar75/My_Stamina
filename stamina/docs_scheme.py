"""Блок-схемы и макеты сайтов в отсеке «Документы» — подмешивается в DocsScreen.

Схема в документе — картинка с источником (docs.Document.schemes). Отдельная схема — документ вида
«flow» или «site» с одной такой картинкой, поэтому версии, корзина, поиск и выгрузка у неё те же.
Источник сохраняется сразу после правки, а картинка перерисовывается, когда она понадобится:
при выходе из редактора, перед просмотром и выгрузкой.
Тяжёлые модули загружаются при первом открытии редактора.
"""
from __future__ import annotations

import tkinter as tk
from pathlib import Path

from stamina import docs, shots
from stamina.i18n import t as _t
from stamina.theme import AMBER, CYAN, GREEN, PANEL, TEXT

MARKS = {"flow": "◇ ", "site": "▤ "}


class SchemeMixin:
    """Нужны self.doc, self.text, self._show_doc, self._put_image, self._changed, self._say."""

    _scheme = None               # {"name": картинка, "view": редактор, "alone": отдельный документ}

    # -- меню -------------------------------------------------------------------------------
    def fill_scheme_menu(self, m: tk.Menu, use) -> tk.Menu:
        """Пустые, заготовки и «из списка»; use(данные, название)."""
        from stamina import scheme_core, scheme_templates
        for kind, name in (("flow", _t("Блок-схема")), ("site", _t("Макет сайта"))):
            sub = tk.Menu(m, tearoff=0, bg=PANEL, fg=TEXT, activebackground=CYAN)
            sub.add_command(label=_t("Пустая") if kind == "flow" else _t("Пустой"),
                            command=lambda k=kind, n=name: use(scheme_core.empty(k, _t("Главная")), n))
            for _tid, k, label, build in scheme_templates.templates():
                if k == kind:
                    sub.add_command(label=label, command=lambda b=build, n=label: use(b(), n))
            if kind == "flow":
                sub.add_separator()
                sub.add_command(label=_t("Из списка шагов…"), command=lambda: self._from_list(use))
            m.add_cascade(label=MARKS[kind] + name, menu=sub)
        return m

    def _from_list(self, use) -> None:
        from stamina.scheme_editor import ListDialog
        data = ListDialog(self).run()
        if data:
            use(data, _t("Блок-схема"))

    def scheme_menu(self) -> None:
        m = self.fill_scheme_menu(self._menu(), lambda data, _name: self.insert_scheme(data))
        b = self.scheme_btn
        m.tk_popup(b.winfo_rootx(), b.winfo_rooty() + b.winfo_height())

    # -- создать и вставить --------------------------------------------------------------------
    def new_scheme(self, data: dict, title: str = "") -> None:
        """Отдельный документ-схема; запись появляется в списке сразу."""
        self.leave_doc()
        doc = docs.Document(title, kind=data["kind"])
        name, w = doc.add_scheme(data)
        doc.segments = [{"img": name, "w": min(w, self.SCHEME_W)}]
        docs.save(doc)
        self._show_doc(doc)
        self.refresh()
        self._say(_t("Готово — правьте, всё сохранится само"), GREEN)

    SCHEME_W = 560

    def insert_scheme(self, data: dict) -> None:
        """Схема в текст, на место курсора — и сразу в редактор."""
        doc = self._ensure_doc()
        name, w = doc.add_scheme(data)
        self.text.edit_separator()
        self._put_image(name, min(w, self.SCHEME_W), tk.INSERT)
        self.text.insert(tk.INSERT, "\n")
        self.text.edit_separator()
        self._changed()
        self.edit_scheme(name)

    # -- редактор --------------------------------------------------------------------------------
    def is_scheme(self, name: str | None) -> bool:
        return bool(self.doc and name in self.doc.schemes)

    def edit_scheme(self, name: str) -> None:
        if not self.is_scheme(name):
            return
        from stamina.scheme_editor import open_editor
        self.close_scheme(focus=False)
        alone = self.doc.kind != "text"
        if self.tts is not None:
            self.read_stop()
        view = open_editor(self.right_panel.body, self.doc.schemes[name],
                           on_change=lambda data, n=name: self._scheme_changed(n, data),
                           on_close=None if alone else self.close_scheme,
                           on_export=self.export_scheme, on_save=self.save_manual, compact=bool(self._compact))
        self._scheme = {"name": name, "view": view, "alone": alone}
        self._place_scheme()
        view.canvas.focus_set()

    def _place_scheme(self) -> None:
        """Редактор схемы закрывает ленту и текст, но не название документа."""
        if self._scheme:
            try:
                y = self._ins.winfo_y()
                self._scheme["view"].place(x=0, y=y, relwidth=1, relheight=1, height=-y)
                self._scheme["view"].lift()
            except tk.TclError:
                pass

    def _scheme_changed(self, name: str, data: dict) -> None:
        self.doc.schemes[name] = data
        self.doc.stale.add(name)
        self._changed()

    def close_scheme(self, focus: bool = True) -> bool:
        """Закрыть редактор и показать в тексте свежую картинку."""
        s, self._scheme = self._scheme, None
        if s is None:
            return False
        try:
            s["view"].flush()                  # недописанная надпись тоже должна попасть в документ
        except tk.TclError:
            pass
        s["view"].destroy()
        self.fresh_pictures()
        if focus:
            self.text.focus_set()
        return True

    def leave_doc(self) -> None:
        """Перед другим документом: последняя правка, свежие картинки, запись."""
        self.fresh_pictures()
        self.save_now()

    def fresh_pictures(self) -> None:
        """Перерисовать картинки схем, которые правили."""
        if self._scheme is not None:
            self._scheme["view"].flush()
        doc = self.doc
        if not doc or not doc.stale:
            return
        for name, old, new in doc.redraw():
            # схема выросла вширь — показать в том же масштабе, но не шире листа
            shown = self._widths.get(name) or min(old, self.SCHEME_W)
            width = max(self.MIN_IMG_W, min(self.SCHEME_W, round(shown * new / max(1, old))))
            self._set_width(name, width)
        self._changed()

    # -- выгрузка одной схемы ---------------------------------------------------------------------
    def export_scheme(self, kind: str, data: dict) -> None:
        from tkinter import filedialog
        from stamina import scheme_core
        title = docs._safe_name(self.doc.display_title() if self.doc else "")
        path = filedialog.asksaveasfilename(parent=self, defaultextension=f".{kind}", initialfile=f"{title}.{kind}",
                                            filetypes=[(kind.upper(), f"*.{kind}")])
        if not path:
            return
        try:
            if kind == "png":
                raw = scheme_core.to_png(data)[0]
            elif kind == "svg":
                raw = scheme_core.to_svg(data).encode("utf-8")
            else:
                raw = scheme_core.site_zip(data)
            Path(path).write_bytes(raw)
        except Exception as exc:  # noqa: BLE001
            self._say(_t("Не сохранилось: {0}").format(exc), AMBER)
            return
        self._say(_t("Экспорт: {0}").format(path), GREEN)
        if kind != "zip":
            shots.open_file(Path(path))
