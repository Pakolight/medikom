from datetime import date
from loguru import logger

from rest_framework.viewsets import ModelViewSet
from rest_framework.views import APIView
from rest_framework.response import Response
from rest_framework.permissions import IsAdminUser
from django.utils import timezone
from django.db.models import Count, Q

from telegram_bot.models import UsersBot, AidCalls, Appointments, Intervention
from telegram_bot.serializers import (UsersBotSerializer, AidCallsSerializer, AppointmentsSerializer,
                                      InterventionSerializer)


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
        logger.error(request.GET.get('filterKeySerch'))
        if request.method == 'GET':
            treatments_type = request.GET.get('treatmentsType').strip()
            filter_status = (lambda f: f == "Підтверджено")(request.GET.get('filterStatus'))
            filter_date_start = request.GET.get('filterDateStart')
            filter_date_end = request.GET.get('filterDateEnd')
            filter_key_serch = False if request.GET.get('filterKeySerch') == "false" else (request.GET.get('filterKeySerch')).strip()
            filter_type_serch = ["first_name", "last_name", "middle_name", "phone", "user__from_user_id"]
            logger.info(f"Filters {treatments_type}, {filter_status}, {filter_date_start}, {filter_date_end}, {filter_key_serch}, {filter_type_serch}")
            result = {
                "monitorsData": self.gather_data_for_statistics(),
                "filterViwes": self.gather_data_for_statistics([filter_date_start, filter_date_end], treatments_type,),
                "tableDta": self.gather_data_for_table(treatments_type, [filter_date_start,filter_date_end], filter_key_serch, filter_type_serch, filter_status, )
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
                    "statusOfRequest": (lambda status: "Підтверджено" if status else "Заблоковано")(filter_status),
                    "fullName": f"{str(user)}",
                    "phoneNumper": f"{user.phone}",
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
            appointments_success = self.gather_count_options_by_date(Appointments, date, )
            appointments_blocked = self.gather_count_options_by_date(Appointments, date, False)
            appointments = [
                {
                "description": "monitorsData",
                "total": f"{appointments_success.count() + appointments_blocked.count()}",
                "success": f"{appointments_success.count()}",
                "blocked": f"{appointments_blocked.count()}"}
            ]
            return appointments
        elif treatments_type == 'Невідкладна':
            logger.debug(f'This is corrent filter type{treatments_type}')
            aid_calls_success = self.gather_count_options_by_date(AidCalls, date, )
            aid_calls_blocked = self.gather_count_options_by_date(Appointments, date, False)
            aid_calls =[
                {
                    "description": "monitorsData",
                    "total": f"{aid_calls_success.count() + aid_calls_blocked.count()}",
                    "success": f"{aid_calls_success.count()}",
                    "blocked": f"{aid_calls_blocked.count()}"
                }
            ]
            return aid_calls
        elif treatments_type == "Оперативне втручання":
            intervention_success = self.gather_count_options_by_date(Intervention, date, )
            intervention_blocked = self.gather_count_options_by_date(Appointments, date, False)
            intervention = [
                {
                    "description": "monitorsData",
                    "total": f"{intervention_success.count() + intervention_blocked.count()}",
                    "success": f"{intervention_success.count()}",
                    "blocked": f"{intervention_blocked.count()}"
                }
            ]
            return intervention
        elif treatments_type == "Default for total":
            appointments_total = Appointments.objects.count()
            count_users = UsersBot.objects.count()
            interventions_total = Intervention.objects.count()
            aid_calls_total = AidCalls.objects.count()
            intervention_success = self.gather_count_options_by_date(Intervention, )
            aid_calls_success = self.gather_count_options_by_date(AidCalls, )
            appointments_success = self.gather_count_options_by_date(Appointments, )

            monitorsData = [
                {"description": "total",
                 "visitedByBot": f"{count_users}"},


                {
                    "description": "appointment",
                    "total": f"{appointments_total}",
                    "success": f"{appointments_success.count()}",
                    "blocked": f"{appointments_total - appointments_success.count()}"
                },
                {
                    "description": "aid",
                    "total": f"{aid_calls_total}",
                    "success": f"{aid_calls_success.count()}",
                    "blocked": f"{aid_calls_total - aid_calls_success.count()}"
                },
                {
                    "description": "intervention",
                    "total": f"{interventions_total}",
                    "success": f"{intervention_success.count()}",
                    "blocked": f"{interventions_total - intervention_success.count()}"
                }
            ]

            return monitorsData
    def gather_count_options_by_date(self, model, date=today, filter_status=True, mode_table=False, key_serch=False, type_serch="phone"):
        if key_serch:
            filter_kwargs = Q()
            for field in type_serch:
                filter_kwargs |= Q(**{f'{field}__icontains': key_serch})
            logger.debug(f'key_serch is {key_serch}, in IF filter_kwargs is {filter_kwargs}, in else_list')

        if date == self.today:
            result = model.objects.filter(created_at__gt=date).annotate(
                count_not_true=Count('user', filter=~Q(user__ban=filter_status))
            ).filter(count_not_true__gt=0)
            return result
        elif isinstance(date, list) and mode_table == False:
            result = model.objects.filter(
                created_at__range=(date[0], date[1])
            ).annotate(
                count_not_true=Count('user', filter=~Q(user__ban=filter_status))
            ).filter(
                count_not_true__gt=0
            )
            return result
        elif mode_table:
            if key_serch:
                result = model.objects.filter(
                    created_at__range=(date[0], date[1])
                ).filter(filter_kwargs).filter(
                    user__ban=not filter_status
                ).order_by('created_at')
                return result
            else:
                result = model.objects.filter(
                    created_at__range=(date[0], date[1])
                ).filter(
                    user__ban=not filter_status
                ).order_by('created_at')
                return result

        else:
            logger.error("Data type issue")





