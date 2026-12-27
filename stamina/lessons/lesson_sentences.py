"""Модуль выбора предложений из уроков и работы с общим пулом слов.

Содержит функцию show_lesson_sentence_selector() для диалога выбора урока
и shared_word_pool() для получения общего пула слов из десктопа и веба.
"""

from typing import Dict, List, Any, Optional
from dataclasses import dataclass

from stamina.lesson_models import VocabWord, Lesson, ApiResponse
from stamina.lesson_service import get_vocab_word, load_session, sync_progress


def show_lesson_sentence_selector() -> Dict[str, Any]:
    """Показать диалог выбора предложения из урока.

    Returns:
        Dict с результатом выбора урока
    """
    # TODO: Реализовать диалог выбора урока в Tkinter интерфейсе
    # Включает выбор из 10 разделов: words, cefr, frequency, reading,
    # warehouse, verbs, phrasal, word_formation, books, grammar
    return ApiResponse.success_response({"selected_lesson": None}).to_dict()


def shared_word_pool(user_id: str) -> Dict[str, Any]:
    """Получить общий пул слов для пользователя из веба и десктопа.

    Объединяет слова из веб-API и десктопной сессии, избегая дубликатов.

    Args:
        user_id: Идентификатор пользователя

    Returns:
        Dict с результатом {success: bool, words: list} или ошибка
    """
    # 1. Получаем слова из веб-API
    web_result = get_vocab_word("")  # placeholder - в реальности запрос к API
    web_words: List[VocabWord] = []
    if web_result and web_result.success:
        web_data = web_result.data
        if web_data and isinstance(web_data, dict):
            words_data = web_data.get("words", [])
            web_words = [VocabWord.from_dict(w) for w in words_data] if words_data else []

    # 2. Получаем слова из десктопной сессии
    session_result = load_session(user_id)
    desktop_words: List[VocabWord] = []
    if session_result and session_result.success:
        session_data = session_result.data
        if session_data and isinstance(session_data, dict):
            learned_words = session_data.get("learned_words", [])
            # Создаем VocabWord объекты из ID выученных слов
            for word_id in learned_words:
                desktop_words.append(VocabWord(word=word_id, translation="", difficulty="medium"))

    # 3. Объединяем и удаляем дубликаты по слову
    all_words: List[VocabWord] = web_words + desktop_words
    seen_words: set = set()
    unique_words: List[VocabWord] = []

    for word in all_words:
        if word.word not in seen_words:
            seen_words.add(word.word)
            unique_words.append(word)

    # 4. Возвращаем общий пул
    word_dicts: List[Dict[str, Any]] = [w.to_dict() for w in unique_words]
    return ApiResponse.success_response({"words": word_dicts}).to_dict()