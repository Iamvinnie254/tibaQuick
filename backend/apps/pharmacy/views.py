import hmac
from datetime import date, timedelta

from django.contrib.auth import get_user_model
from django.core.mail import send_mail
from django.db import IntegrityError, transaction
from django.db.models import Count, F, Q, Sum
from django.http import FileResponse
from django.shortcuts import get_object_or_404
from django.utils import timezone
from rest_framework import generics, permissions, status
from rest_framework.exceptions import NotFound, PermissionDenied, ValidationError
from rest_framework.parsers import FormParser, JSONParser, MultiPartParser
from rest_framework.response import Response
from rest_framework.views import APIView

from apps.catalog.models import FacilityMedicine
from apps.facilities.models import Facility
from apps.orders.models import Order, OrderItem, Prescription
from api.pagination import StandardPageNumberPagination

from .models import (
    AuditLog,
    FacilityStaff,
    InventoryMovement,
    Notification,
    PharmacyApplication,
    StaffInvitation,
)
from .permissions import active_memberships, has_facility_role, is_platform_admin, membership_for
from .serializers import (
    ApplicationDecisionSerializer,
    AuditLogSerializer,
    FacilityStaffSerializer,
    FacilitySettingsSerializer,
    InventoryListingCreateSerializer,
    InventoryListingSerializer,
    InventoryListingUpdateSerializer,
    InventoryMovementSerializer,
    InvitationAcceptSerializer,
    NotificationSerializer,
    OperationalOrderSerializer,
    PharmacyApplicationSerializer,
    PrescriptionDecisionSerializer,
    PrescriptionReviewSerializer,
    StaffInvitationCreateSerializer,
    StaffInvitationSerializer,
    StockAdjustmentSerializer,
    TransitionSerializer,
)
from .services import audit, change_stock, notify, notify_facility_staff, operational_order_transition

User = get_user_model()
STAFF_ADMIN = {FacilityStaff.Role.OWNER, FacilityStaff.Role.PHARMACY_MANAGER}
INVENTORY_VIEW = STAFF_ADMIN | {FacilityStaff.Role.PHARMACIST, FacilityStaff.Role.INVENTORY_CLERK}
INVENTORY_EDIT = STAFF_ADMIN | {FacilityStaff.Role.INVENTORY_CLERK}
ORDER_ROLES = STAFF_ADMIN | {FacilityStaff.Role.PHARMACIST}


class PharmacyApplicationsView(generics.ListCreateAPIView):
    permission_classes = [permissions.IsAuthenticated]
    serializer_class = PharmacyApplicationSerializer
    parser_classes = [MultiPartParser, FormParser, JSONParser]
    pagination_class = StandardPageNumberPagination

    def get_queryset(self):
        queryset = PharmacyApplication.objects.select_related("applicant", "facility")
        return queryset if is_platform_admin(self.request.user) else queryset.filter(applicant=self.request.user)

    def perform_create(self, serializer):
        application = serializer.save(applicant=self.request.user)
        audit(self.request.user, "pharmacy_application.created", "PharmacyApplication", application.pk)


class PharmacyApplicationDetailView(generics.RetrieveUpdateAPIView):
    permission_classes = [permissions.IsAuthenticated]
    serializer_class = PharmacyApplicationSerializer
    parser_classes = [MultiPartParser, FormParser, JSONParser]

    def get_queryset(self):
        queryset = PharmacyApplication.objects.select_related("applicant", "facility")
        return queryset if is_platform_admin(self.request.user) else queryset.filter(applicant=self.request.user)

    def perform_update(self, serializer):
        application = self.get_object()
        if application.status not in {PharmacyApplication.Status.DRAFT, PharmacyApplication.Status.REJECTED}:
            raise ValidationError({"status": "Only draft or rejected applications can be edited."})
        serializer.save(status=PharmacyApplication.Status.DRAFT, review_note="", reviewed_by=None, reviewed_at=None)


class SubmitApplicationView(APIView):
    permission_classes = [permissions.IsAuthenticated]

    @transaction.atomic
    def post(self, request, pk):
        application = get_object_or_404(PharmacyApplication.objects.select_for_update(), pk=pk, applicant=request.user)
        if application.status not in {PharmacyApplication.Status.DRAFT, PharmacyApplication.Status.REJECTED}:
            raise ValidationError({"status": "This application cannot be submitted in its current state."})
        application.status = PharmacyApplication.Status.SUBMITTED
        application.submitted_at = timezone.now()
        application.review_note = ""
        application.reviewed_by = None
        application.reviewed_at = None
        application.save(update_fields=["status", "submitted_at", "review_note", "reviewed_by", "reviewed_at", "updated_at"])
        audit(request.user, "pharmacy_application.submitted", "PharmacyApplication", pk)
        for admin_user in User.objects.filter(Q(is_superuser=True) | Q(profile__role="PLATFORM_ADMIN")).distinct():
            notify(admin_user, "PHARMACY_APPLICATION", "Pharmacy application submitted", application.proposed_name, obj=application)
        notify(request.user, "PHARMACY_APPLICATION_SUBMITTED", "Application submitted", f"{application.proposed_name} is waiting for platform review.", obj=application)
        return Response(PharmacyApplicationSerializer(application).data)


