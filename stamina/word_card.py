"""Карточка слова: перевод и сортировка «Знаю / Не знаю» — одна на книгу и на отсеки языков.

* ``SortRow`` — две кнопки под переводом; кладёт слово в те же разделы, что «Наборы» и «Мобильный модуль».
* ``attach`` — в отсеке языка: удержание слова в тексте открывает карточку (в «Книге» — правая кнопка,
  см. ``speedread/book_tools.py``). Правая кнопка в отсеках языков остаётся за пометкой для Ориона.
* ``settle`` — карточка не выходит за видимую часть экрана, даже когда перевод занял две строки.
"""
from __future__ import annotations

import re
import threading
import tkinter as tk

from stamina import theme
from stamina.english import word_pick
from stamina.hud import HudButton, _font_obj
from stamina.i18n import t as _t
from stamina.theme import AMBER, CYAN, GREEN, PANEL, TEXT, px

HOLD_MS, SLIP = 420, 10          # как в «Мобильном модуле»: 420 мс, палец может дрогнуть на 10 точек
_WORD = re.compile(r"[^\W\d_]+(?:['’\-][^\W\d_]+)*")
_LATIN = re.compile(r"[A-Za-zÀ-ɏ]")


# -- где показать -----------------------------------------------------------------
def visible(area: tk.Misc) -> tuple[int, int, int, int]:
    """Видимая часть виджета в его координатах: экран в прокрутке бывает выше окна."""
    x0, y0 = area.winfo_rootx(), area.winfo_rooty()
    box, w = [x0, y0, x0 + area.winfo_width(), y0 + area.winfo_height()], area
    while w is not w.winfo_toplevel():
        w = w.master
        x, y = w.winfo_rootx(), w.winfo_rooty()
        box = [max(box[0], x), max(box[1], y), min(box[2], x + w.winfo_width()), min(box[3], y + w.winfo_height())]
    return box[0] - x0, box[1] - y0, box[2] - x0, box[3] - y0


def settle(card: tk.Misc, area: tk.Misc, x: int, y: int) -> None:
    """Поставить карточку под точкой (x, y), не вместилась — над ней; и держать на экране, пока растёт."""
    def put(_e=None) -> None:
        if not card.winfo_exists():
            return
        left, top, right, bottom = visible(area)
        w, h = card.winfo_reqwidth(), card.winfo_reqheight()
        at = y + px(14)
        if at + h > bottom:
            at = y - h - px(14)
        at = max(top, min(at, bottom - h))
        card.place(x=max(left, min(x, right - w)), y=at)
        card.lift()
    card.update_idletasks()
    put()
    for w in card.winfo_children():
        w.bind("<Configure>", put, add="+")


# -- данные языка -------------------------------------------------------------------
def with_vocab(app, widget: tk.Misc, lang: str, done) -> None:
    """``done(словарь)``, когда он загружен; открытый отсек отдаёт свой, иначе читаем в фоне один раз."""
    from stamina.english import langpack
    from stamina.mobile_module.service import _live
    scr, _prog = _live(app, lang)
    cache = app.__dict__.setdefault("_typing_vocab", {})      # общий с «Предложениями из карточек»
    vocab = getattr(scr, "vocab", None) or cache.get(lang)
    if vocab is None:
        vocab = cache[lang] = langpack.get(lang).make_vocab()
        threading.Thread(target=vocab.load, daemon=True, name="word-card").start()

    def wait() -> None:
        if not widget.winfo_exists():
            return
        if vocab.ready:
            done(vocab)
        else:
            widget.after(80, wait)
    wait()


def place_word(app, lang: str, slug: str, mark: str) -> None:
    """Положить слово в раздел. Прогресс берём в момент нажатия: его мог открыть другой отсек."""
    from stamina import storage
    from stamina.mobile_module.service import _load, _refresh_screen
    scr, prog = _load(app, storage.DATA_DIR, lang)
    prog.set_mark(slug, mark)
    if scr is not None:
        _refresh_screen(scr)


def mark_of(app, lang: str, slug: str) -> str:
    from stamina import storage
    from stamina.mobile_module.service import _load
    return _load(app, storage.DATA_DIR, lang)[1].mark(slug)


