import json

from telebot.asyncio_handler_backends import State, StatesGroup
from loguru import logger
import redis
from asgiref.sync import sync_to_async
from telegram_bot.bot.services.get_gift import get_random_gif

import telegram_bot.bot.text_of_messages as text_of_messages
import telegram_bot.bot.buttons as buttons
import telegram_bot.bot.services.data_gather as data_gather
from telegram_bot.bot.services.get_last_user_card import get_latest_record
from telegram_bot.bot.keyboards_manager import CreateButton
from telegram_bot.bot.redis_manager import RedisStoreg
from telegram_bot.models import UsersBot, Appointments, AidCalls, Intervention

from telebot.types import ReplyKeyboardMarkup as KB
from telebot.types import ReplyKeyboardRemove as KBRemove
from telebot.types import KeyboardButton as RB

from Medikom.settings import DEBUG

import environ


env = environ.Env()

if DEBUG:
    redis_url = "redis://localhost:6379"
else:
    redis_url = env("REDIS_URL", default="redis://localhost:6379")

r = redis.from_url(redis_url)



class MyStates(StatesGroup):
    operator_in_chat = State()
    user_in_chat = State()
    user_is_waiting = State()



def setup(bot):
    @bot.callback_query_handler(func=lambda call: True)
    @logger.catch
    async def callback_query(call):
        data = json.loads(call.data)
        user_id = data['user_id']
        user = await sync_to_async(UsersBot.objects.get)(from_user_id=user_id)
        types_of_reference = await RedisStoreg().get_user_detail(user_id, 'types_of_reference')

        async def save_to_db(corent_model, user_id, option, ):
            data_for_save = await RedisStoreg().get_user_detail(user_id, option)
            chat_uuid = await RedisStoreg().get_user_detail(user_id, "chat_uuid")
            user = await sync_to_async(corent_model.objects.get)(id=int(chat_uuid))
            setattr(user, option, data_for_save)
            await sync_to_async(user.save)()
            user = await sync_to_async(corent_model.objects.get)(id=int(chat_uuid))

            if option == "chat":
                await bot.delete_state(int(user_id), int(user_id))
                keyboard = KB(resize_keyboard=True, row_width=1)
                btn_1 = RB(text=buttons.main_menu)
                keyboard.row(btn_1, )

                await bot.send_message(int(user_id), f"<b>{text_of_messages.text_admin_13}</b>",
                                       parse_mode="HTML",
                                       reply_markup=keyboard)

        if data.get('button') == 'аccept':
            if types_of_reference == "aid":
                await close_chat_operator(call)
                gather = data_gather.Gather()
                r.hset(f'user{user_id}', 'status_coll', 'take')
                r.hset(f'user{user_id}', 'status', 'take')
                r.hset(f"user{user_id}", 'operator', f'@{call.from_user.username}')
                await save_to_db(AidCalls, user_id, "status", )
                massage_user = await RedisStoreg().get_user_detail(user_id, "index_message")
                status = await gather.status(await RedisStoreg().get_user_detail(user_id, "status_coll"),
                                             await RedisStoreg().get_user_detail(user_id, "operator"))
                card_user = await gather.gather_data_for_group(await RedisStoreg().get_details_call(user_id,), status)
                comands = await CreateButton().comand_keyboard(user_id, )

                await bot.edit_message_text(chat_id=call.message.chat.id, message_id=massage_user, text=f"{card_user}",
                                            parse_mode="HTML", reply_markup=comands)
            elif types_of_reference == "appointment":
                gather = data_gather.Gather_appointment()
                r.hset(f'user{user_id}', 'status_appointment', 'take')
                r.hset(f'user{user_id}', 'status', 'take')
                r.hset(f"user{user_id}", 'operator_appointment', f'@{call.from_user.username}')
                await save_to_db(Appointments, user_id, "status", )
                massage_user = await RedisStoreg().get_user_detail(user_id, "index_message_appointment")
                phone = await RedisStoreg().get_user_detail(user_id, "phone_telega")
                username = await RedisStoreg().get_user_detail(user_id, "username")
                status = await gather.status(user_id)
                card_user = await gather.to_group(user_id)
                comands = await CreateButton().comand_keyboard(user_id)
                await bot.edit_message_text(chat_id=call.message.chat.id, message_id=massage_user,
                                            text=f"{status}\n{card_user}",
                                            parse_mode="HTML", reply_markup=comands)
            elif types_of_reference == "intervention":
                gather = data_gather.Gather_intervantion()
                r.hset(f'user{user_id}', 'status_intervention', 'take')
                r.hset(f'user{user_id}', 'status', 'take')
                r.hset(f"user{user_id}", 'operator_intervention', f'@{call.from_user.username}')
                await save_to_db(Intervention, user_id, "status", )

                massage_user = await RedisStoreg().get_user_detail(user_id, "index_message_appointment")
                status = await gather.status(user_id)
                card_user = await gather.to_group(user_id)
                comands = await CreateButton().comand_keyboard(user_id, )

                await bot.edit_message_text(chat_id=call.message.chat.id, message_id=massage_user,
                                            text=f"{status}\n{card_user}",
                                            parse_mode="HTML", reply_markup=comands)
            else:
                logger.error(f"wrong types_of_reference: {types_of_reference}")
        elif data.get('button') == 'confirmed':
            if types_of_reference == "aid":
                gather = data_gather.Gather()
                r.hset(f'user{user_id}', 'status_coll', 'close')
                r.hset(f'user{user_id}', 'status', 'confirmed')
                r.hset(f"user{user_id}", 'operator', f'@{call.from_user.username}')
                await save_to_db(AidCalls, user_id, "status", )

                massage_user = await RedisStoreg().get_user_detail(user_id, "index_message")
                status = await gather.status(await RedisStoreg().get_user_detail(user_id, "status_coll"),
                                             await RedisStoreg().get_user_detail(user_id, "operator"))
                card_user = (call.message.html_text).replace("⏳<b>В ОБРОБЦІ</b>⏳\n\n", "")
                comands = await CreateButton().comand_keyboard(user_id, )
                await save_to_db(AidCalls, user_id, "chat")
                await bot.edit_message_text(chat_id=call.message.chat.id, message_id=massage_user, text=f"{status}\n{card_user}",
                                            parse_mode="HTML", reply_markup=comands)
            elif types_of_reference == "appointment":
                gather = data_gather.Gather_appointment()
                r.hset(f'user{user_id}', 'status_appointment', 'close')
                r.hset(f'user{user_id}', 'status', 'confirmed')
                r.hset(f"user{user_id}", 'operator_appointment', f'@{call.from_user.username}')
                await save_to_db(Appointments, user_id, "status", )

                massage_user = await RedisStoreg().get_user_detail(user_id, "index_message_appointment")
                status = await gather.status(user_id)
                card_user = (call.message.html_text).replace("⏳<b>В ОБРОБЦІ</b>⏳\n\n", "")
                comands = await CreateButton().comand_keyboard(user_id, )

                await save_to_db(Appointments, user_id, "chat")
                await bot.edit_message_text(chat_id=call.message.chat.id, message_id=massage_user,
                                            text=f"{status}\n{card_user}",
                                            parse_mode="HTML", reply_markup=comands)
                await bot.send_animation(chat_id=call.message.chat.id, animation=get_random_gif())
            elif types_of_reference == "intervention":
                gather = data_gather.Gather_intervantion()
                r.hset(f'user{user_id}', 'status_intervention', 'close')
                r.hset(f'user{user_id}', 'status', "confirmed")
                r.hset(f"user{user_id}", 'operator_intervention', f'@{call.from_user.username}')
                await save_to_db(Intervention, user_id, "status", )

                massage_user = await RedisStoreg().get_user_detail(user_id, "index_message_appointment")
                status = await gather.status(user_id)
                card_user = (call.message.html_text).replace("⏳<b>В ОБРОБЦІ</b>⏳\n\n", "")
                comands = await CreateButton().comand_keyboard(user_id, )
                await save_to_db(Intervention, user_id, 'chat')

                await bot.edit_message_text(chat_id=call.message.chat.id, message_id=massage_user,
                                            text=f"{status}\n{card_user}",
                                            parse_mode="HTML", reply_markup=comands)
        elif data.get('button') == 'rejected':
            if types_of_reference == "aid":
                gather = data_gather.Gather()
                r.hset(f'user{user_id}', 'status_coll', 'rejected')
                r.hset(f'user{user_id}', 'status', "rejected")
                r.hset(f"user{user_id}", 'operator', f'@{call.from_user.username}')
                await save_to_db(AidCalls, user_id, "status", )

                massage_user = await RedisStoreg().get_user_detail(user_id, "index_message")

                status = await gather.status(await RedisStoreg().get_user_detail(user_id, "status_coll"),
                                             await RedisStoreg().get_user_detail(user_id, "operator"))
                card_user = (call.message.html_text).replace("⏳<b>В ОБРОБЦІ</b>⏳\n\n", "")
                comands = await CreateButton().comand_keyboard(user_id, )
                await save_to_db(AidCalls, user_id, "chat")
                await bot.edit_message_text(chat_id=call.message.chat.id, message_id=massage_user, text=f"{status}\n{card_user}",
                                            parse_mode="HTML", reply_markup=comands)
            elif types_of_reference == "appointment":
                gather = data_gather.Gather_appointment()
                r.hset(f'user{user_id}', 'status_appointment', 'rejected')
                r.hset(f'user{user_id}', 'status', "rejected")
                r.hset(f"user{user_id}", 'operator_appointment', f'@{call.from_user.username}')
                await save_to_db(Appointments, user_id, "status", )


                massage_user = await RedisStoreg().get_user_detail(user_id, "index_message_appointment")
                status = await gather.status(user_id)
                card_user = (call.message.html_text).replace("⏳<b>В ОБРОБЦІ</b>⏳\n\n", "")
                comands = await CreateButton().comand_keyboard(user_id, )

                await save_to_db(Appointments, user_id, "chat")
                await bot.edit_message_text(chat_id=call.message.chat.id, message_id=massage_user,
                                            text=f"{status}\n{card_user}",
                                            parse_mode="HTML", reply_markup=comands)
            elif types_of_reference == "intervention":
                gather = data_gather.Gather_intervantion()
                r.hset(f'user{user_id}', 'status_intervention', 'rejected')
                r.hset(f'user{user_id}', 'status', "rejected")
                r.hset(f"user{user_id}", 'operator_intervention', f'@{call.from_user.username}')
                await save_to_db(Intervention, user_id, "status", )

                massage_user = await RedisStoreg().get_user_detail(user_id, "index_message_appointment")
                status = await gather.status(user_id)
                card_user = (call.message.html_text).replace("⏳<b>В ОБРОБЦІ</b>⏳\n\n", "")
                comands = await CreateButton().comand_keyboard(user_id, )
                await save_to_db(Intervention, user_id, "chat")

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
                r.hset(f'user{user_id}', 'status', 'block')
                r.hset(f"user{user_id}", 'operator', f'@{call.from_user.username}')
                await save_to_db(AidCalls, user_id, "status", )

                status = await gather.status(await RedisStoreg().get_user_detail(user_id, "status_coll"),
                                             await RedisStoreg().get_user_detail(user_id, "operator"))
                card_user = await gather.gather_data_for_group(await RedisStoreg().get_details_call(user_id, ), status)
                comands = await CreateButton().comand_keyboard(user_id, )

                await bot.edit_message_text(chat_id=call.message.chat.id, message_id=massage_user, text=f"{card_user}",
                                            parse_mode="HTML", reply_markup=comands)
            elif types_of_reference == "appointment":
                massage_user = await RedisStoreg().get_user_detail(user_id, "index_message_appointment")
                user.ban = True
                user.ban_id = int(massage_user)
                await sync_to_async(user.save)()
                gather = data_gather.Gather_appointment()

                r.hset(f'user{user_id}', 'status_appointment', 'block')
                r.hset(f'user{user_id}', 'status', 'block')
                r.hset(f"user{user_id}", 'operator_appointment', f'@{call.from_user.username}')
                await save_to_db(Appointments, user_id, "status", )

                status = await gather.status(user_id)
                card_user = await gather.to_group(user_id)
                comands = await CreateButton().comand_keyboard(user_id, )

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
                r.hset(f'user{user_id}', 'status', 'block')
                r.hset(f"user{user_id}", 'operator_intervention', f'@{call.from_user.username}')
                await save_to_db(Intervention, user_id, "status", )

                status = await gather.status(user_id)
                card_user = await gather.to_group(user_id)
                comands = await CreateButton().comand_keyboard(user_id, )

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
                r.hset(f'user{user_id}', 'status', 'take')

                r.hset(f"user{user_id}", 'operator', f'@{call.from_user.username}')
                await save_to_db(AidCalls, user_id, "status", )


                status = await gather.status(await RedisStoreg().get_user_detail(user_id, "status_coll"),
                                             await RedisStoreg().get_user_detail(user_id, "operator"))
                card_user = await gather.gather_data_for_group(await RedisStoreg().get_details_call(user_id, ), status)
                comands = await CreateButton().comand_keyboard(user_id, )

                await bot.edit_message_text(chat_id=call.message.chat.id, message_id=massage_user, text=f"{card_user}",
                                            parse_mode="HTML", reply_markup=comands)
            elif types_of_reference == "appointment":
                massage_user = user.ban_id
                user.ban = False
                await sync_to_async(user.save)()
                gather = data_gather.Gather_appointment()

                r.hset(f'user{user_id}', 'status_appointment', 'open')
                r.hset(f'user{user_id}', 'status', 'take')
                r.hset(f"user{user_id}", 'operator_appointment', f'@{call.from_user.username}')
                await save_to_db(Appointments, user_id, "status", )

                status = await gather.status(user_id)
                card_user = await gather.to_group(user_id)
                comands = await CreateButton().comand_keyboard(user_id, )

                await bot.edit_message_text(chat_id=call.message.chat.id, message_id=massage_user,
                                            text=f"{status}\n{card_user}",
                                            parse_mode="HTML", reply_markup=comands)
            elif types_of_reference == "intervention":
                massage_user = user.ban_id
                user.ban = False
                await sync_to_async(user.save)()
                gather = data_gather.Gather_intervantion()

                r.hset(f'user{user_id}', 'status_intervention', 'open')
                r.hset(f'user{user_id}', 'status', 'take')
                r.hset(f"user{user_id}", 'operator_intervention', f'@{call.from_user.username}')
                await save_to_db(Appointments, user_id, "status", )

                status = await gather.status(user_id)
                card_user = await gather.to_group(user_id)
                comands = await CreateButton().comand_keyboard(user_id, )

                await bot.edit_message_text(chat_id=call.message.chat.id, message_id=massage_user,
                                            text=f"{status}\n{card_user}",
                                            parse_mode="HTML", reply_markup=comands)
        elif data.get('button') == "in_chat":
            r.hset(f"user{user_id}", 'open_operator_chat_id', call.message.chat.id)
            r.hset(f"user{call.from_user.id}", 'open_user_chat_id', user_id)
            r.hset(f"user{call.from_user.id}", 'message_text', call.message.html_text)
            r.hset(f"user{call.from_user.id}", 'message_id', call.message.message_id)
            remove_keyboard = KBRemove()
            keyboard = KB(resize_keyboard=True, row_width=1)
            btn_1 = RB(text=buttons.close_chat)
            keyboard.row(btn_1, )

            await bot.set_state(call.from_user.id, MyStates.operator_in_chat, chat_id=call.message.chat.id)
            await bot.send_message(call.message.chat.id, text_of_messages.text_admin_8, reply_markup=keyboard, )
            await bot.send_message(user_id, f"<b>{text_of_messages.text_admin_11}</b>",
                                   parse_mode="HTML",
                                   reply_markup=remove_keyboard)

    @bot.message_handler(state=MyStates.operator_in_chat, func=lambda msg: msg.text in {buttons.close_chat, })
    @logger.catch
    async def close_chat_operator(self):

        chat = ""
        open_user_chat_id = await RedisStoreg().get_user_detail(self.from_user.id, 'open_user_chat_id')
        message_id = await RedisStoreg().get_user_detail(self.from_user.id, "message_id")
        comands = await CreateButton().comand_keyboard(open_user_chat_id)
        message_text = await RedisStoreg().get_user_detail(self.from_user.id, 'message_text')
        chat_dict_json = await RedisStoreg().get_user_detail(open_user_chat_id, "chat", "chat")
        if chat_dict_json:
            chat_dict = json.loads(chat_dict_json)
            for sender, message in chat_dict.items():
                 chat += f"<b>{sender}</b>\n{message}\n"

        keyboard = KB(resize_keyboard=True, row_width=1)
        btn_1 = RB(text=buttons.main_menu)
        keyboard.row(btn_1, )

        await RedisStoreg().save_chat_to_db(open_user_chat_id)

        remove_keyboard = KBRemove()

        chat = self.chat.id if hasattr(self.chat, 'id') and self.chat.id else self.message.chat.id
        await bot.send_message(self.chat.id, f"<b>{text_of_messages.text_admin_9}</b>",
                               parse_mode="HTML",
                               reply_markup=remove_keyboard)
        await bot.send_message(chat, f"<b>{text_of_messages.text_admin_10}</b>",
                               parse_mode="HTML", reply_markup=keyboard)
        await bot.edit_message_text(chat_id=chat, message_id=message_id,
                                    text=f"{message_text}\n\n{chat}",
                                    parse_mode="HTML", reply_markup=comands)
        await bot.delete_state(self.from_user.id, self.chat.id)
        await bot.delete_state(int(open_user_chat_id), int(open_user_chat_id))
        await bot.set_state(open_user_chat_id, MyStates.user_is_waiting, chat_id=open_user_chat_id)
        r.delete(f'chatuser{open_user_chat_id}')
        await bot.send_animation(chat_id=self.chat.id, animation=get_random_gif())

    @bot.message_handler(state=MyStates.operator_in_chat)
    @logger.catch
    async def in_chat(self):
        open_user_chat_id = int(await RedisStoreg().get_user_detail(self.from_user.id, 'open_user_chat_id'))
        await bot.send_message(open_user_chat_id, self.text, )
        await bot.set_state(open_user_chat_id, MyStates.user_in_chat, chat_id=open_user_chat_id)
        await RedisStoreg().save_chat(open_user_chat_id, "Operator", self.text)

    @bot.message_handler(state=MyStates.user_in_chat)
    @logger.catch
    async def in_chat(self):
        open_operator_chat_id = await RedisStoreg().get_user_detail(self.from_user.id, 'open_operator_chat_id')
        index_message = await RedisStoreg().get_user_detail(self.from_user.id, "index_message") if not "" else await RedisStoreg().get_user_detail(self.from_user.id, "index_message_appointment")
        await bot.send_message(open_operator_chat_id, f"<b>{self.from_user.first_name}</b> \n\n{self.text}", parse_mode="HTML", reply_to_message_id=index_message)
        await RedisStoreg().save_chat(self.from_user.id, self.from_user.first_name, self.text)

    @bot.message_handler(state=MyStates.user_is_waiting)
    @logger.catch
    async def user_is_waiting(self):
        await bot.send_message(self.chat.id, text_of_messages.text_admin_12)

    @bot.message_handler(func=lambda message: True)
    async def initialize_chat(self):
        latest_record = await get_latest_record('some_user_id')
        if latest_record[1] == "appointment":






