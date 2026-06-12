"""
Главный входной файл бота.
Запускает бота, подключает все роутеры и настраивает логирование.
"""

import asyncio
import logging

from config import setup_logging, BOT_TOKEN, bot, dp
from db.models import init_db

# хендлеры пока без реализации
# from handlers.v1 import start, quiz, feedback, contact


# Функция регистрации всех роутеров

def register_all_routers() -> None:
    """
    Регистрирует все роутеры (хендлеры) в диспетчере.
    Каждый модуль из папки handlers/v1/ подключается отдельно.
    """
    # Раскомментировать после создания хендлеров
    # dp.include_router(start.router)
    # dp.include_router(quiz.router)
    # dp.include_router(feedback.router)
    # dp.include_router(contact.router)
    
    logging.info("Все роутеры зарегистрированы")


# Настройка команд бота

async def set_bot_commands() -> None:
    """
    Устанавливает меню команд для бота (отображается при вводе /).
    Пользователь видит список доступных команд.
    """
    from aiogram.types import BotCommand

    commands = [
        BotCommand(command="start", description="🚀 Запустить бота и начать викторину"),
        BotCommand(command="quiz", description="🎮 Начать викторину заново"),
        BotCommand(command="feedback", description="📝 Оставить отзыв о боте"),
        BotCommand(command="contact", description="📞 Связаться с сотрудником зоопарка"),
        BotCommand(command="help", description="❓ Помощь и инструкция"),
    ]
    
    await bot.set_my_commands(commands)
    logging.info("Команды бота установлены")


# Функция запуска бота

async def main() -> None:
    """
    Главная асинхронная функция:
    1. Настраивает логирование
    2. Регистрирует роутеры
    3. Устанавливает команды бота
    4. Запускает опрос серверов Telegram
    """
    # Настройка логирования
    setup_logging()
    logging.info("Бот запускается...")

    # init_database()
    await init_db()
    logging.info("База данных инициализирована")
    
    # Проверка наличия токена
    if not BOT_TOKEN:
        logging.error("BOT_TOKEN не найден! Проверьте файл .env")
        return
    
    # Регистрация роутеров
    register_all_routers()
    
    # Установка команд
    try:
        await set_bot_commands()
    except Exception as e:
        logging.warning(f"Не удалось установить команды бота: {e}")
    
    # Запуск бота
    logging.info("Бот запущен и ожидает сообщения...")
    
    try:
        # Удаляем старые обновления
        await bot.delete_webhook(drop_pending_updates=True)
        await dp.start_polling(bot)
    except Exception as e:
        logging.error(f"Критическая ошибка при работе бота: {e}")
    finally:
        # Закрываем сессию бота при завершении
        await bot.session.close()
        logging.info("Бот остановлен")


# Точка входа

if __name__ == "__main__":
    try:
        asyncio.run(main())
    except KeyboardInterrupt:
        logging.info("Бот остановлен пользователем (Ctrl+C)")
    except Exception as e:
        logging.error(f"Необработанная ошибка: {e}")