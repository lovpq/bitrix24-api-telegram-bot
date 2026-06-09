"""Точка входа приложения: запуск Telegram-бота.

    python main.py
"""
from __future__ import annotations

import asyncio

from app.bot.main import run_bot

if __name__ == "__main__":
    try:
        asyncio.run(run_bot())
    except (KeyboardInterrupt, SystemExit):
        print("Бот остановлен.")
