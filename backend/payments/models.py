
import uuid
from decimal import Decimal
from django.conf import settings
from django.db import models
from django.db.models import Q, Sum


class GatewayProvider(models.TextChoices):
    CASHFREE = "CASHFREE", "Cashfree"
    RAZORPAY = "RAZORPAY", "Razorpay"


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
        default=Decimal("0.00")
    )

    discount = models.DecimalField(
        max_digits=10,
        decimal_places=2,
        default=Decimal("0.00")
    )

    total_amount = models.DecimalField(
        max_digits=10,
        decimal_places=2
    )

    currency = models.CharField(
        max_length=3,
        default="INR"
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
        indexes = [
            models.Index(
                fields=["status", "due_date"],
                name="invoice_status_due_idx"
            ),
        ]

    @property
    def paid_amount(self):
        # Total amount allocated from successful payments
        total_paid = self.allocations.filter(
            payment__status=Payment.Status.SUCCESS
        ).aggregate(
            total=Sum("amount_allocated")
        )["total"] or Decimal("0.00")

        # Total amount refunded from successful refunds
        total_refunded = PaymentRefundAllocation.objects.filter(
            payment_allocation__invoice=self,
            payment_allocation__payment__status=Payment.Status.SUCCESS,
            refund__status=PaymentRefund.Status.SUCCESS,
        ).aggregate(
            total=Sum("amount")
        )["total"] or Decimal("0.00")

        # Net amount collected after successful refunds
        return max(
            Decimal("0.00"),
            total_paid - total_refunded
        )

    @property
    def outstanding_amount(self):
        return max(
            Decimal("0.00"),
            self.total_amount - self.paid_amount
        )

    def __str__(self):
        return f"{self.invoice_number} - {self.stay}"


class InvoiceLineItem(models.Model):

    class ItemType(models.TextChoices):
        CHARGE = "CHARGE", "Charge"
        DISCOUNT = "DISCOUNT", "Discount"

    invoice = models.ForeignKey(
        RentInvoice,
        on_delete=models.PROTECT,
        related_name="line_items"
    )

    item_type = models.CharField(
        max_length=15,
        choices=ItemType.choices
    )

    description = models.CharField(max_length=255)

    amount = models.DecimalField(
        max_digits=10,
        decimal_places=2
    )

    created_at = models.DateTimeField(auto_now_add=True)

    class Meta:
        constraints = [
            models.CheckConstraint(
                condition=Q(amount__gt=0),
                name="invoice_line_amount_positive"
            ),
        ]

    def __str__(self):
        return f"{self.invoice.invoice_number} - {self.description}"


class PaymentAttempt(models.Model):

    class PaymentMethod(models.TextChoices):
        UPI_INTENT = "UPI_INTENT", "UPI Intent"
        DYNAMIC_QR = "DYNAMIC_QR", "Dynamic QR"
        CARD = "CARD", "Card"
        NET_BANKING = "NET_BANKING", "Net Banking"

    class Status(models.TextChoices):
        CREATED = "CREATED", "Created"
        PENDING = "PENDING", "Pending"
        SUCCESS = "SUCCESS", "Successful"
        FAILED = "FAILED", "Failed"
        EXPIRED = "EXPIRED", "Expired"
        CANCELLED = "CANCELLED", "Cancelled"

    idempotency_key = models.UUIDField(
        default=uuid.uuid4,
        unique=True,
        editable=False
    )

    resident = models.ForeignKey(
        "residents.ResidentProfile",
        on_delete=models.PROTECT,
        related_name="payment_attempts"
    )

    property = models.ForeignKey(
        "properties.PGProperty",
        on_delete=models.PROTECT,
        related_name="payment_attempts"
    )

    amount = models.DecimalField(
        max_digits=10,
        decimal_places=2
    )

    currency = models.CharField(
        max_length=3,
        default="INR"
    )

    gateway_provider = models.CharField(
        max_length=20,
        choices=GatewayProvider.choices
    )

    payment_method = models.CharField(
        max_length=20,
        choices=PaymentMethod.choices
    )

    gateway_order_id = models.CharField(
        max_length=150,
        null=True,
        blank=True,
        unique=True
    )

    checkout_url = models.URLField(
        max_length=1000,
        blank=True
    )

    qr_code_data = models.TextField(
        blank=True
    )

    status = models.CharField(
        max_length=20,
        choices=Status.choices,
        default=Status.CREATED
    )

    expires_at = models.DateTimeField(
        null=True,
        blank=True
    )

    completed_at = models.DateTimeField(
        null=True,
        blank=True
    )

    failure_code = models.CharField(
        max_length=100,
        blank=True
    )

    failure_message = models.TextField(
        blank=True
    )

    metadata = models.JSONField(default=dict, blank=True)

    created_at = models.DateTimeField(auto_now_add=True)
    updated_at = models.DateTimeField(auto_now=True)

    class Meta:
        constraints = [
            models.CheckConstraint(
                condition=Q(amount__gt=0),
                name="attempt_amount_positive"
            ),
        ]
        indexes = [
            models.Index(
                fields=["resident", "status"],
                name="attempt_res_status_idx"
            ),
            models.Index(
                fields=["property", "created_at"],
                name="attempt_prop_date_idx"
            ),
        ]

    def __str__(self):
        return f"Attempt {self.id} - {self.amount} - {self.status}"


class Payment(models.Model):

    class Method(models.TextChoices):
        CASH = "CASH", "Cash"
        UPI = "UPI", "UPI"
        BANK_TRANSFER = "BANK_TRANSFER", "Bank Transfer"
        PAYMENT_GATEWAY = "PAYMENT_GATEWAY", "Payment Gateway"
        CARD = "CARD", "Card"
        NET_BANKING = "NET_BANKING", "Net Banking"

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

    attempt = models.OneToOneField(
        PaymentAttempt,
        on_delete=models.PROTECT,
        null=True,
        blank=True,
        related_name="payment"
    )
    
    idempotency_key = models.UUIDField(
        unique=True,
        null=True,
        blank=True,
        editable=False,
    )

    amount = models.DecimalField(
        max_digits=10,
        decimal_places=2
    )

    currency = models.CharField(
        max_length=3,
        default="INR"
    )

    payment_method = models.CharField(
        max_length=30,
        choices=Method.choices
    )

    gateway_provider = models.CharField(
        max_length=20,
        choices=GatewayProvider.choices,
        null=True,
        blank=True
    )

    gateway_payment_id = models.CharField(
        max_length=150,
        null=True,
        blank=True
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

    payment_date = models.DateTimeField(
        null=True,
        blank=True
    )

    status = models.CharField(
        max_length=20,
        choices=Status.choices,
        default=Status.PENDING
    )

    received_by = models.ForeignKey(
        settings.AUTH_USER_MODEL,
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
            ),
            models.UniqueConstraint(
                fields=["gateway_provider", "gateway_payment_id"],
                name="unique_gateway_payment"
            ),
        ]
        indexes = [
            models.Index(
                fields=["resident", "status"],
                name="payment_res_status_idx"
            ),
            models.Index(
                fields=["property", "payment_date"],
                name="payment_prop_date_idx"
            ),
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
            ),
        ]

    def __str__(self):
        return (
            f"Payment {self.payment_id} - "
            f"Invoice {self.invoice_id} - "
            f"{self.amount_allocated}"
        )


