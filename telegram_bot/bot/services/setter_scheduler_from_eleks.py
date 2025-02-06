from datetime import datetime, timedelta
from telegram_bot.bot.services.message_scheduler import schedule_message
from telegram_bot.bot.services.data_gather import Gather
from loguru import logger
from telegram_bot.bot.buttons import surveys


async def parse_end_datetime(date_str: str) -> datetime:
    """
    Parses a date string in the format '07.02.2025 на час 12-14:00' and returns
    a naive datetime object representing the end time of the given interval.

    The returned datetime is created by combining the date part (in dd.mm.yyyy format)
    with the ending time (after the '-' in the time interval), and then formatting it
    into the ISO format 'YYYY-MM-DDTHH:MM:SS'.
    """
    # Split the input string into date part and time interval part using " на час " as the separator.
    parts = date_str.split(" на час ")
    if len(parts) != 2:
        raise ValueError("The input string is not in the expected format: 'dd.mm.yyyy на час HH-HH:MM'.")

    date_part = parts[0].strip()      # e.g., "07.02.2025"
    time_interval = parts[1].strip()  # e.g., "12-14:00"

    # Parse the date from the date part using the format 'dd.mm.yyyy'.
    date_obj = datetime.strptime(date_part, "%d.%m.%Y")

    # Split the time interval on '-' to extract the start and end times.
    time_parts = time_interval.split("-")
    if len(time_parts) != 2:
        raise ValueError("The time interval is not in the expected format: 'start-end'.")

    # We only need the ending time of the interval.
    end_time_str = time_parts[1].strip()  # e.g., "14:00"

    # Split the end time into hours and minutes.
    time_components = end_time_str.split(":")
    if len(time_components) != 2:
        raise ValueError("The end time is not in the expected format: 'HH:MM'.")

    end_hour = int(time_components[0])
    end_minute = int(time_components[1])

    # Build a new datetime string in ISO format: 'YYYY-MM-DDTHH:MM:SS'
    new_date_str = f"{date_obj.year:04d}-{date_obj.month:02d}-{date_obj.day:02d}T{end_hour:02d}:{end_minute:02d}:00"

    # Convert the new date string to a naive datetime object using strptime.
    naive_datetime = datetime.strptime(new_date_str, '%Y-%m-%dT%H:%M:%S')

    return naive_datetime

@logger.catch()
async def set_messages(scejuals, chat_id, user, new_patient=False):
    if new_patient:
        naive_datetime = await parse_end_datetime(scejuals["appointment_time"])
        survey_time = naive_datetime + timedelta(minutes=30)
        message_id_survey = f"{user}_survey"
        text_of_massage_survey = surveys[scejuals["appointment_address"]]
        await schedule_message(message_id_survey, chat_id, survey_time, user, text_of_massage_survey)
    else:
        for itims in scejuals:
            for name_n_id in itims:
                name, patient_id = name_n_id.split('_')
                data = itims[name_n_id]
                scheduleList = data['scheduleList']
                for i in scheduleList:
                    date_str = i['scheduleStartTime']
                    naive_datetime = datetime.strptime(date_str, '%Y-%m-%dT%H:%M:%S')

                    # Проверка: если дата начала в прошлом, сохранение пропускается
                    if naive_datetime < datetime.now():
                        logger.warning(f"Дата начала {naive_datetime} находится в прошлом, запись пропущена!")
                        continue

                    remind_time = naive_datetime - timedelta(hours=3)
                    survey_time = naive_datetime + timedelta(hours=2)
                    message_id_remind = f"{i['scheduleID']}_remind"
                    message_id_survey = f"{i['scheduleID']}_survey"
                    text_of_massage_remind, text_of_massage_survey = await Gather().get_remind_text(
                        i['scheduleStartTime'],
                        i['userLogin'],
                        i['venueID'],
                    )
                    await schedule_message(message_id_remind, chat_id, remind_time, user, text_of_massage_remind)
                    await schedule_message(message_id_survey, chat_id, survey_time, user, text_of_massage_survey)
