
from django.contrib import admin
from .models import Complaint


@admin.register(Complaint)
class ComplaintAdmin(admin.ModelAdmin):

    list_display = (
        "title",
        "property",
        "resident",
        "category",
        "priority",
        "status",
        "assigned_to",
        "created_at",
    )

    list_filter = (
        "property",
        "category",
        "priority",
        "status",
    )

    search_fields = (
        "title",
        "resident__user__full_name",
        "resident__user__email",
        "property__name",
    )

    readonly_fields = (
        "created_at",
        "updated_at",
        "resolved_at",
    )
