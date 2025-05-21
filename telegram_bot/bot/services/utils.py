from datetime import datetime
from itertools import count
from asgiref.sync import sync_to_async
from typing import Optional


from telegram_bot.bot.redis_manager import RedisStoreg
from telegram_bot.bot.services.easypay.create_order import create_order
from loguru import logger

async def calculate_age(birth_date_str):
    birth_date = datetime.fromisoformat(birth_date_str)
    today = datetime.today()
    age = today.year - birth_date.year - ((today.month, today.day) < (birth_date.month, birth_date.day))
    is_adult = age >= 18
    return [age, is_adult]


def get_user_short_name(spz_details, login_to_find):
    for user in spz_details["userDetails"]:
        if user["userLogin"] == login_to_find:
            return user["userShortName"]
    return None  # if nothing found

async def clean_chat(user_id ,chat_id, bot):
    message_id = await RedisStoreg().get_message_to_dellet(user_id)
    if message_id:
        increment = 0
        try:
            while True:
                await bot.delete_message(chat_id, int(message_id) + increment)
                increment += 1
        except Exception as e:
            logger.info("Messages to delete have been finished")
    else:
        logger.warning("Message identifier for deletion not found.")

async def get_payment_link_from_debt(booking_id: int | str, debt_data: dict, user_id: str) -> Optional[str]:
    """
    Returns the payment reference for a given booking_id from the patient’s debt structure.
    If no matching record is found, returns None.
    """

    def find_debt_record_by_booking_id(booking_list: list[dict], booking_id: int | str) -> Optional[dict]:
        return next(
            (entry for entry in booking_list if str(entry.get("bookingID")) == str(booking_id)),
            None,
        )

    debt_record = find_debt_record_by_booking_id(debt_data.get('patientDebt', []), booking_id)
    if debt_record:
        return await sync_to_async(create_order)(
            f'{booking_id}_{user_id}',
            debt_record["bookingActualPaymentValue"],
            debt_record["bookingName"],
        )
    return None



