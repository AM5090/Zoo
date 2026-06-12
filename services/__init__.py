# services/__init__.py
"""
Пакет с бизнес-логикой бота.
"""

from .quiz_service import (
    get_question,
    get_questions_count,
    calculate_result,
    ANIMALS,
    QUESTIONS
)
from .result_service import (
    generate_result_message,
    get_animal_image_path,
    get_share_text
)

__all__ = [
    "get_question",
    "get_questions_count", 
    "calculate_result",
    "ANIMALS",
    "QUESTIONS",
    "generate_result_message",
    "get_animal_image_path",
    "get_share_text"
]