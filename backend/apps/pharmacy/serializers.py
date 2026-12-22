from decimal import Decimal

from django.contrib.auth import get_user_model
from rest_framework import serializers

from apps.catalog.models import FacilityMedicine, Medicine
from apps.facilities.models import Facility
from apps.orders.models import Order, Prescription

from .models import (
    AuditLog,
    FacilityStaff,
    InventoryMovement,
    Notification,
    PharmacyApplication,
    StaffInvitation,
)

User = get_user_model()


class PharmacyApplicationSerializer(serializers.ModelSerializer):
    applicant_email = serializers.EmailField(source="applicant.email", read_only=True)
    facility_id = serializers.IntegerField(source="facility.pk", read_only=True)
    supporting_document = serializers.FileField(write_only=True, required=False)

    class Meta:
        model = PharmacyApplication
        fields = [
            "id", "applicant_email", "proposed_name", "business_registration_number",
            "pharmacy_license_number", "contact_person", "phone", "email", "address",
            "town", "county", "description", "supporting_document", "status",
            "review_note", "reviewed_at", "facility_id", "created_at", "updated_at",
            "submitted_at",
        ]
        read_only_fields = ["id", "status", "review_note", "reviewed_at", "facility_id", "created_at", "updated_at", "submitted_at"]

    def validate_supporting_document(self, file):
        if file.size > 10 * 1024 * 1024:
            raise serializers.ValidationError("Supporting documents must be 10 MB or smaller.")
        extension = file.name.lower().rsplit(".", 1)[-1] if "." in file.name else ""
        signatures = {
            "pdf": b"%PDF-",
            "jpg": b"\xff\xd8\xff",
            "jpeg": b"\xff\xd8\xff",
            "png": b"\x89PNG\r\n\x1a\n",
        }
        if extension not in signatures:
            raise serializers.ValidationError("Upload a PDF, JPEG, or PNG document.")
        file.seek(0)
        header = file.read(16)
        file.seek(0)
        if not header.startswith(signatures[extension]):
            raise serializers.ValidationError("The file contents do not match the selected format.")
        return file


class ApplicationDecisionSerializer(serializers.Serializer):
    review_note = serializers.CharField(required=False, allow_blank=True, max_length=4000)

    def validate(self, attrs):
        if self.context["decision"] == PharmacyApplication.Status.REJECTED and not attrs.get("review_note", "").strip():
            raise serializers.ValidationError({"review_note": "A rejection reason is required."})
        return attrs


class FacilityStaffSerializer(serializers.ModelSerializer):
    username = serializers.CharField(source="user.username", read_only=True)
    email = serializers.EmailField(source="user.email", read_only=True)
    facility_name = serializers.CharField(source="facility.name", read_only=True)
    invited_by_email = serializers.EmailField(source="invited_by.email", read_only=True, allow_null=True)

    class Meta:
        model = FacilityStaff
        fields = ["id", "facility", "facility_name", "user", "username", "email", "staff_role", "is_active", "invited_by_email", "joined_at", "created_at"]
        read_only_fields = ["id", "user", "joined_at", "created_at"]


class FacilitySettingsSerializer(serializers.ModelSerializer):
    class Meta:
        model = Facility
        fields = ["id", "name", "description", "phone_number", "email", "address", "town", "county", "operating_hours", "is_open"]
        read_only_fields = ["id"]


class StaffInvitationCreateSerializer(serializers.Serializer):
    facility_id = serializers.PrimaryKeyRelatedField(queryset=Facility.objects.filter(facility_type=Facility.FacilityType.PHARMACY), source="facility")
    email = serializers.EmailField()
    staff_role = serializers.ChoiceField(choices=[(role, label) for role, label in FacilityStaff.Role.choices if role != FacilityStaff.Role.OWNER])

    def validate_email(self, value):
        return value.strip().lower()


class StaffInvitationSerializer(serializers.ModelSerializer):
    facility_name = serializers.CharField(source="facility.name", read_only=True)
    invited_by_email = serializers.EmailField(source="invited_by.email", read_only=True)

    class Meta:
        model = StaffInvitation
        fields = ["id", "facility", "facility_name", "email", "staff_role", "status", "invited_by_email", "expires_at", "accepted_at", "created_at"]
        read_only_fields = fields


class InvitationAcceptSerializer(serializers.Serializer):
    token = serializers.CharField(trim_whitespace=True)


class InventoryListingSerializer(serializers.ModelSerializer):
    medicine_name = serializers.CharField(source="medicine.name", read_only=True)
    medicine_strength = serializers.CharField(source="medicine.strength", read_only=True)
    category_id = serializers.IntegerField(source="medicine.category_id", read_only=True)
    category_name = serializers.CharField(source="medicine.category.name", read_only=True)
    inventory_status = serializers.SerializerMethodField()

    class Meta:
        model = FacilityMedicine
        fields = ["id", "facility", "medicine", "medicine_name", "medicine_strength", "category_id", "category_name", "price", "stock_quantity", "reorder_level", "sku", "is_available", "inventory_status", "last_restocked_at", "updated_by", "created_at", "updated_at"]
        read_only_fields = ["id", "facility", "stock_quantity", "last_restocked_at", "updated_by", "created_at", "updated_at", "inventory_status"]

    def get_inventory_status(self, listing):
        if listing.stock_quantity == 0:
            return "OUT_OF_STOCK"
        if listing.stock_quantity <= listing.reorder_level:
            return "LOW_STOCK"
        return "IN_STOCK"


