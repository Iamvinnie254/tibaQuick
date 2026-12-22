from decimal import Decimal

from django.db import transaction
from django.utils import timezone
from rest_framework import serializers

from apps.catalog.models import FacilityMedicine
from apps.facilities.models import Facility
from apps.pharmacy.models import InventoryMovement
from apps.pharmacy.services import audit, change_stock, notify_facility_staff

from .models import Prescription, Order, OrderItem

MAX_PRESCRIPTION_SIZE = 10 * 1024 * 1024


class PrescriptionSerializer(serializers.ModelSerializer):
    file = serializers.FileField(write_only=True)
    facility_id = serializers.PrimaryKeyRelatedField(
        source="facility",
        queryset=Facility.objects.filter(
            facility_type=Facility.FacilityType.PHARMACY,
            is_active=True,
        ),
        required=False,
        allow_null=True,
        write_only=True,
    )
    facility = serializers.PrimaryKeyRelatedField(read_only=True)

    class Meta:
        model = Prescription
        fields = [
            "id",
            "file",
            "facility",
            "facility_id",
            "original_filename",
            "notes",
            "status",
            "review_note",
            "reviewed_at",
            "created_at",
        ]
        read_only_fields = [
            "id",
            "original_filename",
            "status",
            "review_note",
            "reviewed_at",
            "created_at",
        ]

    def validate_file(self, file):
        if file.size > MAX_PRESCRIPTION_SIZE:
            raise serializers.ValidationError("The prescription must not exceed 10 MB.")

        extension = file.name.lower().rsplit(".", 1)[-1]

        allowed_types = {
            "pdf": {"application/pdf"},
            "jpg": {"image/jpeg"},
            "jpeg": {"image/jpeg"},
            "png": {"image/png"},
        }

        if extension not in allowed_types:
            raise serializers.ValidationError("Upload a JPG, PNG or PDF prescription.")

        content_type = getattr(file, "content_type", None)

        if content_type and content_type not in allowed_types[extension]:
            raise serializers.ValidationError(
                "The uploaded file type does not match its extension."
            )

        signatures = {
            "pdf": (b"%PDF-",),
            "jpg": (b"\xff\xd8\xff",),
            "jpeg": (b"\xff\xd8\xff",),
            "png": (b"\x89PNG\r\n\x1a\n",),
        }
        file.seek(0)
        header = file.read(16)
        file.seek(0)
        if not any(header.startswith(signature) for signature in signatures[extension]):
            raise serializers.ValidationError(
                "The file contents do not match a supported prescription format."
            )

        return file

    def create(self, validated_data):
        file = validated_data["file"]
        validated_data["original_filename"] = file.name.replace("\\", "/").rsplit("/", 1)[-1][:255]
        prescription = super().create(validated_data)
        actor = self.context["request"].user
        if prescription.facility_id:
            audit(actor, "prescription.submitted", "Prescription", prescription.pk, prescription.facility)
            notify_facility_staff(
                prescription.facility,
                "PRESCRIPTION_SUBMITTED",
                "Prescription review required",
                f"A prescription was submitted by {actor.username}.",
                prescription,
                roles={"OWNER", "PHARMACY_MANAGER", "PHARMACIST"},
            )
        return prescription


class OrderItemReadSerializer(serializers.ModelSerializer):
    class Meta:
        model = OrderItem
        fields = [
            "id",
            "medicine_name",
            "medicine_strength",
            "unit_price",
            "quantity",
            "line_total",
        ]


class OrderReadSerializer(serializers.ModelSerializer):
    items = OrderItemReadSerializer(many=True, read_only=True)
    facility_name = serializers.CharField(
        source="facility.name",
        read_only=True,
    )

    class Meta:
        model = Order
        fields = [
            "id",
            "order_number",
            "facility",
            "facility_name",
            "items",
            "delivery_address",
            "delivery_town",
            "delivery_county",
            "delivery_phone",
            "delivery_instructions",
            "subtotal",
            "delivery_fee",
            "total",
            "payment_method",
            "payment_status",
            "status",
            "rejection_reason",
            "accepted_at",
            "preparing_at",
            "ready_for_dispatch_at",
            "rejected_at",
            "prescription",
            "customer_note",
            "created_at",
            "updated_at",
        ]


