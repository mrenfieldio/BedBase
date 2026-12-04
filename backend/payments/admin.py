
from django.contrib import admin
from .models import RentInvoice, Payment, PaymentAllocation


@admin.register(RentInvoice)
class RentInvoiceAdmin(admin.ModelAdmin):
    list_display = (
        "invoice_number",
        "stay",
        "billing_month",
        "total_amount",
        "due_date",
        "status",
    )
    list_filter = ("status", "billing_month")
    search_fields = ("invoice_number",)


@admin.register(Payment)
class PaymentAdmin(admin.ModelAdmin):
    list_display = (
        "resident",
        "property",
        "amount",
        "payment_method",
        "payment_date",
        "status",
    )
    list_filter = ("status", "payment_method", "payment_date")
    search_fields = (
        "resident__user__full_name",
        "resident__user__email",
        "transaction_id",
    )


@admin.register(PaymentAllocation)
class PaymentAllocationAdmin(admin.ModelAdmin):
    list_display = (
        "payment",
        "invoice",
        "amount_allocated",
        "created_at",
    )
