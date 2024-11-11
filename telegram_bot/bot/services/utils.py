from datetime import datetime

async def calculate_age(birth_date_str):
    birth_date = datetime.fromisoformat(birth_date_str)
    today = datetime.today()
    age = today.year - birth_date.year - ((today.month, today.day) < (birth_date.month, birth_date.day))
    is_adult = age >= 18
    return [age, is_adult]