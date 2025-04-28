from xml.etree.ElementInclude import include

from loguru import logger
import redis


from asgiref.sync import sync_to_async
from django.utils import timezone
import environ

import json
from datetime import datetime

from telebot.types import ReplyKeyboardMarkup as KB
from telebot.types import KeyboardButton as RB
from telebot.asyncio_handler_backends import State, StatesGroup, ContinueHandling

from telegram_bot.bot.buttons import chat_history
from telegram_bot.bot.services.data_gather import Gather
from telegram_bot.models import UsersBot
from telegram_bot.models import Appointments
import telegram_bot.bot.text_of_messages as text_of_messages
import telegram_bot.bot.buttons as buttons
from telegram_bot.bot.redis_manager import RedisStoreg
import telegram_bot.bot.services.data_gather as data_gather
from telegram_bot.bot.services.phone_validator import validate_phone_number
from telegram_bot.bot.keyboards_manager import CreateButton
from telegram_bot.bot.services.data_time_bot import DateTimeBot
from telegram_bot.bot.bot_apps.contacts import MyStates as MyStates_contacts
from telegram_bot.bot.services.elecs_utils.get_eleks_spz_time import get_available_slots, sort_slots_by_venue_id


from Medikom.settings import GROUP_APPOINTMENTS
from Medikom.settings import DEBUG



env = environ.Env()

if DEBUG:
    redis_url = "redis://localhost:6379"
else:
    redis_url = env("REDIS_URL", default="redis://localhost:6379")

r = redis.from_url(redis_url, )


class MyStates(StatesGroup):
    appointment_addres = State()
    appointment_addres_edit = State()
    appointment_coments = State()
    appointment_coments_edit = State()
    appointment_time = State()
    appointment_time_setmonth = State()
    appointment_time_settime = State()
    appointment_time_edit = State()
    appointment_specialist = State()
    appointment_specialist_edit = State()
    appointment_user_name_edit = State()
    appointment_phone_edit = State()
    appointment_eleks_outcome = State()

cabinets = buttons.cabinets



