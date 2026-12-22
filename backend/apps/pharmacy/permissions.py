from rest_framework.permissions import BasePermission

from .models import FacilityStaff


def is_platform_admin(user):
    if not user or not user.is_authenticated:
        return False
    if user.is_superuser:
        return True
    return getattr(getattr(user, "profile", None), "role", None) == "PLATFORM_ADMIN"


def active_memberships(user):
    return FacilityStaff.objects.filter(user=user, is_active=True).select_related("facility")


def membership_for(user, facility, roles=None):
    if is_platform_admin(user):
        return None
    membership = FacilityStaff.objects.filter(
        user=user, facility=facility, is_active=True
    ).first()
    if not membership:
        return None
    if roles and membership.staff_role not in roles:
        return None
    return membership.staff_role


def has_facility_role(user, facility, roles):
    if is_platform_admin(user):
        return True
    if not facility.is_active:
        return False
    return membership_for(user, facility, roles) is not None


class PlatformAdminOnly(BasePermission):
    def has_permission(self, request, view):
        return is_platform_admin(request.user)
