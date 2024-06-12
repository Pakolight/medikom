from django.shortcuts import render
from telegram_bot.models import Appointments, AidCalls, Intervention, UsersBot
from loguru import logger
import json

def index(request):
    return render(request, './chats.html')

def chat(request):

    def get_records_based_on_model_type(model_type, id):
        if model_type == "appointment":
            return Appointments.objects.get(id=id)
        elif model_type == "intervention":
            return Appointments.objects.get(id=id)
        elif model_type == "aid":
            return AidCalls.objects.get(id=id)


    model_type = request.GET.get('model', None)
    index_message = request.GET.get('index', None)

    records = get_records_based_on_model_type(model_type, index_message)
    context = {"user": records}


    return render(request, './chats.html', context)  # replace 'your_template.html' with your actual template name

