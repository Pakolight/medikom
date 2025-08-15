import json

from loguru import logger
import re
from datetime import datetime
from telegram_bot.bot.text_of_messages import (text_reminder, text_dashboard_booking_details,
                                               text_dashboard_booking_paymon_link, text_dashboard_booking_paymon_status_payed,
                                               text_dashboard_debt_links_header, text_dashboard_no_debt_found)

from telegram_bot.bot.link_to_user import GetLink
from telegram_bot.bot.redis_manager import RedisStoreg
from telegram_bot.bot.services.data_time_bot import DateTimeBot
from telegram_bot.bot.buttons import cabinets
from telegram_bot.bot.buttons import surveys
from telegram_bot.bot.services.utils import get_user_short_name
from telegram_bot.models import APIToken
from asgiref.sync import sync_to_async
from typing import Optional
from telegram_bot.bot.services.utils import get_payment_link_from_debt



class Gather():
    async def get_schedules_previous_text(self, schedule_list, debt_data:list, user_id:str):
        messages = []

        for specialist_data in schedule_list:
            for specialist_name, details in specialist_data.items():
                schedule_list = details.get('scheduleList', [])
                for schedule in schedule_list:
                    # Получаем данные
                    schedule_desc = schedule.get('scheduleDesc', 'Опис відсутній')
                    schedule_start_time = schedule.get('scheduleStartTime', '')
                    user_login = schedule.get('userLogin', 'Спеціаліст не вказаний')
                    venue_id = schedule.get('venueID', 0)
                    booking_id = schedule.get('scheduleID', )
                    paymon_link = await get_payment_link_from_debt(booking_id, debt_data, user_id)
                    # Форматируем дату
                    try:
                        data_time = DateTimeBot().chat_date_string(schedule_start_time)
                        current_time = datetime.now()
                        schedule_datetime = datetime.strptime(schedule_start_time, '%Y-%m-%dT%H:%M:%S')
                        if schedule_datetime > current_time:
                            continue
                    except ValueError:
                        formatted_date = "Дата некоректна"

                    # Получаем адрес
                    appointment_address = await Gather().get_key_by_value(int(venue_id), cabinets)

                    # Формируем сообщение
                    message = (
                            f"Консультація на {data_time} до спеціаліста {user_login}, за адресою: {appointment_address}.\n"
                            f"Опис: {schedule_desc}."
                            + (
                                "\n" + text_dashboard_booking_paymon_link.format(paymon_link=paymon_link)
                                if paymon_link
                                else ""
                            )
                    )
                    messages.append(message)

        return "\n\n".join(messages)


    def parse_date(self, creation_date):
        try:
            # Попробуем считать дату с миллисекундами
            return datetime.strptime(creation_date, "%Y-%m-%dT%H:%M:%S.%f").strftime("%d.%m.%Y")
        except ValueError:
            # Если миллисекунд нет, попробуем без них
            return datetime.strptime(creation_date, "%Y-%m-%dT%H:%M:%S").strftime("%d.%m.%Y")

    async def get_docs_text(self, data):
        messages = []

        def parse_date(date_str):
            # Удаляем миллисекунды, если есть
            if '.' in date_str:
                date_str = date_str.split('.')[0]
            return datetime.strptime(date_str, "%Y-%m-%dT%H:%M:%S")

        # Get document list and sort by creation date in descending order (newest first)
        document_list = data.get("documentList", [])
        sorted_documents = sorted(
            document_list,
            key=lambda x: parse_date(x.get('documentCreationDate')), reverse=True
        )

        for document in sorted_documents:
            # Получаем и форматируем дату
            creation_date = document.get("documentCreationDate")
            formatted_date = self.parse_date(creation_date) if creation_date else "Невідомо"

            # Информация о документе
            document_name = document.get("documentKindName", "Невідомий документ")
            specialist = document.get("documentUserLogin", "Невідомий спеціаліст")
            document_url = document.get("documentUrl", "Посилання відсутнє")

            # Укорочение ссылки
            # shortened_url = document_url.split("api/document")[0] + "api/document"
            shortened_url = document_url

            # Формирование строки
            message = (
                f"<b>{formatted_date}</b> {document_name}\n"
                f"<a href='{shortened_url}'>Завантажити</a>\n")
            messages.append(message)

        return "-----------------\n".join(messages)



    async def get_remind_text(self, schedule_start_time, spz_name, venue_id, ):
        start_time = DateTimeBot().chat_date_string(schedule_start_time)
        address = await self.get_key_by_value(int(venue_id), cabinets)
        text_message_remind = text_reminder.format(spz_name=spz_name, start_time=start_time, address=address)
        text_message_survey = surveys.get(address, "Дякуємо за візит! Будемо вдячні за ваш відгук.")
        return text_message_remind, text_message_survey

    async def get_booking_text(self, booking: dict, patient_name: str,  paymon_link: Optional[str] = None):
        start_time = DateTimeBot().chat_date_string(booking['scheduleStartTime'])
        address = booking['companyAddress']
        text_message = (
                text_dashboard_booking_details.format(
                    patient_name=patient_name,
                    spz_name=booking['userLogin'],
                    start_time=start_time,
                    address=address,
                    booking_name=booking['bookingName'],
                    booking_payment_value=booking['bookingServicePriceValue'],
                    paymon_link=paymon_link,
                )
                + (
                    text_dashboard_booking_paymon_link.format(paymon_link=paymon_link)
                    if paymon_link
                    else ""
                )
        )

        return text_message

    async def format_payment_links_message(self, payment_data):
        """
        Format payment links message according to the specified format.

        Args:
            payment_data: A list of dictionaries containing payment information.
                Each dictionary should have the following keys:
                - patient_name: The name of the patient
                - booking_name: The name of the booking
                - booking_date: The date of the booking
                - payment_link: The payment link

        Returns:
            A formatted message string.
        """
        if not payment_data:
            return text_dashboard_no_debt_found

        message = text_dashboard_debt_links_header

        for i, item in enumerate(payment_data, 1):
            patient_name = item.get('patient_name', 'Невідомий пацієнт')
            booking_name = item.get('booking_name', 'Невідома послуга')
            booking_date = item.get('booking_date', '')
            payment_link = item.get('payment_link', '')

            # Format the date if it's not empty
            if booking_date:
                try:
                    # Try to parse and format the date
                    date_obj = datetime.strptime(booking_date, '%Y-%m-%dT%H:%M:%S.%f')
                    booking_date = date_obj.strftime('%d.%m.%Y %H:%M')
                except ValueError:
                    try:
                        # Try without milliseconds
                        date_obj = datetime.strptime(booking_date, '%Y-%m-%dT%H:%M:%S')
                        booking_date = date_obj.strftime('%d.%m.%Y %H:%M')
                    except ValueError:
                        # Keep the original if parsing fails
                        pass

            message += f"\n\n{i}. {patient_name}\n{booking_name}\n{booking_date}\n"
            if payment_link:
                message += f"<a href='{payment_link}'>Оплатити</a>"
            else:
                message += "Посилання на оплату відсутнє"

        return message


    async def get_key_by_value(self, target_number, cabinets):
        for key, numbers in cabinets.items():
            if numbers and target_number in numbers:
                return key
        return None  # Возвращает None, если число не найдено
    @logger.catch
    async def get_slots_address(self, slots, cabinets):
        address_of_cabinet = []
        api_token = await sync_to_async(APIToken.objects.latest)("issued_at")
        spz_details = api_token.spz_details
        for name in slots:
            next_slot = next(iter(slots[name]), False)
            if isinstance(next_slot, dict):
                venue_id = next_slot['data']['venueID']
                address = await self.get_key_by_value(venue_id, cabinets)
                user_full_name = await sync_to_async(get_user_short_name)(spz_details, name)
                address_line = f"<b>{user_full_name} {next_slot['strTime']}</b>\n{address}\n"
                address_of_cabinet.append(address_line)
        return "-----------------\n".join(address_of_cabinet)

    @logger.catch
    async def get_dates(self, date_from_user):
            result = []
            for i in date_from_user:
                date = re.split("\W", i)
                if len(date[0]) > 2:
                    result.append(f"{date[0]}-{date[1]}-{date[2]}")
                else:
                    result.append(f"{date[2]}-{date[1]}-{date[0]}")
            return result


    @logger.catch
    async def status(self, status, operator, ):

        if status == "open":
            text = f"<b>‼️ПОТРЕБУЄ ОБРОБКИ‼️</b>"
            return text
        elif status == "take":
            text = f"⏳<b>В ОБРОБЦІ</b>⏳\n"
            return text

        elif status == "close" or status == "confirmed":
            text = f"✅<b>ЗАПИС СТВОРЕНО</b>✅\n"
            return text
        elif status == "rejected":
            text = f"❎<b>ЗАПИС НЕ ВІДБУВСЯ</b> ❎\n"
            return text
        elif status == "block":
            text = f"🤬🤬<b>ЗАБЛОКОВАНО</b>🤬🤬\n"
            return text
        else:
            logger.error("StatusErro")

    @logger.catch
    async def gather_data(self, details: dict,):
        user_id: str = details.get('user_id',)
        type_location = await RedisStoreg().get_user_detail(user_id, 'type_location')

        if type_location == "Auto":
            text = f"<b>Допомога потрібна {details.get('type_aid', '')}</b>\n\n" \
                   f"<b>Номер звернення:</b> {details.get('user_id', '')}\n" \
                   f"<b>Опис ситуації:</b> {details.get('discription', '')}\n\n" \
                   f"<b>Додаткові данні:</b>\n{details.get('short_list', '')}\n\n" \
                   f"<b>Номер телефону контактної особи:</b>  {details.get('phone', 'Не вказано')}\n\n" \
                   f"<b>Ваш номер телефону з Telegram:</b>  {details.get('phone_telega', '')}\n" \
                   f"_______________\n\n"
            return text

        else:
            text = f"Допомога потрібна <b>{details.get('type_aid', '')}</b>\n\n" \
                   f"<b>Номер звернення:</b> {details.get('user_id', '')}\n" \
                   f"<b>Опис ситуації:</b> {details.get('discription', '')}\n\n" \
                   f"<b>Адреса виклику:</b>\n" \
                   f"<b>Місто</b>  {details.get('city', '')}\n" \
                   f"<b>Вулиця</b>  {details.get('street', '')}\n" \
                   f"<b>Будинок</b>  {details.get('house', '')}\n" \
                   f"<b>Під'їзд</b>  {details.get('entrance', '')}\n" \
                   f"<b>Квартира</b>  {details.get('room', '')}\n" \
                   f"<b>Код від домофону</b>  {details.get('cod', '')}\n" \
                   f"<b>Номер телефону</b>  {details.get('phone', '')}\n\n"\
                   f"<b>Ваш номер телефону з Telegram:</b>  {details.get('phone_telega', '')}"
            return text

    @logger.catch
    async def gather_data_for_group(self, details: dict, status):

        card_patyent = f"{status}\n" \
                       f"Номер звернення: {details.get('user_id', '')}\n" \
                       f"<em>{details.get('status', '')}</em>\n\n" \
                       f"Допомога потрібна <b>{details.get('type_aid', '')}</b>\n\n" \
                       f"Опис ситуації: <b>{details.get('discription', '')}</b>\n\n" \
                       f"Адреса виклику:\n" \
                       f'Локация <a href="{details.get("location", "")}">ВІДКРИТИ</a>\n' \
                       f"Місто:   <b>{details.get('city', '')}</b>\n" \
                       f"Вулиця:  <b>{details.get('street', '')}</b>\n" \
                       f"Будинок:  <b>{details.get('house', '')}</b>\n" \
                       f"Під'їзд:  <b>{details.get('entrance', '')}</b>\n" \
                       f"Код від домофону:  <b>{details.get('cod', '')}</b>\n" \
                       f"<b>Додаткові данні:</b>  {details.get('short_list', '')}\n\n" \
                       f"<b>Telegram виклику:</b>  {details.get('username', '')}\n\n" \
                       f"<a href='{GetLink().create_link(details.get('phone_telega', ''), str(details.get('user_name', '')))}'>ТЕЛЕГРАМ ПАЦІЕНТА</a>\n\n"\
                       f"Номер телефону з Telegram {details.get('phone_telega', '')}\n\n" \
                       f"{'Номер телефону вказаний пацієнтом: ' + details['phone'] if details.get('phone') else ''}"\


        return card_patyent


