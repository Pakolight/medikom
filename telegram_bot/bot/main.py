

import django
import asyncio
import os
import importlib
from loguru import logger

from telebot.async_telebot import AsyncTeleBot
from telebot import asyncio_filters
from telebot.asyncio_storage import StateMemoryStorage
from telebot.asyncio_handler_backends import State, StatesGroup
from telebot.asyncio_filters import TextMatchFilter, TextFilter
from telebot.types import ReplyKeyboardMarkup as KB
from telebot.types import KeyboardButton as RB
from telebot.types import InlineKeyboardMarkup as IK
from telebot.types import InlineKeyboardButton as IB
from telebot import util

os.environ.setdefault('DJANGO_SETTINGS_MODULE', 'Medikom.settings')
django.setup()

from Medikom.settings import TG_BOT_API_TOKEN
from Medikom.settings import BOT_INSTALLED_APPS



bot = AsyncTeleBot(TG_BOT_API_TOKEN, state_storage=StateMemoryStorage())


async def setup_apps():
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