class StartApplicationReviewView(APIView):
    permission_classes = [permissions.IsAuthenticated]

    @transaction.atomic
    def post(self, request, pk):
        if not is_platform_admin(request.user):
            raise PermissionDenied("Only platform administrators may review applications.")
        application = get_object_or_404(PharmacyApplication.objects.select_for_update(), pk=pk)
        if application.status != PharmacyApplication.Status.SUBMITTED:
            raise ValidationError({"status": "Only submitted applications can enter review."})
        application.status = PharmacyApplication.Status.UNDER_REVIEW
        application.save(update_fields=["status", "updated_at"])
        audit(request.user, "pharmacy_application.under_review", "PharmacyApplication", pk)
        notify(application.applicant, "PHARMACY_APPLICATION_UNDER_REVIEW", "Application under review", f"The application for {application.proposed_name} is now under review.", application, application)
        return Response(PharmacyApplicationSerializer(application).data)


class ApplicationDecisionView(APIView):
    permission_classes = [permissions.IsAuthenticated]

    @transaction.atomic
    def post(self, request, pk, decision):
        if not is_platform_admin(request.user):
            raise PermissionDenied("Only platform administrators may review applications.")
        if decision not in {PharmacyApplication.Status.APPROVED, PharmacyApplication.Status.REJECTED}:
            raise NotFound()
        serializer = ApplicationDecisionSerializer(data=request.data, context={"decision": decision})
        serializer.is_valid(raise_exception=True)
        application = get_object_or_404(PharmacyApplication.objects.select_for_update(), pk=pk)
        if application.status not in {PharmacyApplication.Status.SUBMITTED, PharmacyApplication.Status.UNDER_REVIEW}:
            raise ValidationError({"status": "Only submitted applications can be decided."})
        now = timezone.now()
        application.status = decision
        application.review_note = serializer.validated_data.get("review_note", "").strip()
        application.reviewed_by = request.user
        application.reviewed_at = now
        if decision == PharmacyApplication.Status.APPROVED:
            facility, _ = Facility.objects.update_or_create(
                license_number=application.pharmacy_license_number,
                defaults={
                    "name": application.proposed_name,
                    "facility_type": Facility.FacilityType.PHARMACY,
                    "description": application.description,
                    "phone_number": application.phone,
                    "email": application.email,
                    "address": application.address,
                    "town": application.town,
                    "county": application.county,
                    "owner": application.applicant,
                    "is_active": True,
                    "is_verified": True,
                },
            )
            application.facility = facility
            FacilityStaff.objects.update_or_create(
                facility=facility,
                user=application.applicant,
                defaults={"staff_role": FacilityStaff.Role.OWNER, "is_active": True, "invited_by": request.user},
            )
        application.save()
        audit(request.user, f"pharmacy_application.{decision.lower()}", "PharmacyApplication", pk, application.facility, {"review_note": application.review_note})
        notify(application.applicant, f"PHARMACY_APPLICATION_{decision}", "Application decision", application.review_note or "Your pharmacy application was approved.", application.facility, application)
        return Response(PharmacyApplicationSerializer(application).data)


class ApplicationDocumentView(APIView):
    permission_classes = [permissions.IsAuthenticated]

    def get(self, request, pk):
        if not is_platform_admin(request.user):
            raise PermissionDenied()
        application = get_object_or_404(PharmacyApplication, pk=pk)
        if not application.supporting_document:
            raise NotFound("No supporting document was submitted.")
        return FileResponse(application.supporting_document.open("rb"), as_attachment=True)


class MembershipListView(generics.ListAPIView):
    permission_classes = [permissions.IsAuthenticated]
    serializer_class = FacilityStaffSerializer
    pagination_class = StandardPageNumberPagination

    def get_queryset(self):
        return active_memberships(self.request.user)


class StaffListCreateView(generics.ListAPIView):
    permission_classes = [permissions.IsAuthenticated]
    serializer_class = FacilityStaffSerializer
    pagination_class = StandardPageNumberPagination

    def get_queryset(self):
        facility_id = self.kwargs.get("facility_id") or self.request.query_params.get("facility_id")
        if not facility_id:
            raise ValidationError({"facility_id": "This query parameter is required."})
        facility = get_object_or_404(Facility, pk=facility_id, facility_type=Facility.FacilityType.PHARMACY)
        if not has_facility_role(self.request.user, facility, STAFF_ADMIN):
            raise PermissionDenied()
        return FacilityStaff.objects.filter(facility=facility).select_related("user", "facility")


