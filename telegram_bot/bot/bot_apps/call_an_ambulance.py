from loguru import logger
import redis

from asgiref.sync import sync_to_async

from telebot.types import ReplyKeyboardMarkup as KB
from telebot.types import KeyboardButton as RB
from telebot.asyncio_handler_backends import State, StatesGroup

from telegram_bot.models import UsersBot
from telegram_bot.models import AidCalls
import telegram_bot.bot.text_of_messages as text_of_messages
import telegram_bot.bot.buttons as buttons
from telegram_bot.bot.redis_manager import RedisStoreg

import telegram_bot.bot.services.data_gather as data_gather
from telegram_bot.bot.services.phone_validator import validate_phone_number
from Medikom.settings import GROUP_AID_CALL
from Medikom.settings import DEBUG

from telegram_bot.bot.keyboards_manager import CreateButton

import environ

env = environ.Env()

if DEBUG:
    redis_url = "redis://localhost:6379"
else:
    redis_url = env("REDIS_URL", default="redis://localhost:6379")

r = redis.from_url(redis_url, )

class MyStates(StatesGroup):
    temp_city = State()
    temp_street = State()
    temp_entrance = State()
    temp_house = State()
    temp_room = State()
    temp_cod = State()
    temp_phone = State()
    short_list = State()
    discription_aid = State()
    spare_phone = State()
    edit = State()



