
import uuid
from datetime import date
from decimal import Decimal

from django.contrib.auth import get_user_model
from django.test import TestCase
from rest_framework.exceptions import ValidationError

from properties.models import PGProperty
from pg_rooms.models import Room, Bed
from residents.models import ResidentProfile
from stays.models import Stay
from payments.models import (
    RentInvoice,
    Payment,
    PaymentAllocation,
    PaymentRefund,
    PaymentRefundAllocation,
)
from payments.services.refund_service import (
    create_refund_request,
    confirm_refund_success,
    cancel_refund_request,
)


User = get_user_model()


class RefundRequestTests(TestCase):

    def setUp(self):
        # Create PG owner
        self.owner = User.objects.create_user(
            email="owner_test@example.com",
            password="TestPassword123!",
            full_name="Test Owner",
            account_type=User.AccountType.OWNER,
        )

        # Create resident
        self.resident_user = User.objects.create_user(
            email="resident_test@example.com",
            password="TestPassword123!",
            full_name="Test Resident",
            account_type=User.AccountType.RESIDENT,
        )

        self.resident = ResidentProfile.objects.create(
            user=self.resident_user
        )

        # Create PG property
        self.property = PGProperty.objects.create(
            owner=self.owner,
            name="Test PG",
            address="Test Address",
            city="Bengaluru",
            state="Karnataka",
            pincode="560001",
            contact_number="9876543210",
            rent_due_day=5,
            default_notice_days=30,
        )

        # Create room
        self.room = Room.objects.create(
            property=self.property,
            room_number="101",
            room_type=Room.RoomType.SINGLE,
            capacity=1,
            monthly_rent=Decimal("9000.00"),
        )

        # Create bed
        self.bed = Bed.objects.create(
            room=self.room,
            bed_number="A1",
        )

        # Create stay
        self.stay = Stay.objects.create(
            resident=self.resident,
            property=self.property,
            bed=self.bed,
            move_in_date=date(2026, 12, 1),
            monthly_rent=Decimal("9000.00"),
            notice_period_days=30,
            status=Stay.Status.ACTIVE,
        )

        # Create invoice
        self.invoice = RentInvoice.objects.create(
            stay=self.stay,
            invoice_number="TEST-INV-001",
            billing_month=date(2026, 12, 1),
            rent_amount=Decimal("9000.00"),
            additional_charges=Decimal("0.00"),
            discount=Decimal("0.00"),
            total_amount=Decimal("9000.00"),
            due_date=date(2099, 12, 31),
            status=RentInvoice.Status.PAID,
        )

        # Create successful payment
        self.payment = Payment.objects.create(
            resident=self.resident,
            property=self.property,
            amount=Decimal("9000.00"),
            currency="INR",
            payment_method=Payment.Method.UPI,
            status=Payment.Status.SUCCESS,
        )

        # Allocate payment to invoice
        self.allocation = PaymentAllocation.objects.create(
            payment=self.payment,
            invoice=self.invoice,
            amount_allocated=Decimal("9000.00"),
        )

        self.idempotency_key = uuid.uuid4()

    def create_refund(self, amount="2000.00", key=None):
        if key is None:
            key = self.idempotency_key

        return create_refund_request(
            payment_id=self.payment.id,
            requested_by=self.owner,
            amount=amount,
            reason="Test refund",
            allocation_breakdown=[
                {
                    "payment_allocation_id": self.allocation.id,
                    "amount": amount,
                }
            ],
            idempotency_key=key,
        )

    def test_create_refund_request(self):
        refund = self.create_refund()

        self.assertEqual(
            refund.status,
            PaymentRefund.Status.REQUESTED,
        )

        self.assertEqual(
            refund.amount,
            Decimal("2000.00"),
        )

        self.assertEqual(
            refund.invoice_allocations.count(),
            1,
        )

        self.assertTrue(
            PaymentRefundAllocation.objects.filter(
                refund=refund,
                payment_allocation=self.allocation,
                amount=Decimal("2000.00"),
            ).exists()
        )

    def test_same_idempotency_key_returns_existing_refund(self):
        first_refund = self.create_refund()

        second_refund = self.create_refund()

        self.assertEqual(
            first_refund.id,
            second_refund.id,
        )

        self.assertEqual(
            PaymentRefund.objects.filter(
                idempotency_key=self.idempotency_key
            ).count(),
            1,
        )

    def test_same_idempotency_key_with_different_amount_is_rejected(self):
        self.create_refund()

        with self.assertRaises(ValidationError):
            self.create_refund(amount="3000.00")

    def test_refund_cannot_exceed_available_payment_amount(self):
        with self.assertRaises(ValidationError):
            self.create_refund(amount="10000.00")

        self.assertEqual(
            PaymentRefund.objects.count(),
            0,
        )
        
    
    def create_processing_refund(self):
        refund = self.create_refund()

        refund.status = PaymentRefund.Status.PROCESSING
        refund.save(update_fields=["status", "updated_at"])

        return refund

    def test_confirm_refund_success(self):
        refund = self.create_processing_refund()

        confirmed_refund = confirm_refund_success(
            refund_id=refund.id,
            gateway_refund_id="TEST-REFUND-001",
        )

        self.invoice.refresh_from_db()

        self.assertEqual(
            confirmed_refund.status,
            PaymentRefund.Status.SUCCESS,
        )

        self.assertEqual(
            confirmed_refund.gateway_refund_id,
            "TEST-REFUND-001",
        )

        self.assertEqual(
            self.invoice.paid_amount,
            Decimal("7000.00"),
        )

        self.assertEqual(
            self.invoice.outstanding_amount,
            Decimal("2000.00"),
        )

        self.assertEqual(
            self.invoice.status,
            RentInvoice.Status.PARTIALLY_PAID,
        )

    def test_duplicate_refund_confirmation_is_idempotent(self):
        refund = self.create_processing_refund()

        first_result = confirm_refund_success(
            refund_id=refund.id,
            gateway_refund_id="TEST-REFUND-002",
        )

        second_result = confirm_refund_success(
            refund_id=refund.id,
            gateway_refund_id="TEST-REFUND-002",
        )

        self.assertEqual(first_result.id, second_result.id)

        self.assertEqual(
            PaymentRefund.objects.filter(
                pk=refund.id,
                status=PaymentRefund.Status.SUCCESS,
            ).count(),
            1,
        )

    def test_different_gateway_id_is_rejected_after_confirmation(self):
        refund = self.create_processing_refund()

        confirm_refund_success(
            refund_id=refund.id,
            gateway_refund_id="TEST-REFUND-003",
        )

        with self.assertRaises(ValidationError):
            confirm_refund_success(
                refund_id=refund.id,
                gateway_refund_id="DIFFERENT-REFUND-ID",
            )

    def test_failed_refund_cannot_be_confirmed(self):
        refund = self.create_refund()

        refund.status = PaymentRefund.Status.FAILED
        refund.save(update_fields=["status", "updated_at"])

        with self.assertRaises(ValidationError):
            confirm_refund_success(
                refund_id=refund.id,
                gateway_refund_id="TEST-REFUND-004",
            )

        refund.refresh_from_db()

        self.assertEqual(
            refund.status,
            PaymentRefund.Status.FAILED,
        )
        
        
    def test_owner_can_cancel_requested_refund(self):
        refund = self.create_refund()

        cancelled_refund = cancel_refund_request(
            refund_id=refund.id,
            cancelled_by=self.owner,
            cancellation_reason="Refund request created by mistake.",
        )

        self.assertEqual(
            cancelled_refund.status,
            PaymentRefund.Status.CANCELLED,
        )

        self.assertEqual(
            cancelled_refund.cancellation_reason,
            "Refund request created by mistake.",
        )

    def test_processing_refund_cannot_be_cancelled(self):
        refund = self.create_processing_refund()

        with self.assertRaises(ValidationError):
            cancel_refund_request(
                refund_id=refund.id,
                cancelled_by=self.owner,
                cancellation_reason="Trying to cancel processing refund.",
            )

        refund.refresh_from_db()

        self.assertEqual(
            refund.status,
            PaymentRefund.Status.PROCESSING,
        )

    def test_cancelling_refund_releases_reserved_amount(self):
        first_refund = self.create_refund()

        cancel_refund_request(
            refund_id=first_refund.id,
            cancelled_by=self.owner,
            cancellation_reason="Incorrect refund request.",
        )

        # A new refund request can now use the released amount.
        second_refund = self.create_refund(
            amount="2000.00",
            key=uuid.uuid4(),
        )

        self.assertEqual(
            second_refund.status,
            PaymentRefund.Status.REQUESTED,
        )

        self.assertNotEqual(
            first_refund.id,
            second_refund.id,
        )

    def test_different_owner_cannot_cancel_refund(self):
        refund = self.create_refund()

        another_owner = User.objects.create_user(
            email="another_owner@example.com",
            password="TestPassword123!",
            full_name="Another Owner",
            account_type=User.AccountType.OWNER,
        )

        with self.assertRaises(ValidationError):
            cancel_refund_request(
                refund_id=refund.id,
                cancelled_by=another_owner,
                cancellation_reason="Unauthorized cancellation.",
            )

        refund.refresh_from_db()

        self.assertEqual(
            refund.status,
            PaymentRefund.Status.REQUESTED,
        )

    
