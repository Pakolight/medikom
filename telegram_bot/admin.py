from django.contrib import admin
from telegram_bot.models import *

# Register your models here.
from rest_framework.authtoken.admin import TokenAdmin

TokenAdmin.raw_id_fields = ['user']

admin.site.register(Appointments)
admin.site.register(AidCalls)
admin.site.register(Intervention)
admin.site.register(UsersBot)