from django.db.models import Q
from rest_framework import generics, permissions
from api.pagination import StandardPageNumberPagination

from apps.facilities.models import Facility

from .models import Medicine, MedicineCategory, FacilityMedicine
from .serializers import (
    MedicineCategorySerializer,
    MedicineSerializer,
    FacilityMedicineSerializer,
)


class MedicineCategoryListView(generics.ListAPIView):
    serializer_class = MedicineCategorySerializer
    permission_classes = [permissions.AllowAny]
    pagination_class = StandardPageNumberPagination
    queryset = MedicineCategory.objects.filter(is_active=True)


class MedicineListView(generics.ListAPIView):
    serializer_class = MedicineSerializer
    permission_classes = [permissions.AllowAny]
    pagination_class = StandardPageNumberPagination

    def get_queryset(self):
        queryset = Medicine.objects.filter(is_active=True).select_related("category")

        search = self.request.query_params.get("search")
        category = self.request.query_params.get("category")
        prescription = self.request.query_params.get("prescription")

        if search:
            queryset = queryset.filter(
                Q(name__icontains=search)
                | Q(generic_name__icontains=search)
                | Q(brand_name__icontains=search)
                | Q(strength__icontains=search)
                | Q(description__icontains=search)
            )

        if category:
            queryset = queryset.filter(category_id=category)

        if prescription in ("true", "false"):
            queryset = queryset.filter(requires_prescription=(prescription == "true"))

        return queryset


class MedicineDetailView(generics.RetrieveAPIView):
    serializer_class = MedicineSerializer
    permission_classes = [permissions.AllowAny]
    queryset = Medicine.objects.filter(is_active=True).select_related("category")


class FacilityMedicineListView(generics.ListAPIView):
    serializer_class = FacilityMedicineSerializer
    permission_classes = [permissions.AllowAny]
    pagination_class = StandardPageNumberPagination

    def get_queryset(self):
        queryset = FacilityMedicine.objects.filter(
            facility__is_active=True,
            facility__is_verified=True,
            medicine__is_active=True,
            is_available=True,
            stock_quantity__gt=0,
        ).select_related(
            "facility",
            "medicine",
            "medicine__category",
        )

        facility_id = self.kwargs["facility_id"]
        queryset = queryset.filter(facility_id=facility_id)

        search = self.request.query_params.get("search")

        if search:
            queryset = queryset.filter(
                Q(medicine__name__icontains=search)
                | Q(medicine__generic_name__icontains=search)
                | Q(medicine__brand_name__icontains=search)
            )

        return queryset


class FacilityMedicineDetailView(generics.RetrieveAPIView):
    serializer_class = FacilityMedicineSerializer
    permission_classes = [permissions.AllowAny]

    queryset = FacilityMedicine.objects.filter(
        facility__is_active=True,
        facility__is_verified=True,
        medicine__is_active=True,
        is_available=True,
        stock_quantity__gt=0,
    ).select_related("facility", "medicine", "medicine__category")
