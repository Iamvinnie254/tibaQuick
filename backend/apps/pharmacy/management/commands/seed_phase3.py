from decimal import Decimal

from django.conf import settings
from django.contrib.auth import get_user_model
from django.core.management.base import BaseCommand, CommandError
from django.core.files.uploadedfile import SimpleUploadedFile
from django.db import transaction
from django.utils import timezone

from apps.catalog.models import FacilityMedicine, Medicine, MedicineCategory
from apps.facilities.models import Facility
from apps.orders.models import Order, OrderItem, Prescription
from apps.pharmacy.models import FacilityStaff, InventoryMovement, Notification, PharmacyApplication
from apps.pharmacy.services import audit, change_stock, operational_order_transition
from apps.users.models import UserProfile


class Command(BaseCommand):
    help = "Create idempotent, fictional pharmacy operations data for development."

    @transaction.atomic
    def handle(self, *args, **options):
        if not settings.DEBUG:
            raise CommandError("seed_phase3 is development-only and requires DEBUG=True.")

        User = get_user_model()
        accounts = (
            ("phase3-owner@example.test", "demo-owner", FacilityStaff.Role.OWNER),
            ("phase3-owner-north@example.test", "demo-owner-north", FacilityStaff.Role.OWNER),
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
            if role == FacilityStaff.Role.OWNER and username == "demo-owner-north":
                users["NORTH_OWNER"] = user
            else:
                users[role] = user

        north_owner = User.objects.get(email="phase3-owner-north@example.test")
        if not north_owner.has_usable_password():
            north_owner.set_password(password)
            north_owner.save(update_fields=["password"])
        UserProfile.objects.get_or_create(user=north_owner, defaults={"role": UserProfile.Role.PHARMACY_ADMIN})
        users["NORTH_OWNER"] = north_owner

        platform_admin, created = User.objects.get_or_create(
            email="phase3-platform@example.test",
            defaults={"username": "demo-platform", "is_active": True, "is_staff": True},
        )
        if created:
            platform_admin.set_password(password)
            platform_admin.save(update_fields=["password"])
        UserProfile.objects.update_or_create(user=platform_admin, defaults={"role": UserProfile.Role.PLATFORM_ADMIN})

        category, _ = MedicineCategory.objects.get_or_create(
            name="Phase 3 Demo Medicines",
            defaults={"description": "Fictional products for local pharmacy operations testing."},
        )
        demo_medicines = []
        for index, (name, strength, form, requires_prescription) in enumerate((
            ("Paracetamol Phase 3 Demo", "500 mg", "Tablet", False),
            ("Ibuprofen Phase 3 Demo", "200 mg", "Tablet", False),
            ("Amoxicillin Phase 3 Demo", "500 mg", "Capsule", True),
            ("Cetirizine Phase 3 Demo", "10 mg", "Tablet", False),
            ("Vitamin C Phase 3 Demo", "500 mg", "Tablet", False),
            ("Antacid Phase 3 Demo", "Assorted", "Tablet", False),
            ("Saline Spray Phase 3 Demo", "30 ml", "Spray", False),
            ("ORS Phase 3 Demo", "20.5 g", "Sachet", False),
        )):
            medicine, _ = Medicine.objects.get_or_create(
                name=name,
                defaults={
                    "generic_name": name.replace(" Phase 3 Demo", ""),
                    "category": category,
                    "strength": strength,
                    "dosage_form": form,
                    "description": "DEMO ONLY product for development workflow testing.",
                    "requires_prescription": requires_prescription,
                    "is_active": True,
                },
            )
            demo_medicines.append(medicine)

        # Seed legacy Phase 2 pharmacy stock into the movement ledger once as an opening balance.
        for listing in FacilityMedicine.objects.filter(
            facility__facility_type=Facility.FacilityType.PHARMACY,
            stock_quantity__gt=0,
        ).select_related("facility", "medicine"):
            if not listing.movements.exists():
                InventoryMovement.objects.create(
                    facility=listing.facility,
                    listing=listing,
                    movement_type=InventoryMovement.Type.STOCK_RECEIVED,
                    quantity=listing.stock_quantity,
                    previous_quantity=0,
                    new_quantity=listing.stock_quantity,
                    reason="Opening balance recorded by the Phase 3 development seed",
                    reference=f"PH3-SEED-BASELINE-{listing.pk}",
                    performed_by=listing.facility.owner or users[FacilityStaff.Role.OWNER],
                )
                audit(
                    listing.facility.owner or users[FacilityStaff.Role.OWNER],
                    "inventory.opening_balance_imported",
                    "FacilityMedicine",
                    listing.pk,
                    listing.facility,
                    {"previous_quantity": 0, "new_quantity": listing.stock_quantity, "movement_reference": f"PH3-SEED-BASELINE-{listing.pk}"},
                )
                if listing.updated_by_id is None:
                    listing.updated_by = listing.facility.owner or users[FacilityStaff.Role.OWNER]
                    listing.save(update_fields=["updated_by", "updated_at"])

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
        second_facility, _ = Facility.objects.update_or_create(
            slug="phase3-demo-pharmacy-north",
            defaults={
                "name": "TibaQuick Phase 3 Demo Pharmacy North",
                "facility_type": Facility.FacilityType.PHARMACY,
                "license_number": "DEMO-PH3-NORTH-LICENSE",
                "description": "DEMO ONLY: second fictional pharmacy for multi-facility testing.",
                "phone_number": "+254700000001",
                "email": "phase3-demo-north@example.test",
                "address": "Demo North Road",
                "town": "Thika",
                "county": "Kiambu",
                "owner": north_owner,
                "is_active": True,
                "is_verified": True,
            },
        )
        for active_facility, owner in ((facility, users[FacilityStaff.Role.OWNER]), (second_facility, north_owner)):
            FacilityStaff.objects.update_or_create(
                facility=active_facility, user=owner,
                defaults={"staff_role": FacilityStaff.Role.OWNER, "is_active": True},
            )
        for active_facility in (facility, second_facility):
            for _, _, role in accounts:
                if role == FacilityStaff.Role.OWNER:
                    continue
                FacilityStaff.objects.update_or_create(
                    facility=active_facility,
                    user=users[role],
                    defaults={"staff_role": role, "is_active": True},
                )

        for active_facility, owner in ((facility, users[FacilityStaff.Role.OWNER]), (second_facility, north_owner)):
            for index, medicine in enumerate(demo_medicines):
                opening = 0 if index == 1 else 2 if index == 0 else 20
                listing, created = FacilityMedicine.objects.get_or_create(
                    facility=active_facility,
                    medicine=medicine,
                    defaults={
                        "price": Decimal("250.00"),
                        "stock_quantity": 0,
                        "reorder_level": 5,
                        "sku": f"DEMO-{active_facility.pk}-{medicine.pk}",
                        "is_available": bool(opening),
                        "updated_by": owner,
                    },
                )
                if created and opening:
                    change_stock(
                        listing_id=listing.pk, actor=owner,
                        movement_type=InventoryMovement.Type.STOCK_RECEIVED,
                        quantity=opening, reason="Opening stock from Phase 3 demo seed",
                        reference=f"PH3-SEED-OPEN-{active_facility.pk}-{medicine.pk}",
                    )
                elif active_facility == facility and index < 2:
                    target = 0 if index == 1 else 2
                    reference = f"PH3-SEED-STOCK-{index}"
                    if listing.stock_quantity != target and not InventoryMovement.objects.filter(listing=listing, reference=reference).exists():
                        change_stock(
                            listing_id=listing.pk, actor=owner,
                            movement_type=InventoryMovement.Type.STOCK_CORRECTION,
                            quantity=1, target_quantity=target,
                            reason="Create a low or out-of-stock demo scenario", reference=reference,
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
        application.submitted_at = application.submitted_at or application.created_at
        application.save(update_fields=["submitted_at"])
        PharmacyApplication.objects.get_or_create(
            business_registration_number="DEMO-PH3-APPROVED-BUSINESS",
            defaults={
                "applicant": north_owner,
                "proposed_name": "Approved North Demo Pharmacy",
                "pharmacy_license_number": "DEMO-PH3-APPROVED-LICENSE",
                "contact_person": "Demo North Owner", "phone": "+254700000001",
                "email": north_owner.email, "address": "Demo North Road", "town": "Thika", "county": "Kiambu",
                "status": PharmacyApplication.Status.APPROVED, "submitted_at": timezone.now(),
                "reviewed_by": platform_admin, "reviewed_at": timezone.now(), "facility": second_facility,
            },
        )

        customer, created = User.objects.get_or_create(
            email="phase3-customer@example.test",
            defaults={"username": "phase3-customer", "is_active": True},
        )
        if created:
            customer.set_password(password)
            customer.save(update_fields=["password"])
        UserProfile.objects.get_or_create(user=customer, defaults={"role": UserProfile.Role.CUSTOMER})

        for filename, prescription_status in (("phase3-demo-pending-prescription.pdf", Prescription.Status.PENDING), ("phase3-demo-approved-prescription.pdf", Prescription.Status.APPROVED)):
            if not Prescription.objects.filter(user=customer, facility=second_facility, original_filename=filename).exists():
                Prescription.objects.create(
                    user=customer,
                    facility=second_facility,
                    file=SimpleUploadedFile(filename, b"%PDF-1.4\nTibaQuick demo prescription\n%%EOF", content_type="application/pdf"),
                    original_filename=filename,
                    notes="DEMO ONLY prescription record.",
                    status=prescription_status,
                    reviewed_by=users[FacilityStaff.Role.PHARMACIST] if prescription_status == Prescription.Status.APPROVED else None,
                    review_note="Demo approval" if prescription_status == Prescription.Status.APPROVED else "",
                    reviewed_at=timezone.now() if prescription_status == Prescription.Status.APPROVED else None,
                )

        order_listing = FacilityMedicine.objects.filter(facility=second_facility, stock_quantity__gt=7).select_related("medicine").first()
        if order_listing:
            order_targets = (
                ("PENDING", Order.Status.PENDING), ("ACCEPTED", Order.Status.ACCEPTED),
                ("PREPARING", Order.Status.PREPARING), ("READY", Order.Status.READY_FOR_DISPATCH),
                ("DELIVERED", Order.Status.DELIVERED), ("REJECTED", Order.Status.REJECTED),
                ("CANCELLED", Order.Status.CANCELLED),
            )
            for tag, target in order_targets:
                number = f"PH3-DEMO-{tag}-001"
                order, created = Order.objects.get_or_create(
                    order_number=number,
                    defaults={
                        "user": customer, "facility": second_facility,
                        "delivery_address": "Demo Delivery Road", "delivery_town": "Thika",
                        "delivery_county": "Kiambu", "delivery_phone": "+254700000002",
                        "subtotal": order_listing.price, "delivery_fee": Decimal("0.00"), "total": order_listing.price,
                        "payment_status": Order.PaymentStatus.PAID if target == Order.Status.DELIVERED else Order.PaymentStatus.UNPAID,
                        "status": Order.Status.PENDING,
                    },
                )
                if not created:
                    continue
                item = OrderItem.objects.create(
                    order=order, listing=order_listing, medicine_name=order_listing.medicine.name,
                    medicine_strength=order_listing.medicine.strength, unit_price=order_listing.price,
                    quantity=1, line_total=order_listing.price,
                )
                change_stock(
                    listing_id=order_listing.pk, actor=customer, movement_type=InventoryMovement.Type.STOCK_SOLD,
                    quantity=1, reason=f"Reserved for demo order {number}", reference=number,
                )
                transitions = {
                    Order.Status.ACCEPTED: [Order.Status.ACCEPTED],
                    Order.Status.PREPARING: [Order.Status.ACCEPTED, Order.Status.PREPARING],
                    Order.Status.READY_FOR_DISPATCH: [Order.Status.ACCEPTED, Order.Status.PREPARING, Order.Status.READY_FOR_DISPATCH],
                    Order.Status.DELIVERED: [Order.Status.ACCEPTED, Order.Status.PREPARING, Order.Status.READY_FOR_DISPATCH, Order.Status.OUT_FOR_DELIVERY, Order.Status.DELIVERED],
                    Order.Status.REJECTED: [Order.Status.REJECTED],
                    Order.Status.CANCELLED: [Order.Status.CANCELLED],
                }.get(target, [])
                for next_status in transitions:
                    operational_order_transition(
                        order, users[FacilityStaff.Role.OWNER], next_status,
                        "Demo rejection reason" if next_status == Order.Status.REJECTED else "Demo cancellation" if next_status == Order.Status.CANCELLED else "",
                    )
                order.refresh_from_db()
        Notification.objects.get_or_create(
            recipient=users[FacilityStaff.Role.OWNER],
            facility=facility,
            notification_type="PHASE3_DEMO_READY",
            title="Demo pharmacy workspace ready",
            defaults={"message": "Use the Phase 3 demo accounts to explore pharmacy operations."},
        )
        self.stdout.write(self.style.SUCCESS(
            "Phase 3 seed complete: two demo pharmacies, role accounts, stock states, "
            "orders, prescription, applications and audit activity. Dev-only password: "
            "DemoOnly-Phase3-ChangeMe!; pending application id: %s; pharmacy ids: %s, %s."
            % (application.pk, facility.pk, second_facility.pk)
        ))
