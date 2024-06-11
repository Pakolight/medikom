import json

from telebot.asyncio_handler_backends import State, StatesGroup, ContinueHandling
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
from telegram_bot.bot.buttons import all_buttons
from telegram_bot.models import UsersBot, Appointments, AidCalls, Intervention

from telebot.types import ReplyKeyboardMarkup as KB
from telebot.types import ReplyKeyboardRemove as KBRemove
from telebot.types import KeyboardButton as RB
from telebot.asyncio_helper import ApiTelegramException


from Medikom.settings import DEBUG
from Medikom.settings import GROUP_HOSPITALIZATION, GROUP_APPOINTMENTS, GROUP_AID_CALL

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
            r.hset(f"user{call.from_user.id}", 'message_id', call.message.message_id)
            remove_keyboard = KBRemove()
            await bot.set_state(call.from_user.id, MyStates.operator_in_chat, chat_id=call.message.chat.id, )
            await bot.send_message(call.message.chat.id,
                                   text_of_messages.text_admin_8,
                                   reply_markup=remove_keyboard,
                                   parse_mode="HTML")
        elif data.get('button') == "forward":
            massage_user = await RedisStoreg().get_user_detail(user_id, "index_message_appointment")
            comands = await CreateButton().comand_keyboard(user_id, )

            await bot.send_message(GROUP_HOSPITALIZATION, call.message.html_text, parse_mode="HTML")
            await bot.edit_message_text(chat_id=call.message.chat.id, message_id=massage_user,
                                        text=f"⬆️ПЕРЕСЛАНО⬆️\n\n{call.message.html_text}",
                                        parse_mode="HTML", reply_markup=comands)

    async def get_chat(open_user_chat_id, ):
        chat = ""
        chat_dict_json = await RedisStoreg().get_user_detail(open_user_chat_id, "chat", "chat")
        if chat_dict_json:
            chat_dict = json.loads(chat_dict_json)
            for sender, message in chat_dict.items():
                chat += f"<b>{sender}</b>\n{message}\n"
        await RedisStoreg().save_chat_to_redis(open_user_chat_id)
    @bot.message_handler(state=MyStates.operator_in_chat)
    @logger.catch
    async def operator_in_chat(self):
        open_user_chat_id = int(await RedisStoreg().get_user_detail(self.from_user.id, 'open_user_chat_id'))
        await bot.send_message(open_user_chat_id, self.text, )
        await bot.delete_state(self.from_user.id, self.chat.id)
        await bot.delete_state(int(open_user_chat_id), str(open_user_chat_id))

    @bot.message_handler(state=MyStates.user_in_chat)
    @logger.catch
    async def user_in_chat(self):
        comands = await CreateButton().comand_keyboard_chating(self.from_user.id, )
        latest_record = await get_latest_record(self.from_user.id)
        open_operator_chat_id = await RedisStoreg().get_user_detail(self.from_user.id, 'open_operator_chat_id')
        try:
            message_to_delete = await RedisStoreg().get_message_to_dellet(self.from_user.id)
            await bot.delete_message(open_operator_chat_id, int(message_to_delete))
        except ApiTelegramException as e:
            pass
        if open_operator_chat_id:
            try:
                message_to_delete = await RedisStoreg().get_message_to_dellet(self.from_user.id)
                await bot.delete_message(open_operator_chat_id, int(message_to_delete))
            except ApiTelegramException as e:
                pass
        message_text = self.html_text
        chat = get_chat(self.chat.id)
        message_to_delete = await bot.send_message(chat_id=open_operator_chat_id,
                               text=text_of_messages.text_admin_15,
                               reply_to_message_id=str(latest_record[0].index_message), reply_markup=comands)
        await bot.edit_message_text(chat_id=self.chat.id, message_id=message_id,
                                    text=f"{message_text}\n\n{chat}",
                                    parse_mode="HTML", reply_markup=comands)
        await RedisStoreg().save_message_to_dellet(self.from_user.id, message_to_delete.id)


        # Обработка различных типов содержимого
        if self.content_type == 'text':
            await bot.forward_message(open_operator_chat_id, self.chat.id, self.message_id)
        elif self.content_type == 'photo':
            await bot.send_photo(open_operator_chat_id, self.photo[-1].file_id, caption=self.caption, reply_to_message_id=str(latest_record[0].index_message))
        elif self.content_type == 'video':
            await bot.send_video(open_operator_chat_id, self.video.file_id, caption=self.caption, reply_to_message_id=str(latest_record[0].index_message))
        elif self.content_type == 'document':
            await bot.send_document(open_operator_chat_id, self.document.file_id, caption=self.caption, reply_to_message_id=str(latest_record[0].index_message))
        elif self.content_type == 'audio':
            await bot.send_audio(open_operator_chat_id, self.audio.file_id, caption=self.caption, reply_to_message_id=str(latest_record[0].index_message))
        elif self.content_type == 'voice':
            await bot.send_voice(open_operator_chat_id, self.voice.file_id, caption=self.caption, reply_to_message_id=str(latest_record[0].index_message))
        elif self.content_type == 'sticker':
            await bot.send_sticker(open_operator_chat_id, self.sticker.file_id, reply_to_message_id=str(latest_record[0].index_message))
        else:
            await bot.send_message(open_operator_chat_id, f"Unsupported message type: {self.content_type}")
            # await bot.delete_state(self.from_user.id, self.chat.id)




    @bot.message_handler(func=lambda msg: msg.text not in all_buttons )
    @bot.message_handler(content_types=['photo'])
    @bot.message_handler(content_types=['video'])
    @bot.message_handler(content_types=['document'])
    @bot.message_handler(content_types=['audio'])
    @bot.message_handler(content_types=['voice'])
    @bot.message_handler(content_types=['sticker'])
    async def contact_with_operator(self):
        chat = {"intervention": int(GROUP_HOSPITALIZATION), "appointment": int(GROUP_APPOINTMENTS), "aidcall": int(GROUP_AID_CALL)}
        state = await bot.get_state(self.from_user.id, self.chat.id)
        if self.chat.id in chat.values():
            return ContinueHandling()
        if state is None:
            latest_record = await get_latest_record(self.from_user.id)
            if latest_record:
                chat = {"intervention": GROUP_HOSPITALIZATION, "appointment": GROUP_APPOINTMENTS, "aidcall": GROUP_AID_CALL}
                r.hset(f"user{self.from_user.id}", 'open_operator_chat_id', chat[f"{latest_record[1]}"])
                r.hset(f"user{self.from_user.id}", 'open_user_chat_id', self.from_user.id)
                r.hset(f"user{self.from_user.id}", 'message_id', latest_record[0].index_message)
                await bot.set_state(self.chat.id, MyStates.user_in_chat, chat_id=self.chat.id)
                await user_in_chat(self)
        else:
            return ContinueHandling()
        # else:
        #     await bot.delete_message(self.chat.id, "")

