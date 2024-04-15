from dateparser import parse


from datetime import datetime
import datetime as dt
from django.core.exceptions import ValidationError
from loguru import logger

months_straight = {
        1: "січень", 2: "лютий", 3: "березень", 4: "квітень", 5: "травень",
        6: "червень", 7: "липень", 8: "серпень", 9: "вересень", 10: "жовтень",
        11: "листопад", 12: "грудень"
    }

months = {
    1: "січня", 2: "лютого", 3: "березня", 4: "квітня", 5: "травня",
    6: "червня", 7: "липня", 8: "серпня", 9: "вересня", 10: "жовтня",
    11: "листопада", 12: "грудня"
}


class DateTimeBot():
    async def get_monitor_deta_time(self, arg=[]):
        time_line = ['ДД', 'ММ', 'РРРР']

        if len(arg) >= 1:
            current_year = datetime.now().year
            current_month = datetime.now().month
            try:
                month_index = int(arg[0])
            except ValueError as e:
                month_index = float(arg[0])

            if isinstance(month_index, int):
                time_line[1] = months[month_index]
                if current_month > month_index:
                    current_year += 1
            else:
                month_index = int(month_index)
                time_line[1] = months[month_index]
                current_year += 1

            time_line[2] = str(current_year)

            # Обработка числа, если оно присутствует
        if len(arg) >= 2:
            # Преобразование элемента к строке и добавление нулей
            day = str(arg[1]).zfill(2) if isinstance(arg[1], int) else arg[1].zfill(2) if arg[1].isdigit() else '__'
            time_line[0] = day

            # Возвращение результата
        return " ".join(time_line)
    def calendars_date_time(self, month, day: int) -> str:
        current_year = datetime.now().year
        current_month = datetime.now().month
        if current_month > month:
            current_year += 1
        date = dt.date(current_year, month, day)
        formatted_date = date.strftime("%d.%m.%Y")
        return formatted_date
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

            if dt < dt.datetime.now() + dt.timedelta(hours=1):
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