class StaffInvitationListCreateView(generics.ListCreateAPIView):
    permission_classes = [permissions.IsAuthenticated]
    serializer_class = StaffInvitationSerializer
    pagination_class = StandardPageNumberPagination

    def get_queryset(self):
        facility_id = self.kwargs.get("facility_id") or self.request.query_params.get("facility_id")
        queryset = StaffInvitation.objects.select_related("facility", "invited_by")
        if is_platform_admin(self.request.user):
            return queryset.filter(facility_id=facility_id) if facility_id else queryset
        if not facility_id:
            return queryset.none()
        facility = get_object_or_404(Facility, pk=facility_id)
        if not has_facility_role(self.request.user, facility, STAFF_ADMIN):
            raise PermissionDenied()
        return queryset.filter(facility=facility)

    def create(self, request, *args, **kwargs):
        incoming = request.data.copy()
        if self.kwargs.get("facility_id"):
            incoming["facility_id"] = self.kwargs["facility_id"]
        input_serializer = StaffInvitationCreateSerializer(data=incoming)
        input_serializer.is_valid(raise_exception=True)
        data = input_serializer.validated_data
        facility = data["facility"]
        if not has_facility_role(request.user, facility, STAFF_ADMIN):
            raise PermissionDenied()
        if data["staff_role"] == FacilityStaff.Role.OWNER:
            raise ValidationError({"staff_role": "Owner role is assigned only through pharmacy approval."})
        if FacilityStaff.objects.filter(facility=facility, user__email__iexact=data["email"], is_active=True).exists():
            raise ValidationError({"email": "This user is already an active member."})
        raw_token = StaffInvitation.new_token()
        try:
            with transaction.atomic():
                invitation = StaffInvitation.objects.create(
                    facility=facility,
                    email=data["email"],
                    staff_role=data["staff_role"],
                    token_hash=StaffInvitation.digest(raw_token),
                    invited_by=request.user,
                )
                audit(request.user, "staff.invited", "StaffInvitation", invitation.pk, facility, {"email": invitation.email, "role": invitation.staff_role})
        except IntegrityError:
            raise ValidationError({"email": "A pending invitation already exists for this email."})
        result = StaffInvitationSerializer(invitation).data
        invited_user = User.objects.filter(email__iexact=invitation.email).first()
        if invited_user:
            notify(invited_user, "STAFF_INVITATION", "Pharmacy staff invitation", f"You were invited to join {facility.name} as {invitation.get_staff_role_display()}.", facility, invitation)
        acceptance_url = f"mobile://pharmacy/accept-invitation?id={invitation.pk}&token={raw_token}"
        send_mail(
            subject=f"Invitation to join {facility.name}",
            message=(
                f"You have been invited to join {facility.name} as {invitation.get_staff_role_display()}. "
                f"Sign in with {invitation.email} and open this invitation link in TibaQuick: {acceptance_url}. "
                f"It expires on {invitation.expires_at.isoformat()}."
            ),
            from_email=None,
            recipient_list=[invitation.email],
            fail_silently=False,
        )
        if settings_debug():
            result["development_token"] = raw_token
        return Response(result, status=status.HTTP_201_CREATED)


def settings_debug():
    from django.conf import settings
    return settings.DEBUG


class AcceptInvitationView(APIView):
    permission_classes = [permissions.IsAuthenticated]

    @transaction.atomic
    def post(self, request, pk):
        serializer = InvitationAcceptSerializer(data=request.data)
        serializer.is_valid(raise_exception=True)
        invitation = get_object_or_404(StaffInvitation.objects.select_for_update(), pk=pk)
        if invitation.status != StaffInvitation.Status.PENDING:
            raise ValidationError({"invitation": "This invitation is no longer available."})
        if invitation.expires_at <= timezone.now():
            invitation.status = StaffInvitation.Status.EXPIRED
            invitation.save(update_fields=["status"])
            return Response({"detail": "This invitation has expired."}, status=status.HTTP_410_GONE)
        if request.user.email.lower() != invitation.email.lower():
            raise PermissionDenied("This invitation was sent to a different email address.")
        token_hash = StaffInvitation.digest(serializer.validated_data["token"])
        if not hmac.compare_digest(invitation.token_hash, token_hash):
            raise PermissionDenied("The invitation token is invalid.")
        membership, _ = FacilityStaff.objects.update_or_create(
            facility=invitation.facility,
            user=request.user,
            defaults={"staff_role": invitation.staff_role, "is_active": True, "invited_by": invitation.invited_by},
        )
        invitation.status = StaffInvitation.Status.ACCEPTED
        invitation.accepted_by = request.user
        invitation.accepted_at = timezone.now()
        invitation.save(update_fields=["status", "accepted_by", "accepted_at"])
        audit(request.user, "staff.invitation_accepted", "FacilityStaff", membership.pk, invitation.facility)
        notify_facility_staff(invitation.facility, "STAFF_JOINED", "Staff invitation accepted", f"{request.user.username} joined the pharmacy.", membership)
        return Response(FacilityStaffSerializer(membership).data)


class AcceptInvitationByTokenView(APIView):
    permission_classes = [permissions.IsAuthenticated]

    @transaction.atomic
    def post(self, request):
        serializer = InvitationAcceptSerializer(data=request.data)
        serializer.is_valid(raise_exception=True)
        digest = StaffInvitation.digest(serializer.validated_data["token"])
        invitation = get_object_or_404(StaffInvitation.objects.select_for_update(), token_hash=digest)
        if invitation.status != StaffInvitation.Status.PENDING:
            raise ValidationError({"invitation": "This invitation is no longer available."})
        if invitation.expires_at <= timezone.now():
            invitation.status = StaffInvitation.Status.EXPIRED
            invitation.save(update_fields=["status"])
            return Response({"detail": "This invitation has expired."}, status=status.HTTP_410_GONE)
        if request.user.email.lower() != invitation.email.lower():
            raise PermissionDenied("This invitation was sent to a different email address.")
        membership, _ = FacilityStaff.objects.update_or_create(
            facility=invitation.facility, user=request.user,
            defaults={"staff_role": invitation.staff_role, "is_active": True, "invited_by": invitation.invited_by},
        )
        invitation.status = StaffInvitation.Status.ACCEPTED
        invitation.accepted_by = request.user
        invitation.accepted_at = timezone.now()
        invitation.save(update_fields=["status", "accepted_by", "accepted_at"])
        audit(request.user, "staff.invitation_accepted", "FacilityStaff", membership.pk, invitation.facility)
        notify_facility_staff(invitation.facility, "STAFF_JOINED", "Staff invitation accepted", f"{request.user.username} joined the pharmacy.", membership)
        return Response(FacilityStaffSerializer(membership).data)


