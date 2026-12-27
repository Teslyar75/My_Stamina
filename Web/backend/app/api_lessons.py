"""API endpoints for lessons and vocabulary of the Star Typing ecosystem.

This module provides integration between the desktop application (Star Typing)
and the web version through a shared FastAPI backend.

Supports:
- Synchronization of lessons and progress
- Common format for dictionaries and lessons (JSON)
- Integration with lesson_sentences.py for sentence selection
"""
from __future__ import annotations

from fastapi import APIRouter, Depends, HTTPException
from pydantic import BaseModel, Field
from typing import List, Optional, Dict, Any

from stamina.lessons.lesson_models import Lesson, VocabWord, UserProgress, ApiResponse
from stamina.lessons.lesson_service import (
    get_lesson,
    save_lesson,
    get_vocab_word,
    sync_progress,
    load_session,
)
from stamina.lesson_sentences import shared_word_pool

router = APIRouter(prefix="/lessons", tags=["lessons"])


# --- Models for requests and responses ---

class LessonRequest(BaseModel):
    """Request for creating/updating a lesson."""
    id: str = Field(..., description="Lesson ID")
    title: str = Field(..., description="Lesson title")
    section: str = Field(..., description="Lesson section")
    description: str = Field(default="", description="Description")
    difficulty: str = Field(default="intermediate", description="Difficulty level")
    lang: str = Field(default="en", description="Language")
    words: List[str] = Field(default_factory=list, description="List of words")
    sentences: List[Dict[str, str]] = Field(
        default_factory=list, description="Lesson sentences"
    )


class ProgressRequest(BaseModel):
    """Request for synchronizing user progress."""
    user_id: str = Field(..., description="User ID")
    current_lesson: str = Field(default="", description="Current lesson")
    completed_lessons: List[str] = Field(
        default_factory=list, description="Completed lessons"
    )
    learned_words: List[str] = Field(
        default_factory=list, description="Learned words"
    )
    accuracy: float = Field(default=0.0, description="Accuracy %")
    wpm: float = Field(default=0.0, description="Words per minute")
    xp: int = Field(default=0, description="XP points")
    level: str = Field(default="beginner", description="Level")
    last_activity: str = Field(default="", description="Last activity")


class WordRequest(BaseModel):
    """Request for getting a word."""
    word_id: str = Field(..., description="Word ID")


# --- Lesson endpoints ---

@router.get("/", response_model=Dict[str, List[Lesson]])
async def get_lessons() -> Dict[str, List[Lesson]]:
    """Get list of all lessons."""
    # TODO: Replace with database retrieval
    return {"lessons": []}


@router.get("/{lesson_id}", response_model=Optional[Lesson])
async def get_lesson_by_id(lesson_id: str) -> Optional[Lesson]:
    """Get lesson by ID."""
    lesson = get_lesson(lesson_id)
    if lesson is None:
        raise HTTPException(status_code=404, detail="Lesson not found")
    return lesson


@router.post("/", response_model=ApiResponse)
async def create_lesson(request: LessonRequest) -> ApiResponse:
    """Create or update a lesson."""
    lesson = Lesson(
        id=request.id,
        title=request.title,
        section=request.section,
        description=request.description,
        difficulty=request.difficulty,
        lang=request.lang,
        words=request.words,
        sentences=request.sentences,
    )
    return save_lesson(lesson)


# --- Progress synchronization endpoints ---

@router.post("/progress", response_model=ApiResponse)
async def sync_user_progress(request: ProgressRequest) -> ApiResponse:
    """Synchronize user progress."""
    progress = UserProgress(
        user_id=request.user_id,
        current_lesson=request.current_lesson,
        completed_lessons=request.completed_lessons,
        learned_words=request.learned_words,
        accuracy=request.accuracy,
        wpm=request.wpm,
        xp=request.xp,
        level=request.level,
        last_activity=request.last_activity,
    )
    return sync_progress(progress)


# --- Vocabulary endpoints ---

@router.get("/vocab", response_model=Dict[str, VocabWord])
async def get_vocab(user_id: str = "") -> Dict[str, VocabWord]:
    """Get vocabulary list for user.

    Returns shared word pool integrating web and desktop data.
    """
    pool_result = shared_word_pool(user_id)
    if pool_result.success and pool_result.data:
        return pool_result.data
    return {}


@router.post("/vocab", response_model=ApiResponse)
async def save_vocab_word(request: WordRequest) -> ApiResponse:
    """Save a word to the dictionary."""
    word = get_vocab_word(request.word_id)
    if word is None:
        raise HTTPException(status_code=404, detail="Word not found")
    # TODO: Save to database
    return ApiResponse.success_response(word.to_dict() if word else None)


# --- Sentence selection endpoint ---

@router.post("/sentences/select", response_model=Dict[str, Any])
async def select_sentence_from_lesson() -> Dict[str, Any]:
    """Open dialog to select a sentence from a lesson.

    Calls the lesson_sentences.show_lesson_sentence_selector()
    interface for selecting a sentence from available lessons.
    Returns structure for integration with the Bridge.

    Returns:
        Dict with status and available lesson sections.
    """
    result = show_lesson_sentence_selector()
    if result.success and result.data:
        return result.data
    return {"status": "error", "message": "Failed to open dialog"}


# --- Shared word pool helper ---

@router.post("/shared-word-pool", response_model=ApiResponse)
async def get_shared_word_pool(user_id: str) -> ApiResponse:
    """Get shared word pool for user.

    Integrates vocabulary from web API and desktop session,
    returning a unified pool without duplicates.

    Args:
        user_id: User identifier for desktop session lookup

    Returns:
        ApiResponse with unified word pool
    """
    return shared_word_pool(user_id)