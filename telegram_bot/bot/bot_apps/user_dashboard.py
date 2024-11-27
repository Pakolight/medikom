from xml.etree.ElementInclude import include

from loguru import logger
import redis


from asgiref.sync import sync_to_async
from django.utils import timezone
import environ

import json
from datetime import datetime

from telebot.types import ReplyKeyboardMarkup as KB
from telebot.types import KeyboardButton as RB
from telebot.asyncio_handler_backends import State, StatesGroup, ContinueHandling


from telegram_bot.bot.services.data_gather import Gather
from telegram_bot.models import UsersBot
from telegram_bot.models import Appointments
import telegram_bot.bot.text_of_messages as text_of_messages
import telegram_bot.bot.buttons as buttons
from telegram_bot.bot.redis_manager import RedisStoreg
from telegram_bot.bot.services.elecs_utils.eleks_schedules import get_patient_schedule, get_schedule_booking_details
import telegram_bot.bot.services.data_gather as data_gather
from telegram_bot.bot.keyboards_manager import CreateButton
from telegram_bot.bot.services.data_time_bot import DateTimeBot
from telegram_bot.bot.bot_apps.contacts import MyStates as MyStates_contacts
from telegram_bot.bot.services.elecs_utils.get_eleks_spz_time import get_available_slots, sort_slots_by_venue_id


from Medikom.settings import GROUP_APPOINTMENTS
from Medikom.settings import DEBUG



env = environ.Env()

if DEBUG:
    redis_url = "redis://localhost:6379"
else:
    redis_url = env("REDIS_URL", default="redis://localhost:6379")

r = redis.from_url(redis_url, )


class MyStates(StatesGroup):
    dashboard_data_slot = State()

cabinets = buttons.cabinets



