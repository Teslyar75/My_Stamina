"""Страница «УРОКИ» для отсека «ИНОСТРАННЫЕ ЯЗЫКИ» (de, fr, es, it).

Разворот: слева выбор уровня CEFR (A1–C2), справа список уроков уровня.
При клике на урок — открывается детальная карточка с блоками (words, frequency, grammar, verbs, phrasal, formation).
Структура повторяет мобильный модуль: LevelPathScreen + LessonPathScreen.
"""
from __future__ import annotations

import tkinter as tk
from pathlib import Path
from typing import Callable

from stamina.hud import HudButton
from stamina.i18n import t as _t
from stamina.languages.core.progress import LanguageProgress
from stamina.languages.lesson_builder import get_level_curriculum, LevelCurriculum, Lesson, LessonBlock
from stamina.theme import AMBER, BG, CYAN, GREEN, MUTED, PANEL, TEXT, px
from stamina import theme


LEVELS = ["A1", "A2", "B1", "B2", "C1", "C2"]
LEVEL_TITLES = {
    "A1": "A1 · Выживание",
    "A2": "A2 · Быт",
    "B1": "B1 · Порог",
    "B2": "B2 · Свободно",
    "C1": "C1 · Продвинутый",
    "C2": "C2 · Мастерство",
}

BLOCK_TITLES = {
    "words": "Слова темы",
    "frequency": "Частотные слова",
    "grammar": "Грамматика",
    "verbs": "Глаголы (12 времён)",
    "phrasal": "Фразовые глаголы",
    "formation": "Словообразование",
}

BLOCK_ICONS = {
    "words": "📘",
    "frequency": "🔢",
    "grammar": "📐",
    "verbs": "🔀",
    "phrasal": "🔗",
    "formation": "🧩",
}


def plural(n: int, one: str, few: str, many: str) -> str:
    m10 = n % 10
    m100 = n % 100
    if m10 == 1 and m100 != 11:
        return f"{n} {one}"
    if 2 <= m10 <= 4 and (m100 < 12 or m100 > 14):
        return f"{n} {few}"
    return f"{n} {many}"


