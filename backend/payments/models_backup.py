
from django.db import models
from django.db.models import Q


class RentInvoice(models.Model):

    class Status(models.TextChoices):
        UNPAID = "UNPAID", "Unpaid"
        PARTIALLY_PAID = "PARTIALLY_PAID", "Partially Paid"
        PAID = "PAID", "Paid"
        OVERDUE = "OVERDUE", "Overdue"
        CANCELLED = "CANCELLED", "Cancelled"

    stay = models.ForeignKey(
        "stays.Stay",
        on_delete=models.PROTECT,
        related_name="invoices"
    )

    invoice_number = models.CharField(
        max_length=50,
        unique=True
    )

    billing_month = models.DateField(
        help_text="Use the first day of the billing month."
    )

    rent_amount = models.DecimalField(
        max_digits=10,
        decimal_places=2
    )

    additional_charges = models.DecimalField(
        max_digits=10,
        decimal_places=2,
        default=0
    )

    discount = models.DecimalField(
        max_digits=10,
        decimal_places=2,
        default=0
    )

    total_amount = models.DecimalField(
        max_digits=10,
        decimal_places=2
    )

    due_date = models.DateField()

    status = models.CharField(
        max_length=20,
        choices=Status.choices,
        default=Status.UNPAID
    )

    created_at = models.DateTimeField(auto_now_add=True)

    updated_at = models.DateTimeField(auto_now=True)

    class Meta:
        constraints = [
            models.UniqueConstraint(
                fields=["stay", "billing_month"],
                name="unique_invoice_per_stay_month"
            ),
            models.CheckConstraint(
                condition=Q(rent_amount__gte=0),
                name="invoice_rent_nonnegative"
            ),
            models.CheckConstraint(
                condition=Q(additional_charges__gte=0),
                name="invoice_charges_nonnegative"
            ),
            models.CheckConstraint(
                condition=Q(discount__gte=0),
                name="invoice_discount_nonnegative"
            ),
            models.CheckConstraint(
                condition=Q(total_amount__gte=0),
                name="invoice_total_nonnegative"
            ),
        ]

    def __str__(self):
        return f"{self.invoice_number} - {self.stay}"



class Payment(models.Model):

    class Method(models.TextChoices):
        CASH = "CASH", "Cash"
        UPI = "UPI", "UPI"
        BANK_TRANSFER = "BANK_TRANSFER", "Bank Transfer"
        PAYMENT_GATEWAY = "PAYMENT_GATEWAY", "Payment Gateway"

    class Status(models.TextChoices):
        PENDING = "PENDING", "Pending"
        SUCCESS = "SUCCESS", "Successful"
        FAILED = "FAILED", "Failed"
        REFUNDED = "REFUNDED", "Refunded"

    resident = models.ForeignKey(
        "residents.ResidentProfile",
        on_delete=models.PROTECT,
        related_name="payments"
    )

    property = models.ForeignKey(
        "properties.PGProperty",
        on_delete=models.PROTECT,
        related_name="payments"
    )

    amount = models.DecimalField(
        max_digits=10,
        decimal_places=2
    )

    payment_method = models.CharField(
        max_length=30,
        choices=Method.choices
    )

    transaction_id = models.CharField(
        max_length=150,
        unique=True,
        null=True,
        blank=True
    )

    reference_number = models.CharField(
        max_length=150,
        blank=True
    )

    payment_date = models.DateTimeField()

    status = models.CharField(
        max_length=20,
        choices=Status.choices,
        default=Status.PENDING
    )

    received_by = models.ForeignKey(
        "accounts.User",
        on_delete=models.SET_NULL,
        null=True,
        blank=True,
        related_name="received_payments"
    )

    created_at = models.DateTimeField(auto_now_add=True)

    updated_at = models.DateTimeField(auto_now=True)

    class Meta:
        constraints = [
            models.CheckConstraint(
                condition=Q(amount__gt=0),
                name="payment_amount_positive"
            )
        ]

    def __str__(self):
        return f"{self.resident.user.full_name} - {self.amount}"



class PaymentAllocation(models.Model):

    payment = models.ForeignKey(
        Payment,
        on_delete=models.PROTECT,
        related_name="allocations"
    )

    invoice = models.ForeignKey(
        RentInvoice,
        on_delete=models.PROTECT,
        related_name="allocations"
    )

    amount_allocated = models.DecimalField(
        max_digits=10,
        decimal_places=2
    )

    created_at = models.DateTimeField(auto_now_add=True)

    class Meta:
        constraints = [
            models.UniqueConstraint(
                fields=["payment", "invoice"],
                name="unique_payment_invoice_allocation"
            ),
            models.CheckConstraint(
                condition=Q(amount_allocated__gt=0),
                name="allocation_amount_positive"
            )
        ]

    def __str__(self):
        return (
            f"Payment {self.payment_id} - "
            f"Invoice {self.invoice_id} - "
            f"{self.amount_allocated}"
        )
