from decimal import Decimal

from django.conf import settings
from django.contrib.auth import get_user_model
from django.core.management import call_command
from django.core.management.base import BaseCommand, CommandError
from django.db import transaction

from apps.catalog.models import FacilityMedicine, Medicine, MedicineCategory
from apps.facilities.models import Facility


CATEGORIES = (
    "Pain Relief",
    "First Aid",
    "Vitamins and Supplements",
    "Allergy Relief",
    "Cold and Flu",
    "Digestive Health",
    "Personal Care",
)

MEDICINES = (
    ("Paracetamol", "500 mg", "Tablet", "Pain Relief", False, "120.00"),
    ("Ibuprofen", "200 mg", "Tablet", "Pain Relief", False, "180.00"),
    ("Diclofenac", "50 mg", "Tablet", "Pain Relief", True, "250.00"),
    ("Adhesive bandages", "Assorted", "Pack", "First Aid", False, "150.00"),
    ("Antiseptic solution", "100 ml", "Solution", "First Aid", False, "220.00"),
    ("Vitamin C", "500 mg", "Tablet", "Vitamins and Supplements", False, "300.00"),
    ("Multivitamin", "Adult", "Tablet", "Vitamins and Supplements", False, "450.00"),
    ("Cetirizine", "10 mg", "Tablet", "Allergy Relief", False, "250.00"),
    ("Loratadine", "10 mg", "Tablet", "Allergy Relief", False, "280.00"),
    ("Saline nasal spray", "30 ml", "Spray", "Cold and Flu", False, "350.00"),
    ("Cough lozenges", "Assorted", "Lozenge", "Cold and Flu", False, "180.00"),
    ("Amoxicillin", "500 mg", "Capsule", "Cold and Flu", True, "480.00"),
    ("Oral rehydration salts", "20.5 g", "Sachet", "Digestive Health", False, "80.00"),
    ("Antacid tablets", "Assorted", "Tablet", "Digestive Health", False, "160.00"),
    ("Hand sanitizer", "100 ml", "Gel", "Personal Care", False, "200.00"),
)

FACILITIES = (
    ("juja-demo-pharmacy", "Juja Demo Pharmacy", Facility.FacilityType.PHARMACY, "Juja", "Kiambu", "Demo Market Road, Juja"),
    ("thika-demo-pharmacy", "Thika Demo Pharmacy", Facility.FacilityType.PHARMACY, "Thika", "Kiambu", "Demo Kenyatta Avenue, Thika"),
    ("juja-community-demo-clinic", "Juja Community Demo Clinic", Facility.FacilityType.CLINIC, "Juja", "Kiambu", "Demo Community Lane, Juja"),
    ("thika-demo-hospital", "Thika Demo Hospital", Facility.FacilityType.HOSPITAL, "Thika", "Kiambu", "Demo Hospital Road, Thika"),
)


class Command(BaseCommand):
    help = "Create idempotent, clearly labelled Phase 2 development marketplace data."

    @transaction.atomic
    def handle(self, *args, **options):
        if not settings.DEBUG:
            raise CommandError("seed_phase2 is development-only and requires DEBUG=True.")

        call_command("seed_demo_data", verbosity=0)
        for name in CATEGORIES:
            MedicineCategory.objects.get_or_create(
                name=name,
                defaults={"description": "Development demonstration category."},
            )

        pharmacies = []
        for slug, name, facility_type, town, county, address in FACILITIES:
            facility, _ = Facility.objects.update_or_create(
                slug=slug,
                defaults={
                    "name": name,
                    "facility_type": facility_type,
                    "description": "DEMO ONLY: fictional facility for local testing; not a real provider.",
                    "phone_number": "+254700000000",
                    "email": f"{slug}@example.test",
                    "address": address,
                    "town": town,
                    "county": county,
                    "operating_hours": "Demo hours: 08:00–20:00",
                    "is_open": False,
                    "is_active": True,
                    "is_verified": False,
                },
            )
            if facility_type == Facility.FacilityType.PHARMACY:
                pharmacies.append(facility)

        medicines = []
        for name, strength, form, category_name, requires_rx, price in MEDICINES:
            category = MedicineCategory.objects.get(name=category_name)
            medicine, _ = Medicine.objects.update_or_create(
                name=f"{name} (DEMO)",
                defaults={
                    "generic_name": name,
                    "brand_name": "Demo generic",
                    "category": category,
                    "strength": strength,
                    "dosage_form": form,
                    "description": "Demonstration catalogue item; not a medical recommendation.",
                    "requires_prescription": requires_rx,
                    "is_active": True,
                },
            )
            medicines.append((medicine, Decimal(price)))

        for pharmacy in pharmacies:
            for medicine, price in medicines[:10]:
                FacilityMedicine.objects.update_or_create(
                    facility=pharmacy,
                    medicine=medicine,
                    defaults={
                        "price": price,
                        "stock_quantity": 50,
                        "is_available": True,
                    },
                )

        self.stdout.write(
            self.style.SUCCESS(
                "Phase 2 demo data is ready: 4 fictional unverified facilities, "
                "7 categories, 15 demo medicines, and 20 pharmacy listings."
            )
        )
