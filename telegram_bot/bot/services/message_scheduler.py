from telegram_bot.models import ScheduledMessage
from asgiref.sync import sync_to_async
from loguru import logger

@sync_to_async
def schedule_message(message_id, chat_id, send_time, user, message_text, ):
    try:
        scheduled_message = ScheduledMessage.objects.update_or_create(
            message_id=message_id,
            chat_id=chat_id,
            send_time=send_time,
            message_text=message_text,
            user=user
        )
        return scheduled_message
    except Exception as e:
        logger.error(f" The scheduled message already exist {e}")
