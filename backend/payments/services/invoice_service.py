from datetime import date
from decimal import Decimal
from django.db import transaction
from django.core.exceptions import ValidationError as DjangoValidationError
from rest_framework.exceptions import ValidationError
from stays.models import Stay, StayNotice
from stays.services import calculate_stay_chargeable_through_date
from .billing import (get_month_dates, calculate_prorated_rent,calculate_invoice_due_date,)
from payments.models import (RentInvoice,InvoiceLineItem,FinancialAuditLog,)
# from django.db import IntegrityError
from django.utils import timezone


def validate_billing_month(billing_month):
    if not isinstance(billing_month, date):
        raise ValidationError({
            "billing_month": "A valid billing date is required."
        })

    if billing_month.day != 1:
        raise ValidationError({
            "billing_month": (
                "Billing month must be the first day of the month."
            )
        })
        

@transaction.atomic
def create_invoice_for_stay_month(
    *,
    stay_id,
    billing_month,
    actor=None
):
    """
    Create one rent invoice for a stay and calendar month.

    Existing invoices are returned unchanged.
    """

    validate_billing_month(billing_month)

    try:
        stay = Stay.objects.select_for_update().select_related(
            "property",
            "resident",
        ).get(pk=stay_id)

    except Stay.DoesNotExist:
        raise ValidationError({
            "stay": "Stay not found."
        })

    # Only active, notice-period and completed stays are billable.
    eligible_statuses = [
        Stay.Status.ACTIVE,
        Stay.Status.NOTICE_PERIOD,
        Stay.Status.COMPLETED,
    ]

    if stay.status not in eligible_statuses:
        raise ValidationError({
            "stay": "This stay is not eligible for rent invoicing."
        })

    property_obj = stay.property

    if property_obj.rent_due_day is None:
        raise ValidationError({
            "rent_due_day": (
                "Configure the property's rent due day before invoicing."
            )
        })

    # Never overwrite an existing invoice.
    existing_invoice = RentInvoice.objects.filter(
        stay=stay,
        billing_month=billing_month,
    ).first()

    if existing_invoice:
        return existing_invoice

    month_start, month_end = get_month_dates(billing_month)

    charge_from = max(
        stay.move_in_date,
        month_start,
    )

    # Determine the final chargeable date.
    charge_through = month_end

    if stay.actual_move_out_date:
        charge_through = calculate_stay_chargeable_through_date(
            stay=stay,
            checkout_date=stay.actual_move_out_date,
        )

    elif stay.status == Stay.Status.NOTICE_PERIOD:
        notice = StayNotice.objects.filter(
            stay=stay,
            status__in=[
                StayNotice.Status.SUBMITTED,
                StayNotice.Status.APPROVED,
            ],
        ).order_by("-created_at").first()

        if notice:
            charge_through = (
                notice.approved_release_date
                or notice.notice_end_date
            )

    charge_through = min(charge_through, month_end)

    # Calculate the rent for this billing month.
    rent_amount = calculate_prorated_rent(
        monthly_rent=stay.monthly_rent,
        billing_month=billing_month,
        charge_from=charge_from,
        charge_through=charge_through,
    )

    if rent_amount <= Decimal("0.00"):
        raise ValidationError({
            "billing_month": (
                "No chargeable rent exists for this billing month."
            )
        })

    due_date = calculate_invoice_due_date(
        billing_month=billing_month,
        rent_due_day=property_obj.rent_due_day,
    )

    invoice_number = (
        f"BB-{property_obj.id}-"
        f"{billing_month:%Y%m}-{stay.id}"
    )

    total_amount = rent_amount

    invoice = RentInvoice.objects.create(
    stay=stay,
    invoice_number=invoice_number,
    billing_month=billing_month,
    rent_amount=rent_amount,
    additional_charges=Decimal("0.00"),
    discount=Decimal("0.00"),
    total_amount=total_amount,
    currency="INR",
    due_date=due_date,
    status=RentInvoice.Status.UNPAID,
    )
    
    InvoiceLineItem.objects.create(
        invoice=invoice,
        item_type=InvoiceLineItem.ItemType.CHARGE,
        description=f"Monthly rent - {billing_month:%B %Y}",
        amount=rent_amount,
    )

    FinancialAuditLog.objects.create(
        actor=actor,
        action=FinancialAuditLog.Action.INVOICE_CREATED,
        object_type="RentInvoice",
        object_id=str(invoice.id),
        before_data=None,
        after_data={
            "invoice_number": invoice.invoice_number,
            "stay_id": stay.id,
            "property_id": property_obj.id,
            "billing_month": billing_month.isoformat(),
            "rent_amount": str(rent_amount),
            "total_amount": str(total_amount),
            "due_date": due_date.isoformat(),
        },
    )

    return invoice


def update_invoice_status(*, invoice, as_of_date=None):
    """
    Recalculate invoice status based on payment and due date.
    """

    if as_of_date is None:
        as_of_date = timezone.localdate()

    if invoice.status == RentInvoice.Status.CANCELLED:
        return invoice

    paid_amount = invoice.paid_amount
    outstanding_amount = invoice.outstanding_amount

    if outstanding_amount <= Decimal("0.00"):
        new_status = RentInvoice.Status.PAID

    elif invoice.due_date < as_of_date:
        new_status = RentInvoice.Status.OVERDUE

    elif paid_amount > Decimal("0.00"):
        new_status = RentInvoice.Status.PARTIALLY_PAID

    else:
        new_status = RentInvoice.Status.UNPAID

    if invoice.status != new_status:
        invoice.status = new_status
        invoice.save(update_fields=["status", "updated_at"])

    return invoice