from django.contrib import admin

from .models import Medicine, MedicineCategory, FacilityMedicine


@admin.register(MedicineCategory)
class MedicineCategoryAdmin(admin.ModelAdmin):
    list_display = ("name", "slug", "is_active")
    list_filter = ("is_active",)
    search_fields = ("name",)


@admin.register(Medicine)
class MedicineAdmin(admin.ModelAdmin):
    list_display = (
        "name",
        "generic_name",
        "category",
        "requires_prescription",
        "is_active",
    )
    list_filter = (
        "category",
        "requires_prescription",
        "is_active",
    )
    search_fields = ("name", "generic_name", "brand_name")


@admin.register(FacilityMedicine)
class FacilityMedicineAdmin(admin.ModelAdmin):
    list_display = (
        "medicine",
        "facility",
        "price",
        "stock_quantity",
        "is_available",
    )
    list_filter = ("is_available", "facility")
    search_fields = (
        "medicine__name",
        "facility__name",
    )
    readonly_fields = ("stock_quantity", "created_at", "updated_at", "last_restocked_at", "updated_by")
