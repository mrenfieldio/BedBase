
from decimal import Decimal
import uuid

from django.db import transaction
from django.utils import timezone

from rest_framework.exceptions import ValidationError

from properties.models import PGProperty
from residents.models import ResidentProfile

from payments.models import (
    Payment,
    PaymentAllocation,
    RentInvoice,
    FinancialAuditLog,
)

from payments.services.invoice_service import update_invoice_status


CENT = Decimal("0.01")


@transaction.atomic
def record_manual_payment(
    *,
    property_id,
    resident_id,
    received_by,
    amount,
    payment_method,
    idempotency_key,
    reference_number="",
):
    """
    Record a manually received payment and allocate it
    to the resident's oldest outstanding invoices first.

    Supported methods:
    CASH, UPI, BANK_TRANSFER
    """

    # 1. Validate amount
    try:
        amount = Decimal(str(amount))
    except Exception:
        raise ValidationError({
            "amount": "Enter a valid payment amount."
        })

    if not amount.is_finite() or amount <= Decimal("0.00"):
        raise ValidationError({
            "amount": "Payment amount must be greater than zero."
        })

    if amount != amount.quantize(CENT):
        raise ValidationError({
            "amount": "Payment amount cannot have more than two decimal places."
        })

    # 2. Validate payment method
    allowed_methods = [
        Payment.Method.CASH,
        Payment.Method.UPI,
        Payment.Method.BANK_TRANSFER,
    ]

    if payment_method not in allowed_methods:
        raise ValidationError({
            "payment_method": "Unsupported manual payment method."
        })

    # 3. Validate idempotency key
    try:
        if not isinstance(idempotency_key, uuid.UUID):
            idempotency_key = uuid.UUID(str(idempotency_key))
    except (ValueError, TypeError, AttributeError):
        raise ValidationError({
            "idempotency_key": "A valid UUID is required."
        })

    reference_number = (reference_number or "").strip()

    # 4. Check whether this request was already processed
    existing_payment = Payment.objects.filter(
        idempotency_key=idempotency_key
    ).first()

    if existing_payment:
        same_request = (
            existing_payment.property_id == property_id
            and existing_payment.resident_id == resident_id
            and existing_payment.amount == amount
            and existing_payment.payment_method == payment_method
            and existing_payment.reference_number == reference_number
            and existing_payment.received_by_id == received_by.id
        )

        if same_request:
            return existing_payment

        raise ValidationError({
            "idempotency_key": (
                "This key has already been used for a different payment."
            )
        })

    # 5. Verify property ownership
    try:
        property_obj = PGProperty.objects.get(
            pk=property_id,
            owner=received_by,
        )
    except PGProperty.DoesNotExist:
        raise ValidationError({
            "property": "Property not found or access denied."
        })

    # 6. Lock resident to prevent concurrent payment allocation
    try:
        resident = ResidentProfile.objects.select_for_update().get(
            pk=resident_id
        )
        # Recheck idempotency after acquiring the resident lock.
        existing_payment = Payment.objects.filter(
            idempotency_key=idempotency_key
        ).first()

        if existing_payment:
            same_request = (
                existing_payment.property_id == property_id
                and existing_payment.resident_id == resident_id
                and existing_payment.amount == amount
                and existing_payment.payment_method == payment_method
                and existing_payment.reference_number == reference_number
                and existing_payment.received_by_id == received_by.id
            )

            if same_request:
                return existing_payment

            raise ValidationError({
                "idempotency_key": (
                    "This key has already been used for a different payment."
                )
            })
    except ResidentProfile.DoesNotExist:
        raise ValidationError({
            "resident": "Resident not found."
        })

    # 7. Fetch and lock outstanding invoices in FIFO order
    invoices = list(
        RentInvoice.objects.select_for_update()
        .filter(
            stay__resident=resident,
            stay__property=property_obj,
            status__in=[
                RentInvoice.Status.UNPAID,
                RentInvoice.Status.PARTIALLY_PAID,
                RentInvoice.Status.OVERDUE,
            ],
        )
        .order_by(
            "billing_month",
            "due_date",
            "created_at",
            "id",
        )
    )

    outstanding_total = sum(
        (invoice.outstanding_amount for invoice in invoices),
        Decimal("0.00"),
    )

    if outstanding_total <= Decimal("0.00"):
        raise ValidationError({
            "payment": "This resident has no outstanding invoices."
        })

    # 8. Reject excess payments
    if amount > outstanding_total:
        raise ValidationError({
            "amount": (
                f"Payment cannot exceed the outstanding balance "
                f"of {outstanding_total}."
            )
        })

    # 9. Create confirmed manual payment
    payment = Payment.objects.create(
        resident=resident,
        property=property_obj,
        amount=amount,
        currency="INR",
        payment_method=payment_method,
        payment_date=timezone.now(),
        status=Payment.Status.SUCCESS,
        received_by=received_by,
        reference_number=reference_number,
        idempotency_key=idempotency_key,
    )

    FinancialAuditLog.objects.create(
        actor=received_by,
        action=FinancialAuditLog.Action.PAYMENT_CREATED,
        object_type="Payment",
        object_id=str(payment.id),
        before_data=None,
        after_data={
            "amount": str(payment.amount),
            "resident_id": resident.id,
            "property_id": property_obj.id,
            "payment_method": payment.payment_method,
            "status": payment.status,
        },
        reason="Manual payment recorded by property owner.",
    )

    # 10. Allocate payment using FIFO
    remaining_amount = amount

    for invoice in invoices:
        if remaining_amount <= Decimal("0.00"):
            break

        invoice_outstanding = invoice.outstanding_amount

        if invoice_outstanding <= Decimal("0.00"):
            continue

        allocated_amount = min(
            remaining_amount,
            invoice_outstanding,
        )

        allocation = PaymentAllocation.objects.create(
            payment=payment,
            invoice=invoice,
            amount_allocated=allocated_amount,
        )

        FinancialAuditLog.objects.create(
            actor=received_by,
            action=FinancialAuditLog.Action.PAYMENT_ALLOCATED,
            object_type="PaymentAllocation",
            object_id=str(allocation.id),
            before_data=None,
            after_data={
                "payment_id": payment.id,
                "invoice_id": invoice.id,
                "amount_allocated": str(allocated_amount),
            },
            reason="FIFO payment allocation.",
        )

        update_invoice_status(invoice=invoice)

        remaining_amount -= allocated_amount

    # 11. Ensure the entire payment was allocated
    if remaining_amount != Decimal("0.00"):
        raise ValidationError({
            "payment": "Payment allocation was incomplete."
        })

    return payment
