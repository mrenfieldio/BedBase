
from django.db import models
from django.db.models import Q
from django.core.exceptions import ValidationError
from django.conf import settings
from datetime import timedelta
from django.core.validators import MinValueValidator, MaxValueValidator
from decimal import Decimal

class Stay(models.Model):

    class Status(models.TextChoices):
        RESERVED = "RESERVED", "Reserved"
        ACTIVE = "ACTIVE", "Active"
        NOTICE_PERIOD = "NOTICE_PERIOD", "Notice Period"
        COMPLETED = "COMPLETED", "Completed"
        CANCELLED = "CANCELLED", "Cancelled"

    resident = models.ForeignKey(
        "residents.ResidentProfile",
        on_delete=models.PROTECT,
        related_name="stays"
    )

    property = models.ForeignKey(
        "properties.PGProperty",
        on_delete=models.PROTECT,
        related_name="stays"
    )

    bed = models.ForeignKey(
        "pg_rooms.Bed",
        on_delete=models.PROTECT,
        related_name="stays"
    )
    notice_period_days = models.PositiveSmallIntegerField(
    null=True,
    blank=True,
    validators=[
        MinValueValidator(1),
        MaxValueValidator(365),
    ],
    help_text="Contractual notice period agreed with this resident, in days."
)

    move_in_date = models.DateField()

    expected_move_out_date = models.DateField(
        null=True,
        blank=True
    )

    actual_move_out_date = models.DateField(
        null=True,
        blank=True
    )

    monthly_rent = models.DecimalField(
        max_digits=10,
        decimal_places=2
    )

    status = models.CharField(
        max_length=20,
        choices=Status.choices,
        default=Status.RESERVED
    )

    created_at = models.DateTimeField(auto_now_add=True)

    updated_at = models.DateTimeField(auto_now=True)

    class Meta:
        constraints = [
            models.CheckConstraint(
                condition=Q(monthly_rent__gt=0),
                name="stay_monthly_rent_positive"
            ),
            models.CheckConstraint(
                condition=(
                    Q(expected_move_out_date__isnull=True) |
                    Q(expected_move_out_date__gte=models.F("move_in_date"))
                ),
                name="stay_expected_checkout_valid"
            ),
            models.CheckConstraint(
                condition=(
                    Q(actual_move_out_date__isnull=True) |
                    Q(actual_move_out_date__gte=models.F("move_in_date"))
                ),
                name="stay_actual_checkout_valid"
            ),
            # models.UniqueConstraint(
            #     fields=["bed"],
            #     condition=Q(status__in=["ACTIVE", "NOTICE_PERIOD"]),
            #     name="unique_active_stay_per_bed"
            # ),
        ]

    def clean(self):
        errors = {}

        if self.bed_id and self.property_id:
            if self.bed.room.property_id != self.property_id:
                errors["bed"] = (
                    "The selected bed does not belong to this property."
                )

        if (
            self.actual_move_out_date
            and self.status not in [
                self.Status.COMPLETED,
                self.Status.CANCELLED
            ]
        ):
            errors["actual_move_out_date"] = (
                "An actual move-out date requires a completed or cancelled stay."
            )

        if errors:
            raise ValidationError(errors)

    def __str__(self):
        return (
            f"{self.resident.user.full_name} - "
            f"{self.property.name} - "
            f"{self.bed}"
        )
        

