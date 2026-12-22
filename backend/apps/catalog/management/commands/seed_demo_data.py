from decimal import Decimal
import os

from django.contrib.auth import get_user_model
from django.conf import settings
from django.core.management.base import CommandError
from django.core.management.base import BaseCommand
from django.db import transaction

from apps.facilities.models import Facility
from apps.users.models import UserProfile
from apps.catalog.models import FacilityMedicine, Medicine, MedicineCategory


class Command(BaseCommand):
    help = "Create repeatable development data for facility, catalogue and order flows."

    @transaction.atomic
    def handle(self, *args, **options):
        if not settings.DEBUG:
            raise CommandError("Demo data seeding is only allowed when DEBUG=True.")
        User = get_user_model()
        username = os.getenv("DEMO_CUSTOMER_USERNAME", "demo.customer")
        customer_email = os.getenv("DEMO_CUSTOMER_EMAIL", "demo.customer@example.test")
        password = os.getenv("DEMO_CUSTOMER_PASSWORD", "TibaQuickDemo123!")
        customer, created = User.objects.get_or_create(
            username=username,
            defaults={
                "email": customer_email,
                "first_name": "Demo",
                "last_name": "Customer",
            },
        )
        if created:
            customer.set_password(password)
            customer.save(update_fields=["password"])
        UserProfile.objects.get_or_create(
            user=customer,
            defaults={"role": UserProfile.Role.CUSTOMER},
        )

        facility_specs = [
            (
                "tibaquick-demo-pharmacy",
                "TibaQuick Demo Pharmacy",
                Facility.FacilityType.PHARMACY,
                "Demo House, Kenyatta Avenue",
                "+254700000001",
                "pharmacy@example.test",
            ),
            (
                "tibaquick-demo-hospital",
                "TibaQuick Demo Hospital",
                Facility.FacilityType.HOSPITAL,
                "Demo Road, Upper Hill",
                "+254700000002",
                "hospital@example.test",
            ),
            (
                "tibaquick-demo-clinic",
                "TibaQuick Demo Clinic",
                Facility.FacilityType.CLINIC,
                "Demo Lane, Westlands",
                "+254700000003",
                "clinic@example.test",
            ),
        ]
        demo_facilities = {}
        for slug, name, facility_type, address, phone, facility_email in facility_specs:
            demo_facilities[facility_type], _ = Facility.objects.update_or_create(
                slug=slug,
                defaults={
                    "name": name,
                    "facility_type": facility_type,
                    "description": f"Demo {facility_type.lower()} for testing.",
                    "phone_number": phone,
                    "email": facility_email,
                    "address": address,
                    "town": "Nairobi",
                    "county": "Nairobi",
                    "latitude": Decimal("-1.2863890"),
                    "longitude": Decimal("36.8172230"),
                    "operating_hours": "Every day, 08:00–20:00",
                    "is_active": True,
                    "is_verified": False,
                },
            )

        facility = demo_facilities[Facility.FacilityType.PHARMACY]

        products = [
            {
                "category": "Pain relief",
                "medicine": "Paracetamol 500 mg",
                "generic_name": "Paracetamol",
                "brand_name": "Generic",
                "strength": "500 mg",
                "dosage_form": "Tablet",
                "requires_prescription": False,
                "price": "120.00",
                "stock": 100,
            },
            {
                "category": "Allergy relief",
                "medicine": "Cetirizine 10 mg",
                "generic_name": "Cetirizine",
                "brand_name": "Generic",
                "strength": "10 mg",
                "dosage_form": "Tablet",
                "requires_prescription": False,
                "price": "250.00",
                "stock": 60,
            },
            {
                "category": "Antibiotics",
                "medicine": "Amoxicillin 500 mg",
                "generic_name": "Amoxicillin",
                "brand_name": "Generic",
                "strength": "500 mg",
                "dosage_form": "Capsule",
                "requires_prescription": True,
                "price": "480.00",
                "stock": 40,
            },
        ]

        for product in products:
            category, _ = MedicineCategory.objects.update_or_create(
                name=product["category"],
                defaults={"is_active": True},
            )
            medicine, _ = Medicine.objects.update_or_create(
                name=product["medicine"],
                defaults={
                    "generic_name": product["generic_name"],
                    "brand_name": product["brand_name"],
                    "category": category,
                    "strength": product["strength"],
                    "dosage_form": product["dosage_form"],
                    "requires_prescription": product["requires_prescription"],
                    "is_active": True,
                },
            )
            FacilityMedicine.objects.update_or_create(
                facility=facility,
                medicine=medicine,
                defaults={
                    "price": Decimal(product["price"]),
                    "stock_quantity": product["stock"],
                    "is_available": True,
                },
            )

        self.stdout.write(
            self.style.SUCCESS(
                "Demo data is ready: 1 pharmacy, 1 hospital, 1 clinic, "
                "3 medicine listings, "
                f"and {customer_email} (development-only credentials are environment-configured)."
            )
        )
