from datetime import datetime

async def calculate_age(birth_date_str):
    birth_date = datetime.fromisoformat(birth_date_str)
    today = datetime.today()
    age = today.year - birth_date.year - ((today.month, today.day) < (birth_date.month, birth_date.day))
    is_adult = age >= 18
    return [age, is_adult]


def get_user_short_name(spz_details, login_to_find):
    for user in spz_details["userDetails"]:
        if user["userLogin"] == login_to_find:
            return user["userShortName"]
    return None  # if nothing found