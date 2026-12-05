
from rest_framework import serializers
from payments.models import PaymentRefund
from decimal import Decimal
from payments.models import (Payment,PaymentAllocation,PaymentRefund,RentInvoice,InvoiceLineItem,)



class RefundAllocationInputSerializer(serializers.Serializer):
    payment_allocation_id = serializers.IntegerField(min_value=1)
    amount = serializers.DecimalField(
        max_digits=10,
        decimal_places=2,
        min_value=Decimal("0.01"),
    )


class RefundRequestCreateSerializer(serializers.Serializer):
    payment_id = serializers.IntegerField(min_value=1)
    amount = serializers.DecimalField(
        max_digits=10,
        decimal_places=2,
        min_value=Decimal("0.01"),
    )
    reason = serializers.CharField(
        required=True,
        allow_blank=False,
        trim_whitespace=True,
    )
    allocation_breakdown = RefundAllocationInputSerializer(
        many=True,
        allow_empty=False,
    )
    idempotency_key = serializers.UUIDField()


class RefundCancelSerializer(serializers.Serializer):
    cancellation_reason = serializers.CharField(
        required=True,
        allow_blank=False,
        trim_whitespace=True,
    )


class RefundAllocationDetailSerializer(serializers.Serializer):
    payment_allocation_id = serializers.IntegerField()
    amount = serializers.DecimalField(
        max_digits=10,
        decimal_places=2,
    )


class RefundDetailSerializer(serializers.ModelSerializer):
    allocations = RefundAllocationDetailSerializer(
        source="invoice_allocations",
        many=True,
        read_only=True,
    )

    class Meta:
        model = PaymentRefund
        fields = [
            "id",
            "payment",
            "amount",
            "currency",
            "status",
            "reason",
            "gateway_failure_reason",
            "cancellation_reason",
            "gateway_refund_id",
            "requested_by",
            "processed_at",
            "created_at",
            "updated_at",
            "allocations",
        ]
        read_only_fields = fields
        




class InvoiceLineItemSerializer(serializers.ModelSerializer):

    class Meta:
        model = InvoiceLineItem
        fields = [
            "id",
            "item_type",
            "description",
            "amount",
            "created_at",
        ]
        read_only_fields = fields


class OwnerInvoiceSerializer(serializers.ModelSerializer):

    paid_amount = serializers.DecimalField(
        max_digits=10,
        decimal_places=2,
        read_only=True,
    )

    outstanding_amount = serializers.DecimalField(
        max_digits=10,
        decimal_places=2,
        read_only=True,
    )

    line_items = InvoiceLineItemSerializer(
        many=True,
        read_only=True,
    )

    resident_name = serializers.CharField(
        source="stay.resident.user.full_name",
        read_only=True,
    )

    property_name = serializers.CharField(
        source="stay.property.name",
        read_only=True,
    )

    class Meta:
        model = RentInvoice
        fields = [
            "id",
            "invoice_number",
            "stay",
            "resident_name",
            "property_name",
            "billing_month",
            "rent_amount",
            "additional_charges",
            "discount",
            "total_amount",
            "paid_amount",
            "outstanding_amount",
            "currency",
            "due_date",
            "status",
            "line_items",
            "created_at",
            "updated_at",
        ]
        read_only_fields = fields


class InvoiceGenerateSerializer(serializers.Serializer):
    stay_id = serializers.IntegerField(min_value=1)

    billing_month = serializers.DateField()

    def validate_billing_month(self, value):
        if value.day != 1:
            raise serializers.ValidationError(
                "Billing month must be the first day of the month."
            )
        return value
    

class ManualPaymentCreateSerializer(serializers.Serializer):
    property_id = serializers.IntegerField(min_value=1)
    resident_id = serializers.IntegerField(min_value=1)

    amount = serializers.DecimalField(
        max_digits=10,
        decimal_places=2,
        min_value=Decimal("0.01"),
    )

    payment_method = serializers.ChoiceField(
        choices=[
            Payment.Method.CASH,
            Payment.Method.UPI,
            Payment.Method.BANK_TRANSFER,
        ]
    )

    idempotency_key = serializers.UUIDField()

    reference_number = serializers.CharField(
        required=False,
        allow_blank=True,
        max_length=255,
        trim_whitespace=True,
    )


class PaymentAllocationDetailSerializer(serializers.ModelSerializer):
    invoice_number = serializers.CharField(
        source="invoice.invoice_number",
        read_only=True,
    )

    billing_month = serializers.DateField(
        source="invoice.billing_month",
        read_only=True,
    )

    class Meta:
        model = PaymentAllocation
        fields = [
            "id",
            "invoice",
            "invoice_number",
            "billing_month",
            "amount_allocated",
        ]
        read_only_fields = fields


class OwnerPaymentSerializer(serializers.ModelSerializer):
    resident_name = serializers.CharField(
        source="resident.user.full_name",
        read_only=True,
    )

    property_name = serializers.CharField(
        source="property.name",
        read_only=True,
    )

    allocations = PaymentAllocationDetailSerializer(
        many=True,
        read_only=True,
    )

    class Meta:
        model = Payment
        fields = [
            "id",
            "resident",
            "resident_name",
            "property",
            "property_name",
            "amount",
            "currency",
            "payment_method",
            "payment_date",
            "status",
            "reference_number",
            "received_by",
            "allocations",
            "created_at",
            "updated_at",
        ]
        read_only_fields = fields
        

class MonthlyCollectionQuerySerializer(serializers.Serializer):
    property_id = serializers.IntegerField(
        required=False,
        min_value=1,
    )

    months = serializers.IntegerField(
        required=False,
        min_value=1,
        max_value=24,
        default=6,
    )


class MonthlyCollectionItemSerializer(serializers.Serializer):
    month = serializers.CharField()
    collection = serializers.DecimalField(
        max_digits=14,
        decimal_places=2,
    )
    refunds = serializers.DecimalField(
        max_digits=14,
        decimal_places=2,
    )
    net_collection = serializers.DecimalField(
        max_digits=14,
        decimal_places=2,
    )


