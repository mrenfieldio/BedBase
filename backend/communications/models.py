
from django.db import models


class WhatsAppMessage(models.Model):

    class Status(models.TextChoices):
        ACCEPTED = "ACCEPTED", "Accepted"
        SENT = "SENT", "Sent"
        DELIVERED = "DELIVERED", "Delivered"
        READ = "READ", "Read"
        FAILED = "FAILED", "Failed"

    message_id = models.CharField(
        max_length=255,
        unique=True,
        db_index=True,
    )
    
    resident_invitation = models.ForeignKey(
        "invitations.ResidentInvitation",
        on_delete=models.SET_NULL,
        null=True,
        blank=True,
        related_name="whatsapp_messages"
    )

    recipient = models.CharField(max_length=20)

    template_name = models.CharField(
        max_length=100,
        blank=True,
        null=True,
    )

    status = models.CharField(
        max_length=20,
        choices=Status.choices,
        default=Status.ACCEPTED,
        db_index=True,
    )

    error_details = models.JSONField(
        blank=True,
        null=True,
    )

    accepted_at = models.DateTimeField(
        auto_now_add=True,
    )

    sent_at = models.DateTimeField(
        blank=True,
        null=True,
    )

    delivered_at = models.DateTimeField(
        blank=True,
        null=True,
    )

    read_at = models.DateTimeField(
        blank=True,
        null=True,
    )

    created_at = models.DateTimeField(
        auto_now_add=True,
    )

    updated_at = models.DateTimeField(
        auto_now=True,
    )

    class Meta:
        ordering = ["-created_at"]
        verbose_name = "WhatsApp Message"
        verbose_name_plural = "WhatsApp Messages"

    def __str__(self):
        return f"{self.recipient} - {self.status}"