@logger.catch
def setup(bot):
    # @bot.message_handler(func=lambda msg: msg.text in {buttons.call_an_ambulance, }) #'Викликати невідкладну допомогу'
    # @logger.catch
    # async def call_an_ambulance(self):
    #     r.set(f'state{self.from_user.id}', 'aid')
    #
    #     user = await sync_to_async(UsersBot.objects.get)(from_user_id=self.from_user.id)
    #     if user.ban:
    #         await bot.send_message(self.chat.id, text_of_messages.pg_1_2_ban) # "Вибачте ваш акаунт було заблоковано Адміністрацією"
    #     else:
    #         keyboard = KB(resize_keyboard=True, row_width=1)
    #         btn_1 = RB(text=buttons.for_a_child)  # 'Для дитини'
    #         btn_2 = RB(text=buttons.for_an_adult)  # 'Для дорослого'
    #         btn_3 = RB(text=buttons.cancel)  # 'Відмінити'
    #
    #         keyboard.row(btn_1, )
    #         keyboard.row(btn_2, )
    #         keyboard.row(btn_3, )
    #         r.delete(f'user{self.from_user.id}')
    #         await bot.delete_state(self.from_user.id, self.chat.id)
    #         await bot.send_message(self.chat.id, text_of_messages.pg_3_0_aid_call, parse_mode="Markdown",
    #                                reply_markup=keyboard, )

    @bot.message_handler(func=lambda msg: msg.text in {buttons.call_an_ambulance, })
    @logger.catch
    async def for_a_child(self):
        r.set(f'state{self.from_user.id}', 'aid')
        keyboard = KB(resize_keyboard=True, row_width=1)
        btn_1 = RB(text=buttons.cancel)  # 'Відмінити'
        keyboard.row(btn_1, )

        await bot.set_state(self.chat.id, MyStates.discription_aid)
        message_to_delite = await bot.send_message(self.chat.id, text_of_messages.pg_3_9_3_complaying, parse_mode="Markdown",
                               reply_markup=keyboard, )
        await RedisStoreg().save_message_to_dellet(self.from_user.id, message_to_delite.id)


    @bot.message_handler(state=MyStates.discription_aid)
    @logger.catch
    async def discription_children_child(self):
        r.hset(f'user{self.from_user.id}', 'discription', self.text)
        r.hset(f'user{self.from_user.id}', 'type_aid', "_")

        keyboard = KB(resize_keyboard=True, row_width=1)
        btn_1 = RB(text=buttons.confirm_call, request_contact=True) #'Підтвердити виклик'
        btn_2 = RB(text=buttons.cancel)  #'Відмінити'

        keyboard.row(btn_1, )
        keyboard.row(btn_2, )

        await bot.delete_state(self.from_user.id, self.chat.id)
        await bot.set_state(self.chat.id, MyStates.discription_aid)
        message_to_delite = await bot.send_message(self.chat.id, text_of_messages.pg_3_0_SURE,
                               parse_mode="Markdown", reply_markup=keyboard, )
        await RedisStoreg().save_message_to_dellet(self.from_user.id, message_to_delite.id)

    @bot.message_handler(content_types=['location'])
    @logger.catch
    async def add_address(self):
        gather = data_gather.Gather()
        location_linc = f'https://www.google.com/maps?q={self.location.latitude},{self.location.longitude}'
        r.hset(f'user{self.from_user.id}', 'location', location_linc)
        r.hset(f'user{self.from_user.id}', 'type_location', "Auto")
        r.hset(f'user{self.from_user.id}', 'types_of_reference', "aid")
        user_id = self.from_user.id

        massage_user = await RedisStoreg().get_user_detail(user_id, "index_message")

        status = await gather.status(await RedisStoreg().get_user_detail(user_id, "status_coll"),
                                     await RedisStoreg().get_details_call(user_id, ))
        card_user = await gather.gather_data_for_group(await RedisStoreg().get_details_call(user_id, ), status)
        comands = await CreateButton().command_keyboard(user_id)

        await bot.edit_message_text(chat_id=GROUP_AID_CALL, message_id=massage_user,
                                    text=f"{card_user}", reply_markup=comands,
                                    parse_mode="HTML")


        keyboard = KB(resize_keyboard=True, row_width=1)
        btn_1 = RB(text=buttons.cancel)
        keyboard.row(btn_1, )

        await bot.delete_state(self.from_user.id, self.chat.id)
        await bot.set_state(self.from_user.id, MyStates.short_list, self.chat.id)
        await bot.send_message(self.chat.id, text_of_messages.pg_3_9_2_short_list,
                               reply_markup=keyboard)

    @bot.message_handler(state=MyStates.short_list)
    @bot.message_handler(func=lambda msg: msg.text in {buttons.no_need, })
    @logger.catch
    async def short_list(self):
        if self.text != buttons.no_need:
             r.hset(f'user{self.from_user.id}', 'short_list', self.text)

        user_id = self.from_user.id
        gather = data_gather.Gather()

        text = await gather.gather_data(await RedisStoreg().get_details_call(user_id, ))

        keyboard = KB(resize_keyboard=True, row_width=2)
        btn_1 = RB(text=buttons.verify) #Підтвердити
        btn_2 = RB(text=buttons.add_additional_number) #Додати додатковий номер
        btn_3 = RB(text=buttons.edit) #Редагувати
        btn_4 = RB(text=buttons.cancel) #Відмінити

        keyboard.row(btn_1, )
        keyboard.row(btn_2, )
        keyboard.row(btn_3, )
        keyboard.row(btn_4, )
        await bot.delete_state(self.from_user.id, self.chat.id)
        await bot.send_message(self.chat.id, f"{text_of_messages.pg_3_8_1_aid_call_add_phone}\n\n{text}"
                                             f"", reply_markup=keyboard, parse_mode="HTML")

    @bot.message_handler(func=lambda msg: msg.text in {buttons.add_additional_number, }) #Додати додатковий номер
    @logger.catch()
    async def add_additional_number(self):

        keyboard = KB(resize_keyboard=True, row_width=1)
        btn_1 = RB(text=buttons.no_need)

        keyboard.row(btn_1, )

        await bot.set_state(self.from_user.id, MyStates.spare_phone, self.chat.id)
        await bot.send_message(self.chat.id, text_of_messages.pg_3_7_aid_call_add_phone, reply_markup=keyboard)


    @bot.message_handler(state=MyStates.spare_phone)
    @logger.catch
    async def spare_phone(self):
        user_id = self.from_user.id
        gather = data_gather.Gather()
        valid, number, info_country = await validate_phone_number(self.text)
        if valid:
            if self.text not in {buttons.previous_button, buttons.previous_button_2, buttons.previous_button_3}:
                r.hset(f"user{user_id}", "phone", number)

            text = await gather.gather_data(await RedisStoreg().get_details_call(user_id, ))
            r.hset(f"user{self.from_user.id}", 'previous step', 'enter_address')
            keyboard = KB(resize_keyboard=True, row_width=2)
            btn_1 = RB(text=buttons.verify)  # Підтвердити
            btn_2 = RB(text=buttons.edit)  # Редагувати
            btn_3 = RB(text=buttons.cancel)  # Відмінити

            keyboard.row(btn_1, )
            keyboard.row(btn_2, )
            keyboard.row(btn_3, )

            await bot.delete_state(self.from_user.id, self.chat.id)
            await bot.send_message(self.chat.id, f"{text_of_messages.pg_3_8_aid_call_add_phone}\n\n{text}"
                                                 f"", reply_markup=keyboard, parse_mode="HTML")
        else:
            await bot.send_message(self.chat.id, text_of_messages.text_admin_14)
            await add_additional_number(self)



    @bot.message_handler(func=lambda msg: msg.text in {buttons.enter_address, }) #Ввести адресу самостійно
    @logger.catch()
    async def enter_address(self):
        user_id = self.from_user.id
        r.hset(f"user{user_id}", 'type_location', 'Manual')

        keyboard = KB(resize_keyboard=True, row_width=1)
        btn_1 = RB(text=buttons.previous_menu, ) #Попереднє меню
        keyboard.row(btn_1, )

        await bot.set_state(self.from_user.id, MyStates.temp_city, self.chat.id)
        await bot.send_message(self.chat.id, text_of_messages.pg_3_1_aid_call_add_city, reply_markup=keyboard)

    @logger.catch
    @bot.message_handler(state=MyStates.temp_city, func=lambda msg: msg.text not in {buttons.previous_button,
                                                                                 buttons.previous_menu
                                                                                 }
                         )
    async def add_city(self):
        if self.text not in {buttons.previous_button, buttons.previous_button_2, buttons.previous_button_3}:
            r.hset(f"user{self.from_user.id}", 'city', self.text)
        r.hset(f"user{self.from_user.id}", 'previous step', 'enter_address')
        keyboard = KB(resize_keyboard=True, row_width=1)
        btn_1 = RB(text=buttons.previous_button)
        keyboard.row(btn_1, )
        await bot.set_state(self.from_user.id, MyStates.temp_street, self.chat.id)
        await bot.send_message(self.chat.id, text_of_messages.pg_3_2_aid_call_add_street, reply_markup=keyboard)


    @bot.message_handler(state=MyStates.temp_street, func=lambda msg: msg.text != buttons.previous_button, )
    @logger.catch
    async def add_street(self):
        if self.text not in {buttons.previous_button, buttons.previous_button_2, buttons.previous_button_3}:
            r.hset(f"user{self.from_user.id}", 'street', self.text)
        r.hset(f"user{self.from_user.id}", 'previous step', 'add_city')
        keyboard = KB(resize_keyboard=True, row_width=1)
        btn_1 = RB(text=buttons.ask_by_phone)
        btn_2 = RB(text=buttons.previous_button)

        keyboard.row(btn_1, )
        keyboard.row(btn_2, )

        await bot.set_state(self.from_user.id, MyStates.temp_house, self.chat.id)
        await bot.send_message(self.chat.id, text_of_messages.pg_3_3_aid_call_add_house, reply_markup=keyboard)


    @bot.message_handler(state=MyStates.temp_house, func=lambda msg: msg.text != buttons.previous_button,)
    @logger.catch
    async def add_house(self):
        if self.text not in {buttons.previous_button, buttons.previous_button_2, buttons.previous_button_3}:
            r.hset(f"user{self.from_user.id}", 'house', self.text)
        r.hset(f"user{self.from_user.id}", 'previous step', 'add_street')
        keyboard = KB(resize_keyboard=True, row_width=1)
        btn_1 = RB(text=buttons.ask_by_phone, )#Запитати по телефону
        btn_2 = RB(text=buttons.none_option)#Немає
        btn_3 = RB(text=buttons.previous_button)

        keyboard.row(btn_1, btn_2)
        keyboard.row(btn_3, )

        await bot.set_state(self.from_user.id, MyStates.temp_entrance, self.chat.id)
        await bot.send_message(self.chat.id, text_of_messages.pg_3_4_aid_call_add_entrance, reply_markup=keyboard)


    @bot.message_handler(state=MyStates.temp_entrance, func=lambda msg: msg.text != buttons.previous_button,)
    @logger.catch
    async def add_entrance(self):
        if self.text not in {buttons.previous_button, buttons.previous_button_2, buttons.previous_button_3}:
            r.hset(f"user{self.from_user.id}", 'entrance', self.text)
        r.hset(f"user{self.from_user.id}", 'previous step', 'add_house')
        keyboard = KB(resize_keyboard=True, row_width=1)
        btn_1 = RB(text=buttons.ask_by_phone)
        btn_2 = RB(text=buttons.none_option)
        btn_3 = RB(text=buttons.previous_button)
        keyboard.row(btn_1, btn_2, )
        keyboard.row(btn_3, )
        await bot.set_state(self.from_user.id, MyStates.temp_room, self.chat.id)
        await bot.send_message(self.chat.id, text_of_messages.pg_3_5_aid_call_add_room, reply_markup=keyboard)


    @bot.message_handler(state=MyStates.temp_room, func=lambda msg: msg.text != buttons.previous_button,)
    @logger.catch
    async def add_room(self):
        if self.text not in {buttons.previous_button, buttons.previous_button_2, buttons.previous_button_3}:
            r.hset(f"user{self.from_user.id}", 'room', self.text)
        r.hset(f"user{self.from_user.id}", 'previous step', 'add_entrance')
        keyboard = KB(resize_keyboard=True, row_width=1)
        btn_1 = RB(text=buttons.ask_by_phone)
        btn_2 = RB(text=buttons.none_option)
        btn_3 = RB(text=buttons.previous_button)
        keyboard.row(btn_1, )
        keyboard.row(btn_2, )
        keyboard.row(btn_3, )
        await bot.set_state(self.from_user.id, MyStates.temp_cod, self.chat.id)
        await bot.send_message(self.chat.id, text_of_messages.pg_3_6_aid_call_add_cod, reply_markup=keyboard)


    @bot.message_handler(state=MyStates.temp_cod, func=lambda msg: msg.text != buttons.previous_button,)
    @logger.catch
    async def add_cod(self):
        if self.text not in {buttons.previous_button, buttons.previous_button_2, buttons.previous_button_3}:
            r.hset(f"user{self.from_user.id}", 'cod', self.text)
        r.hset(f"user{self.from_user.id}", 'previous step', 'add_room')
        keyboard = KB(resize_keyboard=True, row_width=1)
        btn_1 = RB(text=buttons.none_option)
        btn_2 = RB(text=buttons.previous_button)
        keyboard.row(btn_1, )
        keyboard.row(btn_2, )
        await bot.set_state(self.from_user.id, MyStates.temp_phone, self.chat.id)
        await bot.send_message(self.chat.id, text_of_messages.pg_3_7_aid_call_add_phone, reply_markup=keyboard)

    @bot.message_handler(state=MyStates.temp_phone, func=lambda msg: msg.text != buttons.previous_button,)
    @logger.catch
    async def add_phone(self):

        user_id = self.from_user.id
        valid, number, info_country = await validate_phone_number(self.text)
        if self.text not in {buttons.previous_button, buttons.previous_button_2, buttons.previous_button_3}:
            if valid:
                r.hset(f"user{self.from_user.id}", 'phone',number)
            elif self.text == buttons.none_option:
                r.hset(f"user{self.from_user.id}", 'phone', buttons.none_option)
            elif not valid and self.text != buttons.none_option:
                await bot.send_message(self.chat.id, text_of_messages.text_admin_14)
                return await add_cod(self)

        r.hset(f"user{user_id}", 'previous step', 'add_cod')
        gather = data_gather.Gather()
        text = await gather.gather_data(await RedisStoreg().get_details_call(user_id, ))

        keyboard = KB(resize_keyboard=True, row_width=2)
        btn_1 = RB(text=buttons.verify)
        btn_2 = RB(text=buttons.edit)
        btn_3 = RB(text=buttons.cancel)
        btn_4 = RB(text=buttons.previous_button)

        keyboard.row(btn_1, )
        keyboard.row(btn_2, )
        keyboard.row(btn_4, )
        keyboard.row(btn_3, )
        await bot.delete_state(self.from_user.id, self.chat.id)
        await bot.send_message(self.chat.id, f"{text_of_messages.pg_3_8_aid_call_add_phone}\n\n{text}"
                                             f"", reply_markup=keyboard, parse_mode="HTML")



    @bot.message_handler(func=lambda msg: msg.text in {buttons.verify, })
    @logger.catch
    async def verify(self):
        user = await sync_to_async(UsersBot.objects.get)(from_user_id=self.from_user.id)
        if user.ban:
            await bot.send_message(self.chat.id,
                                   text_of_messages.pg_1_2_ban)  # "Вибачте ваш акаунт було заблоковано Адміністрацією"
        else:

            user_id = self.from_user.id
            gather = data_gather.Gather()
            user = await sync_to_async(UsersBot.objects.get)(from_user_id=user_id)
            user_details = await RedisStoreg().get_details_call(user_id)
            try:
                last_aid_call = await sync_to_async(AidCalls.objects.filter(user__from_user_id=user_id).latest)('id')
            except AidCalls.DoesNotExist:
                last_aid_call = None

            last_aid_call.description = user_details.get('discription', '')
            last_aid_call.phone = user_details.get('phone', '')
            last_aid_call.phone_telega = user_details.get('phone_telega', '')
            last_aid_call.cod = user_details.get('cod', '')
            last_aid_call.room = user_details.get('room', '')
            last_aid_call.entrance = user_details.get('entrance', '')
            last_aid_call.house = user_details.get('house', '')
            last_aid_call.street = user_details.get('street', '')
            last_aid_call.city = user_details.get('city', '')
            last_aid_call.short_list = user_details.get('short_list', '')
            last_aid_call.location = user_details.get('location', '')
            await sync_to_async(last_aid_call.save)()



            massage_user = await RedisStoreg().get_user_detail(user_id, "index_message")
            status = await gather.status(await RedisStoreg().get_user_detail(user_id, "status_coll"),
                                         await RedisStoreg().get_user_detail(user_id, "operator"))
            card_user = await gather.gather_data_for_group(await RedisStoreg().get_details_call(user_id, ), status)

            comands = await CreateButton().command_keyboard(user_id, )

            keyboard = KB(resize_keyboard=True, row_width=1)
            btn_1 = RB(text=buttons.main_menu)
            keyboard.row(btn_1, )


            await bot.edit_message_text(chat_id=GROUP_AID_CALL, message_id=massage_user,
                                        text=f"{card_user}", reply_markup=comands,
                                        parse_mode="HTML")

            await bot.delete_state(self.from_user.id, self.chat.id)
            await bot.send_message(self.chat.id, text_of_messages.pg_3_9_aid_call_add_phone, reply_markup=keyboard)


