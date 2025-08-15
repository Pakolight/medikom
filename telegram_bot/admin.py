from django.contrib import admin
from telegram_bot.models import *
from rest_framework.authtoken.admin import TokenAdmin
from django.utils.translation import gettext_lazy as _

class SerchCalls(admin.ModelAdmin):
    search_fields = ['last_name', 'first_name', "status", "phone"]
    list_filter = (
        ('created_at', admin.DateFieldListFilter),
    )
class SerchUsers(admin.ModelAdmin):
    search_fields = ['last_name', 'first_name', "username", "from_user_id"]

class SerchPayments(admin.ModelAdmin):
    search_fields = ['order_id', 'status', 'transaction_id']
    list_filter = (
        ('created_at', admin.DateFieldListFilter),
        ('payment_date', admin.DateFieldListFilter),
        'status',
    )
    list_display = ['order_id', 'status', 'amount', 'payment_date', 'transaction_id']


TokenAdmin.raw_id_fields = ['user']

admin.site.register(Appointments, SerchCalls)
admin.site.register(AidCalls, SerchCalls)
admin.site.register(Intervention, SerchCalls)
admin.site.register(UsersBot, SerchUsers)
admin.site.register(PaymentResult, SerchPayments)
