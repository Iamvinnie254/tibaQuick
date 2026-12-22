from decimal import Decimal

from django.conf import settings
from django.contrib.auth import get_user_model
from django.core.management import call_command
from django.core.management.base import BaseCommand, CommandError
from django.db import transaction

from apps.catalog.models import FacilityMedicine, Medicine
from apps.facilities.models import Facility
from apps.pharmacy.models import FacilityStaff, InventoryMovement, Notification, PharmacyApplication
from apps.pharmacy.services import change_stock
from apps.users.models import UserProfile


class Command(BaseCommand):
    help = "Create idempotent, fictional pharmacy operations data for development."

    @transaction.atomic
    def handle(self, *args, **options):
        if not settings.DEBUG:
            raise CommandError("seed_phase3 is development-only and requires DEBUG=True.")

        call_command("seed_phase2", verbosity=0)
        User = get_user_model()
        accounts = (
            ("phase3-owner@example.test", "demo-owner", FacilityStaff.Role.OWNER),
            ("phase3-manager@example.test", "demo-manager", FacilityStaff.Role.PHARMACY_MANAGER),
            ("phase3-pharmacist@example.test", "demo-pharmacist", FacilityStaff.Role.PHARMACIST),
            ("phase3-inventory@example.test", "demo-inventory", FacilityStaff.Role.INVENTORY_CLERK),
        )
        users = {}
        password = "DemoOnly-Phase3-ChangeMe!"
        for email, username, role in accounts:
            user, created = User.objects.get_or_create(
                email=email,
                defaults={"username": username, "is_active": True},
            )
            if created:
                user.set_password(password)
                user.save(update_fields=["password"])
            UserProfile.objects.get_or_create(user=user, defaults={"role": UserProfile.Role.PHARMACY_ADMIN})
            users[role] = user

        facility, _ = Facility.objects.update_or_create(
            slug="phase3-demo-pharmacy",
            defaults={
                "name": "TibaQuick Phase 3 Demo Pharmacy",
                "facility_type": Facility.FacilityType.PHARMACY,
                "license_number": "DEMO-PH3-LICENSE",
                "description": "DEMO ONLY: fictional pharmacy used to exercise operations features.",
                "phone_number": "+254700000000",
                "email": "phase3-demo-pharmacy@example.test",
                "address": "Demo Market Road",
                "town": "Juja",
                "county": "Kiambu",
                "owner": users[FacilityStaff.Role.OWNER],
                "is_active": True,
                "is_verified": True,
            },
        )
        for _, _, role in accounts:
            FacilityStaff.objects.update_or_create(
                facility=facility,
                user=users[role],
                defaults={"staff_role": role, "is_active": True},
            )

        for medicine in Medicine.objects.filter(is_active=True)[:8]:
            listing, created = FacilityMedicine.objects.get_or_create(
                facility=facility,
                medicine=medicine,
                defaults={
                    "price": Decimal("250.00"),
                    "stock_quantity": 0,
                    "reorder_level": 5,
                    "sku": f"DEMO-{medicine.pk}",
                    "is_available": True,
                    "updated_by": users[FacilityStaff.Role.OWNER],
                },
            )
            if created:
                change_stock(
                    listing_id=listing.pk,
                    actor=users[FacilityStaff.Role.OWNER],
                    movement_type=InventoryMovement.Type.STOCK_RECEIVED,
                    quantity=20,
                    reason="Opening stock from Phase 3 demo seed",
                    reference="PHASE3-DEMO-SEED",
                )

        application, _ = PharmacyApplication.objects.get_or_create(
            business_registration_number="DEMO-PH3-BUSINESS",
            defaults={
                "applicant": users[FacilityStaff.Role.OWNER],
                "proposed_name": "Pending Demo Pharmacy Application",
                "pharmacy_license_number": "DEMO-PH3-PENDING-LICENSE",
                "contact_person": "Demo Owner",
                "phone": "+254700000000",
                "email": "pending-phase3@example.test",
                "address": "Demo Road",
                "town": "Juja",
                "county": "Kiambu",
                "status": PharmacyApplication.Status.SUBMITTED,
            },
        )
        Notification.objects.get_or_create(
            recipient=users[FacilityStaff.Role.OWNER],
            facility=facility,
            notification_type="PHASE3_DEMO_READY",
            title="Demo pharmacy workspace ready",
            defaults={"message": "Use the Phase 3 demo accounts to explore pharmacy operations."},
        )
        self.stdout.write(self.style.SUCCESS(
            "Phase 3 seed complete. Demo logins use password DemoOnly-Phase3-ChangeMe! "
            "(development only); pending application id: %s; demo facility id: %s."
            % (application.pk, facility.pk)
        ))
