from dateutil import parser
from django.core.exceptions import ValidationError
from datetime import datetime


class DataTimeBot():
    def django_date_string(self, date_str):
        try:
            dt = parser.parse(date_str)

            # Преобразование объекта datetime в формат, требуемый Django
            return dt.strftime("%Y-%m-%d %H:%M:%S")
        except ValueError:
            # В случае ошибки разбора строки выбросить исключение ValidationError
            raise ValidationError("Invalid date format. Please use YYYY-MM-DD HH:MM[:ss[.uuuuuu]][TZ] format.")

    def chat_date_string(self, date_str):
        try:
            dt = parser.parse(date_str)

            # Преобразование объекта datetime в формат, требуемый Telegram groups
            return dt.strftime("%d.%m.%Y %H:%M:%S")
        except ValueError:
            # В случае ошибки разбора строки выбросить исключение ValidationError
            raise ValidationError("Invalid date format. Please use YYYY-MM-DD HH:MM[:ss[.uuuuuu]][TZ] format.")


