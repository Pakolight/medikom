from datetime import datetime, timedelta
from telegram_bot.bot.services.message_scheduler import schedule_message
from telegram_bot.bot.services.data_gather import Gather
from loguru import logger






@logger.catch()
async def set_messages(scejuals, chat_id, user):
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
