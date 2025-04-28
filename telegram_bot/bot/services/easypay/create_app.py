import requests
from Medikom.settings import EASYPAY_CREDENTIALS


def get_app_id() -> str:
    """
    Query's / api / system / createApp en retourneert de appId.
    """
    response = requests.post(
        EASYPAY_CREDENTIALS["CREATE_APP_URL"],
        headers={
            "PartnerKey": EASYPAY_CREDENTIALS['PARTNER_KEY'],
            "locale":      EASYPAY_CREDENTIALS['LOCALE']
        }
    )
    response.raise_for_status()
    data = response.json()
    return data["appId"]

