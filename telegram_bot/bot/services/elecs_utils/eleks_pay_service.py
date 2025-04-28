import requests
from loguru import logger
from telegram_bot.bot.services.elecs_utils.conaction import get_api_token

@logger.catch
def pay_services(booking_list, payment_cheque_number, payment_user_login=None, payment_type_code=None, date=None):
    """
    Выполняет оплату выбранных услуг (BookingID) через spzBalanceBillInput.

    :param booking_list: Список кортежей (booking_id, payment_value), например:
                        [(1592, 48.0), (1593, 50.0)]
    :param payment_cheque_number: Уникальный идентификатор платежа (например, GUID)
    :param payment_user_login: Пользователь, который осуществляет оплату, например: "UserPTKSAPI"
    :param payment_type_code: Код типа оплаты, например: "INT" (внутренний терминал)
    :param date: Дата счёта (datetime или строка). Если None — можно не указывать.
    :return: Словарь с ответом API или None, если произошла ошибка.
    """

    # Получаем токен и логин для авторизации
    access_token, login, installation_id = get_api_token()
    if not access_token or not login:
        logger.error("Ошибка авторизации при получении токена")
        return None

    # Формируем XML из списка услуг
    # Пример:
    # <root>
    #   <row BookingID="1592" PaymentValue="48.0" />
    #   <row BookingID="1593" PaymentValue="50.0" />
    # </root>
    xml_rows = []
    for (b_id, val) in booking_list:
        xml_rows.append(f'<row BookingID="{b_id}" PaymentValue="{val}" />')
    xml_content = "<root>\n" + "\n".join(xml_rows) + "\n</root>"

    # Формируем тело запроса
    # Если date не задана, передавать его не обязательно
    params = [
        {"name": "XML", "value": xml_content}
    ]
    if date:
        params.append({"name": "Date", "value": str(date)})
    params.extend([
        {"name": "PaymentChequeNumber", "value": payment_cheque_number},
        # {"name": "PaymentUserLogin", "value": payment_user_login},
        # {"name": "PaymentTypeCode", "value": payment_type_code},
        {"name": "Login", "value": login}
    ])

    payload = {
        "name": "spzBalanceBillInput",
        "params": params,
        "installationId": str(installation_id)
    }

    # Настраиваем заголовки (Bearer-токен)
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
        # с сообщением об успешном платеже или структуру data
        data = response.json()
        return data
    except requests.exceptions.RequestException as e:
        logger.error(f"Ошибка при запросе оплаты услуг: {e}")
        return None
    except ValueError as e:
        logger.error(f"Ошибка парсинга ответа при оплате услуг: {e}")
        return None
