import json
from loguru import logger

from telebot.types import InlineKeyboardMarkup, InlineKeyboardButton

from telegram_bot.bot.redis_manager import RedisStoreg
import telegram_bot.bot.buttons as buttons




class CreateButton():

    async def comand_keyboard(self, user_id,):
        r = RedisStoreg()
        call_data = await r.get_details_call(user_id, )
        types_of_reference = call_data.get("types_of_reference", "")
        chat_uuid = await RedisStoreg().get_user_detail(user_id, "chat_uuid")

        def get_keyboard(status,):
            connection_date = json.dumps({
                "user_id": user_id,
                "button": "in_chat",
                "chat_id": chat_uuid,

            })

            if "open" in {status, }:
                аccept = json.dumps({
                    "user_id": user_id,
                    "button": "аccept",
                })

                inline_keyboard = InlineKeyboardMarkup(row_width=1)
                inline_button1 = InlineKeyboardButton(buttons.аccept_the_call, callback_data=аccept)
                inline_keyboard.add(inline_button1, )
                return inline_keyboard
            elif "take" in {status, }:
                confirmed = json.dumps({
                    "user_id": user_id,
                    "button": "confirmed",
                })

                rejected = json.dumps({
                    "user_id": user_id,
                    "button": "rejected",
                })

                block = json.dumps({
                    "user_id": user_id,
                    "button": "block",
                })
                if types_of_reference == "intervention":
                    btn_call_confirmed = buttons.call_confirmed_intervention
                    btn_call_rejected = buttons.call_rejected_intervention
                else:
                    btn_call_confirmed = buttons.call_confirmed
                    btn_call_rejected = buttons.call_rejected

                inline_keyboard = InlineKeyboardMarkup(row_width=1)
                inline_button1 = InlineKeyboardButton(btn_call_confirmed , callback_data=confirmed)
                inline_button2 = InlineKeyboardButton(btn_call_rejected, callback_data=rejected)
                inline_button3 = InlineKeyboardButton(buttons.contact_with_user, callback_data=connection_date)
                inline_button4 = InlineKeyboardButton(buttons.block, callback_data=block)
                inline_keyboard.add(inline_button1, inline_button2, inline_button3, inline_button4)
                return inline_keyboard

            elif status == "close" or status == "rejected":
                close = json.dumps({
                    "user_id": user_id,
                    "button": "block",
                })
                inline_keyboard = InlineKeyboardMarkup(row_width=1)
                inline_button1 = InlineKeyboardButton(buttons.contact_with_user, callback_data=connection_date)
                inline_button2 = InlineKeyboardButton(buttons.block, callback_data=close)
                inline_keyboard.add(inline_button1, inline_button2)
                return inline_keyboard

            elif "block" in {status, }:

                unblock = json.dumps({
                    "user_id": user_id,
                    "button": "unlok",
                })
                inline_keyboard = InlineKeyboardMarkup(row_width=1)
                inline_button1 = InlineKeyboardButton(buttons.contact_with_user, callback_data=connection_date)
                inline_button2 = InlineKeyboardButton(buttons.unlock, callback_data=unblock)
                inline_keyboard.add(inline_button1, inline_button2)
                return inline_keyboard

        if types_of_reference == "aid":
            status = call_data.get("status_coll", "")
            return get_keyboard(status)
        elif types_of_reference == "appointment":
            status = call_data.get("status_appointment", "")
            return get_keyboard(status)
        elif types_of_reference == "intervention":
            status = call_data.get("status_intervention", "")
            return get_keyboard(status)
        else:
            logger.error(f"Status inline_keyboard Error")