class LessonsPage:
    """Страница уроков: выбор уровня + список уроков + детальная карточка."""

    def __init__(
        self,
        parent: tk.Widget,
        plugin,
        progress: LanguageProgress | None,
        app,
        vocab,
        on_back: Callable[[], None] | None = None,
    ) -> None:
        self.parent = parent
        self.plugin = plugin
        self.progress = progress
        self.app = app
        self.vocab = vocab
        self.on_back = on_back
        self.engine = plugin.get_grammar_engine()

        self.current_level: str = "A1"
        self.current_lesson: Lesson | None = None
        self.mode: str = "list"  # "list" или "detail"
        self.curriculum: LevelCurriculum | None = None

        # Проверить, поддерживает ли плагин структуру уроков (levels + lesson_summaries)
        self._supports_lessons = (
            hasattr(self.engine, "levels")
            and hasattr(self.engine, "lesson_summaries")
            and hasattr(self.engine, "lesson")
        )

        self.frame = tk.Frame(parent, bg=BG)
        self.frame.pack(fill=tk.BOTH, expand=True)

        self._build_ui()
        if self._supports_lessons:
            self._load_curriculum(self.current_level)
        else:
            self._show_not_supported()

    def _build_ui(self) -> None:
        # Верхняя панель с кнопкой назад и заголовком
        top = tk.Frame(self.frame, bg=PANEL, height=px(48))
        top.pack(fill=tk.X)
        top.pack_propagate(False)

        if self.on_back:
            HudButton(top, _t("← НАЗАД"), self.on_back, height=32, font_size=10).pack(
                side=tk.LEFT, padx=px(12), pady=px(8)
            )

        self.title_label = tk.Label(
            top,
            text=_t("УРОКИ"),
            fg=TEXT,
            bg=PANEL,
            font=theme.font(12, bold=True),
        )
        self.title_label.pack(side=tk.LEFT, padx=px(16))

        # Основная область: левая панель (уровни) + правая панель (уроки/детали)
        main = tk.Frame(self.frame, bg=BG)
        main.pack(fill=tk.BOTH, expand=True)

        # Левая панель — выбор уровня CEFR
        self.level_panel = tk.Frame(main, bg=PANEL, width=px(200))
        self.level_panel.pack(side=tk.LEFT, fill=tk.Y)
        self.level_panel.pack_propagate(False)

        tk.Label(
            self.level_panel,
            text=_t("УРОВЕНЬ"),
            fg=MUTED,
            bg=PANEL,
            font=theme.font(10, bold=True),
            anchor="w",
        ).pack(fill=tk.X, padx=px(12), pady=(px(12), px(4)))

        self.level_buttons: dict[str, HudButton] = {}
        for level in LEVELS:
            btn = HudButton(
                self.level_panel,
                LEVEL_TITLES[level],
                lambda l=level: self._select_level(l),
                height=36,
                font_size=10,
                color=PANEL,
            )
            btn.pack(fill=tk.X, padx=px(8), pady=px(2))
            self.level_buttons[level] = btn

        # Правая панель — список уроков или детали урока
        self.content_panel = tk.Frame(main, bg=BG)
        self.content_panel.pack(side=tk.LEFT, fill=tk.BOTH, expand=True)

        # Контейнер для списка уроков
        self.list_container = tk.Frame(self.content_panel, bg=BG)
        self.list_container.pack(fill=tk.BOTH, expand=True)

        # Контейнер для деталей урока (скрыт по умолчанию)
        self.detail_container = tk.Frame(self.content_panel, bg=BG)

        # Скролл для списка
        self.list_canvas = tk.Canvas(self.list_container, bg=BG, highlightthickness=0)
        self.list_scrollbar = tk.Scrollbar(
            self.list_container, orient=tk.VERTICAL, command=self.list_canvas.yview
        )
        self.list_inner = tk.Frame(self.list_canvas, bg=BG)
        self.list_inner.bind(
            "<Configure>",
            lambda e: self.list_canvas.configure(scrollregion=self.list_canvas.bbox("all")),
        )
        self.list_canvas.create_window((0, 0), window=self.list_inner, anchor="nw")
        self.list_canvas.configure(yscrollcommand=self.list_scrollbar.set)
        self.list_canvas.pack(side=tk.LEFT, fill=tk.BOTH, expand=True)
        self.list_scrollbar.pack(side=tk.RIGHT, fill=tk.Y)

        # Скролл для деталей
        self.detail_canvas = tk.Canvas(self.detail_container, bg=BG, highlightthickness=0)
        self.detail_scrollbar = tk.Scrollbar(
            self.detail_container, orient=tk.VERTICAL, command=self.detail_canvas.yview
        )
        self.detail_inner = tk.Frame(self.detail_canvas, bg=BG)
        self.detail_inner.bind(
            "<Configure>",
            lambda e: self.detail_canvas.configure(scrollregion=self.detail_canvas.bbox("all")),
        )
        self.detail_canvas.create_window((0, 0), window=self.detail_inner, anchor="nw")
        self.detail_canvas.configure(yscrollcommand=self.detail_scrollbar.set)

        self._update_level_buttons()

    def _update_level_buttons(self) -> None:
        for level, btn in self.level_buttons.items():
            if level == self.current_level:
                btn.configure(bg=AMBER, fg=BG)
            else:
                btn.configure(bg=PANEL, fg=TEXT)

    def _select_level(self, level: str) -> None:
        if level == self.current_level:
            return
        self.current_level = level
        self.current_lesson = None
        self.mode = "list"
        self._update_level_buttons()
        self._load_level(level)
        self._show_list()

    def _show_list(self) -> None:
        self.mode = "list"
        self.detail_container.pack_forget()
        self.list_container.pack(fill=tk.BOTH, expand=True)
        self.title_label.configure(text=_t("УРОКИ"))

    def _show_detail(self, lesson: dict) -> None:
        self.mode = "detail"
        self.current_lesson = lesson
        self.list_container.pack_forget()
        self.detail_container.pack(fill=tk.BOTH, expand=True)
        self.title_label.configure(text=f"Урок {lesson.get('order', '')} · {lesson.get('title', '')}")
        self._build_lesson_detail(lesson)

    def _load_curriculum(self, level: str) -> None:
        # Очистить список
        for widget in self.list_inner.winfo_children():
            widget.destroy()

        # Загрузить карту уровня через lesson_builder
        try:
            self.curriculum = get_level_curriculum(self.plugin, self.vocab, level)
        except Exception as e:
            tk.Label(
                self.list_inner,
                text=_t("Ошибка загрузки уроков: {0}").format(str(e)),
                fg=MUTED,
                bg=BG,
                font=theme.font(11),
                wraplength=px(400),
                justify="center",
            ).pack(pady=px(40))
            return

        if not self.curriculum or not self.curriculum.lessons:
            tk.Label(
                self.list_inner,
                text=_t("На этом уровне пока нет уроков."),
                fg=MUTED,
                bg=BG,
                font=theme.font(11),
                wraplength=px(400),
                justify="center",
            ).pack(pady=px(40))
            return

        for idx, lesson in enumerate(self.curriculum.lessons):
            self._create_lesson_card(lesson, idx)

    def _create_lesson_card(self, lesson: Lesson, index: int) -> None:
        lesson_id = lesson.id
        is_done = False
        if self.progress:
            is_done = self.progress.grammar_done(lesson_id)

        card = tk.Frame(self.list_inner, bg=PANEL, highlightthickness=1, highlightbackground=theme.LINE)
        card.pack(fill=tk.X, padx=px(12), pady=px(6))

        # Номер и статус
        left = tk.Frame(card, bg=PANEL)
        left.pack(side=tk.LEFT, fill=tk.Y, padx=px(12), pady=px(10))

        num = f"{lesson.index:02d}"
        color = GREEN if is_done else AMBER
        tk.Label(
            left,
            text=num,
            fg=color,
            bg=PANEL,
            font=theme.font(14, bold=True, mono=True),
        ).pack(anchor="center")

        # Информация об уроке
        mid = tk.Frame(card, bg=PANEL)
        mid.pack(side=tk.LEFT, fill=tk.BOTH, expand=True, padx=px(12), pady=px(8))

        tk.Label(
            mid,
            text=lesson.title,
            fg=TEXT,
            bg=PANEL,
            font=theme.font(11, bold=True),
            anchor="w",
        ).pack(fill=tk.X, anchor="w")

        if lesson.subtitle:
            tk.Label(
                mid,
                text=lesson.subtitle,
                fg=MUTED,
                bg=PANEL,
                font=theme.font(10),
                anchor="w",
                wraplength=px(350),
            ).pack(fill=tk.X, anchor="w")

        # Мета-информация: время, упражнения, блоки
        meta_parts = []
        total_items = sum(len(b.items) for b in lesson.blocks)
        total_grammar = sum(len(b.items) for b in lesson.blocks if b.kind == "grammar")
        if total_grammar:
            meta_parts.append(f"грамм: {total_grammar}")
        if total_items:
            meta_parts.append(f"элементов: {total_items}")
        # Примерное время: 1 мин на грамматику + 0.5 на слова/глаголы
        est_min = total_grammar + total_items // 2
        meta_parts.append(f"~{est_min} мин")

        if meta_parts:
            tk.Label(
                mid,
                text="  ·  ".join(meta_parts),
                fg=CYAN,
                bg=PANEL,
                font=theme.font(9),
                anchor="w",
            ).pack(fill=tk.X, anchor="w")

        # Показать какие блоки есть в уроке
        block_names = [BLOCK_TITLES.get(b.kind, b.kind) for b in lesson.blocks if b.items]
        if block_names:
            tk.Label(
                mid,
                text=_t("Блоки: {0}").format(", ".join(block_names)),
                fg=MUTED,
                bg=PANEL,
                font=theme.font(8),
                anchor="w",
                wraplength=px(350),
            ).pack(fill=tk.X, anchor="w")

        # Кнопка открытия
        right = tk.Frame(card, bg=PANEL)
        right.pack(side=tk.RIGHT, padx=px(12), pady=px(8))

        btn_text = _t("ИЗУЧЕНО") if is_done else _t("ОТКРЫТЬ")
        btn_color = GREEN if is_done else CYAN
        HudButton(
            right,
            btn_text,
            lambda l=lesson: self._open_lesson(l),
            height=28,
            font_size=9,
            color=btn_color,
        ).pack()

    def _open_lesson(self, lesson: Lesson) -> None:
        self._show_detail(lesson)

    def _build_lesson_detail(self, lesson: Lesson) -> None:
        # Очистить детали
        for widget in self.detail_inner.winfo_children():
            widget.destroy()

        # Заголовок урока
        header = tk.Frame(self.detail_inner, bg=PANEL)
        header.pack(fill=tk.X, padx=px(12), pady=px(12))

        tk.Label(
            header,
            text=f"Урок {lesson.index} · {lesson.title}",
            fg=TEXT,
            bg=PANEL,
            font=theme.font(14, bold=True),
            anchor="w",
        ).pack(fill=tk.X, anchor="w")

        if lesson.subtitle:
            tk.Label(
                header,
                text=lesson.subtitle,
                fg=MUTED,
                bg=PANEL,
                font=theme.font(11),
                anchor="w",
                wraplength=px(600),
            ).pack(fill=tk.X, anchor="w", pady=(px(4), 0))

        # Мета-информация урока
        meta_parts = []
        total_items = sum(len(b.items) for b in lesson.blocks)
        total_grammar = sum(len(b.items) for b in lesson.blocks if b.kind == "grammar")
        if total_grammar:
            meta_parts.append(f"грамм: {total_grammar}")
        if total_items:
            meta_parts.append(f"элементов: {total_items}")
        est_min = total_grammar + total_items // 2
        meta_parts.append(f"~{est_min} мин")
        meta_parts.append(f"уровень: {lesson.level}")

        if meta_parts:
            tk.Label(
                header,
                text="  ·  ".join(meta_parts),
                fg=CYAN,
                bg=PANEL,
                font=theme.font(10),
                anchor="w",
            ).pack(fill=tk.X, anchor="w", pady=(px(6), 0))

        # Блоки урока
        for block in lesson.blocks:
            if block.items:  # Показываем только непустые блоки
                self._create_block_card(block)

        # Кнопка назад к списку
        back_frame = tk.Frame(self.detail_inner, bg=BG)
        back_frame.pack(fill=tk.X, padx=px(12), pady=px(16))
        HudButton(
            back_frame,
            _t("← К СПИСКУ УРОКОВ"),
            self._show_list,
            height=36,
            font_size=10,
            color=MUTED,
        ).pack(anchor="w")

    def _create_block_card(self, block: LessonBlock) -> None:
        kind = block.kind
        items = block.items

        card = tk.Frame(self.detail_inner, bg=PANEL, highlightthickness=1, highlightbackground=theme.LINE)
        card.pack(fill=tk.X, padx=px(12), pady=px(8))

        # Заголовок блока
        header = tk.Frame(card, bg=PANEL)
        header.pack(fill=tk.X, padx=px(12), pady=px(10))

        icon = BLOCK_ICONS.get(kind, "📐")
        title = BLOCK_TITLES.get(kind, kind.capitalize())

        tk.Label(
            header,
            text=f"{icon}  {title}",
            fg=TEXT,
            bg=PANEL,
            font=theme.font(11, bold=True),
            anchor="w",
        ).pack(side=tk.LEFT, anchor="w")

        count_text = plural(len(items), "пункт", "пункта", "пунктов")
        tk.Label(
            header,
            text=count_text,
            fg=MUTED,
            bg=PANEL,
            font=theme.font(10),
        ).pack(side=tk.LEFT, padx=px(8))

        # Список элементов блока
        items_frame = tk.Frame(card, bg=PANEL)
        items_frame.pack(fill=tk.X, padx=px(12), pady=(0, px(10)))

        for item in items[:5]:  # Показываем первые 5
            item_frame = tk.Frame(items_frame, bg=PANEL)
            item_frame.pack(fill=tk.X, pady=px(2))
            label = item.get("label") or item.get("title") or item.get("slug") or item.get("id") or ""
            if len(label) > 60:
                label = label[:57] + "..."
            # Показать дополнительную информацию для разных типов
            detail_parts = []
            if kind == "words" or kind == "frequency":
                trans = item.get("translation")
                if trans:
                    detail_parts.append(trans)
                pos = item.get("pos")
                if pos:
                    detail_parts.append(pos)
            elif kind == "grammar":
                detail = item.get("detail")
                if detail:
                    detail_parts.append(detail)
                level = item.get("level")
                if level:
                    detail_parts.append(f"[{level}]")
            elif kind == "verbs":
                trans = item.get("translation")
                if trans:
                    detail_parts.append(trans)
                level = item.get("level")
                if level:
                    detail_parts.append(f"[{level}]")

            detail_text = " — " + " / ".join(detail_parts) if detail_parts else ""
            tk.Label(
                item_frame,
                text=f"  • {label}{detail_text}",
                fg=TEXT,
                bg=PANEL,
                font=theme.font(10),
                anchor="w",
            ).pack(fill=tk.X, anchor="w")

        if len(items) > 5:
            tk.Label(
                items_frame,
                text=f"  ... и ещё {len(items) - 5} {plural(len(items) - 5, 'пункт', 'пункта', 'пунктов')}",
                fg=MUTED,
                bg=PANEL,
                font=theme.font(9),
                anchor="w",
            ).pack(fill=tk.X, anchor="w", pady=px(2))

    def _show_not_supported(self) -> None:
        for widget in self.frame.winfo_children():
            widget.destroy()
        msg = tk.Frame(self.frame, bg=BG)
        msg.pack(fill=tk.BOTH, expand=True)
        tk.Label(
            msg,
            text=_t("Структура уроков по уровням CEFR доступна для немецкого, французского, испанского и итальянского языков."),
            fg=MUTED,
            bg=BG,
            font=theme.font(12),
            wraplength=px(500),
            justify="center",
        ).pack(expand=True)
        tk.Label(
            msg,
            text=_t("Для английского языка используйте вкладку «ГРАММАТИКА» (курс Мёрфи)."),
            fg=CYAN,
            bg=BG,
            font=theme.font(11),
            wraplength=px(500),
            justify="center",
        ).pack(pady=px(12))

    def destroy(self) -> None:
        try:
            self.frame.destroy()
        except tk.TclError:
            pass


def build_lessons_page(parent, plugin, progress, app, vocab) -> LessonsPage:
    """Фабрика для создания страницы уроков."""
    return LessonsPage(parent, plugin, progress, app, vocab)