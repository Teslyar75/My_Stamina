"""JSON-модели для урока, слова и прогресса пользователя.

Содержат структуру данных, общую для desktop и web версий проекта.
Все модели сериализуются/десериализуются в JSON формат.
"""

from dataclasses import dataclass, field
from datetime import datetime
from typing import List, Optional, Dict, Any


@dataclass
class VocabWord:
    """Модель одного слова для изучения."""
    word: str
    translation: str
    examples: List[str] = field(default_factory=list)
    difficulty: str = "medium"  # easy, medium, hard
    category: str = "common"  # common, rare, technical, etc.

    def to_dict(self) -> Dict[str, Any]:
        """Преобразовать в словарь JSON."""
        return {
            "word": self.word,
            "translation": self.translation,
            "examples": self.examples,
            "difficulty": self.difficulty,
            "category": self.category,
        }

    @classmethod
    def from_dict(cls, data: Dict[str, Any]) -> "VocabWord":
        """Создать из словаря JSON."""
        return cls(
            word=data.get("word", ""),
            translation=data.get("translation", ""),
            examples=data.get("examples", []),
            difficulty=data.get("difficulty", "medium"),
            category=data.get("category", "common"),
        )


@dataclass
class Lesson:
    """Модель урока для изучения языка."""
    id: str
    title: str
    section: str  # words, cefr, frequency, reading, warehouse, verbs, phrasal, word_formation, books, grammar
    description: str = ""
    difficulty: str = "medium"
    lang: str = "en"  # язык (en, ru, es, fr и т.д.)
    words: List[VocabWord] = field(default_factory=list)
    sentences: List[str] = field(default_factory=list)  # предложения для набора

    def to_dict(self) -> Dict[str, Any]:
        """Преобразовать в словарь JSON."""
        return {
            "id": self.id,
            "title": self.title,
            "section": self.section,
            "description": self.description,
            "difficulty": self.difficulty,
            "lang": self.lang,
            "words": [w.to_dict() for w in self.words],
            "sentences": self.sentences,
        }

    @classmethod
    def from_dict(cls, data: Dict[str, Any]) -> "Lesson":
        """Создать из словаря JSON."""
        words_data = data.get("words", [])
        words = [VocabWord.from_dict(w) for w in words_data] if words_data else []
        return cls(
            id=data.get("id", ""),
            title=data.get("title", ""),
            section=data.get("section", ""),
            description=data.get("description", ""),
            difficulty=data.get("difficulty", "medium"),
            lang=data.get("lang", "en"),
            words=words,
            sentences=data.get("sentences", []),
        )


@dataclass
class UserProgress:
    """Модель прогресса пользователя."""
    user_id: str
    current_lesson: Optional[str] = None  # ID текущего урока
    completed_lessons: List[str] = field(default_factory=list)  # ID completed lessons
    learned_words: List[str] = field(default_factory=list)  # ID learned words
    accuracy: float = 0.0  # процент точности (0-100)
    wpm: float = 0.0  # words per minute
    xp: int = 0  # опытные очки
    level: int = 1  # уровень пользователя
    last_activity: Optional[datetime] = None  # последняя активность

    def to_dict(self) -> Dict[str, Any]:
        """Преобразовать в словарь JSON."""
        return {
            "user_id": self.user_id,
            "current_lesson": self.current_lesson,
            "completed_lessons": self.completed_lessons,
            "learned_words": self.learned_words,
            "accuracy": self.accuracy,
            "wpm": self.wpm,
            "xp": self.xp,
            "level": self.level,
            "last_activity": self.last_activity.isoformat() if self.last_activity else None,
        }

    @classmethod
    def from_dict(cls, data: Dict[str, Any]) -> "UserProgress":
        """Создать из словаря JSON."""
        last_activity = None
        if data.get("last_activity"):
            last_activity = datetime.fromisoformat(data["last_activity"])
        return cls(
            user_id=data.get("user_id", ""),
            current_lesson=data.get("current_lesson"),
            completed_lessons=data.get("completed_lessons", []),
            learned_words=data.get("learned_words", []),
            accuracy=data.get("accuracy", 0.0),
            wpm=data.get("wpm", 0.0),
            xp=data.get("xp", 0),
            level=data.get("level", 1),
            last_activity=last_activity,
        )


@dataclass
class ApiResponse:
    """Общая схема ответа API."""
    success: bool
    data: Optional[Any] = None
    error: Optional[str] = None
    timestamp: Optional[str] = None

    def to_dict(self) -> Dict[str, Any]:
        """Преобразовать в словарь JSON."""
        return {
            "success": self.success,
            "data": self.data,
            "error": self.error,
            "timestamp": self.timestamp,
        }

    @classmethod
    def success_response(cls, data: Any = None) -> "ApiResponse":
        """Создать успешный ответ."""
        return cls(success=True, data=data, timestamp=datetime.utcnow().isoformat())

    @classmethod
    def error_response(cls, error: str) -> "ApiResponse":
        """Создать ответ с ошибкой."""
        return cls(success=False, error=error, timestamp=datetime.utcnow().isoformat())
