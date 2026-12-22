from django.urls import path

from .views import (
    MedicineCategoryListView,
    MedicineListView,
    MedicineDetailView,
    FacilityMedicineListView,
    FacilityMedicineDetailView,
)

urlpatterns = [
    path("categories/", MedicineCategoryListView.as_view()),
    path("medicines/", MedicineListView.as_view()),
    path("medicines/<int:pk>/", MedicineDetailView.as_view()),
    path(
        "facilities/<int:facility_id>/medicines/",
        FacilityMedicineListView.as_view(),
    ),
    path(
        "listings/<int:pk>/",
        FacilityMedicineDetailView.as_view(),
    ),
]