class PaymentWebhookEvent(models.Model):

    class ProcessingStatus(models.TextChoices):
        RECEIVED = "RECEIVED", "Received"
        PROCESSING = "PROCESSING", "Processing"
        PROCESSED = "PROCESSED", "Processed"
        FAILED = "FAILED", "Failed"
        IGNORED = "IGNORED", "Ignored"

    gateway_provider = models.CharField(
        max_length=20,
        choices=GatewayProvider.choices
    )

    event_id = models.CharField(max_length=200)

    event_type = models.CharField(max_length=150)

    payload_hash = models.CharField(max_length=64)

    # Store only sanitized webhook data, never secrets or signatures.
    payload = models.JSONField(default=dict, blank=True)

    signature_verified = models.BooleanField(default=False)

    processing_status = models.CharField(
        max_length=20,
        choices=ProcessingStatus.choices,
        default=ProcessingStatus.RECEIVED
    )

    error_message = models.TextField(blank=True)

    received_at = models.DateTimeField(auto_now_add=True)

    processed_at = models.DateTimeField(
        null=True,
        blank=True
    )

    class Meta:
        constraints = [
            models.UniqueConstraint(
                fields=["gateway_provider", "event_id"],
                name="unique_gateway_webhook_event"
            ),
        ]
        indexes = [
            models.Index(
                fields=["processing_status", "received_at"],
                name="webhook_status_date_idx"
            ),
        ]

    def __str__(self):
        return f"{self.gateway_provider} - {self.event_id}"
    

