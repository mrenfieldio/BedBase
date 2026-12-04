from django.contrib import admin
from .models import Stay


@admin.register(Stay)
class StayAdmin(admin.ModelAdmin):

    list_display = (
        "resident",
        "property",
        "bed",
        "move_in_date",
        "expected_move_out_date",
        "monthly_rent",
        "status",
    )

    list_filter = (
        "status",
        "property",
        "move_in_date",
    )

    search_fields = (
        "resident__user__full_name",
        "resident__user__email",
        "property__name",
        "bed__bed_number",
    )

    readonly_fields = (
        "created_at",
        "updated_at",
    )