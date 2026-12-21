from django.contrib import admin
from django.utils import timezone

from .models import Prescription, Order, OrderItem


@admin.register(Prescription)
class PrescriptionAdmin(admin.ModelAdmin):
    list_display = (
        "id",
        "user",
        "status",
        "reviewed_by",
        "created_at",
    )
    list_filter = ("status", "created_at")
    search_fields = (
        "user__username",
        "user__email",
        "original_filename",
    )
    readonly_fields = (
        "user",
        "file",
        "original_filename",
        "created_at",
        "reviewed_at",
    )

    actions = ["approve_prescriptions", "reject_prescriptions"]

    @admin.action(description="Approve selected prescriptions")
    def approve_prescriptions(self, request, queryset):
        queryset.update(
            status=Prescription.Status.APPROVED,
            reviewed_by=request.user,
            reviewed_at=timezone.now(),
        )

    @admin.action(description="Reject selected prescriptions")
    def reject_prescriptions(self, request, queryset):
        queryset.update(
            status=Prescription.Status.REJECTED,
            reviewed_by=request.user,
            reviewed_at=timezone.now(),
        )


class OrderItemInline(admin.TabularInline):
    model = OrderItem
    extra = 0
    readonly_fields = (
        "listing",
        "medicine_name",
        "medicine_strength",
        "unit_price",
        "quantity",
        "line_total",
    )
    can_delete = False


@admin.register(Order)
class OrderAdmin(admin.ModelAdmin):
    list_display = (
        "order_number",
        "user",
        "facility",
        "total",
        "status",
        "payment_status",
        "created_at",
    )
    list_filter = (
        "status",
        "payment_status",
        "facility",
        "created_at",
    )
    search_fields = (
        "order_number",
        "user__username",
        "user__email",
        "facility__name",
    )
    readonly_fields = (
        "order_number",
        "user",
        "facility",
        "subtotal",
        "delivery_fee",
        "total",
        "created_at",
        "updated_at",
    )
    inlines = [OrderItemInline]
