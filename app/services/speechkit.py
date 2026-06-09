"""Распознавание речи через Yandex SpeechKit (STT, короткое аудио v1).

Голосовые сообщения Telegram приходят в формате OggOpus, который SpeechKit
принимает напрямую — конвертация не требуется.

Ограничения синхронного режима v1: длительность <= 30 секунд, размер <= 1 МБ.
Для более длинных сообщений нужен асинхронный режим распознавания.
"""
from __future__ import annotations

import logging

import httpx

from app.config import settings

logger = logging.getLogger(__name__)

STT_URL = "https://stt.api.cloud.yandex.net/speech/v1/stt:recognize"


class SpeechKitError(Exception):
    """Ошибка распознавания речи."""


async def transcribe(ogg_bytes: bytes, lang: str = "ru-RU") -> str:
    """Распознать OggOpus-аудио и вернуть текст."""
    params = {
        "topic": "general",
        "lang": lang,
        "folderId": settings.yc_folder_id,
        "format": "oggopus",
    }
    headers = {"Authorization": f"Api-Key {settings.yc_api_key}"}

    async with httpx.AsyncClient(timeout=30.0) as client:
        response = await client.post(
            STT_URL, params=params, headers=headers, content=ogg_bytes
        )

    if response.status_code != 200:
        logger.error("SpeechKit STT %s: %s", response.status_code, response.text)
        raise SpeechKitError(
            f"SpeechKit вернул {response.status_code}: {response.text}"
        )

    return response.json().get("result", "").strip()
