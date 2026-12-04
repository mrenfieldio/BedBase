import secrets

from datetime import timedelta

from django.conf import settings
from django.core.mail import send_mail
from django.contrib.auth.hashers import make_password
from django.utils import timezone

from .models import EmailOTP


def generate_otp():
    return str(secrets.randbelow(900000) + 100000)


def send_email_otp(email):

    email = email.strip().lower()

    otp_record = EmailOTP.objects.filter(
        email=email
    ).first()

    now = timezone.now()

    # Resend cooldown: 60 seconds
    if otp_record:

        if (
            now - otp_record.last_sent_at
        ).total_seconds() < 60:

            raise ValueError(
                "Please wait 60 seconds before requesting another OTP."
            )

    otp = generate_otp()

    otp_hash = make_password(otp)

    EmailOTP.objects.update_or_create(
        email=email,
        defaults={
            "otp_hash": otp_hash,
            "expires_at": now + timedelta(minutes=5),
            "last_sent_at": now,
            "attempts": 0,
            "verified_at": None,
            "consumed_at": None,
        }
    )

    subject = "Verify Your Email - BedBase PG Management"

    message = f"""
Hello,

Your email verification OTP is:

{otp}

This OTP is valid for 5 minutes.

Please do not share this OTP with anyone.

Regards,
BedBase PG Management Team
"""

    send_mail(
        subject,
        message,
        settings.DEFAULT_FROM_EMAIL,
        [email],
        fail_silently=False,
    )

    return True