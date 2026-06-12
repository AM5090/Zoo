"""
Хендлер обратной связи — собирает отзывы пользователей о боте.
"""

from aiogram import Router, types
from aiogram.filters import Command
from aiogram.fsm.context import FSMContext
from aiogram.fsm.state import State, StatesGroup
from aiogram.types import (
    ReplyKeyboardMarkup,
    KeyboardButton,
    ReplyKeyboardRemove,
    InlineKeyboardMarkup,
    InlineKeyboardButton
)

from config import FEEDBACK_MESSAGE, FEEDBACK_THANKS
from db import save_feedback, save_user

router = Router()


# Состояния для отзыва

class FeedbackStates(StatesGroup):
    """
    Состояния для сбора отзыва:
    - waiting_for_message: ожидание текста отзыва
    - waiting_for_rating: ожидание оценки (опционально)
    """
    waiting_for_message = State()
    waiting_for_rating = State()


# Клавиатуры

def get_feedback_keyboard() -> ReplyKeyboardMarkup:
    """
    Создаёт клавиатуру с кнопкой отмены для процесса отзыва.
    """
    return ReplyKeyboardMarkup(
        keyboard=[
            [KeyboardButton(text="❌ Отменить")]
        ],
        resize_keyboard=True,
        one_time_keyboard=False
    )


def get_rating_keyboard() -> InlineKeyboardMarkup:
    """
    Создаёт инлайн-клавиатуру для оценки бота (от 1 до 5).
    """
    buttons = []
    for i in range(1, 6):
        buttons.append(InlineKeyboardButton(text=f"{i} ⭐️", callback_data=f"rating_{i}"))
    
    return InlineKeyboardMarkup(inline_keyboard=[
        buttons[:3],
        buttons[3:],
        [InlineKeyboardButton(text="❌ Пропустить оценку", callback_data="rating_skip")]
    ])


def get_cancel_keyboard() -> ReplyKeyboardMarkup:
    """
    Клавиатура для возврата в главное меню.
    """
    return ReplyKeyboardMarkup(
        keyboard=[
            [KeyboardButton(text="🌟 Начать викторину")]
        ],
        resize_keyboard=True
    )


# Команда /feedback — начало сбора отзыва

@router.message(Command("feedback"))
async def cmd_feedback(message: types.Message, state: FSMContext) -> None:
    """
    Обработчик команды /feedback.
    Запускает процесс сбора отзыва.
    """
    user = message.from_user
    await save_user(
        user_id=user.id,
        username=user.username,
        first_name=user.first_name,
        last_name=user.last_name
    )
    
    await state.clear()
    
    await state.set_state(FeedbackStates.waiting_for_message)
    
    keyboard = get_feedback_keyboard()
    await message.answer(
        FEEDBACK_MESSAGE,
        reply_markup=keyboard,
        parse_mode="HTML"
    )


# Обработка текста отзыва

@router.message(FeedbackStates.waiting_for_message)
async def process_feedback_message(message: types.Message, state: FSMContext) -> None:
    """
    Получает текст отзыва от пользователя.
    """
    if message.text == "❌ Отменить":
        await cancel_feedback(message, state)
        return
    
    feedback_text = message.text.strip()
    
    if not feedback_text or len(feedback_text) < 3:
        await message.answer(
            "📝 Пожалуйста, напиши отзыв чуть подробнее (минимум 3 символа).\n\n"
            "Если хочешь отменить — нажми «❌ Отменить».",
            reply_markup=get_feedback_keyboard()
        )
        return
    
    await state.update_data(feedback_text=feedback_text)
    await state.set_state(FeedbackStates.waiting_for_rating)
    
    keyboard = get_rating_keyboard()
    await message.answer(
        "⭐️ Оцени бота от 1 до 5 (по желанию):\n\n"
        "1 — ужасно, 5 — отлично",
        reply_markup=keyboard,
        parse_mode="HTML"
    )


# Обработка оценки 

@router.callback_query(FeedbackStates.waiting_for_rating, lambda c: c.data and c.data.startswith("rating_"))
async def process_rating(callback: types.CallbackQuery, state: FSMContext) -> None:
    """
    Обрабатывает выбор оценки (1-5) или пропуск.
    """
    await callback.answer()
    
    data = await state.get_data()
    feedback_text = data.get("feedback_text", "")
    user = callback.from_user
    
    rating = None
    if callback.data == "rating_skip":
        rating = None
        rating_text = "без оценки"
    else:
        rating = int(callback.data.split("_")[1])
        rating_text = f"{rating} ⭐️"
    
    await save_feedback(
        user_id=user.id,
        username=user.username,
        message=feedback_text,
        rating=rating
    )
    
    await state.clear()
    
    keyboard = get_cancel_keyboard()
    await callback.message.edit_reply_markup(reply_markup=None) 
    
    await callback.message.answer(
        f"{FEEDBACK_THANKS}\n\n"
        f"Твоя оценка: {rating_text}\n"
        f"Твой отзыв:\n"
        f"«{feedback_text[:200]}»",
        reply_markup=keyboard,
        parse_mode="HTML"
    )


# Отмена обратной связи

async def cancel_feedback(message: types.Message, state: FSMContext) -> None:
    """
    Отменяет процесс сбора отзыва и возвращает пользователя в главное меню.
    """
    await state.clear()
    
    keyboard = get_cancel_keyboard()
    await message.answer(
        "❌ Сбор отзыва отменён.\n\n"
        "Если захочешь оставить отзыв позже — используй команду /feedback.",
        reply_markup=keyboard,
        parse_mode="HTML"
    )


# Обработчик кнопки "Начать викторину"

@router.message(lambda message: message.text == "🌟 Начать викторину")
async def start_quiz_from_feedback(message: types.Message, state: FSMContext) -> None:
    """
    Перенаправляет на начало викторины из состояния после отзыва.
    """
    from api.V1.quiz import cmd_quiz
    
    await state.clear()
    await cmd_quiz(message, state)


@router.message(Command("cancel"))
async def cmd_cancel(message: types.Message, state: FSMContext) -> None:
    """
    Команда /cancel — отменяет текущую операцию (feedback или quiz).
    """
    current_state = await state.get_state()
    
    if current_state is None:
        await message.answer("🤔 Нет активной операции для отмены.")
        return
    
    await state.clear()
    keyboard = get_cancel_keyboard()
    
    await message.answer(
        "✅ Текущая операция отменена.\n\n"
        "Чтобы начать викторину, нажми кнопку ниже или введи /quiz",
        reply_markup=keyboard,
        parse_mode="HTML"
    )