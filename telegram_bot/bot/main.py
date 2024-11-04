import django
import asyncio
import os
import importlib
from loguru import logger
import aiohttp

from telebot.async_telebot import AsyncTeleBot
from telebot import asyncio_filters
from telebot.asyncio_storage import StateMemoryStorage
from notifiers.logging import NotificationHandler
from Medikom.settings import DEBUG

os.environ.setdefault('DJANGO_SETTINGS_MODULE', 'Medikom.settings')
django.setup()

from Medikom.settings import TG_BOT_API_TOKEN, BOT_INSTALLED_APPS, GROUP_LOG


async def main():
    # Создаем сессию aiohttp с отключенной проверкой SSL
    async with aiohttp.ClientSession(connector=aiohttp.TCPConnector(ssl=False)) as session:
        # Создаем бота с асинхронной сессией
        bot = AsyncTeleBot(TG_BOT_API_TOKEN, state_storage=StateMemoryStorage())

        # Настраиваем параметры для логирования ошибок
        params = {
            "token": TG_BOT_API_TOKEN,
            "chat_id": GROUP_LOG
        }

        if not DEBUG:
            handler = NotificationHandler("telegram", defaults=params)
            logger.add(handler, level="ERROR")

        # Инициализируем приложения
        for app in BOT_INSTALLED_APPS:
            module = importlib.import_module(app)
            if hasattr(module, 'setup'):
                module.setup(bot)

        # Добавляем кастомные фильтры
        bot.add_custom_filter(asyncio_filters.StateFilter(bot))
        bot.add_custom_filter(asyncio_filters.IsDigitFilter())

        # Запуск бота с использованием сессии для отправки сообщений
        await bot.infinity_polling()


if __name__ == '__main__':
    try:
        asyncio.run(main())
    except Exception as e:
        logger.error(f"Error: {e}")
