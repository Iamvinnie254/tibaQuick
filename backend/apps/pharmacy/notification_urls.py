from django.urls import path
from .views import MarkAllNotificationsReadView, MarkNotificationReadView, NotificationListView, UnreadNotificationCountView

urlpatterns = [
    path("", NotificationListView.as_view(), name="notifications"),
    path("unread-count/", UnreadNotificationCountView.as_view(), name="notifications-unread-count"),
    path("mark-all-read/", MarkAllNotificationsReadView.as_view(), name="notifications-mark-all-read"),
    path("<int:pk>/mark-read/", MarkNotificationReadView.as_view(), name="notification-mark-read"),
]
