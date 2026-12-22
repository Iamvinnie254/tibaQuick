from django.urls import path

from .views import (
    PrescriptionListCreateView,
    PrescriptionDetailView,
    PrescriptionFileView,
    OrderListCreateView,
    OrderDetailView,
    CancelOrderView,
)

urlpatterns = [
    path("prescriptions/", PrescriptionListCreateView.as_view()),
    path("prescriptions/<int:pk>/", PrescriptionDetailView.as_view()),
    path("prescriptions/<int:pk>/file/", PrescriptionFileView.as_view()),
    path("", OrderListCreateView.as_view()),
    path("<int:pk>/", OrderDetailView.as_view()),
    path("<int:pk>/cancel/", CancelOrderView.as_view()),
]
