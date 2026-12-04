from django.contrib import admin
from .models import ResidentProfile


@admin.register(ResidentProfile)
class ResidentProfileAdmin(admin.ModelAdmin):

    list_display = (
        "user",
        "date_of_birth",
        "emergency_contact_name",
        "emergency_contact_phone",
    )

    search_fields = (
        "user__full_name",
        "user__email",
        "emergency_contact_name",
    )