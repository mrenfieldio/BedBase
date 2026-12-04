
from django.db import models
from django.conf import settings
from django.db.models import Q


class ExpenseCategory(models.Model):

    property = models.ForeignKey(
        "properties.PGProperty",
        on_delete=models.CASCADE,
        related_name="expense_categories"
    )

    name = models.CharField(max_length=100)

    description = models.TextField(blank=True)

    is_active = models.BooleanField(default=True)

    created_at = models.DateTimeField(auto_now_add=True)

    updated_at = models.DateTimeField(auto_now=True)

    class Meta:
        constraints = [
            models.UniqueConstraint(
                fields=["property", "name"],
                name="unique_expense_category_per_property"
            )
        ]

    def __str__(self):
        return f"{self.property.name} - {self.name}"


class Expense(models.Model):

    class PaymentMethod(models.TextChoices):
        CASH = "CASH", "Cash"
        UPI = "UPI", "UPI"
        BANK_TRANSFER = "BANK_TRANSFER", "Bank Transfer"
        CARD = "CARD", "Card"
        OTHER = "OTHER", "Other"

    property = models.ForeignKey(
        "properties.PGProperty",
        on_delete=models.PROTECT,
        related_name="expenses"
    )

    category = models.ForeignKey(
        ExpenseCategory,
        on_delete=models.PROTECT,
        related_name="expenses"
    )

    amount = models.DecimalField(
        max_digits=10,
        decimal_places=2
    )

    description = models.TextField()

    expense_date = models.DateField()

    payment_method = models.CharField(
        max_length=20,
        choices=PaymentMethod.choices
    )

    reference_number = models.CharField(
        max_length=150,
        blank=True
    )

    receipt = models.FileField(
        upload_to="expense_receipts/",
        null=True,
        blank=True
    )

    created_by = models.ForeignKey(
        settings.AUTH_USER_MODEL,
        on_delete=models.SET_NULL,
        null=True,
        blank=True,
        related_name="created_expenses"
    )

    created_at = models.DateTimeField(auto_now_add=True)

    updated_at = models.DateTimeField(auto_now=True)

    class Meta:
        ordering = ["-expense_date", "-created_at"]

        constraints = [
            models.CheckConstraint(
                condition=Q(amount__gt=0),
                name="expense_amount_positive"
            )
        ]

    def __str__(self):
        return f"{self.property.name} - {self.amount}"
