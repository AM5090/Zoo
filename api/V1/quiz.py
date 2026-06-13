"""
Хендлер викторины — управляет процессом прохождения вопросов,
сохраняет ответы и подсчитывает результат.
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

from config import QUIZ_INTRO
from services.quiz_service import (
    get_questions_count,
    get_question,
    calculate_result,
    get_answers_summary
)
from services.result_service import send_result_with_image, get_share_text
from db import save_quiz_result, save_user

router = Router()


# Состояния для викторины

class QuizStates(StatesGroup):
    """
    Состояния викторины:
    - waiting_for_answer: ожидание ответа на текущий вопрос
    """
    waiting_for_answer = State()


# Вспомогательные функции

def get_question_keyboard(question_id: int) -> ReplyKeyboardMarkup:
    """
    Создаёт клавиатуру с вариантами ответов для текущего вопроса.
    Использует ReplyKeyboardMarkup с кнопками-ответами.
    """
    question = get_question(question_id)
    options = question["options"]
    
    keyboard_buttons = []
    for i, option in enumerate(options):
        keyboard_buttons.append([KeyboardButton(text=option)])
    
    return ReplyKeyboardMarkup(
        keyboard=keyboard_buttons,
        resize_keyboard=True,
        one_time_keyboard=False
    )


def get_result_keyboard() -> InlineKeyboardMarkup:
    """
    Создаёт инлайн-клавиатуру для результата викторины.
    """
    return InlineKeyboardMarkup(inline_keyboard=[
        [
            InlineKeyboardButton(text="📤 Поделиться", callback_data="share_result"),
            InlineKeyboardButton(text="💚 Узнать об опеке", callback_data="about_guardianship")
        ],
        [
            InlineKeyboardButton(text="🔄 Пройти ещё раз", callback_data="restart_quiz"),
            InlineKeyboardButton(text="📞 Связаться с сотрудником", callback_data="contact_staff")
        ]
    ])


# Команда /quiz — начало викторины

@router.message(Command("quiz"))
async def cmd_quiz(message: types.Message, state: FSMContext) -> None:
    """
    Начинает викторину: очищает предыдущие данные,
    устанавливает состояние и задаёт первый вопрос.
    """
    # Получаем информацию о пользователе
    user = message.from_user
    await save_user(
        user_id=user.id,
        username=user.username,
        first_name=user.first_name,
        last_name=user.last_name
    )
    
    await state.clear()
    
    total_questions = get_questions_count()
    await state.update_data(
        current_question=1,
        answers=[], 
        total_questions=total_questions
    )
    
    await state.set_state(QuizStates.waiting_for_answer)
    
    question = get_question(1)
    
    question_text = QUIZ_INTRO.format(
        current=1,
        total=total_questions,
        question_text=question["text"]
    )
    
    keyboard = get_question_keyboard(1)
    await message.answer(
        question_text,
        reply_markup=keyboard,
        parse_mode="HTML"
    )


# Обработка ответов пользователя

@router.message(QuizStates.waiting_for_answer)
async def process_answer(message: types.Message, state: FSMContext) -> None:
    """
    Обрабатывает ответ пользователя на текущий вопрос.
    Проверяет, что ответ является одним из предложенных вариантов,
    сохраняет ответ и переходит к следующему вопросу или завершает викторину.
    """

    data = await state.get_data()
    current_question = data.get("current_question", 1)
    answers = data.get("answers", [])
    total_questions = data.get("total_questions", get_questions_count())
    
    question = get_question(current_question)
    options = question["options"]
    
    user_answer = message.text.strip()
    
    answer_index = None
    for i, option in enumerate(options):
        if option == user_answer:
            answer_index = i
            break
    
    if answer_index is None:
        await message.answer(
            "❗️ Пожалуйста, выбери ответ, нажав на одну из кнопок ниже.",
            reply_markup=get_question_keyboard(current_question)
        )
        return
    
    answers.append(answer_index)
    await state.update_data(answers=answers)
    
    if current_question >= total_questions:
        await finish_quiz(message, state, answers)
    else:
        next_question = current_question + 1
        await state.update_data(current_question=next_question)
        
        next_question_data = get_question(next_question)
        
        question_text = QUIZ_INTRO.format(
            current=next_question,
            total=total_questions,
            question_text=next_question_data["text"]
        )
        
        keyboard = get_question_keyboard(next_question)
        await message.answer(
            question_text,
            reply_markup=keyboard,
            parse_mode="HTML"
        )


# Завершение викторины — подсчёт и сохранение результата

async def finish_quiz(message: types.Message, state: FSMContext, answers: list) -> None:
    """
    Завершает викторину: подсчитывает результат, сохраняет в БД и отправляет пользователю.
    """
    result_animal, score, scores_list = calculate_result(answers)
    
    answers_json = get_answers_summary(answers)
    user_id = message.from_user.id
    
    await save_quiz_result(
        user_id=user_id,
        result_animal=result_animal,
        score=score,
        answers=answers_json
    )
    
    await state.clear()
    
    from services.result_service import send_result_with_image
    await send_result_with_image(
        bot=message.bot,
        chat_id=message.chat.id,
        animal_name=result_animal,
        score=score
    )
    
    await message.answer(
        "✨ Спасибо за прохождение викторины! Ты можешь поделиться результатом с друзьями. ✨",
        reply_markup=ReplyKeyboardRemove()
    )


# Обработчик кнопки "Пройти ещё раз"

@router.callback_query(lambda c: c.data == "restart_quiz")
async def restart_quiz(callback: types.CallbackQuery, state: FSMContext) -> None:
    """
    Обрабатывает нажатие кнопки "Пройти ещё раз" в результатах.
    """
    await callback.answer() 
    
    await state.clear()
    
    from api.V1.start import get_start_keyboard
    
    keyboard = get_start_keyboard()
    await callback.message.edit_text(
        "🎮 Готов пройти викторину ещё раз?\n\nНажми кнопку ниже, чтобы начать.",
        reply_markup=keyboard,
        parse_mode="HTML"
    )


# Обработчик кнопки "Поделиться"

@router.callback_query(lambda c: c.data == "share_result")
async def share_result(callback: types.CallbackQuery, state: FSMContext) -> None:
    """
    Обработчик кнопки «Поделиться».
    Предлагает пользователю варианты публикации результата в соцсетях.
    """
    await callback.answer()
    
    from db import get_last_user_result
    user_id = callback.from_user.id
    last_result = await get_last_user_result(user_id)
    
    if not last_result:
        await callback.message.answer(
            "❓ Сначала пройди викторину, чтобы поделиться результатом!\n\n"
            "Используй команду /quiz или нажми кнопку «Начать викторину»."
        )
        return
    
    animal = last_result.get("result_animal", "животное")
    
    share_text = get_share_text(animal)
    
    share_keyboard = InlineKeyboardMarkup(inline_keyboard=[
        [
            InlineKeyboardButton(text="📋 Скопировать текст", callback_data="copy_share_text"),
            InlineKeyboardButton(text="📱 Поделиться", url="tg://msg?text=" + share_text[:200])
        ],
        [
            InlineKeyboardButton(text="🐦 Twitter", url=f"https://twitter.com/intent/tweet?text={share_text[:120]}"),
            InlineKeyboardButton(text="📘 VK", url=f"https://vk.com/share.php?text={share_text[:120]}")
        ],
        [
            InlineKeyboardButton(text="💬 WhatsApp", url=f"https://wa.me/?text={share_text[:150]}"),
            InlineKeyboardButton(text="📩 Telegram", callback_data="share_to_telegram")
        ],
        [
            InlineKeyboardButton(text="🔙 Назад к результату", callback_data="back_to_result")
        ]
    ])
    
    await callback.message.edit_text(
        "📤 *Поделись результатом с друзьями!*\n\n"
        f"Твоё тотемное животное — *{animal}*.\n\n"
        "Выбери, как хочешь поделиться:\n\n"
        f"<code>{share_text}</code>",
        parse_mode="Markdown",
        reply_markup=share_keyboard
    )

@router.callback_query(lambda c: c.data == "copy_share_text")
async def copy_share_text(callback: types.CallbackQuery) -> None:
    """
    Отправляет текст для копирования.
    """
    await callback.answer()
    
    from db import get_last_user_result
    user_id = callback.from_user.id
    last_result = await get_last_user_result(user_id)
    
    if not last_result:
        await callback.message.answer("Сначала пройди викторину!")
        return
    
    animal = last_result.get("result_animal", "животное")
    share_text = get_share_text(animal)
    
    await callback.message.answer(
        "📋 *Скопируй этот текст:*\n\n"
        f"`{share_text}`\n\n"
        "👆 Нажми на текст, чтобы выделить, затем скопируй и вставь куда захочешь!",
        parse_mode="Markdown"
    )


@router.callback_query(lambda c: c.data == "share_to_telegram")
async def share_to_telegram(callback: types.CallbackQuery) -> None:
    """
    Отправляет результат в Telegram (в другой чат или избранное).
    """
    await callback.answer()
    
    from db import get_last_user_result
    user_id = callback.from_user.id
    last_result = await get_last_user_result(user_id)
    
    if not last_result:
        await callback.message.answer("Сначала пройди викторину!")
        return
    
    animal = last_result.get("result_animal", "животное")
    share_text = get_share_text(animal)
    
    await callback.message.answer(
        "📩 *Как поделиться в Telegram:*\n\n"
        "1. Нажми на сообщение выше и выбери «Копировать»\n"
        "2. Открой любой чат (или «Избранное»)\n"
        "3. Вставь текст и отправь\n\n"
        f"Или просто перешли это сообщение друзьям!",
        parse_mode="Markdown"
    )


@router.callback_query(lambda c: c.data == "back_to_result")
async def back_to_result(callback: types.CallbackQuery, state: FSMContext) -> None:
    """
    Возвращает пользователя к результату викторины.
    """
    await callback.answer()
    
    from db import get_last_user_result
    from services.result_service import send_result_with_image
    
    user_id = callback.from_user.id
    last_result = await get_last_user_result(user_id)
    
    if last_result:
        animal = last_result.get("result_animal")
        score = last_result.get("score")
        
        await send_result_with_image(
            bot=callback.bot,
            chat_id=callback.message.chat.id,
            animal_name=animal,
            score=score
        )
    else:
        await callback.message.answer("Начни викторину заново: /quiz")


# Обработчик кнопки "Узнать об опеке"

@router.callback_query(lambda c: c.data == "about_guardianship")
async def about_guardianship(callback: types.CallbackQuery) -> None:
    """
    Отправляет информацию о программе опеки.
    """
    from services.result_service import get_guardianship_info
    
    await callback.answer()
    await callback.message.answer(
        get_guardianship_info(),
        parse_mode="HTML",
        disable_web_page_preview=False
    )


# Обработчик кнопки "Связаться с сотрудником"

@router.callback_query(lambda c: c.data == "contact_staff")
async def contact_staff(callback: types.CallbackQuery, state: FSMContext) -> None:
    """
    Перенаправляет на обработчик команды /contact.
    """
    from api.V1.contact import cmd_contact
    
    await callback.answer()
    await cmd_contact(callback.message, state)