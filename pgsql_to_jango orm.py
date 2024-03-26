from loguru import logger as log
import django
import psycopg2
import os

os.environ.setdefault('DJANGO_SETTINGS_MODULE', 'Medikom.settings')
django.setup()

from django.db import IntegrityError
from telegram_bot.models import AidCalls, Intervention, Appointments, UsersBot

# Параметры подключения
hostname = "ec2-52-16-63-134.eu-west-1.compute.amazonaws.com"
database = "dal8vkebsfi89j"
username_db = "hbhevxnzqihabh"
port = "5432"
password = "d130a8bf9252007ff4d0f9ae7800a70c8d1dacb045e9c64aa2f5a8af12d27a54"



def save_data_by_type():
    # Попытка подключения
    try:
        conn = psycopg2.connect(
            host=hostname,
            dbname=database,
            user=username_db,
            password=password,
            port=port
        )
        print("Подключение к базе данных успешно установлено")

        # Создание курсора
        cursor = conn.cursor()

        data_db = cursor.execute("SELECT * FROM operator_1087968824")
        # data_db = cursor.execute("SELECT * FROM list_user WHERE type_appeal = 'aid'")

        records = cursor.fetchall()
        for record in records:
            if record[15] == 'TAK':
                status = 'confirmed'
            elif record[15] == 'HI':
                status = 'rejected'
            else:
                status = 'confirmed'

            date_time = record[1]
            user_id = record[2]
            user_name = record[4]
            user_last_name = record[5]
            user_firstname = record[6]
            user_middle_name = record[7]
            user_phone = record[8]
            type_of_call = record[9]
            user_coments = record[10]
            # log.info(
            #     f"\n{type(date_time)}\n"
            #     f"{user_id}\n"
            #     f"{user_name}\n"
            #     f"{user_last_name}\n"
            #     f"{user_middle_name}\n"
            #     f"{user_firstname}\n"
            #     f"{user_phone}\n"
            #     f"{type_of_call}\n"
            #     f"{user_coments}\n"
            # )

            if type_of_call == "appointment":
                try:
                    user = UsersBot(from_user_id=user_id,
                                    username=user_name,
                                    first_name=user_firstname,
                                    last_name=user_last_name,
                                    )
                    user.save()
                except IntegrityError as e:
                    user = UsersBot.objects.get(from_user_id=user_id)
                appointment = Appointments.objects.create(first_name=user_firstname,
                                            last_name=user_last_name,
                                            middle_name=user_middle_name,
                                            appointment_coments =user_coments,
                                                          phone=user_phone,
                                                          status=status,
                                                          user=user)
                appointment_last = Appointments.objects.last()
                appointment_last.created_at = f"{date_time.year}-{date_time.month}-{date_time.day} {date_time.hour}:{date_time.minute}:{date_time.second}"
                appointment_last.save()

            elif type_of_call == "aid":
                try:
                    user = UsersBot(from_user_id=user_id,
                                    username=user_name,
                                    first_name=user_firstname,
                                    last_name=user_last_name,
                                    )
                    user.save()
                except IntegrityError as e:
                    user = UsersBot.objects.get(from_user_id=user_id)
                aid = AidCalls.objects.create(description=user_coments,
                               phone=user_phone,status=status, user=user)
                aid_last = AidCalls.objects.last()
                aid_last.created_at = f"{date_time.year}-{date_time.month}-{date_time.day} {date_time.hour}:{date_time.minute}:{date_time.second}"
                aid_last.save()

            elif type_of_call == "sendedintervantion" or "intervantion":
                try:
                    user = UsersBot(from_user_id=user_id,
                                    username=user_name,
                                    first_name=user_firstname,
                                    last_name=user_last_name,
                                    )
                    user.save()
                except IntegrityError as e:
                    user = UsersBot.objects.get(from_user_id=user_id)
                intervantion = Intervention.objects.create(first_name=user_firstname,
                                           last_name=user_last_name,
                                           middle_name=user_middle_name,
                                           intervention_coments=user_coments,
                                                           phone=user_phone,
                                                           status=status,
                                                           user=user)
                intervantion_last = Intervention.objects.last()
                intervantion_last.created_at = f"{date_time.year}-{date_time.month}-{date_time.day} {date_time.hour}:{date_time.minute}:{date_time.second}"
                intervantion_last.save()
            else:
                log.error(f"type call ERROR")


        # Закрытие курсора и соединения
        cursor.close()
        conn.close()

    except psycopg2.Error as e:
        print("Ошибка при подключении к базе данных")
        print(e)
def save_data_from_list_user():
    count_user = 0
    # Попытка подключения
    try:
        conn = psycopg2.connect(
            host=hostname,
            dbname=database,
            user=username_db,
            password=password,
            port=port
        )
        print("Подключение к базе данных успешно установлено")

        # Создание курсора
        cursor = conn.cursor()

        data_db = cursor.execute("SELECT * FROM list_user")


        # data_db = cursor.execute("SELECT * FROM list_user WHERE type_appeal = 'aid'")

        records = cursor.fetchall()
        log.warning(f"{len(records)}")


    except psycopg2.Error as e:
        print("Ошибка при подключении к базе данных")
        print(e)

    for record in records:
        # count_user += 1
        # log.info(f"user number {count_user} id is: {user_id}")
        #
        user_id = record[1]
        user_name = record[3]
        user_last_name = record[4]
        user_firstname = record[5]

        try:
            user = UsersBot(from_user_id=user_id,
                            username=user_name,
                            first_name=user_firstname,
                            last_name=user_last_name,
                            )
            user.save()
            # user_id_saved = UsersBot().objects.get(from_user_id=user_id)
            # log.info(user_id_saved)
        except IntegrityError as e:
            log.info(f"passed option {e}")

    cursor.close()
    conn.close()






save_data_by_type()
# save_data_from_list_user()
