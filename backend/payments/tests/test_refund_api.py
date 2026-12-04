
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
    PaymentRefund,
)
from payments.services.refund_service import create_refund_request


User = get_user_model()


class RefundAPITests(TestCase):

    def setUp(self):
        self.client = APIClient()

        self.owner = User.objects.create_user(
            email="api_owner@example.com",
            password="TestPassword123!",
            full_name="API Owner",
            account_type=User.AccountType.OWNER,
        )

        self.resident_user = User.objects.create_user(
            email="api_resident@example.com",
            password="TestPassword123!",
            full_name="API Resident",
            account_type=User.AccountType.RESIDENT,
        )

        self.resident = ResidentProfile.objects.create(
            user=self.resident_user
        )

        self.property = PGProperty.objects.create(
            owner=self.owner,
            name="API Test PG",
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
            invoice_number="API-INV-001",
            billing_month=date(2026, 12, 1),
            rent_amount=Decimal("9000.00"),
            additional_charges=Decimal("0.00"),
            discount=Decimal("0.00"),
            total_amount=Decimal("9000.00"),
            due_date=date(2099, 12, 31),
            status=RentInvoice.Status.PAID,
        )

        self.payment = Payment.objects.create(
            resident=self.resident,
            property=self.property,
            amount=Decimal("9000.00"),
            currency="INR",
            payment_method=Payment.Method.UPI,
            status=Payment.Status.SUCCESS,
        )

        self.allocation = PaymentAllocation.objects.create(
            payment=self.payment,
            invoice=self.invoice,
            amount_allocated=Decimal("9000.00"),
        )

        self.client.force_authenticate(user=self.owner)

    def create_refund(self):
        return create_refund_request(
            payment_id=self.payment.id,
            requested_by=self.owner,
            amount=Decimal("2000.00"),
            reason="API test refund",
            allocation_breakdown=[
                {
                    "payment_allocation_id": self.allocation.id,
                    "amount": Decimal("2000.00"),
                }
            ],
            idempotency_key=uuid.uuid4(),
        )

    def test_owner_can_list_refunds(self):
        refund = self.create_refund()

        response = self.client.get("/api/payments/refunds/")

        self.assertEqual(response.status_code, 200)

        self.assertEqual(len(response.data), 1)

        self.assertEqual(
            response.data[0]["id"],
            refund.id,
        )

    def test_owner_can_view_refund_detail(self):
        refund = self.create_refund()

        response = self.client.get(
            f"/api/payments/refunds/{refund.id}/"
        )

        self.assertEqual(response.status_code, 200)
        self.assertEqual(response.data["id"], refund.id)

    def test_owner_can_create_refund(self):
        response = self.client.post(
            "/api/payments/refunds/create/",
            {
                "payment_id": self.payment.id,
                "amount": "2000.00",
                "reason": "API refund request",
                "allocation_breakdown": [
                    {
                        "payment_allocation_id": self.allocation.id,
                        "amount": "2000.00",
                    }
                ],
                "idempotency_key": str(uuid.uuid4()),
            },
            format="json",
        )

        self.assertEqual(response.status_code, 201)

        self.assertEqual(
            response.data["status"],
            PaymentRefund.Status.REQUESTED,
        )

    def test_owner_can_cancel_refund(self):
        refund = self.create_refund()

        response = self.client.post(
            f"/api/payments/refunds/{refund.id}/cancel/",
            {
                "cancellation_reason": "Created by mistake",
            },
            format="json",
        )

        self.assertEqual(response.status_code, 200)

        refund.refresh_from_db()

        self.assertEqual(
            refund.status,
            PaymentRefund.Status.CANCELLED,
        )

    def test_another_owner_cannot_view_refund(self):
        refund = self.create_refund()

        another_owner = User.objects.create_user(
            email="other_api_owner@example.com",
            password="TestPassword123!",
            full_name="Another Owner",
            account_type=User.AccountType.OWNER,
        )

        self.client.force_authenticate(user=another_owner)

        response = self.client.get(
            f"/api/payments/refunds/{refund.id}/"
        )

        self.assertEqual(response.status_code, 404)

    def test_resident_cannot_access_owner_refund_api(self):
        self.client.force_authenticate(user=self.resident_user)

        response = self.client.get("/api/payments/refunds/")

        self.assertEqual(response.status_code, 403)
