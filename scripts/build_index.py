"""Одноразовый скрипт: построение поискового индекса и создание ассистента.

Запуск:
    python -m scripts.build_index

Что делает:
1. Клонирует документацию Bitrix24 (b24-rest-docs) и собирает .md-файлы.
2. Загружает файлы в Yandex AI Studio.
3. Создаёт поисковый индекс (RAG) из этих файлов.
4. Создаёт ассистента yandexgpt с инструментом поиска по индексу.
5. Печатает YC_SEARCH_INDEX_ID и YC_ASSISTANT_ID — впишите их в .env.
"""
from __future__ import annotations

import logging

from yandex_cloud_ml_sdk import YCloudML

from app.config import settings
from app.knowledge_base.ingest import build_combined_documents, ensure_repo

logging.basicConfig(level=settings.log_level)
logger = logging.getLogger("build_index")

INSTRUCTION = (
    "Ты — ассистент-помощник для разработчиков по REST API Bitrix24. "
    "Отвечай на русском языке, кратко, точно и по делу, опираясь ТОЛЬКО на "
    "документацию из базы знаний. Приводи названия методов API и, где уместно, "
    "примеры вызова. Если ответа нет в документации — честно скажи об этом и не "
    "выдумывай. Указывай, к какому разделу документации относится ответ."
)


def main() -> None:
    sdk = YCloudML(folder_id=settings.yc_folder_id, auth=settings.yc_api_key)

    # 1. Документация: клонируем и объединяем в укрупнённые документы (<=500).
    ensure_repo()
    max_files = settings.max_docs if settings.max_docs > 0 else 450
    paths = build_combined_documents(max_files=max_files)
    if not paths:
        raise SystemExit("Не найдено ни одного .md-файла для индексации.")

    # 2. Загрузка файлов
    logger.info("Загружаю %s файлов в Yandex AI Studio...", len(paths))
    files = []
    for i, path in enumerate(paths, 1):
        file = sdk.files.upload(
            path,
            ttl_days=90,
            expiration_policy="static",
        )
        files.append(file)
        if i % 25 == 0:
            logger.info("  загружено %s/%s", i, len(paths))

    # 3. Поисковый индекс (RAG)
    logger.info("Создаю поисковый индекс (это может занять несколько минут)...")
    operation = sdk.search_indexes.create_deferred(files)
    search_index = operation.wait()
    logger.info("Индекс готов: %s", search_index.id)

    # 4. Ассистент с инструментом поиска по индексу
    tool = sdk.tools.search_index(search_index)
    assistant = sdk.assistants.create(
        "yandexgpt",
        name="bitrix24-api-helper",
        tools=[tool],
        instruction=INSTRUCTION,
    )
    logger.info("Ассистент создан: %s", assistant.id)

    # 5. Итог
    print("\n" + "=" * 60)
    print("Готово! Впишите эти значения в .env:")
    print(f"YC_SEARCH_INDEX_ID={search_index.id}")
    print(f"YC_ASSISTANT_ID={assistant.id}")
    print("=" * 60)


if __name__ == "__main__":
    main()
