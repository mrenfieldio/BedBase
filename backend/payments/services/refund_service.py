from decimal import Decimal
import uuid
from django.db import transaction
from django.db.models import Sum
# from django.utils import timezone
from rest_framework.exceptions import ValidationError
from django.utils import timezone
from payments.services.invoice_service import update_invoice_status
from payments.models import (
    Payment,
    PaymentAllocation,
    PaymentRefund,
    PaymentRefundAllocation,
    RentInvoice,
    FinancialAuditLog,
)

@transaction.atomic
def create_refund_request(
    *,
    payment_id,
    requested_by,
    amount,
    reason,
    allocation_breakdown,
    idempotency_key,
):
    """
    Create a refund request against a successful payment.

    Pending refunds reserve refundable balance but do not
    change invoice balances.
    """

    try:
        amount = Decimal(str(amount))
    except Exception:
        raise ValidationError({
            "amount": "Enter a valid refund amount."
        })

    if not amount.is_finite() or amount <= Decimal("0.00"):
        raise ValidationError({
            "amount": "Refund amount must be greater than zero."
        })

    if amount != amount.quantize(Decimal("0.01")):
        raise ValidationError({
            "amount": "Refund amount cannot have more than 2 decimal places."
        })
    
    try:
        idempotency_key = uuid.UUID(str(idempotency_key))
    except (ValueError, TypeError, AttributeError):
        raise ValidationError({
            "idempotency_key": "A valid UUID idempotency key is required."
        })

    if not reason or not reason.strip():
        raise ValidationError({
            "reason": "A refund reason is required."
        })

    try:
        payment = Payment.objects.select_for_update().get(
            pk=payment_id
        )
    except Payment.DoesNotExist:
        raise ValidationError({
            "payment": "Payment not found."
        })
    if payment.property.owner_id != requested_by.id:
        raise ValidationError({
            "payment": "You are not authorized to refund this payment."
        })

    if payment.status != Payment.Status.SUCCESS:
        raise ValidationError({
            "payment": "Only successful payments can be refunded."
        })
        
    # Check whether this idempotency key was already used.
    existing_refund = PaymentRefund.objects.filter(
        idempotency_key=idempotency_key
    ).first()

    if existing_refund:
        if (
            existing_refund.payment_id != payment.id
            or existing_refund.requested_by_id != requested_by.id
            or existing_refund.amount != amount
            or existing_refund.reason != reason.strip()
        ):
            raise ValidationError({
                "idempotency_key": (
                    "This idempotency key has already been used for a different refund request."
                )
            })

        existing_allocations = {
            item.payment_allocation_id: item.amount
            for item in existing_refund.invoice_allocations.all()
        }

        requested_allocations = {}

        if not isinstance(allocation_breakdown, (list, tuple)):
            raise ValidationError({
                "allocation_breakdown": "Expected a list of allocations."
            })

        for item in allocation_breakdown:
            if not isinstance(item, dict):
                raise ValidationError({
                    "allocation_breakdown": "Each allocation must be an object."
                })

            allocation_id = item.get("payment_allocation_id")

            if (
                not isinstance(allocation_id, int)
                or isinstance(allocation_id, bool)
                or allocation_id <= 0
            ):
                raise ValidationError({
                    "allocation_breakdown": "Invalid payment allocation ID."
                })

            try:
                allocation_amount = Decimal(str(item.get("amount")))
            except Exception:
                raise ValidationError({
                    "allocation_breakdown": "Invalid allocation amount."
                })

            if (
                not allocation_amount.is_finite()
                or allocation_amount <= Decimal("0.00")
                or allocation_amount != allocation_amount.quantize(Decimal("0.01"))
            ):
                raise ValidationError({
                    "allocation_breakdown": "Invalid allocation amount."
                })

            if allocation_id in requested_allocations:
                raise ValidationError({
                    "allocation_breakdown": "Duplicate allocation IDs are not allowed."
                })

            requested_allocations[allocation_id] = allocation_amount

        if existing_allocations != requested_allocations:
            raise ValidationError({
                "idempotency_key": (
                    "This idempotency key has already been used for a different allocation breakdown."
                )
            })

        # Return the original refund instead of creating another one.
        return existing_refund
        

    # Lock existing refund records to serialize refund requests.
    existing_refunds = list(
        PaymentRefund.objects.select_for_update().filter(
            payment=payment
        ).order_by("id")
    )

    reserved_refunds = sum(
        (
            refund.amount
            for refund in existing_refunds
            if refund.status in [
                PaymentRefund.Status.REQUESTED,
                PaymentRefund.Status.PROCESSING,
                PaymentRefund.Status.SUCCESS,
            ]
        ),
        Decimal("0.00")
    )

    available_amount = payment.amount - reserved_refunds

    if amount > available_amount:
        raise ValidationError({
            "amount": (
                f"Refund exceeds the available refundable amount "
                f"of {available_amount}."
            )
        })
        
    
    if not allocation_breakdown:
        raise ValidationError({
            "allocation_breakdown": "At least one invoice allocation is required."
        })

    payment_allocations = PaymentAllocation.objects.select_for_update().filter(
        payment=payment
    ).order_by("id")

    allocations_by_id = {
        allocation.id: allocation
        for allocation in payment_allocations
    }

    normalized_allocations = []
    allocated_total = Decimal("0.00")
    seen_allocation_ids = set()
    
    if not isinstance(allocation_breakdown, (list, tuple)):
        raise ValidationError({
            "allocation_breakdown": "Expected a list of allocations."
        })

    for item in allocation_breakdown:
        # Validate the allocation item structure
        if not isinstance(item, dict):
            raise ValidationError({
                "allocation_breakdown": "Each allocation must be an object."
            })

        allocation_id = item.get("payment_allocation_id")

        # Validate allocation ID (bool is excluded because bool is a subclass of int)
        if (
            not isinstance(allocation_id, int)
            or isinstance(allocation_id, bool)
            or allocation_id <= 0
        ):
            raise ValidationError({
                "allocation_breakdown": "Each allocation must have a valid payment_allocation_id."
            })

        # Validate allocation amount
        try:
            allocation_amount = Decimal(str(item.get("amount")))
        except Exception:
            raise ValidationError({
                "allocation_breakdown": "Invalid allocation amount."
            })

        if (
            not allocation_amount.is_finite()
            or allocation_amount <= Decimal("0.00")
            or allocation_amount != allocation_amount.quantize(Decimal("0.01"))
        ):
            raise ValidationError({
                "allocation_breakdown": (
                    "Allocation amounts must be positive and have at most two decimal places."
                )
            })

        # Prevent duplicate allocation IDs
        if allocation_id in seen_allocation_ids:
            raise ValidationError({
                "allocation_breakdown": "Duplicate payment allocation IDs are not allowed."
            })

        seen_allocation_ids.add(allocation_id)

        # Verify that this allocation belongs to the selected payment
        allocation = allocations_by_id.get(allocation_id)

        if allocation is None:
            raise ValidationError({
                "allocation_breakdown": (
                    f"Payment allocation {allocation_id} does not belong to this payment."
                )
            })

        # Calculate the amount already reserved by other refund requests
        already_reserved = PaymentRefundAllocation.objects.filter(
            payment_allocation=allocation,
            refund__status__in=[
                PaymentRefund.Status.REQUESTED,
                PaymentRefund.Status.PROCESSING,
                PaymentRefund.Status.SUCCESS,
            ],
        ).aggregate(
            total=Sum("amount")
        )["total"] or Decimal("0.00")

        available = allocation.amount_allocated - already_reserved

        if allocation_amount > available:
            raise ValidationError({
                "allocation_breakdown": (
                    f"Refund exceeds the refundable amount for allocation {allocation_id}."
                )
            })

        normalized_allocations.append(
            (allocation, allocation_amount)
        )

        allocated_total += allocation_amount

    if allocated_total != amount:
        raise ValidationError({
            "allocation_breakdown": (
                "The allocation amounts must equal the requested refund amount."
            )
        })
    

    refund = PaymentRefund.objects.create(
        payment=payment,
        amount=amount,
        currency=payment.currency,
        status=PaymentRefund.Status.REQUESTED,
        reason=reason.strip(),
        requested_by=requested_by,
        idempotency_key=idempotency_key,
    )
    
    for allocation, allocation_amount in normalized_allocations:
        PaymentRefundAllocation.objects.create(
            refund=refund,
            payment_allocation=allocation,
            amount=allocation_amount,
        )

    FinancialAuditLog.objects.create(
        actor=requested_by,
        action=FinancialAuditLog.Action.REFUND_REQUESTED,
        object_type="PaymentRefund",
        object_id=str(refund.id),
        before_data=None,
        after_data={
            "payment_id": payment.id,
            "refund_id": refund.id,
            "amount": str(amount),
            "currency": refund.currency,
            "status": refund.status,
            "reason": refund.reason,
        },
    )

    return refund

