"""Точка сборки и запуска Telegram-бота (aiogram)."""
from __future__ import annotations

import logging

from aiogram import Bot, Dispatcher
from aiogram.client.default import DefaultBotProperties
from aiogram.enums import ParseMode

from app.bot.handlers import router
from app.config import settings
from app.db.database import init_models
from app.services.yandex_assistant import YandexAssistantService

logger = logging.getLogger(__name__)


async def run_bot() -> None:
    logging.basicConfig(level=settings.log_level)

    # Создаём таблицы в БД, если их ещё нет.
    await init_models()

    # Подключаемся к заранее созданному ассистенту.
    assistant = YandexAssistantService()

    bot = Bot(
        token=settings.telegram_bot_token,
        default=DefaultBotProperties(parse_mode=ParseMode.HTML),
    )
    dp = Dispatcher()
    # Инъекция сервиса ассистента в хэндлеры (workflow data).
    dp["assistant"] = assistant
    dp.include_router(router)

    logger.info("Бот запущен. Ожидаю сообщения…")
    await bot.delete_webhook(drop_pending_updates=True)
    await dp.start_polling(bot)
