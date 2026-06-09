"""Конфигурация приложения.

Секреты читаются из файла .env. Согласно требованиям проекта, переменные
окружения подгружаются через python-dotenv (load_dotenv), после чего
валидируются и типизируются с помощью pydantic-settings.
"""
from __future__ import annotations

from dotenv import load_dotenv
from pydantic_settings import BaseSettings, SettingsConfigDict

# Явная загрузка .env (требование практики).
load_dotenv()


class Settings(BaseSettings):
    """Типизированные настройки приложения."""

    model_config = SettingsConfigDict(env_file=".env", extra="ignore")

    # Telegram
    telegram_bot_token: str

    # Yandex Cloud
    yc_folder_id: str
    yc_api_key: str
    # Пустые по умолчанию: заполняются после запуска scripts/build_index.py.
    yc_assistant_id: str = ""
    yc_search_index_id: str = ""

    # PostgreSQL (async-драйвер asyncpg)
    database_url: str = (
        "postgresql+asyncpg://bitrix_bot:bitrix_bot@localhost:5432/bitrix_bot"
    )

    # Прочее
    log_level: str = "INFO"
    # Макс. число объединённых документов в индексе (жёсткий лимит API — 500).
    # 0 = авто (450). Меньше — быстрее/дешевле, но грубее объединение.
    max_docs: int = 0


settings = Settings()