############ BLOCK EDIT ############
    @bot.message_handler(func=lambda msg: msg.text in {buttons.description, })
    @logger.catch
    async def edit_description(self):
        r.hset(f"user{self.from_user.id}",'edit_option', 'discription', )
        keyboard = KB(resize_keyboard=True, row_width=1)
        btn_1 = RB(text=buttons.previous_button)
        keyboard.row(btn_1, )
        await bot.delete_state(self.from_user.id, self.chat.id)
        await bot.set_state(self.chat.id, MyStates.edit)
        await bot.send_message(self.chat.id, text_of_messages.pg_3_9_3_complaying, parse_mode="Markdown",
                               reply_markup=keyboard, )



    @bot.message_handler(func=lambda msg: msg.text in {buttons.city, })
    @logger.catch
    async def edit_city(self):
        r.hset(f"user{self.from_user.id}", 'edit_option', 'city', )
        keyboard = KB(resize_keyboard=True, row_width=1)
        btn_1 = RB(text=buttons.previous_button)
        keyboard.row(btn_1, )
        await bot.delete_state(self.from_user.id, self.chat.id)
        await bot.set_state(self.chat.id, MyStates.edit)
        await bot.send_message(self.chat.id, text_of_messages.pg_3_1_aid_call_add_city,
                               reply_markup=keyboard)

    ############ BLOCK EDIT ############

    @bot.message_handler(func=lambda msg: msg.text in {buttons.clarifying_data, })
    @logger.catch
    async def edit_short_list(self):
        r.hset(f"user{self.from_user.id}", 'edit_option', 'short_list', )
        keyboard = KB(resize_keyboard=True, row_width=1)
        btn_1 = RB(text=buttons.previous_button)
        keyboard.row(btn_1, )
        await bot.delete_state(self.from_user.id, self.chat.id)
        await bot.set_state(self.chat.id, MyStates.edit)
        await bot.send_message(self.chat.id, text_of_messages.pg_3_9_2_short_list,
                               reply_markup=keyboard)

    @bot.message_handler(func=lambda msg: msg.text in {buttons.phone_number, })
    @logger.catch
    async def edit_phone_number(self):
        r.hset(f"user{self.from_user.id}", 'edit_option', 'phone', )
        keyboard = KB(resize_keyboard=True, row_width=1)
        btn_1 = RB(text=buttons.previous_button)
        keyboard.row(btn_1, )
        await bot.delete_state(self.from_user.id, self.chat.id)
        await bot.set_state(self.chat.id, MyStates.edit)
        await bot.send_message(self.chat.id, text_of_messages.pg_3_7_aid_call_add_phone,
                               reply_markup=keyboard)

    @bot.message_handler(func=lambda msg: msg.text in {buttons.street, })
    @logger.catch
    async def edit_street(self):
        r.hset(f"user{self.from_user.id}", 'edit_option','street',)
        keyboard = KB(resize_keyboard=True, row_width=1)
        btn_1 = RB(text=buttons.previous_button)
        keyboard.row(btn_1, )
        await bot.delete_state(self.from_user.id, self.chat.id)
        await bot.set_state(self.chat.id, MyStates.edit)
        await bot.send_message(self.chat.id, text_of_messages.pg_3_2_aid_call_add_street,
                               reply_markup=keyboard)

    @bot.message_handler(func=lambda msg: msg.text in {buttons.house, })
    @logger.catch
    async def edit_house(self):
        r.hset(f"user{self.from_user.id}",'edit_option', 'house', )
        keyboard = KB(resize_keyboard=True, row_width=1)
        btn_1 = RB(text=buttons.previous_button)
        keyboard.row(btn_1, )
        await bot.delete_state(self.from_user.id, self.chat.id)
        await bot.set_state(self.chat.id, MyStates.edit)
        await bot.send_message(self.chat.id, text_of_messages.pg_3_3_aid_call_add_house,
                               reply_markup=keyboard)

    @bot.message_handler(func=lambda msg: msg.text in {buttons.entrance, })
    @logger.catch
    async def edit_entrance(self):
        r.hset(f"user{self.from_user.id}", 'edit_option', 'entrance')
        keyboard = KB(resize_keyboard=True, row_width=1)
        btn_1 = RB(text=buttons.previous_button)
        keyboard.row(btn_1, )
        await bot.delete_state(self.from_user.id, self.chat.id)
        await bot.set_state(self.chat.id, MyStates.edit)
        await bot.send_message(self.chat.id, text_of_messages.pg_3_4_aid_call_add_entrance,
                               reply_markup=keyboard)

    @bot.message_handler(func=lambda msg: msg.text in {buttons.appartment, })
    @logger.catch
    async def edit_appartment(self):
        r.hset(f"user{self.from_user.id}", 'edit_option', 'room')
        keyboard = KB(resize_keyboard=True, row_width=1)
        btn_1 = RB(text=buttons.previous_button)
        keyboard.row(btn_1, )
        await bot.delete_state(self.from_user.id, self.chat.id)
        await bot.set_state(self.chat.id, MyStates.edit)
        await bot.send_message(self.chat.id, text_of_messages.pg_3_5_aid_call_add_room,
                               reply_markup=keyboard)

    @bot.message_handler(func=lambda msg: msg.text in {buttons.cod, })
    @logger.catch
    async def edit_cod(self):
        r.hset(f"user{self.from_user.id}", 'edit_option', 'cod')
        keyboard = KB(resize_keyboard=True, row_width=1)
        btn_1 = RB(text=buttons.previous_button)
        keyboard.row(btn_1, )
        await bot.delete_state(self.from_user.id, self.chat.id)
        await bot.set_state(self.chat.id, MyStates.edit)
        await bot.send_message(self.chat.id, text_of_messages.pg_3_6_aid_call_add_cod,
                               reply_markup=keyboard)

