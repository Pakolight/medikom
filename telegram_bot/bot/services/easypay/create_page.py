import requests
from django.utils import timezone
from dateutil.relativedelta import relativedelta

from Medikom.settings import EASYPAY_CREDENTIALS
from telegram_bot.bot.services.easypay.create_app import get_app_id
from telegram_bot.models import APICredentialsEasyPay

# Configuration from settings
PARTNER_KEY     = EASYPAY_CREDENTIALS['PARTNER_KEY']
LOCALE          = EASYPAY_CREDENTIALS['LOCALE']
CREATE_PAGE_URL = EASYPAY_CREDENTIALS['CREATE_PAGE_URL']

def get_page_id() -> dict:
    """
    Retrieve a new pageId from EasyPay API.
    Check the APICredentialsEasyPay model for an existing, valid appId (3 months).
    If missing or expired, delete old records, obtain a new appId via get_app_id,
    and save a single record in the model. Then call CreatePage and return pageId.
    """
    now = timezone.now()

    # Fetch existing credentials if available
    cred = APICredentialsEasyPay.objects.first()

    # If no credentials or appId expired, refresh credentials
    if not cred or cred.expires_at <= now:
        # Remove all old credential records to keep only one
        APICredentialsEasyPay.objects.all().delete()

        # Obtain new appId and compute expiration
        new_app_id = get_app_id()
        issued_at = now
        expires_at = now + relativedelta(months=3)
        expires_in = int((expires_at - issued_at).total_seconds())

        # Create and save new credential record
        cred = APICredentialsEasyPay(
            appId=new_app_id,
            issued_at=issued_at,
            expires_at=expires_at,
            expires_in=expires_in
        )
        cred.save()

    # Use the current appId
    app_id = cred.appId

    # Call the EasyPay CreatePage endpoint
    response = requests.post(
        CREATE_PAGE_URL,
        headers={
            "PartnerKey": PARTNER_KEY,
            "locale":     LOCALE,
            "AppId":      app_id
        }
    )
    response.raise_for_status()
    data = response.json()
    return data
