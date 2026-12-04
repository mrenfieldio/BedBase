
from django.contrib import admin
from .models import SecurityDeposit, DepositTransaction


@admin.register(SecurityDeposit)
class SecurityDepositAdmin(admin.ModelAdmin):

    list_display = (
        "stay",
        "amount",
        "due_date",
        "received_date",
        "status",
    )

    list_filter = ("status", "due_date")

    search_fields = (
        "stay__resident__user__full_name",
        "stay__resident__user__email",
    )


@admin.register(DepositTransaction)
class DepositTransactionAdmin(admin.ModelAdmin):

    list_display = (
        "security_deposit",
        "transaction_type",
        "amount",
        "transaction_date",
        "recorded_by",
    )

    list_filter = ("transaction_type", "transaction_date")

    search_fields = (
        "reference_number",
        "security_deposit__stay__resident__user__full_name",
    )