@transaction.atomic
def confirm_refund_success(
    *,
    refund_id,
    gateway_refund_id,
):
    """
    Confirm a refund after trusted payment gateway verification.

    Updates the refund status and recalculates affected invoices.
    """

    if not isinstance(gateway_refund_id, str) or not gateway_refund_id.strip():
        raise ValidationError({
            "gateway_refund_id": "A valid gateway refund ID is required."
        })

    gateway_refund_id = gateway_refund_id.strip()

    # First retrieve the payment ID so we can follow the
    # consistent locking order: Payment -> PaymentRefund.
    try:
        initial_refund = PaymentRefund.objects.only(
            "id",
            "payment_id",
        ).get(pk=refund_id)
    except PaymentRefund.DoesNotExist:
        raise ValidationError({
            "refund": "Refund not found."
        })

    # Lock the parent payment first.
    try:
        payment = Payment.objects.select_for_update().get(
            pk=initial_refund.payment_id
        )
    except Payment.DoesNotExist:
        raise ValidationError({
            "payment": "Related payment not found."
        })

    # Then lock the refund.
    try:
        refund = PaymentRefund.objects.select_for_update().get(
            pk=refund_id,
            payment=payment,
        )
    except PaymentRefund.DoesNotExist:
        raise ValidationError({
            "refund": "Refund not found."
        })

    # Prevent duplicate confirmation.
    if refund.status == PaymentRefund.Status.SUCCESS:
        if refund.gateway_refund_id == gateway_refund_id:
            return refund

        raise ValidationError({
            "gateway_refund_id": (
                "This refund has already been confirmed with a different gateway refund ID."
            )
        })

    if refund.status not in [
        PaymentRefund.Status.REQUESTED,
        PaymentRefund.Status.PROCESSING,
    ]:
        raise ValidationError({
            "refund": "This refund cannot be confirmed in its current status."
        })

    if payment.status != Payment.Status.SUCCESS:
        raise ValidationError({
            "payment": "The original payment is not successful."
        })

    # Prevent reuse of a gateway refund ID.
    duplicate_gateway_refund = PaymentRefund.objects.filter(
        gateway_refund_id=gateway_refund_id
    ).exclude(pk=refund.pk).exists()

    if duplicate_gateway_refund:
        raise ValidationError({
            "gateway_refund_id": "This gateway refund ID is already associated with another refund."
        })

    # Get all affected invoices.
    invoice_ids = list(
        refund.invoice_allocations.order_by(
            "payment_allocation__invoice_id"
        ).values_list(
            "payment_allocation__invoice_id",
            flat=True,
        ).distinct()
    )

    # Lock affected invoices in a consistent order.
    invoices = list(
        RentInvoice.objects.select_for_update().filter(
            id__in=invoice_ids
        ).order_by("id")
    )

    if len(invoices) != len(invoice_ids):
        raise ValidationError({
            "refund": "One or more affected invoices could not be found."
        })

    previous_status = refund.status

    refund.status = PaymentRefund.Status.SUCCESS
    refund.gateway_refund_id = gateway_refund_id
    refund.processed_at = timezone.now()

    refund.full_clean()
    refund.save(
        update_fields=[
            "status",
            "gateway_refund_id",
            "processed_at",
            "updated_at",
        ]
    )

    # Recalculate affected invoice statuses.
    for invoice in invoices:
        update_invoice_status(invoice=invoice)

    # Record financial audit.
    FinancialAuditLog.objects.create(
        actor=None,
        action=FinancialAuditLog.Action.REFUND_COMPLETED,
        object_type="PaymentRefund",
        object_id=str(refund.id),
        before_data={
           "status": previous_status,
        },
        after_data={
            "status": refund.status,
            "payment_id": payment.id,
            "gateway_refund_id": gateway_refund_id,
            "amount": str(refund.amount),
            "currency": refund.currency,
            "affected_invoice_ids": invoice_ids,
        },
        reason=refund.reason,
    )

    return refund


