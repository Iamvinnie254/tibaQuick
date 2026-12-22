from rest_framework import serializers

from .models import Medicine, MedicineCategory, FacilityMedicine


class MedicineCategorySerializer(serializers.ModelSerializer):
    class Meta:
        model = MedicineCategory
        fields = ["id", "name", "slug", "description"]


class MedicineSerializer(serializers.ModelSerializer):
    category_name = serializers.CharField(
        source="category.name",
        read_only=True,
    )
    in_stock = serializers.SerializerMethodField()

    def get_in_stock(self, medicine):
        return medicine.facility_listings.filter(
            facility__is_active=True,
            facility__is_verified=True,
            is_available=True,
            stock_quantity__gt=0,
        ).exists()

    class Meta:
        model = Medicine
        fields = [
            "id",
            "name",
            "generic_name",
            "brand_name",
            "category",
            "category_name",
            "description",
            "strength",
            "dosage_form",
            "requires_prescription",
            "in_stock",
            "image",
        ]


class FacilityMedicineSerializer(serializers.ModelSerializer):
    medicine = MedicineSerializer(read_only=True)

    facility_name = serializers.CharField(
        source="facility.name",
        read_only=True,
    )
    facility_town = serializers.CharField(
        source="facility.town",
        read_only=True,
    )
    facility_county = serializers.CharField(
        source="facility.county",
        read_only=True,
    )
    facility_verified = serializers.BooleanField(
        source="facility.is_verified",
        read_only=True,
    )
    in_stock = serializers.BooleanField(read_only=True)

    class Meta:
        model = FacilityMedicine
        fields = [
            "id",
            "medicine",
            "facility",
            "facility_name",
            "facility_town",
            "facility_county",
            "facility_verified",
            "price",
            "stock_quantity",
            "is_available",
            "in_stock",
            "updated_at",
        ]
