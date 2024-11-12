import requests
import redis

from datetime import datetime, timedelta
from telegram_bot.bot.services.elecs_utils.conaction import get_api_token
from loguru import logger
from Medikom.settings import DEBUG
import environ
from telegram_bot.bot.services.data_time_bot import DateTimeBot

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
        next_slot = next(iter_slot)
        if next_slot['data']["venueID"] in venue_id:
            if next_slot['data']['userLogin'] not in available_slots:
                available_slots[next_slot['data']['userLogin']] = [{"strTime":next_slot["strTime"], "data": next_slot['data']}]
    return available_slots


def get_available_slots(service_id,
                        date_time_str,
                        user_id,
                        increment_count_day = 0):
    # Получаем access_token и login
    access_token, login = get_api_token()
    if not access_token or not login:
        logger.error("Ошибка авторизации")
        print("Ошибка авторизации")
        return None

    # Парсим входную дату и время
    try:
        logger.info(date_time_str)
        date_part, time_part = date_time_str.split(" на час ")
        date = datetime.strptime(date_part.strip(), "%d.%m.%Y")
        time_range = time_part.strip()
        start_time_str, end_time_str = time_range.split("-")

        # Функция для парсинга времени в разных форматах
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
    except ValueError as e:
        logger.error(f"Неверный формат даты или времени: {e}")
        return None

    # Комбинируем дату и время
    start_datetime = datetime.combine(date.date(), start_time)
    end_datetime = datetime.combine(date.date(), end_time)

    # Рассчитываем DayCount (количество дней от текущей даты до нужной даты)
    current_date = datetime.now()
    delta_days = (date.date() - current_date.date()).days
    counter_day_count_change = 1
    if delta_days < 0:
        logger.error("Указана прошедшая дата")
        return None

    # Устанавливаем DayCount с запасом
    day_count = delta_days

    # Формируем запрос к API
    url = 'https://portal-doctor.eleks.com/api/run'
    headers = {
        'Content-Type': 'application/json',
        'Authorization': f'Bearer {access_token}'
    }
    logger.info(f"ID service{service_id} day_count{day_count}")

    # !!!!!!!Some issue with API day_count should be increased by 2 days
    payload = {
        "name": "spzIBFreeSeanceDetails",
        "params": [
            {"name": "ServiceID", "value": str(service_id)},
            {"name": "DayCount", "value": str(day_count + 2 + increment_count_day)},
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
        logger.error("Некорректный ответ от API")
        return None
    if len(data['freeSeanceDetails']) == 0:
        r.hset(f"user{user_id}", 'exact_date', 'False')
        day_count = delta_days + 1
        if increment_count_day < 7:
            r.hset(f"user{user_id}", 'exact_day', "False")
            get_available_slots(service_id, date_time_str, user_id, (increment_count_day + 1))

        # counter_day_count_change =+ 1
        logger.error("None free slots")
        return None
    # else:
    #     logger.error("no free slots for the week after your date")

    slots = data['freeSeanceDetails']

    # Фильтруем слоты по нужной дате и времени
    available_slots = {}
    available_slots_on_day = {}
    available_slots_at_diff_address = {}

    for slot in slots:
        slot_start_time = datetime.strptime(slot['timeTableStartTime'], "%Y-%m-%dT%H:%M:%S")
        slot_end_time = datetime.strptime(slot['timeTableEndTime'], "%Y-%m-%dT%H:%M:%S")

        # Проверяем, что слот в нужную дату
        if slot_start_time.date() == date.date():
            specialist_name = slot['userLogin']
            if specialist_name not in available_slots_on_day:
                available_slots_on_day[specialist_name] = []
            available_slots_on_day[specialist_name].append(
                {"strTime": slot_start_time.strftime("%Y-%m-%dT%H:%M:%S"),
                 'data': slot
                 }
            )
            # Проверяем, что слот в нужном временном диапазоне
            if start_datetime.time() <= slot_start_time.time() < end_datetime.time():

                slot_time_str = date_for_button = DateTimeBot().chat_date_string(
                    slot_start_time.strftime("%Y-%m-%dT%H:%M:%S")
                )

                # Накопление слотов для специалиста
                if specialist_name not in available_slots:
                    available_slots[specialist_name] = []
                available_slots[specialist_name].append({"strTime": slot_time_str, "data": slot})

    logger.info(f"{available_slots}")
    logger.info(f"{available_slots_on_day}")
    if increment_count_day < 7 and len(available_slots) == 0 and len(available_slots_on_day) == 0:
        r.hset(f"user{user_id}", 'exact_day', "False")
        get_available_slots(service_id, date_time_str, user_id, (increment_count_day + 1))


    return available_slots
