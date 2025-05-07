import json

from telebot.asyncio_handler_backends import State, StatesGroup, ContinueHandling
from loguru import logger
import redis
from asgiref.sync import sync_to_async
from telegram_bot.bot.services.get_gift import get_random_gif

import telegram_bot.bot.text_of_messages as text_of_messages
import telegram_bot.bot.buttons as buttons
import telegram_bot.bot.services.data_gather as data_gather
from telegram_bot.bot.services.get_last_user_card import get_latest_record
from telegram_bot.bot.keyboards_manager import CreateButton
from telegram_bot.bot.redis_manager import RedisStoreg
from telegram_bot.bot.buttons import all_buttons, description
from telegram_bot.models import UsersBot, Appointments, AidCalls, Intervention

from telebot.types import ReplyKeyboardMarkup as KB
from telebot.types import ReplyKeyboardRemove as KBRemove
from telebot.types import KeyboardButton as RB
from telebot.asyncio_helper import ApiTelegramException

from datetime import datetime
from Medikom.settings import DEBUG
from Medikom.settings import GROUP_HOSPITALIZATION, GROUP_APPOINTMENTS, GROUP_AID_CALL, GROUP_INTERVENTION

from telegram_bot.bot.services.setter_scheduler_from_eleks import set_messages
from telegram_bot.bot.services.elecs_utils.eleks_schedules import (get_patient_schedule,
                                                                   create_appointment)
from telegram_bot.bot.services.easypay.create_order import create_order
from telegram_bot.bot.services.elecs_utils.eleks_schedules import get_schedule_booking_details

import environ


env = environ.Env()

if DEBUG:
    redis_url = "redis://localhost:6379"
else:
    redis_url = env("REDIS_URL", default="redis://localhost:6379")

r = redis.from_url(redis_url, )



class MyStates(StatesGroup):
    operator_in_chat = State()
    user_in_chat = State()
    user_is_waiting = State()



