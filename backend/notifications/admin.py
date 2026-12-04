
from django.contrib import admin
from .models import Notification, NotificationDelivery


@admin.register(Notification)
class NotificationAdmin(admin.ModelAdmin):

    list_display = (
        "title",
        "recipient",
        "property",
        "notification_type",
        "is_read",
        "created_at",
    )

    list_filter = (
        "notification_type",
        "is_read",
        "created_at",
    )

    search_fields = (
        "title",
        "recipient__email",
        "recipient__full_name",
        "property__name",
    )

    readonly_fields = (
        "created_at",
        "read_at",
    )


@admin.register(NotificationDelivery)
class NotificationDeliveryAdmin(admin.ModelAdmin):

    list_display = (
        "notification",
        "channel",
        "recipient_address",
        "status",
        "sent_at",
        "delivered_at",
    )

    list_filter = (
        "channel",
        "status",
    )

    search_fields = (
        "recipient_address",
        "provider_reference",
    )
