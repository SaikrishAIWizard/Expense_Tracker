import random
from django.core.mail import send_mail
from django.conf import settings
from .models import OTP

def generate_otp():
    return f"{random.randint(1000, 9999)}"

def send_otp_email(email, otp_code):
    subject = 'Your OTP Code'
    message = f'Mail id is {email}  and its OTP code is {otp_code}. It will expire in 5 minutes.'
    from_email = settings.EMAIL_HOST_USER
    print(from_email)
    send_mail(subject, message, from_email, [from_email])

def create_and_send_otp(email):
    otp_code = generate_otp()
    OTP.objects.create(email=email, code=otp_code)
    send_otp_email(email, otp_code)
    return otp_code
