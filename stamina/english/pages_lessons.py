"""Вкладка «УРОКИ» — та же разбивка на тематические уроки, что в «Мобильном модуле».

Экран повторяет меню «Учить» приложения MyLingoStar Mobile: иконка, название,
подсказка и стрелка у каждого урока. Уроки фильтруются по доступным разделам
языка (как `LearnMenu` в мобильном приложении), а открываются во вкладках
«Стандартного варианта».
"""
from __future__ import annotations

import tkinter as tk

from stamina import theme
from stamina.i18n import t as _t
from stamina.progress_mark import ProgressMark
from stamina.theme import AMBER, BG, CYAN, MUTED, PANEL, TEXT, px

from .ui import L, ScrollFrame

#: Порядок, иконки, названия и подсказки — как в LearnMenu мобильного приложения.
LESSONS: list[dict[str, str]] = [
    {
        "id": "search",
        "icon": "🔍",
        "title": _t("Найти слово"),
        "hint": _t("Карточка слова: перевод, примеры, произношение и озвучка."),
        "section": "words",
        "target": "search",
    },
    {
        "id": "warehouse",
        "icon": "🗄️",
        "title": _t("Склад слов"),
        "hint": _t("Качественные повторения, цель 5/10/15/20 и подсказка по удержанию."),
        "section": "warehouse",
        "target": "warehouse",
    },
    {
        "id": "books",
        "icon": "📖",
        "title": _t("Книги"),
        "hint": _t("Свои книги и свободный каталог — читайте, слушайте и проверяйте чтение."),
        "section": "books",
        "target": "books",
    },
    {
        "id": "grammar",
        "icon": "✍️",
        "title": _t("Грамматика"),
        "hint": _t("Уроки с теорией, таблицами и упражнениями."),
        "section": "grammar",
        "target": "grammar",
    },
    {
        "id": "verbs",
        "icon": "🔧",
        "title": _t("Склонение глаголов"),
        "hint": _t("12 времён с примерами и проверкой произношения каждой формы."),
        "section": "verbs",
        "target": "verbs",
    },
    {
        "id": "phrasal",
        "icon": "🔗",
        "title": _t("Фразовые глаголы"),
        "hint": _t("20 базовых глаголов, 152 связки с CEFR, примерами и озвучкой."),
        "section": "phrasal",
        "target": "phrasal",
    },
    {
        "id": "word_formation",
        "icon": "🧩",
        "title": _t("Словообразование"),
        "hint": _t("Префиксы, суффиксы, конверсия, сложные слова и семейства слов."),
        "section": "word_formation",
        "target": "word_formation",
    },
    {
        "id": "cefr",
        "icon": "🎓",
        "title": _t("Наборы слов A1 — C2"),
        "hint": _t("Восемь уровней: каждый следующий открывается на 80% предыдущего."),
        "section": "cefr",
        "target": "cefr",
    },
    {
        "id": "frequency",
        "icon": "🔤",
        "title": _t("Другие наборы слов"),
        "hint": _t("Частотные наборы: от тысячи самых нужных слов до dev-interview."),
        "section": "frequency",
        "target": "frequency",
    },
    #: Вкладка «Путь» — повторяет структуру уроков мобильного модуля.
    {
        "id": "path",
        "icon": "📍",
        "title": _t("Путь"),
        "hint": _t("Тематические уроки по уровням A1–C2"),
        "section": "words",
        "target": "path",
    },
]

#: Подсказки для языков-плагинов (у них нет склада и книг) — как в LearnMenu.
PLUGIN_HINTS: dict[str, str] = {
    "grammar": _t("Уроки с теорией, таблицами и упражнениями."),
    "cefr": _t("Уровни от A1 до C2. Слова приходят из плагина выбранного языка."),
    "frequency": _t("Частотные наборы выбранного языка. Слова приходят из плагина."),
}

#: Разделы, которые есть у английского отсека (как `available_sections` в API).
EN_SECTIONS: frozenset[str] = frozenset(
    {"words", "cefr", "frequency", "reading", "warehouse", "verbs", "phrasal",
     "word_formation", "books", "grammar"}
)
#: Разделы языков-плагинов DE/ES/FR/IT.
PLUGIN_SECTIONS: frozenset[str] = frozenset({"words", "cefr", "frequency", "reading", "grammar"})


def sections_for(code: str) -> frozenset[str]:
    """Доступные разделы языка — по тому же правилу, что отдаёт `/api/languages`."""
    return EN_SECTIONS if code == "en" else PLUGIN_SECTIONS