class PaymentAttemptInvoice(models.Model):
    attempt = models.ForeignKey(
        PaymentAttempt,
        on_delete=models.PROTECT,
        related_name="invoice_allocations"
    )

    invoice = models.ForeignKey(
        RentInvoice,
        on_delete=models.PROTECT,
        related_name="payment_attempt_allocations"
    )

    intended_amount = models.DecimalField(
        max_digits=10,
        decimal_places=2
    )

    created_at = models.DateTimeField(auto_now_add=True)

    class Meta:
        constraints = [
            models.UniqueConstraint(
                fields=["attempt", "invoice"],
                name="unique_attempt_invoice"
            ),
            models.CheckConstraint(
                condition=Q(intended_amount__gt=0),
                name="attempt_invoice_amount_positive"
            ),
        ]

    def __str__(self):
        return (
            f"Attempt {self.attempt_id} - "
            f"Invoice {self.invoice_id} - "
            f"{self.intended_amount}"
        )


class PaymentRefund(models.Model):

    class Status(models.TextChoices):
        REQUESTED = "REQUESTED", "Requested"
        PROCESSING = "PROCESSING", "Processing"
        SUCCESS = "SUCCESS", "Successful"
        FAILED = "FAILED", "Failed"
        CANCELLED = "CANCELLED", "Cancelled"

    idempotency_key = models.UUIDField(
        default=uuid.uuid4,
        unique=True,
        editable=False
    )

    payment = models.ForeignKey(
        Payment,
        on_delete=models.PROTECT,
        related_name="refunds"
    )

    amount = models.DecimalField(
        max_digits=10,
        decimal_places=2
    )

    currency = models.CharField(
        max_length=3,
        default="INR"
    )

    gateway_refund_id = models.CharField(
        max_length=150,
        null=True,
        blank=True,
        unique=True
    )

    status = models.CharField(
        max_length=20,
        choices=Status.choices,
        default=Status.REQUESTED
    )
    gateway_failure_reason = models.TextField(
        blank=True,
        default="",
    )
    
    cancellation_reason = models.TextField(
        blank=True,
        default="",
    )

    reason = models.TextField()

    requested_by = models.ForeignKey(
        settings.AUTH_USER_MODEL,
        on_delete=models.PROTECT,
        related_name="requested_payment_refunds"
    )

    processed_at = models.DateTimeField(
        null=True,
        blank=True
    )

    created_at = models.DateTimeField(auto_now_add=True)
    updated_at = models.DateTimeField(auto_now=True)

    class Meta:
        constraints = [
            models.CheckConstraint(
                condition=Q(amount__gt=0),
                name="refund_amount_positive"
            ),
        ]
        indexes = [
            models.Index(
                fields=["payment", "status"],
                name="refund_payment_status_idx"
            ),
        ]

    def __str__(self):
        return f"Refund {self.id} - {self.amount} - {self.status}"
    

