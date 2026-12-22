from django.contrib import admin
from django.http import FileResponse
from django.urls import path, reverse
from django.utils.html import format_html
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
        "private_file_link",
        "original_filename",
        "created_at",
        "reviewed_at",
    )

    actions = ["approve_prescriptions", "reject_prescriptions"]

    def get_queryset(self, request):
        queryset = super().get_queryset(request).select_related("user", "facility")
        if request.user.is_superuser:
            return queryset
        profile = getattr(request.user, "profile", None)
        if profile and profile.role == "PLATFORM_ADMIN":
            return queryset
        if profile and profile.role in {"PHARMACIST", "PHARMACY_ADMIN"}:
            return queryset.filter(facility__in=profile.assigned_facilities.all())
        return queryset.none()

    def get_urls(self):
        custom_urls = [
            path(
                "<int:object_id>/private-file/",
                self.admin_site.admin_view(self.download_private_file),
                name="orders_prescription_private_file",
            )
        ]
        return custom_urls + super().get_urls()

    @admin.display(description="Prescription document")
    def private_file_link(self, obj):
        if not obj or not obj.file:
            return "No file"
        url = reverse("admin:orders_prescription_private_file", args=[obj.pk])
        return format_html('<a href="{}">Download private document</a>', url)

    def download_private_file(self, request, object_id):
        prescription = self.get_object(request, object_id)
        if not prescription:
            from django.http import Http404

            raise Http404
        if not self.has_view_or_change_permission(request, prescription):
            from django.core.exceptions import PermissionDenied

            raise PermissionDenied
        return FileResponse(
            prescription.file.open("rb"),
            as_attachment=True,
            filename=prescription.original_filename or "prescription",
        )

    @admin.action(description="Approve selected prescriptions")
    def approve_prescriptions(self, request, queryset):
        now = timezone.now()
        queryset.update(
            status=Prescription.Status.APPROVED,
            reviewed_by=request.user,
            reviewed_at=now,
            updated_at=now,
        )

    @admin.action(description="Reject selected prescriptions")
    def reject_prescriptions(self, request, queryset):
        now = timezone.now()
        queryset.update(
            status=Prescription.Status.REJECTED,
            reviewed_by=request.user,
            reviewed_at=now,
            updated_at=now,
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