class RevokeInvitationView(APIView):
    permission_classes = [permissions.IsAuthenticated]

    def post(self, request, pk, **kwargs):
        invitation = get_object_or_404(StaffInvitation, pk=pk)
        if self.kwargs.get("facility_id") and invitation.facility_id != self.kwargs["facility_id"]:
            raise NotFound()
        if not has_facility_role(request.user, invitation.facility, STAFF_ADMIN):
            raise PermissionDenied()
        if invitation.status != StaffInvitation.Status.PENDING:
            raise ValidationError({"status": "Only pending invitations can be revoked."})
        invitation.status = StaffInvitation.Status.REVOKED
        invitation.save(update_fields=["status"])
        audit(request.user, "staff.invitation_revoked", "StaffInvitation", pk, invitation.facility)
        return Response({"status": invitation.status})


class StaffMembershipDetailView(APIView):
    permission_classes = [permissions.IsAuthenticated]

    def patch(self, request, pk, **kwargs):
        membership = get_object_or_404(FacilityStaff.objects.select_related("facility"), pk=pk)
        if self.kwargs.get("facility_id") and membership.facility_id != self.kwargs["facility_id"]:
            raise NotFound()
        if not has_facility_role(request.user, membership.facility, STAFF_ADMIN):
            raise PermissionDenied()
        if membership.staff_role == FacilityStaff.Role.OWNER:
            raise ValidationError("Transfer ownership through platform administration.")
        if "is_active" not in request.data or not isinstance(request.data["is_active"], bool):
            raise ValidationError({"is_active": "A boolean is required."})
        membership.is_active = request.data["is_active"]
        previous_role = membership.staff_role
        role = request.data.get("staff_role", membership.staff_role)
        if role not in {FacilityStaff.Role.PHARMACY_MANAGER, FacilityStaff.Role.PHARMACIST, FacilityStaff.Role.INVENTORY_CLERK}:
            raise ValidationError({"staff_role": "Select a permitted non-owner role."})
        membership.staff_role = role
        membership.save(update_fields=["staff_role", "is_active", "updated_at"])
        audit(request.user, "staff.membership_updated", "FacilityStaff", pk, membership.facility, {"is_active": membership.is_active, "previous_role": previous_role, "staff_role": role})
        return Response(FacilityStaffSerializer(membership).data)

    def delete(self, request, pk, **kwargs):
        membership = get_object_or_404(FacilityStaff.objects.select_related("facility"), pk=pk)
        if self.kwargs.get("facility_id") and membership.facility_id != self.kwargs["facility_id"]:
            raise NotFound()
        if not has_facility_role(request.user, membership.facility, STAFF_ADMIN):
            raise PermissionDenied()
        if membership.staff_role == FacilityStaff.Role.OWNER:
            raise ValidationError("Owner membership cannot be removed here.")
        membership.is_active = False
        membership.save(update_fields=["is_active", "updated_at"])
        audit(request.user, "staff.membership_revoked", "FacilityStaff", pk, membership.facility)
        return Response(status=status.HTTP_204_NO_CONTENT)


class FacilityScopedAPIView(APIView):
    permission_classes = [permissions.IsAuthenticated]
    allowed_roles = set()

    def facility(self, request=None):
        request = request or self.request
        facility_id = request.query_params.get("facility_id") or request.data.get("facility_id") or getattr(self, "kwargs", {}).get("facility_id")
        memberships = active_memberships(request.user)
        if facility_id:
            facility = get_object_or_404(Facility, pk=facility_id, facility_type=Facility.FacilityType.PHARMACY)
        elif is_platform_admin(request.user):
            raise ValidationError({"facility_id": "Select a pharmacy."})
        else:
            facility_ids = list(memberships.values_list("facility_id", flat=True))
            owned_ids = list(Facility.objects.filter(owner=request.user, facility_type=Facility.FacilityType.PHARMACY).values_list("id", flat=True))
            facility_ids = list(set(facility_ids + owned_ids))
            if len(facility_ids) != 1:
                raise ValidationError({"facility_id": "Select one of your pharmacy memberships."})
            facility = get_object_or_404(Facility, pk=facility_ids[0])
        if not has_facility_role(request.user, facility, self.allowed_roles):
            raise PermissionDenied("You do not have this pharmacy permission.")
        return facility


class PharmacyFacilitySettingsView(APIView):
    permission_classes = [permissions.IsAuthenticated]

    def get_facility(self, request, facility_id):
        facility = get_object_or_404(Facility, pk=facility_id, facility_type=Facility.FacilityType.PHARMACY)
        if not has_facility_role(request.user, facility, STAFF_ADMIN):
            raise PermissionDenied()
        return facility

    def get(self, request, facility_id):
        return Response(FacilitySettingsSerializer(self.get_facility(request, facility_id)).data)

    def patch(self, request, facility_id):
        facility = self.get_facility(request, facility_id)
        serializer = FacilitySettingsSerializer(facility, data=request.data, partial=True)
        serializer.is_valid(raise_exception=True)
        previous = {key: getattr(facility, key) for key in serializer.validated_data}
        facility = serializer.save()
        audit(request.user, "facility.profile_updated", "Facility", facility.pk, facility, {"previous": previous, "new": serializer.validated_data})
        return Response(FacilitySettingsSerializer(facility).data)


