from loguru import logger
import redis


from asgiref.sync import sync_to_async


from telebot.types import ReplyKeyboardMarkup as KB
from telebot.types import KeyboardButton as RB
from telebot.asyncio_handler_backends import State, StatesGroup, ContinueHandling

from telegram_bot.models import UsersBot
from telegram_bot.models import Intervention
import telegram_bot.bot.text_of_messages as text_of_messages
import telegram_bot.bot.buttons as buttons
from telegram_bot.bot.redis_manager import RedisStoreg
import telegram_bot.bot.services.data_gather as data_gather
from telegram_bot.bot.services.phone_validator import validate_phone_number

from Medikom.settings import GROUP_INTERVENTION
from Medikom.settings import DEBUG
from telegram_bot.bot.keyboards_manager import CreateButton

from telegram_bot.bot.bot_apps.contacts import MyStates as MyStates_contacts
import environ


env = environ.Env()

if DEBUG:
    redis_url = "redis://localhost:6379"
else:
    redis_url = env("REDIS_URL", default="redis://localhost:6379")

r = redis.from_url(redis_url, ssl_cert_reqs=None)



class MyStates(StatesGroup):
    intervention_coments = State()
    intervention_coments_edit = State()
    intervention_specialist = State()
    intervention_specialist_edit = State()
    intervention_user_name_edit = State()
    intervention_phone_edit = State()
    intervention_phone_edit = State()




