# your_app/utils.py

import requests
from django.utils import timezone
from telegram_bot.models import APIToken
from Medikom.settings import DOCTOR_ELEKS

def get_api_token():
    installation_id = DOCTOR_ELEKS['INSTALLATION_GUID']
    # We will try to get the existing token from the database
    try:
        token = APIToken.objects.latest('issued_at')
    except APIToken.DoesNotExist:
        token = None

    # Check if there is a token and if it has not been
    if token and token.expires_at > timezone.now():
        return token.access_token, token.login, installation_id
    else:
        # Token is missing or expired, get new
        new_token_data = request_new_token()
        if new_token_data:
            # Save new token to database
            new_token = APIToken(
                access_token=new_token_data['access_token'],
                token_type=new_token_data['token_type'],
                expires_in=new_token_data['expires_in'],
                login=DOCTOR_ELEKS['LOGIN'],
                issued_at=timezone.now(),
                expires_at=timezone.now() + timezone.timedelta(seconds=new_token_data['expires_in'])
            )
            new_token.save()
            return new_token.access_token, new_token.login, installation_id
        else:
            # Processing of token recovery errors
            return None, None, None

def request_new_token():
    # Your details for authorization
    installation_guid = DOCTOR_ELEKS['INSTALLATION_GUID']
    login = DOCTOR_ELEKS['LOGIN']
    password = DOCTOR_ELEKS['PASSWORD']


    url = 'https://portal-doctor.eleks.com/api/token'
    headers = {'Content-Type': 'application/x-www-form-urlencoded'}
    data = {
        'grant_type': 'password',
        'username': f'{login}@@@{installation_guid}',
        'password': password
    }

    response = requests.post(url, headers=headers, data=data)
    if response.status_code == 200:
        token_data = response.json()
        return token_data
    else:
        print('Error while getting new token:', response.text)
        return None
