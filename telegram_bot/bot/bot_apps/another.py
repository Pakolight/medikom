from loguru import logger
import redis

from Medikom.settings import DEBUG
from telebot.types import ReplyKeyboardMarkup as KB
from telebot.types import KeyboardButton as RB

import telegram_bot.bot.text_of_messages as text_of_messages
import telegram_bot.bot.buttons as buttons

import environ


env = environ.Env()

if DEBUG:
    redis_url = "redis://localhost:6379"
else:
    redis_url = env("REDIS_URL", default="redis://localhost:6379")

r = redis.from_url(redis_url, ssl_cert_reqs=None)


@logger.catch
def setup(bot):
    async def get_keyboard(skip_button):
            keyboard = KB(resize_keyboard=True, row_width=1)
            btn_1 = RB(text=buttons.about_us)  # 'Про нас'
            btn_2 = RB(text=buttons.contact_us)  # 'Зв'язатися з нами'
            btn_3 = RB(text=buttons.social_networks)  # 'Ми в соц мережах'
            btn_4 = RB(text=buttons.main_menu)  # "Головне меню"
            list_of_keys = [btn_1, btn_2, btn_3, btn_4]
            for key in list_of_keys:
                if key.text != skip_button:
                    keyboard.row(key, )
                else:
                    pass
            return keyboard

    @bot.message_handler(func=lambda msg: msg.text in {'Інше', 'Повернутись'}, )
    async def another(self):
        r.set(f'state{self.from_user.id}', 'another')

        async def send_massage():
            keyboard = await get_keyboard(self.text)
            await bot.send_message(self.chat.id, text_of_messages.pg_2_chous_option, parse_mode="Markdown",
                                   reply_markup=keyboard, )
        await send_massage()

    @bot.message_handler(func=lambda msg: msg.text in {'Ми в соц мережах', })
    async def social_networks(self):
        keyboard = await get_keyboard(self.text)
        await bot.send_message(self.chat.id, text_of_messages.fpg_20_soc, parse_mode="HTML", reply_markup=keyboard, )

    @bot.message_handler(func=lambda msg: msg.text in {'Зв\'язатися з нами', })
    @logger.catch
    async def contact_us(self):
        keyboard = await get_keyboard(self.text)
        await bot.send_message(self.chat.id, f"{text_of_messages.pg_19_contact_1}"
                                             f"\n\n{text_of_messages.pg_19_contact_7}"
                                             f"\n\n{text_of_messages.pg_19_contact_4}"
                                             f"\n\n{text_of_messages.pg_19_contact_2}"
                                             f"\n\n{text_of_messages.pg_19_contact_6}",
                               parse_mode="HTML",
                               reply_markup=keyboard, )

    @bot.message_handler(func=lambda msg: msg.text in {'Про нас', })
    async def about_us(self):
        keyboard = await get_keyboard(self.text)
        await bot.delete_state(self.from_user.id, self.chat.id)
        await bot.send_message(self.chat.id, text_of_messages.pg_18_about_us, parse_mode="Markdown",
                               reply_markup=keyboard, )



