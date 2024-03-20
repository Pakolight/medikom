from loguru import logger
import redis
import uuid

from asgiref.sync import sync_to_async
from django.utils import timezone
from datetime import datetime

from telebot.types import ReplyKeyboardMarkup as KB
from telebot.types import KeyboardButton as RB
from telebot.asyncio_handler_backends import State, StatesGroup, ContinueHandling

from telegram_bot.models import UsersBot
from telegram_bot.models import Appointments
import telegram_bot.bot.text_of_messages as text_of_messages
import telegram_bot.bot.buttons as buttons
from telegram_bot.bot.redis_manager import RedisStoreg
import telegram_bot.bot.data_gather as data_gather
from Medikom.settings import GROUP_APPOINTMENTS
from telegram_bot.bot.keyboards_manager import CreateButton
from telegram_bot.bot.data_time_bot import DataTimeBot

from telegram_bot.bot.bot_apps.contacts import MyStates as MyStates_contacts

r = redis.Redis(host='localhost', port=6379, db=0)


class MyStates(StatesGroup):
    appointment_addres = State()
    appointment_addres_edit = State()
    appointment_coments = State()
    appointment_coments_edit = State()
    appointment_time = State()
    appointment_time_edit = State()
    appointment_specialist = State()
    appointment_specialist_edit = State()
    appointment_user_name_edit = State()
    appointment_phone_edit = State()




