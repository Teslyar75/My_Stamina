"""Работа с предложениями из уроков и наборов слов для слепой печати.
Поддерживает интеграцию с модулями иностранных языков (CEFR, frequency, warehouse и др.).
"""

from __future__ import annotations

from stamina.i18n import t as _t

import random
import tkinter as tk
from typing import Any, Callable

from stamina import english_hook
from stamina.engine import TypingEngine
from stamina.hud import HudPanel, HudButton
from stamina.theme import AMBER, BG, CYAN, LINE, MUTED, PANEL, TEXT, px

from . import english
from . import missions
from . import english_hook as eh
from .text_processing import process_text
from stamina.pilot_screens import L as _L


# --- Доступные разделы уроков (sync with pages_lessons.LESSONS) ---

LESSON_SECTIONS: frozenset[str] = frozenset(
    {"words", "cefr", "frequency", "reading", "warehouse", "verbs", "phrasal",
     "word_formation", "books", "grammar"}
)


def get_lesson_sections(lang_code: str = "en") -> frozenset[str]:
    """Вернуть доступные разделы уроков для заданного языка."""
    return LESSON_SECTIONS


def lessons_for_language(lang_code: str = "en") -> list[dict[str, str]]:
    """Вернуть список уроков для языка.

    Возвращает структуру, совместимую с pages_lessons.visible_lessons.
    """
    from .english.pages_lessons import visible_lessons, sections_for

    sections = sections_for(lang_code)
    return visible_lessons(sections)


def sentence_pool_for_lesson(lesson_id: str, lang_code: str = "en",
                             limit: int = 20) -> list[dict[str, str]]:
    """Вернуть пул предложений из конкретного урока.

    Ищет предложения в словаре/книгах, связанных с уроком.
    """
    from . import english_hook as eh

    progress = eh.get_progress()
    if not progress:
        return []

    sentences: list[dict[str, str]] = []

    # 1. Книги (book_sentences)
    try:
        all_books = eh.list_books(progress)
        for book in all_books:
            sents = eh.sentences_of(progress, book["id"])
            for s in sents:
                en = s.get("en", "").strip()
                if en:
                    sentences.append({
                        "en": en,
                        "ru": s.get("ru", ""),
                        "source": "book",
                        "book_id": book["id"],
                    })
                    if len(sentences) >= limit:
                        return sentences
    except Exception:
        pass

    # 2. Наборы слов (warehouse)
    try:
        vocab = eh.get_vocab()
        if vocab:
            for slug, word in vocab.words.items():
                w_sents = word.get("sentences", [])
                for s in w_sents[:3]:
                    en = (s.get("en") or "").strip()
                    ru = (s.get("ru") or "").strip()
                    if en:
                        sentences.append({
                            "en": en,
                            "ru": ru,
                            "source": "warehouse",
                            "word_slug": slug,
                        })
                        if len(sentences) >= limit:
                            return sentences
    except Exception:
        pass

    return sentences


# --- Выбор предложения из урока ---

