
import logging

from django.conf import settings
from django.utils import timezone

from communications.services.whatsapp_service import send_whatsapp_template
from invitations.models import ResidentInvitation
from invitations.services.resident_invitation_email import (
    send_resident_invitation_email,
)

logger = logging.getLogger(__name__)


def dispatch_resident_invitation(invitation):
    """
    Dispatch a resident invitation through an eligible channel.

    WhatsApp is used only when:
    - The resident has the required WhatsApp permission.
    - The invitation has a phone number.
    - The invitation template is enabled for sending.

    Email is used when WhatsApp is unavailable.
    """

    invitation = (
        ResidentInvitation.objects
        .select_related("property")
        .get(pk=invitation.pk)
    )

    if invitation.status != ResidentInvitation.Status.PENDING:
        raise ValueError("Only pending invitations can be dispatched.")

    if invitation.expires_at <= timezone.now():
        raise ValueError("This invitation has expired.")

    whatsapp_enabled = getattr(
        settings,
        "WHATSAPP_INVITATION_TEMPLATE_ENABLED",
        False,
    )

    if invitation.whatsapp_consent and invitation.phone and whatsapp_enabled:

        frontend_url = settings.FRONTEND_URL.rstrip("/")
        invitation_link = (
            f"{frontend_url}/resident-accept-invitation/"
            f"{invitation.token}"
        )

        try:
            return send_whatsapp_template(
                recipient=invitation.phone,
                template_name="bedbase_resident_invitation",
                language_code="en",  # Changed from en_US
                body_parameters=[
                    invitation.resident_name,
                    invitation.property.name,
                    invitation_link,
                ],
                resident_invitation=invitation,
            )

        except Exception:
            logger.exception(
                "WhatsApp invitation dispatch failed for invitation ID %s",
                invitation.id,
            )

    send_resident_invitation_email(invitation)

    return {
        "channel": "EMAIL",
        "message": "Invitation email dispatched.",
    }