@logger.catch
def setup(bot):
    @bot.message_handler(func=lambda msg: msg.text in {buttons.intervention, })  # Записатися на прийом до лікаря
    async def intervention(self):
        r.set(f'state{self.from_user.id}', 'intervention')
        user = await sync_to_async(UsersBot.objects.get)(from_user_id=self.from_user.id)
        if user.ban:
            await bot.send_message(self.chat.id,
                                   text_of_messages.pg_1_2_ban)  # "Вибачте ваш акаунт було заблоковано Адміністрацією"
        else:
            keyboard = KB(resize_keyboard=True, row_width=1)
            btn_1 = RB(text=buttons.contact_to_manager, request_contact=True)  # 'Передати контакт менеджеру'
            btn_2 = RB(text=buttons.cancel)

            keyboard.row(btn_1, )
            keyboard.row(btn_2, )

            await bot.delete_state(self.from_user.id, self.chat.id)
            await bot.send_message(self.chat.id, text_of_messages.text_intervantion_3, parse_mode="Markdown",
                                   reply_markup=keyboard, )

    @bot.message_handler(state=MyStates_contacts.intervention_specialist)
    @bot.message_handler(state=MyStates.intervention_specialist)
    @logger.catch
    async def intervention_specialist(self):
        if self.text == buttons.previous_button_3:
            return ContinueHandling()
        else:
            keyboard = KB(resize_keyboard=True, row_width=1)
            btn_1 = RB(text=buttons.previous_button_3)

            keyboard.row(btn_1, )

        if self.text == buttons.appointment_address:
            r.hset(f"user{self.from_user.id}", 'previous step', 'edit_intervention')
            await bot.delete_state(self.from_user.id, self.chat.id)
            await bot.set_state(self.chat.id, MyStates.intervention_coments_edit)
        else:
            if self.text != '_':
                r.hset(f'user{self.from_user.id}', 'intervention_specialist', self.text)
            r.hset(f"user{self.from_user.id}", 'previous step', 'previous_contact')
            await bot.delete_state(self.from_user.id, self.chat.id)
            await bot.set_state(self.chat.id, MyStates.intervention_coments)
        await bot.send_message(self.chat.id, text_of_messages.text_intervantion_1, parse_mode="Markdown",
                               reply_markup=keyboard, )

    @bot.message_handler(state=MyStates.intervention_coments)
    @logger.catch
    async def intervention_coments(self):
        user_id = self.from_user.id
        if self.text == buttons.previous_button_3:
            return ContinueHandling()
        else:

            if self.text != buttons.thats_right:
                r.hset(f"user{self.from_user.id}", 'previous step', 'appointment_time')
                r.hset(f"user{self.from_user.id}", 'intervention_coments', self.text)
                if self.text != '_':
                    r.hset(f"user{self.from_user.id}", 'intervention_coments', self.text)

            intervention_coments = await RedisStoreg().get_user_detail(user_id, "intervention_coments")

            keyboard = KB(resize_keyboard=True, row_width=1)
            btn_1 = RB(text=buttons.аccept_the_intervention, )
            btn_2 = RB(text=buttons.edit_intervention)
            btn_4 = RB(text=buttons.cancel)

            keyboard.row(btn_1, )
            keyboard.row(btn_2, )
            keyboard.row(btn_4, )
            gather = data_gather.Gather_intervantion()

            text_to_user = await gather.for_chack(user_id)
            await bot.delete_state(self.from_user.id, self.chat.id)
            message_to_delet = await bot.send_message(self.chat.id, f"{text_of_messages.text_intervantion_2}\n\n"
                                                                    f"{text_to_user}", parse_mode="HTML",
                                                      reply_markup=keyboard, )
            await RedisStoreg().save_message_to_dellet(self.from_user.id, message_to_delet.id)


    @bot.message_handler(func=lambda msg: msg.text in {buttons.edit_intervention, })
    @bot.message_handler(state=MyStates.intervention_user_name_edit)
    @bot.message_handler(state=MyStates.intervention_specialist_edit)
    @bot.message_handler(state=MyStates.intervention_phone_edit)
    @bot.message_handler(state=MyStates.intervention_coments_edit)
    @logger.catch
    async def edit_intervention(self):
        if self.text == buttons.previous_button_3:
            return ContinueHandling()
        else:
            if self.text != "_":
                current_state = await bot.get_state(self.from_user.id, chat_id=self.chat.id)
                if current_state == str(MyStates.intervention_user_name_edit):
                    name_split = self.text.split()
                    last_name = name_split[0]
                    middle_name = lambda: name_split[2] if len(name_split) == 3 else ""
                    first_name = name_split[1]
                    r.hset(f"user{self.from_user.id}", 'intervention_first_name', first_name)
                    r.hset(f"user{self.from_user.id}", 'intervention_last_name', last_name)
                    r.hset(f"user{self.from_user.id}", 'intervention_middle_name', middle_name())

                elif current_state == str(MyStates.intervention_specialist_edit):
                    r.hset(f"user{self.from_user.id}", 'intervention_specialist', self.text)

                elif current_state == str(MyStates.intervention_phone_edit):
                    valid, number, info_country = await validate_phone_number(self.text)
                    if valid:
                        r.hset(f"user{self.from_user.id}", 'phone_telega', number)
                    else:
                        await bot.send_message(self.chat.id, text_of_messages.text_admin_14)
                        return await edit_intervention_phone(self)


                elif current_state == str(MyStates.intervention_coments_edit):
                    r.hset(f'user{self.from_user.id}', 'intervention_coments', self.text)

            gather = data_gather.Gather_intervantion()

            text_to_user = await gather.for_chack(self.from_user.id)
            keyboard = KB(resize_keyboard=True, row_width=1)
            btn_1 = RB(text=buttons.intervention_user_name)
            btn_2 = RB(text=buttons.intervention_specialist)
            btn_3 = RB(text=buttons.intervention_phone)
            btn_4 = RB(text=buttons.intervention_coments)
            btn_5 = RB(text=buttons.аccept_the_intervention)
            keyboard.row(btn_1, btn_2)
            keyboard.row(btn_3, btn_4)
            keyboard.row(btn_5, )
            dell_message = await RedisStoreg().get_message_to_dellet(self.from_user.id)
            if dell_message:
                await bot.delete_message(self.chat.id, dell_message)
            await bot.delete_state(self.from_user.id, self.chat.id)
            message_to_delet = await bot.send_message(self.chat.id, f"{text_of_messages.text_intervantion_6}{text_to_user}",
                                                      parse_mode="HTML",
                                                      reply_markup=keyboard, )
            await RedisStoreg().save_message_to_dellet(self.from_user.id, message_to_delet.id)

    @bot.message_handler(func=lambda msg: msg.text in {buttons.intervention_phone})
    @logger.catch
    async def edit_intervention_phone(self):
        r.hset(f"user{self.from_user.id}", 'previous step', 'edit_intervention')
        keyboard = KB(resize_keyboard=True, row_width=1)
        btn_1 = RB(text=buttons.previous_button_3)
        keyboard.row(btn_1, )

        await bot.delete_state(self.from_user.id, self.chat.id)
        await bot.set_state(self.chat.id, MyStates.intervention_phone_edit)
        await bot.send_message(self.chat.id, text_of_messages.pg_13_phone, parse_mode="Markdown",
                               reply_markup=keyboard, )

    @bot.message_handler(func=lambda msg: msg.text in {buttons.intervention_user_name})
    @logger.catch
    async def appointment_user_name(self):
        r.hset(f"user{self.from_user.id}", 'previous step', 'edit_intervention')
        keyboard = KB(resize_keyboard=True, row_width=1)
        btn_1 = RB(text=buttons.previous_button_3)
        keyboard.row(btn_1, )

        await bot.delete_state(self.from_user.id, self.chat.id)
        await bot.set_state(self.chat.id, MyStates.intervention_user_name_edit)
        await bot.send_message(self.chat.id, text_of_messages.pg_12_name, parse_mode="Markdown",
                               reply_markup=keyboard, )

    @bot.message_handler(func=lambda msg: msg.text in {buttons.intervention_coments})
    @logger.catch
    async def appointment_user_name(self):
        r.hset(f"user{self.from_user.id}", 'previous step', 'edit_intervention')
        keyboard = KB(resize_keyboard=True, row_width=1)
        btn_1 = RB(text=buttons.previous_button_3)
        keyboard.row(btn_1, )

        await bot.delete_state(self.from_user.id, self.chat.id)
        await bot.set_state(self.chat.id, MyStates.intervention_coments_edit)
        await bot.send_message(self.chat.id, text_of_messages.text_intervantion_1, parse_mode="Markdown",
                               reply_markup=keyboard, )

    @bot.message_handler(func=lambda msg: msg.text in {buttons.intervention_specialist})
    async def previous_contact(self):
        if self.text != buttons.intervention_specialist:
            r.hset(f"user{self.from_user.id}", 'previous step', 'intervention')

        keyboard = KB(resize_keyboard=True, row_width=1)
        btn_1 = RB(text=buttons.gynecological_surgery, )  # 'Оперативна гінекологія'
        btn_2 = RB(text=buttons.urology_surgery, )  # 'Оперативна урологія'
        btn_3 = RB(text=buttons.ent_surgery, )  # 'ЛОР - операції'
        btn_4 = RB(text=buttons.general_surgery, )  # 'Загальна хірургія'
        btn_5 = RB(text=buttons.operative_plastic_surgery, )  # 'Пластична хірургія'
        btn_6 = RB(text=buttons.operative_traumatology, )  # 'Оперативна травматологія'
        btn_7 = RB(text=buttons.didnt_find_the_right_direction, )  # 'Не знайшли потрібний напрямок?'

        if self.text == buttons.intervention_specialist:
            btn_8 = RB(text=buttons.previous_button_3, )
        else:
            btn_8 = RB(text=buttons.cancel, )  # 'Відмінити

        keyboard.row(btn_1, )
        keyboard.row(btn_2, )
        keyboard.row(btn_3, )
        keyboard.row(btn_4, )
        keyboard.row(btn_5, )
        keyboard.row(btn_6, )
        keyboard.row(btn_7, )
        keyboard.row(btn_8, )

        await bot.delete_state(self.from_user.id, self.chat.id)
        await bot.set_state(self.chat.id, MyStates.intervention_specialist_edit)
        await bot.send_message(self.chat.id, text_of_messages.pg_2_chous_option, parse_mode="Markdown",
                               reply_markup=keyboard, )

    @bot.message_handler(func=lambda msg: msg.text in {buttons.аccept_the_intervention})
    @logger.catch
    async def аccept_the_intervention(self):
        user_id = self.from_user.id
        user = await sync_to_async(UsersBot.objects.get)(from_user_id=self.from_user.id)
        if user.ban:
            await bot.send_message(self.chat.id,
                                   text_of_messages.pg_1_2_ban)  # "Вибачте ваш акаунт було заблоковано Адміністрацією"
        else:
            r.hset(f"user{self.from_user.id}", 'status_intervention', "open")
            r.hset(f"user{self.from_user.id}", 'status', "open")
            r.hset(f'user{self.from_user.id}', 'types_of_reference', "intervention")
            gather = data_gather.Gather_intervantion()

            status_apmnt = await gather.status(user_id)
            text_to_user = await gather.to_group(user_id)
            comands = await CreateButton().comand_keyboard(user_id)
            user_details = await RedisStoreg().get_details_call(self.from_user.id)

            keyboard = KB(resize_keyboard=True, row_width=1)
            btn_1 = RB(text=buttons.main_menu)
            keyboard.row(btn_1, )

            await bot.delete_state(self.from_user.id, self.chat.id)
            await bot.send_message(self.chat.id, f"{text_of_messages.pg_14_DONE}", reply_markup=keyboard)
            index = await bot.send_message(GROUP_INTERVENTION, f"{status_apmnt}\n{text_to_user}", reply_markup=comands,
                                           parse_mode="HTML", )
            intervention = await sync_to_async(Intervention.objects.create)(
                first_name=user_details.get('intervention_first_name', ''),
                last_name=user_details.get('intervention_last_name', ''),
                middle_name=user_details.get('intervention_middle_name', ''),
                operator_intervention=user_details.get('operator_intervention', ''),
                intervention_coments=user_details.get('intervention_coments', ''),
                intervention_specialist=user_details.get('appointment_specialist', ''),
                phone=user_details.get('phone_telega', ''),
                index_message=index.id,
                user=user
            )

            r.hset(f"user{self.from_user.id}", 'index_message_appointment', index.id)
            r.hset(f"user{self.from_user.id}", 'chat_uuid', intervention.id)





    function_map = {
        'intervention': intervention,
        'previous_contact': previous_contact,
        'intervention_specialist': intervention_specialist,
        'edit_intervention': edit_intervention,
    }

    @logger.catch
    @bot.message_handler(func=lambda msg: msg.text in {buttons.previous_button_3})
    async def previous_step(self):
        previous = await RedisStoreg().get_user_detail(self.from_user.id, 'previous step')
        if previous in function_map:
            self.text = "_"
            await function_map[previous](self)
        else:
            logger.error(f'Function {previous} not found')
