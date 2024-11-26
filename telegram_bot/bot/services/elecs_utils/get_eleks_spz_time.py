import requests
import redis

from datetime import datetime, timedelta
from telegram_bot.bot.services.elecs_utils.conaction import get_api_token
from loguru import logger
from Medikom.settings import DEBUG
import environ
from telegram_bot.bot.services.data_time_bot import DateTimeBot
import telegram_bot.bot.text_of_messages as text_of_messages


env = environ.Env()

if DEBUG:
    redis_url = "redis://localhost:6379"
else:
    redis_url = env("REDIS_URL", default="redis://localhost:6379")

r = redis.from_url(redis_url, )
def sort_slots_by_venue_id(slots, venue_id):
    available_slots = {}
    for slot in slots:
        iter_slot = iter(slots[slot])
        next_slot = next(iter_slot, False)
        if next_slot and next_slot['data']["venueID"] in venue_id:
            if next_slot['data']['userLogin'] not in available_slots:
                available_slots[next_slot['data']['userLogin']] = [{"strTime":next_slot["strTime"], "data": next_slot['data']}]
    if len(available_slots) > 0:
        return  {**available_slots, "msg": f""}
    else:
        return {**slots, "msg": f"{text_of_messages.text_eleks_3_venue_slots}"}


def pars_date(date_time_str):
    date_part, time_part = date_time_str.split(" на час ")
    date = datetime.strptime(date_part.strip(), "%d.%m.%Y")
    time_range = time_part.strip()
    start_time_str, end_time_str = time_range.split("-")

    def parse_time(time_str):
        time_formats = ["%H:%M", "%H"]
        for fmt in time_formats:
            try:
                return datetime.strptime(time_str.strip(), fmt).time()
            except ValueError:
                continue
        raise ValueError(f"Неверный формат времени: {time_str}")

    start_time = parse_time(start_time_str)
    end_time = parse_time(end_time_str)
    current_date = datetime.now()
    delta_days = (date.date() - current_date.date()).days
    return [start_time, end_time, delta_days, date, ]

def get_slots(access_token, service_id, day_count, login):
    url = 'https://portal-doctor.eleks.com/api/run'
    headers = {
        'Content-Type': 'application/json',
        'Authorization': f'Bearer {access_token}'
    }

    # !!!!!!!Some issue with API day_count should be increased by 2 days
    payload = {
        "name": "spzIBFreeSeanceDetails",
        "params": [
            {"name": "ServiceID", "value": str(service_id)},
            {"name": "DayCount", "value": str(day_count)},
            {"name": "Login", "value": login}
        ],
        "installationId": "79f87d43-fd6a-4008-b1e8-ac48305bbbba"
    }

    # Отправляем запрос к API

    try:
        response = requests.post(url, headers=headers, json=payload)
        response.raise_for_status()
    except requests.exceptions.RequestException as e:
        print("Ошибка при запросе к API:", e)
        logger.error("Указана прошедшая дата")
        return None

    data = response.json()

    if 'freeSeanceDetails' not in data:
        logger.error(f"Некорректный ответ от API ")
        return None
    if len(data['freeSeanceDetails']) == 0:
        return False

    slots = data['freeSeanceDetails']
    return slots
def get_free_dates(access_token, service_id, day_count, login, installation_id):
    url = 'https://portal-doctor.eleks.com/api/run'
    headers = {
        'Content-Type': 'application/json',
        'Authorization': f'Bearer {access_token}'
    }

    # !!!!!!!Some issue with API day_count should be increased by 2 days
    payload = {
        "name": "spzIBFreeDateDetails",
        "params": [
            {"name": "ServiceID", "value": str(service_id)},
            {"name": "DayCount", "value": str(day_count)},
            {"name": "Login", "value": login}
        ],
        "installationId": installation_id
    }

    # Отправляем запрос к API

    try:
        response = requests.post(url, headers=headers, json=payload)
        response.raise_for_status()
    except requests.exceptions.RequestException as e:
        print("Ошибка при запросе к API:", e)
        logger.error("Указана прошедшая дата")
        return None

    data = response.json()

    if 'userFreeDateList' not in data:
        logger.error(f"Некорректный ответ от API ")
        return None
    if len(data['userFreeDateList']) == 0:
        return False

    slots = data['userFreeDateList']
    return slots

def get_available_slots(service_id,
                        date_time_str,
                        ):
    counter_day_count_change = 1

    # Получаем access_token и login
    access_token, login, installation_id = get_api_token()
    if not access_token or not login:
        logger.error("Ошибка авторизации")
        print("Ошибка авторизации")
        return None

    start_time, end_time, delta_days, date, = pars_date(date_time_str)
    day_count = delta_days + 10

    # Формируем запрос к API

    slots = get_slots(access_token, service_id, day_count, login)


    def check_slots(increment = 0):
        available_slots = {}
        available_slots_on_day = {}
        target_date = date.date() + timedelta(days=increment)
        if slots:
            for slot in slots:
                    slot_start_time = datetime.strptime(slot['timeTableStartTime'], "%Y-%m-%dT%H:%M:%S")
                    slot_end_time = datetime.strptime(slot['timeTableEndTime'], "%Y-%m-%dT%H:%M:%S")

                    if slot_start_time.date() == target_date :
                        specialist_name = slot['userLogin']
                        if specialist_name not in available_slots_on_day:
                            available_slots_on_day[specialist_name] = []
                        available_slots_on_day[specialist_name].append(
                            {"strTime": slot_start_time.strftime("%Y-%m-%dT%H:%M:%S"),
                             'data': slot,
                             }
                        )
                        if increment <= 1 and start_time <= slot_start_time.time() < end_time:

                            slot_time_str = date_for_button = DateTimeBot().chat_date_string(
                                slot_start_time.strftime("%Y-%m-%dT%H:%M:%S")
                            )
                            # Накопление слотов для специалиста
                            if specialist_name not in available_slots:
                                available_slots[specialist_name] = []
                            available_slots[specialist_name].append({"strTime": slot_time_str, "data": slot})
        elif not slots and increment == 0:
            check_slots(increment=7)
        elif not slots and increment != 0:
            logger.debug(f'This is slots: {slots}')
            free_dates = get_free_dates(access_token, service_id, day_count, login, installation_id)
            patient_time = DateTimeBot().chat_date_string(
                start_time.strftime("%Y-%m-%dT%H:%M:%S")
            )
            if free_dates:
                for free_date in free_dates:
                    free_date_day = datetime.strptime(free_date['timeTableDate'], "%Y-%m-%dT%H:%M:%S")
                    if free_date_day.date() == target_date:
                        specialist_name = free_date['userLogin']
                        if specialist_name not in available_slots_on_day:
                            available_slots_on_day[specialist_name] = []
                        available_slots_on_day[specialist_name].append(
                            {"strTime": patient_time,
                             'data': free_date,
                             }
                        )

            logger.info(free_dates)


        logger.info(f"{available_slots}")
        logger.info(f"{available_slots_on_day}")
        if increment == 0:
            if len(available_slots) != 0:
                return {**available_slots, 'msg': ""}
            else:
                check_slots(increment=7)

        elif increment != 0 and len(available_slots_on_day) != 0:
            return {**available_slots_on_day, 'msg': f"{text_of_messages.text_eleks_2_days_slots}"}
        else:
            return None

    return check_slots()


