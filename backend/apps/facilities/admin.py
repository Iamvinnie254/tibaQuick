from django.contrib import admin
from .models import Facility


@admin.register(Facility)
class FacilityAdmin(admin.ModelAdmin):
    list_display = (
        "name",
        "facility_type",
        "town",
        "county",
        "is_verified",
        "is_open",
        "is_active",
    )
    list_filter = (
        "facility_type",
        "county",
        "is_verified",
        "is_open",
        "is_active",
    )
    search_fields = (
        "name",
        "address",
        "town",
        "county",
        "license_number",
    )
    readonly_fields = ("slug", "created_at", "updated_at")
