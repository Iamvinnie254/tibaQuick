from django.contrib import admin, messages
from django.core.exceptions import ValidationError
from django.utils import timezone

from apps.facilities.models import Facility

from .models import AuditLog, FacilityStaff, InventoryMovement, Notification, PharmacyApplication, StaffInvitation


@admin.register(PharmacyApplication)
class PharmacyApplicationAdmin(admin.ModelAdmin):
    list_display = ("proposed_name", "applicant", "status", "county", "reviewed_by", "created_at")
    list_filter = ("status", "county", "created_at")
    search_fields = ("proposed_name", "business_registration_number", "pharmacy_license_number", "applicant__email")
    readonly_fields = ("applicant", "created_at", "updated_at", "reviewed_by", "reviewed_at", "facility")
    actions = ("mark_under_review",)

    @admin.action(description="Move selected applications under review")
    def mark_under_review(self, request, queryset):
        queryset.filter(status=PharmacyApplication.Status.SUBMITTED).update(status=PharmacyApplication.Status.UNDER_REVIEW)

    def save_model(self, request, obj, form, change):
        previous_status = None
        if change:
            previous_status = PharmacyApplication.objects.get(pk=obj.pk).status
        if obj.status == PharmacyApplication.Status.REJECTED and not obj.review_note.strip():
            raise ValidationError("A rejection note is required.")
        if obj.status in {PharmacyApplication.Status.APPROVED, PharmacyApplication.Status.REJECTED} and previous_status != obj.status:
            obj.reviewed_by = request.user
            obj.reviewed_at = timezone.now()
        if obj.status == PharmacyApplication.Status.APPROVED and obj.facility_id is None:
            obj.facility = Facility.objects.create(
                name=obj.proposed_name,
                facility_type=Facility.FacilityType.PHARMACY,
                license_number=obj.pharmacy_license_number,
                description=obj.description,
                phone_number=obj.phone,
                email=obj.email,
                address=obj.address,
                town=obj.town,
                county=obj.county,
                owner=obj.applicant,
                is_active=True,
                is_verified=True,
            )
            FacilityStaff.objects.create(
                facility=obj.facility,
                user=obj.applicant,
                staff_role=FacilityStaff.Role.OWNER,
                is_active=True,
                invited_by=request.user,
            )
        super().save_model(request, obj, form, change)


@admin.register(FacilityStaff)
class FacilityStaffAdmin(admin.ModelAdmin):
    list_display = ("facility", "user", "staff_role", "is_active", "joined_at")
    list_filter = ("staff_role", "is_active", "facility")
    search_fields = ("facility__name", "user__username", "user__email")


@admin.register(StaffInvitation)
class StaffInvitationAdmin(admin.ModelAdmin):
    list_display = ("facility", "email", "staff_role", "status", "expires_at", "invited_by")
    list_filter = ("status", "staff_role", "facility")
    search_fields = ("facility__name", "email")
    readonly_fields = tuple(field.name for field in StaffInvitation._meta.fields)
    exclude = ("token_hash",)


@admin.register(InventoryMovement)
class InventoryMovementAdmin(admin.ModelAdmin):
    list_display = ("facility", "listing", "movement_type", "quantity", "previous_quantity", "new_quantity", "performed_by", "created_at")
    list_filter = ("facility", "movement_type", "created_at")
    search_fields = ("listing__medicine__name", "reference", "reason", "performed_by__username")
    readonly_fields = tuple(field.name for field in InventoryMovement._meta.fields)

    def has_add_permission(self, request):
        return False

    def has_change_permission(self, request, obj=None):
        return False

    def has_delete_permission(self, request, obj=None):
        return False


@admin.register(Notification)
class NotificationAdmin(admin.ModelAdmin):
    list_display = ("recipient", "facility", "notification_type", "is_read", "created_at")
    list_filter = ("notification_type", "is_read", "created_at")
    search_fields = ("recipient__username", "recipient__email", "title", "message")
    readonly_fields = tuple(field.name for field in Notification._meta.fields)


@admin.register(AuditLog)
class AuditLogAdmin(admin.ModelAdmin):
    list_display = ("facility", "actor", "action", "object_type", "object_id", "created_at")
    list_filter = ("action", "facility", "created_at")
    search_fields = ("actor__username", "action", "object_type")
    readonly_fields = tuple(field.name for field in AuditLog._meta.fields)

    def has_add_permission(self, request):
        return False

    def has_change_permission(self, request, obj=None):
        return False

    def has_delete_permission(self, request, obj=None):
        return False
