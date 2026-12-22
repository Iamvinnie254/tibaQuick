from rest_framework import status
from rest_framework.test import APITestCase

from .models import Facility


class FacilityDiscoveryTests(APITestCase):
    def setUp(self):
        self.visible = Facility.objects.create(
            name="Verified Demo Pharmacy",
            facility_type=Facility.FacilityType.PHARMACY,
            address="1 Demo Road",
            town="Juja",
            county="Kiambu",
            is_active=True,
            is_verified=True,
            is_open=True,
        )
        self.unverified = Facility.objects.create(
            name="Unverified Demo Clinic",
            facility_type=Facility.FacilityType.CLINIC,
            address="2 Demo Road",
            town="Thika",
            county="Kiambu",
            is_active=True,
            is_verified=False,
        )
        self.inactive = Facility.objects.create(
            name="Inactive Demo Hospital",
            facility_type=Facility.FacilityType.HOSPITAL,
            address="3 Demo Road",
            town="Juja",
            county="Kiambu",
            is_active=False,
            is_verified=True,
        )

    def test_public_list_exposes_only_active_verified_facilities(self):
        response = self.client.get("/api/v1/facilities/")

        self.assertEqual(response.status_code, status.HTTP_200_OK)
        self.assertEqual([row["id"] for row in response.data["results"]], [self.visible.id])
        self.assertTrue(response.data["results"][0]["is_open"])

    def test_public_detail_hides_unverified_facilities(self):
        response = self.client.get(f"/api/v1/facilities/{self.unverified.id}/")

        self.assertEqual(response.status_code, status.HTTP_404_NOT_FOUND)

    def test_type_search_and_location_filters_work(self):
        response = self.client.get(
            "/api/v1/facilities/?type=pharmacy&search=verified&town=Juja"
        )

        self.assertEqual(response.status_code, status.HTTP_200_OK)
        self.assertEqual([row["id"] for row in response.data["results"]], [self.visible.id])

    def test_public_facility_collection_is_paginated(self):
        for index in range(21):
            Facility.objects.create(
                name=f"Verified Pharmacy {index}",
                facility_type=Facility.FacilityType.PHARMACY,
                address="Demo Road",
                town="Juja",
                county="Kiambu",
                is_active=True,
                is_verified=True,
            )

        response = self.client.get("/api/v1/facilities/?page_size=5&page=2")

        self.assertEqual(response.status_code, status.HTTP_200_OK)
        self.assertEqual(response.data["count"], 22)
        self.assertEqual(len(response.data["results"]), 5)
        self.assertIsNotNone(response.data["next"])
