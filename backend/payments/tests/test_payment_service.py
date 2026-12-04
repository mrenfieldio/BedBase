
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
)

from payments.services.payment_service import record_manual_payment


User = get_user_model()


class ManualPaymentServiceTests(TestCase):

    def setUp(self):
        self.owner = User.objects.create_user(
            email="owner_test@example.com",
            password="TestPassword123!",
            full_name="Test Owner",
            account_type=User.AccountType.OWNER,
        )

        self.resident_user = User.objects.create_user(
            email="resident_test@example.com",
            password="TestPassword123!",
            full_name="Test Resident",
            account_type=User.AccountType.RESIDENT,
        )

        self.resident = ResidentProfile.objects.create(
            user=self.resident_user
        )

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

        self.room = Room.objects.create(
            property=self.property,
            room_number="101",
            room_type=Room.RoomType.SINGLE,
            capacity=1,
            monthly_rent=Decimal("9000.00"),
        )

        self.bed = Bed.objects.create(
            room=self.room,
            bed_number="A1",
        )

        self.stay = Stay.objects.create(
            resident=self.resident,
            property=self.property,
            bed=self.bed,
            move_in_date=date(2026, 12, 1),
            monthly_rent=Decimal("9000.00"),
            notice_period_days=30,
            status=Stay.Status.ACTIVE,
        )

        self.invoice = self.create_invoice(
            number="TEST-INV-001",
            month=date(2026, 12, 1),
        )

        self.idempotency_key = uuid.uuid4()

    def create_invoice(self, number, month, status=None):
        return RentInvoice.objects.create(
            stay=self.stay,
            invoice_number=number,
            billing_month=month,
            rent_amount=Decimal("9000.00"),
            additional_charges=Decimal("0.00"),
            discount=Decimal("0.00"),
            total_amount=Decimal("9000.00"),
            due_date=date(2099, 12, 5),
            status=status or RentInvoice.Status.UNPAID,
        )

    def record_payment(
        self,
        amount="9000.00",
        method=Payment.Method.CASH,
        key=None,
    ):
        if key is None:
            key = self.idempotency_key

        return record_manual_payment(
            property_id=self.property.id,
            resident_id=self.resident.id,
            received_by=self.owner,
            amount=amount,
            payment_method=method,
            idempotency_key=key,
            reference_number="TEST-REF-001",
        )

    def test_create_cash_payment(self):
        payment = self.record_payment(
            method=Payment.Method.CASH
        )

        self.assertEqual(payment.status, Payment.Status.SUCCESS)
        self.assertEqual(payment.amount, Decimal("9000.00"))
        self.assertEqual(payment.payment_method, Payment.Method.CASH)
        self.assertEqual(payment.received_by, self.owner)

    def test_create_upi_payment(self):
        payment = self.record_payment(
            method=Payment.Method.UPI
        )

        self.assertEqual(payment.status, Payment.Status.SUCCESS)
        self.assertEqual(payment.payment_method, Payment.Method.UPI)

    def test_partial_payment(self):
        payment = self.record_payment(amount="3000.00")

        self.invoice.refresh_from_db()

        self.assertEqual(
            self.invoice.paid_amount,
            Decimal("3000.00"),
        )
        self.assertEqual(
            self.invoice.outstanding_amount,
            Decimal("6000.00"),
        )
        self.assertEqual(
            self.invoice.status,
            RentInvoice.Status.PARTIALLY_PAID,
        )

    def test_full_payment(self):
        payment = self.record_payment(amount="9000.00")

        self.invoice.refresh_from_db()

        self.assertEqual(
            self.invoice.paid_amount,
            Decimal("9000.00"),
        )
        self.assertEqual(
            self.invoice.outstanding_amount,
            Decimal("0.00"),
        )
        self.assertEqual(
            self.invoice.status,
            RentInvoice.Status.PAID,
        )

    def test_fifo_allocation(self):
        second_invoice = self.create_invoice(
            number="TEST-INV-002",
            month=date(2027, 1, 1),
        )

        payment = self.record_payment(amount="12000.00")

        allocations = PaymentAllocation.objects.filter(
            payment=payment
        ).order_by("invoice__billing_month")

        self.assertEqual(allocations.count(), 2)

        self.assertEqual(
            allocations[0].invoice,
            self.invoice,
        )
        self.assertEqual(
            allocations[0].amount_allocated,
            Decimal("9000.00"),
        )

        self.assertEqual(
            allocations[1].invoice,
            second_invoice,
        )
        self.assertEqual(
            allocations[1].amount_allocated,
            Decimal("3000.00"),
        )

    def test_overpayment_is_rejected(self):
        with self.assertRaises(ValidationError):
            self.record_payment(amount="10000.00")

        self.assertEqual(Payment.objects.count(), 0)
        self.assertEqual(PaymentAllocation.objects.count(), 0)

    def test_same_idempotency_key_returns_existing_payment(self):
        first_payment = self.record_payment(amount="3000.00")

        second_payment = self.record_payment(amount="3000.00")

        self.assertEqual(first_payment.id, second_payment.id)
        self.assertEqual(
            Payment.objects.filter(
                idempotency_key=self.idempotency_key
            ).count(),
            1,
        )

    def test_same_key_with_different_amount_is_rejected(self):
        self.record_payment(amount="3000.00")

        with self.assertRaises(ValidationError):
            self.record_payment(amount="4000.00")

    def test_different_owner_cannot_record_payment(self):
        another_owner = User.objects.create_user(
            email="another_owner@example.com",
            password="TestPassword123!",
            full_name="Another Owner",
            account_type=User.AccountType.OWNER,
        )

        with self.assertRaises(ValidationError):
            record_manual_payment(
                property_id=self.property.id,
                resident_id=self.resident.id,
                received_by=another_owner,
                amount="3000.00",
                payment_method=Payment.Method.CASH,
                idempotency_key=uuid.uuid4(),
                reference_number="TEST-REF-002",
            )

        self.assertEqual(Payment.objects.count(), 0)
