"""
Хендлер связи с сотрудником — собирает заявки на связь от пользователей
и пересылает их администратору или сохраняет в базу данных.
"""

import os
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

from config import CONTACT_MESSAGE, CONTACT_THANKS
from db import save_contact_request, save_user, get_last_user_result

router = Router()

ADMIN_CHAT_ID = os.getenv("ADMIN_CHAT_ID", None)
if ADMIN_CHAT_ID:
    ADMIN_CHAT_ID = int(ADMIN_CHAT_ID)


# Машина состояний (FSM) для заявки на связь

class ContactStates(StatesGroup):
    """
    Состояния для сбора заявки:
    - waiting_for_message: ожидание текста обращения
    """
    waiting_for_message = State()


# Клавиатуры

def get_contact_keyboard() -> ReplyKeyboardMarkup:
    """
    Создаёт клавиатуру с кнопкой отмены для процесса обращения.
    """
    return ReplyKeyboardMarkup(
        keyboard=[
            [KeyboardButton(text="❌ Отменить")]
        ],
        resize_keyboard=True,
        one_time_keyboard=False
    )


def get_main_menu_keyboard() -> ReplyKeyboardMarkup:
    """
    Клавиатура для возврата в главное меню.
    """
    return ReplyKeyboardMarkup(
        keyboard=[
            [KeyboardButton(text="🌟 Начать викторину")]
        ],
        resize_keyboard=True
    )


def get_contact_confirmation_keyboard() -> InlineKeyboardMarkup:
    """
    Инлайн-клавиатура для подтверждения отправки (опционально).
    """
    return InlineKeyboardMarkup(inline_keyboard=[
        [
            InlineKeyboardButton(text="✅ Да, отправить", callback_data="contact_confirm"),
            InlineKeyboardButton(text="❌ Нет, отменить", callback_data="contact_cancel")
        ]
    ])


# Команда /contact — начало сбора заявки

@router.message(Command("contact"))
async def cmd_contact(message: types.Message, state: FSMContext) -> None:
    """
    Обработчик команды /contact.
    Запускает процесс сбора заявки на связь с сотрудником.
    """
    user = message.from_user
    await save_user(
        user_id=user.id,
        username=user.username,
        first_name=user.first_name,
        last_name=user.last_name
    )
    
    await state.clear()
    
    last_result = await get_last_user_result(user.id)
    if last_result:
        await state.update_data(quiz_result=last_result.get("result_animal", "Не пройдена"))
    else:
        await state.update_data(quiz_result="Не пройдена")
    
    await state.set_state(ContactStates.waiting_for_message)
    
    keyboard = get_contact_keyboard()
    await message.answer(
        CONTACT_MESSAGE,
        reply_markup=keyboard,
        parse_mode="HTML"
    )


# Обработка текста обращения

@router.message(ContactStates.waiting_for_message)
async def process_contact_message(message: types.Message, state: FSMContext) -> None:
    """
    Получает текст обращения от пользователя.
    """
    if message.text == "❌ Отменить":
        await cancel_contact(message, state)
        return
    
    contact_text = message.text.strip()
    
    if not contact_text or len(contact_text) < 5:
        await message.answer(
            "📝 Пожалуйста, напиши свой вопрос или обращение подробнее (минимум 5 символов).\n\n"
            "Если хочешь отменить — нажми «❌ Отменить».",
            reply_markup=get_contact_keyboard()
        )
        return
    
    data = await state.get_data()
    quiz_result = data.get("quiz_result", "Не пройдена")
    
    user = message.from_user
    
    contact_info = extract_contact_info(contact_text)
    
    await save_contact_request(
        user_id=user.id,
        username=user.username,
        user_message=contact_text,
        contact_info=contact_info,
        quiz_result=quiz_result
    )
    
    if ADMIN_CHAT_ID:
        await forward_to_admin(message, user, contact_text, quiz_result, contact_info)
    
    await state.clear()
    
    keyboard = get_main_menu_keyboard()
    await message.answer(
        CONTACT_THANKS,
        reply_markup=keyboard,
        parse_mode="HTML"
    )


# Вспомогательные функции

def extract_contact_info(text: str) -> str:
    """
    Извлекает контактную информацию (телефон, email) из текста.
    Возвращает найденные контакты или None.
    """
    import re
    
    contacts = []
    
    phone_pattern = r'(\+7|8)[\s\-]?\(?[0-9]{3}\)?[\s\-]?[0-9]{3}[\s\-]?[0-9]{2}[\s\-]?[0-9]{2}'
    phones = re.findall(phone_pattern, text)
    if phones:
        contacts.append(f"Телефон: {phones[0]}")
    
    email_pattern = r'[a-zA-Z0-9._%+-]+@[a-zA-Z0-9.-]+\.[a-zA-Z]{2,}'
    emails = re.findall(email_pattern, text)
    if emails:
        contacts.append(f"Email: {emails[0]}")
    
    return ", ".join(contacts) if contacts else None


