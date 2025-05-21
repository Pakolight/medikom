from django.db import models

class APIToken(models.Model):
    access_token = models.CharField(max_length=512)
    token_type = models.CharField(max_length=50)
    expires_in = models.IntegerField()
    login = models.CharField(max_length=100)
    spz_details = models.JSONField()
    issued_at = models.DateTimeField()
    expires_at = models.DateTimeField()

    def __str__(self):
        return f'Token for {self.login}'

class APICredentialsEasyPay(models.Model):
    appId = models.CharField(max_length=512)
    expires_in = models.IntegerField()
    issued_at = models.DateTimeField()
    expires_at = models.DateTimeField()

    def __str__(self):
        return f'AppId for EasyPay {self.appId}'

class UsersBot(models.Model):
    from_user_id = models.CharField(max_length=128, verbose_name="user id from telegram", unique=True)
    username = models.CharField(max_length=150, verbose_name="user username from telegram", blank=True, null=True)
    first_name = models.CharField(max_length=150, verbose_name="user first name from telegram", blank=True, null=True)
    last_name = models.CharField(max_length=150, verbose_name="user last name from telegram", blank=True, null=True)
    full_name = models.CharField(max_length=150, verbose_name="user full name from telegram", blank=True, null=True)
    is_bot = models.BooleanField(default=False)
    ban = models.BooleanField(default=False)
    ban_id = models.CharField(max_length=128, verbose_name="user id_message from telegram",)
    class Meta:
        verbose_name = "_ Усі користувачі _"
        verbose_name_plural = "_ Усі користувачі _"
    def __str__(self):
        return f"{self.first_name} {self.last_name}"


class AidCalls(models.Model):
    created_at = models.DateTimeField(auto_now_add=True)
    description = models.TextField(max_length=200, verbose_name="descriptions of calls", null=True)
    phone = models.CharField(max_length=128, verbose_name="phone from users massage of calls", null=True)
    phone_telega = models.CharField(max_length=128, verbose_name="phone_telega of calls", null=True)
    cod = models.CharField(max_length=128, verbose_name="cod from a door of calls", null=True)
    room = models.TextField(max_length=128, verbose_name="room of calls", null=True)
    entrance = models.CharField(max_length=128, verbose_name="entrance of house of calls", null=True)
    house = models.CharField(max_length=128, verbose_name="house of calls", null=True)
    street = models.CharField(max_length=128, verbose_name="street of calls", null=True)
    city = models.CharField(max_length=128, verbose_name="city of calls", null=True)
    short_list = models.CharField(max_length=200, verbose_name="address of calls", null=True)
    location = models.TextField(max_length=200, verbose_name="location of calls", null=True)
    status = models.CharField(max_length=50, verbose_name="Specialist or sphere of treatment",)
    index_message = models.CharField(max_length=64, verbose_name="phone from users massage of calls", null=True)
    chat = models.JSONField(null=True)
    user = models.ForeignKey(to=UsersBot, on_delete=models.PROTECT)

    class Meta:
        verbose_name = "Швидка"
        verbose_name_plural = "Швидка"
    def __str__(self):
        return f"{self.user.first_name} {self.user.last_name}"


class ScheduledMessage(models.Model):
    message_id = models.TextField(unique=True)
    chat_id = models.BigIntegerField()
    message_text = models.TextField()
    send_time = models.DateTimeField()
    attempts = models.IntegerField(default=0)
    user = models.ForeignKey(to=UsersBot, on_delete=models.PROTECT)

    def __str__(self):
        return f"Message to {self.chat_id} at {self.send_time}"

class Appointments(models.Model):
    created_at = models.DateTimeField(auto_now_add=True)
    first_name = models.CharField(max_length=150, verbose_name="user first name from telegram", blank=True, null=True)
    last_name = models.CharField(max_length=150, verbose_name="user  last name from telegram", blank=True, null=True)
    middle_name = models.CharField(max_length=150, verbose_name="user middle name  from telegram", blank=True, null=True)
    appointment_for = models.JSONField(verbose_name="Patient from ELEKS", blank=True, null=True)
    operator_appointment = models.CharField(max_length=150, verbose_name="operator who worked ower call", blank=True, null=True)
    appointment_address = models.CharField(max_length=200, verbose_name="Address of clinic", blank=True, null=True)
    appointment_time = models.DateTimeField(verbose_name="Time schedule of appointment", blank=True, null=True)
    appointment_coments = models.TextField(verbose_name="Comments from the patient", blank=True, null=True)
    appointment_specialist = models.CharField(max_length=150, verbose_name="Specialist or sphere of treatment", blank=True, null=True)
    status = models.CharField(max_length=50, verbose_name="Specialist or sphere of treatment",)
    phone = models.CharField(max_length=128, verbose_name="phone from users massage of calls", null=True)
    index_message = models.CharField(max_length=64, verbose_name="phone from users massage of calls", null=True)
    chat = models.JSONField(null=True)
    user = models.ForeignKey(to=UsersBot, on_delete=models.PROTECT)

    class Meta:
        verbose_name = "Консультації"
        verbose_name_plural = "Консультації"
    def __str__(self):
        return f"{self.first_name} {self.last_name}"


class Intervention(models.Model):
    created_at = models.DateTimeField(auto_now_add=True)
    first_name = models.CharField(max_length=150, verbose_name="user first name from telegram", blank=True, null=True)
    last_name = models.CharField(max_length=150, verbose_name="user  last name from telegram", blank=True, null=True)
    middle_name = models.CharField(max_length=150, verbose_name="user middle name  from telegram", blank=True, null=True)
    operator_intervention = models.CharField(max_length=150, verbose_name="operator who worked ower call", blank=True, null=True)
    intervention_coments = models.TextField(verbose_name="Comments from the patient", blank=True, null=True)
    intervention_specialist = models.CharField(max_length=150, verbose_name="Specialist or sphere of treatment", blank=True, null=True)
    status = models.CharField(max_length=50, verbose_name="Specialist or sphere of treatment",)
    phone = models.CharField(max_length=128, verbose_name="phone from users massage of calls", null=True)
    index_message = models.CharField(max_length=64, verbose_name="phone from users massage of calls", null=True)
    chat = models.JSONField(null=True)
    user = models.ForeignKey(to=UsersBot, on_delete=models.PROTECT)
    class Meta:
        verbose_name = "Операції"
        verbose_name_plural = "Операції"
    def __str__(self):
        return f"{self.first_name} {self.last_name}"






class PaymentResult(models.Model):
    order_id = models.CharField(max_length=255, verbose_name="Order ID from payment system", unique=True)
    status = models.CharField(max_length=50, verbose_name="Payment status")
    amount = models.DecimalField(max_digits=10, decimal_places=2, verbose_name="Payment amount", null=True, blank=True)
    transaction_id = models.CharField(max_length=255, verbose_name="Transaction ID", null=True, blank=True)
    payment_date = models.DateTimeField(verbose_name="Payment date", null=True, blank=True)
    description = models.TextField(verbose_name="Payment description", null=True, blank=True)
    created_at = models.DateTimeField(auto_now_add=True)
    updated_at = models.DateTimeField(auto_now=True)
    
    class Meta:
        verbose_name = "Payment Result"
        verbose_name_plural = "Payment Results"
        
    def __str__(self):
        return f"Payment {self.order_id} - {self.status}"


