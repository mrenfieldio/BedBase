
from django.core.management.base import BaseCommand, CommandError

from communications.services.whatsapp_service import (
    send_whatsapp_template,
)


class Command(BaseCommand):
    help = "Send a WhatsApp test template message"

    def add_arguments(self, parser):
        parser.add_argument(
            "recipient",
            type=str,
            help="Recipient WhatsApp number with country code, digits only",
        )

    def handle(self, *args, **options):
        recipient = options["recipient"].strip()

        if not recipient.isdigit():
            raise CommandError(
                "Enter the recipient number using digits only, "
                "including the country code. Example: 919876543210"
            )

        try:
            result = send_whatsapp_template(
                recipient=recipient,
                template_name="hello_world",
                language_code="en_US",
            )

            message_id = (
                result.get("messages", [{}])[0].get("id", "Not returned")
            )

            self.stdout.write(
                self.style.SUCCESS(
                    f"WhatsApp request accepted by Meta. "
                    f"Message ID: {message_id}"
                )
            )

        except Exception as exc:
            raise CommandError(str(exc)) from exc
