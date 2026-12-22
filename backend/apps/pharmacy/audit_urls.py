from django.urls import path
from .views import PlatformAuditLogListView

urlpatterns = [path("", PlatformAuditLogListView.as_view(), name="platform-audit-logs")]