class PharmacyDashboardView(FacilityScopedAPIView):
    allowed_roles = STAFF_ADMIN | {FacilityStaff.Role.PHARMACIST}

    def get(self, request):
        facility = self.facility()
        today = timezone.localdate()
        period = request.query_params.get("period", "30d")
        start_param = request.query_params.get("start_date")
        end_param = request.query_params.get("end_date")
        if start_param or end_param:
            try:
                start_date = date.fromisoformat(start_param) if start_param else today - timedelta(days=29)
                end_date = date.fromisoformat(end_param) if end_param else today
            except ValueError:
                raise ValidationError("Dates must use YYYY-MM-DD.")
        elif period == "today":
            start_date = end_date = today
        elif period == "7d":
            start_date, end_date = today - timedelta(days=6), today
        elif period == "30d":
            start_date, end_date = today - timedelta(days=29), today
        else:
            raise ValidationError({"period": "Use today, 7d, 30d, or provide a date range."})
        if end_date < start_date or (end_date - start_date).days > 366:
            raise ValidationError("The date range is invalid or exceeds one year.")

        orders = Order.objects.filter(facility=facility)
        ranged = orders.filter(created_at__date__gte=start_date, created_at__date__lte=end_date)
        order_counts = {row["status"]: row["total"] for row in ranged.values("status").annotate(total=Count("id"))}
        fulfilled = ranged.filter(status=Order.Status.DELIVERED)
        sales = fulfilled.aggregate(order_value=Sum("total"), paid=Sum("total", filter=Q(payment_status=Order.PaymentStatus.PAID)), outstanding=Sum("total", filter=Q(payment_status__in=[Order.PaymentStatus.UNPAID, Order.PaymentStatus.PENDING])))
        listings = FacilityMedicine.objects.filter(facility=facility)
        inventory = listings.aggregate(active_listings=Count("id", filter=Q(is_available=True)), stock_units=Sum("stock_quantity"), low_stock=Count("id", filter=Q(stock_quantity__gt=0, stock_quantity__lte=F("reorder_level"))), out_of_stock=Count("id", filter=Q(stock_quantity=0)))
        prescription_counts = {row["status"]: row["total"] for row in Prescription.objects.filter(facility=facility).values("status").annotate(total=Count("id"))}
        return Response({
            "facility_id": facility.pk,
            "facility_name": facility.name,
            "period": {"start_date": start_date.isoformat(), "end_date": end_date.isoformat()},
            "orders": {
                "total": ranged.count(),
                "pending": order_counts.get(Order.Status.PENDING, 0),
                "accepted": order_counts.get(Order.Status.ACCEPTED, 0),
                "preparing": order_counts.get(Order.Status.PREPARING, 0),
                "ready_for_dispatch": order_counts.get(Order.Status.READY_FOR_DISPATCH, 0),
                "completed": order_counts.get(Order.Status.DELIVERED, 0),
                "rejected": order_counts.get(Order.Status.REJECTED, 0),
                "cancelled": order_counts.get(Order.Status.CANCELLED, 0),
            },
            "sales": {"fulfilled_order_value": sales["order_value"] or 0, "paid_sales": sales["paid"] or 0, "outstanding_cash_on_delivery": sales["outstanding"] or 0},
            "today_sales": orders.filter(status=Order.Status.DELIVERED, created_at__date=today).aggregate(total=Sum("total"))["total"] or 0,
            "inventory": {"active_listings": inventory["active_listings"] or 0, "stock_units": inventory["stock_units"] or 0, "low_stock": inventory["low_stock"] or 0, "out_of_stock": inventory["out_of_stock"] or 0},
            "prescriptions": {"pending": prescription_counts.get(Prescription.Status.PENDING, 0), "approved": prescription_counts.get(Prescription.Status.APPROVED, 0), "rejected": prescription_counts.get(Prescription.Status.REJECTED, 0)},
            "recent_orders": OperationalOrderSerializer(orders.order_by("-created_at")[:5], many=True).data,
            "recent_inventory_movements": InventoryMovementSerializer(InventoryMovement.objects.filter(facility=facility).select_related("listing__medicine", "performed_by")[:5], many=True).data,
        })


class PharmacyDashboardSectionView(PharmacyDashboardView):
    section = "sales"

    def get(self, request):
        data = super().get(request).data
        if self.section == "sales":
            return Response({"period": data["period"], "sales": data["sales"], "today_sales": data["today_sales"]})
        if self.section == "orders":
            return Response({"period": data["period"], "orders": data["orders"], "recent_orders": data["recent_orders"]})
        return Response({"inventory": data["inventory"], "recent_inventory_movements": data["recent_inventory_movements"]})


class PharmacyDashboardSalesView(PharmacyDashboardSectionView):
    section = "sales"


class PharmacyDashboardOrdersView(PharmacyDashboardSectionView):
    section = "orders"


class PharmacyDashboardInventoryView(PharmacyDashboardSectionView):
    section = "inventory"


