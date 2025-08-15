from logging import warning
from tkinter import READABLE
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


from telegram_bot.models import UsersBot
from telegram_bot.models import Appointments
from telegram_bot.models import PaymentResult
import telegram_bot.bot.text_of_messages as text_of_messages
import telegram_bot.bot.buttons as buttons
from telegram_bot.bot.redis_manager import RedisStoreg
from telegram_bot.bot.services.elecs_utils.eleks_schedules import (get_patient_schedule, get_schedule_booking_details,
                                                                   cancel_schedule)
from telegram_bot.bot.services.data_gather import Gather
import telegram_bot.bot.services.data_gather as data_gather
from telegram_bot.bot.keyboards_manager import CreateButton

from telegram_bot.bot.services.setter_scheduler_from_eleks import set_messages
from telegram_bot.bot.services.data_time_bot import DateTimeBot
from telegram_bot.bot.bot_apps.contacts import MyStates as MyStates_contacts
from telegram_bot.bot.services.elecs_utils.get_eleks_spz_time import get_available_slots, sort_slots_by_venue_id
from telegram_bot.bot.services.elecs_utils.get_eleks_docs import get_patient_documents
from telegram_bot.bot.keyboards_manager import CreateButton
from telegram_bot.bot.services.utils import calculate_age
from telegram_bot.bot.services.elecs_utils.eleks_patient_debt import get_patient_debt
from telegram_bot.bot.services.utils import get_payment_link_from_debt
from telegram_bot.bot.services.easypay.create_order import create_order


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
    dashboard_comments = State()
    dashboard_choice_patient = State()


cabinets = buttons.cabinets