@logger.catch
def setup(bot):
    # services_for_adults = {
    #     buttons.gynecology: 702,  # No slots Гинекология
    #     buttons.urology: 26435,  # Урология
    #     buttons.pediatrics: None,  # Педиатрия (данные не указаны для взрослых)
    #     buttons.therapy: 775,  # Терапия
    #     buttons.ct: 1841,  #  No slots V КТ (отсутствуют данные)
    #     buttons.mrt: 26366,  # No slots V МРТ (отсутствуют данные)
    #     buttons.surgery_specialist: 799,  # No slots V Хирургия
    #     buttons.plastic_surgery: 25915,  #  No slots Пластическая хирургия
    #     buttons.mammalogy: 767,  #  No slots v Маммология
    #     buttons.gastroenterology: 24752,  #  No slots v Гастроэнтерология
    #     buttons.otolaryngology: 759,  # v Отоларингология
    #     buttons.traumatology: 791,  # v Травматология (отсутствуют данные)
    #     buttons.endocrinology: 801,  #  No slots V Эндокринология
    #     buttons.ophthalmology: 707,  # V Офтальмология
    #     buttons.neurology: 787,  # Неврология
    #     buttons.oncology: 26437,  #  No slots V Онкология (отсутствуют данные)
    #     buttons.pulmonology: 803,  #  No slots V Пульмонология
    #     buttons.rheumatology: 805,  #  No slots v Ревматология
    #     buttons.dermatology: 781,  # V Дерматология
    #     buttons.trichology: 25345  #  No slotsV Трихология
    # }

    # services_for_children = {
    #     buttons.gynecology: None,  # Гинекология (нет данных для детей)
    #     buttons.urology: 738,  # Урология
    #     buttons.pediatrics: 769,  # Педиатрия
    #     buttons.therapy: None,  # Терапия (нет данных для детей)
    #     buttons.ct: None,  # КТ (нет данных для детей)
    #     buttons.mrt: None,  # МРТ (нет данных для детей)
    #     buttons.surgery_specialist: 742,  # Хирургия
    #     buttons.plastic_surgery: None,  # Пластическая хирургия (нет данных для детей)
    #     buttons.mammalogy: None,  # Маммология (нет данных для детей)
    #     buttons.gastroenterology: 719,  # Гастроэнтерология
    #     buttons.otolaryngology: 759,  # Отоларингология
    #     buttons.traumatology: None,  # Травматология (нет данных для детей)
    #     buttons.endocrinology: 744,  # Эндокринология
    #     buttons.ophthalmology: 707,  # ! Офтальмология
    #     buttons.neurology: 731,  # Неврология
    #     buttons.oncology: None,  # Онкология (нет данных для детей)
    #     buttons.pulmonology: None,  # Пульмонология (нет данных для детей)
    #     buttons.rheumatology: None,  # Ревматология (нет данных для детей)
    #     buttons.dermatology: 723,  # Дерматология
    #     buttons.trichology: None  # Трихология (нет данных для детей)
    # }

    services_for_adults = {
        buttons.allergist: 1604,  # Консультація алерголога (кнопка: "Алерголог")
        buttons.allergist_repeat: 25000,  # Консультація алерголога повторна (кнопка: "Алерголог (повторно)")
        buttons.andrologist: 1805,  # Консультація андролога (кнопка: "Андролог")
        buttons.anesthesiologist: 1667,  # Консультація анестезіолога (кнопка: "Анестезіолог") !!!!нема слотив!!!!
        buttons.cardiologist: 785,  # Консультація кардіолога (кнопка: "Кардіолог")
        buttons.cytological_preparations: 1926,  # Консультація цитологічних препаратів (кнопка: "Цитологія") !!!!нема слотив!!!!
        buttons.dermatologist: 781,  # Консультація дерматолога (кнопка: "Дерматолог")
        buttons.adult_child_dermatologist_zakordonets: 24397,
        # Консультація дерматолога Закордонець (кнопка: "Дерматолог (Закордонець)") !!!!нема слотив!!!!
        buttons.endocrinologist_kvachenyuk: 2403,
        # Консультація ендокринолога Кваченюка (кнопка: "Ендокринолог (Кваченюк)") !!!!нема слотив!!!!
        buttons.endocrinologist_repeat: 24299,
        # Консультація ендокринолога повторна (кнопка: "Ендокринолог (повторно)")
        # buttons.emergency_doctor: 16692,  # Консультація лікаря невідкладних станів (кнопка: "Невідкладна допомога")
        buttons.endoscopist: 16706,  # Консультація лікаря ендоскопіста (кнопка: "Ендоскопіст") !!!!нема слотив!!!!
        buttons.gastroenterologist: 777,  # Консультація гастроентеролога (кнопка: "Гастроентеролог") !!!!нема слотив!!!!
        buttons.leading_gastroenterologist_hancheva: 26886,
        # Консультація Ганчевої (кнопка: "Гастроентеролог (Ганчева)") !!!!нема слотив!!!!
        # buttons.leading_gastroenterologist_therapist_vaskes_abanto: 26299,
        # Консультація Васкес Абанто (кнопка: "Васкес Абанто (Гастроентеролог)") !!!!нема слотив!!!!
        buttons.geneticist: 1694,  # Консультація генетика (кнопка: "Генетик")
        buttons.gynecologist: 25213,  # Консультація акушера-гінеколога (кнопка: "Гінеколог")
        buttons.leading_gynecologist_piskun: 25184,  # Консультація Піскун (кнопка: "Гінеколог (Піскун)") !!!!нема слотив!!!!
        buttons.gynecologist_endocrinologist_yashyna: 25401,
        # Консультація Яшиної (кнопка: "Гінеколог-Ендокринолог (Яшина)") !!!!нема слотив!!!!
        buttons.hematologist: 779,  # Консультація гематолога (кнопка: "Гематолог") !!!!нема слотив!!!!
        buttons.immunologist: 783,  # Консультація імунолога (кнопка: "Імунолог") !!!!нема слотив!!!!
        buttons.infectious_disease_specialist: 784,  # Консультація інфекціоніста (кнопка: "Інфекціоніст")
        buttons.mammologist: 767,  # Консультація мамолога (кнопка: "Мамолог")
        buttons.neurologist: 787,  # Консультація невролога (кнопка: "Невролог")
        buttons.neurologist_vertebrologist_expert_sahaya: 26914,
        # Консультація Сагая (кнопка: "Невролог-Вертебролог (Сагая)") !!!!нема слотив!!!!
        buttons.neurosurgeon: 2013,  # Консультація нейрохірурга (кнопка: "Нейрохірург") !!!!нема слотив!!!!
        buttons.otolaryngologist: 759,  # Консультація отоларинголога (ЛОР) (кнопка: "ЛОР (Отоларинголог)")
        buttons.leading_adult_child_otolaryngologist_vetrova: 26985,  # Консультація Вєтрової (кнопка: "ЛОР (Вєтрова)")
        buttons.adult_ophthalmologist: 707,  # Консультація офтальмолога дорослого (кнопка: "Офтальмолог (дорослі)")
        buttons.ophthalmologist_diagnostic: 706,  # Консультація офтальмолога діагностична (кнопка: "Діагностика зору")
        buttons.ophthalmologist_adult_child_mariukhnych: 25926,
        # Консультація Марюхніч (кнопка: "Офтальмолог (Марюхніч)")
        buttons.physiotherapist: 2430,  # Консультація фізіотерапевта (кнопка: "Фізіотерапевт")
        buttons.plastic_surgeon: 25915,  # Консультація пластичного хірурга (кнопка: "Пластичний хірург") !!!!нема слотив!!!!
        buttons.proctologist: 793,  # Консультація проктолога (кнопка: "Проктолог")
        buttons.psychologist: 24755,  # Консультація психолога (кнопка: "Психолог") !!!!нема слотив!!!!
        buttons.psychotherapist: 771,  # Консультація психотерапевта (кнопка: "Психотерапевт") !!!!нема слотив!!!!
        buttons.radiologist: 1634,  # Консультація рентгенолога (кнопка: "Рентгенолог") !!!!нема слотив!!!!
        buttons.rehabilitologist_inpatient: 25928,  # Консультація реабілітолога (кнопка: "Реабілітолог") !!!!нема слотив!!!!
        buttons.sexologist: 1688,  # Консультація сексопатолога (кнопка: "Сексопатолог")
        buttons.somnologist: 1606,  # Консультація сомнолога (кнопка: "Сомнолог")
        buttons.speech_therapist: 764,  # Консультація логопеда (кнопка: "Логопед")
        buttons.surgeon_plastic_surgeon_expert_avershyn: 25026,
        # Консультація хірурга Авершина (кнопка: "Хірург (Авершин)")
        buttons.therapist: 775,  # Консультація терапевта (кнопка: "Терапевт")
        buttons.therapist_expert_kelemen: 24244,
        # Консультація терапевта експерта Келемен (кнопка: "Терапевт (Келемен)")
        buttons.therapist_repeat: 776,  # Консультація терапевта - повторна (кнопка: "Терапевт (повторно)")
        buttons.leading_therapist: 25179,  # Консультація провідного терапевта (кнопка: "Провідний терапевт")
        buttons.leading_therapist_cardiologist_rudkovska: 25027,
        # Консультація Рудковської (кнопка: "Рудковська (Терапевт/Кардіолог)")
        buttons.urologist: 795,  # Консультація уролога (кнопка: "Уролог")
        buttons.urologist_expert_chorny: 26435,  # Консультація Чорного (кнопка: "Уролог (Чорний)")
        buttons.leading_urologist_savvin: 25615,  # Консультація Саввіна (кнопка: "Уролог (Саввін)")
        buttons.vascular_surgeon: 1608,  # Консультація судинного хірурга (кнопка: "Судинний хірург")
        buttons.vertebrologist: 1967  # Консультація вертебролога (кнопка: "Вертебролог")
    }

    services_for_children = {
        buttons.pediatric_allergist: 715,  # Консультація дитячого алерголога (кнопка: "Алерголог (дитячий)")
        buttons.leading_pediatric_endocrinologist_belingio: 24261,
        # Ендокринолог Белінгіо (кнопка: "Ендокринолог (Белінгіо)")
        buttons.pediatric_cardiologist: 729,  # Консультація дитячого кардіолога (кнопка: "Кардіолог (дитячий)")
        buttons.pediatric_dermatologist: 723,  # Консультація дитячого дерматолога (кнопка: "Дерматолог (дитячий)")
        buttons.pediatric_gastroenterologist: 719,
        # Консультація дитячого гастроентеролога (кнопка: "Гастроентеролог (дитячий)")
        buttons.pediatric_gynecologist: 2851,  # Консультація дитячого гінеколога (кнопка: "Гінеколог (дитячий)")
        buttons.pediatric_hematologist: 721,  # Консультація дитячого гематолога (кнопка: "Гематолог (дитячий)")
        buttons.pediatric_immunologist: 2793,  # Консультація дитячого імунолога (кнопка: "Імунолог (дитячий)")
        buttons.pediatric_infectious_diseases_specialist: 1898,
        # Дитячий інфекціоніст (кнопка: "Інфекціоніст (дитячий)")
        buttons.pediatric_medical_psychologist: 24740,  # Дитячий психолог (кнопка: "Психолог (дитячий)")
        buttons.pediatric_neurologist: 731,  # Консультація дитячого невролога (кнопка: "Невролог (дитячий)")
        buttons.pediatric_otolaryngologist: 1580,  # Консультація дитячого отоларинголога (кнопка: "ЛОР (дитячий)")
        buttons.pediatric_ophthalmologist: 709,  # Консультація дитячого офтальмолога (кнопка: "Офтальмолог (дитячий)")
        buttons.pediatric_phthisiatrician: 740,  # Консультація дитячого фтизіатра (кнопка: "Фтизіатр (дитячий)")
        buttons.pediatric_pulmonologist: 24875,  # Дитячий пульмонолог (кнопка: "Пульмонолог (дитячий)")
        buttons.pediatric_surgeon: 742,  # Консультація дитячого хірурга (кнопка: "Хірург (дитячий)")
        buttons.pediatric_urologist: 738,  # Консультація дитячого уролога (кнопка: "Уролог (дитячий)")
        buttons.pediatric_orthopedist: 735,  # Консультація дитячого ортопеда (кнопка: "Ортопед (дитячий)")
        buttons.pediatric_department_duty_doctor: 25698,  # Черговий педіатр (кнопка: "Черговий педіатр")
        buttons.pediatrician: 769,  # Консультація педіатра (кнопка: "Педіатр")
        buttons.pediatrician_expert_serga: 2716,  # Педіатр Серга (кнопка: "Педіатр (Серга)")
        buttons.pediatrician_patronage_package: 2487,  # Педіатр (патронаж) (кнопка: "Педіатр (патронаж)")
        buttons.pediatrician_at_home_2_3_children_outside_kyiv_up_to_30km: 1478,
        # Педіатр на дому (2-3 дітей за Києвом до 30 км)
        buttons.pediatrician_at_home_2_3_children_within_kyiv: 1479,  # Педіатр на дому (2-3 дітей в Києві)
        buttons.pediatrician_at_home_2_3_children_outside_kyiv_over_30km: 1480,
        # Педіатр на дому (2-3 дітей за Києвом понад 30 км)
        buttons.pediatrician_at_home_outside_kyiv_up_to_30km: 1482,  # Педіатр на дому (за Києвом до 30 км)
        buttons.pediatrician_at_home_within_kyiv: 1483  # Педіатр на дому (в Києві)
    }

    @bot.message_handler(func=lambda msg: msg.text in {buttons.make_an_appointment, })  # Записатися на прийом до лікаря
    async def appointment(self):
        r.set(f'state{self.from_user.id}', 'appointment')
        user = await sync_to_async(UsersBot.objects.get)(from_user_id=self.from_user.id)
        if user.ban:
            await bot.send_message(self.chat.id,
                                   text_of_messages.pg_1_2_ban)  # "Вибачте ваш акаунт було заблоковано Адміністрацією"
        else:
            keyboard = KB(resize_keyboard=True, row_width=1)
            btn_1 = RB(text=buttons.visit_clinic, request_contact=True)  # 'Візит у клініку'
            btn_2 = RB(text=buttons.cancel)

            keyboard.row(btn_1, )
            keyboard.row(btn_2, )

            r.delete(f'user{self.from_user.id}')
            await bot.delete_state(self.from_user.id, self.chat.id)
            await bot.send_message(self.chat.id, text_of_messages.pg_5_select_type,
                                   reply_markup=keyboard, parse_mode="HTML",)

    @bot.message_handler(state=MyStates_contacts.appointment_coments)
    @bot.message_handler(state=MyStates.appointment_coments)
    @bot.message_handler(func=lambda msg: msg.text in {buttons.appointment_address, })
    @logger.catch
    async def appointment_coments(self):
        if self.text == buttons.previous_button_2:
            return ContinueHandling()
        else:
            data = await RedisStoreg().get_user_detail(self.from_user.id, 'choice_patient')
            if data != "":
                patient = json.loads(data)
                full_name = patient['patientName']
                split_full_name = full_name.split(' ')
                r.hset(f"user{self.from_user.id}", 'first_name', split_full_name[0] )
                r.hset(f"user{self.from_user.id}", 'last_name',  split_full_name[1])
            keyboard = KB(resize_keyboard=True, row_width=1)
            btn_1 = RB(text=buttons.addres_1, )
            btn_2 = RB(text=buttons.addres_2, )
            btn_3 = RB(text=buttons.addres_3, )
            btn_4 = RB(text=buttons.addres_4, )
            btn_5 = RB(text=buttons.addres_5, )
            btn_6 = RB(text=buttons.previous_button_2)

            keyboard.row(btn_1, )
            keyboard.row(btn_2, )
            keyboard.row(btn_3, )
            keyboard.row(btn_4, )
            keyboard.row(btn_5, )
            keyboard.row(btn_6, )

        if self.text == buttons.appointment_address:
            r.hset(f"user{self.from_user.id}", 'previous step', 'edit_appointment')
            await bot.delete_state(self.from_user.id, self.chat.id)
            await bot.set_state(self.chat.id, MyStates.appointment_addres_edit)
        else:
            if self.text != '_':
                r.hset(f'user{self.from_user.id}', 'appointment_coments', self.text)
            calendar_message = await RedisStoreg().get_user_detail(self.from_user.id, "calendar_message")
            if calendar_message != "":
                await bot.delete_message(chat_id=self.chat.id, message_id=calendar_message)
                r.hdel(f"user{self.from_user.id}", 'calendar_message')

            r.hset(f"user{self.from_user.id}", 'previous step', 'previous_contact')
            await bot.delete_state(self.from_user.id, self.chat.id)
            await bot.set_state(self.chat.id, MyStates.appointment_addres)



        await bot.send_message(self.chat.id, text_of_messages.pg_6_select_address, parse_mode="Markdown",
                               reply_markup=keyboard, )


    @bot.message_handler(func=lambda msg: msg.text in {buttons.appointment_time, })
    @bot.message_handler(state=MyStates.appointment_addres)
    @bot.callback_query_handler(func=lambda call: True, state=MyStates.appointment_addres)
    @logger.catch
    async def appointment_address(self,):
        calendar_message = await RedisStoreg().get_user_detail(self.from_user.id, "calendar_message")
        keyboard_previous = KB(resize_keyboard=True, row_width=1)
        btn_1 = RB(text=buttons.previous_button_2)
        keyboard_previous.row(btn_1, )
        keyboard = await CreateButton().create_calendars_keyboard()

        if calendar_message == "":
            if self.text == buttons.previous_button_2:
                return ContinueHandling()
            else:
                if self.text == buttons.appointment_time:
                    r.hset(f"user{self.from_user.id}", 'previous step', 'edit_appointment')
                    await bot.delete_state(self.from_user.id, self.chat.id)
                    await bot.set_state(self.chat.id, MyStates.appointment_time_setmonth)
                else:
                    r.hset(f"user{self.from_user.id}", 'previous step', 'appointment_coments')
                    if self.text != '_':
                        r.hset(f"user{self.from_user.id}", 'appointment_address', self.text)
                    await bot.delete_state(self.from_user.id, self.chat.id)
                    await bot.set_state(self.chat.id, MyStates.appointment_time_setmonth)
                monitor_deta_time = await DateTimeBot().get_monitor_deta_time([])
                await bot.send_message(self.chat.id, f"{text_of_messages.pg_7_0_data_time}", parse_mode="Markdown",reply_markup=keyboard_previous)
                calendar_message = await bot.send_message(self.chat.id, f"{text_of_messages.pg_7_data_time}\n\n{monitor_deta_time}", parse_mode="Markdown",
                                       reply_markup=keyboard,)

                r.hset(f"user{self.from_user.id}", 'calendar_message', calendar_message.id)
        else:
            r.hset(f"user{self.from_user.id}", 'previous step', 'appointment_coments')
            calendar_message = await RedisStoreg().get_user_detail(self.from_user.id, "calendar_message")
            appointment_time = json.loads(await RedisStoreg().get_user_detail(self.from_user.id, "appointment_time"))
            monitor_deta_time = await DateTimeBot().get_monitor_deta_time(appointment_time)
            await bot.delete_state(self.from_user.id, self.message.chat.id)
            await bot.set_state(self.message.chat.id, MyStates.appointment_time_setmonth)
            await bot.edit_message_text(chat_id=self.message.chat.id, message_id=int(calendar_message),
                                        text=f"{text_of_messages.pg_7_data_time}\n\n{monitor_deta_time}",
                                        parse_mode="Markdown", reply_markup=keyboard)

    @logger.catch
    @bot.callback_query_handler(func=lambda call: True, state=MyStates.appointment_time_setmonth)
    async def appointment_time_setmonth(call):
        r.hset(f"user{call.from_user.id}", 'appointment_time', json.dumps([call.data]))


        calendar_message = await RedisStoreg().get_user_detail(call.from_user.id, "calendar_message")
        keyboard = await CreateButton().create_days_keyboard(call.data)
        appointment_time = json.loads(await RedisStoreg().get_user_detail(call.from_user.id, "appointment_time"))
        monitor_deta_time = await DateTimeBot().get_monitor_deta_time(appointment_time)
        await bot.delete_state(call.from_user.id, call.message.chat.id)
        await bot.set_state(call.message.chat.id, MyStates.appointment_time_settime)
        await bot.edit_message_text(chat_id=call.message.chat.id, message_id=int(calendar_message),
                                    text=f"{text_of_messages.pg_7_1_data_time}\n\n{monitor_deta_time}",
                                    parse_mode="HTML", reply_markup=keyboard)

    @logger.catch
    @bot.callback_query_handler(func=lambda call: True, state=MyStates.appointment_time_settime)
    async def appointment_time_settime(call):
        if call.data == "back":
            appointment_time = json.loads(await RedisStoreg().get_user_detail(call.from_user.id, "appointment_time"))

            call.data = int(appointment_time[0])
            await bot.delete_state(call.from_user.id, call.message.chat.id)
            await bot.set_state(call.message.chat.id, MyStates.appointment_addres)
            await appointment_address(call)

        else:
            appointment_time = json.loads(await RedisStoreg().get_user_detail(call.from_user.id, "appointment_time"))
            appointment_time.append(call.data)
            r.hset(f"user{call.from_user.id}", 'appointment_time', json.dumps(appointment_time))

            calendar_message = await RedisStoreg().get_user_detail(call.from_user.id, "calendar_message")
            keyboard = await CreateButton().create_times_keyboard()
            appointment_time = json.loads(await RedisStoreg().get_user_detail(call.from_user.id, "appointment_time"))
            monitor_deta_time = await DateTimeBot().get_monitor_deta_time(appointment_time)
            await bot.delete_state(call.from_user.id, call.message.chat.id)
            await bot.set_state(call.message.chat.id, MyStates.appointment_time)
            await bot.edit_message_text(chat_id=call.message.chat.id, message_id=int(calendar_message),
                                        text=f"{text_of_messages.pg_7_3_data_time}\n\n{monitor_deta_time}",
                                        parse_mode="HTML", reply_markup=keyboard)

    @bot.callback_query_handler(func=lambda call: True, state=MyStates.appointment_time)
    @logger.catch
    async def appointment_time(call):
        if hasattr(call, "text") and call.text == buttons.previous_button_2:
            return ContinueHandling()
        message_to_dellet = await RedisStoreg().get_message_to_dellet(call.from_user.id)
        if message_to_dellet and call.data != "back":
            await bot.set_state(call.message.chat.id, MyStates.appointment_time_edit)
            await edit_appointment(call)
        else:
            if hasattr(call, "data") and call.data != "back":
                appointment_time = json.loads(
                await RedisStoreg().get_user_detail(call.from_user.id, "appointment_time"))
                formatted_date = DateTimeBot().calendars_date_time(int(appointment_time[0]), int(appointment_time[1]))
                date_time = f'{formatted_date} на час {call.data}'
                r.hset(f"user{call.from_user.id}", 'previous step', 'appointment_address')
                r.hset(f"user{call.from_user.id}", 'appointment_time', date_time)
                r.hset(f"user{call.from_user.id}", 'time_range', date_time)

                keyboard = KB(resize_keyboard=True, row_width=1)
                btn_1 = RB(text=buttons.choose_medical_direction)
                btn_2 = RB(text=buttons.help_choose)
                btn_3 = RB(text=buttons.previous_button_2)

                keyboard.row(btn_1, )
                keyboard.row(btn_2, )
                keyboard.row(btn_3, )

                calendar_message = await RedisStoreg().get_user_detail(call.from_user.id, "calendar_message")
                await bot.delete_state(call.from_user.id, call.message.chat.id)
                await bot.delete_message(chat_id=call.message.chat.id, message_id=int(calendar_message))
                await bot.send_message(call.message.chat.id, text_of_messages.pg_8_direction_of_treatment, parse_mode="Markdown",
                                       reply_markup=keyboard, )
                await bot.set_state(call.message.chat.id, MyStates.appointment_specialist)
                r.hdel(f"user{call.from_user.id}", 'calendar_message')

            else:
                appointment_time = json.loads(await RedisStoreg().get_user_detail(call.from_user.id, "appointment_time"))
                call.data = appointment_time[0]
                await bot.delete_state(call.from_user.id, call.message.chat.id)
                await bot.set_state(call.message.chat.id, MyStates.appointment_time_setmonth)
                await appointment_time_setmonth(call)


    @bot.message_handler(func=lambda msg: msg.text in {buttons.choose_medical_direction, })
    @bot.message_handler(func=lambda msg: msg.text in {buttons.appointment_specialist, })
    @logger.catch
    async def appointment_specialist(self):
        if self.text == buttons.previous_button_2:
            return ContinueHandling()

        is_adult = bool(await RedisStoreg().get_user_detail(self.from_user.id, 'is_adult'))

        if self.text == buttons.appointment_specialist:
            r.hset(f"user{self.from_user.id}", 'previous step', 'edit_appointment')
            await bot.delete_state(self.from_user.id, self.chat.id)
            await bot.set_state(self.chat.id, MyStates.appointment_specialist_edit)
        else:

            r.hset(f"user{self.from_user.id}", 'previous step', 'appointment_address')
            await bot.delete_state(self.from_user.id, self.chat.id)
            await bot.set_state(self.chat.id, MyStates.appointment_specialist)

        keyboard = KB(row_width=1)
        if is_adult:
            btns = []
            for key, value in services_for_adults.items():
                btns.append(RB(text=key))
            btns.append(buttons.did_not_find_the_right)
            btns.append(buttons.previous_button_2)
            for btn in btns:
                keyboard.row(btn)

            # btn_1 = RB(text=buttons.gynecology)
            # btn_2 = RB(text=buttons.urology)
            # # btn_3 = RB(text=buttons.pediatrics)
            # btn_4 = RB(text=buttons.therapy)
            # btn_21 = RB(text=buttons.ct)
            # btn_22 = RB(text=buttons.mrt)
            # btn_5 = RB(text=buttons.surgery_specialist)
            # btn_6 = RB(text=buttons.plastic_surgery)
            # btn_7 = RB(text=buttons.mammalogy)
            # btn_8 = RB(text=buttons.gastroenterology)
            # btn_9 = RB(text=buttons.otolaryngology)
            # btn_10 = RB(text=buttons.traumatology)
            # btn_11 = RB(text=buttons.endocrinology)
            # btn_12 = RB(text=buttons.ophthalmology)
            # btn_13 = RB(text=buttons.neurology)
            # btn_14 = RB(text=buttons.oncology)
            # btn_15 = RB(text=buttons.pulmonology)
            # btn_16 = RB(text=buttons.rheumatology)
            # btn_17 = RB(text=buttons.dermatology)
            # btn_18 = RB(text=buttons.trichology)
            # btn_19 = RB(text=buttons.help_choose)
            # btn_20 = RB(text=buttons.previous_button_2)
            #
            # keyboard.row(btn_1, )
            # keyboard.row(btn_2, )
            # # keyboard.row(btn_3, )
            # keyboard.row(btn_4, )
            # keyboard.row(btn_21, )
            # keyboard.row(btn_22, )
            # keyboard.row(btn_5, )
            # keyboard.row(btn_6, )
            # keyboard.row(btn_7, )
            # keyboard.row(btn_8, )
            # keyboard.row(btn_9, )
            # keyboard.row(btn_10, )
            # keyboard.row(btn_11, )
            # keyboard.row(btn_12, )
            # keyboard.row(btn_13, )
            # keyboard.row(btn_14, )
            # keyboard.row(btn_15, )
            # keyboard.row(btn_16, )
            # keyboard.row(btn_17, )
            # keyboard.row(btn_18, )
            # keyboard.row(btn_19, )
            # keyboard.row(btn_20, )
        else:
            if is_adult:
                btns = []
                for key, value in services_for_children.items():
                    btns.append(RB(text=key))
                btns.append(buttons.did_not_find_the_right)
                btns.append(buttons.previous_button_2)
                for btn in btns:
                    keyboard.row(btn)


            # # btn_1 = RB(text=buttons.gynecology)
            # btn_2 = RB(text=buttons.urology)
            # btn_3 = RB(text=buttons.pediatrics)
            # # btn_4 = RB(text=buttons.therapy)
            # # btn_21 = RB(text=buttons.ct)
            # # btn_22 = RB(text=buttons.mrt)
            # btn_5 = RB(text=buttons.surgery_specialist)
            # # btn_6 = RB(text=buttons.plastic_surgery)
            # # btn_7 = RB(text=buttons.mammalogy)
            # btn_8 = RB(text=buttons.gastroenterology)
            # btn_9 = RB(text=buttons.otolaryngology)
            # # btn_10 = RB(text=buttons.traumatology)
            # btn_11 = RB(text=buttons.endocrinology)
            # btn_12 = RB(text=buttons.ophthalmology)
            # btn_13 = RB(text=buttons.neurology)
            # # btn_14 = RB(text=buttons.oncology)
            # # btn_15 = RB(text=buttons.pulmonology)
            # # btn_16 = RB(text=buttons.rheumatology)
            # btn_17 = RB(text=buttons.dermatology)
            # # btn_18 = RB(text=buttons.trichology)
            # btn_19 = RB(text=buttons.help_choose)
            # btn_20 = RB(text=buttons.previous_button_2)
            #
            # # keyboard.row(btn_1, )
            # keyboard.row(btn_2, )
            # # keyboard.row(btn_3, )
            # # keyboard.row(btn_4, )
            # # keyboard.row(btn_21, )
            # # keyboard.row(btn_22, )
            # keyboard.row(btn_5, )
            # # keyboard.row(btn_6, )
            # # keyboard.row(btn_7, )
            # keyboard.row(btn_8, )
            # keyboard.row(btn_9, )
            # # keyboard.row(btn_10, )
            # keyboard.row(btn_11, )
            # keyboard.row(btn_12, )
            # keyboard.row(btn_13, )
            # # keyboard.row(btn_14, )
            # # keyboard.row(btn_15, )
            # # keyboard.row(btn_16, )
            # keyboard.row(btn_17, )
            # # keyboard.row(btn_18, )
            # keyboard.row(btn_19, )
            # keyboard.row(btn_20, )

        await bot.send_message(self.chat.id, text_of_messages.pg_9_doctor_appointment, parse_mode="Markdown",
                               reply_markup=keyboard, )



    @bot.message_handler(func=lambda msg: msg.text in {buttons.help_choose, })
    @bot.message_handler(state=MyStates.appointment_specialist)
    @logger.catch
    async def help_choose(self):
        if self.text == buttons.previous_button_2:
            return ContinueHandling()
        else:

            if self.text != buttons.thats_right:
                r.hset(f"user{self.from_user.id}", 'previous step', 'appointment_time')
                if self.text != '_':
                    is_adult = bool(await RedisStoreg().get_user_detail(self.from_user.id, 'is_adult'))
                    async def operator_way(message=""):
                        r.hset(f"user{self.from_user.id}", 'appointment_specialist', self.text)
                        keyboard = KB(resize_keyboard=True, row_width=1)
                        btn_1 = RB(text=buttons.аccept_the_appointment, )
                        btn_2 = RB(text=buttons.edit_appointment)
                        btn_4 = RB(text=buttons.cancel)

                        keyboard.row(btn_1, )
                        keyboard.row(btn_2, )
                        keyboard.row(btn_4, )
                        gather = data_gather.Gather_appointment()

                        text_to_user = await gather.for_chack(self.from_user.id)
                        await bot.delete_state(self.from_user.id, self.chat.id)
                        message_to_delet = await bot.send_message(self.chat.id,
                                                                  f"{message}"
                                                                  f"{text_of_messages.pg_10_chack_your_dates}\n\n"
                                                                  f"{text_to_user}", parse_mode="HTML",
                                                                  reply_markup=keyboard, )
                        await RedisStoreg().save_message_to_dellet(self.from_user.id, message_to_delet.id)

                    async def eleks_way(slots):
                            r.hset(f"user{self.from_user.id}", 'previous step', 'appointment_specialist')
                            keyboard = await CreateButton().create_slots_keyboard(slots, self.from_user.id)
                            key_back = KB(resize_keyboard=True, row_width=1)
                            btn_1 = RB(text=buttons.previous_button_2)
                            key_back.row(btn_1, )
                            # exact_day = await RedisStoreg().get_user_detail(self.from_user.id, 'exact_day')
                            address_of_cabinets = await data_gather.Gather().get_slots_address(slots, cabinets)
                            await bot.delete_state(self.from_user.id, self.chat.id)
                            await bot.set_state(self.chat.id, MyStates.appointment_eleks_outcome)
                            await bot.send_message(self.chat.id, f"{text_of_messages.pg_19_slots_for_chose}", reply_markup=key_back,)
                            message_to_delete = await bot.send_message(self.chat.id,
                                                                       f"{slots['msg']}\n"
                                                                       f"{address_of_cabinets}",
                                                                       parse_mode="HTML",
                                                                       reply_markup=keyboard, )
                            await RedisStoreg().save_message_to_dellet(self.from_user.id, message_to_delete.id)

                    async def keyboard_step():
                        logger.debug(f'service id from leyboard is: {self.text}')
                        r.hset(f"user{self.from_user.id}", 'appointment_specialist', self.text)
                        date_time_str = await  RedisStoreg().get_user_detail(self.from_user.id,
                                                                             'appointment_time')
                        venue_id = cabinets[
                            await RedisStoreg().get_user_detail(self.from_user.id, 'appointment_address')]
                        slots = await sync_to_async(get_available_slots)(service_id, date_time_str,)
                                                                         # self.from_user.id, )

                        if slots:
                            if venue_id:
                                slots = await sync_to_async(sort_slots_by_venue_id)(slots, venue_id)
                            await eleks_way(slots)
                        else:
                            await operator_way(f"{text_of_messages.text_eleks_1}\n\n")

                    if self.text != buttons.help_choose:
                        choice_patient = await  RedisStoreg().get_user_detail(self.from_user.id, 'choice_patient')
                        if choice_patient:
                            if is_adult:
                                service_id = services_for_adults[self.text]
                                r.hset(f"user{self.from_user.id}", 'service_id', service_id)
                                await keyboard_step()
                            else:
                                service_id = services_for_children[self.text]
                                r.hset(f"user{self.from_user.id}", 'service_id', service_id)
                                await keyboard_step()
                        else:
                            await operator_way()

                        r.hset(f"user{self.from_user.id}", 'appointment_specialist', self.text)

                    #May. Be some advice from AI.
                    else:
                        await operator_way()


    @bot.callback_query_handler(func=lambda call: True, state=MyStates.appointment_eleks_outcome)
    @logger.catch
    async def appointment_eleks_outcome(call):
        r.hset(f"user{call.from_user.id}", 'previous step', 'help_choose')
        r.hset(f"user{call.from_user.id}", 'timeTableStartTime', call.data)
        callback_data = await  RedisStoreg().get_user_detail(call.from_user.id, call.data)
        name, timeTableStartTime, venue_id  = callback_data.split('_')
        r.hset(f"user{call.from_user.id}", 'spz_name', name)
        appointment_address = await Gather().get_key_by_value(int(venue_id), cabinets)
        r.hset(f"user{call.from_user.id}", 'appointment_address', "" if appointment_address == None else appointment_address)
        date = DateTimeBot().chat_date_string(timeTableStartTime)
        r.hset(f"user{call.from_user.id}", 'appointment_time', date)


        keyboard = KB(resize_keyboard=True, row_width=1)
        btn_1 = RB(text=buttons.аccept_the_appointment, )
        btn_2 = RB(text=buttons.edit_appointment)
        btn_4 = RB(text=buttons.cancel)

        keyboard.row(btn_1, )
        keyboard.row(btn_2, )
        keyboard.row(btn_4, )
        gather = data_gather.Gather_appointment()

        text_to_user = await gather.for_chack(call.from_user.id)
        await bot.delete_state(call.from_user.id, call.message.chat.id)
        message_to_delete = await bot.send_message(call.message.chat.id,
                                                  f"{text_of_messages.pg_10_chack_your_dates}\n\n"
                                                  f"{text_to_user}", parse_mode="HTML",
                                                  reply_markup=keyboard, )

        await bot.delete_message(call.message.chat.id, await RedisStoreg().get_message_to_dellet(call.from_user.id))
        await RedisStoreg().save_message_to_dellet(call.from_user.id, message_to_delete.id)



    @bot.message_handler(func=lambda msg: msg.text in {buttons.edit_appointment, })
    @bot.message_handler(state=MyStates.appointment_user_name_edit)
    @bot.message_handler(state=MyStates.appointment_addres_edit)
    @bot.message_handler(state=MyStates.appointment_time_edit)
    @bot.message_handler(state=MyStates.appointment_specialist_edit)
    @bot.message_handler(state=MyStates.appointment_phone_edit)
    @bot.message_handler(state=MyStates.appointment_coments_edit)
    @logger.catch
    async def edit_appointment(self):
        stop = False
        if hasattr(self, 'message'):
            message = self.message
            self.text = False
        else:
            message = self

        if self.text == buttons.previous_button_2:
            return ContinueHandling()
        else:
            if self.text != "_":
                current_state = await bot.get_state(self.from_user.id, chat_id=message.chat.id)

                async def keyboard_step(eleks_way):
                    appointment_address = await RedisStoreg().get_user_detail(self.from_user.id, 'appointment_address')
                    if appointment_address == '':
                        venue_id = cabinets[appointment_address]
                    else:
                        venue_id = False
                    service_id = await RedisStoreg().get_user_detail(self.from_user.id, 'service_id')
                    time_range = await RedisStoreg().get_user_detail(self.from_user.id, 'time_range')
                    logger.warning(f"service_id_is: {service_id} ")

                    slots = await sync_to_async(get_available_slots)(service_id, time_range,)
                                                                     # self.from_user.id, )

                    if slots:
                        if venue_id:
                            slots = await sync_to_async(sort_slots_by_venue_id)(slots, venue_id)
                        await eleks_way(slots)
                        return True

                async def eleks_way(slots):
                    r.hset(f"user{self.from_user.id}", 'previous step', 'appointment_specialist')
                    keyboard = await CreateButton().create_slots_keyboard(slots, self.from_user.id)
                    key_back = KB(resize_keyboard=True, row_width=1)
                    btn_1 = RB(text=buttons.cancel)
                    key_back.row(btn_1, )
                    address_of_cabinets = await data_gather.Gather().get_slots_address(slots, cabinets)
                    if not hasattr(self, 'chat'):
                        chat = self.message.chat
                        self.chat = chat
                    await bot.delete_state(self.from_user.id, self.chat.id)
                    await bot.set_state(self.chat.id, MyStates.appointment_eleks_outcome)
                    await bot.send_message(self.chat.id, f"{text_of_messages.pg_19_slots_for_chose}",
                                           reply_markup=key_back, )
                    message_to_delete = await bot.send_message(self.chat.id,
                                                               f"{slots['msg']}\n"
                                                               f"{address_of_cabinets}",
                                                               parse_mode="HTML",
                                                               reply_markup=keyboard, )
                    await RedisStoreg().save_message_to_dellet(self.from_user.id, message_to_delete.id)
                    return True

                if current_state == str(MyStates.appointment_user_name_edit):
                    name_split = self.text.split()
                    last_name = name_split[0]
                    middle_name = lambda: name_split[2] if len(name_split) == 3 else ""
                    first_name = name_split[1]
                    r.hset(f"user{self.from_user.id}", 'first_name', first_name)
                    r.hset(f"user{self.from_user.id}", 'last_name', last_name)
                    r.hset(f"user{self.from_user.id}", 'middle_name', middle_name())

                elif current_state == str(MyStates.appointment_addres_edit):
                    r.hset(f"user{self.from_user.id}", 'appointment_address', self.text)
                    choice_patient = await  RedisStoreg().get_user_detail(self.from_user.id, 'choice_patient')
                    if choice_patient:
                        stop = await keyboard_step(eleks_way)

                elif current_state == str(MyStates.appointment_time_edit):
                    appointment_time = json.loads(
                    await RedisStoreg().get_user_detail(self.from_user.id, "appointment_time"))
                    formatted_date = DateTimeBot().calendars_date_time(int(appointment_time[0]),
                                                                       int(appointment_time[1]))
                    date_time = f'{formatted_date} на час {self.data}'
                    r.hset(f"user{self.from_user.id}", 'previous step', 'appointment_address')
                    r.hset(f"user{self.from_user.id}", 'appointment_time', date_time)
                    r.hdel(f"user{self.from_user.id}", 'calendar_message')
                    choice_patient = await  RedisStoreg().get_user_detail(self.from_user.id, 'choice_patient')
                    if choice_patient:
                        stop = await keyboard_step(eleks_way)

                elif current_state == str(MyStates.appointment_specialist_edit):
                    r.hset(f"user{self.from_user.id}", 'appointment_specialist', self.text)
                    choice_patient = await  RedisStoreg().get_user_detail(self.from_user.id, 'choice_patient')
                    is_adult = bool(await RedisStoreg().get_user_detail(self.from_user.id, 'is_adult'))
                    if is_adult:
                        service_id = services_for_adults[self.text]
                        r.hset(f"user{self.from_user.id}", 'service_id', service_id)
                    else:
                        service_id = services_for_children[self.text]
                        r.hset(f"user{self.from_user.id}", 'service_id', service_id)
                    if choice_patient:
                        stop = await keyboard_step(eleks_way)

                elif current_state == str(MyStates.appointment_phone_edit):
                    valid, number, info_country = await validate_phone_number(self.text)
                    if valid:
                        r.hset(f"user{self.from_user.id}", 'phone_telega', number)
                    else:
                        await bot.send_message(self.chat.id, text_of_messages.text_admin_14)
                        return await edit_appointment_phone(self)


                elif current_state == str(MyStates.appointment_coments_edit):
                    r.hset(f'user{self.from_user.id}', 'appointment_coments', self.text)
            if not stop:
                gather = data_gather.Gather_appointment()
                text_to_user = await gather.for_chack(self.from_user.id)
                keyboard = KB(resize_keyboard=True, row_width=1)
                choice_patient = await  RedisStoreg().get_user_detail(self.from_user.id, 'choice_patient')

                btn_1 = RB(text=buttons.appointment_user_name)
                btn_2 = RB(text=buttons.appointment_address)
                btn_3 = RB(text=buttons.appointment_time)
                btn_4 = RB(text=buttons.appointment_specialist)
                btn_5 = RB(text=buttons.appointment_phone)
                btn_7 = RB(text=buttons.appointment_coments)
                btn_6 = RB(text=buttons.аccept_the_appointment)
                btn_8 = RB(text=buttons.cancel)
                keyboard.row(btn_1, btn_2) if not choice_patient else keyboard.row(btn_2)
                keyboard.row(btn_3, btn_4)
                keyboard.row(btn_7, btn_5) if not choice_patient else keyboard.row(btn_7)
                keyboard.row(btn_6, )
                keyboard.row(btn_8, )


                # await bot.delete_message(message.chat.id, await RedisStoreg().get_message_to_dellet(self.from_user.id))
                message_id = await RedisStoreg().get_message_to_dellet(self.from_user.id)
                if message_id:
                    await bot.delete_message(message.chat.id, message_id)
                else:
                    # Обработка случая, когда message_id не найден или некорректен
                    logger.warning("Не найден идентификатор сообщения для удаления.")

                await bot.delete_state(self.from_user.id, message.chat.id)
                message_to_delet = await bot.send_message(message.chat.id, f"{text_of_messages.pg_11_edit}{text_to_user}",
                                                          parse_mode="HTML",
                                                          reply_markup=keyboard, )
                await RedisStoreg().save_message_to_dellet(self.from_user.id, message_to_delet.id)

    @bot.message_handler(func=lambda msg: msg.text in {buttons.appointment_phone})
    @logger.catch
    async def edit_appointment_phone(self):
        r.hset(f"user{self.from_user.id}", 'previous step', 'edit_appointment')
        keyboard = KB(resize_keyboard=True, row_width=1)
        btn_1 = RB(text=buttons.previous_button_2)
        keyboard.row(btn_1, )

        await bot.delete_state(self.from_user.id, self.chat.id)
        await bot.set_state(self.chat.id, MyStates.appointment_phone_edit)
        await bot.send_message(self.chat.id, text_of_messages.pg_13_phone, parse_mode="Markdown",
                               reply_markup=keyboard, )

    @bot.message_handler(func=lambda msg: msg.text in {buttons.appointment_user_name})
    @logger.catch
    async def edit_appointment_user_name(self):
        r.hset(f"user{self.from_user.id}", 'previous step', 'edit_appointment')
        keyboard = KB(resize_keyboard=True, row_width=1)
        btn_1 = RB(text=buttons.previous_button_2)
        keyboard.row(btn_1, )

        await bot.delete_state(self.from_user.id, self.chat.id)
        await bot.set_state(self.chat.id, MyStates.appointment_user_name_edit)
        await bot.send_message(self.chat.id, text_of_messages.pg_12_name, parse_mode="Markdown",
                               reply_markup=keyboard, )

    @bot.message_handler(func=lambda msg: msg.text in {buttons.appointment_coments})
    @logger.catch
    async def appointment_user_name(self):
        r.hset(f"user{self.from_user.id}", 'previous step', 'edit_appointment')
        keyboard = KB(resize_keyboard=True, row_width=1)
        btn_1 = RB(text=buttons.previous_button_2)
        keyboard.row(btn_1, )

        await bot.delete_state(self.from_user.id, self.chat.id)
        await bot.set_state(self.chat.id, MyStates.appointment_coments_edit)
        await bot.send_message(self.chat.id, text_of_messages.pg_5_1_cause, parse_mode="Markdown",
                               reply_markup=keyboard, )

    async def previous_contact(self):
        r.hset(f"user{self.from_user.id}", 'previous step', 'appointment')

        keyboard = KB(resize_keyboard=True, row_width=1)
        btn_1 = RB(text=buttons.previous_button_2, )  # 'Відмінити
        keyboard.row(btn_1, )

        await bot.delete_state(self.from_user.id, self.chat.id)
        await bot.set_state(self.chat.id, MyStates.appointment_coments)
        await bot.send_message(self.chat.id, text_of_messages.pg_5_1_cause, parse_mode="Markdown",
                               reply_markup=keyboard, )

    @bot.message_handler(func=lambda msg: msg.text in {buttons.аccept_the_appointment})
    @logger.catch
    async def аccept_the_appointment(self):
        user_id = self.from_user.id
        user = await sync_to_async(UsersBot.objects.get)(from_user_id=self.from_user.id)
        if user.ban:
            await bot.send_message(self.chat.id,
                                   text_of_messages.pg_1_2_ban)  # "Вибачте ваш акаунт було заблоковано Адміністрацією"
        else:
            r.hset(f"user{self.from_user.id}", 'status_appointment', "open")
            r.hset(f"user{self.from_user.id}", 'status', "open")
            r.hset(f'user{self.from_user.id}', 'types_of_reference', "appointment")

            patient_for = await RedisStoreg().get_user_detail(self.from_user.id, "choice_patient")
            gather = data_gather.Gather_appointment()
            eleks_data = data_gather.Eleks_data()
            eleks_patient = await eleks_data.eleks_patient(user_id)
            status_apmnt = await gather.status(user_id)
            text_to_user = await gather.to_group(user_id)
            #Should be changed in order to have a connection with API
            user_details = await RedisStoreg().get_details_call(self.from_user.id)
            comands = await CreateButton().command_keyboard(user_id, )
            spz_name = user_details.get('spz_name', False)
            if spz_name:
                django_data_time = user_details.get('appointment_time', '')
                naive_datetime = datetime.strptime(django_data_time, '%d.%m.%y %H:%M')
                aware_datetime = timezone.make_aware(naive_datetime)
            else:
                time_stamp = user_details.get('appointment_time', '')
                deta = time_stamp.split(" ")[0]
                time = time_stamp.split("-")[1]
                appointment_time = f"{deta} {time}"
                django_data_time = DateTimeBot().django_date_string(appointment_time)
                naive_datetime = datetime.strptime(django_data_time, '%Y-%m-%d %H:%M:%S')
                aware_datetime = timezone.make_aware(naive_datetime)

            # remove_keyboard = KBRemove()

            keyboard = KB(resize_keyboard=True, row_width=1)
            btn_1 = RB(text=buttons.main_menu)
            keyboard.row(btn_1, )


            await bot.delete_state(self.from_user.id, self.chat.id)
            await bot.send_message(self.chat.id, f"{text_of_messages.pg_14_1_DONE}", reply_markup=keyboard)
            index = await bot.send_message(GROUP_APPOINTMENTS, f"{status_apmnt}\n\n{eleks_patient}\n{text_to_user}",
                                           reply_markup=comands,
                                           parse_mode="HTML",
                                           )

            appointments = await sync_to_async(Appointments.objects.create)(
                first_name=user_details.get('first_name', ''),
                last_name=user_details.get('last_name', ''),
                middle_name=user_details.get('middle_name', ''),
                operator_appointment=user_details.get('operator_appointment', ''),
                appointment_address=user_details.get('appointment_address', ''),
                appointment_time=aware_datetime,
                appointment_coments=user_details.get('appointment_coments', ''),
                appointment_specialist=user_details.get('appointment_specialist', ''),
                phone=user_details.get('phone_telega', ''),
                index_message=index.id,
                appointment_for=patient_for,
                user=user
            )

            r.hset(f"user{self.from_user.id}", 'index_message_appointment', index.id)
            r.hset(f"user{self.from_user.id}", 'chat_uuid', appointments.id)



    function_map = {
        'appointment': appointment,
        'previous_contact': previous_contact,
        'appointment_coments': appointment_coments,
        'appointment_address': appointment_address,
        'appointment_time': appointment_time,
        'edit_appointment': edit_appointment,
        'help_choose': help_choose,
        'appointment_specialist':appointment_specialist
    }

    @logger.catch
    @bot.message_handler(func=lambda msg: msg.text in {buttons.previous_button_2})
    async def previous_step(self):
        previous = await RedisStoreg().get_user_detail(self.from_user.id, 'previous step')
        if previous in function_map:
            self.text = "_"
            await function_map[previous](self)
        else:
            logger.error(f'Function {previous} not found')
