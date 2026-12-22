import hashlib
import secrets
from datetime import timedelta
from pathlib import Path

from django.conf import settings
from django.core.files.storage import FileSystemStorage
from django.core.validators import FileExtensionValidator, MinValueValidator
from django.db import models
from django.utils import timezone
from django.utils.deconstruct import deconstructible


@deconstructible
class PrivatePharmacyStorage(FileSystemStorage):
    def __init__(self):
        super().__init__(location=Path(settings.BASE_DIR) / "private_uploads", base_url=None)


def application_document_path(instance, filename):
    extension = Path(filename).suffix.lower()
    return f"pharmacy-applications/{instance.applicant_id}/{secrets.token_hex(16)}{extension}"


def default_invitation_expiry():
    return timezone.now() + timedelta(days=7)


class PharmacyApplication(models.Model):
    class Status(models.TextChoices):
        DRAFT = "DRAFT", "Draft"
        SUBMITTED = "SUBMITTED", "Submitted"
        UNDER_REVIEW = "UNDER_REVIEW", "Under review"
        APPROVED = "APPROVED", "Approved"
        REJECTED = "REJECTED", "Rejected"

    applicant = models.ForeignKey(
        settings.AUTH_USER_MODEL,
        on_delete=models.PROTECT,
        related_name="pharmacy_applications",
    )
    proposed_name = models.CharField(max_length=180)
    business_registration_number = models.CharField(max_length=100, unique=True)
    pharmacy_license_number = models.CharField(max_length=100, unique=True)
    contact_person = models.CharField(max_length=180)
    phone = models.CharField(max_length=30)
    email = models.EmailField()
    address = models.CharField(max_length=255)
    town = models.CharField(max_length=100)
    county = models.CharField(max_length=100)
    description = models.TextField(blank=True)
    supporting_document = models.FileField(
        upload_to=application_document_path,
        storage=PrivatePharmacyStorage(),
        validators=[FileExtensionValidator(["pdf", "jpg", "jpeg", "png"])],
        blank=True,
    )
    status = models.CharField(
        max_length=20,
        choices=Status.choices,
        default=Status.DRAFT,
        db_index=True,
    )
    submitted_at = models.DateTimeField(null=True, blank=True)
    review_note = models.TextField(blank=True)
    reviewed_by = models.ForeignKey(
        settings.AUTH_USER_MODEL,
        on_delete=models.SET_NULL,
        null=True,
        blank=True,
        related_name="reviewed_pharmacy_applications",
    )
    reviewed_at = models.DateTimeField(null=True, blank=True)
    facility = models.OneToOneField(
        "facilities.Facility",
        on_delete=models.PROTECT,
        null=True,
        blank=True,
        related_name="source_application",
    )
    created_at = models.DateTimeField(auto_now_add=True)
    updated_at = models.DateTimeField(auto_now=True)

    class Meta:
        ordering = ["-created_at"]
        indexes = [models.Index(fields=["applicant", "status"])]

    def __str__(self):
        return f"{self.proposed_name} ({self.status})"


class FacilityStaff(models.Model):
    class Role(models.TextChoices):
        OWNER = "OWNER", "Owner"
        PHARMACY_MANAGER = "PHARMACY_MANAGER", "Pharmacy manager"
        PHARMACIST = "PHARMACIST", "Pharmacist"
        INVENTORY_CLERK = "INVENTORY_CLERK", "Inventory clerk"

    facility = models.ForeignKey(
        "facilities.Facility",
        on_delete=models.CASCADE,
        related_name="staff_memberships",
    )
    user = models.ForeignKey(
        settings.AUTH_USER_MODEL,
        on_delete=models.PROTECT,
        related_name="pharmacy_memberships",
    )
    staff_role = models.CharField(max_length=30, choices=Role.choices)
    is_active = models.BooleanField(default=True, db_index=True)
    invited_by = models.ForeignKey(
        settings.AUTH_USER_MODEL,
        on_delete=models.SET_NULL,
        null=True,
        blank=True,
        related_name="pharmacy_staff_invites_sent",
    )
    joined_at = models.DateTimeField(default=timezone.now)
    created_at = models.DateTimeField(auto_now_add=True)
    updated_at = models.DateTimeField(auto_now=True)

    class Meta:
        constraints = [
            models.UniqueConstraint(
                fields=["facility", "user"], name="unique_facility_staff_user"
            )
        ]
        indexes = [models.Index(fields=["facility", "staff_role", "is_active"])]

    def __str__(self):
        return f"{self.user} — {self.facility} ({self.staff_role})"


