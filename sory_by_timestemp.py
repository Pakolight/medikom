import os
import django
import json
from datetime import datetime
from loguru import logger

# Установите переменную окружения для настроек Django
os.environ.setdefault('DJANGO_SETTINGS_MODULE', 'Medikom.settings')
django.setup()

from telegram_bot.models import Appointments

def sort():
    appointments = Appointments.objects.all()
    for appointment in appointments:
        if appointment.chat:
            # Если appointment.chat является строкой, преобразуем её в словарь
            if isinstance(appointment.chat, str):
                try:
                    appointment.chat = json.loads(appointment.chat)
                except json.JSONDecodeError:
                    logger.error(f"Failed to decode JSON for appointment ID {appointment.id}")
                    continue

            for sender, message in appointment.chat.items():
                timestamp = sender.split("\n")[1]
                sender_name = sender.split("\n")[0]
                logger.info(f"{sender_name}: {timestamp}")
                chat_list = [{"sender": k.split('\n')[0], "timestamp": k.split('\n')[1], "message": v} for k, v in appointment.chat.items()]
                chat_list.sort(key=lambda x: datetime.strptime(x["timestamp"], "%Y-%m-%d %H:%M:%S"))  # Изменен формат даты

                # Преобразование обратно в словарь
                sorted_chat = {f"{entry['sender']}\n{entry['timestamp']}": entry["message"] for entry in chat_list}
                appointment.chat.clear()
                appointment.chat.update(sorted_chat)
                appointment.save()

sort()