@logger.catch
def setup(bot):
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
                message_id = await RedisStoreg().get_message_to_dellet(self.from_user.id)
                if message_id:
                    await bot.delete_message(self.chat.id, message_id)
                else:
                    # Handling the case when message_id is not found or invalid
                    logger.warning("Message identifier for deletion not found.")

            await bot.delete_state(self.from_user.id, self.chat.id)
            message_to_delete = await bot.send_message(self.chat.id, text_of_messages.pg_5_select_type,
                                                       reply_markup=keyboard, parse_mode="HTML",)
            await RedisStoreg().save_message_to_dellet(self.from_user.id, message_to_delete.id)

    @logger.catch
    @bot.message_handler(func=lambda msg: msg.text in {buttons.dashboard_documents, })
    async def dashboard_documents(self):
        r.hset(f"user{self.from_user.id}", 'previous step', 'dashboard')
        user = await sync_to_async(UsersBot.objects.get)(from_user_id=self.from_user.id)
        if user.ban:
            message_id = await RedisStoreg().get_message_to_dellet(self.from_user.id)
            if message_id:
                await bot.delete_message(self.chat.id, message_id)
            else:
                logger.warning("Message identifier for deletion not found.")

            await bot.send_message(self.chat.id,
                                   text_of_messages.pg_1_2_ban)  # "Вибачте ваш акаунт було заблоковано Адміністрацією"
        else:
            patients = json.loads(await RedisStoreg().get_user_detail(self.from_user.id, "patients"))
            if patients:
                keyboard = KB(resize_keyboard=True, row_width=1)
                btn_1 = RB(text=buttons.previous_button_dashboard)

                keyboard.row(btn_1, )
                keyboard_inline = await CreateButton().create_eliks_users_keyboard(patients, )
                await bot.delete_state(self.from_user.id, self.chat.id)
                await bot.set_state(self.chat.id, MyStates.dashboard_choice_patient)
                await bot.send_message(self.chat.id, text_of_messages.pg_5_4_choice_patient, parse_mode="Markdown",
                                       reply_markup=keyboard, )
                await bot.send_message(self.chat.id, text_of_messages.pg_5_5_list_ofd_patient, parse_mode="Markdown",
                                       reply_markup=keyboard_inline)
                return None
            else:
                keyboard = KB(resize_keyboard=True, row_width=1)
                btn_1 = RB(text=buttons.previous_button_dashboard)
                keyboard.row(btn_1, )
                await bot.send_message(self.chat.id, text_of_messages.text_dashboard_no_doc_found, parse_mode="Markdown",
                                       reply_markup=keyboard, )

    @logger.catch
    @bot.message_handler(func=lambda msg: msg.text in {buttons.dashboard_debt, })
    async def dashboard_debt(self):
        r.hset(f"user{self.from_user.id}", 'previous step', 'dashboard')
        user = await sync_to_async(UsersBot.objects.get)(from_user_id=self.from_user.id)
        if user.ban:
            message_id = await RedisStoreg().get_message_to_dellet(self.from_user.id)
            if message_id:
                await bot.delete_message(self.chat.id, message_id)
            else:
                logger.warning("Message identifier for deletion not found.")

            await bot.send_message(self.chat.id,
                                   text_of_messages.pg_1_2_ban)  # "Вибачте ваш акаунт було заблоковано Адміністрацією"
        else:
            patients = json.loads(await RedisStoreg().get_user_detail(self.from_user.id, "patients"))
            if patients:
                # List to store payment data
                payment_data = []

                # Process each patient
                for patient in patients:
                    patient_id = patient['patientID']
                    patient_name = patient['patientName']

                    # Get patient debt information
                    try:
                        debt_data = await sync_to_async(get_patient_debt)(patient_id)
                    except Exception as e:
                        logger.error(f"Error getting debt data for patient {patient_name}: {e}")
                        debt_data = None

                    # If debt data exists and contains debt items
                    if debt_data and 'patientDebt' in debt_data and debt_data['patientDebt']:
                        # Process each debt item
                        for debt_item in debt_data['patientDebt']:
                            # Check if required fields exist
                            if 'bookingID' not in debt_item or 'bookingName' not in debt_item or 'bookingActualPaymentValue' not in debt_item:
                                logger.error(f"Missing required fields in debt item for patient {patient_name}")
                                continue

                            booking_id = debt_item['bookingID']
                            booking_name = debt_item['bookingName']
                            # Use empty string if bookingDate is not present
                            booking_date = debt_item.get('bookingDate', '')
                            amount = debt_item['bookingActualPaymentValue']

                            # Check if payment already exists with status PRC or PYD
                            order_id_pattern = f"{booking_id}_{self.from_user.id}"
                            try:
                                # Check for existing payment with partial match on order_id
                                payment_exists = await sync_to_async(lambda: PaymentResult.objects.filter(
                                    order_id__startswith=order_id_pattern,
                                    status__in=["PRC", "PYD"]
                                ).exists())()

                                if payment_exists:
                                    logger.info(f"Payment already exists for booking {booking_id}, user {self.from_user.id}. Skipping.")
                                    continue
                            except Exception as e:
                                logger.error(f"Error checking existing payment for booking {booking_id}: {e}")
                                # Continue with creating payment if check fails

                            # Create description for payment
                            description = f"{booking_name} {booking_date}".strip()

                            # Generate payment link
                            try:
                                payment_link = await sync_to_async(create_order)(
                                    order_id=f'{booking_id}_{self.from_user.id}',
                                    amount=amount,
                                    description=description
                                )

                                # Add payment data to the list
                                payment_data.append({
                                    'patient_name': patient_name,
                                    'booking_name': booking_name,
                                    'booking_date': booking_date,
                                    'payment_link': payment_link
                                })
                            except Exception as e:
                                logger.error(f"Error creating payment order for patient {patient_name}, booking {booking_id}: {e}")

                # Format the message using the new method
                message = await Gather().format_payment_links_message(payment_data)

                # Create keyboard
                keyboard = KB(resize_keyboard=True, row_width=1)
                btn_1 = RB(text=buttons.previous_button_dashboard)
                keyboard.row(btn_1)

                # Send message with payment links
                message_to_delete = await bot.send_message(
                    self.chat.id,
                    message,
                    parse_mode="HTML",
                    reply_markup=keyboard,
                    disable_web_page_preview=True
                )

                await RedisStoreg().save_message_to_dellet(self.from_user.id, message_to_delete.id)
            else:
                # No patients found
                keyboard = KB(resize_keyboard=True, row_width=1)
                btn_1 = RB(text=buttons.previous_button_dashboard)
                keyboard.row(btn_1)

                message_to_delete = await bot.send_message(
                    self.chat.id,
                    text_of_messages.text_dashboard_no_patients_found,
                    parse_mode="HTML",
                    reply_markup=keyboard
                )

                await RedisStoreg().save_message_to_dellet(self.from_user.id, message_to_delete.id)



    @bot.callback_query_handler(func=lambda call: True, state=MyStates.dashboard_choice_patient)
    @logger.catch
    async def dashboard_documents(call):
        patients = json.loads(await RedisStoreg().get_user_detail(call.from_user.id, 'patients'))
        async def get_patient(patientID):
            for patient in patients:
                age, is_adult = await calculate_age(patient['patientBirthDate'])
                r.hset(f'user{call.from_user.id}', 'age', age)
                r.hset(f'user{call.from_user.id}', 'is_adult', str(is_adult))
                if int(patient['patientID']) == int(patientID):
                    return [json.dumps(patient), int(patient['patientID'])]
        patient, patient_id  = await get_patient(call.data)
        r.hset(f'user{call.from_user.id}', 'choice_patient', patient)
        document_list = await sync_to_async(get_patient_documents)(int(patient_id))
        if len(document_list["documentList"]) == 0:
            msg_document_list = text_of_messages.text_dashboard_no_doc_found
        else:
            msg_document_list = await data_gather.Gather().get_docs_text(document_list)

        keyboard = KB(resize_keyboard=True, row_width=1)
        btn_1 = RB(text=buttons.cancel, )  # 'Відмінити
        keyboard.row(btn_1, )
        # await bot.delete_state(call.from_user.id, call.message.chat.id)
        # await bot.set_state(call.message.chat.id, MyStates.appointment_coments)
        max_length = 4096
        split_pattern = "-----------------\n"
        parts = msg_document_list.split(split_pattern)
        buffer = ""
        set_msg_to_delete = False
        warning_msg = False
        request_count = 0

        # Process parts in groups of 10
        for i, part in enumerate(parts):
            # Check if we've already sent 10 messages
            if request_count >= 10:
                if not warning_msg:
                    await bot.send_message(call.message.chat.id, text_of_messages.text_dashboard_docs_limit,
                                           parse_mode="HTML",
                                           reply_markup=keyboard, )
                    warning_msg = True
                break

            # Add part to buffer if it fits
            if len(buffer) + len(part) + (len(split_pattern) if buffer else 0) <= max_length:
                if buffer:
                    buffer += split_pattern
                buffer += part

                # If this is the last part or buffer is getting too large, send it
                if i == len(parts) - 1 or len(buffer) > max_length / 2:
                    message_to_delete = await bot.send_message(call.message.chat.id, buffer,
                                               parse_mode="HTML",
                                               reply_markup=keyboard, )
                    buffer = ""
                    request_count += 1

                    if not set_msg_to_delete:
                        await RedisStoreg().save_message_to_dellet(call.from_user.id, message_to_delete.id)
                        set_msg_to_delete = True
            else:
                # Current buffer is full, send it and start a new one with current part
                message_to_delete = await bot.send_message(call.message.chat.id, buffer,
                                           parse_mode="HTML",
                                           reply_markup=keyboard, )
                buffer = part
                request_count += 1

                if not set_msg_to_delete:
                    await RedisStoreg().save_message_to_dellet(call.from_user.id, message_to_delete.id)
                    set_msg_to_delete = True

                # If this is the last part, send the remaining buffer
                if i == len(parts) - 1 and buffer and request_count < 10:
                    message_to_delete = await bot.send_message(call.message.chat.id, buffer,
                                               parse_mode="HTML",
                                               reply_markup=keyboard, )
                    buffer = ""
                    request_count += 1


    @bot.message_handler(func=lambda msg: msg.text in {buttons.dashboard_schedules, })
    async def dashboard_schedules(self):
        r.hset(f"user{self.from_user.id}", 'previous step', 'dashboard')
        user = await sync_to_async(UsersBot.objects.get)(from_user_id=self.from_user.id)
        if user.ban:
            message_id = await RedisStoreg().get_message_to_dellet(self.from_user.id)
            if message_id:
                await bot.delete_message(self.chat.id, message_id)
            else:
                logger.warning("Message identifier for deletion not found.")

            await bot.send_message(self.chat.id,
                                   text_of_messages.pg_1_2_ban)  # "Вибачте ваш акаунт було заблоковано Адміністрацією"
        else:
            patients = json.loads(await RedisStoreg().get_user_detail(self.from_user.id, "patients"))
            schedules = await sync_to_async(get_patient_schedule)(patients)
            r.hset(f"user{self.from_user.id}", 'schedules', json.dumps(schedules))

            await set_messages(schedules, int(self.from_user.id), user )

            inline_keyboard = await CreateButton().create_schedules_keyboard(schedules,)
            is_empty = inline_keyboard is None or len(inline_keyboard.keyboard) == 0

            keyboard = KB(resize_keyboard=True, row_width=1)
            btn_1 = RB(text=buttons.dashboard_schedules_previous)
            btn_2 = RB(text=buttons.previous_button_dashboard)

            keyboard.row(btn_1, )
            keyboard.row(btn_2, )

            message_id = await RedisStoreg().get_message_to_dellet(self.from_user.id)
            if message_id:
                await bot.delete_message(self.chat.id, message_id)
            else:
                logger.warning("Message identifier for deletion not found.")

            message = text_of_messages.text_dashboard_list_sch_not_found if is_empty else text_of_messages.text_dashboard_chose_sch_slot
            message_to_delete = await bot.send_message(self.chat.id,
                                   message,
                                   parse_mode="Markdown",
                                   reply_markup=keyboard, )
            if not is_empty:
                message_to_delete = await bot.send_message(self.chat.id,
                                                           (text_of_messages.text_dashboard_list_sch),
                                                           parse_mode="HTML",
                                                           reply_markup=inline_keyboard, )

            await RedisStoreg().save_message_to_dellet(self.from_user.id, message_to_delete.id)
            await bot.set_state(self.from_user.id, MyStates.dashboard_data_slot, chat_id=self.chat.id, )

    @bot.message_handler(func=lambda msg: msg.text in {buttons.dashboard_schedules_previous, })
    async def dashboard_schedules_previous(self):
        r.hset(f"user{self.from_user.id}", 'previous step', 'dashboard_schedules')
        user = await sync_to_async(UsersBot.objects.get)(from_user_id=self.from_user.id)
        if user.ban:
            message_id = await RedisStoreg().get_message_to_dellet(self.from_user.id)
            if message_id:
                await bot.delete_message(self.chat.id, message_id)
            else:
                logger.warning("Message identifier for deletion not found.")

            await bot.send_message(self.chat.id,
                                   text_of_messages.pg_1_2_ban)  # "Вибачте ваш акаунт було заблоковано Адміністрацією"
        else:
            schedules = json.loads(await RedisStoreg().get_user_detail(self.from_user.id, "schedules"))
            is_empty = all(not item[next(iter(item))]['scheduleList'] for item in schedules)
            if not is_empty:
                patient_id = next(iter(next(iter(schedules)).keys())).split("_")[1]
                debt_data = await sync_to_async(get_patient_debt)(patient_id)
                #Testing wit face data
                # debt_data = patient_debt = {
                #                             "patientDebt": [
                #                                 {
                #                                     "bookingID": 6983224,
                #                                     "bookingName": "Удаление дивертикула мочевого пузыря",
                #                                     "bookingActualPaymentValue": 4900.0,
                #                                     "debtBookingValue": 4900.0,
                #                                     "bookingVenueList": "Операційна 1",
                #                                     "bookingUserList": "",
                #                                     "bookingDate": "",
                #                                     "patientName": "",
                #                                     "serviceVatRate": 0.0,
                #                                     "priceCode": "7.2.2"
                #                                 },
                #                                 {
                #                                     "bookingID": 1070,
                #                                     "bookingName": "Стентирование мочеточника",
                #                                     "bookingActualPaymentValue": 5000.0,
                #                                     "debtBookingValue": 5000.0,
                #                                     "bookingVenueList": "Операційна 1",
                #                                     "bookingUserList": "",
                #                                     "bookingDate": "",
                #                                     "patientName": "",
                #                                     "serviceVatRate": 0.0,
                #                                     "priceCode": "7.2.0"
                #                                 }
                #                             ]
                #                         }


                message = await data_gather.Gather().get_schedules_previous_text(schedules, debt_data, str(self.from_user.id))
            else:
                message = text_of_messages.text_dashboard_list_sch_prv_not_found

            keyboard = KB(resize_keyboard=True, row_width=1)
            btn_1 = RB(text=buttons.cancel)

            keyboard.row(btn_1, )

            message_id = await RedisStoreg().get_message_to_dellet(self.from_user.id)
            if message_id:
                await bot.delete_message(self.chat.id, message_id)
            else:
                logger.warning("Message identifier for deletion not found.")

            message_to_delete = await bot.send_message(self.chat.id,
                                   message,
                                   parse_mode="HTML",
                                   reply_markup=keyboard, )

            await RedisStoreg().save_message_to_dellet(self.from_user.id, message_to_delete.id)
            await bot.set_state(self.from_user.id, MyStates.dashboard_data_slot, chat_id=self.chat.id, )

    @logger.catch
    # @bot.message_handler(state=MyStates_contacts.appointment_coments)
    @bot.callback_query_handler(func=lambda call: True, state=MyStates.dashboard_data_slot)
    async def dashboard_data_slot(call):
        r.hset(f"user{call.from_user.id}", 'previous step', 'dashboard_schedules')
        patient_name, patient_id, schedule_id = call.data.split("_")
        r.hset(f"user{call.from_user.id}", 'edit_schedule_id', call.data)

        schedule_booking_details = await sync_to_async(get_schedule_booking_details)(schedule_id)
        if len(schedule_booking_details["scheduleBooking"][0]) != 0:
            # Testing fake data
            # patient_debt = await sync_to_async(get_patient_debt)(patient_id)


            # paymon_link = await get_payment_link_from_debt(schedule_id, patient_debt)
            # Testing the text with the debts link
            # paymon_link = await get_payment_link_from_debt(496, patient_debt)
            # the paymon_link should be in schedule_booking_details if we need to provide pay functionality
            message_text = await Gather().get_booking_text(schedule_booking_details["scheduleBooking"][0], patient_name, )
            r.hset(f"user{call.from_user.id}", 'booking_message', message_text)
            r.hset(f"user{call.from_user.id}", 'schedule_booking_details', json.dumps(schedule_booking_details['scheduleBooking']))

        else:
            logger.error("Data scheduleBooking not exists")
        keyboard = KB(resize_keyboard=True, row_width=1)
        btn_1 = RB(text=buttons.dashboard_schedule_cancel)
        btn_2 = RB(text=buttons.dashboard_initialize_chat)
        btn_3 = RB(text=buttons.previous_button_dashboard)

        keyboard.row(btn_1, )
        keyboard.row(btn_2, )
        keyboard.row(btn_3, )

        await bot.delete_message(call.message.chat.id, await RedisStoreg().get_message_to_dellet(call.from_user.id))
        max_length = 4096
        split_pattern = "-----------------\n"
        parts = message_text.split(split_pattern)
        buffer = ""
        set_msg_to_delete = False
        warning_msg = False
        request_count = 0

        # Process parts in groups of 10
        for i, part in enumerate(parts):
            # Check if we've already sent 10 messages
            if request_count >= 10:
                if not warning_msg:
                    await bot.send_message(call.message.chat.id, text_of_messages.text_dashboard_docs_limit,
                                           parse_mode="HTML",
                                           reply_markup=keyboard, )
                    warning_msg = True
                break

            # Add part to buffer if it fits
            if len(buffer) + len(part) + (len(split_pattern) if buffer else 0) <= max_length:
                if buffer:
                    buffer += split_pattern
                buffer += part

                # If this is the last part or buffer is getting too large, send it
                if i == len(parts) - 1 or len(buffer) > max_length / 2:
                    message_to_delete = await bot.send_message(call.message.chat.id, buffer,
                                               parse_mode="HTML",
                                               reply_markup=keyboard, )
                    buffer = ""
                    request_count += 1

                    if not set_msg_to_delete:
                        await RedisStoreg().save_message_to_dellet(call.from_user.id, message_to_delete.id)
                        set_msg_to_delete = True
            else:
                # Current buffer is full, send it and start a new one with current part
                message_to_delete = await bot.send_message(call.message.chat.id, buffer,
                                           parse_mode="HTML",
                                           reply_markup=keyboard, )
                buffer = part
                request_count += 1

                if not set_msg_to_delete:
                    await RedisStoreg().save_message_to_dellet(call.from_user.id, message_to_delete.id)
                    set_msg_to_delete = True

                # If this is the last part, send the remaining buffer
                if i == len(parts) - 1 and buffer and request_count < 10:
                    message_to_delete = await bot.send_message(call.message.chat.id, buffer,
                                               parse_mode="HTML",
                                               reply_markup=keyboard, )
                    buffer = ""
                    request_count += 1



    @logger.catch
    @bot.message_handler(func=lambda msg: msg.text in {buttons.dashboard_initialize_chat, })
    async def dashboard_initialize_chat(self):
        r.hset(f"user{self.from_user.id}", 'previous step', 'dashboard_data_slot')
        keyboard = KB(resize_keyboard=True, row_width=1)
        btn_1 = RB(text=buttons.previous_button_dashboard)
        keyboard.row(btn_1, )
        await bot.delete_state(self.from_user.id, self.chat.id)
        await bot.set_state(self.from_user.id, MyStates.dashboard_comments, chat_id=self.chat.id, )
        message_to_delete = await bot.send_message(self.chat.id, f"{text_of_messages.text_dashboard_message}", reply_markup=keyboard)
        await RedisStoreg().save_message_to_dellet(self.from_user.id, message_to_delete.id)


    @logger.catch
    @bot.message_handler(state=MyStates.dashboard_comments)
    async def dashboard_comments(self):
        user = await sync_to_async(UsersBot.objects.get)(from_user_id=self.from_user.id)
        user_id = self.from_user.id
        if user.ban:
            message_id = await RedisStoreg().get_message_to_dellet(self.from_user.id)
            if message_id:
                await bot.delete_message(self.chat.id, message_id)
            else:
                logger.warning("Message identifier for deletion not found.")

            await bot.send_message(self.chat.id,
                                   text_of_messages.pg_1_2_ban)  # "Вибачте ваш акаунт було заблоковано Адміністрацією"
        else:
            edit_schedule_id = await RedisStoreg().get_user_detail(self.from_user.id, "edit_schedule_id")
            patient_name, patient_id, booking_id = edit_schedule_id.split("_")

            schedule_booking_details = json.loads(await RedisStoreg().get_user_detail(self.from_user.id, "schedule_booking_details"))[0]
            json.loads(await RedisStoreg().get_user_detail(self.from_user.id, "schedule_booking_details"))[0]
            r.hset(f"user{self.from_user.id}", 'status_appointment', "open")
            r.hset(f"user{self.from_user.id}", 'status', "open")
            r.hset(f'user{self.from_user.id}', 'types_of_reference', "appointment")
            r.hset(f'user{self.from_user.id}', 'types_of_menu', "question")
            r.hset(f'user{self.from_user.id}', 'username', self.from_user.username)

            gather = data_gather.Gather_appointment()
            eleks_data = data_gather.Eleks_data()
            eleks_patient = await eleks_data.eleks_patient(user_id)
            phone_telega = await  RedisStoreg().get_user_detail(self.from_user.id, "phone_telega")
            status_apmnt = await gather.status(user_id)
            text_to_user = await gather.to_group_send_question(user_id,  self.text, self.from_user.username, )
            # Should be changed in order to have a connection with API
            comands = await CreateButton().command_keyboard(user_id, )

            naive_datetime = datetime.strptime(schedule_booking_details['scheduleStartTime'], "%Y-%m-%dT%H:%M:%S")
            aware_datetime = timezone.make_aware(naive_datetime)

            # remove_keyboard = KBRemove()

            keyboard = KB(resize_keyboard=True, row_width=1)
            btn_1 = RB(text=buttons.main_menu)
            keyboard.row(btn_1, )

            await bot.delete_state(self.from_user.id, self.chat.id)
            await bot.send_message(self.chat.id, f"{text_of_messages.pg_14_DONE}", reply_markup=keyboard)
            index = await bot.send_message(GROUP_APPOINTMENTS,
                                           f"{status_apmnt}\n\n{eleks_patient}\n{text_to_user}",
                                           reply_markup=comands,
                                           parse_mode="HTML",
                                           )

            appointments = await sync_to_async(Appointments.objects.create)(
                first_name=patient_name.split(" ")[1],
                last_name=patient_name.split(" ")[0],
                middle_name="",
                operator_appointment=GROUP_APPOINTMENTS,
                appointment_address=schedule_booking_details['companyAddress'],
                appointment_time=aware_datetime,
                appointment_coments="Прохання видалити запис",
                appointment_specialist=schedule_booking_details['bookingName'],
                phone=phone_telega,
                index_message=index.id,
                appointment_for=patient_name,
                user=user
            )

            r.hset(f"user{self.from_user.id}", 'index_message_appointment', index.id)
            r.hset(f"user{self.from_user.id}", 'chat_uuid', appointments.id)


    @bot.message_handler(func=lambda msg: msg.text in {buttons.dashboard_schedule_cancel, })
    async def dashboard_schedules_cancel(self):
        user = await sync_to_async(UsersBot.objects.get)(from_user_id=self.from_user.id)
        if user.ban:
            message_id = await RedisStoreg().get_message_to_dellet(self.from_user.id)
            if message_id:
                await bot.delete_message(self.chat.id, message_id)
            else:
                logger.warning("Message identifier for deletion not found.")

            await bot.send_message(self.chat.id,
                                   text_of_messages.pg_1_2_ban)  # "Вибачте ваш акаунт було заблоковано Адміністрацією"
        else:
            edit_schedule_id = await RedisStoreg().get_user_detail(self.from_user.id, "edit_schedule_id")
            patient_name, patient_id, booking_id = edit_schedule_id.split("_")
            cancel_schedule_result = await sync_to_async(cancel_schedule)(booking_id)

            keyboard = KB(resize_keyboard=True, row_width=1)
            btn_1 = RB(text=buttons.previous_button_dashboard)
            btn_2 = RB(text=buttons.cancel)

            keyboard.row(btn_1, )
            keyboard.row(btn_2, )

            message_id = await RedisStoreg().get_message_to_dellet(self.from_user.id)
            if message_id:
                await bot.delete_message(self.chat.id, message_id)
            else:
                logger.warning("Message identifier for deletion not found.")

            if cancel_schedule_result:
                message_to_delete = await bot.send_message(self.chat.id,
                                       text_of_messages.text_dashboard_booking_cancel_true,
                                       reply_markup=keyboard, )
                await RedisStoreg().save_message_to_dellet(self.from_user.id, message_to_delete.id)
                return None
            else:
                if cancel_schedule_result[1] == "operator":

                    user_id = self.from_user.id

                    schedule_booking_details = json.loads(await RedisStoreg().get_user_detail(self.from_user.id, "schedule_booking_details"))[0]
                    r.hset(f"user{self.from_user.id}", 'status_appointment', "open")
                    r.hset(f"user{self.from_user.id}", 'status', "open")
                    r.hset(f'user{self.from_user.id}', 'types_of_reference', "appointment")
                    r.hset(f'user{self.from_user.id}', 'username',  self.from_user.username)

                    gather = data_gather.Gather_appointment()
                    eleks_data = data_gather.Eleks_data()
                    eleks_patient = await eleks_data.eleks_patient(user_id)
                    phone_telega = await  RedisStoreg().get_user_detail(self.from_user.id, "phone_telega")
                    status_apmnt = await gather.status(user_id)
                    text_to_user = await gather.to_group_cancel_booking(user_id, self.from_user.username, )
                    # Should be changed in order to have a connection with API
                    comands = await CreateButton().command_keyboard(user_id, )

                    naive_datetime = datetime.strptime(schedule_booking_details['scheduleStartTime'], "%Y-%m-%dT%H:%M:%S")
                    aware_datetime = timezone.make_aware(naive_datetime)

                    # remove_keyboard = KBRemove()

                    keyboard = KB(resize_keyboard=True, row_width=1)
                    btn_1 = RB(text=buttons.main_menu)
                    keyboard.row(btn_1, )

                    await bot.delete_state(self.from_user.id, self.chat.id)
                    await bot.send_message(self.chat.id, f"{text_of_messages.pg_14_DONE}", reply_markup=keyboard)
                    index = await bot.send_message(GROUP_APPOINTMENTS,
                                                   f"{status_apmnt}\n\n{eleks_patient}\n{text_to_user}",
                                                   reply_markup=comands,
                                                   parse_mode="HTML",
                                                   )

                    appointments = await sync_to_async(Appointments.objects.create)(
                        first_name=patient_name.split(" ")[1],
                        last_name=patient_name.split(" ")[0],
                        middle_name="",
                        operator_appointment=GROUP_APPOINTMENTS,
                        appointment_address=schedule_booking_details['companyAddress'],
                        appointment_time=aware_datetime,
                        appointment_coments="Прохання видалити запис",
                        appointment_specialist=schedule_booking_details['bookingName'],
                        phone=phone_telega,
                        index_message=index.id,
                        appointment_for=patient_name,
                        user=user
                    )

                    r.hset(f"user{self.from_user.id}", 'index_message_appointment', index.id)
                    r.hset(f"user{self.from_user.id}", 'chat_uuid', appointments.id)



                # message_to_delete = await bot.send_message(self.chat.id,
                #                                            text_of_messages.text_dashboard_booking_cancel_false,
                #                                            parse_mode="Markdown",
                #                                            reply_markup=keyboard, )

            # await RedisStoreg().save_message_to_dellet(self.from_user.id, message_to_delete.id)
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
