"""
Логика формирования результата: сообщения, картинки, шаринг.
"""

from typing import Tuple
from config import (
    ANIMALS_DESCRIPTIONS,
    ANIMALS_IMAGES,
    SHARE_TEXT,
    get_bot_username
)


def generate_result_message(animal_name: str, score: int = None) -> str:
    """
    Генерирует персонализированное сообщение с результатом викторины.
    
    Args:
        animal_name: Название животного (ключ в ANIMALS_DESCRIPTIONS)
        score: Набранные баллы (опционально)
        
    Returns:
        Текст сообщения для отправки пользователю
    """
    description = ANIMALS_DESCRIPTIONS.get(animal_name, "🦎 Ты — уникальное создание!")
    
    message = f"""
<b>🐾 Твоё тотемное животное — {animal_name}!</b>

{description}
"""
    
    if score is not None:
        message += f"\n✨ *Совпадение:* {score} из возможных баллов"
    
    message += """
    
💚 <i>Это животное можно взять под опеку в Московском зоопарке!</i>
"""
    
    return message


def get_animal_image_path(animal_name: str) -> str:
    """
    Возвращает путь к файлу с изображением животного.
    
    Args:
        animal_name: Название животного
        
    Returns:
        Путь к изображению (относительно корня проекта)
    """
    return ANIMALS_IMAGES.get(animal_name, "static/images/default.jpg")


async def send_result_with_image(bot, chat_id: int, animal_name: str, score: int = None) -> None:
    """
    Отправляет пользователю результат с картинкой.
    
    Args:
        bot: Экземпляр Bot
        chat_id: ID чата
        animal_name: Название животного
        score: Набранные баллы
    """
    from aiogram.types import FSInputFile, InlineKeyboardMarkup, InlineKeyboardButton
    from pathlib import Path
    
    # Генерируем текст
    text = generate_result_message(animal_name, score)
    
    # Получаем путь к картинке
    image_path = get_animal_image_path(animal_name)
    
    # Создаём кнопки
    keyboard = InlineKeyboardMarkup(inline_keyboard=[
        [
            InlineKeyboardButton(text="📤 Поделиться", callback_data="share_result"),
            InlineKeyboardButton(text="💚 Узнать об опеке", callback_data="about_guardianship")
        ],
        [
            InlineKeyboardButton(text="🔄 Пройти ещё раз", callback_data="restart_quiz"),
            InlineKeyboardButton(text="📞 Связаться с сотрудником", callback_data="contact_staff")
        ]
    ])
    
    # Проверяем, существует ли файл с картинкой
    image_full_path = Path(__file__).parent.parent / image_path
    
    if image_full_path.exists():
        # Отправляем фото с подписью
        photo = FSInputFile(str(image_full_path))
        await bot.send_photo(
            chat_id=chat_id,
            photo=photo,
            caption=text,
            reply_markup=keyboard,
            parse_mode="HTML"
        )
    else:
        # Если картинки нет, отправляем только текст
        await bot.send_message(
            chat_id=chat_id,
            text=text,
            reply_markup=keyboard,
            parse_mode="HTML"
        )


def get_share_text(animal_name: str) -> str:
    """
    Возвращает текст для публикации в социальных сетях.
    Включает ссылку на бота для привлечения новых пользователей.
    """
    bot_username = get_bot_username()
    
    # Варианты текста для разных соцсетей
    share_templates = [
        f"🦊 Моё тотемное животное в Московском зоопарке — {animal_name}! А кто твой? Узнай здесь: @{bot_username}",
        f"🐘 Я прошёл викторину и узнал, что моё тотемное животное — {animal_name}! Пройди и ты: @{bot_username}",
        f"🐾 {animal_name} — вот кто мне подходит по характеру! Узнай своё тотемное животное в боте @{bot_username}",
        f"🌟 По результатам викторины я — {animal_name}! А какой зверь живёт в твоей душе? 👉 @{bot_username}"
    ]
    
    import random
    return random.choice(share_templates)

def get_share_image_path(animal_name: str) -> str:
    """
    Возвращает путь к изображению для шаринга (может быть с водяным знаком).
    """
    return ANIMALS_IMAGES.get(animal_name, "static/images/default.jpg")


def get_bot_share_link() -> str:
    """
    Возвращает ссылку-приглашение в бота.
    """
    bot_username = get_bot_username()
    return f"https://t.me/{bot_username}"

def get_guardianship_info() -> str:
    """
    Возвращает информацию о программе опеки.
    """
    return """
<b>🐘 Программа опеки Московского зоопарка</b>

Опека — это возможность помочь животным, не забирая их домой.

Что даёт опека:
• ❤️ Забота о конкретном животном
• 🎫 Бесплатные билеты в зоопарк
• 📜 Именной сертификат
• 🏷 Табличка на вольере

Как стать опекуном:
1. Выбрать животное на сайте зоопарка
2. Оформить договор
3. Внести пожертвование

📞 <b>По вопросам опеки:</b>
Телефон: +7 (495) 123-45-67
Email: guardianship@moscowzoo.ru

<a href="https://moscowzoo.ru/about/guardianship">Подробнее на сайте</a>
"""