def show_lesson_sentence_selector(parent: tk.Master,
                                  lang_code: str = "en",
                                  on_sentence_selected: Callable[[dict], None] | None = None,
                                  title: str = _t("Выбор предложения из урока")) -> tk.Toplevel:
    """Открыть окно выбора предложения из уроков для Мостика.

    Args:
        parent: родительское окно
        lang_code: код языка ("en", "ru" и т.д.)
        on_sentence_selected: колбэк с выбранным предложением {en, ru, source}
        title: заголовок окна

    Returns:
        Toplevel окно
    """
    window = tk.Toplevel(parent)
    window.title(title)
    window.geometry("600x500")
    window.configure(bg=BG)

    # Заголовок
    tk.Label(window, text=title, bg=BG, fg=AMBER, font=("TkDefaultFont", 12, "bold"),
            padx=px(12), pady=px(8)).pack(fill=tk.X)

    # Список уроков
    from .english.pages_lessons import lessons_for_language, sections_for

    sections = sections_for(lang_code)
    lessons = visible_lessons(sections)

    if not lessons:
        tk.Label(window, text=_t("Уроки не найдены для этого языка"), bg=BG, fg=MUTED,
                font=theme.font(10)).pack(pady=px(20))
        return window

    # Фрейм с уроками
    lessons_frame = tk.Frame(window, bg=BG)
    lessons_frame.pack(fill=tk.BOTH, expand=True, padx=px(12), pady=px(6))

    # Список уроков
    listbox_frame = tk.Frame(lessons_frame, bg=PANEL, highlightthickness=1,
                            highlightbackground=LINE)
    listbox_frame.pack(fill=tk.BOTH, expand=True, padx=px(6), pady=px(6))

    listbox = tk.Listbox(listbox_frame, bg=PANEL, fg=TEXT, selectbackground=CYAN,
                        highlightthickness=0, font=theme.font(9))
    listbox.pack(fill=tk.BOTH, expand=True, padx=px(4), pady=px(4))

    # Заполняем список уроков
    for lesson in lessons:
        lid = lesson.get("id", "")
        title_text = lesson.get("title", _("Без названия"))
        hint = lesson.get("hint", "")
        display_text = f"{title_text}"
        if hint:
            display_text += f" — {hint}"
        listbox.insert(tk.END, display_text)

    # Панель с предложениями
    sentences_frame = tk.Frame(window, bg=BG)
    sentences_frame.pack(fill=tk.BOTH, expand=True, padx=px(12), pady=px(6))

    tk.Label(sentences_frame, text=_t("Предложения:"), bg=BG, fg=MUTED,
            font=theme.font(10)).pack(anchor="w")

    sentences_listbox = tk.Listbox(sentences_frame, bg=PANEL, fg=TEXT, selectbackground=CYAN,
                                   highlightthickness=0, font=theme.font(9),
                                   selectmode=tk.SINGLE)
    sentences_listbox.pack(fill=tk.BOTH, expand=True, padx=px(4), pady=px(4))

    # Статус
    status_var = tk.StringVar(value=_t("Выберите урок для загрузки предложений"))
    status_label = tk.Label(window, textvariable=status_var, bg=BG, fg=MUTED,
                           font=theme.font(9))
    status_label.pack(fill=tk.X, padx=px(12), pady=px(4))

    # Текущий пул предложений (для доступа в колбэке)
    current_pool: list[dict[str, str]] = []

    def on_lesson_select(event: tk.Event | None = None) -> None:
        """Обработчик выбора урока."""
        selection = listbox.curselection()
        if not selection:
            return

        lesson_index = selection[0]
        if lesson_index >= len(lessons):
            return

        lesson = lessons[lesson_index]
        lesson_id = lesson.get("id", "")

        # Очищаем список предложений
        sentences_listbox.delete(0, tk.END)

        # Получаем предложения из урока
        status_var.set(_t("Загрузка предложений из урока {0}...").format(lesson.get("title", "")))
        window.update_idletasks()

        current_pool.clear()
        pool = sentence_pool_for_lesson(lesson_id, lang_code, limit=50)

        if not pool:
            status_var.set(_t("Предложения из урока не найдены"))
            return

        current_pool.extend(pool)

        for sent in pool:
            en = sent.get("en", "")[:70]  # обрезаем для отображения
            ru = sent.get("ru", "")[:35]
            display = f"[{sent.get('source', '')}] {en}..."
            sentences_listbox.insert(tk.END, display)

        status_var.set(_t("Найдено {0} предложений").format(len(pool)))

    def on_sentence_select(event: tk.Event | None = None) -> None:
        """Обработчик выбора предложения."""
        selection = sentences_listbox.curselection()
        if not selection:
            return

        index = selection[0]
        if 0 <= index < len(current_pool):
            sent = current_pool[index]
            if on_sentence_selected:
                on_sentence_selected(sent)

    def select_sentence() -> None:
        """Выбрать предложение и закрыть окно."""
        selection = sentences_listbox.curselection()
        if not selection:
            return
        index = selection[0]
        if 0 <= index < len(current_pool):
            sent = current_pool[index]
            if on_sentence_selected:
                on_sentence_selected(sent)
        window.destroy()

    # Привязки
    listbox.bind("<<ListboxSelect>>", on_lesson_select)
    sentences_listbox.bind("<<ListboxSelect>>", on_sentence_select)

    # Кнопка "Выбрать"
    btn_frame = tk.Frame(window, bg=BG)
    btn_frame.pack(fill=tk.X, padx=px(12), pady=px(8))

    HudButton(btn_frame, _t("ВЫБРАТЬ"), select_sentence, color=AMBER,
            height=32, font_size=10).pack(side=tk.RIGHT, padx=px(8))
    HudButton(btn_frame, _t("ОТМЕНА"), lambda: window.destroy(), color=MUTED,
            height=32, font_size=10).pack(side=tk.RIGHT)

    return window


