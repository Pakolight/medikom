from dateparser import parse
from django.core.exceptions import ValidationError
from loguru import logger


class DateTimeBot():
    @logger.catch
    def django_date_string(self, date_str):
        try:
            # Использование dateparser для разбора строки с датой
            dt = parse(date_str, languages=['ru', 'uk'])

            if dt is None:
                raise ValueError

            # Преобразование объекта datetime в формат, требуемый Django
            return dt.strftime("%Y-%m-%d %H:%M:%S")
        except ValueError:
            # В случае ошибки разбора строки выбросить исключение ValidationError
            raise ValidationError("Invalid date format. Please use YYYY-MM-DD HH:MM[:ss[.uuuuuu]][TZ] format or enter the date in Russian or Ukrainian.")

    @logger.catch
    def chat_date_string(self, date_str):
        try:
            # Указываем языки, которые должны поддерживаться
            dt = parse(date_str, languages=['ru', 'uk'])

            if dt is None:
                raise ValueError

            # Преобразование объекта datetime в формат, требуемый Telegram groups
            return dt.strftime("%d.%m.%Y %H:%M:%S")
        except:
            # В случае ошибки разбора строки выбросить исключение ValidationError
            return date_str



