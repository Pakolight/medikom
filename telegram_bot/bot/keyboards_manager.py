import json
import calendar
import redis
import environ
import secrets
from datetime import datetime
from telegram_bot.bot.link_to_user import GetLink
from telegram_bot.bot.services.get_last_user_card import get_latest_record
from telegram_bot.bot.services.data_time_bot import DateTimeBot
from telegram_bot.bot.services.utils import get_user_short_name
from Medikom.settings import DEBUG
from Medikom.settings import SITE_URL

from asgiref.sync import sync_to_async

from telegram_bot.models import APIToken

env = environ.Env()

if DEBUG:
    redis_url = "redis://localhost:6379"
else:
    redis_url = env("REDIS_URL", default="redis://localhost:6379")

r = redis.from_url(redis_url, )




from loguru import logger

from telebot.types import InlineKeyboardMarkup, InlineKeyboardButton

from telegram_bot.bot.redis_manager import RedisStoreg
import telegram_bot.bot.buttons as buttons
from telegram_bot.bot.services.data_time_bot import months_straight as months

class CreateButton():
    async def create_eliks_users_keyboard(self, patients, ):
        inline_keyboard = InlineKeyboardMarkup(row_width=1)  # Set row width to 6
        for patient in patients:
            inline_keyboard.add(InlineKeyboardButton(f"{patient['patientName']}",
                                                     callback_data=f"{patient['patientID']}"
                                                     ))

        return inline_keyboard



    @logger.catch
    async def create_slots_keyboard(self, slots, useer_id):
        inline_keyboard = InlineKeyboardMarkup(row_width=1)
        # spz_details = await sync_to_async(get_spz_details)()
        api_token = await sync_to_async(APIToken.objects.latest)("issued_at")
        spz_details = api_token.spz_details
        for name in slots:
            if isinstance(slots[name], list):
                user_full_name = await sync_to_async(get_user_short_name)(spz_details, name)
                for next_slot in slots[name]:
                    def split_name(name):
                        user_short_name =[]
                        for i in name.split(" "):
                            if len(i)>1:
                                user_short_name.append(i)
                        return f"{user_short_name[0]} {user_short_name[1][0]} {user_short_name[2][0]}"
                    callback_data = f"{name}_{next_slot['data']['timeTableStartTime']}_{next_slot['data']['venueID']}"
                    register = secrets.token_bytes(4).hex()
                    r.hset(f"user{useer_id}", register, callback_data)
                    inline_keyboard.add(InlineKeyboardButton(f"{split_name(user_full_name)} на {next_slot['strTime']}",
                                                             callback_data=register
                                                             ))


        return inline_keyboard

    @logger.catch
    async def create_schedules_keyboard(self, schedules):
        inline_keyboard = InlineKeyboardMarkup(row_width=1)
        api_token = await sync_to_async(APIToken.objects.latest)("issued_at")
        spz_details = api_token.spz_details
        for wraper in schedules:
            for patient_name in wraper:
                slots = wraper[patient_name]['scheduleList']
                for slot in slots:
                    user_full_name = await sync_to_async(get_user_short_name)(spz_details, slot["userLogin"])

                    def split_name(name):
                        user_short_name = []
                        for i in name.split(" "):
                            if len(i) > 1:
                                user_short_name.append(i)
                        return f"{user_short_name[0]} {user_short_name[1][0]} {user_short_name[2][0]}"

                    surname_name, patient_id = patient_name.split('_')
                    parts = surname_name.split(' ')
                    surname = parts[0]
                    name = ' '.join(parts[1:]) if len(parts) > 1 else ""
                    data_time = DateTimeBot().chat_date_string(slot['scheduleStartTime'])
                    if datetime.fromisoformat(slot['scheduleStartTime']) < datetime.now():
                        continue  # Skip creating a button if the date is in the past
                    text_button = f"{name} на {data_time} до {split_name(user_full_name)}"
                    callback_data = f"{patient_name}_{slot['scheduleID']}"
                    inline_keyboard.add(InlineKeyboardButton(text_button,
                                                             callback_data=callback_data
                                                             ))

        return inline_keyboard

    @logger.catch
    async def create_calendars_keyboard(self, ):
        corrent_month = datetime.now().month
        inline_keyboard = InlineKeyboardMarkup(row_width=6)  # Set row width to 6

        # Prepare buttons
        buttons = []
        next_years_months = []
        for month_number, month_name in months.items():
            if corrent_month <= month_number:
                buttons.append(InlineKeyboardButton(month_name, callback_data=month_number))
            else:
                next_years_months.append(month_number)
        for month_number in next_years_months:
                buttons.append(InlineKeyboardButton(months[month_number], callback_data=month_number))


        # Add buttons to the keyboard in sets of 6
        for i in range(0, len(buttons), 3):
            inline_keyboard.add(*buttons[i:i + 3])  # Add each slice of 6 buttons to the keyboard

        return inline_keyboard
    async def create_times_keyboard(self, ):
        times_frame = ["8-10:00", "10-12:00", "12-14:00", "14-16:00", "16-18:00", "18-20:00"]
        inline_keyboard = InlineKeyboardMarkup(row_width=6)  # Set row width to 6

        # Prepare buttons
        buttons = []
        for time in times_frame:
            buttons.append(InlineKeyboardButton(time, callback_data=time))

        # Add buttons to the keyboard in sets of 6
        for i in range(0, len(buttons), 3):
            inline_keyboard.add(*buttons[i:i + 3])  # Add each slice of 6 buttons to the keyboard

        inline_keyboard.add(InlineKeyboardButton(text="Назад", callback_data="back"))

        return inline_keyboard
    @logger.catch
    async def create_days_keyboard(self, month_number):
        next_year = False
        today = datetime.now()
        current_year = datetime.now().year
        try:
            month_number = int(month_number)
            current_day = today.day if month_number == today.month else 0
        except ValueError as e:
            next_year = True
            month_number = int(float(month_number))
            current_day = 0

        async def get_days_in_current_year_month(month, year):
            _, num_days = calendar.monthrange(year, month)
            return num_days

        if next_year:
            current_year += 1
        num_days = await get_days_in_current_year_month(month_number, current_year)
        inline_keyboard = InlineKeyboardMarkup(row_width=7)  # Assuming a week's row width for a calendar look
        buttons = []
        # Add a button for each day in the month
        for day in range(1, num_days + 1):
            if day > current_day:
                buttons.append(InlineKeyboardButton(text=str(day), callback_data=day))

        for i in range(0, len(buttons), 6):
            inline_keyboard.add(*buttons[i:i + 6])
        inline_keyboard.add(InlineKeyboardButton(text="Назад", callback_data="back"))
            # Add each slice of 6 buttons to the keyboard
        return inline_keyboard
    @logger.catch
    async def command_keyboard(self, user_id):
        r = RedisStoreg()
        call_data = await r.get_details_call(user_id, )
        types_of_reference = call_data.get("types_of_reference", "")
        types_of_menu = call_data.get("types_of_menu", "")
        chat_uuid = await RedisStoreg().get_user_detail(user_id, "chat_uuid")
        phone = await RedisStoreg().get_user_detail(user_id, "phone_telega")
        username = await RedisStoreg().get_user_detail(user_id, "username")
        link = GetLink().create_link(phone, username)
        chat_history = f"{SITE_URL}/chats/?model={types_of_reference}&id={chat_uuid}"
        edit_schedule_id = await RedisStoreg().get_user_detail(user_id, "edit_schedule_id")

        async def get_keyboard(status,):
            connection_date = json.dumps({
                "user_id": user_id,
                "button": "in_chat",
                "chat_id": chat_uuid,

            })

            if "open" in {status, }:
                аccept = json.dumps({
                    "user_id": user_id,
                    "button": "аccept",
                })
                inline_keyboard = InlineKeyboardMarkup(row_width=1)
                inline_button1 = InlineKeyboardButton(buttons.аccept_the_call, callback_data=аccept)
                inline_keyboard.add(inline_button1, )
                return inline_keyboard
            elif "take" in {status, }:
                forward = json.dumps({
                    "user_id": user_id,
                    "button": "forward",
                })
                confirmed = json.dumps({
                    "user_id": user_id,
                    "button": "confirmed",
                })

                rejected = json.dumps({
                    "user_id": user_id,
                    "button": "rejected",
                })
                block = json.dumps({
                    "user_id": user_id,
                    "button": "block",
                })
                if types_of_reference == "intervention":
                    btn_call_confirmed = buttons.call_confirmed_intervention
                    btn_call_rejected = buttons.call_rejected_intervention

                    inline_keyboard = InlineKeyboardMarkup(row_width=1)
                    inline_forward = InlineKeyboardButton(buttons.forward_to_hospitalization, callback_data=forward)
                    inline_button_chat = InlineKeyboardButton(buttons.chat_history, url=chat_history)
                    inline_button0 = InlineKeyboardButton(buttons.contact_with_user_main, url=link)
                    inline_button1 = InlineKeyboardButton(btn_call_confirmed, callback_data=confirmed)
                    inline_button2 = InlineKeyboardButton(btn_call_rejected, callback_data=rejected)
                    inline_button3 = InlineKeyboardButton(buttons.contact_with_user, callback_data=connection_date)
                    inline_button4 = InlineKeyboardButton(buttons.block, callback_data=block)
                    inline_keyboard.add( inline_button0, inline_forward, inline_button1, inline_button2, inline_button3, inline_button_chat, inline_button4)
                    return inline_keyboard
                else:
                    # When appointment should be canceled
                    if edit_schedule_id:
                        btn_booking_canceled = buttons.commit_booking_cancel
                        inline_keyboard = InlineKeyboardMarkup(row_width=1)
                        inline_button_chat = InlineKeyboardButton(buttons.chat_history, url=chat_history)
                        inline_button0 = InlineKeyboardButton(buttons.contact_with_user_main, url=link)
                        inline_keyboard.add(inline_button0, )
                        if types_of_menu == "question":
                            inline_button1 = InlineKeyboardButton(buttons.question_closed, callback_data=confirmed)
                            inline_keyboard.add(inline_button1, )
                        else:
                            inline_button1 = InlineKeyboardButton(btn_booking_canceled, callback_data=confirmed)
                            inline_keyboard.add(inline_button1, )
                        inline_button3 = InlineKeyboardButton(buttons.contact_with_user, callback_data=connection_date)
                        inline_button4 = InlineKeyboardButton(buttons.block, callback_data=block)
                        inline_keyboard.add(inline_button3, inline_button_chat, inline_button4)
                        return inline_keyboard
                    # When it is new appointment
                    else:
                        btn_call_confirmed = buttons.call_confirmed
                        btn_call_rejected = buttons.call_rejected

                        inline_keyboard = InlineKeyboardMarkup(row_width=1)
                        inline_button_chat = InlineKeyboardButton(buttons.chat_history, url=chat_history)
                        inline_button0 = InlineKeyboardButton(buttons.contact_with_user_main, url=link)
                        inline_button1 = InlineKeyboardButton(btn_call_confirmed, callback_data=confirmed)
                        inline_button2 = InlineKeyboardButton(btn_call_rejected, callback_data=rejected)
                        inline_button3 = InlineKeyboardButton(buttons.contact_with_user, callback_data=connection_date)
                        inline_button4 = InlineKeyboardButton(buttons.block, callback_data=block)
                        inline_keyboard.add(inline_button0, inline_button1, inline_button2, inline_button3,
                                            inline_button_chat, inline_button4)
                        return inline_keyboard
            elif status == "close" or status == "rejected":
                if types_of_reference == "appointment" and status == "close":
                    block = json.dumps({
                        "user_id": user_id,
                        "button": "block",
                    })
                    add_appointment = json.dumps({
                        "user_id": user_id,
                        "button": "add",
                    })
                    inline_keyboard = InlineKeyboardMarkup(row_width=1)
                    inline_button_chat = InlineKeyboardButton(buttons.chat_history, url=chat_history)
                    inline_button0 = InlineKeyboardButton(buttons.contact_with_user_main, url=link)
                    inline_button1 = InlineKeyboardButton(buttons.contact_with_user, callback_data=connection_date)
                    inline_button2 = InlineKeyboardButton(buttons.block, callback_data=block)
                    inline_button3 = InlineKeyboardButton(buttons.add_appointment, callback_data=add_appointment)
                    inline_keyboard.add(inline_button0, inline_button1, inline_button_chat, inline_button2,
                                        inline_button3, )
                    return inline_keyboard
                else:
                    close = json.dumps({
                        "user_id": user_id,
                        "button": "block",
                    })
                    inline_keyboard = InlineKeyboardMarkup(row_width=1)
                    inline_button_chat = InlineKeyboardButton(buttons.chat_history, url=chat_history)
                    inline_button0 = InlineKeyboardButton(buttons.contact_with_user_main, url=link)
                    inline_button1 = InlineKeyboardButton(buttons.contact_with_user, callback_data=connection_date)
                    inline_button2 = InlineKeyboardButton(buttons.block, callback_data=close)
                    inline_keyboard.add(inline_button0, inline_button1, inline_button_chat, inline_button2)
                    return inline_keyboard
            elif status == "added":
                if types_of_reference == "appointment" and status == "close":
                    # r.hset(f'user{user_id}', 'status_payment', 'payed')
                    block = json.dumps({
                        "user_id": user_id,
                        "button": "block",
                    })

                    inline_keyboard = InlineKeyboardMarkup(row_width=1)
                    inline_button_chat = InlineKeyboardButton(buttons.chat_history, url=chat_history)
                    inline_button0 = InlineKeyboardButton(buttons.contact_with_user_main, url=link)
                    inline_button1 = InlineKeyboardButton(buttons.contact_with_user, callback_data=connection_date)
                    inline_button2 = InlineKeyboardButton(buttons.block, callback_data=block)
                    inline_keyboard.add(inline_button0, inline_button1, inline_button_chat, inline_button2)
                    return inline_keyboard
                else:
                    close = json.dumps({
                        "user_id": user_id,
                        "button": "block",
                    })
                    inline_keyboard = InlineKeyboardMarkup(row_width=1)
                    inline_button_chat = InlineKeyboardButton(buttons.chat_history, url=chat_history)
                    inline_button0 = InlineKeyboardButton(buttons.contact_with_user_main, url=link)
                    inline_button1 = InlineKeyboardButton(buttons.contact_with_user, callback_data=connection_date)
                    inline_button2 = InlineKeyboardButton(buttons.block, callback_data=close)
                    inline_keyboard.add(inline_button0, inline_button1, inline_button_chat, inline_button2)
                    return inline_keyboard
            elif "block" in {status, }:

                unblock = json.dumps({
                    "user_id": user_id,
                    "button": "unlok",
                })
                inline_keyboard = InlineKeyboardMarkup(row_width=1)
                inline_button_chat = InlineKeyboardButton(buttons.chat_history, url=chat_history)
                inline_button0 = InlineKeyboardButton(buttons.contact_with_user_main, url=link)
                inline_button1 = InlineKeyboardButton(buttons.contact_with_user, callback_data=connection_date)
                inline_button2 = InlineKeyboardButton(buttons.unlock, callback_data=unblock)
                inline_keyboard.add(inline_button0, inline_button1, inline_button_chat, inline_button2)
                return inline_keyboard

        if types_of_reference == "aid":
            status = call_data.get("status_coll", "")
            return await get_keyboard(status)
        elif types_of_reference == "appointment":
            status = call_data.get("status_appointment", "")
            return await get_keyboard(status)
        elif types_of_reference == "intervention":
            status = call_data.get("status_intervention", "")
            return await get_keyboard(status)
        else:
            logger.error(f"Status inline_keyboard Error")
    @logger.catch
    async def comand_keyboard_chating(self, user_id):
        latest_record = await get_latest_record(user_id)
        types_of_reference = latest_record[2]
        chat_uuid = latest_record[0].id
        chat_history = f"{SITE_URL}/chats/?model={types_of_reference}&id={chat_uuid}"

        connection_date = json.dumps({
                                        "user_id": user_id,
                                        "button": "in_chat",
                                        "chat_id": chat_uuid
        })

        inline_keyboard = InlineKeyboardMarkup(row_width=1)
        inline_button_chat = InlineKeyboardButton(buttons.chat_history, url=chat_history)
        inline_button3 = InlineKeyboardButton(buttons.contact_with_user, callback_data=connection_date)
        inline_keyboard.add(inline_button3, inline_button_chat)
        return inline_keyboard