class StayNotice(models.Model):

    class Status(models.TextChoices):
        SUBMITTED = "SUBMITTED", "Submitted"
        APPROVED = "APPROVED", "Approved"
        REJECTED = "REJECTED", "Rejected"
        CANCELLED = "CANCELLED", "Cancelled"

    stay = models.ForeignKey(
        Stay,
        on_delete=models.PROTECT,
        related_name="notices"
    )

    notice_date = models.DateField()

    desired_move_out_date = models.DateField(
        null=True,
        blank=True
    )

    required_notice_days = models.PositiveSmallIntegerField()

    notice_end_date = models.DateField()

    status = models.CharField(
        max_length=20,
        choices=Status.choices,
        default=Status.SUBMITTED
    )
    rejection_reason = models.TextField(blank=True)

    # Early release approved by the PG owner
    approved_release_date = models.DateField(
        null=True,
        blank=True
    )

    early_release_reason = models.TextField(blank=True)

    approved_by = models.ForeignKey(
        settings.AUTH_USER_MODEL,
        on_delete=models.PROTECT,
        null=True,
        blank=True,
        related_name="approved_stay_notices"
    )

    approved_at = models.DateTimeField(
        null=True,
        blank=True
    )
    
    early_release_approved_by = models.ForeignKey(
        settings.AUTH_USER_MODEL,
        on_delete=models.PROTECT,
        null=True,
        blank=True,
        related_name="approved_early_stay_releases"
    )

    early_release_approved_at = models.DateTimeField(
        null=True,
        blank=True
    )

    # Separate authorization for waiving notice-period rent
    rent_waived = models.BooleanField(default=False)

    waiver_reason = models.TextField(blank=True)
    
    waived_amount = models.DecimalField(
    max_digits=10,
    decimal_places=2,
    default=Decimal("0.00"),
    validators=[MinValueValidator(Decimal("0.00"))],
    help_text="Amount of notice-period rent waived."
)

    waived_by = models.ForeignKey(
        settings.AUTH_USER_MODEL,
        on_delete=models.PROTECT,
        null=True,
        blank=True,
        related_name="waived_stay_notice_rent"
    )

    waived_at = models.DateTimeField(
        null=True,
        blank=True
    )

    created_at = models.DateTimeField(auto_now_add=True)

    updated_at = models.DateTimeField(auto_now=True)

    class Meta:
        constraints = [
            models.CheckConstraint(
                condition=Q(required_notice_days__gte=1),
                name="notice_required_days_positive"
            ),
            models.CheckConstraint(
                condition=Q(notice_end_date__gte=models.F("notice_date")),
                name="notice_end_date_valid"
            ),
            models.CheckConstraint(
                condition=(
                    Q(approved_release_date__isnull=True) |
                    Q(approved_release_date__gte=models.F("notice_date"))
                ),
                name="notice_release_date_valid"
            ),
        ]

        indexes = [
            models.Index(
                fields=["stay", "status"],
                name="stay_notice_status_idx"
            ),
        ]

    def clean(self):
        super().clean()

        errors = {}

        if self.notice_date and self.required_notice_days:
            expected_end = (
                self.notice_date +
                timedelta(days=self.required_notice_days - 1)
            )

            if self.notice_end_date != expected_end:
                errors["notice_end_date"] = (
                    "Notice end date does not match the required notice period."
                )

        if self.approved_release_date and self.notice_end_date:
            if self.approved_release_date > self.notice_end_date:
                errors["approved_release_date"] = (
                    "Approved release date cannot be after the notice end date."
                )

        if self.status == self.Status.APPROVED:
            if not self.approved_by_id or not self.approved_at:
                errors["approved_by"] = (
                    "Approval details are required for an approved notice."
                )

        if self.rent_waived:
            if not self.waived_by_id or not self.waived_at:
                errors["waived_by"] = (
                    "Authorization details are required for a rent waiver."
                )

            if not self.waiver_reason.strip():
                errors["waiver_reason"] = (
                    "A reason is required when notice-period rent is waived."
                )

            if self.waived_amount <= Decimal("0.00"):
                errors["waived_amount"] = (
                    "Waived amount must be greater than zero."
                )

        elif self.waived_amount > Decimal("0.00"):
            errors["waived_amount"] = (
                "A waived amount requires rent waiver authorization."
            )

        if errors:
            raise ValidationError(errors)

    def __str__(self):
        return (
            f"Notice - Stay {self.stay_id} - "
            f"{self.notice_date} - {self.status}"
        )