class InventoryListingCreateSerializer(serializers.Serializer):
    medicine_id = serializers.PrimaryKeyRelatedField(source="medicine", queryset=Medicine.objects.filter(is_active=True))
    price = serializers.DecimalField(max_digits=10, decimal_places=2, min_value=Decimal("0.01"))
    opening_stock = serializers.IntegerField(min_value=0, max_value=100000)
    reorder_level = serializers.IntegerField(min_value=0, max_value=100000, default=5)
    sku = serializers.CharField(max_length=80, required=False, allow_blank=True)


class InventoryListingUpdateSerializer(serializers.ModelSerializer):
    class Meta:
        model = FacilityMedicine
        fields = ["price", "reorder_level", "is_available", "sku"]
        extra_kwargs = {"price": {"min_value": Decimal("0.01")}, "reorder_level": {"min_value": 0}}


class StockAdjustmentSerializer(serializers.Serializer):
    movement_type = serializers.ChoiceField(choices=[
        InventoryMovement.Type.STOCK_RECEIVED,
        InventoryMovement.Type.STOCK_ADJUSTMENT_INCREASE,
        InventoryMovement.Type.STOCK_ADJUSTMENT_DECREASE,
        InventoryMovement.Type.STOCK_RETURNED,
        InventoryMovement.Type.STOCK_CORRECTION,
    ])
    quantity = serializers.IntegerField(min_value=1, max_value=100000, required=False)
    target_quantity = serializers.IntegerField(min_value=0, max_value=100000, required=False)
    reason = serializers.CharField(max_length=255)
    reference = serializers.CharField(max_length=100, required=False, allow_blank=True)

    def validate(self, attrs):
        if attrs.get("target_quantity") is None and attrs.get("quantity") is None:
            raise serializers.ValidationError("Provide quantity or target_quantity.")
        if attrs["movement_type"] == InventoryMovement.Type.STOCK_CORRECTION and attrs.get("target_quantity") is None:
            raise serializers.ValidationError({"target_quantity": "A stock correction requires the exact counted quantity."})
        if attrs.get("target_quantity") is not None and attrs["movement_type"] != InventoryMovement.Type.STOCK_CORRECTION:
            attrs["movement_type"] = InventoryMovement.Type.STOCK_CORRECTION
        if attrs.get("target_quantity") is not None and attrs.get("quantity") is not None:
            raise serializers.ValidationError("Use either quantity or target_quantity, not both.")
        if not attrs["reason"].strip():
            raise serializers.ValidationError({"reason": "A reason is required."})
        return attrs


class InventoryMovementSerializer(serializers.ModelSerializer):
    medicine_name = serializers.CharField(source="listing.medicine.name", read_only=True)
    performed_by_username = serializers.CharField(source="performed_by.username", read_only=True)

    class Meta:
        model = InventoryMovement
        fields = ["id", "facility", "listing", "medicine_name", "movement_type", "quantity", "previous_quantity", "new_quantity", "reason", "reference", "performed_by", "performed_by_username", "created_at"]


class OperationalOrderSerializer(serializers.ModelSerializer):
    customer_username = serializers.CharField(source="user.username", read_only=True)
    facility_name = serializers.CharField(source="facility.name", read_only=True)
    items = serializers.SerializerMethodField()
    prescription_status = serializers.CharField(source="prescription.status", read_only=True, allow_null=True)

    class Meta:
        model = Order
        fields = ["id", "order_number", "user", "customer_username", "facility", "facility_name", "status", "status_updated_by", "rejection_reason", "accepted_at", "preparing_at", "ready_for_dispatch_at", "rejected_at", "items", "delivery_address", "delivery_town", "delivery_county", "delivery_phone", "delivery_instructions", "subtotal", "delivery_fee", "total", "payment_method", "payment_status", "prescription", "prescription_status", "created_at", "updated_at"]
        read_only_fields = fields

    def get_items(self, order):
        return [{"id": item.id, "medicine_name": item.medicine_name, "medicine_strength": item.medicine_strength, "quantity": item.quantity, "unit_price": str(item.unit_price), "line_total": str(item.line_total)} for item in order.items.all()]


class TransitionSerializer(serializers.Serializer):
    reason = serializers.CharField(required=False, allow_blank=True, max_length=1000)


class PrescriptionReviewSerializer(serializers.ModelSerializer):
    customer_username = serializers.CharField(source="user.username", read_only=True)
    pharmacy_name = serializers.CharField(source="facility.name", read_only=True)

    class Meta:
        model = Prescription
        fields = ["id", "user", "customer_username", "facility", "pharmacy_name", "original_filename", "notes", "status", "review_note", "reviewed_by", "reviewed_at", "created_at"]
        read_only_fields = fields


class PrescriptionDecisionSerializer(serializers.Serializer):
    review_note = serializers.CharField(required=False, allow_blank=True, max_length=4000)

    def validate(self, attrs):
        if self.context["decision"] == Prescription.Status.REJECTED and not attrs.get("review_note", "").strip():
            raise serializers.ValidationError({"review_note": "A rejection reason is required."})
        return attrs


class NotificationSerializer(serializers.ModelSerializer):
    class Meta:
        model = Notification
        fields = ["id", "facility", "notification_type", "title", "message", "related_object_type", "related_object_id", "is_read", "read_at", "created_at"]
        read_only_fields = fields


class AuditLogSerializer(serializers.ModelSerializer):
    actor_username = serializers.CharField(source="actor.username", read_only=True)

    class Meta:
        model = AuditLog
        fields = ["id", "facility", "actor", "actor_username", "action", "object_type", "object_id", "details", "created_at"]
        read_only_fields = fields
