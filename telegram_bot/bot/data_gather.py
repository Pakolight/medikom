
from loguru import logger
import re

from link_to_user import GetLink
from redis_manager import RedisStoreg

class Gather():
    @logger.catch
    async def dethar_raport(self, db_list, filter_tupe):
        if type(db_list) is list:
            try:
                count = 1
                result = ""
                for i in db_list:
                    data_db = f"{i['time_str']}"
                    data_time = re.split("(:\d{2}\.)|:\d{2}\+", data_db, maxsplit=1)
                    type_appeal = i['type_appeal']
                    if type_appeal == "appointment":
                        type_appeal = "Запис до на прийом"
                    elif type_appeal == "aid":
                        type_appeal = "Невідкладна допомога"
                    elif type_appeal == "intervantion":
                        type_appeal = "Оперативне втручання"
                    else:
                        type_appeal = "ПЕРЕДАНО Олені Олександрівні"

                    text = f"{count}.\n" \
                           f"Дата звернення: {data_time[0]}\n" \
                           f"Розділ: {type_appeal}\n" \
                           f"Telegram пацієнта: @{i['user_name']}\n " \
                           f"Імя: {i['last_name']} {i['first_name']}\n" \
                           f"Номер телефону: {i['phone']}\n" \
                           f"Текст звернення: {i['coments']}\n" \
                           f"Час обробки запиту: {i['duration']}\n" \
                           f"<a href='{GetLink().create_link(i['phone'], str(i['user_name']))}'>НАДІСЛАТИ ПОВІДОМЛЕННЯ</a>\n"\
                           f"______________________\n"
                    count += 1
                    result = result + text
                return result + f'\nВсього запитів оброблено {count -1} шт.'
            except TypeError:
                return "Натисніть 'Готово'"
        elif type(db_list) is dict:
            type_re = re.split("_", filter_tupe)[0]
            try:
                amount_TAK = len(db_list.get("TAK"))
                amount_HI = len(db_list.get("HI"))
                amount_SEND_TAK = len(db_list.get("SEND_TAK"))
                amount_SEND_HI = len(db_list.get("SEND_HI"))
                chepter = ""
                if type_re == 'aid':
                    chepter = 'Невідкладна допомога'
                elif type_re == "intervantion":
                    chepter = 'Оперативне втручання'
                else:
                    chepter = 'Запис на прийом'


                return f'\t\t\t<b>Всього запитів за розділом "{chepter}": ' \
                       f'{amount_TAK + amount_HI + amount_SEND_TAK + amount_SEND_HI}</b> \n\n' \
                       f'Всього підтверджених запитів: <b>{amount_TAK + amount_SEND_TAK }</b>\n' \
                       f'Всього НЕ підтверджених запитів: <b>{amount_HI + amount_SEND_HI}</b>\n\n' \
                       f'\t\t<b>З них були передані до\n\t\tОлени Олександрівни</b>\n\n' \
                       f'Всього пересланих запитів: <b>{amount_SEND_TAK + amount_SEND_HI}</b>\n' \
                       f'Підтверджених запитів: <b>{amount_SEND_TAK}</b>\n' \
                       f'НЕ Підтверджених запитів: <b>{amount_SEND_HI}</b>\n'
            except TypeError:
                amount_TAK = len(db_list.get("TAK"))
                amount_HI = len(db_list.get("HI"))
                chepter = ""
                if type_re == 'aid':
                    chepter = 'Невідкладна допомога'
                elif type_re == "intervantion":
                    chepter = 'Оперативне втручання'
                else:
                    chepter = 'Запис на прийом'

                return f'\t\t\t<b>Всього запитів за розділом "{chepter}": ' \
                       f'{amount_TAK + amount_HI }</b> \n\n' \
                       f'Всього підтверджених запитів: <b>{amount_TAK }</b>\n' \
                       f'Всього НЕ підтверджених запитів: <b>{amount_HI }</b>\n\n' \


        else:
            pass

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

        elif status == "close":
            text = f"✅ ВИКОНАНО ✅\n"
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
                       f"Місто   <b>{details.get('city', '')}</b>\n" \
                       f"Вулиця  <b>{details.get('street', '')}</b>\n" \
                       f"Будинок  <b>{details.get('house', '')}</b>\n" \
                       f"Під'їзд  <b>{details.get('entrance', '')}</b>\n" \
                       f"Код від домофону  <b>{details.get('cod', '')}</b>\n\n" \
                       f"<b>Додаткові данні:</b>  {details.get('short_list', '')}\n\n" \
                       f"Telegram виклику\n @{details.get('user_name', '')}\n\n" \
                       f"Номер телефону з Telegram {details.get('phone_telega', '')}\n\n" \
                       f"Номер телефону вказаний пацієнтом {details.get('phone', '')}\n\n" \
                       f"<b>Команди для опрацювання:</b>\n\n" \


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
        logger.info(f"status from redis {status}")
        if status == "open":
            text = f"‼️<b>ПОТРЕБУЄ ОБРОБКИ</b>‼️"
            return text
        elif status == "take":
            text = f"⏳<b>В ОБРОБЦІ</b>⏳\n"
            return text

        elif status == "close":
            text = f"✅<b>ВИКОНАНО</b> ✅\n"
            return text

        elif status == "block":
            text = f"🤬🤬<b>ЗАБЛОКОВАНО</b>🤬🤬\n"
            return text
        else:
            logger.error("StatusErro")

    @logger.catch
    async def for_chack(self, user_id):
        user_details = await RedisStoreg().get_details_call(user_id)
        text = f"<b>Номер запису</b>: {user_id}\n\n" \
               f"<b>Ваше П.І.П:</b> {user_details.get('last_name', '')} {user_details.get('first_name', '')} {user_details.get('middle_name', '')}\n\n" \
               f"<b>Тип консультації</b>: {user_details.get('type_appointment', '')}\n\n" \
               f"<b>Візит за адресою:</b> {user_details.get('appointment_address', '')}\n\n" \
               f"<b>На дату та час:</b> {user_details.get('appointment_time','')}\n\n" \
               f"<b>Тема звернення:</b>\n{user_details.get('appointment_coments','')}\n\n" \
               f"<b>Обраний фахівець:</b>\n{user_details.get('appointment_specialist', '')}\n\n" \
               f"<b>Номер телефону</b> {user_details.get('first_name', '')}:\n{user_details.get('phone_telega', '')}"

        return text

    async def to_group(self, user_id):
        user_details = await RedisStoreg().get_details_call(user_id)
        text = f"<b>Номер запису</b>: {user_id}\n" \
               f"<b>Консультація потрібна</b> {user_details.get('last_name', '')} {user_details.get('first_name', '')}"\
               f"{user_details.get('middle_name', '')}\n\n" \
               f"<b>До клініки за адресою:</b> {user_details.get('appointment_address', '')}\n" \
               f"<b>На дату та час:</b> {user_details.get('appointment_time','')}\n\n" \
               f"<b>Тема звернення</b>  {user_details.get('first_name', '')} написала що:\n {user_details.get('appointment_coments','')}\n\n" \
               f"<b>Обраний фахівець</b>  {user_details.get('appointment_specialist', '')}\n\n" \
               f"<b>Номер телефону {user_details.get('first_name','')}:</b>  {user_details.get('phone_telega', '')}\n" \
               f"_______________\n\n" \
               f"<a href='{GetLink().create_link(user_details.get('phone_telega',''), str(user_details.get('username','')))}'>НАДІСЛАТИ ПОВІДОМЛЕННЯ</a>\n"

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

        logger.info(f"status from redis {status}")
        if status == "open":
            text = f"‼️<b>ПОТРЕБУЄ ОБРОБКИ</b>‼️"
            return text
        elif status == "take":
            text = f"⏳<b>В ОБРОБЦІ</b>⏳\n"
            return text

        elif status == "close":
            text = f"✅<b>ПРЕРЕДАНО</b> ✅\n"
            return text

        elif status == "block":
            text = f"🤬🤬<b>ЗАБЛОКОВАНО</b>🤬🤬\n"
            return text
        else:
            logger.error("StatusErro")

    async def for_chack(self, user_id):
        user_details = await RedisStoreg().get_details_call(user_id)
        logger.debug(f"Intervention details {user_details}")
        text = f"<b>Номер запису</b>: {user_id}\n" \
               f"<b>Ваше П.І.П:</b> {user_details.get('intervention_last_name', '')} {user_details.get('intervention_first_name', '')} {user_details.get('intervention_middle_name', '')}\n\n" \
               f"<b>Ви описали ваш стан як:</b>\n{user_details.get('intervention_coments', '')}\n\n" \
               f"<b>Обраний напрямок:</b>\n{user_details.get('intervention_specialist','')}\n\n" \
               f"<b>Номер телефону</b> {user_details.get('intervention_first_name', '')}:\n{user_details.get('phone_telega','')}"

        return text

    async def to_group(self, user_id):
        user_details = await RedisStoreg().get_details_call(user_id)
        text = f"<b>Номер запису</b>: {user_id}\n" \
               f"<b>Консультація потрібна</b> {user_details.get('intervention_last_name', '')} {user_details.get('intervention_first_name', '')} {user_details.get('intervention_middle_name', '')}\n\n" \
               f"<b>Тема звернення</b>  {user_details.get('intervention_first_name', '')} написала що:\n {user_details.get('intervantion_coments', '')}\n" \
               f"<b>Обраний напрямок</b>  {user_details.get('intervention_specialist', '')}\n\n" \
               f"<b>Номер телефону {user_details.get('intervention_first_name', '')}:</b>{user_details.get('phone_telega', '')}\n\n" \
               f"_______________\n" \
               f"<a href='{GetLink().create_link(user_details.get('phone_telega', ''), str(user_details.get('username', '')))}'>НАДІСЛАТИ ПОВІДОМЛЕННЯ</a>\n"

        return text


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
               f"<a href='{GetLink().create_link(appointment_phone, str(username))}'>НАДІСЛАТИ ПОВІДОМЛЕННЯ</a>\n"

        return text

