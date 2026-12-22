from datetime import timedelta

from django.contrib.auth import get_user_model
from django.test import TestCase
from django.utils import timezone
from rest_framework.test import APIClient

from apps.catalog.models import FacilityMedicine, Medicine, MedicineCategory
from apps.facilities.models import Facility
from apps.pharmacy.models import AuditLog, FacilityStaff, InventoryMovement, PharmacyApplication, StaffInvitation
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