@logger.catch
def setup(bot):
    logger.debug("dashboard setted up")
    @bot.message_handler(func=lambda msg: msg.text in {buttons.dashboard, })
    async def dashboard(self):
        logger.debug("in dashboard")
        r.set(f'state{self.from_user.id}', 'dashboard')
        user = await sync_to_async(UsersBot.objects.get)(from_user_id=self.from_user.id)
        if user.ban:
            await bot.send_message(self.chat.id,
                                   text_of_messages.pg_1_2_ban)  # "Вибачте ваш акаунт було заблоковано Адміністрацією"
        else:

            keyboard = KB(resize_keyboard=True, row_width=1)
            btn_1 = RB(text=buttons.visit_clinic, request_contact=True)  # 'Візит у клініку'
            btn_2 = RB(text=buttons.cancel)
            keyboard.row(btn_1, )
            keyboard.row(btn_2, )
            if self.text == "_":
                await bot.delete_message(self.chat.id, await RedisStoreg().get_message_to_dellet(self.from_user.id))
            await bot.delete_state(self.from_user.id, self.chat.id)
            message_to_delete = await bot.send_message(self.chat.id, text_of_messages.pg_5_select_type, parse_mode="Markdown",
                                   reply_markup=keyboard, )
            await RedisStoreg().save_message_to_dellet(self.from_user.id, message_to_delete.id)


    @bot.message_handler(func=lambda msg: msg.text in {buttons.dashboard_schedules, })
    async def dashboard_schedules(self):
        r.hset(f"user{self.from_user.id}", 'previous step', 'dashboard')
        user = await sync_to_async(UsersBot.objects.get)(from_user_id=self.from_user.id)
        if user.ban:
            await bot.delete_message(self.chat.id, await RedisStoreg().get_message_to_dellet(self.from_user.id))
            await bot.send_message(self.chat.id,
                                   text_of_messages.pg_1_2_ban)  # "Вибачте ваш акаунт було заблоковано Адміністрацією"
        else:
            patients = json.loads(await RedisStoreg().get_user_detail(self.from_user.id, "patients"))
            schedules = await sync_to_async(get_patient_schedule)(patients)
            logger.debug(f"my schedules is {schedules}")
            inline_keyboard = await CreateButton().create_schedules_keyboard(schedules)

            keyboard = KB(resize_keyboard=True, row_width=1)
            btn_1 = RB(text=buttons.previous_button_dashboard)

            keyboard.row(btn_1, )

            await bot.delete_message(self.chat.id, await RedisStoreg().get_message_to_dellet(self.from_user.id))
            await bot.send_message(self.chat.id,
                                   text_of_messages.text_dashboard_chose_sch_slot,
                                   parse_mode="Markdown",
                                   reply_markup=keyboard, )
            message_to_delete = await bot.send_message(self.chat.id,
                                                       text_of_messages.text_dashboard_list_sch,
                                                       parse_mode="HTML",
                                                       reply_markup=inline_keyboard, )

            await RedisStoreg().save_message_to_dellet(self.from_user.id, message_to_delete.id)
            await bot.set_state(self.from_user.id, MyStates.dashboard_data_slot, chat_id=self.chat.id, )




    @logger.catch
    # @bot.message_handler(state=MyStates_contacts.appointment_coments)
    @bot.callback_query_handler(func=lambda call: True, state=MyStates.dashboard_data_slot)
    async def dashboard_data_slot(call):
        r.hset(f"user{call.from_user.id}", 'previous step', 'dashboard_schedules')
        schedule_id = call.data.split("_")[2]
        r.hset(f"user{call.from_user.id}", 'edit_schedule_id', call.data)

        schedule_booking_details = await sync_to_async(get_schedule_booking_details)(schedule_id)
        logger.info(f'schedule_booking_details is {schedule_booking_details}')

        keyboard = KB(resize_keyboard=True, row_width=1)
        btn_1 = RB(text=buttons.dashboard_schedule_cancel)
        btn_2 = RB(text=buttons.previous_button_dashboard)

        keyboard.row(btn_1, )
        keyboard.row(btn_2, )

        await bot.delete_message(call.message.chat.id, await RedisStoreg().get_message_to_dellet(call.from_user.id))
        message_to_delete = await bot.send_message(call.message.chat.id,
                               text_of_messages.text_dashboard_chose_sch_slot,
                               parse_mode="Markdown",
                               reply_markup=keyboard, )
        await RedisStoreg().save_message_to_dellet(call.from_user.id, message_to_delete.id)
    #
    #
    #
    #
    #
    # @bot.callback_query_handler(func=lambda call: True, state=MyStates.appointment_eleks_outcome)
    # @logger.catch
    # async def appointment_eleks_outcome(call):
    #     logger.info(f"Choison slot for saving in redis{call.data}")
    #     r.hset(f"user{call.from_user.id}", 'previous step', 'help_choose')
    #     r.hset(f"user{call.from_user.id}", 'timeTableStartTime', call.data)
    #     name, timeTableStartTime, venue_id = call.data.split('_')
    #     r.hset(f"user{call.from_user.id}", 'spz_name', name)
    #     appointment_address = await Gather().get_key_by_value(int(venue_id), cabinets)
    #     r.hset(f"user{call.from_user.id}", 'appointment_address', "" if appointment_address == None else appointment_address)
    #     date = DateTimeBot().chat_date_string(timeTableStartTime)
    #     r.hset(f"user{call.from_user.id}", 'appointment_time', date)
    #
    #
    #     keyboard = KB(resize_keyboard=True, row_width=1)
    #     btn_1 = RB(text=buttons.аccept_the_appointment, )
    #     btn_2 = RB(text=buttons.edit_appointment)
    #     btn_4 = RB(text=buttons.cancel)
    #
    #     keyboard.row(btn_1, )
    #     keyboard.row(btn_2, )
    #     keyboard.row(btn_4, )
    #     gather = data_gather.Gather_appointment()
    #
    #     text_to_user = await gather.for_chack(call.from_user.id)
    #     await bot.delete_state(call.from_user.id, call.message.chat.id)
    #     message_to_delete = await bot.send_message(call.message.chat.id,
    #                                               f"{text_of_messages.pg_10_chack_your_dates}\n\n"
    #                                               f"{text_to_user}", parse_mode="HTML",
    #                                               reply_markup=keyboard, )
    #
    #     await bot.delete_message(call.message.chat.id, await RedisStoreg().get_message_to_dellet(call.from_user.id))
    #     await RedisStoreg().save_message_to_dellet(call.from_user.id, message_to_delete.id)
    #
    #
    #
    #
    #

    function_map = {
        'dashboard': dashboard,
        'dashboard_schedules': dashboard_schedules,
    }

    @logger.catch
    @bot.message_handler(func=lambda msg: msg.text in {buttons.previous_button_dashboard})
    async def previous_step(self):
        previous = await RedisStoreg().get_user_detail(self.from_user.id, 'previous step')
        if previous in function_map:
            self.text = "_"
            await function_map[previous](self)
        else:
            logger.error(f'Function {previous} not found')
