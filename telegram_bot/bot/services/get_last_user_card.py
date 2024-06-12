from django.db.models import Max
from asgiref.sync import sync_to_async
from telegram_bot.models import Appointments, AidCalls, Intervention, UsersBot

@sync_to_async
def get_latest_record(from_user_id):
    try:
        user = UsersBot.objects.get(from_user_id=from_user_id)

        latest_appointment = Appointments.objects.filter(user=user).aggregate(Max('created_at'))['created_at__max']
        latest_aidcall = AidCalls.objects.filter(user=user).aggregate(Max('created_at'))['created_at__max']
        latest_intervention = Intervention.objects.filter(user=user).aggregate(Max('created_at'))['created_at__max']

        latest_times = {
            'appointment': latest_appointment,
            'aidcall': latest_aidcall,
            'intervention': latest_intervention
        }
        try:
            latest_time = max(filter(None, latest_times.values()))
        except ValueError:
            return False


        if latest_time == latest_appointment:
            return Appointments.objects.filter(user=user, created_at=latest_time).first(), "appointment", Appointments
        elif latest_time == latest_aidcall:
            return AidCalls.objects.filter(user=user, created_at=latest_time).first(), "aidcall", AidCalls
        elif latest_time == latest_intervention:
            return Intervention.objects.filter(user=user, created_at=latest_time).first(), "intervention", Intervention
        else:
            return None
    except UsersBot.DoesNotExist:
        return None

# Пример использования
# latest_record = await get_latest_record('some_user_id')