class OrderCreateSerializer(serializers.Serializer):
    facility_id = serializers.IntegerField()
    items = serializers.ListField(
        child=serializers.DictField(),
        allow_empty=False,
    )

    delivery_address = serializers.CharField(max_length=255)
    delivery_town = serializers.CharField(max_length=100)
    delivery_county = serializers.CharField(max_length=100)
    delivery_phone = serializers.CharField(max_length=30)
    delivery_instructions = serializers.CharField(
        required=False,
        allow_blank=True,
    )

    prescription_id = serializers.IntegerField(required=False)
    customer_note = serializers.CharField(
        required=False,
        allow_blank=True,
    )

    def validate_items(self, items):
        if len(items) > 30:
            raise serializers.ValidationError(
                "An order cannot contain more than 30 different items."
            )

        normalized = []
        seen = set()

        for item in items:
            try:
                listing_id = int(item["listing_id"])
                quantity = int(item["quantity"])
            except (KeyError, TypeError, ValueError):
                raise serializers.ValidationError(
                    "Each item needs a valid listing_id and quantity."
                )

            if listing_id in seen:
                raise serializers.ValidationError(
                    "Each medicine listing should appear only once."
                )

            if quantity < 1 or quantity > 100:
                raise serializers.ValidationError(
                    "Item quantity must be between 1 and 100."
                )

            seen.add(listing_id)
            normalized.append(
                {
                    "listing_id": listing_id,
                    "quantity": quantity,
                }
            )

        return normalized

    def validate(self, attrs):
        facility = Facility.objects.filter(
            pk=attrs["facility_id"],
            is_active=True,
            is_verified=True,
            facility_type=Facility.FacilityType.PHARMACY,
        ).first()

        if not facility:
            raise serializers.ValidationError(
                {"facility_id": "The selected pharmacy is unavailable."}
            )

        attrs["facility"] = facility

        prescription_id = attrs.get("prescription_id")

        if prescription_id:
            prescription = Prescription.objects.filter(
                pk=prescription_id,
                user=self.context["request"].user,
            ).first()

            if not prescription:
                raise serializers.ValidationError(
                    {"prescription_id": "Prescription not found."}
                )

            if prescription.status != Prescription.Status.APPROVED:
                raise serializers.ValidationError(
                    {
                        "prescription_id": (
                            "This prescription has not been approved yet."
                        )
                    }
                )

            if prescription.facility_id and prescription.facility_id != facility.pk:
                raise serializers.ValidationError(
                    {"prescription_id": "This prescription is assigned to another pharmacy."}
                )

            attrs["prescription"] = prescription

        return attrs

    @transaction.atomic
    def create(self, validated_data):
        from uuid import uuid4

        facility = validated_data["facility"]
        user = self.context["request"].user

        listing_ids = [item["listing_id"] for item in validated_data["items"]]

        listings = {
            listing.pk: listing
            for listing in FacilityMedicine.objects.select_for_update()
            .filter(
                pk__in=listing_ids,
                facility=facility,
                is_available=True,
            )
            .select_related("medicine", "facility")
        }

        if len(listings) != len(listing_ids):
            raise serializers.ValidationError(
                "One or more medicines are unavailable at this pharmacy."
            )

        subtotal = Decimal("0.00")
        prepared_items = []
        needs_prescription = False

        for item in validated_data["items"]:
            listing = listings[item["listing_id"]]
            quantity = item["quantity"]

            if not listing.medicine.is_active:
                raise serializers.ValidationError(
                    f"{listing.medicine.name} is unavailable."
                )

            if listing.stock_quantity < quantity:
                raise serializers.ValidationError(
                    f"Insufficient stock for {listing.medicine.name}."
                )

            if listing.medicine.requires_prescription:
                needs_prescription = True

            line_total = listing.price * quantity
            subtotal += line_total

            prepared_items.append(
                {
                    "listing": listing,
                    "quantity": quantity,
                    "line_total": line_total,
                }
            )

        prescription = validated_data.get("prescription")

        if needs_prescription and not prescription:
            raise serializers.ValidationError(
                {
                    "prescription_id": (
                        "An approved prescription is required for this order."
                    )
                }
            )

        delivery_fee = Decimal("0.00")
        total = subtotal + delivery_fee

        order = Order.objects.create(
            user=user,
            facility=facility,
            order_number=f"TQ-{uuid4().hex[:12].upper()}",
            delivery_address=validated_data["delivery_address"],
            delivery_town=validated_data["delivery_town"],
            delivery_county=validated_data["delivery_county"],
            delivery_phone=validated_data["delivery_phone"],
            delivery_instructions=validated_data.get("delivery_instructions", ""),
            subtotal=subtotal,
            delivery_fee=delivery_fee,
            total=total,
            prescription=prescription,
            customer_note=validated_data.get("customer_note", ""),
        )

        for item in prepared_items:
            listing = item["listing"]
            quantity = item["quantity"]

            OrderItem.objects.create(
                order=order,
                listing=listing,
                medicine_name=listing.medicine.name,
                medicine_strength=listing.medicine.strength,
                unit_price=listing.price,
                quantity=quantity,
                line_total=item["line_total"],
            )

            change_stock(
                listing_id=listing.pk,
                actor=user,
                movement_type=InventoryMovement.Type.STOCK_SOLD,
                quantity=quantity,
                reason=f"Stock reserved for order {order.order_number}",
                reference=order.order_number,
            )

        audit(user, "order.created", "Order", order.pk, facility, {"order_number": order.order_number})
        notify_facility_staff(
            facility,
            "ORDER_RECEIVED",
            "New customer order",
            f"Order {order.order_number} is waiting for pharmacy processing.",
            order,
        )

        return order
