
import requests

from django.conf import settings
from django.utils import timezone

from communications.models import WhatsAppMessage


def send_whatsapp_template(
    recipient,
    template_name="hello_world",
    language_code="en_US",
    body_parameters=None,
    resident_invitation=None,
):
    """
    Send a WhatsApp template and save its details in MySQL.

    Supports both:
    - Simple hello_world test messages
    - Resident invitation templates with dynamic parameters
    """

    access_token = settings.WHATSAPP_ACCESS_TOKEN
    phone_number_id = settings.WHATSAPP_PHONE_NUMBER_ID
    api_version = settings.WHATSAPP_API_VERSION

    if not all([access_token, phone_number_id, api_version]):
        raise ValueError("WhatsApp API configuration is incomplete.")

    url = (
        f"https://graph.facebook.com/{api_version}/"
        f"{phone_number_id}/messages"
    )

    headers = {
        "Authorization": f"Bearer {access_token}",
        "Content-Type": "application/json",
    }

    template = {
        "name": template_name,
        "language": {
            "code": language_code,
        },
    }

    # Add dynamic body parameters when provided.
    if body_parameters:
        template["components"] = [
            {
                "type": "body",
                "parameters": [
                    {
                        "type": "text",
                        "text": str(parameter),
                    }
                    for parameter in body_parameters
                ],
            }
        ]

    payload = {
        "messaging_product": "whatsapp",
        "recipient_type": "individual",
        "to": recipient,
        "type": "template",
        "template": template,
    }

    response = requests.post(
        url,
        headers=headers,
        json=payload,
        timeout=20,
    )

    try:
        response_data = response.json()
    except ValueError:
        response_data = {"error": "Invalid response from Meta"}

    if not response.ok:
        raise RuntimeError(
            f"WhatsApp API request failed: {response_data}"
        )

    messages = response_data.get("messages", [])
    message_id = messages[0].get("id") if messages else None

    if not message_id:
        raise RuntimeError(
            "Meta accepted the request but did not return a message ID."
        )

    WhatsAppMessage.objects.create(
        message_id=message_id,
        recipient=recipient,
        template_name=template_name,
        resident_invitation=resident_invitation,
        status=WhatsAppMessage.Status.ACCEPTED,
        accepted_at=timezone.now(),
    )

    return response_data
