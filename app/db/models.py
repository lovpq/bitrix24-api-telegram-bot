"""ORM-модели SQLAlchemy 2.x.

Три таблицы:
- users        — пользователи Telegram;
- threads      — связь пользователь -> thread в Yandex Assistant;
- query_logs   — журнал вопросов и ответов (текст/голос).
"""
from __future__ import annotations

from datetime import datetime

from sqlalchemy import BigInteger, DateTime, ForeignKey, String, Text, func
from sqlalchemy.orm import DeclarativeBase, Mapped, mapped_column, relationship


class Base(DeclarativeBase):
    """Базовый класс декларативных моделей."""


class User(Base):
    __tablename__ = "users"

    telegram_id: Mapped[int] = mapped_column(BigInteger, primary_key=True)
    username: Mapped[str | None] = mapped_column(String(255), nullable=True)
    first_name: Mapped[str | None] = mapped_column(String(255), nullable=True)
    created_at: Mapped[datetime] = mapped_column(
        DateTime(timezone=True), server_default=func.now()
    )

    thread: Mapped["AssistantThread"] = relationship(
        back_populates="user", uselist=False, cascade="all, delete-orphan"
    )


class AssistantThread(Base):
    """Маппинг пользователя Telegram на thread в Yandex Assistant.

    Один пользователь -> один thread (вся переписка одним контекстом).
    """

    __tablename__ = "threads"

    telegram_id: Mapped[int] = mapped_column(
        BigInteger, ForeignKey("users.telegram_id"), primary_key=True
    )
    thread_id: Mapped[str] = mapped_column(String(255), nullable=False)
    created_at: Mapped[datetime] = mapped_column(
        DateTime(timezone=True), server_default=func.now()
    )

    user: Mapped["User"] = relationship(back_populates="thread")


class QueryLog(Base):
    """Журнал диалога: вопрос пользователя и ответ ассистента."""

    __tablename__ = "query_logs"

    id: Mapped[int] = mapped_column(primary_key=True, autoincrement=True)
    telegram_id: Mapped[int] = mapped_column(BigInteger, index=True)
    question: Mapped[str] = mapped_column(Text)
    answer: Mapped[str] = mapped_column(Text)
    # Источник вопроса: "text" или "voice".
    source: Mapped[str] = mapped_column(String(16), default="text")
    created_at: Mapped[datetime] = mapped_column(
        DateTime(timezone=True), server_default=func.now()
    )
