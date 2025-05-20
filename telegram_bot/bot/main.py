# import os, sys
# # путь к корню вашего проекта
# BASE_DIR = os.path.dirname(os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
# sys.path.insert(0, BASE_DIR)
#
# os.environ.setdefault('DJANGO_SETTINGS_MODULE', 'Medikom.settings')
# import django
# django.setup()

import django

import os
import sys
sys.path.append(os.path.abspath(os.path.join(os.path.dirname(__file__), '..', '..')))


from django.utils import timezone
import asyncio

import importlib
from loguru import logger
import aiohttp
from asgiref.sync import sync_to_async

from telebot.async_telebot import AsyncTeleBot
from telebot import asyncio_filters
from telebot.asyncio_storage import StateMemoryStorage
from notifiers.logging import NotificationHandler
from Medikom.settings import DEBUG




os.environ.setdefault('DJANGO_SETTINGS_MODULE', 'Medikom.settings')
django.setup()

from Medikom.settings import TG_BOT_API_TOKEN, BOT_INSTALLED_APPS, GROUP_LOG
from telegram_bot.models import ScheduledMessage

MAX_ATTEMPTS = 3
async def send_scheduled_messages(bot):
    while True:
        now = timezone.now()
        messages = await sync_to_async(list)(ScheduledMessage.objects.filter(send_time__lte=now))
        for message in messages:
            try:
                await bot.send_message(message.chat_id, message.message_text)
                # Удаляем запись после успешной отправки
                await sync_to_async(message.delete)()
            except Exception as e:
                logger.error(f"Failed to send message {message.id}: {e}")
                # Увеличиваем количество попыток
                message.attempts += 1
                if message.attempts >= MAX_ATTEMPTS:
                    # Удаляем запись после превышения максимального количества попыток
                    await sync_to_async(message.delete)()
                    logger.error(f"Message {message.id} deleted after exceeding max attempts")
                else:
                    await sync_to_async(message.save)()
        await asyncio.sleep(60)  # Проверяем каждые 60 секунд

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

        # if not DEBUG:
        #     handler = NotificationHandler("telegram", defaults=params)
        #     logger.add(handler, level="ERROR")

        # Инициализируем приложения
        for app in BOT_INSTALLED_APPS:
            module = importlib.import_module(app)
            if hasattr(module, 'setup'):
                module.setup(bot)

        # Добавляем кастомные фильтры
        bot.add_custom_filter(asyncio_filters.StateFilter(bot))
        bot.add_custom_filter(asyncio_filters.IsDigitFilter())

        # Запуск фоновой задачи для отправки отложенных сообщений
        asyncio.create_task(send_scheduled_messages(bot))
        # Запуск бота с использованием сессии для отправки сообщений
        await bot.infinity_polling()


if __name__ == '__main__':
    try:
        asyncio.run(main())
    except Exception as e:
        logger.error(f"Error: {e}")
