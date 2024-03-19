import json

from telebot.asyncio_handler_backends import State, StatesGroup, ContinueHandling
from loguru import logger
import redis
from asgiref.sync import sync_to_async

import telegram_bot.bot.text_of_messages as text_of_messages
import telegram_bot.bot.buttons as buttons
import telegram_bot.bot.data_gather as data_gather
from telegram_bot.bot.keyboards_manager import CreateButton
from telegram_bot.bot.redis_manager import RedisStoreg
from Medikom.settings import GROUP_AID_CALL
from telegram_bot.models import UsersBot

r = redis.Redis(host='localhost', port=6379, db=0)

def setup(bot):
    @bot.callback_query_handler(func=lambda call: True)
    @logger.catch
    async def callback_query(call):
        data = json.loads(call.data)
        user_id = data['user_id']
        user = await sync_to_async(UsersBot.objects.get)(from_user_id=user_id)
        types_of_reference = await RedisStoreg().get_user_detail(user_id, 'types_of_reference')
        if data.get('button') == 'аccept':
            logger.info(f"аccept")
            if types_of_reference == "aid":
                gather = data_gather.Gather()
                r.hset(f'user{user_id}', 'status_coll', 'take')
                r.hset(f"user{user_id}", 'operator', f'@{call.from_user.username}')
                massage_user = await RedisStoreg().get_user_detail(user_id, "index_message")
                status = await gather.status(await RedisStoreg().get_user_detail(user_id, "status_coll"),
                                             await RedisStoreg().get_user_detail(user_id, "operator"))
                card_user = await gather.gather_data_for_group(await RedisStoreg().get_details_call(user_id,), status)
                comands = await CreateButton().comand_keyboard(user_id)

                await bot.edit_message_text(chat_id=call.message.chat.id, message_id=massage_user, text=f"{card_user}",
                                            parse_mode="HTML", reply_markup=comands)
            elif types_of_reference == "appointment":
                logger.info(f"appointment")
                gather = data_gather.Gather_appointment()
                r.hset(f'user{user_id}', 'status_appointment', 'take')
                r.hset(f"user{user_id}", 'operator_appointment', f'@{call.from_user.username}')
                massage_user = await RedisStoreg().get_user_detail(user_id, "index_message_appointment")
                status = await gather.status(user_id)
                card_user = await gather.to_group(user_id)
                comands = await CreateButton().comand_keyboard(user_id)

                await bot.edit_message_text(chat_id=call.message.chat.id, message_id=massage_user,
                                            text=f"{status}\n{card_user}",
                                            parse_mode="HTML", reply_markup=comands)
            elif types_of_reference == "intervention":
                logger.info(f"intervention")
                gather = data_gather.Gather_intervantion()
                r.hset(f'user{user_id}', 'status_intervention', 'take')
                r.hset(f"user{user_id}", 'operator_intervention', f'@{call.from_user.username}')
                massage_user = await RedisStoreg().get_user_detail(user_id, "index_message_appointment")
                status = await gather.status(user_id)
                card_user = await gather.to_group(user_id)
                comands = await CreateButton().comand_keyboard(user_id)

                await bot.edit_message_text(chat_id=call.message.chat.id, message_id=massage_user,
                                            text=f"{status}\n{card_user}",
                                            parse_mode="HTML", reply_markup=comands)
            else:
                logger.error(f"wrong types_of_reference: {types_of_reference}")

        elif data.get('button') == 'take':
            if types_of_reference == "aid":
                gather = data_gather.Gather()
                r.hset(f'user{user_id}', 'status_coll', 'close')
                r.hset(f"user{user_id}", 'operator', f'@{call.from_user.username}')

                massage_user = await RedisStoreg().get_user_detail(user_id, "index_message")

                status = await gather.status(await RedisStoreg().get_user_detail(user_id, "status_coll"),
                                             await RedisStoreg().get_user_detail(user_id, "operator"))
                card_user = await gather.gather_data_for_group(await RedisStoreg().get_details_call(user_id, ), status)
                comands = await CreateButton().comand_keyboard(user_id)

                await bot.edit_message_text(chat_id=call.message.chat.id, message_id=massage_user, text=f"{card_user}",
                                            parse_mode="HTML", reply_markup=comands)

            elif types_of_reference == "appointment":
                logger.info(f"appointment")
                gather = data_gather.Gather_appointment()
                r.hset(f'user{user_id}', 'status_appointment', 'close')
                r.hset(f"user{user_id}", 'operator_appointment', f'@{call.from_user.username}')
                massage_user = await RedisStoreg().get_user_detail(user_id, "index_message_appointment")
                status = await gather.status(user_id)
                card_user = await gather.to_group(user_id)
                comands = await CreateButton().comand_keyboard(user_id)

                await bot.edit_message_text(chat_id=call.message.chat.id, message_id=massage_user,
                                            text=f"{status}\n{card_user}",
                                            parse_mode="HTML", reply_markup=comands)

            elif types_of_reference == "intervention":
                logger.info(f"appointment")
                gather = data_gather.Gather_intervantion()
                r.hset(f'user{user_id}', 'status_intervention', 'close')
                r.hset(f"user{user_id}", 'operator_intervention', f'@{call.from_user.username}')
                massage_user = await RedisStoreg().get_user_detail(user_id, "index_message_appointment")
                status = await gather.status(user_id)
                card_user = await gather.to_group(user_id)
                comands = await CreateButton().comand_keyboard(user_id)

                await bot.edit_message_text(chat_id=call.message.chat.id, message_id=massage_user,
                                            text=f"{status}\n{card_user}",
                                            parse_mode="HTML", reply_markup=comands)
        elif data.get('button') == 'block':
            if types_of_reference == "aid":
                gather = data_gather.Gather()
                massage_user = await RedisStoreg().get_user_detail(user_id, "index_message")
                user.ban = True
                user.ban_id = int(massage_user)
                await sync_to_async(user.save)()

                r.hset(f'user{user_id}', 'status_coll', 'block')
                r.hset(f"user{user_id}", 'operator', f'@{call.from_user.username}')

                status = await gather.status(await RedisStoreg().get_user_detail(user_id, "status_coll"),
                                             await RedisStoreg().get_user_detail(user_id, "operator"))
                card_user = await gather.gather_data_for_group(await RedisStoreg().get_details_call(user_id, ), status)
                comands = await CreateButton().comand_keyboard(user_id)

                await bot.edit_message_text(chat_id=call.message.chat.id, message_id=massage_user, text=f"{card_user}",
                                            parse_mode="HTML", reply_markup=comands)
            elif types_of_reference == "appointment":
                massage_user = await RedisStoreg().get_user_detail(user_id, "index_message_appointment")
                user.ban = True
                user.ban_id = int(massage_user)
                await sync_to_async(user.save)()
                gather = data_gather.Gather_appointment()

                r.hset(f'user{user_id}', 'status_appointment', 'block')
                r.hset(f"user{user_id}", 'operator_appointment', f'@{call.from_user.username}')

                status = await gather.status(user_id)
                card_user = await gather.to_group(user_id)
                comands = await CreateButton().comand_keyboard(user_id)

                await bot.edit_message_text(chat_id=call.message.chat.id, message_id=massage_user,
                                            text=f"{status}\n{card_user}",
                                            parse_mode="HTML", reply_markup=comands)
            elif types_of_reference == "intervention":
                massage_user = await RedisStoreg().get_user_detail(user_id, "index_message_appointment")
                user.ban = True
                user.ban_id = int(massage_user)
                await sync_to_async(user.save)()
                gather = data_gather.Gather_intervantion()

                r.hset(f'user{user_id}', 'status_intervention', 'block')
                r.hset(f"user{user_id}", 'operator_intervention', f'@{call.from_user.username}')

                status = await gather.status(user_id)
                card_user = await gather.to_group(user_id)
                comands = await CreateButton().comand_keyboard(user_id)

                await bot.edit_message_text(chat_id=call.message.chat.id, message_id=massage_user,
                                            text=f"{status}\n{card_user}",
                                            parse_mode="HTML", reply_markup=comands)
        elif data.get('button') == 'unlok':
            if types_of_reference == "aid":
                gather = data_gather.Gather()
                massage_user = user.ban_id
                user.ban = False
                await sync_to_async(user.save)()

                r.hset(f'user{user_id}', 'status_coll', 'open')
                r.hset(f"user{user_id}", 'operator', f'@{call.from_user.username}')

                status = await gather.status(await RedisStoreg().get_user_detail(user_id, "status_coll"),
                                             await RedisStoreg().get_user_detail(user_id, "operator"))
                card_user = await gather.gather_data_for_group(await RedisStoreg().get_details_call(user_id, ), status)
                comands = await CreateButton().comand_keyboard(user_id)

                await bot.edit_message_text(chat_id=call.message.chat.id, message_id=massage_user, text=f"{card_user}",
                                            parse_mode="HTML", reply_markup=comands)
            elif types_of_reference == "appointment":
                massage_user = user.ban_id
                user.ban = False
                await sync_to_async(user.save)()
                gather = data_gather.Gather_appointment()

                r.hset(f'user{user_id}', 'status_appointment', 'open')
                r.hset(f"user{user_id}", 'operator_appointment', f'@{call.from_user.username}')

                status = await gather.status(user_id)
                card_user = await gather.to_group(user_id)
                comands = await CreateButton().comand_keyboard(user_id)

                await bot.edit_message_text(chat_id=call.message.chat.id, message_id=massage_user,
                                            text=f"{status}\n{card_user}",
                                            parse_mode="HTML", reply_markup=comands)
            elif types_of_reference == "intervention":
                massage_user = user.ban_id
                user.ban = False
                await sync_to_async(user.save)()
                gather = data_gather.Gather_intervantion()

                r.hset(f'user{user_id}', 'status_intervention', 'open')
                r.hset(f"user{user_id}", 'operator_intervention', f'@{call.from_user.username}')

                status = await gather.status(user_id)
                card_user = await gather.to_group(user_id)
                comands = await CreateButton().comand_keyboard(user_id)

                await bot.edit_message_text(chat_id=call.message.chat.id, message_id=massage_user,
                                            text=f"{status}\n{card_user}",
                                            parse_mode="HTML", reply_markup=comands)
        elif data.get('button') == "connect":
            logger.info(f"Message to user has sended {user_id}")
            await bot.send_message(user_id, "Hello user")
            await bot.edit_message_text(chat_id=call.message.chat.id, message_id=massage_user, text=f"{card_user}",
                                        parse_mode="HTML", reply_markup=comands)