async def forward_to_admin(
    message: types.Message,
    user: types.User,
    contact_text: str,
    quiz_result: str,
    contact_info: str = None
) -> None:
    """
    Пересылает заявку администратору в Telegram.
    """
    if not ADMIN_CHAT_ID:
        return
    
    admin_message = f"""
🔔 <b>Новая заявка на связь!</b>

👤 <b>Пользователь:</b>
ID: <code>{user.id}</code>
Username: @{user.username if user.username else 'Нет'}
Имя: {user.first_name or ''} {user.last_name or ''}

📋 <b>Результат викторины:</b>
{quiz_result}

📞 <b>Контактная информация:</b>
{contact_info if contact_info else 'Не указана'}

💬 <b>Сообщение:</b>
{contact_text}

📅 <b>Дата:</b> {message.date}
"""
    
    admin_keyboard = InlineKeyboardMarkup(inline_keyboard=[
        [
            InlineKeyboardButton(text="📝 Ответить", callback_data=f"reply_{user.id}"),
            InlineKeyboardButton(text="✅ Отметить выполненным", callback_data=f"mark_done_{user.id}")
        ]
    ])
    
    try:
        await message.bot.send_message(
            chat_id=ADMIN_CHAT_ID,
            text=admin_message,
            parse_mode="HTML",
            reply_markup=admin_keyboard
        )
    except Exception as e:
        print(f"Не удалось отправить заявку админу: {e}")


# Отмена заявки

async def cancel_contact(message: types.Message, state: FSMContext) -> None:
    """
    Отменяет процесс сбора заявки и возвращает пользователя в главное меню.
    """
    await state.clear()
    
    keyboard = get_main_menu_keyboard()
    await message.answer(
        "❌ Обращение отменено.\n\n"
        "Если захочешь связаться с сотрудником позже — используй команду /contact.",
        reply_markup=keyboard,
        parse_mode="HTML"
    )


# Обработчик кнопки "Начать викторину"

@router.message(lambda message: message.text == "🌟 Начать викторину")
async def start_quiz_from_contact(message: types.Message, state: FSMContext) -> None:
    """
    Перенаправляет на начало викторины.
    """
    from api.V1.quiz import cmd_quiz
    
    await state.clear()
    await cmd_quiz(message, state)


# Обработчики callback-запросов для администратора

@router.callback_query(lambda c: c.data and c.data.startswith("reply_"))
async def admin_reply(callback: types.CallbackQuery) -> None:
    """
    Отправляет администратору инструкцию, как ответить пользователю.
    """
    user_id = int(callback.data.split("_")[1])
    await callback.answer()
    
    await callback.message.answer(
        f"📝 Чтобы ответить пользователю с ID {user_id}:\n\n"
        f"1. Откройте диалог с пользователем (если бот не писал ему — отправьте любое сообщение первым)\n"
        f"2. Напишите ответ\n\n"
        f"<i>При ответе бот может переслать это сообщение пользователю автоматически</i>",
        parse_mode="HTML"
    )


@router.callback_query(lambda c: c.data and c.data.startswith("mark_done_"))
async def admin_mark_done(callback: types.CallbackQuery) -> None:
    """
    Отмечает заявку как обработанную.
    """
    user_id = int(callback.data.split("_")[2])
    await callback.answer("Заявка отмечена как обработанная")
    
    
    await callback.message.edit_reply_markup(reply_markup=None)
    await callback.message.answer(f"✅ Заявка от пользователя {user_id} обработана.")


# Команда /cancel для отмены

@router.message(Command("cancel"))
async def cmd_cancel(message: types.Message, state: FSMContext) -> None:
    """
    Команда /cancel — отменяет текущую операцию.
    """
    current_state = await state.get_state()
    
    if current_state is None:
        await message.answer("🤔 Нет активной операции для отмены.")
        return
    
    await state.clear()
    keyboard = get_main_menu_keyboard()
    
    await message.answer(
        "✅ Текущая операция отменена.\n\n"
        "Чтобы начать викторину, нажми кнопку ниже или введи /quiz",
        reply_markup=keyboard,
        parse_mode="HTML"
    )