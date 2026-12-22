from rest_framework import serializers
from .models import Facility


class FacilitySerializer(serializers.ModelSerializer):
    facility_type_display = serializers.CharField(
        source="get_facility_type_display",
        read_only=True,
    )

    class Meta:
        model = Facility
        fields = [
            "id",
            "name",
            "slug",
            "facility_type",
            "facility_type_display",
            "description",
            "phone_number",
            "email",
            "address",
            "town",
            "county",
            "latitude",
            "longitude",
            "opening_time",
            "closing_time",
            "operating_hours",
            "is_open",
            "image",
            "is_verified",
        ]
