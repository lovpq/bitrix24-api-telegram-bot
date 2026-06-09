"""Обёртка над Yandex Cloud ML SDK (AI Studio Assistants + RAG).

SDK синхронный, поэтому блокирующие вызовы выполняются в отдельном потоке
через asyncio.to_thread, чтобы не блокировать event loop aiogram.

Поток работы:
- ассистент и поисковый индекс создаются заранее скриптом scripts/build_index.py;
- здесь мы лишь подключаемся к готовому ассистенту по ID;
- на каждого пользователя заводится отдельный thread (хранится в БД), что
  сохраняет контекст диалога.
"""
from __future__ import annotations

import asyncio
import logging

from yandex_cloud_ml_sdk import YCloudML

from app.config import settings

logger = logging.getLogger(__name__)


class YandexAssistantService:
    def __init__(self) -> None:
        if not settings.yc_assistant_id:
            raise RuntimeError(
                "YC_ASSISTANT_ID не задан. Сначала запустите "
                "`python -m scripts.build_index` и впишите ID в .env."
            )
        self._sdk = YCloudML(
            folder_id=settings.yc_folder_id,
            auth=settings.yc_api_key,
        )
        self._assistant = self._sdk.assistants.get(settings.yc_assistant_id)
        logger.info("Подключились к ассистенту %s", settings.yc_assistant_id)

    # --- работа с thread ---

    def _create_thread_sync(self) -> str:
        thread = self._sdk.threads.create(
            ttl_days=30,
            expiration_policy="since_last_active",
        )
        return thread.id

    async def create_thread(self) -> str:
        """Создать новый thread и вернуть его ID."""
        return await asyncio.to_thread(self._create_thread_sync)

    # --- запрос к ассистенту ---

    def _ask_sync(self, thread_id: str, question: str) -> tuple[str, list[str]]:
        thread = self._sdk.threads.get(thread_id)
        thread.write(question)
        run = self._assistant.run(thread)
        result = run.wait()
        return result.text, self._extract_sources(result)

    async def ask(self, thread_id: str, question: str) -> tuple[str, list[str]]:
        """Задать вопрос ассистенту. Возвращает (ответ, список источников)."""
        return await asyncio.to_thread(self._ask_sync, thread_id, question)

    @staticmethod
    def _extract_sources(result) -> list[str]:
        """Достать имена файлов-источников из цитат (защищённо).

        Структура цитат может меняться между версиями SDK, поэтому всё
        обёрнуто в try/except — при сбое просто вернём пустой список.
        """
        sources: list[str] = []
        try:
            for citation in getattr(result, "citations", []) or []:
                for source in getattr(citation, "sources", []) or []:
                    if getattr(source, "type", None) != "filechunk":
                        continue
                    file = getattr(source, "file", None)
                    name = getattr(file, "name", None) if file else None
                    if name and name not in sources:
                        sources.append(name)
        except Exception:  # noqa: BLE001 — источники не критичны для ответа
            logger.debug("Не удалось извлечь источники из цитат", exc_info=True)
        return sources
