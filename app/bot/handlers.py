"""Хэндлеры aiogram: команды, текстовые и голосовые вопросы."""
from __future__ import annotations

import logging
from io import BytesIO

from aiogram import Bot, F, Router
from aiogram.enums import ChatAction
from aiogram.filters import CommandStart, Command
from aiogram.types import Message

from app.bot import texts
from app.db import repository
from app.services import speechkit
from app.services.yandex_assistant import YandexAssistantService

logger = logging.getLogger(__name__)
router = Router()


async def _ensure_thread(telegram_id: int, assistant: YandexAssistantService) -> str:
    """Вернуть thread_id пользователя, создав его при первом обращении."""
    thread_id = await repository.get_thread_id(telegram_id)
    if thread_id is None:
        thread_id = await assistant.create_thread()
        await repository.set_thread_id(telegram_id, thread_id)
    return thread_id


async def _answer_question(
    message: Message,
    question: str,
    source: str,
    assistant: YandexAssistantService,
) -> None:
    """Общая логика: спросить ассистента и отправить ответ."""
    user = message.from_user
    await repository.get_or_create_user(user.id, user.username, user.first_name)

    thinking = await message.answer(texts.THINKING)
    await message.bot.send_chat_action(message.chat.id, ChatAction.TYPING)

    try:
        thread_id = await _ensure_thread(user.id, assistant)
        answer, sources = await assistant.ask(thread_id, question)
    except Exception:  # noqa: BLE001
        logger.exception("Ошибка при обращении к ассистенту")
        await thinking.edit_text(texts.ERROR)
        return

    text = answer or texts.ERROR
    if sources:
        text += texts.SOURCES_HEADER + "\n".join(f"• {s}" for s in sources)

    await thinking.edit_text(text, disable_web_page_preview=True)
    await repository.log_query(user.id, question, answer, source)


@router.message(CommandStart())
async def cmd_start(message: Message) -> None:
    await message.answer(texts.START)


@router.message(Command("help"))
async def cmd_help(message: Message) -> None:
    await message.answer(texts.HELP)


@router.message(F.voice)
async def handle_voice(
    message: Message, bot: Bot, assistant: YandexAssistantService
) -> None:
    # Скачиваем голосовое (OggOpus) в память.
    file = await bot.get_file(message.voice.file_id)
    buffer = BytesIO()
    await bot.download_file(file.file_path, buffer)

    try:
        question = await speechkit.transcribe(buffer.getvalue())
    except speechkit.SpeechKitError:
        logger.exception("Ошибка распознавания речи")
        await message.answer(texts.ERROR)
        return

    if not question:
        await message.answer(texts.EMPTY_VOICE)
        return

    await message.answer(texts.VOICE_RECOGNIZED.format(text=question))
    await _answer_question(message, question, source="voice", assistant=assistant)


@router.message(F.text)
async def handle_text(
    message: Message, assistant: YandexAssistantService
) -> None:
    await _answer_question(
        message, message.text, source="text", assistant=assistant
    )
