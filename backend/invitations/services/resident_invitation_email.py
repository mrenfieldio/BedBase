
from django.conf import settings
from django.core.mail import send_mail
from django.db import transaction
from django.utils import timezone


def send_resident_invitation_email(invitation, is_fallback=False):
    """
    Send a resident invitation email.

    is_fallback=False: Normal email.
    is_fallback=True: Email after confirmed WhatsApp failure.
    """

    with transaction.atomic():
        locked_invitation = (
            invitation.__class__.objects
            .select_for_update()
            .select_related("property")
            .get(pk=invitation.pk)
        )

        # Do not send another email if one has already been recorded.
        if locked_invitation.email_sent_at:
            return False

        if locked_invitation.status != "PENDING":
            return False

        if locked_invitation.expires_at <= timezone.now():
            return False

        frontend_url = settings.FRONTEND_URL.rstrip("/")

        invitation_link = (
            f"{frontend_url}/resident-accept-invitation/"
            f"{locked_invitation.token}"
        )

        subject = (
            f"Invitation to join {locked_invitation.property.name} - BedBase"
        )

        message = f"""
Hello,

You have been invited to join {locked_invitation.property.name}
on BedBase PG Manager.

Please use the link below to complete your resident registration:

{invitation_link}

This invitation link is valid for 7 days.

If you were not expecting this invitation, please ignore this email.

Thank you,
BedBase PG Manager
"""

        sent_count = send_mail(
            subject=subject,
            message=message,
            from_email=settings.DEFAULT_FROM_EMAIL,
            recipient_list=[locked_invitation.email],
            fail_silently=False,
        )

        if sent_count != 1:
            raise RuntimeError("Resident invitation email was not sent.")

        locked_invitation.email_sent_at = timezone.now()

        update_fields = ["email_sent_at"]

        if is_fallback:
            locked_invitation.email_fallback_sent = True
            update_fields.append("email_fallback_sent")

        locked_invitation.save(update_fields=update_fields)

        invitation.email_sent_at = locked_invitation.email_sent_at
        invitation.email_fallback_sent = (
            locked_invitation.email_fallback_sent
        )

    return True
