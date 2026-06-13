# config.py
"""
Модуль конфигурации бота.
Загружает переменные окружения из .env файла и инициализирует компоненты бота.
"""

import logging
import os
from pathlib import Path

from dotenv import load_dotenv
from aiogram import Bot, Dispatcher
from aiogram.types import BotCommand
from aiogram.client.default import DefaultBotProperties

# Определяем корневую директорию проекта
BASE_DIR = Path(__file__).resolve().parent

# Загружаем переменные окружения из файла .env
load_dotenv(BASE_DIR / ".env")

# Настройки бота

BOT_TOKEN = os.getenv("BOT_TOKEN")

# Проверка наличия токена 
if not BOT_TOKEN:
    raise ValueError(
        "BOT_TOKEN не найден в переменных окружения.\n"
        "Создайте файл .env в корне проекта и добавьте строку:\n"
        "BOT_TOKEN=ваш_токен_от_BotFather"
    )

# Настройки базы данных

DATABASE_PATH = BASE_DIR / "data" / "zoo_bot.db"
DATABASE_URL = f"sqlite+aiosqlite:///{DATABASE_PATH}"

# Настройки логирования

LOG_LEVEL = os.getenv("LOG_LEVEL", "INFO")
LOG_FILE = BASE_DIR / "logs" / "bot.log"

# Создаём директории для логов и БД, если их нет
LOG_FILE.parent.mkdir(parents=True, exist_ok=True)
DATABASE_PATH.parent.mkdir(parents=True, exist_ok=True)

# Настройка форматирования логов
LOG_FORMAT = "%(asctime)s - %(name)s - %(levelname)s - %(message)s"
LOG_DATE_FORMAT = "%Y-%m-%d %H:%M:%S"

# Имя бота
BOT_USERNAME = os.getenv("BOT_USERNAME", "zoo_adoption_bot")

def setup_logging() -> None:
    """
    Настраивает логирование для бота.
    Логи выводятся в консоль и записываются в файл.
    """
    logging.basicConfig(
        level=getattr(logging, LOG_LEVEL.upper(), logging.INFO),
        format=LOG_FORMAT,
        datefmt=LOG_DATE_FORMAT,
        handlers=[
            logging.StreamHandler(), 
            logging.FileHandler(LOG_FILE, encoding="utf-8")
        ]
    )
    
    # Подавляем излишние логи от сторонних библиотек
    logging.getLogger("aiogram").setLevel(logging.WARNING)
    logging.getLogger("httpx").setLevel(logging.WARNING)
    
    logging.info("Логирование настроено. Уровень: %s", LOG_LEVEL)

# Инициализация бота и диспетчера

# bot = Bot(token=BOT_TOKEN, parse_mode="HTML")
bot = Bot(token=BOT_TOKEN, default=DefaultBotProperties(parse_mode="HTML"))
dp = Dispatcher()

# Настройки викторины


QUIZ_QUESTIONS_COUNT = 7 # Количество вопросов в викторине

# Словарь для хранения соответствия индексов и названий животных
ANIMALS = {
    0: "АКСОЛОТЛЬ",
    1: "БЕЛОГРУДЫЙ ЁЖ",
    2: "ГВИНЕЙСКИЙ ТУРАКО",
    3: "ДАГЕСТАНСКИЙ ТУР",
    4: "ЗМЕИНОШЕЙНАЯ ЧЕРЕПАХА",
    5: "ГИМАЛАЙСКИЙ МОНАЛ"
}

# Названия животных для отображения
ANIMALS_DESCRIPTIONS = {
    "АКСОЛОТЛЬ": "🦎 Ты — вечный ребёнок. Не торопишься взрослеть, восстанавливаешься после любых трудностей и любишь прохладу и покой.",
    "БЕЛОГРУДЫЙ ЁЖ": "🦔 Ты — ночной защитник. Предпочитаешь одиночество, но при опасности становишься колючим. Ценишь уют и стабильность.",
    "ГВИНЕЙСКИЙ ТУРАКО": "🐦 Ты — яркая птица. Любишь быть в центре внимания, защищаешь свою территорию и верен близким.",
    "ДАГЕСТАНСКИЙ ТУР": "🏔 Ты — горный властелин. Держишься выше всех, предпочитаешь простоту и выносливость. Надёжный и сильный.",
    "ЗМЕИНОШЕЙНАЯ ЧЕРЕПАХА": "🐢 Ты — мудрый наблюдатель. В опасности втягиваешь голову в панцирь, но при этом гибок и умеешь адаптироваться.",
    "ГИМАЛАЙСКИЙ МОНАЛ": "🦚 Ты — горный павлин. Выбираешь высоту и красоту, верен партнёру и ценишь утончённость."
}

# Картинки для каждого животного
ANIMALS_IMAGES = {
    "АКСОЛОТЛЬ": "static/images/axolotl.jpg",
    "БЕЛОГРУДЫЙ ЁЖ": "static/images/hedgehog.jpg",
    "ГВИНЕЙСКИЙ ТУРАКО": "static/images/turaco.jpg",
    "ДАГЕСТАНСКИЙ ТУР": "static/images/tur.jpg",
    "ЗМЕИНОШЕЙНАЯ ЧЕРЕПАХА": "static/images/turtle.jpg",
    "ГИМАЛАЙСКИЙ МОНАЛ": "static/images/monal.jpg"
}

# Тексты сообщений

START_MESSAGE = """
🐘 <b>Добро пожаловать в зоопарк!</b>

Привет! Я бот-викторина, который поможет тебе узнать своё тотемное животное.

Ответь на 7 вопросов — и я покажу, кто из обитателей нашего зоопарка похож на тебя характером!

🎮 <b>Готов?</b>
Нажми кнопку ниже, чтобы начать.
"""

START_BUTTON_TEXT = "🌟 Начать викторину"

QUIZ_INTRO = """
🧠 <b>Вопрос {current} из {total}</b>

{question_text}

Выбери вариант ответа, который тебе ближе:
"""

FEEDBACK_MESSAGE = """
📝 <b>Обратная связь</b>

Расскажи, что тебе понравилось или что можно улучшить.

Просто напиши своё сообщение — я передам его кураторам зоопарка.
"""

FEEDBACK_THANKS = """
🙏 <b>Спасибо за отзыв!</b>

Твоё мнение поможет сделать бота лучше.
"""

CONTACT_MESSAGE = """
📞 <b>Связаться с сотрудником</b>

Хочешь узнать больше о программе опеки?

Напиши свой вопрос — я перешлю его нашему специалисту. 
В ответе укажи своё имя и удобный способ связи.

Пример:
<i>«Иван Иванов, +7 999 123-45-67. Хочу взять под опеку манула»</i>
"""

CONTACT_THANKS = """
✅ <b>Сообщение отправлено!</b>

Наш сотрудник свяжется с тобой в ближайшее время (обычно в течение 1-2 рабочих дней).
"""

SHARE_TEXT = """
🌟 Моё тотемное животное — {animal}!

Узнай своё в боте: @{bot_username}
"""

UNKNOWN_COMMAND = """
❓ <i>Я тебя не понял.</i>

Используй команду /start или нажми кнопку «{button_text}»
"""

# Вспомогательные функции

def get_bot_username() -> str:
    """
    Возвращает username бота.
    По умолчанию возвращает placeholder, пока бот не запущен.
    """
    # return os.getenv("BOT_USERNAME", "zoo_adoption_bot")
    return BOT_USERNAME