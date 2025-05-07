import requests
from loguru import logger
from telegram_bot.bot.services.elecs_utils.conaction import get_api_token

@logger.catch
def get_patient_debt(patient_id):
    """
    Gets a list of the patient’s overdue services using spzIBPatientDebt method.

    :param patient_id: ID пациента
    :return: Dictionary with API response or None if there was an error.
    """

    # Получаем токен и логин для авторизации
    access_token, login, installation_id = get_api_token()
    if not access_token or not login:
        logger.error("Authentication failed when receiving token")
        return None

    # Form request body
    params = [
        {"name": "PatientID", "value": str(patient_id)},
        {"name": "Login", "value": login}
    ]

    payload = {
        "name": "spzIBPatientDebt",
        "params": params,
        "installationId": str(installation_id)
    }

    # Customize headers (Bearer-token)
    headers = {
        "Content-Type": "application/json",
        "Authorization": f"Bearer {access_token}"
    }

    # Отправляем POST-запрос к API
    url = 'https://portal-doctor.eleks.com/api/run'
    try:
        response = requests.post(url, headers=headers, json=payload)
        response.raise_for_status()  # выброс исключения при HTTP-ошибке

        # Предполагаем, что в случае успеха API вернёт JSON
        # с информацией о задолженных услугах пациента
        data = response.json()
        return data
    except requests.exceptions.RequestException as e:
        logger.error(f"Error when requesting overdue patient services: {e}")
        return None
    except ValueError as e:
        logger.error(f"Error in matching the response when receiving overdue services:{e}")
        return None