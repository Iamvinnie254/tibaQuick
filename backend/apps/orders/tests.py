from decimal import Decimal

from django.contrib.auth import get_user_model
from rest_framework import status
from rest_framework.test import APITestCase, APITransactionTestCase
from django.core.files.uploadedfile import SimpleUploadedFile

from apps.catalog.models import FacilityMedicine, Medicine, MedicineCategory
from apps.facilities.models import Facility
from apps.users.models import UserProfile
from .models import Order, Prescription


class OrderWorkflowTests(APITestCase):
    def setUp(self):
        User = get_user_model()
        self.customer = User.objects.create_user(
            username="order-customer",
            email="order-customer@example.test",
            password="StrongTestPassword123!",
        )
        self.other_customer = User.objects.create_user(
            username="other-customer",
            email="other-customer@example.test",
            password="StrongTestPassword123!",
        )
        self.pharmacy = Facility.objects.create(
            name="Order Test Pharmacy",
            facility_type=Facility.FacilityType.PHARMACY,
            address="1 Test Road",
            town="Juja",
            county="Kiambu",
            is_active=True,
            is_verified=True,
        )
        category = MedicineCategory.objects.create(name="Order test category")
        medicine = Medicine.objects.create(
            name="Order test medicine",
            category=category,
            strength="500 mg",
            is_active=True,
        )
        self.listing = FacilityMedicine.objects.create(
            facility=self.pharmacy,
            medicine=medicine,
            price=Decimal("125.00"),
            stock_quantity=10,
            is_available=True,
        )
        self.payload = {
            "facility_id": self.pharmacy.pk,
            "items": [{"listing_id": self.listing.pk, "quantity": 2}],
            "delivery_address": "1 Test Road",
            "delivery_town": "Juja",
            "delivery_county": "Kiambu",
            "delivery_phone": "+254700000002",
        }

    def test_anonymous_order_is_rejected(self):
        response = self.client.post("/api/v1/orders/", self.payload, format="json")

        self.assertEqual(response.status_code, status.HTTP_401_UNAUTHORIZED)

    def test_order_uses_server_price_and_cancellation_restores_stock_once(self):
        self.client.force_authenticate(self.customer)
        payload = {**self.payload, "items": [{**self.payload["items"][0], "price": "0.01"}]}
        response = self.client.post("/api/v1/orders/", payload, format="json")

        self.assertEqual(response.status_code, status.HTTP_201_CREATED, response.data)
        order_id = response.data["id"]
        self.assertEqual(response.data["total"], "250.00")
        self.listing.refresh_from_db()
        self.assertEqual(self.listing.stock_quantity, 8)

        first_cancel = self.client.post(f"/api/v1/orders/{order_id}/cancel/")
        second_cancel = self.client.post(f"/api/v1/orders/{order_id}/cancel/")
        self.listing.refresh_from_db()
        self.assertEqual(first_cancel.status_code, status.HTTP_200_OK)
        self.assertEqual(second_cancel.status_code, status.HTTP_400_BAD_REQUEST)
        self.assertEqual(self.listing.stock_quantity, 10)

    def test_customer_cannot_read_another_customers_order(self):
        self.client.force_authenticate(self.customer)
        order_response = self.client.post(
            "/api/v1/orders/", self.payload, format="json"
        )
        self.client.force_authenticate(self.other_customer)

        response = self.client.get(f"/api/v1/orders/{order_response.data['id']}/")

        self.assertEqual(response.status_code, status.HTTP_404_NOT_FOUND)

    def test_insufficient_stock_does_not_create_or_partially_deduct_order(self):
        self.client.force_authenticate(self.customer)
        payload = {
            **self.payload,
            "items": [{"listing_id": self.listing.pk, "quantity": 11}],
        }

        response = self.client.post("/api/v1/orders/", payload, format="json")

        self.assertEqual(response.status_code, status.HTTP_400_BAD_REQUEST)
        self.assertEqual(Order.objects.count(), 0)
        self.listing.refresh_from_db()
        self.assertEqual(self.listing.stock_quantity, 10)


