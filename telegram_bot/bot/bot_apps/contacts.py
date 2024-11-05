from loguru import logger
import redis
from asgiref.sync import sync_to_async

from telebot.types import ReplyKeyboardMarkup as KB
from telebot.types import KeyboardButton as RB
from telebot.asyncio_handler_backends import State, StatesGroup

import telegram_bot.bot.text_of_messages as text_of_messages
import telegram_bot.bot.buttons as buttons
import telegram_bot.bot.services.data_gather as data_gather
from telegram_bot.bot.keyboards_manager import CreateButton
from telegram_bot.bot.redis_manager import RedisStoreg
from Medikom.settings import GROUP_AID_CALL
from Medikom.settings import DEBUG
from telegram_bot.models import UsersBot
from telegram_bot.models import AidCalls

import environ


env = environ.Env()

if DEBUG:
    redis_url = "redis://localhost:6379"
else:
    redis_url = env("REDIS_URL", default="redis://localhost:6379")

r = redis.from_url(redis_url, ssl_cert_reqs=None)



class MyStates(StatesGroup):
    appointment_coments = State()
    intervention_specialist = State()

@logger.catch
def setup(bot):
    @bot.message_handler(content_types=['contact'])
    @bot.message_handler(func=lambda msg: msg.text in {buttons.previous_menu, })
    @logger.catch
    async def send_contact(self):
        menue = r.get(f'state{self.from_user.id}').decode("UTF-8")
        user_id =self.from_user.id
        user = await sync_to_async(UsersBot.objects.get)(from_user_id=user_id)
        user_details = await RedisStoreg().get_details_call(user_id)

        if menue == "aid":
            if self.text != buttons.previous_menu:
                r.hset(f'user{self.from_user.id}', 'status_coll', "open")
                r.hset(f'user{self.from_user.id}', 'status', "open")
                r.hset(f'user{self.from_user.id}', 'username', self.from_user.username or "")
                r.hset(f'user{self.from_user.id}', 'phone_telega', self.contact.phone_number)
                r.hset(f'user{self.from_user.id}', 'types_of_reference', 'aid')

                gather = data_gather.Gather()
                user_id = self.from_user.id

                status = await gather.status(await RedisStoreg().get_user_detail(user_id, "status_coll"),
                                             await RedisStoreg().get_user_detail(user_id, "operator"))
                card_user = await gather.gather_data_for_group(await RedisStoreg().get_details_call(user_id, ), status)
                # comands = await gather.comands(await RedisStoreg().get_user_detail(user_id, "status_coll"), self.from_user.id)
                comands = await CreateButton().comand_keyboard(user_id)
                index = await bot.send_message(GROUP_AID_CALL, f"{card_user}", reply_markup=comands, parse_mode="HTML")

                aid_calls = await sync_to_async(AidCalls.objects.create)(
                    description=user_details.get('discription', ''),
                    phone=user_details.get('phone', ''),
                    phone_telega=user_details.get('phone_telega', ''),
                    cod=user_details.get('cod', ''),
                    room=user_details.get('room', ''),
                    entrance=user_details.get('entrance', ''),
                    house=user_details.get('house', ''),
                    street=user_details.get('street', ''),
                    city=user_details.get('city', ''),
                    short_list=user_details.get('short_list', ''),
                    location=user_details.get('location', ''),
                    index_message=index.id,
                    user=user
                )


                r.hset(f'user{self.from_user.id}', 'index_message', index.id)
                r.hset(f"user{self.from_user.id}", 'chat_uuid', aid_calls.id)

            keyboard = KB(resize_keyboard=True, row_width=1)
            btn_1 = RB(text=buttons.provide_my_geolocation, request_location=True) #'Надати мою геолокацію'
            btn_2 = RB(text=buttons.enter_address, ) #'Ввести адресу самостійно'
            btn_3 = RB(text=buttons.cancel, ) #'Відмінити

            keyboard.row(btn_1, )
            keyboard.row(btn_2, )
            keyboard.row(btn_3, )

            await bot.send_message(self.chat.id, text_of_messages.pg_3_aid_call, parse_mode="Markdown",
                                   reply_markup=keyboard, )
        elif menue == "appointment":
            if self.text != buttons.previous_menu:
                r.hset(f"user{self.from_user.id}", 'previous step', 'appointment')

                r.hset(f'user{self.from_user.id}', 'status_coll', "open")
                r.hset(f'user{self.from_user.id}', 'type_appointment', "Візит в клініку")
                r.hset(f'user{self.from_user.id}', 'username', self.from_user.username or "")
                r.hset(f'user{self.from_user.id}', 'first_name', self.from_user.first_name or "")
                r.hset(f'user{self.from_user.id}', 'last_name', self.from_user.last_name or "")
                r.hset(f'user{self.from_user.id}', 'phone_telega', self.contact.phone_number)


            keyboard = KB(resize_keyboard=True, row_width=1)
            btn_1 = RB(text=buttons.cancel, ) #'Відмінити
            keyboard.row(btn_1, )

            await bot.delete_state(self.from_user.id, self.chat.id)
            await bot.set_state(self.chat.id, MyStates.appointment_coments)
            await bot.send_message(self.chat.id, text_of_messages.pg_5_1_cause, parse_mode="Markdown",
                                   reply_markup=keyboard, )
        elif menue == "intervention":
            if self.text != buttons.previous_menu:
                r.hset(f"user{self.from_user.id}", 'previous step', 'intervention')



                r.hset(f'user{self.from_user.id}', 'status_intervention', "open")
                r.hset(f'user{self.from_user.id}', 'username', self.from_user.username or "")
                r.hset(f'user{self.from_user.id}', 'first_name', self.from_user.first_name or self.from_user.username)
                r.hset(f'user{self.from_user.id}', 'last_name', self.from_user.last_name or "")
                r.hset(f'user{self.from_user.id}', 'phone_telega', self.contact.phone_number)

            keyboard = KB(resize_keyboard=True, row_width=1)
            btn_1 = RB(text=buttons.gynecological_surgery, )  # 'Оперативна гінекологія'
            btn_2 = RB(text=buttons.urology_surgery, )  # 'Оперативна урологія'
            btn_3 = RB(text=buttons.ent_surgery, )  # 'ЛОР - операції'
            btn_4 = RB(text=buttons.general_surgery, )  # 'Загальна хірургія'
            btn_5 = RB(text=buttons.operative_plastic_surgery, )  # 'Пластична хірургія'
            btn_6 = RB(text=buttons.operative_traumatology, )  # 'Оперативна травматологія'
            btn_7 = RB(text=buttons.didnt_find_the_right_direction, )  # 'Не знайшли потрібний напрямок?'
            btn_8 = RB(text=buttons.cancel, )  # 'Відмінити

            keyboard.row(btn_1, )
            keyboard.row(btn_2, )
            keyboard.row(btn_3, )
            keyboard.row(btn_4, )
            keyboard.row(btn_5, )
            keyboard.row(btn_6, )
            keyboard.row(btn_7, )
            keyboard.row(btn_8, )

            await bot.delete_state(self.from_user.id, self.chat.id)
            await bot.set_state(self.chat.id, MyStates.intervention_specialist)
            await bot.send_message(self.chat.id, text_of_messages.pg_2_chous_option, parse_mode="Markdown",
                                   reply_markup=keyboard, )


