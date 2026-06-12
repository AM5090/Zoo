"""
Модели данных с использованием SQLAlchemy 2.0 (асинхронный ORM).
Требует установки: poetry add sqlalchemy aiosqlite
"""

from datetime import datetime
from typing import Optional, List
from sqlalchemy import String, Integer, Text, BigInteger, Index, ForeignKey
from sqlalchemy.orm import Mapped, mapped_column, relationship, DeclarativeBase
from sqlalchemy.ext.asyncio import AsyncAttrs, async_sessionmaker, create_async_engine, AsyncSession
from config import DATABASE_PATH


DATABASE_URL = f"sqlite+aiosqlite:///{DATABASE_PATH}"

engine = create_async_engine(
    DATABASE_URL,
    echo=False, 
)

AsyncSessionLocal = async_sessionmaker(
    engine,
    class_=AsyncSession,
    expire_on_commit=False
)


# Базовый класс моделей

class Base(AsyncAttrs, DeclarativeBase):
    """Базовый класс для всех моделей SQLAlchemy."""
    pass


# Модель пользователя (User)

class User(Base):
    __tablename__ = "users"

    user_id: Mapped[int] = mapped_column(BigInteger, primary_key=True, autoincrement=False)
    username: Mapped[Optional[str]] = mapped_column(String(100), nullable=True)
    first_name: Mapped[Optional[str]] = mapped_column(String(100), nullable=True)
    last_name: Mapped[Optional[str]] = mapped_column(String(100), nullable=True)
    start_date: Mapped[datetime] = mapped_column(default=datetime.now)
    last_active: Mapped[datetime] = mapped_column(default=datetime.now, onupdate=datetime.now)

    quiz_results: Mapped[List["QuizResult"]] = relationship(back_populates="user", cascade="all, delete-orphan")
    feedbacks: Mapped[List["Feedback"]] = relationship(back_populates="user", cascade="all, delete-orphan")
    contact_requests: Mapped[List["ContactRequest"]] = relationship(back_populates="user", cascade="all, delete-orphan")

    def __repr__(self) -> str:
        return f"<User(user_id={self.user_id}, username={self.username})>"


# Модель результата викторины (QuizResult)

class QuizResult(Base):
    __tablename__ = "quiz_results"

    id: Mapped[int] = mapped_column(primary_key=True, autoincrement=True)
    user_id: Mapped[int] = mapped_column(BigInteger, ForeignKey("users.user_id", ondelete="CASCADE"))
    result_animal: Mapped[str] = mapped_column(String(100), nullable=False)
    score: Mapped[int] = mapped_column(Integer, default=0)
    answers: Mapped[str] = mapped_column(Text, nullable=False)
    quiz_date: Mapped[datetime] = mapped_column(default=datetime.now)

    user: Mapped["User"] = relationship(back_populates="quiz_results")

    def __repr__(self) -> str:
        return f"<QuizResult(id={self.id}, user_id={self.user_id}, animal={self.result_animal}, score={self.score})>"


# Модель отзыва (Feedback)

class Feedback(Base):
    __tablename__ = "feedback"

    id: Mapped[int] = mapped_column(primary_key=True, autoincrement=True)
    user_id: Mapped[int] = mapped_column(BigInteger, ForeignKey("users.user_id", ondelete="CASCADE"))
    username: Mapped[Optional[str]] = mapped_column(String(100), nullable=True)
    message: Mapped[str] = mapped_column(Text, nullable=False)
    rating: Mapped[Optional[int]] = mapped_column(Integer, nullable=True)
    created_at: Mapped[datetime] = mapped_column(default=datetime.now)

    user: Mapped["User"] = relationship(back_populates="feedbacks")

    def __repr__(self) -> str:
        return f"<Feedback(id={self.id}, user_id={self.user_id}, rating={self.rating})>"


# Модель заявки на связь (ContactRequest)

class ContactRequest(Base):
    __tablename__ = "contact_requests"

    id: Mapped[int] = mapped_column(primary_key=True, autoincrement=True)
    user_id: Mapped[int] = mapped_column(BigInteger, ForeignKey("users.user_id", ondelete="CASCADE"))
    username: Mapped[Optional[str]] = mapped_column(String(100), nullable=True)
    user_message: Mapped[str] = mapped_column(Text, nullable=False)
    contact_info: Mapped[Optional[str]] = mapped_column(Text, nullable=True)
    quiz_result: Mapped[Optional[str]] = mapped_column(String(100), nullable=True)
    status: Mapped[str] = mapped_column(String(20), default="pending") 
    created_at: Mapped[datetime] = mapped_column(default=datetime.now)

    user: Mapped["User"] = relationship(back_populates="contact_requests")

    def __repr__(self) -> str:
        return f"<ContactRequest(id={self.id}, user_id={self.user_id}, status={self.status})>"