@logger.catch
def setup(bot):
    @bot.message_handler(func=lambda msg: msg.text in {buttons.make_an_appointment, })  # Записатися на прийом до лікаря
    async def appointment(self):
        r.set(f'state{self.from_user.id}', 'appointment')
        user = await sync_to_async(UsersBot.objects.get)(from_user_id=self.from_user.id)
        if user.ban:
            await bot.send_message(self.chat.id,
                                   text_of_messages.pg_1_2_ban)  # "Вибачте ваш акаунт було заблоковано Адміністрацією"
        else:
            keyboard = KB(resize_keyboard=True, row_width=1)
            btn_1 = RB(text=buttons.visit_clinic, request_contact=True)  # 'Візит у клініку'
            # btn_2 = RB(text=buttons.online_consultation, )
            btn_3 = RB(text=buttons.cancel)

            keyboard.row(btn_1, )
            # keyboard.row(btn_2, )
            keyboard.row(btn_3, )

            await bot.delete_state(self.from_user.id, self.chat.id)
            await bot.send_message(self.chat.id, text_of_messages.pg_5_select_type, parse_mode="Markdown",
                                   reply_markup=keyboard, )

    @bot.message_handler(state=MyStates_contacts.appointment_coments)
    @bot.message_handler(state=MyStates.appointment_coments)
    @bot.message_handler(func=lambda msg: msg.text in {buttons.appointment_address, })
    @logger.catch
    async def appointment_coments(self):
        if self.text == buttons.previous_button_2:
            logger.warning(f"Button {self.text} in appointment_coments ")
            return ContinueHandling()
        else:
            keyboard = KB(resize_keyboard=True, row_width=1)
            btn_1 = RB(text=buttons.addres_1, )
            btn_2 = RB(text=buttons.addres_2, )
            btn_3 = RB(text=buttons.addres_3, )
            btn_4 = RB(text=buttons.addres_4, )
            btn_5 = RB(text=buttons.previous_button_2)

            keyboard.row(btn_1, )
            keyboard.row(btn_2, )
            keyboard.row(btn_3, )
            keyboard.row(btn_4, )
            keyboard.row(btn_5, )

        if self.text == buttons.appointment_address:
            r.hset(f"user{self.from_user.id}", 'previous step', 'edit_appointment')
            await bot.delete_state(self.from_user.id, self.chat.id)
            await bot.set_state(self.chat.id, MyStates.appointment_addres_edit)
        else:
            if self.text != '_':
                r.hset(f'user{self.from_user.id}', 'appointment_coments', self.text)
            r.hset(f"user{self.from_user.id}", 'previous step', 'previous_contact')
            await bot.delete_state(self.from_user.id, self.chat.id)
            await bot.set_state(self.chat.id, MyStates.appointment_addres)


        await bot.send_message(self.chat.id, text_of_messages.pg_6_select_address, parse_mode="Markdown",
                               reply_markup=keyboard, )


    @bot.message_handler(func=lambda msg: msg.text in {buttons.appointment_time, })
    @bot.message_handler(state=MyStates.appointment_addres)
    @logger.catch
    async def appointment_address(self):
        if self.text == buttons.previous_button_2:

            return ContinueHandling()
        else:

            keyboard = KB(resize_keyboard=True, row_width=1)
            btn_1 = RB(text=buttons.previous_button_2)
            keyboard.row(btn_1, )

            if self.text == buttons.appointment_time:

                r.hset(f"user{self.from_user.id}", 'previous step', 'edit_appointment')
                await bot.delete_state(self.from_user.id, self.chat.id)
                await bot.set_state(self.chat.id, MyStates.appointment_time_edit)
            else:

                r.hset(f"user{self.from_user.id}", 'previous step', 'appointment_coments')
                if self.text != '_':
                    r.hset(f"user{self.from_user.id}", 'appointment_address', self.text)
                await bot.delete_state(self.from_user.id, self.chat.id)
                await bot.set_state(self.chat.id, MyStates.appointment_time)
            await bot.send_message(self.chat.id, text_of_messages.pg_7_data_time, parse_mode="Markdown",
                                   reply_markup=keyboard, )

    @bot.message_handler(state=MyStates.appointment_time)
    @logger.catch
    async def appointment_time(self):
        if self.text == buttons.previous_button_2:
            return ContinueHandling()
        else:
            r.hset(f"user{self.from_user.id}", 'previous step', 'appointment_address')
            if self.text != '_':
                data_time = DataTimeBot().chat_date_string(self.text)
                r.hset(f"user{self.from_user.id}", 'appointment_time', data_time)

            keyboard = KB(resize_keyboard=True, row_width=1)
            btn_1 = RB(text=buttons.choose_medical_direction)
            btn_2 = RB(text=buttons.help_choose)
            btn_3 = RB(text=buttons.previous_button_2)

            keyboard.row(btn_1, )
            keyboard.row(btn_2, )
            keyboard.row(btn_3, )

            await bot.delete_state(self.from_user.id, self.chat.id)
            await bot.send_message(self.chat.id, text_of_messages.pg_8_direction_of_treatment, parse_mode="Markdown",
                                   reply_markup=keyboard, )

    @bot.message_handler(func=lambda msg: msg.text in {buttons.choose_medical_direction, })
    @bot.message_handler(func=lambda msg: msg.text in {buttons.appointment_specialist, })
    @logger.catch
    async def appointment_specialist(self):

        if self.text == buttons.appointment_specialist:
            r.hset(f"user{self.from_user.id}", 'previous step', 'edit_appointment')
            await bot.delete_state(self.from_user.id, self.chat.id)
            await bot.set_state(self.chat.id, MyStates.appointment_specialist_edit)
        else:
            r.hset(f"user{self.from_user.id}", 'previous step', 'appointment_time')
            await bot.delete_state(self.from_user.id, self.chat.id)
            await bot.set_state(self.chat.id, MyStates.appointment_specialist)

        keyboard = KB(row_width=1)
        btn_1 = RB(text=buttons.gynecology)
        btn_2 = RB(text=buttons.urology)
        btn_3 = RB(text=buttons.pediatrics)
        btn_4 = RB(text=buttons.therapy)
        btn_21 = RB(text=buttons.ct)
        btn_22 = RB(text=buttons.mrt)
        btn_5 = RB(text=buttons.surgery_specialist)
        btn_6 = RB(text=buttons.plastic_surgery)
        btn_7 = RB(text=buttons.mammalogy)
        btn_8 = RB(text=buttons.gastroenterology)
        btn_9 = RB(text=buttons.otolaryngology)
        btn_10 = RB(text=buttons.traumatology)
        btn_11 = RB(text=buttons.endocrinology)
        btn_12 = RB(text=buttons.ophthalmology)
        btn_13 = RB(text=buttons.neurology)
        btn_14 = RB(text=buttons.oncology)
        btn_15 = RB(text=buttons.pulmonology)
        btn_16 = RB(text=buttons.rheumatology)
        btn_17 = RB(text=buttons.dermatology)
        btn_18 = RB(text=buttons.trichology)
        btn_19 = RB(text=buttons.help_choose)
        btn_20 = RB(text=buttons.previous_button_2)

        keyboard.row(btn_1, )
        keyboard.row(btn_2, )
        keyboard.row(btn_3, )
        keyboard.row(btn_4, )
        keyboard.row(btn_21, )
        keyboard.row(btn_22, )
        keyboard.row(btn_5, )
        keyboard.row(btn_6, )
        keyboard.row(btn_7, )
        keyboard.row(btn_8, )
        keyboard.row(btn_9, )
        keyboard.row(btn_10, )
        keyboard.row(btn_11, )
        keyboard.row(btn_12, )
        keyboard.row(btn_13, )
        keyboard.row(btn_14, )
        keyboard.row(btn_15, )
        keyboard.row(btn_16, )
        keyboard.row(btn_17, )
        keyboard.row(btn_18, )
        keyboard.row(btn_19, )
        keyboard.row(btn_20, )

        await bot.send_message(self.chat.id, text_of_messages.pg_9_doctor_appointment, parse_mode="Markdown",
                               reply_markup=keyboard, )

    @bot.message_handler(func=lambda msg: msg.text in {buttons.help_choose, })
    @bot.message_handler(state=MyStates.appointment_specialist)
    @logger.catch
    async def help_choose(self):
        if self.text == buttons.previous_button_2:
            return ContinueHandling()
        else:
            if self.text != buttons.thats_right:
                r.hset(f"user{self.from_user.id}", 'previous step', 'appointment_time')
                if self.text != '_':
                    r.hset(f"user{self.from_user.id}", 'appointment_specialist', self.text)


            keyboard = KB(resize_keyboard=True, row_width=1)
            btn_1 = RB(text=buttons.аccept_the_appointment, )
            btn_2 = RB(text=buttons.edit_appointment)
            btn_4 = RB(text=buttons.cancel)

            keyboard.row(btn_1, )
            keyboard.row(btn_2, )
            keyboard.row(btn_4, )
            gather = data_gather.Gather_appointment()

            text_to_user = await gather.for_chack(self.from_user.id)
            await bot.delete_state(self.from_user.id, self.chat.id)
            message_to_delet = await bot.send_message(self.chat.id, f"{text_of_messages.pg_10_chack_your_dates}\n\n"
                                                                    f"{text_to_user}", parse_mode="HTML",
                                                      reply_markup=keyboard, )
            await RedisStoreg().save_message_to_dellet(self.from_user.id, message_to_delet.id)

    @bot.message_handler(func=lambda msg: msg.text in {buttons.edit_appointment, })
    @bot.message_handler(state=MyStates.appointment_user_name_edit)
    @bot.message_handler(state=MyStates.appointment_addres_edit)
    @bot.message_handler(state=MyStates.appointment_time_edit)
    @bot.message_handler(state=MyStates.appointment_specialist_edit)
    @bot.message_handler(state=MyStates.appointment_phone_edit)
    @bot.message_handler(state=MyStates.appointment_coments_edit)
    @logger.catch
    async def edit_appointment(self):
        if self.text == buttons.previous_button_2:
            return ContinueHandling()
        else:
            if self.text != "_":
                current_state = await bot.get_state(self.from_user.id, chat_id=self.chat.id)
                if current_state == str(MyStates.appointment_user_name_edit):
                    name_split = self.text.split()
                    last_name = name_split[0]
                    middle_name = lambda: name_split[2] if len(name_split) == 3 else ""
                    first_name = name_split[1]
                    logger.info(f"Chack of name {first_name}, {last_name}, {middle_name()}")
                    r.hset(f"user{self.from_user.id}", 'first_name', first_name)
                    r.hset(f"user{self.from_user.id}", 'last_name', last_name)
                    r.hset(f"user{self.from_user.id}", 'middle_name', middle_name())

                elif current_state == str(MyStates.appointment_addres_edit):
                    logger.info(f'this the message appointment_addres_edit {self.text}')
                    r.hset(f"user{self.from_user.id}", 'appointment_address', self.text)

                elif current_state == str(MyStates.appointment_time_edit):
                    data_time = DataTimeBot().chat_date_string(self.text)
                    r.hset(f"user{self.from_user.id}", 'appointment_time', data_time)

                elif current_state == str(MyStates.appointment_specialist_edit):
                    logger.info(f'this the message appointment_specialist_edit {self.text}')
                    r.hset(f"user{self.from_user.id}", 'appointment_specialist', self.text)

                elif current_state == str(MyStates.appointment_phone_edit):
                    logger.info(f'this the message appointment_phone_edit {self.text}')
                    r.hset(f"user{self.from_user.id}", 'phone_telega', self.text)

                elif current_state == str(MyStates.appointment_coments_edit):
                    logger.info(f'this the message appointment_coments_edit {self.text}')
                    r.hset(f'user{self.from_user.id}', 'appointment_coments', self.text)

            gather = data_gather.Gather_appointment()
            text_to_user = await gather.for_chack(self.from_user.id)
            keyboard = KB(resize_keyboard=True, row_width=1)
            btn_1 = RB(text=buttons.appointment_user_name)
            btn_2 = RB(text=buttons.appointment_address)
            btn_3 = RB(text=buttons.appointment_time)
            btn_4 = RB(text=buttons.appointment_specialist)
            btn_5 = RB(text=buttons.appointment_phone)
            btn_7 = RB(text=buttons.appointment_coments)
            btn_6 = RB(text=buttons.аccept_the_appointment)
            keyboard.row(btn_1, btn_2)
            keyboard.row(btn_3, btn_4)
            keyboard.row(btn_7, )
            keyboard.row(btn_5, )
            keyboard.row(btn_6, )
            await bot.delete_message(self.chat.id, await RedisStoreg().get_message_to_dellet(self.from_user.id))
            await bot.delete_state(self.from_user.id, self.chat.id)
            message_to_delet = await bot.send_message(self.chat.id, f"{text_of_messages.pg_11_edit}{text_to_user}",
                                                      parse_mode="HTML",
                                                      reply_markup=keyboard, )
            await RedisStoreg().save_message_to_dellet(self.from_user.id, message_to_delet.id)

    @bot.message_handler(func=lambda msg: msg.text in {buttons.appointment_phone})
    @logger.catch
    async def appointment_user_name(self):
        r.hset(f"user{self.from_user.id}", 'previous step', 'edit_appointment')
        keyboard = KB(resize_keyboard=True, row_width=1)
        btn_1 = RB(text=buttons.previous_button_2)
        keyboard.row(btn_1, )

        await bot.delete_state(self.from_user.id, self.chat.id)
        await bot.set_state(self.chat.id, MyStates.appointment_phone_edit)
        await bot.send_message(self.chat.id, text_of_messages.pg_13_phone, parse_mode="Markdown",
                               reply_markup=keyboard, )

    @bot.message_handler(func=lambda msg: msg.text in {buttons.appointment_user_name})
    @logger.catch
    async def appointment_user_name(self):
        r.hset(f"user{self.from_user.id}", 'previous step', 'edit_appointment')
        keyboard = KB(resize_keyboard=True, row_width=1)
        btn_1 = RB(text=buttons.previous_button_2)
        keyboard.row(btn_1, )

        await bot.delete_state(self.from_user.id, self.chat.id)
        await bot.set_state(self.chat.id, MyStates.appointment_user_name_edit)
        await bot.send_message(self.chat.id, text_of_messages.pg_12_name, parse_mode="Markdown",
                               reply_markup=keyboard, )

    @bot.message_handler(func=lambda msg: msg.text in {buttons.appointment_coments})
    @logger.catch
    async def appointment_user_name(self):
        r.hset(f"user{self.from_user.id}", 'previous step', 'edit_appointment')
        keyboard = KB(resize_keyboard=True, row_width=1)
        btn_1 = RB(text=buttons.previous_button_2)
        keyboard.row(btn_1, )

        await bot.delete_state(self.from_user.id, self.chat.id)
        await bot.set_state(self.chat.id, MyStates.appointment_coments_edit)
        await bot.send_message(self.chat.id, text_of_messages.pg_5_1_cause, parse_mode="Markdown",
                               reply_markup=keyboard, )

    async def previous_contact(self):
        r.hset(f"user{self.from_user.id}", 'previous step', 'appointment')

        keyboard = KB(resize_keyboard=True, row_width=1)
        btn_1 = RB(text=buttons.previous_button_2, )  # 'Відмінити
        keyboard.row(btn_1, )

        await bot.delete_state(self.from_user.id, self.chat.id)
        await bot.set_state(self.chat.id, MyStates.appointment_coments)
        await bot.send_message(self.chat.id, text_of_messages.pg_5_1_cause, parse_mode="Markdown",
                               reply_markup=keyboard, )

    @bot.message_handler(func=lambda msg: msg.text in {buttons.аccept_the_appointment})
    @logger.catch
    async def address_appointment(self):
        user_id = self.from_user.id
        user = await sync_to_async(UsersBot.objects.get)(from_user_id=self.from_user.id)
        if user.ban:
            await bot.send_message(self.chat.id,
                                   text_of_messages.pg_1_2_ban)  # "Вибачте ваш акаунт було заблоковано Адміністрацією"
        else:
            r.hset(f"user{self.from_user.id}", 'status_appointment', "open")
            r.hset(f'user{self.from_user.id}', 'types_of_reference', "appointment")
            gather = data_gather.Gather_appointment()

            status_apmnt = await gather.status(user_id)
            text_to_user = await gather.to_group(user_id)
            comands = await CreateButton().comand_keyboard(user_id)
            user_details = await RedisStoreg().get_details_call(self.from_user.id)
            django_data_time = DataTimeBot().django_date_string(user_details.get('appointment_time', ''))
            naive_datetime = datetime.strptime(django_data_time, '%Y-%m-%d %H:%M:%S')
            aware_datetime = timezone.make_aware(naive_datetime)
            logger.debug(f"{user_details}")
            chat_uuid = str(uuid.uuid4())
            appointments = await sync_to_async(Appointments.objects.create)(
                first_name=user_details.get('first_name', ''),
                last_name=user_details.get('last_name', ''),
                middle_name=user_details.get('middle_name', ''),
                operator_appointment=user_details.get('operator_appointment', ''),
                appointment_address=user_details.get('appointment_address', ''),
                appointment_time=aware_datetime,
                appointment_coments=user_details.get('appointment_coments', ''),
                appointment_specialist=user_details.get('appointment_specialist', ''),
                chat_id=chat_uuid,
                phone=user_details.get('phone_telega', ''),
                user=user
            )

            keyboard = KB(resize_keyboard=True, row_width=1)
            btn_1 = RB(text=buttons.main_menu)
            keyboard.row(btn_1, )

            await bot.delete_state(self.from_user.id, self.chat.id)
            await bot.send_message(self.chat.id, f"{text_of_messages.pg_14_DONE}", reply_markup=keyboard)
            index = await bot.send_message(GROUP_APPOINTMENTS, f"{status_apmnt}\n{text_to_user}", reply_markup=comands, parse_mode="HTML", )
            r.hset(f"user{self.from_user.id}", 'index_message_appointment', index.id)
            r.hset(f"user{self.from_user.id}", 'chat_uuid', chat_uuid)






    function_map = {
        'appointment': appointment,
        'previous_contact': previous_contact,
        'appointment_coments': appointment_coments,
        'appointment_address': appointment_address,
        'appointment_time': appointment_time,
        'edit_appointment': edit_appointment,
    }

    @logger.catch
    @bot.message_handler(func=lambda msg: msg.text in {buttons.previous_button_2})
    async def previous_step(self):
        previous = await RedisStoreg().get_user_detail(self.from_user.id, 'previous step')
        logger.debug(f"in previous_step function is {previous}")
        if previous in function_map:
            self.text = "_"
            await function_map[previous](self)
        else:
            logger.error(f'Function {previous} not found')
