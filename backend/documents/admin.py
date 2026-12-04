
from django.contrib import admin
from .models import Document


@admin.register(Document)
class DocumentAdmin(admin.ModelAdmin):

    list_display = (
        "title",
        "document_type",
        "property",
        "resident",
        "stay",
        "uploaded_by",
        "expiry_date",
        "uploaded_at",
    )

    list_filter = (
        "document_type",
        "property",
        "uploaded_at",
    )

    search_fields = (
        "title",
        "resident__user__full_name",
        "resident__user__email",
        "property__name",
    )

    readonly_fields = (
        "uploaded_at",
        "updated_at",
    )
