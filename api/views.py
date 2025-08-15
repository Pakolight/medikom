
from datetime import datetime
from datetime import timedelta
from loguru import logger

from rest_framework.viewsets import ModelViewSet
from rest_framework.views import APIView
from rest_framework.response import Response
from rest_framework.permissions import IsAdminUser
from rest_framework import status
from django.utils import timezone
from django.db.models import Q
import logging


from telegram_bot.models import UsersBot, AidCalls, Appointments, Intervention
from telegram_bot.serializers import (UsersBotSerializer)

from telegram_bot.bot.services.elecs_utils.eleks_pay_service import pay_services
import json

# Настройка логгера записи тела запросов
request_logger = logging.getLogger('request_logger')
if not request_logger.hasHandlers():
    handler = logging.FileHandler('request-easypay.log')
    formatter = logging.Formatter('%(asctime)s - %(message)s')
    handler.setFormatter(formatter)
    request_logger.addHandler(handler)
    request_logger.setLevel(logging.INFO)

class UsersBotModelSetView(ModelViewSet):
    serializer_class = UsersBotSerializer
    queryset = UsersBot.objects.all()
    permission_classes = (IsAdminUser, )


class UsersBotMonitorsData(APIView):
    permission_classes = [IsAdminUser]
    today = timezone.now().date()
    appointments = None
    aidCalls = None
    interventions = None
    monitorsData = None



    def get(self, request, ):

        ref_filter_status = {
                                "Не підтверджено": ["rejected"],
                                "Підтверджено": ["confirmed"],
                                "Заблоковано": ["block"],
                                "": ['rejected', 'confirmed', 'block']
                            }

        if request.method == 'GET':
            treatments_type = request.GET.get('treatmentsType').strip()
            filter_status = ref_filter_status[f"{request.GET.get('filterStatus')}"]
            filter_date_start = request.GET.get('filterDateStart')
            filter_date_end = request.GET.get('filterDateEnd')
            filter_key_serch = False if request.GET.get('filterKeySerch') == "false" else (request.GET.get('filterKeySerch')).strip()
            filter_type_serch = ["first_name", "last_name", "middle_name", "phone", "user__from_user_id"]
            logger.info(f"Filters {treatments_type}, {filter_status}, {filter_date_start}, {filter_date_end}, {filter_key_serch}, {filter_type_serch}")
            result = {
                "monitorsData": self.gather_data_for_statistics(),
                "filterViwes": self.gather_data_for_statistics([filter_date_start, filter_date_end], treatments_type),
                "tableDta": self.gather_data_for_table(treatments_type, [filter_date_start, filter_date_end], filter_key_serch, filter_type_serch, filter_status, )
            }
            logger.info(f"This is sending to client side {result}")

            return Response(result)

    def gather_data_for_table(self, treatments_type, date, key_serch, type_serch, filter_status=True,  ):
        def create_dict(qure_set, type_of_request):
            result = []
            for user in qure_set:
                users_bot = UsersBot.objects.get(from_user_id=user.user.from_user_id)
                result.append({
                    "dateOfRequest": (user.created_at).strftime('%d.%m.%Y'),
                    "fromUserId": f"{user.user.from_user_id}",
                    "typeOfRequest": type_of_request,
                    "statusOfRequest": filter_status,
                    "fullName": f"{str(user)}",
                    "phoneNumper": f"{user.phone}",
                    "userChat": f"{user.chat}",
                })
            return result
        if treatments_type == "Запис на прийом":
            query_set = self.gather_count_options_by_date(Appointments, date, filter_status, True, key_serch, type_serch)
            return create_dict(query_set, "Запис на прийом")
        elif treatments_type == 'Невідкладна':
            query_set = self.gather_count_options_by_date(AidCalls, date, filter_status, True, key_serch, type_serch)
            return create_dict(query_set, 'Невідкладна допомога')
        elif treatments_type == "Операції":
            query_set = self.gather_count_options_by_date(Intervention ,date, filter_status, True, key_serch, type_serch)
            return create_dict(query_set, "Операції")

    def gather_data_for_statistics(self, date=today, treatments_type='Default for total',):

        if treatments_type == "Запис на прийом":
            appointments_success = self.gather_count_options_by_date(Appointments, date, ['confirmed', ])
            appointments_rejected = self.gather_count_options_by_date(Appointments, date, ['rejected', ])
            appointments_blocked = self.gather_count_options_by_date(Appointments, date, ['block',])
            appointments = [
                {
                "description": "monitorsData",
                "total": f"{appointments_success.count() + appointments_rejected.count() + appointments_blocked.count()}",
                "success": f"{appointments_success.count()}",
                "rejected": f"{appointments_rejected.count()}",
                "blocked": f"{appointments_blocked.count()}"}
            ]
            return appointments
        elif treatments_type == 'Невідкладна':
            logger.debug(f'This is corrent filter type{treatments_type}')
            aid_calls_success = self.gather_count_options_by_date(AidCalls, date, ['confirmed', ])
            aid_calls_rejected = self.gather_count_options_by_date(AidCalls, date, ['rejected', ])
            aid_calls_blocked = self.gather_count_options_by_date(Appointments, date, ['block',])
            aid_calls =[
                {
                    "description": "monitorsData",
                    "total": f"{aid_calls_success.count() + aid_calls_rejected.count() + aid_calls_blocked.count()}",
                    "success": f"{aid_calls_success.count()}",
                    "rejected": f"{aid_calls_rejected.count()}",
                    "blocked": f"{aid_calls_blocked.count()}"
                }
            ]
            return aid_calls
        elif treatments_type == "Операції":
            intervention_success = self.gather_count_options_by_date(Intervention, date, ['confirmed', ])
            intervention_rejected = self.gather_count_options_by_date(Intervention, date, ['rejected', ])
            intervention_blocked = self.gather_count_options_by_date(Appointments, date, ['block',])
            intervention = [
                {
                    "description": "monitorsData",
                    "total": f"{intervention_success.count() + intervention_blocked.count() + intervention_rejected.count()}",
                    "success": f"{intervention_success.count()}",
                    "rejected": f"{intervention_rejected.count()}",
                    "blocked": f"{intervention_blocked.count()}"
                }
            ]
            return intervention

        elif treatments_type == "Default for total":
            # Count users for main statistics table
            count_users = UsersBot.objects.count()

            aid_calls_success = self.gather_count_options_by_date(model=AidCalls, filter_status=['confirmed', ]).count()
            aid_calls_reject = self.gather_count_options_by_date(model=AidCalls, filter_status=['rejected']).count()
            aid_calls_blocked = self.gather_count_options_by_date(model=AidCalls, filter_status=['block']).count()
            aid_calls_total = aid_calls_success + aid_calls_reject + aid_calls_blocked

            appointments_success = self.gather_count_options_by_date(model=Appointments, filter_status=['confirmed', ]).count()
            appointments_reject = self.gather_count_options_by_date(model=Appointments, filter_status=['rejected']).count()
            appointments_blocked = self.gather_count_options_by_date(model=Appointments, filter_status=['block']).count()
            appointments_total = appointments_success + appointments_reject + appointments_blocked

            intervention_success = self.gather_count_options_by_date(model=Intervention, filter_status=['confirmed', ]).count()
            intervention_rejected = self.gather_count_options_by_date(model=Intervention, filter_status=['rejected']).count()
            intervention_blocked = self.gather_count_options_by_date(model=Intervention, filter_status=['block']).count()
            interventions_total = intervention_success + intervention_rejected + intervention_blocked

            monitorsData = [
                {"description": "total",
                 "visitedByBot": f"{count_users}"},


                {
                    "description": "appointment",
                    "total": f"{appointments_total}",
                    "success": f"{appointments_success}",
                    "rejected": f"{appointments_reject}",
                    "blocked": f"{appointments_blocked}"
                },
                {
                    "description": "aid",
                    "total": f"{aid_calls_total}",
                    "success": f"{aid_calls_success}",
                    "rejected": f"{aid_calls_reject}",
                    "blocked": f"{aid_calls_blocked}"
                },
                {
                    "description": "intervention",
                    "total": f"{interventions_total}",
                    "success": f"{intervention_success}",
                    "rejected": f"{intervention_rejected}",
                    "blocked": f"{intervention_blocked}"
                }
            ]

            return monitorsData
    @logger.catch
    def gather_count_options_by_date(self, model, date=today, filter_status=['rejected', 'confirmed', 'block'], mode_table=False, key_serch=False, type_serch="phone"):
        if key_serch:
            filter_kwargs = Q()
            for field in type_serch:
                filter_kwargs |= Q(**{f'{field}__icontains': key_serch})
        #Fetching ORM queryset for StatisticsListGroup on the top of the page
        if date == self.today:
            result = model.objects.filter(status__in=filter_status)
            return result
        # Fetching ORM queryset by list of detas
        elif isinstance(date, list) and mode_table == False:
            date_1_datetime = datetime.strptime(date[1], '%Y-%m-%d').date()
            date_end = date_1_datetime + timedelta(days=1)
            result = model.objects.filter(
                created_at__range=(date[0], date_end)).filter(status__in=filter_status)
            return result

        #This is the statistics for the table according the detas options,
        #Also the optin can be key_serch word from user
        elif mode_table:
            if key_serch:
                date_1_datetime = datetime.strptime(date[1], '%Y-%m-%d').date()
                date_end = date_1_datetime + timedelta(days=1)
                result = (model.objects.filter(
                    created_at__range=(date[0], date_end))
                          .filter(filter_kwargs)
                          .filter(status__in=filter_status)
                          .order_by('created_at'))
                return result
            else:
                result = model.objects.filter(
                    created_at__range=(date[0], date[1])).filter(status__in=filter_status).order_by('created_at')
                return result

        else:
            logger.error("Data type issue")