class PharmacyInventoryView(generics.ListCreateAPIView):
    permission_classes = [permissions.IsAuthenticated]
    serializer_class = InventoryListingSerializer
    pagination_class = StandardPageNumberPagination
    fixed_stock_status = None

    def get_facility(self):
        roles = INVENTORY_VIEW if self.request.method == "GET" else STAFF_ADMIN
        helper = FacilityScopedAPIView()
        helper.request = self.request
        helper.kwargs = getattr(self, "kwargs", {})
        helper.allowed_roles = roles
        return helper.facility(self.request)

    def get_queryset(self):
        facility = self.get_facility()
        queryset = FacilityMedicine.objects.filter(facility=facility).select_related("facility", "medicine", "medicine__category", "updated_by")
        status_filter = self.fixed_stock_status or self.request.query_params.get("stock_status")
        if status_filter == "LOW_STOCK":
            queryset = queryset.filter(stock_quantity__gt=0, stock_quantity__lte=F("reorder_level"))
        elif status_filter == "OUT_OF_STOCK":
            queryset = queryset.filter(stock_quantity=0)
        elif status_filter == "IN_STOCK":
            queryset = queryset.filter(stock_quantity__gt=F("reorder_level"))
        elif status_filter:
            raise ValidationError({"stock_status": "Use IN_STOCK, LOW_STOCK, or OUT_OF_STOCK."})
        search = self.request.query_params.get("search")
        if search:
            queryset = queryset.filter(Q(medicine__name__icontains=search) | Q(medicine__generic_name__icontains=search) | Q(sku__icontains=search))
        category_id = self.request.query_params.get("category")
        if category_id:
            queryset = queryset.filter(medicine__category_id=category_id)
        return queryset

    def create(self, request, *args, **kwargs):
        facility = self.get_facility()
        serializer = InventoryListingCreateSerializer(data=request.data)
        serializer.is_valid(raise_exception=True)
        data = serializer.validated_data
        listing, created = FacilityMedicine.objects.get_or_create(
            facility=facility,
            medicine=data["medicine"],
            defaults={"price": data["price"], "stock_quantity": 0, "reorder_level": data["reorder_level"], "sku": data.get("sku", ""), "updated_by": request.user},
        )
        if not created:
            raise ValidationError({"medicine_id": "This medicine is already listed by the pharmacy."})
        if data["opening_stock"]:
            change_stock(listing_id=listing.pk, actor=request.user, movement_type=InventoryMovement.Type.STOCK_RECEIVED, quantity=data["opening_stock"], reason="Opening stock during listing creation")
        audit(request.user, "inventory.listing_created", "FacilityMedicine", listing.pk, facility)
        return Response(InventoryListingSerializer(listing).data, status=status.HTTP_201_CREATED)


class LowStockInventoryView(PharmacyInventoryView):
    fixed_stock_status = "LOW_STOCK"
    http_method_names = ["get", "head", "options"]


class OutOfStockInventoryView(PharmacyInventoryView):
    fixed_stock_status = "OUT_OF_STOCK"
    http_method_names = ["get", "head", "options"]


class PharmacyInventoryDetailView(APIView):
    permission_classes = [permissions.IsAuthenticated]

    def get_object(self, request, pk, roles):
        listing = get_object_or_404(FacilityMedicine.objects.select_related("facility", "medicine", "medicine__category"), pk=pk)
        if self.kwargs.get("facility_id") and listing.facility_id != self.kwargs["facility_id"]:
            raise NotFound()
        if not has_facility_role(request.user, listing.facility, roles):
            raise PermissionDenied()
        return listing

    def get(self, request, pk, **kwargs):
        listing = self.get_object(request, pk, INVENTORY_VIEW)
        return Response(InventoryListingSerializer(listing).data)

    def patch(self, request, pk, **kwargs):
        listing = self.get_object(request, pk, STAFF_ADMIN)
        serializer = InventoryListingUpdateSerializer(listing, data=request.data, partial=True)
        serializer.is_valid(raise_exception=True)
        old_price = listing.price
        listing = serializer.save(updated_by=request.user)
        audit(request.user, "inventory.listing_updated", "FacilityMedicine", pk, listing.facility, {"old_price": str(old_price), "new_price": str(listing.price)})
        return Response(InventoryListingSerializer(listing).data)


class StockAdjustmentView(APIView):
    permission_classes = [permissions.IsAuthenticated]

    def post(self, request, pk, **kwargs):
        listing = get_object_or_404(FacilityMedicine.objects.select_related("facility"), pk=pk)
        if self.kwargs.get("facility_id") and listing.facility_id != self.kwargs["facility_id"]:
            raise NotFound()
        if not has_facility_role(request.user, listing.facility, INVENTORY_EDIT):
            raise PermissionDenied()
        serializer = StockAdjustmentSerializer(data=request.data)
        serializer.is_valid(raise_exception=True)
        data = serializer.validated_data
        updated, movement = change_stock(
            listing_id=pk,
            actor=request.user,
            movement_type=data["movement_type"],
            quantity=data.get("quantity", 1),
            target_quantity=data.get("target_quantity"),
            reason=data["reason"],
            reference=data.get("reference", ""),
        )
        return Response({"listing": InventoryListingSerializer(updated).data, "movement": InventoryMovementSerializer(movement).data})


