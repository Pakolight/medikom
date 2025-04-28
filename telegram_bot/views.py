from django.shortcuts import render
from telegram_bot.models import Appointments, AidCalls, Intervention, UsersBot
from datetime import datetime
from telegram_bot.bot.services.elecs_utils.eleks_pay_service import pay_services
from loguru import logger
import json

def index(request):
    return render(request, './chats.html')

def indexReact(request):
    return render(request, './indexReact.html')

def success(request, id):
    # Используем параметр id
    context = {'id': id}
    order_id, amount = id.split("-")
    print(order_id, amount.replace("_", "."))
    amount_float = float(amount.replace("_", "."))
    pay_services([(order_id, amount_float)], "test payment" )
    return render(request, 'succes.html')

def chat(request):

    def get_records_based_on_model_type(model_type, id):
        if model_type == "appointment":
            return Appointments.objects.get(id=id)
        elif model_type == "intervention":
            return Appointments.objects.get(id=id)
        elif model_type == "aid":
            return AidCalls.objects.get(id=id)




    model_type = request.GET.get('model', None)
    id = request.GET.get('id', None)

    records = get_records_based_on_model_type(model_type, id)

    def get_content(records):
        chat = records.chat
        chat_list = [{"sender": k.split('\n')[0], "timestamp": k.split('\n')[1], "message": v} for k, v in chat.items()]
        chat_list.sort(key=lambda x: datetime.strptime(x["timestamp"], "%d-%m-%Y %H:%M:%S"))
        return chat_list


    context = {"user": records, "chats": get_content(records)}


    return render(request, './chats.html', context)

