from venv import logger

import requests
import json
import hashlib
import base64
from typing import Optional

from Medikom.settings import EASYPAY_CREDENTIALS
# Import the ready-made function for retrieving appId and pageId
from telegram_bot.bot.services.easypay.create_page import get_page_id

# Configuration from settings
PARTNER_KEY      = EASYPAY_CREDENTIALS['PARTNER_KEY']
LOCALE           = EASYPAY_CREDENTIALS['LOCALE']
CREATE_ORDER_URL = EASYPAY_CREDENTIALS['CREATE_ORDER_URL']
# Renamed MERCHANT_KEY to SERVICE_KEY for clarity
SERVICE_KEY      = EASYPAY_CREDENTIALS['SERVICE_KEY']
SECRET_KEY       = EASYPAY_CREDENTIALS['SECRET_KEY']
# Placeholder URLs
FAILED_URL       = 'https://medikom.ua/ru/failed'
BACK_URL         = 'https://t.me/medikom_official_bot'
# Placeholder notify URL for callbacks
NOTIFY_URL       = 'https://medikom.ua/ru/notify'


def create_order(order_id: str, amount: float, description: str = "Telegram") -> str:
    """
    Create a payment in EasyPay and return the payment link.
    Retrieves appId and pageId from get_page_id().
    Uses placeholder URLs for success, failed, back, and notify.
    """
    # Retrieve session data (including appId and pageId)
    session_data = get_page_id()
    app_id = session_data['appId']
    page_id = session_data['pageId']
    SUCCESS_URL = f'https://medikom.ua/ru/success/{order_id}-{str(amount).replace(".", "_")}'
    logger.debug(SUCCESS_URL)
    # Build the order payload with parameters inside order
    payload = {
        "order": {
            "serviceKey": SERVICE_KEY,
            "orderId":    order_id,
            "description": description,
            "amount":     float(f"{amount:.2f}"),
            "additionalItems": {
                "Merchant.UrlNotify": NOTIFY_URL
            }
        },
        "urls": {
            "success": SUCCESS_URL,
            "failed":  FAILED_URL,
            "back":    BACK_URL
        }
    }

    # Serialize to compact JSON
    body_json = json.dumps(payload, separators=(",", ":"))

    # Compute signature: Base64( SHA256( secret_key + body_json ) )
    sign = base64.b64encode(
        hashlib.sha256((SECRET_KEY + body_json).encode('utf-8')).digest()
    ).decode('utf-8')

    # Send the create order request
    headers = {
        "Content-Type": "application/json",
        "PartnerKey":   PARTNER_KEY,
        "locale":       LOCALE,
        "AppId":        app_id,
        "PageId":       page_id,
        "Sign":         sign
    }
    response = requests.post(CREATE_ORDER_URL, headers=headers, data=body_json)
    response.raise_for_status()
    data = response.json()

    # Extract the payment URL (forwardUrl in response)
    payment_url = data.get("forwardUrl")
    if not payment_url:
        raise RuntimeError(f"Failed to retrieve payment URL: {data}")
    return payment_url
