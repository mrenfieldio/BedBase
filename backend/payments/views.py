
from django.shortcuts import get_object_or_404
from rest_framework import generics, status
from rest_framework.permissions import IsAuthenticated
from rest_framework.response import Response
from rest_framework.views import APIView
from accounts.permissions import IsPGOwner
from payments.models import PaymentRefund
from payments.serializers import (RefundRequestCreateSerializer,RefundCancelSerializer,RefundDetailSerializer,)
from payments.services.refund_service import (create_refund_request,cancel_refund_request,)
from rest_framework.exceptions import ValidationError
from payments.models import RentInvoice
from payments.serializers import (OwnerInvoiceSerializer,InvoiceGenerateSerializer,)
from payments.services.invoice_service import (create_invoice_for_stay_month,update_invoice_status,)
from stays.models import Stay
from payments.models import Payment
from payments.serializers import ( ManualPaymentCreateSerializer,OwnerPaymentSerializer,)
from payments.services.payment_service import record_manual_payment
from payments.serializers import (MonthlyCollectionQuerySerializer, MonthlyCollectionItemSerializer,)
from payments.services.analytics_service import (get_monthly_collection_summary,)

class OwnerRefundQuerysetMixin:
    """
    Restricts refund records to payments received by
    properties owned by the authenticated owner.
    """

    def get_queryset(self):
        return (
            PaymentRefund.objects
            .filter(payment__property__owner=self.request.user)
            .select_related(
                "payment",
                "payment__property",
                "payment__resident",
                "requested_by",
            )
            .prefetch_related("invoice_allocations")
            .order_by("-created_at")
        )


class OwnerRefundListView(
    OwnerRefundQuerysetMixin,
    generics.ListAPIView,
):
    permission_classes = [IsAuthenticated, IsPGOwner]
    serializer_class = RefundDetailSerializer


class OwnerRefundDetailView(
    OwnerRefundQuerysetMixin,
    generics.RetrieveAPIView,
):
    permission_classes = [IsAuthenticated, IsPGOwner]
    serializer_class = RefundDetailSerializer


class OwnerRefundCreateView(APIView):
    permission_classes = [IsAuthenticated, IsPGOwner]

    def post(self, request):
        serializer = RefundRequestCreateSerializer(data=request.data)
        serializer.is_valid(raise_exception=True)

        refund = create_refund_request(
            payment_id=serializer.validated_data["payment_id"],
            requested_by=request.user,
            amount=serializer.validated_data["amount"],
            reason=serializer.validated_data["reason"],
            allocation_breakdown=serializer.validated_data[
                "allocation_breakdown"
            ],
            idempotency_key=serializer.validated_data["idempotency_key"],
        )

        response_serializer = RefundDetailSerializer(refund)

        return Response(
            response_serializer.data,
            status=status.HTTP_201_CREATED,
        )


class OwnerRefundCancelView(APIView):
    permission_classes = [IsAuthenticated, IsPGOwner]

    def post(self, request, pk):
        refund = get_object_or_404(
            PaymentRefund.objects.select_related("payment__property"),
            pk=pk,
            payment__property__owner=request.user,
        )

        serializer = RefundCancelSerializer(data=request.data)
        serializer.is_valid(raise_exception=True)

        cancelled_refund = cancel_refund_request(
            refund_id=refund.id,
            cancelled_by=request.user,
            cancellation_reason=serializer.validated_data[
                "cancellation_reason"
            ],
        )

        response_serializer = RefundDetailSerializer(cancelled_refund)

        return Response(
            response_serializer.data,
            status=status.HTTP_200_OK,
        )


class OwnerInvoiceQuerysetMixin:
    """
    Restrict invoice access to properties owned by the authenticated owner.
    """

    def get_queryset(self):
        return (
            RentInvoice.objects
            .filter(stay__property__owner=self.request.user)
            .select_related(
                "stay",
                "stay__resident",
                "stay__resident__user",
                "stay__property",
            )
            .prefetch_related(
                "line_items",
                "allocations",
            )
            .order_by("-billing_month", "-created_at")
        )


class OwnerInvoiceListView(
    OwnerInvoiceQuerysetMixin,
    generics.ListAPIView,
):
    permission_classes = [IsAuthenticated, IsPGOwner]
    serializer_class = OwnerInvoiceSerializer

    def get_queryset(self):
        queryset = super().get_queryset()

        property_id = self.request.query_params.get("property_id")
        status_filter = self.request.query_params.get("status")
        stay_id = self.request.query_params.get("stay_id")

        if property_id:
            queryset = queryset.filter(
                stay__property_id=property_id
            )

        if status_filter:
            valid_statuses = RentInvoice.Status.values

            if status_filter not in valid_statuses:
                raise ValidationError({
                    "status": "Invalid invoice status."
                })

            queryset = queryset.filter(status=status_filter)

        if stay_id:
            queryset = queryset.filter(stay_id=stay_id)

        return queryset


class OwnerInvoiceDetailView(
    OwnerInvoiceQuerysetMixin,
    generics.RetrieveAPIView,
):
    permission_classes = [IsAuthenticated, IsPGOwner]
    serializer_class = OwnerInvoiceSerializer


