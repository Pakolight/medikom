from venv import logger

from telegram_bot.bot.services.elecs_utils.conaction import get_api_token
import requests
from loguru import logger

@logger.catch
def get_patient_by_phone(phone_number):
    # Get access_token and login
    access_token, login, installation_id = get_api_token()
    if not access_token:
        # Обработка ошибки получения токена
        print('Failed to get access_token')
        return None

    # Form request headers
    headers = {
        'Content-Type': 'application/json',
        'Authorization': f'Bearer {access_token}'
    }

    # Form request body
    payload = {
        "name": "spzIBPatientSearch",
        "params": [
            {
                "name": "PatientPhone",
                "value": phone_number
            },
            {
                "name": "Login",
                "value": login
            }
        ],
        "installationId": installation_id
    }

    # We perform POST request to API
    response = requests.post(
        'https://portal-doctor.eleks.com/api/run',
        headers=headers,
        json=payload
    )

    if response.status_code == 200:
        data = response.json()
        # Проверяем, есть ли данные о пациентах
        if len(data['patientList']) >= 1:
            logger.info(data['patientList'])
            return data['patientList']
        else:
            print('Patient not found')
            return False
    else:
        # Обработка ошибки запроса
        print(f'Ошибка при вызове API: {response.status_code}')
        print(response.text)
        return False