def visible_lessons(sections: frozenset[str] | set[str] | None, *, plugin: bool = False) -> list[dict[str, str]]:
    """Отфильтровать уроки по доступным разделам — та же логика, что в LearnMenu.

    `sections=None` — ограничений нет, показываем всё меню.
    """
    out: list[dict[str, str]] = []
    for item in LESSONS:
        sid = item["id"]
        if sections is None:
            ok = True
        elif sid == "phrasal":
            # Фразовые глаголы доступны, когда есть phrasal или verbs.
            ok = "phrasal" in sections or "verbs" in sections
        elif sid == "word_formation":
            # Словообразование — рядом с глаголами/фразовыми.
            ok = bool({"word_formation", "verbs", "phrasal"} & set(sections))
        else:
            ok = item["section"] in sections
        if not ok:
            continue
        row = dict(item)
        if plugin and sid in PLUGIN_HINTS:
            row["hint"] = PLUGIN_HINTS[sid]
        out.append(row)
    return out


def lessons_for_pack(pack) -> list[dict[str, str]]:
    """Меню уроков для языка-пакета (stamina.english.langpack.LangPack)."""
    plugin = not getattr(pack, "is_english", False)
    return visible_lessons(sections_for(getattr(pack, "code", "en")), plugin=plugin)


