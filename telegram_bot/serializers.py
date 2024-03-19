from rest_framework import serializers
from telegram_bot.models import UsersBot, AidCalls, Appointments, Intervention


class UsersBotSerializer(serializers.ModelSerializer):
    class Meta:
        model = UsersBot
        fields = ('id', 'username', 'first_name', 'last_name', 'full_name')


class AidCallsSerializer(serializers.ModelSerializer):
    class Meta:
        model = AidCalls
        fields = '__all__'


class AppointmentsSerializer(serializers.ModelSerializer):
    class Meta:
        model = Appointments
        fields = '__all__'


class InterventionSerializer(serializers.ModelSerializer):
    class Meta:
        model = Intervention
        fields = '__all__'

