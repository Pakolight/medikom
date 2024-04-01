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







save_data_from_list_user()