class LessonsPage(tk.Frame):
    """Экран «УРОКИ»: список тематических уроков, как в мобильном модуле."""

    def __init__(self, master, ctx=None) -> None:
        super().__init__(master, bg=BG)
        self.ctx = ctx
        self._cards: list[tuple[dict[str, str], tk.Frame]] = []
        self._marks: dict[str, ProgressMark] = {}
        self._marks_job = None
        self._build()

    # -- построение -----------------------------------------------------------
    def _pack_of_lang(self):
        if self.ctx is None:
            return None
        return getattr(self.ctx, "lang", None)

    def lessons(self) -> list[dict[str, str]]:
        pack = self._pack_of_lang()
        if pack is not None:
            return lessons_for_pack(pack)
        return visible_lessons(None)

    def _build(self) -> None:
        top = tk.Frame(self, bg=BG)
        top.pack(fill=tk.X, padx=px(12), pady=(px(6), px(2)))
        self.title = L(top, _t("УРОКИ"), fg=AMBER, size=14, bold=True, bg=BG)
        self.title.pack(side=tk.LEFT)
        pack = self._pack_of_lang()
        if pack is not None:
            L(top, f"{getattr(pack, 'flag', '')}  {getattr(pack, 'title', '')}".strip(),
              fg=MUTED, size=9, bold=True, bg=BG).pack(side=tk.LEFT, padx=(px(10), 0))
        self.lead = L(
            top,
            _t("Выберите раздел. Слова, уровни и книги приходят из общего аккаунта."),
            fg=MUTED, size=9, bg=BG,
        )
        self.lead.pack(side=tk.RIGHT)

        self.sf = ScrollFrame(self, bg=BG)
        self.sf.pack(fill=tk.BOTH, expand=True, padx=px(6), pady=px(6))
        self._render()

    def _render(self) -> None:
        for w in self.sf.inner.winfo_children():
            w.destroy()
        self._cards = []
        self._marks = {}
        for item in self.lessons():
            self._cards.append((item, self._make_card(self.sf.inner, item)))
        self.sf.top()
        self._sync_marks()

    # -- прогресс разделов -------------------------------------------------------
    def _passed(self, target: str) -> tuple[int, int] | None:
        """(пройдено, всего) раздела; None - у поиска, склада и книг общего конца нет."""
        ctx = self.ctx
        p = getattr(ctx, "progress", None)
        pack = self._pack_of_lang()
        if p is None or pack is None:
            return None
        if target == "frequency":
            slugs = {w["slug"] for s in pack.sets for w in ctx.vocab.in_set(s[0])}
            return p.known_or_learned(slugs), len(slugs)
        if target == "cefr":
            slugs = {w["slug"] for lv in pack.cefr.available() for w in pack.cefr.prepared_view(lv)}
            return p.known_or_learned(slugs), len(slugs)
        if not pack.is_english:
            return None
        if target == "grammar":
            from . import pages_grammar
            units = pages_grammar.gl.units()
            return sum(1 for u in units if p.grammar_done(u["n"])), len(units)
        if target == "verbs":
            from . import verbs
            words = [e["slug"] for e in verbs.entries()]
            return sum(1 for w in words if p.verb_mark(w) == "known"), len(words)
        if target == "phrasal":
            from . import pages_phrasal as pp
            ids = {e["id"] for e in pp.phrasal.PhrasalDB(pp.DATA_PATH).get_all()}
            return len(ids & set(p.data.get("phrasal_known") or ())), len(ids)
        if target == "word_formation":
            from .word_formation import WordFormationDB
            ids = {e["id"] for e in WordFormationDB().all_entries()}
            return len(ids & set(p.data.get("wf_known") or ())), len(ids)
        return None

    def _sync_marks(self) -> None:
        """Полоски появляются следом за страницей, по одной: первый подсчёт уровней A1-C2 - до секунды."""
        if self._marks_job is not None:
            self.after_cancel(self._marks_job)
        self._marks_job = self.after(30, self._next_mark, list(self._marks))

    def _next_mark(self, todo: list[str]) -> None:
        self._marks_job = None
        if not self.winfo_exists() or not todo:
            return
        if not getattr(getattr(self.ctx, "vocab", None), "ready", True):      # словарь ещё читается
            self._marks_job = self.after(700, self._next_mark, todo)
            return
        target, mark = todo[0], self._marks.get(todo[0])
        try:
            got = self._passed(target)
        except Exception:  # noqa: BLE001 - раздел без данных остаётся без полоски
            got = None
        if mark is not None:
            if got and got[1]:
                mark.set(*got)
                if not mark.winfo_manager():
                    mark.pack(fill=tk.X, pady=(px(4), 0))
            else:
                mark.pack_forget()
        self._marks_job = self.after(30, self._next_mark, todo[1:])

    def _make_card(self, parent, item: dict[str, str]) -> tk.Frame:
        card = tk.Frame(parent, bg=PANEL, highlightthickness=1,
                        highlightbackground=theme.LINE_HI, cursor="hand2")
        card.pack(fill=tk.X, padx=px(6), pady=px(4))

        body = tk.Frame(card, bg=PANEL)
        body.pack(fill=tk.X, padx=px(14), pady=px(10))

        icon = tk.Label(body, text=item["icon"], bg=PANEL, fg=TEXT, font=theme.font(22))
        icon.pack(side=tk.LEFT, padx=(0, px(12)))

        text = tk.Frame(body, bg=PANEL)
        text.pack(side=tk.LEFT, fill=tk.X, expand=True)
        title = tk.Label(text, text=item["title"], bg=PANEL, fg=TEXT,
                         font=theme.font(13, True), anchor="w", justify="left")
        title.pack(anchor="w")
        hint = tk.Label(text, text=item["hint"], bg=PANEL, fg=MUTED,
                        font=theme.font(9), anchor="w", justify="left",
                        wraplength=px(640))
        hint.pack(anchor="w", pady=(px(2), 0))

        arrow = tk.Label(body, text="→", bg=PANEL, fg=CYAN, font=theme.font(16, True))
        arrow.pack(side=tk.RIGHT, padx=(px(10), 0))

        mark = ProgressMark(text)
        self._marks[item["target"]] = mark

        def _wrap(event) -> None:
            try:
                hint.configure(wraplength=max(px(220), event.width - px(24)))
            except tk.TclError:
                pass

        card.bind("<Configure>", _wrap)

        def _enter(_e=None) -> None:
            try:
                card.configure(highlightbackground=AMBER)
            except tk.TclError:
                pass

        def _leave(_e=None) -> None:
            try:
                card.configure(highlightbackground=theme.LINE_HI)
            except tk.TclError:
                pass

        def _click(_e=None, target=item["target"]) -> None:
            self.activate(target)

        for w in (card, body, icon, text, title, hint, arrow, mark):
            w.bind("<Button-1>", _click)
            w.bind("<Enter>", _enter)
            w.bind("<Leave>", _leave)
            try:
                w.configure(cursor="hand2")
            except tk.TclError:
                pass
        return card

    # -- действия ---------------------------------------------------------------
    def activate(self, target: str) -> None:
        """Открыть урок в соответствующей вкладке «Стандартного варианта»."""
        opener = getattr(self.ctx, "open_lesson", None)
        if callable(opener):
            opener(target)

    def card_ids(self) -> list[str]:
        return [item["id"] for item, _card in self._cards]

    def refresh(self) -> None:
        # Набор доступных уроков зависит только от языка; перерисовываем, если он сменился.
        want = [item["id"] for item in self.lessons()]
        if want != self.card_ids():
            self._render()
        else:
            self._sync_marks()

    def on_key(self, event) -> None:
        pass
