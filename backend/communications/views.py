import json
import hmac
import hashlib
import logging

from datetime import datetime, timezone as datetime_timezone

from django.conf import settings
from django.db import transaction
from django.http import HttpResponse
from django.utils import timezone
from django.views import View
from django.views.decorators.csrf import csrf_exempt
from django.utils.decorators import method_decorator

from communications.models import WhatsAppMessage


logger = logging.getLogger(__name__)


# Prevent older webhook events from overwriting newer statuses.
STATUS_PRIORITY = {
    WhatsAppMessage.Status.ACCEPTED: 0,
    WhatsAppMessage.Status.SENT: 1,
    WhatsAppMessage.Status.DELIVERED: 2,
    WhatsAppMessage.Status.READ: 3,
}


@method_decorator(csrf_exempt, name="dispatch")
class WhatsAppWebhookView(View):

    def get(self, request, *args, **kwargs):
        """Meta webhook verification endpoint."""

        mode = request.GET.get("hub.mode")
        token = request.GET.get("hub.verify_token")
        challenge = request.GET.get("hub.challenge")

        expected_token = getattr(
            settings,
            "WHATSAPP_VERIFY_TOKEN",
            None
        )

        if (
            mode == "subscribe"
            and expected_token
            and token == expected_token
            and challenge
        ):
            return HttpResponse(challenge, status=200)

        return HttpResponse("Verification failed", status=403)

    def post(self, request, *args, **kwargs):
        """Receive and process WhatsApp webhook events."""

        app_secret = getattr(settings, "META_APP_SECRET", None)

        if not app_secret:
            logger.error(
                "WhatsApp webhook App Secret is not configured."
            )
            return HttpResponse(status=500)

        # Verify Meta's webhook signature.
        signature = request.headers.get(
            "X-Hub-Signature-256",
            ""
        )

        expected_signature = "sha256=" + hmac.new(
            app_secret.encode("utf-8"),
            request.body,
            hashlib.sha256
        ).hexdigest()

        if not hmac.compare_digest(
            signature,
            expected_signature
        ):
            logger.warning(
                "WhatsApp webhook signature verification failed."
            )
            return HttpResponse("Invalid signature", status=403)

        # Parse the verified request.
        try:
            payload = json.loads(request.body)
        except (json.JSONDecodeError, UnicodeDecodeError):
            return HttpResponse("Invalid JSON", status=400)

        if not isinstance(payload, dict):
            return HttpResponse("Invalid payload", status=400)
        
        logger.warning(
            "WEBHOOK PAYLOAD STRUCTURE: object=%s, entries=%s",
            payload.get("object"),
            len(payload.get("entry", []))
        )

        # Process message delivery-status updates.
        processed_count = 0

        try:
            for entry in payload.get("entry", []):
                for change in entry.get("changes", []):
                    value = change.get("value", {})

                    statuses = value.get("statuses", [])

                    logger.warning(
                        "WEBHOOK CHANGE: field=%s, status_count=%s, has_messages=%s",
                        change.get("field"),
                        len(statuses),
                        bool(value.get("messages"))
                    )

                    for status_event in statuses:
                        logger.warning(
                        "WhatsApp status event: message_id=%s, status=%s",
                        status_event.get("id"),
                        status_event.get("status")
                    )

                        if self.process_status_event(status_event):
                            processed_count += 1

        except Exception:
            logger.exception(
                "Error processing WhatsApp webhook event."
            )
            # Return 500 so Meta can retry a processing failure.
            return HttpResponse(status=500)

        logger.info(
            "WhatsApp webhook processed. Status events: %s",
            processed_count
        )

        return HttpResponse("EVENT_RECEIVED", status=200)

    @staticmethod
    def process_status_event(status_event):
        """Update a WhatsAppMessage from a Meta status event."""

        message_id = status_event.get("id")
        meta_status = status_event.get("status", "").lower()

        if not message_id:
            logger.warning(
                "WhatsApp status event received without a message ID."
            )
            return False

        status_mapping = {
            "sent": WhatsAppMessage.Status.SENT,
            "delivered": WhatsAppMessage.Status.DELIVERED,
            "read": WhatsAppMessage.Status.READ,
            "failed": WhatsAppMessage.Status.FAILED,
        }

        new_status = status_mapping.get(meta_status)

        if not new_status:
            logger.info(
                "Ignoring unsupported WhatsApp status: %s",
                meta_status
            )
            return False

        # Convert Meta's Unix timestamp into an aware datetime.
        event_time = None
        timestamp = status_event.get("timestamp")

        if timestamp is not None:
            try:
                event_time = datetime.fromtimestamp(
                    int(timestamp),
                    tz=datetime_timezone.utc
                )
            except (ValueError, TypeError, OverflowError, OSError):
                logger.warning(
                    "Invalid timestamp in WhatsApp status event."
                )
                return False

        with transaction.atomic():
            try:
                message = (
                    WhatsAppMessage.objects
                    .select_for_update()
                    .get(message_id=message_id)
                )
            except WhatsAppMessage.DoesNotExist:
                logger.warning(
                    "WhatsApp status received for an unknown message ID."
                )
                return False

            current_status = message.status

            # FAILED is terminal for this delivery attempt.
            # Do not downgrade DELIVERED or READ to FAILED.
            if current_status == WhatsAppMessage.Status.FAILED:
                return False

            if new_status == WhatsAppMessage.Status.FAILED:
                if current_status in (
                    WhatsAppMessage.Status.DELIVERED,
                    WhatsAppMessage.Status.READ,
                ):
                    return False

            else:
                current_priority = STATUS_PRIORITY.get(
                    current_status,
                    -1
                )
                new_priority = STATUS_PRIORITY[new_status]

                if new_priority <= current_priority:
                    return False

            message.status = new_status
            update_fields = ["status", "updated_at"]

            # Store the relevant delivery timestamp.
            if event_time:
                timestamp_field = {
                    WhatsAppMessage.Status.SENT: "sent_at",
                    WhatsAppMessage.Status.DELIVERED: "delivered_at",
                    WhatsAppMessage.Status.READ: "read_at",
                }.get(new_status)

                if timestamp_field:
                    setattr(message, timestamp_field, event_time)
                    update_fields.append(timestamp_field)

            # Store Meta's failure information.
            if new_status == WhatsAppMessage.Status.FAILED:
                message.error_details = {
                    "errors": status_event.get("errors", [])
                }
                update_fields.append("error_details")

            message.save(update_fields=update_fields)

        logger.warning(
        "WhatsApp message status updated: %s",
        new_status
    )

        return True