class PrescriptionPrivacyTests(APITransactionTestCase):
    def setUp(self):
        User = get_user_model()
        self.customer = User.objects.create_user(
            username="prescription-customer",
            email="prescription-customer@example.test",
            password="StrongTestPassword123!",
        )
        self.other_customer = User.objects.create_user(
            username="prescription-other",
            email="prescription-other@example.test",
            password="StrongTestPassword123!",
        )
        self.private_files = []

    def tearDown(self):
        storage = Prescription._meta.get_field("file").storage
        for name in self.private_files:
            storage.delete(name)
        super().tearDown()

    def test_upload_response_has_no_public_file_url_and_download_is_owner_only(self):
        self.client.force_authenticate(self.customer)
        upload = SimpleUploadedFile(
            "demo-prescription.pdf",
            b"%PDF-1.4\nDemo-only test document\n%%EOF",
            content_type="application/pdf",
        )
        create_response = self.client.post(
            "/api/v1/orders/prescriptions/",
            {"file": upload, "notes": "Test document"},
            format="multipart",
        )

        self.assertEqual(create_response.status_code, status.HTTP_201_CREATED, create_response.data)
        self.assertNotIn("file", create_response.data)
        prescription_id = create_response.data["id"]
        self.private_files.append(
            Prescription.objects.get(pk=prescription_id).file.name
        )
        self.client.force_authenticate(self.other_customer)
        denied = self.client.get(
            f"/api/v1/orders/prescriptions/{prescription_id}/file/"
        )
        self.assertEqual(denied.status_code, status.HTTP_404_NOT_FOUND)

        self.client.force_authenticate(self.customer)
        download = self.client.get(
            f"/api/v1/orders/prescriptions/{prescription_id}/file/"
        )
        self.assertEqual(download.status_code, status.HTTP_200_OK)
        self.assertEqual(b"".join(download.streaming_content), b"%PDF-1.4\nDemo-only test document\n%%EOF")
        download.close()

    def test_file_signature_must_match_supported_extension(self):
        self.client.force_authenticate(self.customer)
        upload = SimpleUploadedFile(
            "fake.pdf", b"not a pdf", content_type="application/pdf"
        )

        response = self.client.post(
            "/api/v1/orders/prescriptions/", {"file": upload}, format="multipart"
        )

        self.assertEqual(response.status_code, status.HTTP_400_BAD_REQUEST)
        self.assertEqual(Prescription.objects.count(), 0)

    def test_assigned_pharmacist_can_download_facility_prescription(self):
        pharmacy = Facility.objects.create(
            name="Prescription Test Pharmacy",
            facility_type=Facility.FacilityType.PHARMACY,
            address="4 Test Road",
            town="Juja",
            county="Kiambu",
            is_active=True,
            is_verified=True,
        )
        self.client.force_authenticate(self.customer)
        upload = SimpleUploadedFile(
            "assigned-demo.pdf",
            b"%PDF-1.4\nAssigned test\n%%EOF",
            content_type="application/pdf",
        )
        created = self.client.post(
            "/api/v1/orders/prescriptions/",
            {"file": upload, "facility_id": pharmacy.pk},
            format="multipart",
        )
        self.assertEqual(created.status_code, status.HTTP_201_CREATED, created.data)
        self.private_files.append(
            Prescription.objects.get(pk=created.data["id"]).file.name
        )

        pharmacist = get_user_model().objects.create_user(
            username="assigned-pharmacist",
            email="assigned-pharmacist@example.test",
            password="StrongTestPassword123!",
        )
        profile = UserProfile.objects.create(
            user=pharmacist,
            role=UserProfile.Role.PHARMACIST,
        )
        profile.assigned_facilities.add(pharmacy)
        self.client.force_authenticate(pharmacist)

        response = self.client.get(
            f"/api/v1/orders/prescriptions/{created.data['id']}/file/"
        )

        self.assertEqual(response.status_code, status.HTTP_200_OK)
        response.close()

        unassigned = get_user_model().objects.create_user(
            username="unassigned-pharmacist",
            email="unassigned-pharmacist@example.test",
            password="StrongTestPassword123!",
        )
        UserProfile.objects.create(user=unassigned, role=UserProfile.Role.PHARMACIST)
        self.client.force_authenticate(unassigned)
        denied = self.client.get(
            f"/api/v1/orders/prescriptions/{created.data['id']}/file/"
        )
        self.assertEqual(denied.status_code, status.HTTP_404_NOT_FOUND)
