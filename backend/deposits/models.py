
from django.db import models
from django.db.models import Q


class SecurityDeposit(models.Model):

    class Status(models.TextChoices):
        PENDING = "PENDING", "Pending"
        HELD = "HELD", "Held"
        PARTIALLY_REFUNDED = "PARTIALLY_REFUNDED", "Partially Refunded"
        REFUNDED = "REFUNDED", "Refunded"
        CLOSED = "CLOSED", "Closed"

    stay = models.OneToOneField(
        "stays.Stay",
        on_delete=models.PROTECT,
        related_name="security_deposit"
    )

    amount = models.DecimalField(
        max_digits=10,
        decimal_places=2
    )

    due_date = models.DateField(
        null=True,
        blank=True
    )

    received_date = models.DateField(
        null=True,
        blank=True
    )

    status = models.CharField(
        max_length=25,
        choices=Status.choices,
        default=Status.PENDING
    )

    notes = models.TextField(blank=True)

    created_at = models.DateTimeField(auto_now_add=True)

    updated_at = models.DateTimeField(auto_now=True)

    class Meta:
        constraints = [
            models.CheckConstraint(
                condition=Q(amount__gt=0),
                name="security_deposit_amount_positive"
            )
        ]

    def __str__(self):
        return (
            f"Security Deposit - "
            f"{self.stay.resident.user.full_name} - "
            f"{self.amount}"
        )


class DepositTransaction(models.Model):

    class TransactionType(models.TextChoices):
        COLLECTION = "COLLECTION", "Deposit Collection"
        REFUND = "REFUND", "Refund"
        ADJUSTMENT = "ADJUSTMENT", "Deduction / Adjustment"

    security_deposit = models.ForeignKey(
        SecurityDeposit,
        on_delete=models.PROTECT,
        related_name="transactions"
    )

    transaction_type = models.CharField(
        max_length=20,
        choices=TransactionType.choices
    )

    amount = models.DecimalField(
        max_digits=10,
        decimal_places=2
    )

    transaction_date = models.DateField()

    reference_number = models.CharField(
        max_length=150,
        blank=True
    )

    description = models.TextField(blank=True)

    recorded_by = models.ForeignKey(
        "accounts.User",
        on_delete=models.SET_NULL,
        null=True,
        blank=True,
        related_name="recorded_deposit_transactions"
    )

    created_at = models.DateTimeField(auto_now_add=True)

    class Meta:
        constraints = [
            models.CheckConstraint(
                condition=Q(amount__gt=0),
                name="deposit_transaction_amount_positive"
            )
        ]

    def __str__(self):
        return (
            f"{self.transaction_type} - "
            f"{self.amount} - "
            f"Deposit {self.security_deposit_id}"
        )
