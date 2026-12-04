
from datetime import date
from decimal import Decimal
from django.contrib.auth import get_user_model
from django.test import TestCase
from rest_framework.test import APIClient
from properties.models import PGProperty
from pg_rooms.models import Room, Bed
from residents.models import ResidentProfile
from stays.models import Stay
from payments.models import RentInvoice


User = get_user_model()


class InvoiceAPITests(TestCase):

    def setUp(self):
        self.client = APIClient()

        self.owner = User.objects.create_user(
            email="invoice_owner@example.com",
            password="TestPassword123!",
            full_name="Invoice Owner",
            account_type=User.AccountType.OWNER,
        )

        self.resident_user = User.objects.create_user(
            email="invoice_resident@example.com",
            password="TestPassword123!",
            full_name="Invoice Resident",
            account_type=User.AccountType.RESIDENT,
        )

        self.resident = ResidentProfile.objects.create(
            user=self.resident_user
        )

        self.property = PGProperty.objects.create(
            owner=self.owner,
            name="Invoice Test PG",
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

        self.client.force_authenticate(user=self.owner)

    def create_invoice(self):
        return RentInvoice.objects.create(
            stay=self.stay,
            invoice_number="API-INV-001",
            billing_month=date(2026, 12, 1),
            rent_amount=Decimal("9000.00"),
            additional_charges=Decimal("0.00"),
            discount=Decimal("0.00"),
            total_amount=Decimal("9000.00"),
            due_date=date(2099, 12, 31),
            status=RentInvoice.Status.UNPAID,
        )

    def test_owner_can_list_invoices(self):
        invoice = self.create_invoice()

        response = self.client.get(
            "/api/payments/invoices/"
        )

        self.assertEqual(response.status_code, 200)
        self.assertEqual(len(response.data), 1)
        self.assertEqual(response.data[0]["id"], invoice.id)

    def test_owner_can_view_invoice_detail(self):
        invoice = self.create_invoice()

        response = self.client.get(
            f"/api/payments/invoices/{invoice.id}/"
        )

        self.assertEqual(response.status_code, 200)
        self.assertEqual(response.data["id"], invoice.id)
        self.assertEqual(
            response.data["invoice_number"],
            invoice.invoice_number,
        )

    def test_owner_can_generate_invoice(self):
        response = self.client.post(
            "/api/payments/invoices/generate/",
            {
                "stay_id": self.stay.id,
                "billing_month": "2026-12-01",
            },
            format="json",
        )

        self.assertEqual(response.status_code, 200)

        self.assertEqual(
            response.data["rent_amount"],
            "9000.00",
        )

        self.assertEqual(
            response.data["invoice_number"],
            f"BB-{self.property.id}-202612-{self.stay.id}",
        )

        self.assertEqual(RentInvoice.objects.count(), 1)

    def test_duplicate_invoice_generation_does_not_create_another(self):
        first_response = self.client.post(
            "/api/payments/invoices/generate/",
            {
                "stay_id": self.stay.id,
                "billing_month": "2026-12-01",
            },
            format="json",
        )

        second_response = self.client.post(
            "/api/payments/invoices/generate/",
            {
                "stay_id": self.stay.id,
                "billing_month": "2026-12-01",
            },
            format="json",
        )

        self.assertEqual(first_response.status_code, 200)
        self.assertEqual(second_response.status_code, 200)

        self.assertEqual(
            first_response.data["id"],
            second_response.data["id"],
        )

        self.assertEqual(RentInvoice.objects.count(), 1)

    def test_another_owner_cannot_view_invoice(self):
        invoice = self.create_invoice()

        another_owner = User.objects.create_user(
            email="another_invoice_owner@example.com",
            password="TestPassword123!",
            full_name="Another Owner",
            account_type=User.AccountType.OWNER,
        )

        self.client.force_authenticate(user=another_owner)

        response = self.client.get(
            f"/api/payments/invoices/{invoice.id}/"
        )

        self.assertEqual(response.status_code, 404)

    def test_resident_cannot_access_owner_invoice_api(self):
        self.client.force_authenticate(user=self.resident_user)

        response = self.client.get(
            "/api/payments/invoices/"
        )

        self.assertEqual(response.status_code, 403)

    def test_invalid_billing_month_is_rejected(self):
        response = self.client.post(
            "/api/payments/invoices/generate/",
            {
                "stay_id": self.stay.id,
                "billing_month": "2026-12-15",
            },
            format="json",
        )

        self.assertEqual(response.status_code, 400)
        self.assertEqual(RentInvoice.objects.count(), 0)
