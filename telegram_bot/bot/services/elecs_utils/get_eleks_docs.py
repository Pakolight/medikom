from os import error
import requests
from telegram_bot.bot.services.elecs_utils.conaction import get_api_token
from loguru import logger
from asgiref.sync import sync_to_async

@logger.catch
def get_patient_documents(patient_id, start_date=False, end_date=False):
    """
    Retrieves a list of documents for a given patient within the specified date range
    using the spzIBDocumentList method.

    :param patient_id: Patient's ID (string or int)
    :param start_date: Start date as a string in 'YYYY-MM-DDTHH:MM:SS' format
    :param end_date: End date as a string in 'YYYY-MM-DDTHH:MM:SS' format
    :return: Dictionary containing the API response or None in case of an error
    """
    # Obtain access_token, login, and installation_id
    access_token, login, installation_id = get_api_token()
    if not access_token or not login:
        logger.error("Authorization error")
        return None

    # Convert parameters to strings
    patient_id_str = str(patient_id)

    # Set up request headers
    headers = {
        'Content-Type': 'application/json',
        'Authorization': f'Bearer {access_token}'
    }

    # Construct the request payload
    payload = {
        "name": "spzIBDocumentList",
        "params": [
            {
                "name": "PatientID",
                "value": patient_id_str
            },
            {
                "name": "Login",
                "value": login
            }
        ],
        "installationId": str(installation_id)
    }
    if start_date:
        payload['params'].append({
                "name": "StartDate",
                "value": start_date
            },)
    elif end_date:
        payload['params'].append({
                "name": "EndDate",
                "value": end_date
            },)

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
        logger.error(f"Error during the request to retrieve patient documents: {e}")
        return None
    except ValueError as e:
        logger.error(f"Error parsing the response: {e}")
        return None
