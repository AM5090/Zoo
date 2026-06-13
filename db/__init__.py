# db/__init__.py
"""
Пакет для работы с базой данных (SQLAlchemy ORM)
"""

from .models import (
    Base,
    User,
    QuizResult,
    Feedback,
    ContactRequest,
    init_db,
    AsyncSessionLocal,
    save_user,
    save_quiz_result,
    save_feedback,
    save_contact_request,
    get_last_user_result,
    get_session,
)

__all__ = [
    "Base",
    "User",
    "QuizResult",
    "Feedback",
    "ContactRequest",
    "init_db",
    "AsyncSessionLocal",
    "save_user",
    "save_quiz_result",
    "save_feedback",
    "save_contact_request",
    "get_last_user_result",
    "get_session",
]