class StaffInvitation(models.Model):
    class Status(models.TextChoices):
        PENDING = "PENDING", "Pending"
        ACCEPTED = "ACCEPTED", "Accepted"
        REVOKED = "REVOKED", "Revoked"
        EXPIRED = "EXPIRED", "Expired"

    facility = models.ForeignKey(
        "facilities.Facility",
        on_delete=models.CASCADE,
        related_name="staff_invitations",
    )
    email = models.EmailField()
    staff_role = models.CharField(max_length=30, choices=FacilityStaff.Role.choices)
    token_hash = models.CharField(max_length=64, unique=True)
    invited_by = models.ForeignKey(
        settings.AUTH_USER_MODEL,
        on_delete=models.PROTECT,
        related_name="staff_invitations_sent",
    )
    accepted_by = models.ForeignKey(
        settings.AUTH_USER_MODEL,
        on_delete=models.SET_NULL,
        null=True,
        blank=True,
        related_name="staff_invitations_accepted",
    )
    status = models.CharField(
        max_length=12,
        choices=Status.choices,
        default=Status.PENDING,
        db_index=True,
    )
    expires_at = models.DateTimeField(default=default_invitation_expiry)
    accepted_at = models.DateTimeField(null=True, blank=True)
    created_at = models.DateTimeField(auto_now_add=True)

    class Meta:
        constraints = [
            models.UniqueConstraint(
                fields=["facility", "email"],
                condition=models.Q(status="PENDING"),
                name="one_pending_staff_invite_per_email_facility",
            )
        ]

    @staticmethod
    def digest(token):
        return hashlib.sha256(token.encode("utf-8")).hexdigest()

    @staticmethod
    def new_token():
        return secrets.token_urlsafe(32)

    def __str__(self):
        return f"{self.email} invited to {self.facility}"


class InventoryMovement(models.Model):
    class Type(models.TextChoices):
        STOCK_RECEIVED = "STOCK_RECEIVED", "Stock received"
        STOCK_SOLD = "STOCK_SOLD", "Stock sold"
        STOCK_ADJUSTMENT_INCREASE = "STOCK_ADJUSTMENT_INCREASE", "Stock adjustment increase"
        STOCK_ADJUSTMENT_DECREASE = "STOCK_ADJUSTMENT_DECREASE", "Stock adjustment decrease"
        STOCK_RETURNED = "STOCK_RETURNED", "Stock returned"
        STOCK_CORRECTION = "STOCK_CORRECTION", "Stock correction"

    facility = models.ForeignKey(
        "facilities.Facility", on_delete=models.PROTECT, related_name="inventory_movements"
    )
    listing = models.ForeignKey(
        "catalog.FacilityMedicine", on_delete=models.PROTECT, related_name="movements"
    )
    movement_type = models.CharField(max_length=32, choices=Type.choices, db_index=True)
    quantity = models.PositiveIntegerField(validators=[MinValueValidator(1)])
    previous_quantity = models.PositiveIntegerField()
    new_quantity = models.PositiveIntegerField()
    reason = models.CharField(max_length=255)
    reference = models.CharField(max_length=100, blank=True)
    performed_by = models.ForeignKey(
        settings.AUTH_USER_MODEL,
        on_delete=models.PROTECT,
        related_name="inventory_movements_performed",
    )
    created_at = models.DateTimeField(auto_now_add=True, db_index=True)

    class Meta:
        ordering = ["-created_at"]
        indexes = [models.Index(fields=["facility", "created_at"])]
        constraints = [
            models.CheckConstraint(condition=models.Q(quantity__gt=0), name="inventory_movement_quantity_positive"),
            models.CheckConstraint(condition=models.Q(new_quantity__gte=0), name="inventory_movement_stock_nonnegative"),
        ]


class Notification(models.Model):
    recipient = models.ForeignKey(
        settings.AUTH_USER_MODEL, on_delete=models.CASCADE, related_name="notifications"
    )
    facility = models.ForeignKey(
        "facilities.Facility", on_delete=models.SET_NULL, null=True, blank=True
    )
    notification_type = models.CharField(max_length=50, db_index=True)
    title = models.CharField(max_length=160)
    message = models.TextField()
    related_object_type = models.CharField(max_length=50, blank=True)
    related_object_id = models.PositiveIntegerField(null=True, blank=True)
    is_read = models.BooleanField(default=False, db_index=True)
    read_at = models.DateTimeField(null=True, blank=True)
    created_at = models.DateTimeField(auto_now_add=True, db_index=True)

    class Meta:
        ordering = ["-created_at"]
        indexes = [models.Index(fields=["recipient", "is_read", "created_at"])]


class AuditLog(models.Model):
    facility = models.ForeignKey(
        "facilities.Facility", on_delete=models.PROTECT, null=True, blank=True
    )
    actor = models.ForeignKey(
        settings.AUTH_USER_MODEL,
        on_delete=models.PROTECT,
        related_name="pharmacy_audit_events",
    )
    action = models.CharField(max_length=80, db_index=True)
    object_type = models.CharField(max_length=80)
    object_id = models.PositiveIntegerField(null=True, blank=True)
    details = models.JSONField(default=dict, blank=True)
    created_at = models.DateTimeField(auto_now_add=True, db_index=True)

    class Meta:
        ordering = ["-created_at"]
        indexes = [models.Index(fields=["facility", "created_at"])]

    def save(self, *args, **kwargs):
        if self.pk:
            raise ValueError("Audit records are immutable.")
        return super().save(*args, **kwargs)

    def delete(self, *args, **kwargs):
        raise ValueError("Audit records are immutable.")