def setup(bot):
    async def save_to_db(corent_model, user_id, option, data=False):
        chat_uuid = await RedisStoreg().get_user_detail(user_id, "chat_uuid")
        user = await sync_to_async(corent_model.objects.get)(id=int(chat_uuid))
        data_for_save = await RedisStoreg().get_user_detail(user_id, option)
        setattr(user, option, data_for_save)
        await sync_to_async(user.save)()

    @bot.callback_query_handler(func=lambda call: True)
    @logger.catch
    async def callback_query(call):
        logger.debug(f"Data from kybord dataTime is {call.data}")
        data = json.loads(call.data)

        user_id = data['user_id']
        user = await sync_to_async(UsersBot.objects.get)(from_user_id=user_id)
        types_of_reference = await RedisStoreg().get_user_detail(user_id, 'types_of_reference')

        if data.get('button') == 'аccept':
            if types_of_reference == "aid":
                gather = data_gather.Gather()
                r.hset(f'user{user_id}', 'status_coll', 'take')
                r.hset(f'user{user_id}', 'status', 'take')
                r.hset(f"user{user_id}", 'operator', f'@{call.from_user.username}')
                await save_to_db(AidCalls, user_id, "status", )
                massage_user = await RedisStoreg().get_user_detail(user_id, "index_message")
                status = await gather.status(await RedisStoreg().get_user_detail(user_id, "status_coll"),
                                             await RedisStoreg().get_user_detail(user_id, "operator"))
                card_user = await gather.gather_data_for_group(await RedisStoreg().get_details_call(user_id,), status)
                comands = await CreateButton().command_keyboard(user_id, )
                r.hset(f"user{user_id}", 'html_text', f"{status}\n\n{card_user}")

                await bot.edit_message_text(chat_id=call.message.chat.id, message_id=massage_user, text=f"{card_user}",
                                            parse_mode="HTML", reply_markup=comands)
            elif types_of_reference == "appointment":
                gather = data_gather.Gather_appointment()
                r.hset(f'user{user_id}', 'status_appointment', 'take')
                r.hset(f'user{user_id}', 'status', 'take')
                r.hset(f"user{user_id}", 'operator_appointment', f'@{call.from_user.username}')
                r.hset(f"user{user_id}", 'html_text', call.message.html_text)
                await save_to_db(Appointments, user_id, "status", )
                massage_user = await RedisStoreg().get_user_detail(user_id, "index_message_appointment")
                edit_schedule_id = await RedisStoreg().get_user_detail(user_id, "edit_schedule_id")
                eleks_data = data_gather.Eleks_data()
                eleks_patient = await eleks_data.eleks_patient(user_id)

                status = await gather.status(user_id)
                if edit_schedule_id:
                    card_user = await gather.to_group_cancel_booking(user_id)
                else:
                    card_user =  await gather.to_group(user_id)
                comands = await CreateButton().command_keyboard(user_id)
                await bot.edit_message_text(chat_id=call.message.chat.id, message_id=massage_user,
                                            text=f"{status}\n{eleks_patient}\n\n{card_user}",
                                            parse_mode="HTML", reply_markup=comands)
            elif types_of_reference == "intervention":
                gather = data_gather.Gather_intervantion()
                r.hset(f'user{user_id}', 'status_intervention', 'take')
                r.hset(f'user{user_id}', 'status', 'take')
                r.hset(f"user{user_id}", 'operator_intervention', f'@{call.from_user.username}')
                r.hset(f"user{user_id}", 'html_text', call.message.html_text)
                await save_to_db(Intervention, user_id, "status", )

                massage_user = await RedisStoreg().get_user_detail(user_id, "index_message_appointment")
                status = await gather.status(user_id)
                card_user = await gather.to_group(user_id)
                comands = await CreateButton().command_keyboard(user_id, )

                await bot.edit_message_text(chat_id=call.message.chat.id, message_id=massage_user,
                                            text=f"{status}\n{card_user}",
                                            parse_mode="HTML", reply_markup=comands)
            else:
                logger.error(f"wrong types_of_reference: {types_of_reference}")
        elif data.get('button') == 'confirmed':
            if types_of_reference == "aid":
                gather = data_gather.Gather()
                r.hset(f'user{user_id}', 'status_coll', 'close')
                r.hset(f'user{user_id}', 'status', 'confirmed')
                r.hset(f"user{user_id}", 'operator', f'@{call.from_user.username}')
                await save_to_db(AidCalls, user_id, "status", )

                massage_user = await RedisStoreg().get_user_detail(user_id, "index_message")
                status = await gather.status(await RedisStoreg().get_user_detail(user_id, "status_coll"),
                                             await RedisStoreg().get_user_detail(user_id, "operator"))
                card_user = (call.message.html_text).replace("⏳<b>В ОБРОБЦІ</b>⏳\n\n", "")
                comands = await CreateButton().command_keyboard(user_id, )
                await bot.delete_state(int(user_id), int(user_id))
                keyboard = KB(resize_keyboard=True, row_width=1)
                btn_1 = RB(text=buttons.main_menu)
                keyboard.row(btn_1, )

                await bot.send_message(int(user_id), f"<b>{text_of_messages.text_admin_13}</b>",
                                       parse_mode="HTML",
                                       reply_markup=keyboard)
                await bot.edit_message_text(chat_id=call.message.chat.id, message_id=massage_user, text=f"{status}\n{card_user}",
                                            parse_mode="HTML", reply_markup=comands)
            elif types_of_reference == "appointment":
                gather = data_gather.Gather_appointment()
                r.hset(f'user{user_id}', 'status_appointment', 'close')
                r.hset(f'user{user_id}', 'status', 'confirmed')
                r.hset(f"user{user_id}", 'operator_appointment', f'@{call.from_user.username}')
                await save_to_db(Appointments, user_id, "status", )

                massage_user = await RedisStoreg().get_user_detail(user_id, "index_message_appointment")
                status = await gather.status(user_id)
                card_user = (call.message.html_text).replace("⏳<b>В ОБРОБЦІ</b>⏳\n\n", "")
                comands = await CreateButton().command_keyboard(user_id, )

                await bot.delete_state(int(user_id), int(user_id))
                keyboard = KB(resize_keyboard=True, row_width=1)
                btn_1 = RB(text=buttons.main_menu)
                keyboard.row(btn_1, )
                user_detail = await RedisStoreg().get_user_detail(user_id, "patients")
                if user_detail:
                    appointment_time = await RedisStoreg().get_user_detail(user_id, "appointment_time")
                    appointment_address = await RedisStoreg().get_user_detail(user_id, "appointment_address")
                    schedules = {"appointment_time": appointment_time, "appointment_address": appointment_address}
                    await set_messages(schedules, int(user_id), user, True)

                await bot.send_message(int(user_id), f"<b>{text_of_messages.text_admin_13}</b>",
                                       parse_mode="HTML",
                                       reply_markup=keyboard)
                await bot.edit_message_text(chat_id=call.message.chat.id, message_id=massage_user,
                                            text=f"{status}\n{card_user}",
                                            parse_mode="HTML", reply_markup=comands)
                # await bot.send_animation(chat_id=call.message.chat.id, animation=get_random_gif())
            elif types_of_reference == "intervention":
                gather = data_gather.Gather_intervantion()
                r.hset(f'user{user_id}', 'status_intervention', 'close')
                r.hset(f'user{user_id}', 'status', "confirmed")
                r.hset(f"user{user_id}", 'operator_intervention', f'@{call.from_user.username}')
                await save_to_db(Intervention, user_id, "status", )

                massage_user = await RedisStoreg().get_user_detail(user_id, "index_message_appointment")
                status = await gather.status(user_id)
                card_user = (call.message.html_text).replace("⏳<b>В ОБРОБЦІ</b>⏳\n\n", "")
                comands = await CreateButton().command_keyboard(user_id, )
                await bot.delete_state(int(user_id), int(user_id))
                keyboard = KB(resize_keyboard=True, row_width=1)
                btn_1 = RB(text=buttons.main_menu)
                keyboard.row(btn_1, )




                await bot.send_message(int(user_id), f"<b>{text_of_messages.text_admin_13}</b>",
                                       parse_mode="HTML",
                                       reply_markup=keyboard)
                await bot.edit_message_text(chat_id=call.message.chat.id, message_id=massage_user,
                                            text=f"{status}\n{card_user}",
                                            parse_mode="HTML", reply_markup=comands)

        elif data.get('button') == "add":
            if types_of_reference == "appointment":
                gather = data_gather.Gather_appointment()
                r.hset(f'user{user_id}', 'status_appointment', 'added')
                r.hset(f'user{user_id}', 'status', 'confirmed')
                r.hset(f"user{user_id}", 'operator_appointment', f'@{call.from_user.username}')
                await save_to_db(Appointments, user_id, "status", )

                massage_user = await RedisStoreg().get_user_detail(user_id, "index_message_appointment")
                status = await gather.status(user_id)
                comands = await CreateButton().command_keyboard(user_id, )

                user_detail = await RedisStoreg().get_user_detail(user_id, "patients")
                if user_detail:
                    patients = json.loads(user_detail)

                    # Making an appointment
                    service_id = await RedisStoreg().get_user_detail(user_id, 'service_id')
                    patient_id = json.loads(await RedisStoreg().get_user_detail(user_id, 'choice_patient'))['patientID']

                    register = await RedisStoreg().get_user_detail(user_id,'timeTableStartTime')
                    slot_data = await RedisStoreg().get_user_detail(user_id,register)
                    if slot_data != '':
                        logger.debug(slot_data)
                        # register
                        doctor_login, start_time, venue_id = slot_data.split('_') #it is posible to add end_time param
                        schedule_result = await sync_to_async(create_appointment)(patient_id, service_id, venue_id, doctor_login, start_time)
                        schedule_details = await sync_to_async(get_schedule_booking_details)(schedule_result['output'][0]["scheduleID"])
                        logger.debug(schedule_details)
                        schedule_id = schedule_details['scheduleBooking'][0]['scheduleID']
                        service_price = schedule_details['scheduleBooking'][0]['bookingServicePriceRate']
                        payment_description = (
                            f"П:{patients[0]['patientName']};"
                            f"DR:{patients[0]['patientBirthDate']};"
                            f"TS:{schedule_details['scheduleBooking'][0]['scheduleStartTime']};"
                            f"SVC:{schedule_details['scheduleBooking'][0]['bookingName']};"
                            f"PR:{int(schedule_details['scheduleBooking'][0]['bookingServicePriceRate'] * 100)};"
                            f"BOT:TG"
                        )
                        # The method is closed till decision to implement it

                        # pay_link = await sync_to_async(create_order)(str(schedule_id), service_price, payment_description, )
                        # await bot.send_message(int(user_id), f'<a href="{pay_link}">Сплатити консультацію</a>"',
                        #                        parse_mode="HTML",)

                    schedules = await sync_to_async(get_patient_schedule)(patients)
                    await set_messages(schedules, int(user_id), user)
                else:
                    appointment_time = await RedisStoreg().get_user_detail(user_id, "appointment_time")
                    appointment_address = await RedisStoreg().get_user_detail(user_id, "appointment_address")
                    schedules = {"appointment_time": appointment_time, "appointment_address": appointment_address}

                    await set_messages(schedules, int(user_id), user, True)

                await bot.edit_message_text(chat_id=call.message.chat.id, message_id=massage_user,
                                            text=f"{status}\n{call.message.html_text}",
                                            parse_mode="HTML", reply_markup=comands)

        elif data.get('button') == 'rejected':
            if types_of_reference == "aid":
                gather = data_gather.Gather()
                r.hset(f'user{user_id}', 'status_coll', 'rejected')
                r.hset(f'user{user_id}', 'status', "rejected")
                r.hset(f"user{user_id}", 'operator', f'@{call.from_user.username}')
                await save_to_db(AidCalls, user_id, "status", )

                massage_user = await RedisStoreg().get_user_detail(user_id, "index_message")

                status = await gather.status(await RedisStoreg().get_user_detail(user_id, "status_coll"),
                                             await RedisStoreg().get_user_detail(user_id, "operator"))
                card_user = (call.message.html_text).replace("⏳<b>В ОБРОБЦІ</b>⏳\n\n", "")
                comands = await CreateButton().command_keyboard(user_id, )
                await bot.delete_state(int(user_id), int(user_id))
                keyboard = KB(resize_keyboard=True, row_width=1)
                btn_1 = RB(text=buttons.main_menu)
                keyboard.row(btn_1, )

                await bot.send_message(int(user_id), f"<b>{text_of_messages.text_admin_13}</b>",
                                       parse_mode="HTML",
                                       reply_markup=keyboard)
                await bot.edit_message_text(chat_id=call.message.chat.id, message_id=massage_user, text=f"{status}\n{card_user}",
                                            parse_mode="HTML", reply_markup=comands)
            elif types_of_reference == "appointment":
                gather = data_gather.Gather_appointment()
                r.hset(f'user{user_id}', 'status_appointment', 'rejected')
                r.hset(f'user{user_id}', 'status', "rejected")
                r.hset(f"user{user_id}", 'operator_appointment', f'@{call.from_user.username}')
                await save_to_db(Appointments, user_id, "status", )


                massage_user = await RedisStoreg().get_user_detail(user_id, "index_message_appointment")
                status = await gather.status(user_id)
                card_user = (call.message.html_text).replace("⏳<b>В ОБРОБЦІ</b>⏳\n\n", "")
                comands = await CreateButton().command_keyboard(user_id, )

                await bot.delete_state(int(user_id), int(user_id))
                keyboard = KB(resize_keyboard=True, row_width=1)
                btn_1 = RB(text=buttons.main_menu)
                keyboard.row(btn_1, )

                await bot.send_message(int(user_id), f"<b>{text_of_messages.text_admin_13}</b>",
                                       parse_mode="HTML",
                                       reply_markup=keyboard)
                await bot.edit_message_text(chat_id=call.message.chat.id, message_id=massage_user,
                                            text=f"{status}\n{card_user}",
                                            parse_mode="HTML", reply_markup=comands)
            elif types_of_reference == "intervention":
                gather = data_gather.Gather_intervantion()
                r.hset(f'user{user_id}', 'status_intervention', 'rejected')
                r.hset(f'user{user_id}', 'status', "rejected")
                r.hset(f"user{user_id}", 'operator_intervention', f'@{call.from_user.username}')
                await save_to_db(Intervention, user_id, "status", )

                massage_user = await RedisStoreg().get_user_detail(user_id, "index_message_appointment")
                status = await gather.status(user_id)
                card_user = (call.message.html_text).replace("⏳<b>В ОБРОБЦІ</b>⏳\n\n", "")
                comands = await CreateButton().command_keyboard(user_id, )
                await bot.delete_state(int(user_id), int(user_id))
                keyboard = KB(resize_keyboard=True, row_width=1)
                btn_1 = RB(text=buttons.main_menu)
                keyboard.row(btn_1, )

                await bot.send_message(int(user_id), f"<b>{text_of_messages.text_admin_13}</b>",
                                       parse_mode="HTML",
                                       reply_markup=keyboard)
                await bot.edit_message_text(chat_id=call.message.chat.id, message_id=massage_user,
                                            text=f"{status}\n{card_user}",
                                            parse_mode="HTML", reply_markup=comands)
        elif data.get('button') == 'block':
            if types_of_reference == "aid":
                gather = data_gather.Gather()
                massage_user = await RedisStoreg().get_user_detail(user_id, "index_message")
                user.ban = True
                user.ban_id = int(massage_user)
                await sync_to_async(user.save)()

                r.hset(f'user{user_id}', 'status_coll', 'block')
                r.hset(f'user{user_id}', 'status', 'block')
                r.hset(f"user{user_id}", 'operator', f'@{call.from_user.username}')
                await save_to_db(AidCalls, user_id, "status", )

                status = await gather.status(await RedisStoreg().get_user_detail(user_id, "status_coll"),
                                             await RedisStoreg().get_user_detail(user_id, "operator"))
                card_user = await gather.gather_data_for_group(await RedisStoreg().get_details_call(user_id, ), status)
                comands = await CreateButton().command_keyboard(user_id, )

                await bot.edit_message_text(chat_id=call.message.chat.id, message_id=massage_user, text=f"{card_user}",
                                            parse_mode="HTML", reply_markup=comands)
            elif types_of_reference == "appointment":

                massage_user = await RedisStoreg().get_user_detail(user_id, "index_message_appointment")
                user.ban = True
                user.ban_id = int(massage_user)
                await sync_to_async(user.save)()
                gather = data_gather.Gather_appointment()

                r.hset(f'user{user_id}', 'status_appointment', 'block')
                r.hset(f'user{user_id}', 'status', 'block')
                r.hset(f"user{user_id}", 'operator_appointment', f'@{call.from_user.username}')
                await save_to_db(Appointments, user_id, "status", )

                status = await gather.status(user_id)
                card_user = await gather.to_group(user_id)
                comands = await CreateButton().command_keyboard(user_id, )
                eleks_data = data_gather.Eleks_data()
                eleks_patient = await eleks_data.eleks_patient(user_id)

                await bot.edit_message_text(chat_id=call.message.chat.id, message_id=massage_user,
                                            text=f"{status}\n{eleks_patient}\n\n{card_user}",
                                            parse_mode="HTML", reply_markup=comands)
            elif types_of_reference == "intervention":
                massage_user = await RedisStoreg().get_user_detail(user_id, "index_message_appointment")
                user.ban = True
                user.ban_id = int(massage_user)
                await sync_to_async(user.save)()
                gather = data_gather.Gather_intervantion()

                r.hset(f'user{user_id}', 'status_intervention', 'block')
                r.hset(f'user{user_id}', 'status', 'block')
                r.hset(f"user{user_id}", 'operator_intervention', f'@{call.from_user.username}')
                await save_to_db(Intervention, user_id, "status", )

                status = await gather.status(user_id)
                card_user = await gather.to_group(user_id)
                comands = await CreateButton().command_keyboard(user_id, )

                await bot.edit_message_text(chat_id=call.message.chat.id, message_id=massage_user,
                                            text=f"{status}\n{card_user}",
                                            parse_mode="HTML", reply_markup=comands)
        elif data.get('button') == 'unlok':
            if types_of_reference == "aid":
                gather = data_gather.Gather()
                massage_user = user.ban_id
                user.ban = False
                await sync_to_async(user.save)()

                r.hset(f'user{user_id}', 'status_coll', 'open')
                r.hset(f'user{user_id}', 'status', 'take')

                r.hset(f"user{user_id}", 'operator', f'@{call.from_user.username}')
                await save_to_db(AidCalls, user_id, "status", )


                status = await gather.status(await RedisStoreg().get_user_detail(user_id, "status_coll"),
                                             await RedisStoreg().get_user_detail(user_id, "operator"))
                card_user = await gather.gather_data_for_group(await RedisStoreg().get_details_call(user_id, ), status)
                comands = await CreateButton().command_keyboard(user_id, )

                await bot.edit_message_text(chat_id=call.message.chat.id, message_id=massage_user, text=f"{card_user}",
                                            parse_mode="HTML", reply_markup=comands)
            elif types_of_reference == "appointment":
                massage_user = user.ban_id
                user.ban = False
                await sync_to_async(user.save)()
                gather = data_gather.Gather_appointment()

                r.hset(f'user{user_id}', 'status_appointment', 'open')
                r.hset(f'user{user_id}', 'status', 'take')
                r.hset(f"user{user_id}", 'operator_appointment', f'@{call.from_user.username}')
                await save_to_db(Appointments, user_id, "status", )

                status = await gather.status(user_id)
                card_user = await gather.to_group(user_id)
                comands = await CreateButton().command_keyboard(user_id, )
                eleks_data = data_gather.Eleks_data()
                eleks_patient = await eleks_data.eleks_patient(user_id)


                await bot.edit_message_text(chat_id=call.message.chat.id, message_id=massage_user,
                                            text=f"{status}\n{eleks_patient}\n\n{card_user}",
                                            parse_mode="HTML", reply_markup=comands)
            elif types_of_reference == "intervention":
                massage_user = user.ban_id
                user.ban = False
                await sync_to_async(user.save)()
                gather = data_gather.Gather_intervantion()

                r.hset(f'user{user_id}', 'status_intervention', 'open')
                r.hset(f'user{user_id}', 'status', 'take')
                r.hset(f"user{user_id}", 'operator_intervention', f'@{call.from_user.username}')
                await save_to_db(Appointments, user_id, "status", )

                status = await gather.status(user_id)
                card_user = await gather.to_group(user_id)
                comands = await CreateButton().command_keyboard(user_id, )

                await bot.edit_message_text(chat_id=call.message.chat.id, message_id=massage_user,
                                            text=f"{status}\n{card_user}",
                                            parse_mode="HTML", reply_markup=comands)
        elif data.get('button') == "in_chat":
            r.hset(f"user{user_id}", 'open_operator_chat_id', call.message.chat.id)
            r.hset(f"user{call.from_user.id}", 'open_user_chat_id', user_id)
            r.hset(f"user{call.from_user.id}", 'message_id', call.message.message_id)
            remove_keyboard = KBRemove()
            await bot.set_state(call.from_user.id, MyStates.operator_in_chat, chat_id=call.message.chat.id, )
            await bot.send_message(call.message.chat.id,
                                   text_of_messages.text_admin_8,
                                   reply_markup=remove_keyboard,
                                   parse_mode="HTML")
        elif data.get('button') == "forward":
            massage_user = await RedisStoreg().get_user_detail(user_id, "index_message_appointment")
            comands = await CreateButton().command_keyboard(user_id, )

            await bot.send_message(GROUP_HOSPITALIZATION, call.message.html_text, parse_mode="HTML")
            await bot.edit_message_text(chat_id=call.message.chat.id, message_id=massage_user,
                                        text=f"⬆️ПЕРЕСЛАНО⬆️\n\n{call.message.html_text}",
                                        parse_mode="HTML", reply_markup=comands)


    async def save_chat(open_user_chat_id, sender, message, latest_record):
        chat = {}
        chat_db = latest_record[0].chat
        now = datetime.now()
        date_time_str = now.strftime("%d-%m-%Y %H:%M:%S")
        new_massage = {f"{sender}\n{date_time_str}": message}
        if chat_db:
            chat = chat_db
            chat.update(new_massage)
        else:
            chat = new_massage
        # await save_to_db(latest_record[2], open_user_chat_id, "chat", chat)
        latest_record[0].chat = chat
        await sync_to_async(latest_record[0].save)()
        return chat
    @bot.message_handler(state=MyStates.operator_in_chat, content_types=['text','photo', 'video', 'document', 'audio', 'voice', 'sticker'])
    @logger.catch
    async def operator_in_chat(self):
        open_user_chat_id = int(await RedisStoreg().get_user_detail(self.from_user.id, 'open_user_chat_id'))
        latest_record = await get_latest_record(open_user_chat_id)
        await bot.delete_state(self.from_user.id, self.chat.id)
        await bot.delete_state(int(open_user_chat_id), str(open_user_chat_id))

        if self.content_type == 'text':
            await bot.send_message(open_user_chat_id, self.text)
            await save_chat(open_user_chat_id, "Оператор", self.text, latest_record)
        elif self.content_type == 'photo':
            file_id = self.photo[-1].file_id
            file_info = await bot.get_file(file_id)
            file_url = f'https://api.telegram.org/file/bot{bot.token}/{file_info.file_path}'
            await bot.send_photo(open_user_chat_id, file_id, caption=self.caption)
            await save_chat(open_user_chat_id, "Оператор", file_url, latest_record)
        elif self.content_type == 'video':
            file_id = self.video.file_id
            file_info = await bot.get_file(file_id)
            file_url = f'https://api.telegram.org/file/bot{bot.token}/{file_info.file_path}'
            await save_chat(open_user_chat_id, "Оператор", file_url, latest_record)
            await bot.send_video(open_user_chat_id, file_id, caption=self.caption )
        elif self.content_type == 'document':
            file_id = self.document.file_id
            file_info = await bot.get_file(file_id)
            file_url = f'https://api.telegram.org/file/bot{bot.token}/{file_info.file_path}'
            await save_chat(open_user_chat_id, "Оператор", file_url, latest_record)
            await bot.send_document(open_user_chat_id, file_id, caption=self.caption, )
        elif self.content_type == 'audio':
            file_id = self.audio.file_id
            file_info = await bot.get_file(file_id)
            file_url = f'https://api.telegram.org/file/bot{bot.token}/{file_info.file_path}'
            await save_chat(open_user_chat_id, "Оператор", file_url, latest_record)
            await bot.send_audio(open_user_chat_id, file_id, caption=self.caption, )
        elif self.content_type == 'voice':
            file_id = self.voice.file_id
            file_info = await bot.get_file(file_id)
            file_url = f'https://api.telegram.org/file/bot{bot.token}/{file_info.file_path}'
            await save_chat(open_user_chat_id, "Оператор", file_url, latest_record)
            await bot.send_voice(open_user_chat_id, file_id, )
        elif self.content_type == 'sticker':
            file_id = self.sticker.file_id
            file_info = await bot.get_file(file_id)
            file_url = f'https://api.telegram.org/file/bot{bot.token}/{file_info.file_path}'
            await save_chat(open_user_chat_id, "Оператор", file_url, latest_record)
            await bot.send_sticker(open_user_chat_id, file_id, )
        else:
            await bot.send_message(open_user_chat_id, f"Unsupported message type: {self.content_type}")

    @bot.message_handler(state=MyStates.user_in_chat, content_types=["text", 'photo', 'video', 'document', 'audio', 'voice', 'sticker'])
    @logger.catch
    async def user_in_chat(self):
        latest_record = await get_latest_record(self.from_user.id)
        open_operator_chat_id = await RedisStoreg().get_user_detail(self.from_user.id, 'open_operator_chat_id')
        try:
            message_to_delete = await RedisStoreg().get_message_to_dellet(self.from_user.id)
            await bot.delete_message(open_operator_chat_id, int(message_to_delete))
        except ApiTelegramException as e:
            pass
        if open_operator_chat_id:
            try:
                message_to_delete = await RedisStoreg().get_message_to_dellet(self.from_user.id)
                await bot.delete_message(open_operator_chat_id, int(message_to_delete))
            except ApiTelegramException as e:
                pass
        # saving new message and geting cat for edit maessage

        #
        # message_to_delete = await bot.send_message(chat_id=open_operator_chat_id,
        #                        text=text_of_messages.text_admin_15,
        #                        reply_to_message_id=str(latest_record[0].index_message), reply_markup=comands_chat)

        user_id = self.from_user.id
        gather = data_gather.Gather_appointment()
        status_apmnt = await gather.status(user_id)
        text_to_user = await gather.to_group(user_id)
        comands = await CreateButton().command_keyboard(user_id, )
        eleks_data = data_gather.Eleks_data()
        eleks_patient = await eleks_data.eleks_patient(user_id)
        message_to_delete = await bot.send_message(open_operator_chat_id, f"{status_apmnt}\n{eleks_patient}\n\n{text_to_user}",
                                       reply_markup=comands,
                                       parse_mode="HTML",
                                       )

        await RedisStoreg().save_message_to_dellet(self.from_user.id, message_to_delete.id)

        if self.content_type == 'text':
            await bot.forward_message(open_operator_chat_id, self.chat.id, self.message_id)
            await save_chat(self.chat.id, self.from_user.username, self.text, latest_record)

        elif self.content_type == 'photo':
            file_id = self.photo[-1].file_id
            file_info = await bot.get_file(file_id)
            file_url = f'https://api.telegram.org/file/bot{bot.token}/{file_info.file_path}'
            await bot.send_photo(open_operator_chat_id, file_id, caption=self.caption,
                                 reply_to_message_id=message_to_delete.id)
            await save_chat(self.chat.id, self.from_user.username, file_url, latest_record)

        elif self.content_type == 'video':
            file_id = self.video.file_id
            file_info = await bot.get_file(file_id)
            file_url = f'https://api.telegram.org/file/bot{bot.token}/{file_info.file_path}'
            await save_chat(self.chat.id, self.from_user.username, file_url, latest_record)
            await bot.send_video(open_operator_chat_id, file_id, caption=self.caption,
                                 reply_to_message_id=message_to_delete.id)

        elif self.content_type == 'document':
            file_id = self.document.file_id
            file_info = await bot.get_file(file_id)
            file_url = f'https://api.telegram.org/file/bot{bot.token}/{file_info.file_path}'
            await save_chat(self.chat.id, self.from_user.username, file_url, latest_record)
            await bot.send_document(open_operator_chat_id, file_id, caption=self.caption,
                                    reply_to_message_id=message_to_delete.id)
        elif self.content_type == 'audio':
            file_id = self.audio.file_id
            file_info = await bot.get_file(file_id)
            file_url = f'https://api.telegram.org/file/bot{bot.token}/{file_info.file_path}'
            await save_chat(self.chat.id, self.from_user.username, file_url, latest_record)
            await bot.send_audio(open_operator_chat_id, file_id, caption=self.caption,
                                 reply_to_message_id=message_to_delete.id)
        elif self.content_type == 'voice':
            file_id = self.voice.file_id
            file_info = await bot.get_file(file_id)
            file_url = f'https://api.telegram.org/file/bot{bot.token}/{file_info.file_path}'
            await save_chat(self.chat.id, self.from_user.username, file_url, latest_record)
            await bot.send_voice(open_operator_chat_id, file_id, reply_to_message_id=message_to_delete.id)
        elif self.content_type == 'sticker':
            file_id = self.sticker.file_id
            file_info = await bot.get_file(file_id)
            file_url = f'https://api.telegram.org/file/bot{bot.token}/{file_info.file_path}'
            await save_chat(self.chat.id, self.from_user.username, file_url, latest_record)
            await bot.send_sticker(open_operator_chat_id, file_id,
                                   reply_to_message_id=message_to_delete.id)
        else:
            await bot.send_message(open_operator_chat_id, f"Unsupported message type: {self.content_type}")




    @bot.message_handler(func=lambda msg: msg.text not in all_buttons )
    @bot.message_handler(content_types=['photo', 'video', 'document', 'audio', 'voice', 'sticker'])
    async def contact_with_operator(self):
        chat = {"intervention": int(GROUP_INTERVENTION), "appointment": int(GROUP_APPOINTMENTS), "aidcall": int(GROUP_AID_CALL)}
        state = await bot.get_state(self.from_user.id, self.chat.id)
        if self.chat.id in chat.values():
            return ContinueHandling()
        if state is None:
            latest_record = await get_latest_record(self.from_user.id)
            if latest_record:
                chat = {"intervention": GROUP_INTERVENTION, "appointment": GROUP_APPOINTMENTS, "aidcall": GROUP_AID_CALL}
                r.hset(f"user{self.from_user.id}", 'open_operator_chat_id', chat[f"{latest_record[1]}"])
                r.hset(f"user{self.from_user.id}", 'open_user_chat_id', self.from_user.id)
                r.hset(f"user{self.from_user.id}", 'message_id', latest_record[0].index_message)
                await bot.set_state(self.chat.id, MyStates.user_in_chat, chat_id=self.chat.id)
                await user_in_chat(self)
        else:
            return ContinueHandling()
        # else:
        #     await bot.delete_message(self.chat.id, "")