class SortRow(tk.Frame):
    """«✓ ЗНАЮ» и «✕ НЕ ЗНАЮ». Повторное нажатие возвращает слово в основной список."""

    def __init__(self, master, app, lang: str, word: str, *, bg: str, fg: str, on_found=None) -> None:
        super().__init__(master, bg=bg)
        self.app, self.lang, self.word, self.on_found = app, lang, word, on_found
        self.slug = ""
        self.note = tk.Label(self, text="", bg=bg, fg=fg, font=theme.font(9), anchor="w", justify="left",
                             wraplength=px(240))
        row = tk.Frame(self, bg=bg)
        row.pack(side=tk.BOTTOM, fill=tk.X)
        self.btns = {}
        for mark, text, color in (("known", _t("✓ ЗНАЮ"), GREEN), ("unknown", _t("✕ НЕ ЗНАЮ"), AMBER)):
            b = HudButton(row, text, lambda m=mark: self.sort(m), height=28, font_size=9, width=118, color=color)
            b.set_enabled(False)
            b.pack(side=tk.LEFT, fill=tk.X, expand=True, padx=(0 if mark == "known" else px(4), 0))
            self.btns[mark] = b
        with_vocab(app, self, lang, self._ready)

    def _say(self, text: str) -> None:
        self.note.configure(text=text)
        self.note.pack(side=tk.TOP, fill=tk.X, pady=(0, px(4)))

    def _ready(self, vocab) -> None:
        rec = word_pick.find(vocab, self.word, self.lang)
        if rec is None:
            self._say(_t("Этого слова нет в словаре языка — отметить его нельзя."))
            return
        self.slug = rec["slug"]
        if rec["word"].lower() != word_pick.normalize(self.word):
            self._say(_t("Начальная форма: {0}").format(rec["word"]))
        for b in self.btns.values():
            b.set_enabled(True)
        self._paint(mark_of(self.app, self.lang, self.slug))
        if self.on_found:
            self.on_found(rec)

    def _paint(self, mark: str) -> None:
        self.mark = mark
        for key, b in self.btns.items():
            b.set_active(key == mark)

    def sort(self, mark: str) -> None:
        mark = "" if mark == self.mark else mark
        place_word(self.app, self.lang, self.slug, mark)
        self._paint(mark)


# -- слово под указателем -------------------------------------------------------------
def _pick(text: str, at: int) -> str:
    for m in _WORD.finditer(text):
        if m.start() <= at < m.end():
            return m.group() if _LATIN.search(m.group()) else ""
    return ""


