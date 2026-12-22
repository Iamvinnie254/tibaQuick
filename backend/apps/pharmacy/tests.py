from datetime import timedelta

from django.contrib.auth import get_user_model
from django.test import TestCase
from django.utils import timezone
from rest_framework.test import APIClient
from django.core.files.uploadedfile import SimpleUploadedFile

from apps.catalog.models import FacilityMedicine, Medicine, MedicineCategory
from apps.facilities.models import Facility
from apps.pharmacy.models import AuditLog, FacilityStaff, InventoryMovement, Notification, PharmacyApplication, StaffInvitation
from apps.orders.models import Order, OrderItem, Prescription
from apps.users.models import UserProfile


class PharmacyOperationsTests(TestCase):
    def setUp(self):
        User = get_user_model()
        self.owner = User.objects.create_user(username="owner", email="owner@example.test", password="secret")
        self.clerk = User.objects.create_user(username="clerk", email="clerk@example.test", password="secret")
        self.customer = User.objects.create_user(username="customer", email="customer@example.test", password="secret")
        self.pharmacy = Facility.objects.create(
            name="Test Pharmacy", facility_type=Facility.FacilityType.PHARMACY,
            address="Test Road", town="Juja", county="Kiambu", owner=self.owner,
            is_active=True, is_verified=True,
        )
        FacilityStaff.objects.create(facility=self.pharmacy, user=self.owner, staff_role=FacilityStaff.Role.OWNER)
        self.clerk_membership = FacilityStaff.objects.create(
            facility=self.pharmacy, user=self.clerk, staff_role=FacilityStaff.Role.INVENTORY_CLERK
        )
        category = MedicineCategory.objects.create(name="Test category")
        medicine = Medicine.objects.create(name="Test medicine", category=category)
        self.listing = FacilityMedicine.objects.create(
            facility=self.pharmacy, medicine=medicine, price="100.00", stock_quantity=10,
            reorder_level=3,
        )
        self.client = APIClient()

    def test_stock_change_is_audited_and_prevents_negative_stock(self):
        self.client.force_authenticate(self.clerk)
        response = self.client.post(
            f"/api/v1/pharmacy/inventory/{self.listing.pk}/adjust-stock/",
            {"movement_type": "STOCK_RECEIVED", "quantity": 5, "reason": "Supplier delivery"},
        )
        self.assertEqual(response.status_code, 200)
        self.listing.refresh_from_db()
        self.assertEqual(self.listing.stock_quantity, 15)
        self.assertEqual(InventoryMovement.objects.filter(listing=self.listing).count(), 1)
        self.assertTrue(AuditLog.objects.filter(action="inventory.stock_changed", facility=self.pharmacy).exists())
        response = self.client.post(
            f"/api/v1/pharmacy/inventory/{self.listing.pk}/adjust-stock/",
            {"movement_type": "STOCK_ADJUSTMENT_DECREASE", "quantity": 100, "reason": "Bad count"},
        )
        self.assertEqual(response.status_code, 400)
        self.listing.refresh_from_db()
        self.assertEqual(self.listing.stock_quantity, 15)

    def test_membership_scope_blocks_other_user(self):
        self.client.force_authenticate(self.customer)
        response = self.client.get(f"/api/v1/pharmacy/dashboard/?facility_id={self.pharmacy.pk}")
        self.assertEqual(response.status_code, 403)

    def test_invitation_is_single_use_and_email_bound(self):
        token = StaffInvitation.new_token()
        invitation = StaffInvitation.objects.create(
            facility=self.pharmacy, email=self.customer.email, staff_role=FacilityStaff.Role.PHARMACIST,
            token_hash=StaffInvitation.digest(token), invited_by=self.owner,
        )
        self.client.force_authenticate(self.customer)
        response = self.client.post(
            f"/api/v1/pharmacy/staff/invitations/{invitation.pk}/accept/", {"token": token}
        )
        self.assertEqual(response.status_code, 200)
        invitation.refresh_from_db()
        self.assertEqual(invitation.status, StaffInvitation.Status.ACCEPTED)
        second = self.client.post(
            f"/api/v1/pharmacy/staff/invitations/{invitation.pk}/accept/", {"token": token}
        )
        self.assertEqual(second.status_code, 400)

    def test_expired_invitation_is_persisted_as_expired(self):
        invitation = StaffInvitation.objects.create(
            facility=self.pharmacy, email=self.customer.email, staff_role=FacilityStaff.Role.PHARMACIST,
            token_hash=StaffInvitation.digest("expired-token"), invited_by=self.owner,
            expires_at=timezone.now() - timedelta(minutes=1),
        )
        self.client.force_authenticate(self.customer)
        response = self.client.post(
            f"/api/v1/pharmacy/staff/invitations/{invitation.pk}/accept/", {"token": "expired-token"}
        )
        self.assertEqual(response.status_code, 410)
        invitation.refresh_from_db()
        self.assertEqual(invitation.status, StaffInvitation.Status.EXPIRED)

    def test_only_platform_admin_can_approve_application(self):
        applicant = self.owner
        application = PharmacyApplication.objects.create(
            applicant=applicant, proposed_name="Pending Pharmacy", business_registration_number="BIZ-01",
            pharmacy_license_number="LIC-01", contact_person="Owner", phone="0700000000",
            email=applicant.email, address="Road", town="Juja", county="Kiambu",
            status=PharmacyApplication.Status.SUBMITTED,
        )
        self.client.force_authenticate(self.customer)
        response = self.client.post(f"/api/v1/pharmacy/applications/{application.pk}/approve/", {})
        self.assertEqual(response.status_code, 403)
        admin = get_user_model().objects.create_superuser(username="platform", email="admin@example.test", password="secret")
        self.client.force_authenticate(admin)
        response = self.client.post(f"/api/v1/pharmacy/applications/{application.pk}/approve/", {})
        self.assertEqual(response.status_code, 200)
        application.refresh_from_db()
        self.assertEqual(application.status, PharmacyApplication.Status.APPROVED)
        self.assertTrue(FacilityStaff.objects.filter(facility=application.facility, user=applicant, staff_role=FacilityStaff.Role.OWNER).exists())

    def test_application_submit_records_timestamp_and_requires_platform_review(self):
        application = PharmacyApplication.objects.create(
            applicant=self.owner, proposed_name="Draft Pharmacy", business_registration_number="BIZ-DRAFT",
            pharmacy_license_number="LIC-DRAFT", contact_person="Owner", phone="0700000000",
            email=self.owner.email, address="Road", town="Juja", county="Kiambu",
        )
        self.client.force_authenticate(self.owner)
        response = self.client.post(f"/api/v1/facilities/applications/{application.pk}/submit/", {}, format="json")
        self.assertEqual(response.status_code, 200)
        application.refresh_from_db()
        self.assertEqual(application.status, PharmacyApplication.Status.SUBMITTED)
        self.assertIsNotNone(application.submitted_at)

    def test_pharmacy_rejection_restores_reserved_stock_exactly_once(self):
        order = Order.objects.create(
            user=self.customer, facility=self.pharmacy, order_number="PHARMACY-REJECT-1",
            delivery_address="Road", delivery_town="Juja", delivery_county="Kiambu", delivery_phone="0700000000",
            subtotal="200.00", delivery_fee="0.00", total="200.00", status=Order.Status.PENDING,
        )
        OrderItem.objects.create(
            order=order, listing=self.listing, medicine_name=self.listing.medicine.name,
            unit_price="100.00", quantity=2, line_total="200.00",
        )
        self.listing.stock_quantity = 8
        self.listing.save(update_fields=["stock_quantity"])
        self.client.force_authenticate(self.owner)
        response = self.client.post(
            f"/api/v1/pharmacy/{self.pharmacy.pk}/orders/{order.pk}/reject/",
            {"reason": "Unable to fulfil"}, format="json",
        )
        self.assertEqual(response.status_code, 200, response.data)
        self.assertEqual(response.data["status"], Order.Status.REJECTED)
        self.listing.refresh_from_db()
        self.assertEqual(self.listing.stock_quantity, 10)
        second = self.client.post(
            f"/api/v1/pharmacy/{self.pharmacy.pk}/orders/{order.pk}/reject/",
            {"reason": "Repeated"}, format="json",
        )
        self.assertEqual(second.status_code, 400)
        self.listing.refresh_from_db()
        self.assertEqual(self.listing.stock_quantity, 10)

    def test_notifications_are_recipient_scoped_and_read_timestamp_is_written(self):
        own = Notification.objects.create(recipient=self.customer, notification_type="TEST", title="Mine", message="Mine")
        Notification.objects.create(recipient=self.owner, notification_type="TEST", title="Private", message="Private")
        self.client.force_authenticate(self.customer)
        response = self.client.get("/api/v1/notifications/")
        self.assertEqual(response.status_code, 200)
        self.assertEqual([row["id"] for row in response.data["results"]], [own.pk])
        marked = self.client.post(f"/api/v1/notifications/{own.pk}/read/")
        self.assertEqual(marked.status_code, 200)
        own.refresh_from_db()
        self.assertTrue(own.is_read)
        self.assertIsNotNone(own.read_at)

    def test_audit_records_cannot_be_changed_or_deleted(self):
        log = AuditLog.objects.create(actor=self.owner, facility=self.pharmacy, action="test", object_type="Facility")
        log.action = "changed"
        with self.assertRaises(ValueError):
            log.save()
        with self.assertRaises(ValueError):
            log.delete()

    def test_dashboard_has_facility_scoped_sales_and_stock_counts(self):
        self.client.force_authenticate(self.owner)
        response = self.client.get(f"/api/v1/pharmacy/dashboard/?facility_id={self.pharmacy.pk}&period=today")
        self.assertEqual(response.status_code, 200)
        self.assertEqual(response.data["facility_id"], self.pharmacy.pk)
        self.assertIn("cancelled", response.data["orders"])
        self.assertEqual(response.data["inventory"]["out_of_stock"], 0)

    def test_pharmacist_can_review_only_assigned_pharmacy_prescriptions(self):
        FacilityStaff.objects.filter(facility=self.pharmacy, user=self.clerk).update(staff_role=FacilityStaff.Role.PHARMACIST)
        prescription = Prescription.objects.create(
            user=self.customer,
            facility=self.pharmacy,
            file=SimpleUploadedFile("review.pdf", b"%PDF-1.4\nreview\n%%EOF", content_type="application/pdf"),
            original_filename="review.pdf",
        )
        self.client.force_authenticate(self.clerk)
        response = self.client.post(f"/api/v1/pharmacy/prescriptions/{prescription.pk}/approve/", {}, format="json")
        self.assertEqual(response.status_code, 200, response.data)
        prescription.refresh_from_db()
        self.assertEqual(prescription.status, Prescription.Status.APPROVED)
        self.assertTrue(Notification.objects.filter(recipient=self.customer, notification_type="PRESCRIPTION_APPROVED").exists())