class PaymentRefundAllocation(models.Model):
    """
    Connects a successful refund to the original invoice allocation.
    """

    refund = models.ForeignKey(
        PaymentRefund,
        on_delete=models.PROTECT,
        related_name="invoice_allocations"
    )

    payment_allocation = models.ForeignKey(
        PaymentAllocation,
        on_delete=models.PROTECT,
        related_name="refund_allocations"
    )

    amount = models.DecimalField(
        max_digits=10,
        decimal_places=2
    )

    created_at = models.DateTimeField(auto_now_add=True)

    class Meta:
        constraints = [
            models.UniqueConstraint(
                fields=["refund", "payment_allocation"],
                name="unique_refund_payment_allocation"
            ),
            models.CheckConstraint(
                condition=Q(amount__gt=0),
                name="refund_allocation_amount_positive"
            ),
        ]

    def __str__(self):
        return (
            f"Refund {self.refund_id} - "
            f"Allocation {self.payment_allocation_id} - "
            f"{self.amount}"
        )


class FinancialAuditLog(models.Model):

    class Action(models.TextChoices):
        INVOICE_CREATED = "INVOICE_CREATED", "Invoice Created"
        INVOICE_ADJUSTED = "INVOICE_ADJUSTED", "Invoice Adjusted"
        PAYMENT_CREATED = "PAYMENT_CREATED", "Payment Created"
        PAYMENT_CONFIRMED = "PAYMENT_CONFIRMED", "Payment Confirmed"
        PAYMENT_FAILED = "PAYMENT_FAILED", "Payment Failed"
        PAYMENT_ALLOCATED = "PAYMENT_ALLOCATED", "Payment Allocated"
        REFUND_REQUESTED = "REFUND_REQUESTED", "Refund Requested"
        REFUND_FAILED = "REFUND_FAILED", "Refund Failed"
        REFUND_CANCELLED = "REFUND_CANCELLED", "Refund Cancelled"
        REFUND_COMPLETED = "REFUND_COMPLETED", "Refund Completed"
        DEPOSIT_ADJUSTED = "DEPOSIT_ADJUSTED", "Deposit Adjusted"
        RECONCILIATION = "RECONCILIATION", "Reconciliation"
        STAY_NOTICE_SUBMITTED = ("STAY_NOTICE_SUBMITTED","Stay Notice Submitted")
        STAY_NOTICE_APPROVED = ( "STAY_NOTICE_APPROVED","Stay Notice Approved")
        STAY_NOTICE_REJECTED = ("STAY_NOTICE_REJECTED","Stay Notice Rejected")
        EARLY_RELEASE_APPROVED = ("EARLY_RELEASE_APPROVED","Early Release Approved")
        NOTICE_RENT_WAIVED = ( "NOTICE_RENT_WAIVED", "Notice Rent Waived")

    actor = models.ForeignKey(
        settings.AUTH_USER_MODEL,
        on_delete=models.SET_NULL,
        null=True,
        blank=True,
        related_name="financial_audit_logs"
    )

    action = models.CharField(
        max_length=30,
        choices=Action.choices
    )

    object_type = models.CharField(max_length=50)

    object_id = models.CharField(max_length=100)

    before_data = models.JSONField(
        null=True,
        blank=True
    )

    after_data = models.JSONField(
        null=True,
        blank=True
    )

    reason = models.TextField(blank=True)

    correlation_id = models.UUIDField(
        null=True,
        blank=True,
        db_index=True
    )

    created_at = models.DateTimeField(auto_now_add=True)

    class Meta:
        indexes = [
            models.Index(
                fields=["object_type", "object_id"],
                name="audit_object_idx"
            ),
            models.Index(
                fields=["action", "created_at"],
                name="audit_action_date_idx"
            ),
        ]
        ordering = ["-created_at"]

    def __str__(self):
        return f"{self.action} - {self.object_type} {self.object_id}"


