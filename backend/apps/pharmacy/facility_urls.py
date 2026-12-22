from django.urls import path

from .views import (
    AcceptInvitationByTokenView,
    AcceptInvitationView,
    ApplicationDecisionView,
    ApplicationDocumentView,
    PharmacyApplicationDetailView,
    PharmacyApplicationsView,
    RevokeInvitationView,
    StaffInvitationListCreateView,
    StaffListCreateView,
    StaffMembershipDetailView,
    StartApplicationReviewView,
    SubmitApplicationView,
)

urlpatterns = [
    path("applications/", PharmacyApplicationsView.as_view()),
    path("applications/<int:pk>/", PharmacyApplicationDetailView.as_view()),
    path("applications/<int:pk>/submit/", SubmitApplicationView.as_view()),
    path("applications/<int:pk>/start-review/", StartApplicationReviewView.as_view()),
    path("applications/<int:pk>/approve/", ApplicationDecisionView.as_view(), {"decision": "APPROVED"}),
    path("applications/<int:pk>/reject/", ApplicationDecisionView.as_view(), {"decision": "REJECTED"}),
    path("applications/<int:pk>/document/", ApplicationDocumentView.as_view()),
    path("<int:facility_id>/staff/", StaffListCreateView.as_view()),
    path("<int:facility_id>/staff/<int:pk>/", StaffMembershipDetailView.as_view()),
    path("<int:facility_id>/staff/invitations/", StaffInvitationListCreateView.as_view()),
    path("<int:facility_id>/staff/invitations/<int:pk>/revoke/", RevokeInvitationView.as_view()),
    path("staff-invitations/accept/", AcceptInvitationByTokenView.as_view()),
]