class NotificationView(APIView):
    def post(self, request):
        if request.method == 'POST':
            try:
                # Parse the JSON data from the request body
                data = json.loads(request.body)

                # Extract the required information from the JSON payload
                # Expected data structure:
                # {
                #    "action": "payment",                   # str
                #    "merchant_id": 19669,                  # int
                #    "order_id": "10782160_580359043_366",  # str
                #    "version": "v3.2",                     # str
                #    "date": "2025-05-23T00:59:34.5706887+03:00",  # str (ISO-8601)
                #    "details": {                           # dict
                #        "amount": 1.0,                     # float
                #        "desc": "* Медикаментозное лечение 2025-05-19T08:20:00",  # str
                #        "payment_id": 1611327368,          # int
                #        "recurrent_id": None               # None or int
                #    },
                #    "additionalitems": {                   # dict
                #        "Merchant.IsOneTimePay": "True",   # str
                #        "Merchant.OrderId": "10782160_580359043_366",  # str
                #        "Merchant.UrlNotify": "https://medikom.app/notify/",  # str
                #        "Acquirer.MerchantId": "6233702",  # str
                #        "Acquirer.TerminalId": "E0145492", # str
                #        "Card.Pan": "442260******9147",    # str
                #        "Card.BrandType": "Visa",          # str
                #        "BankName": "JSC CB PRIVATBANK(Ukraine)",  # str
                #        "Rrn": "514300596969",             # str
                #        "AuthCode": "051253",              # str
                #        "MerchantKey": "easypay.ua"        # str
                #    }
                # }
                order_id = data.get('order_id')
                amount_float = float(data.get('details', {}).get('amount', 0.0))
                payment_cheque_number = str(data.get('details', {}).get('payment_id'))

                # Process the payment
                pay_services([(order_id, amount_float)], payment_cheque_number)

                # Return a success response
                return Response({"status": "success", "message": "Payment processed"}, status=status.HTTP_200_OK)
            except Exception as e:
                # Log the error and return an error response
                logger.error(f"Error processing payment notification: {str(e)}")
                return Response({"status": "error", "message": str(e)}, status=status.HTTP_400_BAD_REQUEST)
        else:
            # Return a method not allowed response for non-POST requests
            return Response({"status": "error", "message": "Method not allowed"},
                            status=status.HTTP_405_METHOD_NOT_ALLOWED)
