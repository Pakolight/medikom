import requests
from telegram_bot.bot.services.elecs_utils.conaction import get_api_token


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

