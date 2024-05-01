import phonenumbers
from phonenumbers import NumberParseException, is_valid_number, geocoder
import re
from loguru import logger

@logger.catch
async def validate_phone_number(number):
    try:
        # Remove unnecessary characters
        number = re.sub(r"[^\d+]", "", number)

        # Check and add required prefixes
        if number.startswith('0') and len(number) == 10:
            number = '+38' + number
        elif number.startswith('80') and len(number) == 11:
            number = '+3' + number
        elif number.startswith('3') and len(number) >= 11:
            number = '+' + number

        # Parse the number
        parsed_number = phonenumbers.parse(number, None)

        # Check if the number is valid
        if not is_valid_number(parsed_number):
            return False, number, "Wrong format of number"

        # Get the country for additional verification
        country = geocoder.description_for_number(parsed_number, "en")

        # Return the result
        return True, number, f"Number is valid for country: {country}"
    except NumberParseException as e:
        # Handle parsing errors
        return False, number, str(e)