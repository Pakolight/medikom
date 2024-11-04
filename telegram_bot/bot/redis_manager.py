from loguru import logger
import redis

from datetime import datetime
import json
from Medikom.settings import DEBUG
import environ
import urllib.parse

env = environ.Env()

if DEBUG:
    redis_url = "redis://localhost:6379"
else:
    # Получаем URL из переменных окружения или используем localhost по умолчанию
    redis_url = env("REDIS_URL", default="redis://localhost:6379")

# Если используется защищенное соединение (начинается с rediss://), отключаем проверку SSL-сертификата
if redis_url.startswith("rediss://"):
    parsed_url = urllib.parse.urlparse(redis_url)
    query = urllib.parse.parse_qs(parsed_url.query)
    query["ssl_cert_reqs"] = ["none"]
    new_query = urllib.parse.urlencode(query, doseq=True)
    redis_url = parsed_url._replace(query=new_query).geturl()

# Подключение к Redis
r = redis.from_url(redis_url)



class RedisStoreg():
    @logger.catch
    async def get_details_call(self, user_id, ):
        keys = ['types_of_reference',

                'status_coll', 'operator', 'type_aid', 'city', 'street', 'house',
                'entrance', 'room', 'cod', 'phone', 'username', 'phone_telega', 'location',
                'short_list', 'discription', 'index_message', 'type_location' 'status',

                'type_appointment', "status_appointment", 'operator_appointment',
                'first_name', 'last_name', 'middle_name', 'appointment_coments', 'appointment_address',
                'appointment_time', 'appointment_specialist', 'index_message_appointment',

                'status_intervention', 'intervention_specialist', 'intervention_coments', 'intervention_first_name',
                'intervention_last_name', 'intervention_middle_name', 'intervention_username', 'operator_intervention',

                'chat_id', 'chat', "html_text"

                ]

        user_details = {}

        user_details["user_id"] = user_id
        for key in keys:
            value = r.hget(f'user{user_id}', key)
            if value is not None:
                decoded_value = value.decode("UTF-8")
                user_details[key] = decoded_value
        return user_details

    async def save_chat(self, user_id: int, sender: str, message: str):
        chat = r.hget(f'chatuser{user_id}', 'chat')
        now = datetime.now()
        date_time_str = now.strftime("%Y-%m-%d %H:%M:%S")
        new_massage = {f"{sender}\n{date_time_str}": message}

        if chat:
            chat_dict = json.loads(chat)
            chat_dict.update(new_massage)
            r.hset(f'chatuser{user_id}', 'chat', json.dumps(chat_dict))
        else:
            r.hset(f'chatuser{user_id}', 'chat', json.dumps(new_massage))
    async def save_chat_to_redis(self, user_id, ):
        chat = r.hget(f'user{user_id}', 'chat')
        new_chat = r.hget(f'chatuser{user_id}', 'chat')

        if chat:
            chat_dict = json.loads(chat)
            chat_dict.update(json.loads(new_chat))
            r.hset(f'user{user_id}', 'chat', json.dumps(chat_dict))
        else:
            r.hset(f'user{user_id}', 'chat', new_chat)
    @logger.catch
    async def save_chat_msgid_for_delete(self, user_id, msg_index):
        indexes_list_json = r.hget(f'user{user_id}', 'idex_delete')
        new_index = [msg_index, ]
        if indexes_list_json:
            indexes_list = json.loads(indexes_list_json)
            indexes_list.append(new_index)
            r.hset(f'user{user_id}', 'idex_delete', json.dumps(indexes_list))
        else:
            r.hset(f'user{user_id}', 'idex_delete', json.dumps(new_index))

    @logger.catch
    async def get_user_detail(self, user_id, key: str, prefix=""):
        value = r.hget(f'{prefix}user{user_id}', key)
        if value is not None:
            decoded_value = value.decode("UTF-8")
            return decoded_value
        else:
            return ""
    @logger.catch
    async def save_message_to_dellet(self, user_id, massage):
        r.hset(f"user{user_id}", "id_message_to_dellet", massage)
    @logger.catch
    async def get_message_to_dellet(self, user_id):
        value = r.hget(f'user{user_id}', "id_message_to_dellet")
        if value is not None:
            decoded_value = value.decode("UTF-8")
            return decoded_value
        else:
            return False

    async def get_state(self, user_id):
        value = r.get(f'state{user_id}')
        if value is not None:
            decoded_value = value.decode("UTF-8")
            return decoded_value
        else:
            return ""
