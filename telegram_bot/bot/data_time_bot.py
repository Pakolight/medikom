from dateparser import parse

import datetime
from django.core.exceptions import ValidationError
from loguru import logger


class DateTimeBot():


    def is_working_hours(self, dt):
        # Рабочее время
        work_hours_weekdays = (8, 20)  # Пн-Сб
        work_hours_sunday = (9, 17)  # Нд

        weekday = dt.weekday()  # Пнд = 0, Вск = 6
        hour = dt.hour

        if 0 <= weekday <= 5:  # Пн-Сб
            return work_hours_weekdays[0] <= hour < work_hours_weekdays[1]
        elif weekday == 6:  # Нд
            return work_hours_sunday[0] <= hour < work_hours_sunday[1]
        return False

    @logger.catch
    def django_date_string(self, date_str):
        try:
            # Использование dateparser для разбора строки с датой
            dt = parse(date_str, languages=['ru', 'uk'])

            if dt is None:
                raise ValueError

            return dt.strftime("%Y-%m-%d %H:%M:%S")
        except ValueError:
            raise ValidationError(
                "Invalid date format. Please use YYYY-MM-DD HH:MM[:ss[.uuuuuu]][TZ] format or enter the date in Russian or Ukrainian.")


    @logger.catch
    def chat_date_string(self, date_str):
        try:
            # Указываем языки, которые должны поддерживаться
            dt = parse(date_str, languages=['ru', 'uk'])

            if dt is None:
                raise ValueError

            if dt < datetime.datetime.now() + datetime.timedelta(hours=1):
                return False

            if not self.is_working_hours(dt):
                return False

            # Преобразование объекта datetime в формат, требуемый Telegram groups
            return dt.strftime("%d.%m.%Y %H:%M:%S")
        except:
            # В случае ошибки разбора строки выбросить исключение ValidationError
            return False


"""
14 апреля 2024 18:00 False Нд
11/10/2024 23:30 False out of schedule
11-10-2024 1:30 False out of schedule
27 квітня 2023 11:30 False past
some coment False

27 квітня 2024 11:30 True
14 апреля 2024 11:00 True Нд
11/10/2024 13:30 True 
11-10-2024 14:30 True
11.10.2024 15:30 True
11,10-2024 16:30 True
"""