class StockReceiptView(StockAdjustmentView):
    def post(self, request, pk, **kwargs):
        listing = get_object_or_404(FacilityMedicine.objects.select_related("facility"), pk=pk)
        if self.kwargs.get("facility_id") and listing.facility_id != self.kwargs["facility_id"]:
            raise NotFound()
        if not has_facility_role(request.user, listing.facility, INVENTORY_EDIT):
            raise PermissionDenied()
        data = request.data.copy()
        if not data.get("quantity"):
            raise ValidationError({"quantity": "A positive received quantity is required."})
        data["movement_type"] = InventoryMovement.Type.STOCK_RECEIVED
        serializer = StockAdjustmentSerializer(data=data)
        serializer.is_valid(raise_exception=True)
        values = serializer.validated_data
        updated, movement = change_stock(
            listing_id=pk, actor=request.user, movement_type=InventoryMovement.Type.STOCK_RECEIVED,
            quantity=values["quantity"], reason=values["reason"], reference=values.get("reference", ""),
        )
        return Response({"listing": InventoryListingSerializer(updated).data, "movement": InventoryMovementSerializer(movement).data})


class InventoryMovementListView(generics.ListAPIView):
    permission_classes = [permissions.IsAuthenticated]
    serializer_class = InventoryMovementSerializer
    pagination_class = StandardPageNumberPagination

    def get_queryset(self):
        listing = get_object_or_404(FacilityMedicine.objects.select_related("facility"), pk=self.kwargs["pk"])
        if self.kwargs.get("facility_id") and listing.facility_id != self.kwargs["facility_id"]:
            raise NotFound()
        if not has_facility_role(self.request.user, listing.facility, INVENTORY_VIEW):
            raise PermissionDenied()
        return InventoryMovement.objects.filter(listing=listing).select_related("listing__medicine", "performed_by")


class PharmacyOrderListView(generics.ListAPIView):
    permission_classes = [permissions.IsAuthenticated]
    serializer_class = OperationalOrderSerializer
    pagination_class = StandardPageNumberPagination

    def get_queryset(self):
        facility_helper = FacilityScopedAPIView()
        facility_helper.request = self.request
        facility_helper.kwargs = getattr(self, "kwargs", {})
        facility_helper.allowed_roles = ORDER_ROLES
        facility = facility_helper.facility(self.request)
        queryset = Order.objects.filter(facility=facility).select_related("user", "facility", "prescription").prefetch_related("items")
        status_filter = self.request.query_params.get("status")
        if status_filter:
            queryset = queryset.filter(status=status_filter)
        search = self.request.query_params.get("search")
        if search:
            queryset = queryset.filter(Q(order_number__icontains=search) | Q(user__username__icontains=search) | Q(user__email__icontains=search))
        return queryset


class PharmacyOrderDetailView(APIView):
    permission_classes = [permissions.IsAuthenticated]

    def get_order(self, request, pk):
        order = get_object_or_404(Order.objects.select_related("facility", "user", "prescription").prefetch_related("items"), pk=pk)
        if self.kwargs.get("facility_id") and order.facility_id != self.kwargs["facility_id"]:
            raise NotFound()
        if not has_facility_role(request.user, order.facility, ORDER_ROLES):
            raise PermissionDenied()
        return order

    def get(self, request, pk, **kwargs):
        return Response(OperationalOrderSerializer(self.get_order(request, pk)).data)

    def post(self, request, pk, action, **kwargs):
        order = self.get_order(request, pk)
        role = membership_for(request.user, order.facility)
        if not is_platform_admin(request.user) and role not in ORDER_ROLES:
            raise PermissionDenied()
        targets = {
            "accept": Order.Status.ACCEPTED,
            "reject": Order.Status.REJECTED,
            "cancel": Order.Status.CANCELLED,
            "start-preparation": Order.Status.PREPARING,
            "prepare": Order.Status.PREPARING,
            "ready-for-dispatch": Order.Status.READY_FOR_DISPATCH,
            "ready": Order.Status.READY_FOR_DISPATCH,
        }
        if action not in targets:
            raise NotFound()
        if action == "accept" and role == FacilityStaff.Role.PHARMACIST and order.prescription_id and order.prescription.status != Prescription.Status.APPROVED:
            raise ValidationError({"prescription": "The required prescription must be approved before acceptance."})
        serializer = TransitionSerializer(data=request.data)
        serializer.is_valid(raise_exception=True)
        with transaction.atomic():
            order = Order.objects.select_for_update().get(pk=order.pk)
            operational_order_transition(order, request.user, targets[action], serializer.validated_data.get("reason", ""))
        order.refresh_from_db()
        return Response(OperationalOrderSerializer(order).data)


class PharmacyPrescriptionListView(generics.ListAPIView):
    permission_classes = [permissions.IsAuthenticated]
    serializer_class = PrescriptionReviewSerializer
    pagination_class = StandardPageNumberPagination

    def get_queryset(self):
        helper = FacilityScopedAPIView()
        helper.request = self.request
        helper.kwargs = getattr(self, "kwargs", {})
        helper.allowed_roles = {FacilityStaff.Role.PHARMACIST}
        facility = helper.facility(self.request)
        queryset = Prescription.objects.filter(facility=facility).select_related("user", "facility", "reviewed_by")
        status_filter = self.request.query_params.get("status")
        return queryset.filter(status=status_filter) if status_filter else queryset