class Gather_appointment():
    async def comands(self, status, id):
        if status == "open":
            text = f"\n/Take{id}\n\n/Block{id}\n"
            return text
        elif status == "take":

            text = f"Якщо запит підтвердився натисніть\n" \
                   f"/Close_TAK_{id}\n\n" \
                   f"Якщо запит хуліганського типу натисніть\n" \
                   f"/Block{id}\n"
            return text

        elif status == "close":
            text = f"\n/Block{id}\n"
            return text
        elif status == "block":
            text = f"\n/UNBlock{id}\n"
            return text
        else:
            logger.error("StatusErro")

    async def status(self, user_id, ):
        status = await RedisStoreg().get_user_detail(user_id, 'status_appointment')
        if status == "open":
            text = f"‼️<b>ПОТРЕБУЄ ОБРОБКИ</b>‼️"
            return text
        elif status == "take":
            text = f"⏳<b>В ОБРОБЦІ</b>⏳\n"
            return text

        elif status == "close":
            text = f"✅<b>ВИКОНАНО</b>✅\n"
            return text
        elif status == "added":
            text = f"✅<b>ДОДАНО ДО ELEKS</b>✅\n"
            return text
        elif status == "rejected":
            text = f"❎<b>ЗАПИС НЕ ВІДБУВСЯ</b> ❎\n"
            return text

        elif status == "block":
            text = f"🤬🤬<b>ЗАБЛОКОВАНО</b>🤬🤬\n"
            return text
        else:
            logger.error("StatusError")

    @logger.catch
    async def for_chack(self, user_id):
        user_details = await RedisStoreg().get_details_call(user_id)
        spz_name = user_details.get('spz_name', False)
        spz_line = f"{'<b>Імʼя спеціаліста:</b> ' + spz_name}\n\n" if spz_name else ""
        text = f"<b>Номер запису</b>: {user_id}\n\n" \
               f"<b>Ваше П.І.П:</b> {user_details.get('last_name', '')} {user_details.get('first_name', '')} {user_details.get('middle_name', '')}\n\n" \
               f"<b>Візит за адресою:</b> {user_details.get('appointment_address', '')}\n\n" \
               f"{spz_line if spz_name else ''}" \
               f"<b>На дату та час:</b> {user_details.get('appointment_time','')}\n\n" \
               f"<b>Тема звернення:</b>\n{user_details.get('appointment_coments','')}\n\n" \
               f"<b>Обраний фахівець:</b>\n{user_details.get('appointment_specialist', '')}\n\n" \
               f"<b>Номер телефону</b> {user_details.get('first_name', '')}:\n{user_details.get('phone_telega', '')}"

        return text


    async def to_group_cancel_booking(self, user_id, username=False, ):
        edit_schedule_id = await RedisStoreg().get_user_detail(user_id, "edit_schedule_id")
        patient_name, patient_id, booking_id = edit_schedule_id.split("_")
        username = f"@{username}" if username else 'Не вказано'
        booking_message = await RedisStoreg().get_user_detail(user_id, 'booking_message')
        text = (f"<b>Прохання відмінити запис {booking_id}</b>\n"
                f"<b>Деталі запису</b>:\n"
                f"{booking_message}\n_______________\n\n"
                f"Ім'я в телеграм: {username}\n")
        return text

    async def to_group_send_question(self, user_id, user_message, username=False,  ):
        edit_schedule_id = await RedisStoreg().get_user_detail(user_id, "edit_schedule_id")
        patient_name, patient_id, booking_id = edit_schedule_id.split("_")
        username = f"@{username}" if username else 'Не вказано'
        booking_message = await RedisStoreg().get_user_detail(user_id, 'booking_message')
        text = (f"<b>Питання від пацієнта:</b>\n\n"
                f"{user_message}\n\n"
                f"<b>Деталі запису</b>:\n"
                f"{booking_message}\n_______________\n\n"
                f"Ім'я в телеграм: {username}\n")
        return text

    async def to_group(self, user_id):
        user_details = await RedisStoreg().get_details_call(user_id)
        spz_name = user_details.get('spz_name',)
        spz_line = f"<b>Імʼя спеціаліста:</b> {spz_name}\n\n" if spz_name else ""

        text = f"<b>Номер запису</b>:{user_id}\n\n" \
               f"<b>Звернення створено:</b> {user_details.get('last_name', '')} {user_details.get('first_name', '')}"\
               f"{user_details.get('middle_name', '')}\n\n" \
               f"{spz_line}" \
               f"<b>До клініки за адресою:</b> {user_details.get('appointment_address', '')}\n" \
               f"<b>На дату та час:</b> {user_details.get('appointment_time','')}\n\n" \
               f"<b>Тема звернення</b>  {user_details.get('first_name', '')} написала що:\n {user_details.get('appointment_coments','')}\n\n" \
               f"<b>Обраний фахівець</b>  {user_details.get('appointment_specialist', '')}\n\n" \
               f"<b>Номер телефону {user_details.get('first_name','')}:</b>  {user_details.get('phone_telega', '')}\n" \
               f"_______________\n\n" \
               f"Ім'я в телеграм: @{str(user_details.get('username','Не вказано'))}\n"

        return text

