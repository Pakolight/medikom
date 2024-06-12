import django
import asyncio
import os
import importlib
from loguru import logger

from telebot.async_telebot import AsyncTeleBot
from telebot import asyncio_filters
from telebot.asyncio_storage import StateMemoryStorage
from notifiers.logging import NotificationHandler
from Medikom.settings import DEBUG

os.environ.setdefault('DJANGO_SETTINGS_MODULE', 'Medikom.settings')
django.setup()


from Medikom.settings import TG_BOT_API_TOKEN, BOT_INSTALLED_APPS, GROUP_LOG



bot = AsyncTeleBot(TG_BOT_API_TOKEN, state_storage=StateMemoryStorage())


async def setup_apps():
    params = {
        "token": TG_BOT_API_TOKEN,
        "chat_id": GROUP_LOG }

    # Send a single notification
    # notifier = notifiers.get_notifier("gmail")
    # notifier.notify(message="The application is running!", **params)

    # Be alerted on each error message
    if DEBUG:
        pass
    else:
        handler = NotificationHandler("telegram", defaults=params)
        logger.add(handler, level="ERROR")

    for app in BOT_INSTALLED_APPS:
        module = importlib.import_module(app)
        if hasattr(module, 'setup'):
            module.setup(bot)

bot.add_custom_filter(asyncio_filters.StateFilter(bot))
bot.add_custom_filter(asyncio_filters.IsDigitFilter())

if __name__ == '__main__':
    try:
        asyncio.run(setup_apps())
        asyncio.run(bot.infinity_polling())
    except Exception as e:
        logger.error(f"Error: {e}")
    finally:
        # Здесь можно добавить код для закрытия ресурсов
        pass