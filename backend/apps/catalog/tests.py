from decimal import Decimal

from django.contrib.auth import get_user_model
from rest_framework import status
from rest_framework.test import APITestCase

from apps.facilities.models import Facility
from .models import FacilityMedicine, Medicine, MedicineCategory


class HealthcareCommerceApiTests(APITestCase):
    def setUp(self):
        self.user = get_user_model().objects.create_user(
            username="catalog-customer",
            email="catalog-customer@example.test",
            password="StrongTestPassword123!",
        )
        self.facility = Facility.objects.create(
            name="Test Community Pharmacy",
            facility_type=Facility.FacilityType.PHARMACY,
            address="1 Test Road",
            town="Nairobi",
            county="Nairobi",
            is_active=True,
            is_verified=True,
        )
        category = MedicineCategory.objects.create(name="Test pain relief")
        medicine = Medicine.objects.create(
            name="Test paracetamol",
            generic_name="Paracetamol",
            category=category,
            strength="500 mg",
            dosage_form="Tablet",
            is_active=True,
        )
        self.listing = FacilityMedicine.objects.create(
            facility=self.facility,
            medicine=medicine,
            price=Decimal("125.00"),
            stock_quantity=10,
            is_available=True,
        )

    def test_public_facility_and_catalogue_endpoints_return_records(self):
        facility_response = self.client.get("/api/v1/facilities/")
        category_response = self.client.get("/api/v1/catalog/categories/")
        listing_response = self.client.get(
            f"/api/v1/catalog/facilities/{self.facility.pk}/medicines/"
        )

        self.assertEqual(facility_response.status_code, status.HTTP_200_OK)
        self.assertEqual(facility_response.data["results"][0]["name"], self.facility.name)
        self.assertEqual(category_response.status_code, status.HTTP_200_OK)
        self.assertEqual(category_response.data["results"][0]["name"], "Test pain relief")
        self.assertEqual(listing_response.status_code, status.HTTP_200_OK)
        self.assertEqual(listing_response.data["results"][0]["medicine"]["name"], "Test paracetamol")

    def test_medicine_detail_and_search_include_strength_and_stock(self):
        search_response = self.client.get(
            "/api/v1/catalog/medicines/?search=500 mg"
        )
        detail_response = self.client.get(
            f"/api/v1/catalog/medicines/{self.listing.medicine_id}/"
        )

        self.assertEqual(search_response.status_code, status.HTTP_200_OK)
        self.assertEqual(search_response.data["results"][0]["id"], self.listing.medicine_id)
        self.assertTrue(search_response.data["results"][0]["in_stock"])
        self.assertEqual(detail_response.status_code, status.HTTP_200_OK)

    def test_inactive_and_empty_stock_are_not_listed(self):
        self.listing.stock_quantity = 0
        self.listing.save(update_fields=["stock_quantity"])

        response = self.client.get(
            f"/api/v1/catalog/facilities/{self.facility.pk}/medicines/"
        )

        self.assertEqual(response.status_code, status.HTTP_200_OK)
        self.assertEqual(response.data["results"], [])

    def test_customer_can_create_and_read_order_and_stock_is_updated(self):
        self.client.force_authenticate(self.user)
        response = self.client.post(
            "/api/v1/orders/",
            {
                "facility_id": self.facility.pk,
                "items": [{"listing_id": self.listing.pk, "quantity": 2}],
                "delivery_address": "1 Test Road",
                "delivery_town": "Nairobi",
                "delivery_county": "Nairobi",
                "delivery_phone": "+254700000002",
            },
            format="json",
        )

        self.assertEqual(response.status_code, status.HTTP_201_CREATED, response.data)
        self.assertEqual(response.data["facility_name"], self.facility.name)
        self.assertEqual(len(response.data["items"]), 1)
        self.assertEqual(response.data["subtotal"], "250.00")
        self.listing.refresh_from_db()
        self.assertEqual(self.listing.stock_quantity, 8)

        list_response = self.client.get("/api/v1/orders/")
        self.assertEqual(list_response.status_code, status.HTTP_200_OK)
        self.assertEqual(list_response.data["results"][0]["id"], response.data["id"])