@transaction.atomic
def mark_refund_failed(
    *,
    refund_id,
    failure_reason,
):
    """
    Mark a refund as failed after trusted gateway verification.
    Failed refunds release their reserved refundable balance.
    """

    if not isinstance(failure_reason, str) or not failure_reason.strip():
        raise ValidationError({
            "failure_reason": "A failure reason is required."
        })

    # Retrieve payment ID to maintain consistent locking order.
    try:
        initial_refund = PaymentRefund.objects.only(
            "id",
            "payment_id",
        ).get(pk=refund_id)
    except PaymentRefund.DoesNotExist:
        raise ValidationError({
            "refund": "Refund not found."
        })

    # Lock payment first.
    try:
        payment = Payment.objects.select_for_update().get(
            pk=initial_refund.payment_id
        )
    except Payment.DoesNotExist:
        raise ValidationError({
            "payment": "Related payment not found."
        })

    # Lock refund second.
    try:
        refund = PaymentRefund.objects.select_for_update().get(
            pk=refund_id,
            payment=payment,
        )
    except PaymentRefund.DoesNotExist:
        raise ValidationError({
            "refund": "Refund not found."
        })

    # Idempotent retry for an identical failure result.
    if refund.status == PaymentRefund.Status.FAILED:
        if refund.gateway_failure_reason == failure_reason.strip():
            return refund

        raise ValidationError({
            "refund": "This refund has already been marked as failed."
        })

    if refund.status not in [
        PaymentRefund.Status.REQUESTED,
        PaymentRefund.Status.PROCESSING,
    ]:
        raise ValidationError({
            "refund": "This refund cannot be marked as failed in its current status."
        })

    previous_status = refund.status

    refund.status = PaymentRefund.Status.FAILED
    refund.gateway_failure_reason = failure_reason.strip()

    refund.full_clean()
    refund.save(
        update_fields=[
            "status",
            "gateway_failure_reason",
            "updated_at",
        ]
    )

    FinancialAuditLog.objects.create(
        actor=None,
        action=FinancialAuditLog.Action.REFUND_FAILED,
        object_type="PaymentRefund",
        object_id=str(refund.id),
        before_data={
            "status": previous_status,
        },
        after_data={
            "status": refund.status,
            "payment_id": payment.id,
            "amount": str(refund.amount),
            "failure_reason": refund.gateway_failure_reason,
        },
        reason=refund.gateway_failure_reason,
    )

    return refund


