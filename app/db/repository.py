"""Операции с БД (CRUD-хелперы) поверх async-сессии."""
from __future__ import annotations

from sqlalchemy import select

from app.db.database import async_session_factory
from app.db.models import AssistantThread, QueryLog, User


async def get_or_create_user(
    telegram_id: int,
    username: str | None,
    first_name: str | None,
) -> User:
    """Вернуть пользователя, создав запись при первом обращении."""
    async with async_session_factory() as session:
        user = await session.get(User, telegram_id)
        if user is None:
            user = User(
                telegram_id=telegram_id,
                username=username,
                first_name=first_name,
            )
            session.add(user)
            await session.commit()
        return user


async def get_thread_id(telegram_id: int) -> str | None:
    """ID thread в Yandex Assistant для пользователя (или None)."""
    async with async_session_factory() as session:
        thread = await session.get(AssistantThread, telegram_id)
        return thread.thread_id if thread else None


async def set_thread_id(telegram_id: int, thread_id: str) -> None:
    """Сохранить связь пользователь -> thread."""
    async with async_session_factory() as session:
        session.add(AssistantThread(telegram_id=telegram_id, thread_id=thread_id))
        await session.commit()


async def log_query(
    telegram_id: int,
    question: str,
    answer: str,
    source: str = "text",
) -> None:
    """Записать вопрос/ответ в журнал."""
    async with async_session_factory() as session:
        session.add(
            QueryLog(
                telegram_id=telegram_id,
                question=question,
                answer=answer,
                source=source,
            )
        )
        await session.commit()