class OwnerInvoiceGenerateView(APIView):
    permission_classes = [IsAuthenticated, IsPGOwner]

    def post(self, request):
        serializer = InvoiceGenerateSerializer(data=request.data)
        serializer.is_valid(raise_exception=True)

        stay_id = serializer.validated_data["stay_id"]
        billing_month = serializer.validated_data["billing_month"]

        # Verify ownership before invoking the invoice service.
        stay = get_object_or_404(
            Stay.objects.select_related("property"),
            pk=stay_id,
            property__owner=request.user,
        )

        invoice = create_invoice_for_stay_month(
            stay_id=stay.id,
            billing_month=billing_month,
            actor=request.user,
        )

        update_invoice_status(invoice=invoice)
        invoice.refresh_from_db()

        return Response(
            OwnerInvoiceSerializer(invoice).data,
            status=status.HTTP_200_OK,
        )


class OwnerPaymentQuerysetMixin:
    """
    Restrict payment records to properties owned by the
    authenticated owner.
    """

    def get_queryset(self):
        return (
            Payment.objects
            .filter(property__owner=self.request.user)
            .select_related(
                "resident",
                "resident__user",
                "property",
                "received_by",
            )
            .prefetch_related(
                "allocations",
                "allocations__invoice",
            )
            .order_by("-payment_date", "-created_at")
        )





class OwnerPaymentListView(
    OwnerPaymentQuerysetMixin,
    generics.ListAPIView,
):
    permission_classes = [IsAuthenticated, IsPGOwner]
    serializer_class = OwnerPaymentSerializer

    def get_queryset(self):
        queryset = super().get_queryset()

        property_id = self.request.query_params.get("property_id")
        recent = self.request.query_params.get("recent")

        if property_id:
            if not property_id.isdigit():
                raise ValidationError({
                    "property_id": "Enter a valid property ID."
                })

            queryset = queryset.filter(
                property_id=property_id
            )

        if recent:
            if recent.lower() not in ["true", "false"]:
                raise ValidationError({
                    "recent": "Use true or false."
                })

            if recent.lower() == "true":
                queryset = queryset.filter(
                    status=Payment.Status.SUCCESS,
                    payment_date__isnull=False,
                )[:5]

        return queryset


class OwnerPaymentDetailView(
    OwnerPaymentQuerysetMixin,
    generics.RetrieveAPIView,
):
    permission_classes = [IsAuthenticated, IsPGOwner]
    serializer_class = OwnerPaymentSerializer


class OwnerManualPaymentCreateView(APIView):
    permission_classes = [IsAuthenticated, IsPGOwner]

    def post(self, request):
        serializer = ManualPaymentCreateSerializer(data=request.data)
        serializer.is_valid(raise_exception=True)

        data = serializer.validated_data

        payment = record_manual_payment(
            property_id=data["property_id"],
            resident_id=data["resident_id"],
            received_by=request.user,
            amount=data["amount"],
            payment_method=data["payment_method"],
            idempotency_key=data["idempotency_key"],
            reference_number=data.get("reference_number", ""),
        )

        # Reload related data for the response serializer.
        payment = (
            Payment.objects
            .filter(
                pk=payment.pk,
                property__owner=request.user,
            )
            .select_related(
                "resident",
                "resident__user",
                "property",
                "received_by",
            )
            .prefetch_related(
                "allocations",
                "allocations__invoice",
            )
            .get()
        )

        return Response(
            OwnerPaymentSerializer(payment).data,
            status=status.HTTP_201_CREATED,
        )


class OwnerMonthlyCollectionView(APIView):
    permission_classes = [IsAuthenticated, IsPGOwner]

    def get(self, request):
        query_serializer = MonthlyCollectionQuerySerializer(
            data=request.query_params
        )
        query_serializer.is_valid(raise_exception=True)

        filters = query_serializer.validated_data

        try:
            monthly_data = get_monthly_collection_summary(
                owner=request.user,
                property_id=filters.get("property_id"),
                months=filters["months"],
            )
        except ValueError as error:
            raise ValidationError(str(error))

        response_serializer = MonthlyCollectionItemSerializer(
            monthly_data,
            many=True,
        )

        return Response({
            "monthly_collection": response_serializer.data,
        })


class OwnerInvoiceListView(OwnerInvoiceQuerysetMixin,generics.ListAPIView,):
    permission_classes = [IsAuthenticated, IsPGOwner]
    serializer_class = OwnerInvoiceSerializer

    def get_queryset(self):
        queryset = super().get_queryset()

        property_id = self.request.query_params.get("property_id")
        status_filter = self.request.query_params.get("status")
        stay_id = self.request.query_params.get("stay_id")
        due_filter = self.request.query_params.get("due")

        if property_id:
            queryset = queryset.filter(
                stay__property_id=property_id
            )

        if status_filter:
            valid_statuses = RentInvoice.Status.values

            if status_filter not in valid_statuses:
                raise ValidationError({
                    "status": "Invalid invoice status."
                })

            queryset = queryset.filter(status=status_filter)

        if stay_id:
            queryset = queryset.filter(stay_id=stay_id)

        if due_filter:
            if due_filter.lower() not in ["true", "false"]:
                raise ValidationError({
                    "due": "Use true or false."
                })

            if due_filter.lower() == "true":
                queryset = queryset.exclude(
                    status=RentInvoice.Status.CANCELLED
                ).exclude(
                    status=RentInvoice.Status.PAID
                )

        return queryset