############ BLOCK EDIT END ############

    @bot.message_handler(func=lambda msg: msg.text in {buttons.edit, })
    @bot.message_handler(state=MyStates.edit)
    @logger.catch
    async def edit(self):
        user_id = self.from_user.id
        if self.text != buttons.edit:
            edit_option = await RedisStoreg().get_user_detail(user_id,'edit_option')
            if edit_option == "phone":
                valid, number, info_country = await validate_phone_number(self.text)
                if valid:
                    r.hset(f'user{user_id}', edit_option, number)
                else:
                    await bot.send_message(self.chat.id, text_of_messages.text_admin_14)
                    return await edit_phone_number(self)
            else:
                r.hset(f'user{user_id}', edit_option, self.text)
            gather = data_gather.Gather()
            text = await gather.gather_data(await RedisStoreg().get_details_call(user_id, ))
            await bot.send_message(self.chat.id, f"{text_of_messages.pg_3_8_1_edit_aid_call_add_phone}\n\n{text}", parse_mode="HTML")

        if await RedisStoreg().get_user_detail(user_id, "type_location") == "Auto":
            keyboard = KB(resize_keyboard=True, row_width=2)
            btn_1 = RB(text=buttons.verify)
            btn_2 = RB(text=buttons.description)
            btn_3 = RB(text=buttons.clarifying_data)
            btn_4 = RB(text=buttons.phone_number)

            keyboard.row(btn_1, )
            keyboard.row(btn_2, )
            keyboard.row(btn_3, )
            keyboard.row(btn_4, )

        else:
            keyboard = KB(resize_keyboard=True, row_width=2)
            btn_1 = RB(text=buttons.verify)
            btn_2 = RB(text=buttons.city)
            btn_3 = RB(text=buttons.street)
            btn_4 = RB(text=buttons.house)
            btn_5 = RB(text=buttons.entrance)
            btn_6 = RB(text=buttons.appartment)
            btn_7 = RB(text=buttons.cod)
            btn_8 = RB(text=buttons.phone_number)
            btn_9 = RB(text=buttons.previous_button)
            btn_10 = RB(text=buttons.description)

            keyboard.row(btn_1, )
            keyboard.row(btn_10, )
            keyboard.row(btn_2, btn_3, )
            keyboard.row(btn_4, btn_5, )
            keyboard.row(btn_6, btn_7, )
            keyboard.row(btn_8, )
            keyboard.row(btn_9, )

        await bot.delete_state(self.from_user.id, self.chat.id)
        await bot.send_message(self.chat.id, text_of_messages.pg_3_9_1aid_call_add_phone, reply_markup=keyboard, )
        r.hset(f"user{self.from_user.id}", 'previous step', 'edit')


    function_map = {
        'add_city': add_city,
        'add_street': add_street,
        'add_house': add_house,
        'add_entrance': add_entrance,
        'add_room': add_room,
        'add_cod': add_cod,
        'add_phone': add_phone,
        'enter_address': enter_address,
        'discription_children_child': discription_children_child,
        'for_a_child': for_a_child,
        # 'call_an_ambulance': call_an_ambulance,
        'add_additional_number': add_additional_number,
        'spare_phone': spare_phone,
        'verify': verify,
        'short_list': short_list,
        'edit': edit,
    }




    @logger.catch
    @bot.message_handler(func=lambda msg: msg.text in {buttons.previous_button, })
    async def previous_step(self):
        previous = await RedisStoreg().get_user_detail(self.from_user.id, 'previous step')
        if previous in function_map:
            await function_map[previous](self)
        else:
            logger.error(f'Function {previous} not found')