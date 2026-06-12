"""
Стартовый хендлер — обрабатывает команду /start и приветствие пользователя.
"""

from aiogram import Router, types
from aiogram.filters import Command
from aiogram.fsm.context import FSMContext
from aiogram.types import ReplyKeyboardMarkup, KeyboardButton

from config import START_MESSAGE, START_BUTTON_TEXT
from db import save_user

router = Router()


# Клавиатуры

def get_start_keyboard() -> ReplyKeyboardMarkup:
    """
    Создаёт клавиатуру с кнопкой "Начать викторину".
    """
    return ReplyKeyboardMarkup(
        keyboard=[
            [KeyboardButton(text=START_BUTTON_TEXT)]
        ],
        resize_keyboard=True, 
        one_time_keyboard=False 
    )


# Обработчики команд

@router.message(Command("start"))
async def cmd_start(message: types.Message, state: FSMContext) -> None:
    """
    Обработчик команды /start.
    Приветствует пользователя, сохраняет его в базу данных,
    показывает кнопку для начала викторины.
    """
    await state.clear()
    
    user = message.from_user
    
    await save_user(
        user_id=user.id,
        username=user.username,
        first_name=user.first_name,
        last_name=user.last_name
    )
    
    keyboard = get_start_keyboard()
    
    await message.answer(
        START_MESSAGE,
        reply_markup=keyboard,
        parse_mode="HTML"
    )


@router.message(Command("help"))
async def cmd_help(message: types.Message, state: FSMContext) -> None:
    """
    Обработчик команды /help.
    Показывает краткую инструкцию по использованию бота.
    """
    help_text = """
<b>📖 Как пользоваться ботом</b>

1️⃣ Нажми кнопку «🌟 Начать викторину»
2️⃣ Ответь на 7 вопросов — выбирай вариант, который тебе ближе
3️⃣ В конце получи результат — своё тотемное животное

<b>🔧 Доступные команды:</b>
/start — перезапустить бота и начать заново
/quiz — начать викторину (если не начали)
/feedback — оставить отзыв о боте
/contact — связаться с сотрудником зоопарка
/help — показать эту справку

<b>💚 Программа опеки</b>
После прохождения викторины ты узнаешь, какое животное можешь взять под опеку.
Средства идут на корм, уход и ветеринарное обслуживание.
"""
    
    await state.clear()
    
    keyboard = get_start_keyboard()
    
    await message.answer(
        help_text,
        reply_markup=keyboard,
        parse_mode="HTML"
    )


@router.message(lambda message: message.text == START_BUTTON_TEXT)
async def start_quiz_button(message: types.Message, state: FSMContext) -> None:
    """
    Обработчик нажатия на кнопку «Начать викторину».
    Перенаправляет пользователя на команду /quiz.
    """
    from api.V1.quiz import cmd_quiz
    
    await cmd_quiz(message, state)


# Обработчик неизвестных команд

@router.message()
async def handle_unknown(message: types.Message) -> None:
    """
    Обрабатывает любые другие сообщения, которые не подходят под другие хендлеры.
    """
    from config import UNKNOWN_COMMAND, START_BUTTON_TEXT
    
    if message.text and message.text.startswith("/"):
        await message.answer(
            UNKNOWN_COMMAND.format(button_text=START_BUTTON_TEXT),
            parse_mode="HTML"
        )
    else:
        keyboard = get_start_keyboard()
        await message.answer(
            f"❓ Я тебя не понял.\n\nНажми кнопку «{START_BUTTON_TEXT}», чтобы начать викторину.",
            reply_markup=keyboard
        )