class GatewaySettlement(models.Model):

    class Status(models.TextChoices):
        RECEIVED = "RECEIVED", "Received"
        RECONCILED = "RECONCILED", "Reconciled"
        DISCREPANCY = "DISCREPANCY", "Discrepancy"

    gateway_provider = models.CharField(
        max_length=20,
        choices=GatewayProvider.choices
    )

    settlement_id = models.CharField(max_length=150)

    currency = models.CharField(
        max_length=3,
        default="INR"
    )

    gross_amount = models.DecimalField(
        max_digits=14,
        decimal_places=2
    )

    fees = models.DecimalField(
        max_digits=14,
        decimal_places=2,
        default=Decimal("0.00")
    )

    tax = models.DecimalField(
        max_digits=14,
        decimal_places=2,
        default=Decimal("0.00")
    )

    net_amount = models.DecimalField(
        max_digits=14,
        decimal_places=2
    )

    settlement_date = models.DateField()

    status = models.CharField(
        max_length=20,
        choices=Status.choices,
        default=Status.RECEIVED
    )

    reconciled_at = models.DateTimeField(
        null=True,
        blank=True
    )

    created_at = models.DateTimeField(auto_now_add=True)

    class Meta:
        constraints = [
            models.UniqueConstraint(
                fields=["gateway_provider", "settlement_id"],
                name="unique_gateway_settlement"
            ),
            models.CheckConstraint(
                condition=Q(gross_amount__gte=0),
                name="settlement_gross_nonnegative"
            ),
            models.CheckConstraint(
                condition=Q(fees__gte=0),
                name="settlement_fees_nonnegative"
            ),
            models.CheckConstraint(
                condition=Q(tax__gte=0),
                name="settlement_tax_nonnegative"
            ),
            models.CheckConstraint(
                condition=Q(net_amount__gte=0),
                name="settlement_net_nonnegative"
            ),
        ]
        indexes = [
            models.Index(
                fields=["status", "settlement_date"],
                name="settlement_status_date_idx"
            ),
        ]

    def __str__(self):
        return f"{self.gateway_provider} - {self.settlement_id}"


class GatewaySettlementItem(models.Model):

    class MatchStatus(models.TextChoices):
        UNMATCHED = "UNMATCHED", "Unmatched"
        MATCHED = "MATCHED", "Matched"
        MISMATCH = "MISMATCH", "Mismatch"

    settlement = models.ForeignKey(
        GatewaySettlement,
        on_delete=models.PROTECT,
        related_name="items"
    )

    payment = models.ForeignKey(
        Payment,
        on_delete=models.PROTECT,
        null=True,
        blank=True,
        related_name="settlement_items"
    )

    gateway_transaction_id = models.CharField(max_length=150)

    gross_amount = models.DecimalField(
        max_digits=14,
        decimal_places=2
    )

    fees = models.DecimalField(
        max_digits=14,
        decimal_places=2,
        default=Decimal("0.00")
    )

    tax = models.DecimalField(
        max_digits=14,
        decimal_places=2,
        default=Decimal("0.00")
    )

    net_amount = models.DecimalField(
        max_digits=14,
        decimal_places=2
    )

    match_status = models.CharField(
        max_length=20,
        choices=MatchStatus.choices,
        default=MatchStatus.UNMATCHED
    )

    created_at = models.DateTimeField(auto_now_add=True)

    class Meta:
        constraints = [
            models.UniqueConstraint(
                fields=["settlement", "gateway_transaction_id"],
                name="unique_settlement_transaction"
            ),
            models.CheckConstraint(
                condition=Q(gross_amount__gte=0),
                name="settlement_item_gross_nonnegative"
            ),
            models.CheckConstraint(
                condition=Q(fees__gte=0),
                name="settlement_item_fees_nonnegative"
            ),
            models.CheckConstraint(
                condition=Q(tax__gte=0),
                name="settlement_item_tax_nonnegative"
            ),
            models.CheckConstraint(
                condition=Q(net_amount__gte=0),
                name="settlement_item_net_nonnegative"
            ),
        ]

    def __str__(self):
        return (
            f"{self.settlement.settlement_id} - "
            f"{self.gateway_transaction_id}"
        )

