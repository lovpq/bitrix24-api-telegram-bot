"""Подключение к PostgreSQL через async SQLAlchemy."""
from __future__ import annotations

from sqlalchemy.ext.asyncio import (
    AsyncSession,
    async_sessionmaker,
    create_async_engine,
)

from app.config import settings
from app.db.models import Base

engine = create_async_engine(settings.database_url, echo=False, pool_pre_ping=True)

async_session_factory = async_sessionmaker(
    engine, class_=AsyncSession, expire_on_commit=False
)


async def init_models() -> None:
    """Создать таблицы, если их ещё нет (простой старт без Alembic)."""
    async with engine.begin() as conn:
        await conn.run_sync(Base.metadata.create_all)
