from venv import logger

import requests
import json
import hashlib
import base64
from typing import Optional
import random


from django.urls import reverse
from Medikom.settings import EASYPAY_CREDENTIALS, SITE_URL
# Import the ready-made function for retrieving appId and pageId
from telegram_bot.bot.services.easypay.create_page import get_page_id

# Configuration from settings
PARTNER_KEY      = EASYPAY_CREDENTIALS['PARTNER_KEY']
LOCALE           = EASYPAY_CREDENTIALS['LOCALE']
CREATE_ORDER_URL = EASYPAY_CREDENTIALS['CREATE_ORDER_URL']
# Renamed MERCHANT_KEY to SERVICE_KEY for clarity
SERVICE_KEY      = EASYPAY_CREDENTIALS['SERVICE_KEY']
SECRET_KEY       = EASYPAY_CREDENTIALS['SECRET_KEY']
# Placeholder URLs - BACK_URL is a Telegram bot URL, so it doesn't need to use SITE_URL
BACK_URL         = 'https://t.me/medikom_official_bot'

# Function to get the failed URL using SITE_URL from settings
# This ensures that the URL is dynamically determined based on the environment
# (local development vs. production)
def get_failed_url():
    return f'{SITE_URL}/failed'


def create_order(order_id: str, amount: float, description: str = "Telegram") -> str:
    """
    Create a payment in EasyPay and return the payment link.

    Retrieves appId and pageId from get_page_id().
    Uses dynamic URLs for success, failed, and notify based on the SITE_URL setting,
    which ensures the URLs are correct for both local development and production environments.
    The back URL is a static Telegram bot URL.
    """
    # Retrieve session data (including appId and pageId)
    session_data = get_page_id()
    app_id = session_data['appId']
    page_id = session_data['pageId']
    # Build the success URL using SITE_URL from settings
    # This ensures that the URL is dynamically determined based on the environment
    SUCCESS_URL = f'{SITE_URL}/success/'
    logger.debug(SUCCESS_URL)

    # Build the notify URL using Django's reverse function and SITE_URL from settings
    # This ensures that the URL is dynamically determined based on the environment
    notify_url = f"{SITE_URL}{reverse('notify')}/"

    # Build the order payload with parameters inside order
    payload = {
        "order": {
            "serviceKey": SERVICE_KEY,
            "orderId":    f"{order_id}_{random.randint(100, 999)}",
            "description": description,
            "amount":     float(f"{amount:.2f}"),
            "additionalItems": {
                "Merchant.UrlNotify": notify_url
            }
        },
        "urls": {
            "success": SUCCESS_URL,
            "failed":  get_failed_url(),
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