"""

from datetime import datetime
from datetime import timedelta
from loguru import logger

from rest_framework.viewsets import ModelViewSet
from rest_framework.views import APIView
from rest_framework.response import Response
from rest_framework.permissions import IsAdminUser
from rest_framework import status
from django.utils import timezone
from django.db.models import Q
import logging


from telegram_bot.models import UsersBot, AidCalls, Appointments, Intervention
from telegram_bot.serializers import (UsersBotSerializer)

from telegram_bot.bot.services.elecs_utils.eleks_pay_service import pay_services
import json

# Настройка логгера записи тела запросов
request_logger = logging.getLogger('request_logger')
if not request_logger.hasHandlers():
    handler = logging.FileHandler('request-easypay.log')
    formatter = logging.Formatter('%(asctime)s - %(message)s')
    handler.setFormatter(formatter)
    request_logger.addHandler(handler)
    request_logger.setLevel(logging.INFO)

class UsersBotModelSetView(ModelViewSet):
    serializer_class = UsersBotSerializer
    queryset = UsersBot.objects.all()
    permission_classes = (IsAdminUser, )


class UsersBotMonitorsData(APIView):
    permission_classes = [IsAdminUser]
    today = timezone.now().date()
    appointments = None
    aidCalls = None
    interventions = None
    monitorsData = None



    def get(self, request, ):

        ref_filter_status = {
                                "Не підтверджено": ["rejected"],
                                "Підтверджено": ["confirmed"],
                                "Заблоковано": ["block"],
                                "": ['rejected', 'confirmed', 'block']
                            }

        if request.method == 'GET':
            treatments_type = request.GET.get('treatmentsType').strip()
            filter_status = ref_filter_status[f"{request.GET.get('filterStatus')}"]
            filter_date_start = request.GET.get('filterDateStart')
            filter_date_end = request.GET.get('filterDateEnd')
            filter_key_serch = False if request.GET.get('filterKeySerch') == "false" else (request.GET.get('filterKeySerch')).strip()
            filter_type_serch = ["first_name", "last_name", "middle_name", "phone", "user__from_user_id"]
            logger.info(f"Filters {treatments_type}, {filter_status}, {filter_date_start}, {filter_date_end}, {filter_key_serch}, {filter_type_serch}")
            result = {
                "monitorsData": self.gather_data_for_statistics(),
                "filterViwes": self.gather_data_for_statistics([filter_date_start, filter_date_end], treatments_type),
                "tableDta": self.gather_data_for_table(treatments_type, [filter_date_start, filter_date_end], filter_key_serch, filter_type_serch, filter_status, )
            }
            logger.info(f"This is sending to client side {result}")

            return Response(result)

    def gather_data_for_table(self, treatments_type, date, key_serch, type_serch, filter_status=True,  ):
        def create_dict(qure_set, type_of_request):
            result = []
            for user in qure_set:
                users_bot = UsersBot.objects.get(from_user_id=user.user.from_user_id)
                result.append({
                    "dateOfRequest": (user.created_at).strftime('%d.%m.%Y'),
                    "fromUserId": f"{user.user.from_user_id}",
                    "typeOfRequest": type_of_request,
                    "statusOfRequest": filter_status,
                    "fullName": f"{str(user)}",
                    "phoneNumper": f"{user.phone}",
                    "userChat": f"{user.chat}",
                })
            return result
        if treatments_type == "Запис на прийом":
            query_set = self.gather_count_options_by_date(Appointments, date, filter_status, True, key_serch, type_serch)
            return create_dict(query_set, "Запис на прийом")
        elif treatments_type == 'Невідкладна':
            query_set = self.gather_count_options_by_date(AidCalls, date, filter_status, True, key_serch, type_serch)
            return create_dict(query_set, 'Невідкладна допомога')
        elif treatments_type == "Операції":
            query_set = self.gather_count_options_by_date(Intervention ,date, filter_status, True, key_serch, type_serch)
            return create_dict(query_set, "Операції")

    def gather_data_for_statistics(self, date=today, treatments_type='Default for total',):

        if treatments_type == "Запис на прийом":
            appointments_success = self.gather_count_options_by_date(Appointments, date, ['confirmed', ])
            appointments_rejected = self.gather_count_options_by_date(Appointments, date, ['rejected', ])
            appointments_blocked = self.gather_count_options_by_date(Appointments, date, ['block',])
            appointments = [
                {
                "description": "monitorsData",
                "total": f"{appointments_success.count() + appointments_rejected.count() + appointments_blocked.count()}",
                "success": f"{appointments_success.count()}",
                "rejected": f"{appointments_rejected.count()}",
                "blocked": f"{appointments_blocked.count()}"}
            ]
            return appointments
        elif treatments_type == 'Невідкладна':
            logger.debug(f'This is corrent filter type{treatments_type}')
            aid_calls_success = self.gather_count_options_by_date(AidCalls, date, ['confirmed', ])
            aid_calls_rejected = self.gather_count_options_by_date(AidCalls, date, ['rejected', ])
            aid_calls_blocked = self.gather_count_options_by_date(Appointments, date, ['block',])
            aid_calls =[
                {
                    "description": "monitorsData",
                    "total": f"{aid_calls_success.count() + aid_calls_rejected.count() + aid_calls_blocked.count()}",
                    "success": f"{aid_calls_success.count()}",
                    "rejected": f"{aid_calls_rejected.count()}",
                    "blocked": f"{aid_calls_blocked.count()}"
                }
            ]
            return aid_calls
        elif treatments_type == "Операції":
            intervention_success = self.gather_count_options_by_date(Intervention, date, ['confirmed', ])
            intervention_rejected = self.gather_count_options_by_date(Intervention, date, ['rejected', ])
            intervention_blocked = self.gather_count_options_by_date(Appointments, date, ['block',])
            intervention = [
                {
                    "description": "monitorsData",
                    "total": f"{intervention_success.count() + intervention_blocked.count() + intervention_rejected.count()}",
                    "success": f"{intervention_success.count()}",
                    "rejected": f"{intervention_rejected.count()}",
                    "blocked": f"{intervention_blocked.count()}"
                }
            ]
            return intervention

        elif treatments_type == "Default for total":
            # Count users for main statistics table
            count_users = UsersBot.objects.count()

            aid_calls_success = self.gather_count_options_by_date(model=AidCalls, filter_status=['confirmed', ]).count()
            aid_calls_reject = self.gather_count_options_by_date(model=AidCalls, filter_status=['rejected']).count()
            aid_calls_blocked = self.gather_count_options_by_date(model=AidCalls, filter_status=['block']).count()
            aid_calls_total = aid_calls_success + aid_calls_reject + aid_calls_blocked

            appointments_success = self.gather_count_options_by_date(model=Appointments, filter_status=['confirmed', ]).count()
            appointments_reject = self.gather_count_options_by_date(model=Appointments, filter_status=['rejected']).count()
            appointments_blocked = self.gather_count_options_by_date(model=Appointments, filter_status=['block']).count()
            appointments_total = appointments_success + appointments_reject + appointments_blocked

            intervention_success = self.gather_count_options_by_date(model=Intervention, filter_status=['confirmed', ]).count()
            intervention_rejected = self.gather_count_options_by_date(model=Intervention, filter_status=['rejected']).count()
            intervention_blocked = self.gather_count_options_by_date(model=Intervention, filter_status=['block']).count()
            interventions_total = intervention_success + intervention_rejected + intervention_blocked

            monitorsData = [
                {"description": "total",
                 "visitedByBot": f"{count_users}"},


                {
                    "description": "appointment",
                    "total": f"{appointments_total}",
                    "success": f"{appointments_success}",
                    "rejected": f"{appointments_reject}",
                    "blocked": f"{appointments_blocked}"
                },
                {
                    "description": "aid",
                    "total": f"{aid_calls_total}",
                    "success": f"{aid_calls_success}",
                    "rejected": f"{aid_calls_reject}",
                    "blocked": f"{aid_calls_blocked}"
                },
                {
                    "description": "intervention",
                    "total": f"{interventions_total}",
                    "success": f"{intervention_success}",
                    "rejected": f"{intervention_rejected}",
                    "blocked": f"{intervention_blocked}"
                }
            ]

            return monitorsData
    @logger.catch
    def gather_count_options_by_date(self, model, date=today, filter_status=['rejected', 'confirmed', 'block'], mode_table=False, key_serch=False, type_serch="phone"):
        if key_serch:
            filter_kwargs = Q()
            for field in type_serch:
                filter_kwargs |= Q(**{f'{field}__icontains': key_serch})
        #Fetching ORM queryset for StatisticsListGroup on the top of the page
        if date == self.today:
            result = model.objects.filter(status__in=filter_status)
            return result
        # Fetching ORM queryset by list of detas
        elif isinstance(date, list) and mode_table == False:
            date_1_datetime = datetime.strptime(date[1], '%Y-%m-%d').date()
            date_end = date_1_datetime + timedelta(days=1)
            result = model.objects.filter(
                created_at__range=(date[0], date_end)).filter(status__in=filter_status)
            return result

        #This is the statistics for the table according the detas options,
        #Also the optin can be key_serch word from user
        elif mode_table:
            if key_serch:
                date_1_datetime = datetime.strptime(date[1], '%Y-%m-%d').date()
                date_end = date_1_datetime + timedelta(days=1)
                result = (model.objects.filter(
                    created_at__range=(date[0], date_end))
                          .filter(filter_kwargs)
                          .filter(status__in=filter_status)
                          .order_by('created_at'))
                return result
            else:
                result = model.objects.filter(
                    created_at__range=(date[0], date[1])).filter(status__in=filter_status).order_by('created_at')
                return result

        else:
            logger.error("Data type issue")


class NotificationView(APIView):
    def post(self, request):
        if request.method == 'POST':
            try:
                # Parse the JSON data from the request body
                data = json.loads(request.body)

                # Extract the required information from the JSON payload
                # Expected data structure:
                # {
                #    "action": "payment",                   # str
                #    "merchant_id": 19669,                  # int
                #    "order_id": "10782160_580359043_366",  # str
                #    "version": "v3.2",                     # str
                #    "date": "2025-05-23T01:15:57.6609347+03:00",  # str (ISO-8601)
                #    "details": {                           # dict
                #        "amount": 123.45,                  # float
                #        "currency": "UAH",                 # str
                #        # … другие вложенные поля
                #    },
                #    # возможны другие поля из провайдера платежей…
                # }
                order_id = data.get('order_id')
                order_eleks = order_id.split("_")[0]
                amount_float = float(data.get('details', {}).get('amount', 0.0))
                payment_cheque_number = str(data.get('merchant_id'))

                # Process the payment
                pay_services([(order_eleks, amount_float)], payment_cheque_number)

                # Return a success response
                return Response({"status": "success", "message": "Payment processed"}, status=status.HTTP_200_OK)
            except Exception as e:
                # Log the error and return an error response
                logger.error(f"Error processing payment notification: {str(e)}")
                return Response({"status": "error", "message": str(e)}, status=status.HTTP_400_BAD_REQUEST)
        else:
            # Return a method not allowed response for non-POST requests
            return Response({"status": "error", "message": "Method not allowed"},
                            status=status.HTTP_405_METHOD_NOT_ALLOWED)

"""