class Gather_intervantion():

    async def comands(self, status, id):
        if status == "open":
            text = f"\n/take{id}\n\n/block{id}\n"
            return text

        elif status == "send":
            text = f"Якщо запит хуліганського типу натисніть\n/" \
                   f"block{id}\n"
            return text

        elif status == "take":
            text = f"Якщо запит потрібно передати Олені Олександрівні натисніть\n/SEND_{id}\n\n" \
                   f"Якщо запит підтвердився і не потребує втручання Олени Олександрівни натисніть\n/close_TAK_{id}\n\n" \
                   f"Якщо запит хуліганського типу натисніть\n/block{id}\n"
            return text

        elif status == "close":
            text = f"\n/block{id}\n"
            return text
        elif status == "block":
            text = f"\n/unblock{id}\n"
            return text
        else:
            logger.error("StatusErro")

    async def status(self, user_id, ):
        status = await RedisStoreg().get_user_detail(user_id, 'status_intervention')
        if status == "open":
            text = f"‼️<b>ПОТРЕБУЄ ОБРОБКИ</b>‼️"
            return text
        elif status == "take":
            text = f"⏳<b>В ОБРОБЦІ</b>⏳\n"
            return text
        elif status == "close":
            text = f"✅<b>ЗАПИС СТВОРЕНО</b>✅\n"
            return text
        elif status == "rejected":
            text = f"❎<b>ЗАПИС НЕ ВІДБУВСЯ</b> ❎\n"
            return text

        elif status == "block":
            text = f"🤬🤬<b>ЗАБЛОКОВАНО</b>🤬🤬\n"
            return text
        else:
            logger.error("StatusErro")

    async def for_chack(self, user_id):
        user_details = await RedisStoreg().get_details_call(user_id)
        text = f"<b>Номер запису</b>: {user_id}\n" \
               f"<b>Ваше П.І.П:</b> {user_details.get('intervention_last_name', '')} {user_details.get('intervention_first_name', '')} {user_details.get('intervention_middle_name', '')}\n\n" \
               f"<b>Ви описали ваш стан як:</b>\n{user_details.get('intervention_coments', '')}\n\n" \
               f"<b>Обраний напрямок:</b>\n{user_details.get('intervention_specialist','')}\n\n" \
               f"<b>Номер телефону</b> {user_details.get('phone_telega','')}"

        return text

    async def to_group(self, user_id):
        user_details = await RedisStoreg().get_details_call(user_id)
        intervention_coments =await RedisStoreg().get_user_detail(user_id, "intervention_coments")
        text = f"<b>Номер запису</b>: {user_id}\n" \
               f"<b>Консультація потрібна</b> {user_details.get('last_name', '')} {user_details.get('first_name', '')} {user_details.get('intervention_middle_name', '')}\n\n" \
               f"<b>Тема звернення</b>  {user_details.get('first_name', '')} написала що:\n {user_details.get('intervention_coments', '')}\n" \
               f"<b>Обраний напрямок</b>  {user_details.get('intervention_specialist', '')}\n\n" \
               f"<b>Номер телефону {user_details.get('first_name', '')}:</b>{user_details.get('phone_telega', '')}\n\n" \
               f"_______________\n" \
               f"Ім'я в телеграм: @{str(user_details.get('username','Не вказано'))}\n"

        return text


