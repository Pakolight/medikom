from django.shortcuts import render
from telegram_bot.models import Appointments, AidCalls, Intervention, UsersBot, PaymentResult, ScheduledMessage
from datetime import datetime
from django.utils import timezone
from telegram_bot.bot.services.elecs_utils.eleks_pay_service import pay_services
from loguru import logger
import json

def index(request):
    return render(request, './chats.html')

def indexReact(request):
    return render(request, './indexReact.html')

def success(request):
    # Extract payment parameters from the request
    service_key = request.GET.get('serviceKey', '')
    order_id = request.GET.get('orderId', '')
    amount = request.GET.get('amount', '')
    description = request.GET.get('description', '')
    transaction_id = request.GET.get('transactionId', '')
    payment_date = request.GET.get('date', '')
    sign = request.GET.get('sign', '')

    logger.info(f"Payment callback received: orderId={order_id}, amount={amount}, transactionId={transaction_id}")

    # Extract user_id from orderId (format: booking_id_user_id_something)
    try:
        user_id = order_id.split('_')[1] if '_' in order_id else None
        logger.info(f"Extracted user_id: {user_id}")

        # Create a new payment record with status "PRC"
        payment = PaymentResult(
            order_id=order_id,
            status="PRC",  # Payment received and being processed
            amount=amount,
            transaction_id=transaction_id,
            payment_date=datetime.fromisoformat(payment_date.replace('T', ' ').split('+')[0]) if payment_date else None,
            description=description
        )
        payment.save()
        logger.info(f"Payment record created with status PRC for orderId: {order_id}")

        # Send notification to user via Telegram bot using ScheduledMessage
        if user_id:
            try:
                # Get the user from the database
                user = UsersBot.objects.get(from_user_id=user_id)

                # Format the payment receipt message
                payment_description = description.replace('+', ' ') if description else "Payment"
                message_text = (
                    f"✅ Оплата успішна!\n\n"
                    f"Це чек, що підтверджує вашу оплату.\n\n"
                    f"Номер замовлення: {order_id}\n"
                    f"Сума: {amount}\n"
                    f"Опис: {payment_description}\n"
                    f"ID транзакції: {transaction_id}\n"
                    f"Дата: {payment_date.replace('T', ' ') if payment_date else ''}\n\n"
                    f"Дякуємо за ваш платіж!"
                )

                # Create a scheduled message to be sent immediately
                scheduled_message = ScheduledMessage(
                    message_id=f"payment_{order_id}_{transaction_id}",
                    chat_id=user_id,
                    message_text=message_text,
                    send_time=timezone.now(),
                    user=user
                )
                scheduled_message.save()
                logger.info(f"Scheduled payment receipt notification for user {user_id}")

            except UsersBot.DoesNotExist:
                logger.error(f"User with ID {user_id} not found in the database")
            except Exception as e:
                logger.error(f"Error scheduling payment notification: {str(e)}")

    except Exception as e:
        logger.error(f"Error processing payment callback: {str(e)}")

    return render(request, 'succes.html')

def failed(request, ):
    return render(request, 'failed.html')

def error(request, ):
    return render(request, '404.html')


def chat(request):

    def get_records_based_on_model_type(model_type, id):
        if model_type == "appointment":
            return Appointments.objects.get(id=id)
        elif model_type == "intervention":
            return Appointments.objects.get(id=id)
        elif model_type == "aid":
            return AidCalls.objects.get(id=id)




    model_type = request.GET.get('model', None)
    id = request.GET.get('id', None)

    records = get_records_based_on_model_type(model_type, id)

    def get_content(records):
        chat = records.chat
        chat_list = [{"sender": k.split('\n')[0], "timestamp": k.split('\n')[1], "message": v} for k, v in chat.items()]
        chat_list.sort(key=lambda x: datetime.strptime(x["timestamp"], "%d-%m-%Y %H:%M:%S"))
        return chat_list


    context = {"user": records, "chats": get_content(records)}


    return render(request, './chats.html', context)
