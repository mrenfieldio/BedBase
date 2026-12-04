
from django.db import models
from django.conf import settings


class Notification(models.Model):

    class NotificationType(models.TextChoices):
        RENT_REMINDER = "RENT_REMINDER", "Rent Reminder"
        PAYMENT_RECEIVED = "PAYMENT_RECEIVED", "Payment Received"
        COMPLAINT_UPDATE = "COMPLAINT_UPDATE", "Complaint Update"
        INVITATION = "INVITATION", "Staff Invitation"
        ANNOUNCEMENT = "ANNOUNCEMENT", "Announcement"
        MAINTENANCE = "MAINTENANCE", "Maintenance Update"
        GENERAL = "GENERAL", "General Notification"

    recipient = models.ForeignKey(
        settings.AUTH_USER_MODEL,
        on_delete=models.CASCADE,
        related_name="notifications"
    )

    property = models.ForeignKey(
        "properties.PGProperty",
        on_delete=models.SET_NULL,
        null=True,
        blank=True,
        related_name="notifications"
    )

    title = models.CharField(max_length=200)

    message = models.TextField()

    notification_type = models.CharField(
        max_length=30,
        choices=NotificationType.choices,
        default=NotificationType.GENERAL
    )

    is_read = models.BooleanField(default=False)

    read_at = models.DateTimeField(
        null=True,
        blank=True
    )

    created_at = models.DateTimeField(auto_now_add=True)

    class Meta:
        ordering = ["-created_at"]

        indexes = [
    models.Index(
        fields=["recipient", "is_read"],
        name="notif_rec_read_idx"
    ),
    models.Index(
        fields=["recipient", "-created_at"],
        name="notif_rec_date_idx"
    ),
]

    def __str__(self):
        return f"{self.title} - {self.recipient.email}"


class NotificationDelivery(models.Model):

    class Channel(models.TextChoices):
        EMAIL = "EMAIL", "Email"
        SMS = "SMS", "SMS"
        WHATSAPP = "WHATSAPP", "WhatsApp"

    class Status(models.TextChoices):
        PENDING = "PENDING", "Pending"
        SENT = "SENT", "Sent"
        DELIVERED = "DELIVERED", "Delivered"
        FAILED = "FAILED", "Failed"

    notification = models.ForeignKey(
        Notification,
        on_delete=models.CASCADE,
        related_name="deliveries"
    )

    channel = models.CharField(
        max_length=20,
        choices=Channel.choices
    )

    recipient_address = models.CharField(
        max_length=255
    )

    status = models.CharField(
        max_length=20,
        choices=Status.choices,
        default=Status.PENDING
    )

    provider_reference = models.CharField(
        max_length=255,
        blank=True
    )

    error_message = models.TextField(blank=True)

    sent_at = models.DateTimeField(
        null=True,
        blank=True
    )

    delivered_at = models.DateTimeField(
        null=True,
        blank=True
    )

    created_at = models.DateTimeField(auto_now_add=True)

    class Meta:
        constraints = [
            models.UniqueConstraint(
                fields=["notification", "channel"],
                name="unique_notification_delivery_channel"
            )
        ]

    def __str__(self):
        return f"{self.notification.title} - {self.channel}"
