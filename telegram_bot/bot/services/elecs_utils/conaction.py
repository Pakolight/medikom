# your_app/utils.py
from venv import logger

import requests
from django.utils import timezone
from telegram_bot.models import APIToken
from Medikom.settings import DOCTOR_ELEKS


def get_spz_details(access_token, login, installation_id):
    """
    Sends a request to the spzIBUserDetails method and returns the response.

    :return: Dictionary with user details or None in case of an error
    """
    # Obtain access_token, login, and installation_id

    # Set up request headers
    headers = {
        'Content-Type': 'application/json',
        'Authorization': f'Bearer {access_token}'
    }

    # Construct the request payload
    payload = {
        "name": "spzIBUserDetails",
        "params": [
            {
                "name": "Login",
                "value": login
            }
        ],
        "installationId": str(installation_id)
    }

    # API URL
    url = 'https://portal-doctor.eleks.com/api/run'

    try:
        # Send the POST request to the API
        response = requests.post(url, headers=headers, json=payload)
        response.raise_for_status()  # Check for HTTP errors

        # Parse the response as JSON
        data = response.json()
        return data  # Return the data as a Python dictionary
    except requests.exceptions.RequestException as e:
        logger.error(f"Error during the request to retrieve user details: {e}")
        return None
    except ValueError as e:
        logger.error(f"Error parsing the response: {e}")
        return None


def get_api_token():
    installation_id = DOCTOR_ELEKS['INSTALLATION_GUID']
    # Attempt to get the latest existing token from the database
    try:
        token = APIToken.objects.latest('issued_at')
    except APIToken.DoesNotExist:
        token = None

    # Check if there is a token and if it is still valid
    if token and token.expires_at > timezone.now():
        return token.access_token, token.login, installation_id
    else:
        # Token is missing or expired, request a new one
        new_token_data = request_new_token()
        if new_token_data:
            spz_details = get_spz_details(
                new_token_data['access_token'],
                DOCTOR_ELEKS['LOGIN'],
                installation_id
            )
            # Create and save the new token
            new_token = APIToken(
                access_token=new_token_data['access_token'],
                token_type=new_token_data['token_type'],
                expires_in=new_token_data['expires_in'],
                login=DOCTOR_ELEKS['LOGIN'],
                spz_details=spz_details,
                issued_at=timezone.now(),
                expires_at=timezone.now() + timezone.timedelta(seconds=new_token_data['expires_in'])
            )
            new_token.save()

            # Delete all previous tokens except the newly created one
            APIToken.objects.exclude(pk=new_token.pk).delete()

            return new_token.access_token, new_token.login, installation_id
        else:
            # Handle token retrieval errors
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