# --- Интеграция с Мостиком (bridge) ---

def _show_lesson_sentence_dialog(app: Any) -> None:
    """Показать диалог выбора предложения из урока.

    Вызывается из Мостика (Ctrl+L) для вставки предложения в набор.
    """
    from stamina import english_hook

    # Получаем прогресс
    progress = getattr(app, "progress", None)
    if not progress:
        return

    # Показываем диалог выбора
    show_lesson_sentence_selector(
        parent=app,
        lang_code=getattr(progress, "lang_code", "en"),
        on_sentence_selected=lambda sent: _on_lesson_sentence_selected(app, sent),
    )


def _on_lesson_sentence_selected(app: Any, sentence: dict) -> None:
    """Обработчик выбранного предложения из урока.

    Вставляет предложение в Мостик для набора слепой печатью.
    """
    en_text = sentence.get("en", "")
    ru_text = sentence.get("ru", "")

    if not en_text:
        return

    # Подготовленное предложение для набора
    from stamina import text_processing

    # Получаем опции cargo
    opts = app.store.settings.get("cargo_opts", {})
    lower = bool(opts.get("lower", True))
    punct = bool(opts.get("punct", True))
    spaces = bool(opts.get("spaces", True))

    # Обрабатываем текст предложения
    prepared = text_processing.process_text(
        en_text,
        lower=lower,
        punct=punct,
        spaces=spaces,
        translit=False,
        yo=False,
        glue=True
    )

    # Сохраняем как свой текст (cargo)
    app.store.save_cargo(prepared, en_text)

    # Переходим в режим cargo на Мостике
    app.show("bridge")
    # Находим экран Мостика и устанавливаем режим cargo
    bridge = app.screens.get("bridge")
    if bridge and hasattr(bridge, "state"):
        # Перезапускаем.engine с предложением
        import time
        now = time.perf_counter()
        from stamina.engine import TypingEngine
        eng = TypingEngine(prepared, index=0, case_sensitive=False)
        bridge.engine = eng
        bridge._update_cursor()
        bridge.refresh_stats()
        # Подставляем подзаголовок
        bridge.strip.set(
            title=_t("ПРЕДЛОЖЕНИЕ ИЗ УРОКА"),
            subtitle=_t("Перепишите предложение: {0}").format(en_text[:50])
        )


# --- Точка входа для инициализации ---

def init_lesson_sentences_integration() -> bool:
    """Инициализировать интеграцию предложений из уроков в систему.

    Вызывается при запуске приложения для регистрации всех компонентов.
    """
    # Регистрируем в cockpit
    import stamina.cockpit as cockpit_mod

    # Добавляем горячую клавишу Ctrl+L в _on_key
    # (уже добавлено в редакции cockpit.py)

    # Регистрируем модуль
    setattr(stamina, "init_lesson_sentences_integration", init_lesson_sentences_integration)

    return True