class PharmacyPrescriptionDetailView(APIView):
    permission_classes = [permissions.IsAuthenticated]

    def get_prescription(self, request, pk):
        prescription = get_object_or_404(Prescription.objects.select_related("facility", "user"), pk=pk)
        if self.kwargs.get("facility_id") and prescription.facility_id != self.kwargs["facility_id"]:
            raise NotFound()
        if not prescription.facility_id or not has_facility_role(request.user, prescription.facility, {FacilityStaff.Role.PHARMACIST}):
            raise PermissionDenied()
        return prescription

    def get(self, request, pk, **kwargs):
        if self.kwargs.get("file_action"):
            return self.get_file(request, pk)
        return Response(PrescriptionReviewSerializer(self.get_prescription(request, pk)).data)

    def get_file(self, request, pk):
        prescription = self.get_prescription(request, pk)
        return FileResponse(prescription.file.open("rb"), as_attachment=False, filename=prescription.original_filename or "prescription")

    @transaction.atomic
    def post(self, request, pk, decision, **kwargs):
        prescription = get_object_or_404(Prescription.objects.select_for_update(of=("self",)).select_related("facility", "user"), pk=pk)
        if self.kwargs.get("facility_id") and prescription.facility_id != self.kwargs["facility_id"]:
            raise NotFound()
        if not prescription.facility_id or not has_facility_role(request.user, prescription.facility, {FacilityStaff.Role.PHARMACIST}):
            raise PermissionDenied()
        if decision not in {Prescription.Status.UNDER_REVIEW, Prescription.Status.APPROVED, Prescription.Status.REJECTED}:
            raise NotFound()
        if prescription.status not in {Prescription.Status.PENDING, Prescription.Status.UNDER_REVIEW}:
            raise ValidationError({"status": "Only pending or in-review prescriptions can be reviewed."})
        if decision == Prescription.Status.UNDER_REVIEW:
            if prescription.status != Prescription.Status.PENDING:
                raise ValidationError({"status": "This prescription is already being reviewed."})
            prescription.status = decision
            prescription.reviewed_by = request.user
            prescription.save(update_fields=["status", "reviewed_by", "updated_at"])
            audit(request.user, "prescription.under_review", "Prescription", pk, prescription.facility)
            return Response(PrescriptionReviewSerializer(prescription).data)
        serializer = PrescriptionDecisionSerializer(data=request.data, context={"decision": decision})
        serializer.is_valid(raise_exception=True)
        prescription.status = decision
        prescription.review_note = serializer.validated_data.get("review_note", "").strip()
        prescription.reviewed_by = request.user
        prescription.reviewed_at = timezone.now()
        prescription.save(update_fields=["status", "review_note", "reviewed_by", "reviewed_at", "updated_at"])
        audit(request.user, f"prescription.{decision.lower()}", "Prescription", pk, prescription.facility)
        notify(prescription.user, f"PRESCRIPTION_{decision}", "Prescription reviewed", prescription.review_note or f"Your prescription was {decision.lower()}.", prescription.facility, prescription)
        return Response(PrescriptionReviewSerializer(prescription).data)


class NotificationListView(generics.ListAPIView):
    permission_classes = [permissions.IsAuthenticated]
    serializer_class = NotificationSerializer
    pagination_class = StandardPageNumberPagination

    def get_queryset(self):
        queryset = Notification.objects.filter(recipient=self.request.user)
        unread = self.request.query_params.get("unread")
        return queryset.filter(is_read=False) if unread == "true" else queryset


class UnreadNotificationCountView(APIView):
    permission_classes = [permissions.IsAuthenticated]

    def get(self, request):
        return Response({"unread_count": Notification.objects.filter(recipient=request.user, is_read=False).count()})


class MarkNotificationReadView(APIView):
    permission_classes = [permissions.IsAuthenticated]

    def post(self, request, pk):
        notification = get_object_or_404(Notification, pk=pk, recipient=request.user)
        if not notification.is_read:
            notification.is_read = True
            notification.read_at = timezone.now()
            notification.save(update_fields=["is_read", "read_at"])
        return Response({"id": notification.pk, "is_read": True})


class MarkAllNotificationsReadView(APIView):
    permission_classes = [permissions.IsAuthenticated]

    def post(self, request):
        updated = Notification.objects.filter(recipient=request.user, is_read=False).update(is_read=True, read_at=timezone.now())
        return Response({"updated": updated})


class FacilityAuditLogListView(generics.ListAPIView):
    permission_classes = [permissions.IsAuthenticated]
    serializer_class = AuditLogSerializer
    pagination_class = StandardPageNumberPagination

    def get_queryset(self):
        helper = FacilityScopedAPIView()
        helper.request = self.request
        helper.kwargs = getattr(self, "kwargs", {})
        helper.allowed_roles = STAFF_ADMIN | {FacilityStaff.Role.PHARMACIST}
        facility = helper.facility(self.request)
        return AuditLog.objects.filter(facility=facility).select_related("actor")


class PlatformAuditLogListView(generics.ListAPIView):
    permission_classes = [permissions.IsAuthenticated]
    serializer_class = AuditLogSerializer
    pagination_class = StandardPageNumberPagination
    queryset = AuditLog.objects.select_related("actor", "facility")

    def get_permissions(self):
        return [permissions.IsAuthenticated()]

    def list(self, request, *args, **kwargs):
        if not is_platform_admin(request.user):
            raise PermissionDenied()
        return super().list(request, *args, **kwargs)
