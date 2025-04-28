from loguru import logger
import redis

from asgiref.sync import sync_to_async

from telebot.types import ReplyKeyboardMarkup as KB
from telebot.types import KeyboardButton as RB
from telebot.types import InlineKeyboardMarkup
from telebot.types import InlineKeyboardButton

from telegram_bot.models import UsersBot
import telegram_bot.bot.text_of_messages as text_of_messages
import telegram_bot.bot.buttons as buttons
from telegram_bot.bot.redis_manager import RedisStoreg
from Medikom.settings import DEBUG, admins
from telebot.types import ReplyKeyboardRemove
from telegram_bot.bot.services.get_gift import get_random_gif
from telegram_bot.bot.services.utils import clean_chat
import environ
from telegram_bot.bot.services.easypay.create_order import create_order



env = environ.Env()

if DEBUG:
    redis_url = "redis://localhost:6379"
else:
    redis_url = env("REDIS_URL", default="redis://localhost:6379")

r = redis.from_url(redis_url, )

def setup(bot):

    # @bot.message_handler(content_types=['animation'])
    # async def handle_gif(self):
    #     gif_file_id = self.animation.file_id
    #     print(f"Received GIF file_id: {gif_file_id}")
    #     await bot.send_message(str(gif_file_id))
    #

    # @bot.message_handler(commands=["gif", ], )
    # async def gif(self):
    #     try:
    #         await bot.send_animation(chat_id=self.chat.id, animation=get_random_gif())
    #     except:
    #         logger.error("Failed to send GIF")
    @bot.message_handler(commands=['admin'])
    async def admin(self):
        if self.from_user.id in admins:
            inline_keyboard = InlineKeyboardMarkup(row_width=1)
            inline_button1 = InlineKeyboardButton(buttons.admin_link_2, url="https://medikom-app-600e0dc29eee.herokuapp.com/admin/")
            inline_button2 = InlineKeyboardButton(buttons.admin_link_1, url="https://medikom-web-2b5bff6d5279.herokuapp.com/")
            inline_keyboard.add(inline_button1, inline_button2)
            await bot.delete_state(self.from_user.id, self.chat.id)
            await bot.send_message(self.chat.id, text_of_messages.admin, parse_mode="Markdown",
                                   reply_markup=inline_keyboard, )

    @bot.message_handler(commands=['clearbtn'])
    async def clear_button_handler(message):
        try:
            await bot.send_message(message.chat.id, "Клавиатура удалена", reply_markup=ReplyKeyboardRemove())

        except Exception as e:
            logger.error(f"Error removing keyboard: {e}")

    @bot.message_handler(commands=["chatid", ], )
    async def send_chat_id(self):
        if DEBUG:
            await bot.reply_to(self, f"ID этого чата: {self.chat.id}")
        else:
            await bot.send_message(self.chat.id, "Should be changed to DEBAG MODE")
    @bot.message_handler(func=lambda msg: msg.text in {buttons.cancel, })
    @bot.message_handler(commands=["rest", ], )
    async def start(self):
        await clean_chat(self.from_user.id, self.chat.id, bot)
        r.delete(f'user{self.from_user.id}')
        r.set(f'state{self.from_user.id}', 'start')
        @logger.catch
        async def send_massage(user_id):
            key = KB(resize_keyboard=True, row_width=1)
            status = await RedisStoreg().get_user_detail(user_id, "status")
            if status not in {"take", "open"}:
                btn_1 = RB(text=buttons.call_an_ambulance)  # 'Викликати невідкладну допомогу'
                btn_2 = RB(text=buttons.make_an_appointment)  # 'Записатися на прийом до лікаря'
                btn_3 = RB(text=buttons.surgery)  # 'Оперативне втручання'
                btn_4 = RB(text=buttons.dashboard)
                key.row(btn_1, )
                key.row(btn_2, )
                key.row(btn_3, )
                key.row(btn_4, )

            btn_5 = RB(text=buttons.another)  # 'Інше' telegram_bot/bot/bot_apps/another.py



            key.row(btn_5, )

            await bot.delete_state(self.from_user.id, self.chat.id)
            await bot.send_message(self.chat.id, text_of_messages.pg_2_chous_option, parse_mode="Markdown",
                                   reply_markup=key, )

        if await sync_to_async(UsersBot.objects.filter(from_user_id=self.from_user.id).exists)():
            user = await sync_to_async(UsersBot.objects.get)(from_user_id=self.from_user.id)
            if user.ban:
                await bot.send_message(self.chat.id,
                                       text_of_messages.pg_1_2_ban)  # "Вибачте ваш акаунт було заблоковано Адміністрацією"
            else:
                await send_massage(self.from_user.id)
        else:
            user = await sync_to_async(UsersBot.objects.create)(
                from_user_id=self.from_user.id,
                username=self.from_user.username or '',
                first_name=self.from_user.first_name or '',
                last_name=self.from_user.last_name or '',
                full_name=self.from_user.full_name or '',
            )
            await send_massage(self.from_user.id)
    @bot.message_handler(commands=["pay"])
    async def pay(self):

        schedule_id = 1212
        service_price = 10.5

        payment_description = "Тестовий платіж"
        created_order = await sync_to_async(create_order)(str(schedule_id), service_price, payment_description, )
        logger.debug(created_order)

    @bot.message_handler(func=lambda msg: msg.text in {"Головне меню", buttons.cancel})
    @bot.message_handler(commands=["start", ], )
    @logger.catch
    async def start(self):
        # r.delete(f'user{self.from_user.id}')
        r.set(f'state{self.from_user.id}', 'start')

        @logger.catch
        async def send_massage(user_id):
            key = KB(resize_keyboard=True, row_width=1)
            status = await RedisStoreg().get_user_detail(user_id, "status")
            if status not in {"take", "open"}:
                btn_1 = RB(text=buttons.call_an_ambulance)  # 'Викликати невідкладну допомогу'
                btn_2 = RB(text=buttons.make_an_appointment)  # 'Записатися на прийом до лікаря'
                btn_3 = RB(text=buttons.surgery)  # 'Оперативне втручання'
                btn_4 = RB(text=buttons.dashboard)  # 'Інше' telegram_bot/bot/bot_apps/another.py
                key.row(btn_1, )
                key.row(btn_2, )
                key.row(btn_3, )
                key.row(btn_4, )

            btn_5 = RB(text=buttons.another)  # 'Інше' telegram_bot/bot/bot_apps/another.py



            key.row(btn_5, )

            await bot.delete_state(self.from_user.id, self.chat.id)
            await bot.send_message(self.chat.id, text_of_messages.pg_2_chous_option, parse_mode="Markdown",
                                   reply_markup=key, )


        if await sync_to_async(UsersBot.objects.filter(from_user_id=self.from_user.id).exists)():
            user = await sync_to_async(UsersBot.objects.get)(from_user_id=self.from_user.id)
            if user.ban:
                await bot.send_message(self.chat.id,
                                       text_of_messages.pg_1_2_ban)  # "Вибачте ваш акаунт було заблоковано Адміністрацією"
            else:
                await send_massage(self.from_user.id)
        else:
            user = await sync_to_async(UsersBot.objects.create)(
                from_user_id=self.from_user.id,
                username=self.from_user.username or '',
                first_name=self.from_user.first_name or '',
                last_name=self.from_user.last_name or '',
                full_name=self.from_user.full_name or '',
            )
            await send_massage(self.from_user.id)
