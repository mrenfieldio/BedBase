
import uuid
from datetime import date
from decimal import Decimal

from django.contrib.auth import get_user_model
from django.test import TestCase

from rest_framework.test import APIClient

from properties.models import PGProperty
from pg_rooms.models import Room, Bed
from residents.models import ResidentProfile
from stays.models import Stay

from payments.models import (
    RentInvoice,
    Payment,
    PaymentAllocation,
)


User = get_user_model()


class ManualPaymentAPITests(TestCase):

    def setUp(self):
        self.client = APIClient()

        self.owner = User.objects.create_user(
            email="payment_owner@example.com",
            password="TestPassword123!",
            full_name="Payment Owner",
            account_type=User.AccountType.OWNER,
        )

        self.resident_user = User.objects.create_user(
            email="payment_resident@example.com",
            password="TestPassword123!",
            full_name="Payment Resident",
            account_type=User.AccountType.RESIDENT,
        )

        self.resident = ResidentProfile.objects.create(
            user=self.resident_user
        )

        self.property = PGProperty.objects.create(
            owner=self.owner,
            name="Payment Test PG",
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

        self.invoice = RentInvoice.objects.create(
            stay=self.stay,
            invoice_number="PAY-API-INV-001",
            billing_month=date(2026, 12, 1),
            rent_amount=Decimal("9000.00"),
            additional_charges=Decimal("0.00"),
            discount=Decimal("0.00"),
            total_amount=Decimal("9000.00"),
            due_date=date(2099, 12, 5),
            status=RentInvoice.Status.UNPAID,
        )

        self.client.force_authenticate(user=self.owner)

    def payment_payload(self, **overrides):
        payload = {
            "property_id": self.property.id,
            "resident_id": self.resident.id,
            "amount": "3000.00",
            "payment_method": Payment.Method.UPI,
            "idempotency_key": str(uuid.uuid4()),
            "reference_number": "API-UPI-001",
        }

        payload.update(overrides)
        return payload

    def create_payment(self):
        return self.client.post(
            "/api/payments/manual/",
            self.payment_payload(),
            format="json",
        )

    def test_owner_can_create_manual_payment(self):
        response = self.create_payment()

        self.assertEqual(response.status_code, 201)

        self.assertEqual(
            response.data["status"],
            Payment.Status.SUCCESS,
        )

        self.assertEqual(
            response.data["amount"],
            "3000.00",
        )

        self.assertEqual(
            len(response.data["allocations"]),
            1,
        )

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

    def test_owner_can_list_payments(self):
        create_response = self.create_payment()
        self.assertEqual(create_response.status_code, 201)

        response = self.client.get("/api/payments/")

        self.assertEqual(response.status_code, 200)
        self.assertEqual(len(response.data), 1)

        self.assertEqual(
            response.data[0]["id"],
            create_response.data["id"],
        )

    def test_owner_can_view_payment_detail(self):
        create_response = self.create_payment()
        payment_id = create_response.data["id"]

        response = self.client.get(
            f"/api/payments/{payment_id}/"
        )

        self.assertEqual(response.status_code, 200)

        self.assertEqual(
            response.data["id"],
            payment_id,
        )

        self.assertEqual(
            len(response.data["allocations"]),
            1,
        )

    def test_another_owner_cannot_view_payment(self):
        create_response = self.create_payment()
        payment_id = create_response.data["id"]

        another_owner = User.objects.create_user(
            email="another_payment_owner@example.com",
            password="TestPassword123!",
            full_name="Another Owner",
            account_type=User.AccountType.OWNER,
        )

        self.client.force_authenticate(user=another_owner)

        response = self.client.get(
            f"/api/payments/{payment_id}/"
        )

        self.assertEqual(response.status_code, 404)

    def test_resident_cannot_create_manual_payment(self):
        self.client.force_authenticate(user=self.resident_user)

        response = self.client.post(
            "/api/payments/manual/",
            self.payment_payload(),
            format="json",
        )

        self.assertEqual(response.status_code, 403)
        self.assertEqual(Payment.objects.count(), 0)

    def test_invalid_payment_amount_is_rejected(self):
        response = self.client.post(
            "/api/payments/manual/",
            self.payment_payload(amount="0.00"),
            format="json",
        )

        self.assertEqual(response.status_code, 400)
        self.assertEqual(Payment.objects.count(), 0)
        self.assertEqual(PaymentAllocation.objects.count(), 0)