def _label_char(w: tk.Label, x: int, y: int) -> int | None:
    """Номер символа подписи под точкой: повторяем перенос строк, который делает Tk."""
    text, font = str(w.cget("text")), _font_obj(w.cget("font"))
    limit = w.winfo_fpixels(str(w.cget("wraplength")))
    lines, base = [], 0
    for para in text.split("\n"):
        start = end = 0
        for m in re.finditer(r"\S+", para):
            if limit > 0 and end > start and font.measure(para[start:m.end()]) > limit:
                lines.append((base + start, para[start:end]))
                start = m.start()
            end = m.end()
        lines.append((base + start, para[start:end]))
        base += len(para) + 1
    widths = [font.measure(s) for _a, s in lines]
    step, wide = font.metrics("linespace"), max(widths)
    pad = int(w.winfo_fpixels(str(w.cget("bd")))) + int(w.winfo_fpixels(str(w.cget("highlightthickness"))))
    padx, pady = pad + int(w.winfo_fpixels(str(w.cget("padx")))), pad + int(w.winfo_fpixels(str(w.cget("pady"))))
    anchor, justify = str(w.cget("anchor")), str(w.cget("justify"))
    free_x, free_y = w.winfo_width() - wide, w.winfo_height() - step * len(lines)
    left = padx if "w" in anchor else free_x - padx if "e" in anchor and anchor != "center" else free_x / 2
    top = pady if anchor.startswith("n") else free_y - pady if anchor.startswith("s") else free_y / 2
    row = int((y - top) // step)
    if not 0 <= row < len(lines):
        return None
    at, line = lines[row]
    inset = {"left": 0, "right": wide - widths[row]}.get(justify, (wide - widths[row]) / 2)
    dx = x - left - inset
    if not 0 <= dx < widths[row]:
        return None
    return at + next(i for i in range(len(line)) if font.measure(line[:i + 1]) > dx)


def word_at(w: tk.Misc, x: int, y: int) -> tuple[str, str]:
    """(слово, вся подпись) под точкой виджета; кнопки, картинки и поля ввода не читаем."""
    if isinstance(w, tk.Label):
        text = str(w.cget("text"))
        at = _label_char(w, x, y) if text.strip() else None
    elif isinstance(w, tk.Text) and str(w.cget("state")) == "disabled":
        i = w.index(f"@{x},{y}")
        box = w.bbox(i)
        if not box or not box[0] <= x < box[0] + box[2] or not box[1] <= y < box[1] + box[3]:
            return "", ""
        text, at = w.get(f"{i} linestart", f"{i} lineend"), int(i.split(".")[1])
    else:
        return "", ""
    return ("", text) if at is None else (_pick(text, at), text)


# -- удержание в отсеке языка -----------------------------------------------------------
class Holder:
    def __init__(self, root: tk.Misc) -> None:
        self.root, self.card, self._job, self._from = root, None, None, (0, 0)
        self._bound = root.bind("<ButtonPress-1>", self._press, add="+")
        root.bind("<B1-Motion>", self._move, add="+")
        root.bind("<ButtonRelease-1>", self._stop, add="+")
        root.bind("<MouseWheel>", lambda _e: self.close(), add="+")

    def alive(self) -> bool:
        """Смена скина на лету возвращает окну исходные обработчики — и наши вместе с ними снимает."""
        return self._bound in self.root.bind("<ButtonPress-1>")

    def _stop(self, _e=None) -> None:
        if self._job is not None:
            self.root.after_cancel(self._job)
            self._job = None

    def _move(self, e) -> None:
        if abs(e.x_root - self._from[0]) > SLIP or abs(e.y_root - self._from[1]) > SLIP:
            self._stop()

    def _press(self, e) -> None:
        self._stop()
        if self.card is not None and str(e.widget).startswith(str(self.card)):
            return
        self.close()
        scr = self._screen(e.widget)
        if scr is None:
            return
        word, text = word_at(e.widget, e.x, e.y)
        if word:
            self._from = (e.x_root, e.y_root)
            self._job = self.root.after(HOLD_MS, lambda: self._open(scr, word, text))

    @staticmethod
    def _screen(w):
        from stamina.english.screen import EnglishScreen
        while isinstance(w, tk.Misc):
            if isinstance(w, EnglishScreen):
                return w
            w = w.master
        return None

    def _open(self, scr, word: str, text: str) -> None:
        self._job = None
        if not scr.winfo_exists() or not scr.vocab.ready:
            return
        # Одиночная подпись интерфейса — не слово языка; в предложении переводим любое слово.
        if word_pick.find(scr.vocab, word, scr.lang.code) is None and len(_WORD.findall(text)) < 3:
            return
        self.show(scr, word, *self._from)

    def show(self, scr, word: str, x_root: int, y_root: int) -> None:
        self.close()
        lang = scr.lang.code
        f = self.card = tk.Frame(self.root, bg=PANEL, highlightthickness=1, highlightbackground=CYAN)
        tk.Label(f, text=word, bg=PANEL, fg=CYAN, font=theme.font(14, True), anchor="w").pack(
            fill=tk.X, padx=px(10), pady=(px(8), 0))
        f.tr = tk.Label(f, text="…", bg=PANEL, fg=TEXT, font=theme.font(12), anchor="w", justify="left",
                        wraplength=px(240))
        f.tr.pack(fill=tk.X, padx=px(10), pady=(0, px(6)))
        say = HudButton(f, _t("♪ ПРОИЗНЕСТИ"), lambda: scr.say(word), height=28, font_size=9, width=240)
        say.align = "w"
        say.pack(fill=tk.X, padx=px(8), pady=(0, px(4)))

        def found(rec) -> None:
            tr = scr.progress.tr(rec["slug"])
            if tr:
                f.tr.configure(text=tr)
        f.sort = SortRow(f, scr.app, lang, word, bg=PANEL, fg=theme.MUTED, on_found=found)
        f.sort.pack(fill=tk.X, padx=px(8), pady=(0, px(8)))
        if f.tr.cget("text") == "…":
            uplink(scr.app, f.tr, word, lang)
        settle(f, self.root, x_root - self.root.winfo_rootx(), y_root - self.root.winfo_rooty())
        self._keys(f)
        f.back = self.root.focus_get()
        f.focus_set()

    def _keys(self, w) -> None:
        w.bind("<Escape>", lambda _e: (self.close(), "break")[1])
        for c in w.winfo_children():
            self._keys(c)

    def close(self) -> None:
        f, self.card = self.card, None
        if f is None or not f.winfo_exists():
            return
        back = getattr(f, "back", None)
        f.destroy()
        try:
            (back or self.root).focus_set()
        except tk.TclError:                     # страницу под карточкой уже перерисовали
            self.root.focus_set()


def uplink(app, label: tk.Label, word: str, lang: str) -> None:
    """Перевод слова тем же UPLINK, что под набором и в книге."""
    from stamina.translator import direction
    sl, tl = direction(lang, app.store.settings.get("uplink_target"))
    tr = app.get_translator()
    tr.request(word, sl, tl, priority=0, group="word")

    def look(tries: int = 0) -> None:
        if not label.winfo_exists() or label.cget("text") != "…":
            return
        hit = tr.cached(word, sl, tl)
        if hit is None:
            tr.poll()
            hit = tr.cached(word, sl, tl)
        if hit is not None or tries >= 60:
            label.configure(text=hit or _t("перевод недоступен"))
        else:
            label.after(120, lambda: look(tries + 1))
    look()


def attach(screen) -> None:
    """Один обработчик на окно: отсеки языков создаются и закрываются много раз."""
    root = screen.winfo_toplevel()
    holder = getattr(root, "_word_holder", None)
    if holder is None or not holder.alive():
        root._word_holder = Holder(root)
