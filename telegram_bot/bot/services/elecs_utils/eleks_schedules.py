from os import error

import requests
from telegram_bot.bot.services.elecs_utils.conaction import get_api_token
from loguru import logger
from datetime import datetime, timedelta

@logger.catch
def get_patient_schedule(patients):
    """
    Retrieves all schedule records for a patient.

    :param patient_id: Patient's ID
    :return: Dictionary with patient's schedule data or None in case of an error
    """
    # Function to obtain access_token and login (implement according to your system)

    schedules = []
    patients_id_list = []

    access_token, login, installation_id = get_api_token()
    if not access_token or not login:
        print("Authorization error")
        return None

    def get_schedule(patient_id):
        # Set up request headers
        headers = {
            'Content-Type': 'application/json',
            'Authorization': f'Bearer {access_token}'
        }

        # Construct the request payload without date filters
        payload = {
            "name": "spzIBScheduleList",
            "params": [
                {
                    "name": "PatientID",
                    "value": str(patient_id)
                },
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
        except requests.exceptions.RequestException as e:
            print(f"Error during the request: {e}")
            return None

        try:
            # Parse the response as JSON
            data = response.json()
            return data  # Return the data as a Python dictionary
        except ValueError as e:
            print(f"Error parsing the response: {e}")
            return None

    if len(patients) != 0:
        for patient in patients:
            if patient["patientID"] not in patients_id_list:
                patients_id_list.append(patient["patientID"])

        for id in patients_id_list:
            schedules.append({ f"{patient['patientName']}_{patient['patientID']}": get_schedule(id)})
        return schedules
    else:
        return None

@logger.catch
def get_schedule_booking_details(schedule_id):
    """
    Retrieves schedule booking details for a given ScheduleID.

    :param schedule_id: ScheduleID as a string
    :return: Dictionary with schedule booking details or None in case of an error
    """
    # Obtain access_token, login, and installation_id
    access_token, login, installation_id = get_api_token()
    if not access_token or not login:
        print("Authorization error")
        return None

    # Set up request headers
    headers = {
        'Content-Type': 'application/json',
        'Authorization': f'Bearer {access_token}'
    }

    # Construct the request payload
    payload = {
        "name": "spzIBScheduleBookingDetails",
        "params": [
            {
                "name": "ScheduleID",
                "value": str(schedule_id)
            },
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
        print(f"Error during the request for ScheduleID {schedule_id}: {e}")
        return None
    except ValueError as e:
        print(f"Error parsing the response for ScheduleID {schedule_id}: {e}")
        return None

@logger.catch
def cancel_schedule(schedule_id):
    """
    Cancels a schedule with the given ScheduleID.

    :param schedule_id: ScheduleID as a string
    :return: True if cancellation was successful, False otherwise
    """
    # Obtain access_token, login, and installation_id
    access_token, login, installation_id = get_api_token()
    if not access_token or not login:
        logger.error("Authorization error")
        return False

    # Set up request headers
    headers = {
        'Content-Type': 'application/json',
        'Authorization': f'Bearer {access_token}'
    }

    # Construct the request payload
    payload = {
        "name": "spzIBScheduleCancel",
        "params": [
            {
                "name": "ScheduleID",
                "value": str(schedule_id)
            },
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
        # Check for HTTP errors
        #'{"data":[{"httpResponseBody":"It is not possible to cancel an appointment created by another user","httpResponseCode":"409","httpContentType":"application/json"}]}'
            # Cancellation was successful
        if response.status_code == 200:
            if response.text == ('{"data":[{"httpResponseBody":"It is not possible to cancel an appointment created by '
                                 'another user","httpResponseCode":"409","httpContentType":"application/json"}]}'):
                return False, "operator"
                logger.info(f"Schedule {schedule_id} cancelled successfully by operator.")
            return True
        else:
            # Log the error response
            logger.error(f"Failed to cancel schedule {schedule_id}. Status code: {response.status_code}")
            logger.error(f"Response: {response.text}")
            return False
    except requests.exceptions.RequestException as e:
        logger.error(f"Error during the request to cancel ScheduleID {schedule_id}: {e}")
        return False, "error"

@logger.catch
def create_appointment(patient_id, service_id, venue_id, doctor_login, start_time, ):
    """
    myaby need to add "end_time"
    Creates an appointment using the spzIBScheduleCreate method.

    :param patient_id: Patient's ID (string or int)
    :param service_id: Service ID (string or int)
    :param venue_id: Venue ID (string or int)
    :param doctor_login: UserLogin of the doctor (string)
    :param start_time: Start time of the appointment in 'YYYY-MM-DDTHH:MM:SS' format
    :param end_time: End time of the appointment in 'YYYY-MM-DDTHH:MM:SS' format
    :return: Dictionary with the API response or None in case of an error
    """
    date_format = "%Y-%m-%dT%H:%M:%S"
    dt = datetime.strptime(start_time, date_format)
    dt_plus_30 = dt + timedelta(minutes=30)
    end_time = dt_plus_30.strftime(date_format)

    # Obtain access_token, login, and installation_id
    access_token, login, installation_id = get_api_token()
    if not access_token or not login:
        logger.error("Authorization error")
        return None

    # Set up request headers
    headers = {
        'Content-Type': 'application/json',
        'Authorization': f'Bearer {access_token}'
    }

    # Convert parameters to strings
    patient_id_str = str(patient_id)
    service_id_str = str(service_id)
    venue_id_str = str(venue_id)

    # Construct the request payload
    payload = {
        "name": "spzIBScheduleCreate",
        "params": [
            {
              "name": "PatientID",
              "value": patient_id_str
            },
            {
              "name": "ServiceID",
              "value": service_id_str
            },
            {
              "name": "VenueID",
              "value": venue_id_str
            },
            {
              "name": "UserLogin",
              "value": doctor_login
            },
            {
              "name": "StartTime",
              "value": start_time
            },
            {
              "name": "EndTime",
              "value": end_time
            },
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
        logger.debug(response)
        return data  # Return the data as a Python dictionary
    except requests.exceptions.RequestException as e:
        logger.error(f"Error during the request to create an appointment: {e}")
        return None
    except ValueError as e:
        logger.error(f"Error parsing the response: {e}")
        return None