# Индексы

Index("idx_quiz_user_id", QuizResult.user_id)
Index("idx_quiz_date", QuizResult.quiz_date)
Index("idx_feedback_user_id", Feedback.user_id)
Index("idx_contact_status", ContactRequest.status)


# Функции для работы с БД

async def init_db() -> None:
    """
    Инициализирует базу данных: создаёт все таблицы.
    Вызывается при запуске бота.
    """
    async with engine.begin() as conn:
        await conn.run_sync(Base.metadata.create_all)


async def get_session() -> AsyncSession:
    """
    Возвращает асинхронную сессию для работы с БД.
    Использовать с async with.
    """
    async with AsyncSessionLocal() as session:
        return session


async def save_user(
    user_id: int,
    username: str = None,
    first_name: str = None,
    last_name: str = None
) -> User:
    """Сохраняет или обновляет пользователя."""
    async with AsyncSessionLocal() as session:
        user = await session.get(User, user_id)
        if user:
            user.username = username
            user.first_name = first_name
            user.last_name = last_name
            user.last_active = datetime.now()
        else:
            user = User(
                user_id=user_id,
                username=username,
                first_name=first_name,
                last_name=last_name,
            )
            session.add(user)
        await session.commit()
        return user


async def save_quiz_result(
    user_id: int,
    result_animal: str,
    score: int,
    answers: List[int]
) -> QuizResult:
    """Сохраняет результат викторины."""
    import json
    async with AsyncSessionLocal() as session:
        quiz_result = QuizResult(
            user_id=user_id,
            result_animal=result_animal,
            score=score,
            answers=json.dumps(answers)
        )
        session.add(quiz_result)
        await session.commit()
        return quiz_result
    
async def save_feedback(user_id: int, username: str = None, message: str = "", rating: int = None) -> None:
    """
    Сохраняет отзыв пользователя в базу данных.
    """
    async with AsyncSessionLocal() as session:
        feedback = Feedback(
            user_id=user_id,
            username=username,
            message=message,
            rating=rating
        )
        session.add(feedback)
        await session.commit()


async def get_last_user_result(user_id: int) -> dict | None:
    """
    Возвращает последний результат викторины пользователя.
    """
    from sqlalchemy import select
    from .models import QuizResult
    
    async with AsyncSessionLocal() as session:
        query = select(QuizResult).where(QuizResult.user_id == user_id).order_by(QuizResult.quiz_date.desc()).limit(1)
        result = await session.execute(query)
        row = result.scalar_one_or_none()
        if row:
            return {"result_animal": row.result_animal, "score": row.score, "quiz_date": row.quiz_date}
        return None


async def save_contact_request(
    user_id: int,
    username: str = None,
    user_message: str = "",
    contact_info: str = None,
    quiz_result: str = None
) -> None:
    """
    Сохраняет заявку на связь с сотрудником.
    """
    async with AsyncSessionLocal() as session:
        request = ContactRequest(
            user_id=user_id,
            username=username,
            user_message=user_message,
            contact_info=contact_info,
            quiz_result=quiz_result,
            status="pending"
        )
        session.add(request)
        await session.commit()


# Краткая документация

"""
Установка зависимостей:
    poetry add sqlalchemy aiosqlite

Использование в main.py:
    from db.models_sqlalchemy import init_db
    
    async def main():
        setup_logging()
        await init_db()  # Создание таблиц
        # ... остальной код

Пример CRUD операций:
    from db.models_sqlalchemy import AsyncSessionLocal, User
    
    # Сохранить пользователя
    async with AsyncSessionLocal() as session:
        user = User(user_id=123456, username="john")
        session.add(user)
        await session.commit()
    
    # Получить пользователя
    async with AsyncSessionLocal() as session:
        user = await session.get(User, 123456)
    
    # Получить все результаты викторины пользователя
    async with AsyncSessionLocal() as session:
        user = await session.get(User, 123456)
        results = user.quiz_results  # автоматическая загрузка через relationship
"""