@transaction.atomic
def cancel_refund_request(*, refund_id, cancelled_by, cancellation_reason):
    if not isinstance(cancellation_reason, str) or not cancellation_reason.strip():
        raise ValidationError({
            "cancellation_reason": "A cancellation reason is required."
        })

    # Find the refund and its payment
    try:
        payment_id = PaymentRefund.objects.values_list(
            "payment_id", flat=True
        ).get(pk=refund_id)
    except PaymentRefund.DoesNotExist:
        raise ValidationError({"refund": "Refund request not found."})

    # Lock payment first to maintain consistent lock ordering
    payment = Payment.objects.select_for_update().get(pk=payment_id)

    if payment.property.owner_id != cancelled_by.id:
        raise ValidationError({
            "detail": "You are not authorized to cancel this refund."
        })

    refund = PaymentRefund.objects.select_for_update().get(
        pk=refund_id,
        payment=payment,
    )

    # Idempotent retry
    if refund.status == PaymentRefund.Status.CANCELLED:
        if refund.cancellation_reason == cancellation_reason.strip():
            return refund

        raise ValidationError({
            "detail": "This refund has already been cancelled with a different reason."
        })

    # Only REQUESTED refunds can be cancelled directly
    if refund.status != PaymentRefund.Status.REQUESTED:
        raise ValidationError({
            "detail": "Only requested refunds can be cancelled. "
                      "Refunds already processing cannot be cancelled directly."
        })

    previous_status = refund.status

    refund.status = PaymentRefund.Status.CANCELLED
    refund.cancellation_reason = cancellation_reason.strip()

    refund.full_clean()
    refund.save(update_fields=[
        "status",
        "cancellation_reason",
        "updated_at",
    ])

    FinancialAuditLog.objects.create(
        actor=cancelled_by,
        action=FinancialAuditLog.Action.REFUND_CANCELLED,
        object_type="PaymentRefund",
        object_id=str(refund.id),
        before_data={
            "status": previous_status,
        },
        after_data={
            "status": refund.status,
            "cancellation_reason": refund.cancellation_reason,
        },
        reason=refund.cancellation_reason,
    )

    return refund