class Eleks_data():

    async def eleks_patient(self, user_id):
        data = await RedisStoreg().get_user_detail(user_id, 'choice_patient')
        age = await RedisStoreg().get_user_detail(user_id, 'age')
        if data != "":
            patient = json.loads(data)

            def convert_date(date_str):
                date_obj = datetime.strptime(date_str, "%Y-%m-%dT%H:%M:%S")
                return date_obj.strftime("%d.%m.%Y")

            text = f"<b>Допомога потрібна\n(Картка з ELEKS):</b>\n" \
                   f"<b>Імʼя</b>: {patient['patientName']}\n" \
                   f"<b>Вік пацієнта</b>: {age}\n" \
                   f"<b>Дата народження:</b> {convert_date(patient['patientBirthDate'])}\n\n"
            return text
        else:
            text = f"<b>Новий паціємт</b>\n" \
                   f"<b>За номером телефону, в ELEKS картку не знайдено</b>\n"
            return  text

class Gather_sended():
    async def comands(self, status, id):
        if status == "send":
            text = f"\n/TAke{id}\n\n/BLock{id}\n"
            return text

        elif status == "send_take":
            text = f"Якщо запит підтвердився натисніть\n/CLose_TAK_{id}\n\n" \
                   f"Якщо запит хуліганського типу натисніть\n/BLock{id}\n"
            return text

        elif status == "send_close":
            text = f"\n/BLock{id}\n"
            return text
        elif status == "block":
            text = f"\n/UNblock{id}\n"
            return text
        else:
            logger.error("StatusErro")

    async def status(self, status, operator, ):

        if status == "send":
            text = f"<b>‼️ПРЕРЕДАНО до Олени Олександрівни ‼️</b>"
            return text

        elif status == "send_take":
            text = f"<b>В ОБРОБЦІ</b>\n{operator}"
            return text

        elif status == "send_close":
            text = f"<b>✅ ВИКОНАНО ✅</b>\nоператор:{operator}"
            return text

        elif status == "rejected":
            text = f"✅ВІДХИЛЕНО ПАЦІЄНТОМ ✅\n"
            return text

        elif status == "block":
            text = f"🤬🤬 ЗАБЛОКОВАНО 🤬🤬\nоператор:{operator}"
            return text
        else:
            logger.error("StatusErro")

    async def for_chack(self,
                        first_name,
                        last_name,
                        appointment_coments,
                        doctor_appointment,
                        appointment_phone,
                        middle_name,
                        id
                        ):
        check = lambda x, b: x if x != None else b

        text = f"<b>Номер запису</b>: {id}\n" \
               f"<b>Ваше П.І.П:</b> {check(last_name, '')} {first_name} {middle_name}\n\n" \
               f"<b>Ви описали ваш стан як:</b>\n{appointment_coments}\n" \
               f"<b>Обраний напрямок:</b>\n{doctor_appointment}\n\n" \
               f"<b>Номер телефону</b> {first_name}:\n{appointment_phone}"

        return text

    async def to_group(self,
                       first_name,
                       last_name,
                       appointment_coments,
                       doctor_appointment,
                       appointment_phone,
                       username,
                       middle_name,
                       id
                       ):

        check = lambda x, b: x if x != None else b

        text = f"<b>Номер запису</b>: {id}\n" \
               f"<b>Консультація потрібна</b> {check(last_name, '')} {first_name} {middle_name}\n\n" \
               f"<b>Тема звернення</b>  {first_name} написала що:\n {appointment_coments}\n" \
               f"<b>Обраний напрямок</b>  {doctor_appointment}\n\n" \
               f"<b>Номер телефону {first_name}:</b>  {appointment_phone}\n\n" \
               f"_______________\n" \
               f"Ім'я в телеграм: @{username}\n"

        return text
