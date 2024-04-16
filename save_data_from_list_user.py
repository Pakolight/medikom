from loguru import logger as log
import django
import psycopg2
import os
import environ

os.environ.setdefault('DJANGO_SETTINGS_MODULE', 'Medikom.settings')
django.setup()

from django.db import IntegrityError
from telegram_bot.models import  UsersBot

env = environ.Env()
environ.Env.read_env()  # read .env file, if it exists

# Параметры подключения
hostname_prev_gem = env("HOSTNAME_PREV_GEM")
database_prev_gem = env("DATABASE_PREV_GEM")
username_db_prev_gem = env("USERNAME_DB_PREV_GEM")
port_prev_gem = env("PORT_PREV_GEM", cast=int)  # Cast to int as ports are integers
password_prev_gem = env("PASSWORD_PREV_GEM")



def save_data_from_list_user():
    count_user = 0
    # Попытка подключения
    try:
        conn = psycopg2.connect(
            host=hostname_prev_gem,
            dbname=database_prev_gem,
            user=username_db_prev_gem,
            password=password_prev_gem,
            port=port_prev_gem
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
