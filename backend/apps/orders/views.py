from django.db import transaction
from django.http import FileResponse
from django.shortcuts import get_object_or_404

from rest_framework import generics, permissions, status
from rest_framework.parsers import MultiPartParser, FormParser
from rest_framework.response import Response
from rest_framework.views import APIView
from api.pagination import StandardPageNumberPagination

from .models import Prescription, Order, OrderItem
from .serializers import (
    PrescriptionSerializer,
    OrderCreateSerializer,
    OrderReadSerializer,
)


class PrescriptionListCreateView(generics.ListCreateAPIView):
    serializer_class = PrescriptionSerializer
    permission_classes = [permissions.IsAuthenticated]
    parser_classes = [MultiPartParser, FormParser]
    pagination_class = StandardPageNumberPagination

    def get_queryset(self):
        return Prescription.objects.filter(user=self.request.user).order_by(
            "-created_at"
        )

    def perform_create(self, serializer):
        serializer.save(user=self.request.user)


class PrescriptionDetailView(generics.RetrieveAPIView):
    serializer_class = PrescriptionSerializer
    permission_classes = [permissions.IsAuthenticated]

    def get_queryset(self):
        return Prescription.objects.filter(user=self.request.user)


class PrescriptionFileView(generics.GenericAPIView):
    permission_classes = [permissions.IsAuthenticated]

    def get_queryset(self):
        queryset = Prescription.objects.select_related("user", "facility")
        user = self.request.user
        if user.is_superuser:
            return queryset
        profile = getattr(user, "profile", None)
        if profile and profile.role == "PLATFORM_ADMIN":
            return queryset
        if profile and profile.role in {"PHARMACIST", "PHARMACY_ADMIN"}:
            return queryset.filter(facility__in=profile.assigned_facilities.all())
        return queryset.filter(user=user)

    def get(self, request, pk):
        prescription = get_object_or_404(self.get_queryset(), pk=pk)
        return FileResponse(
            prescription.file.open("rb"),
            as_attachment=True,
            filename=prescription.original_filename or "prescription",
        )


class OrderListCreateView(generics.ListCreateAPIView):
    permission_classes = [permissions.IsAuthenticated]
    pagination_class = StandardPageNumberPagination

    def get_queryset(self):
        return (
            Order.objects.filter(user=self.request.user)
            .select_related("facility", "prescription")
            .prefetch_related("items")
        )

    def get_serializer_class(self):
        if self.request.method == "POST":
            return OrderCreateSerializer

        return OrderReadSerializer

    def create(self, request, *args, **kwargs):
        serializer = self.get_serializer(data=request.data)
        serializer.is_valid(raise_exception=True)
        order = serializer.save()

        return Response(
            OrderReadSerializer(order).data,
            status=status.HTTP_201_CREATED,
        )


class OrderDetailView(generics.RetrieveAPIView):
    serializer_class = OrderReadSerializer
    permission_classes = [permissions.IsAuthenticated]

    def get_queryset(self):
        return (
            Order.objects.filter(user=self.request.user)
            .select_related("facility", "prescription")
            .prefetch_related("items")
        )


class CancelOrderView(APIView):
    permission_classes = [permissions.IsAuthenticated]

    @transaction.atomic
    def post(self, request, pk):
        order = get_object_or_404(
            Order.objects.select_for_update(),
            pk=pk,
            user=request.user,
        )

        if order.status != Order.Status.PENDING:
            return Response(
                {"detail": ("Only pending orders can be cancelled by the customer.")},
                status=status.HTTP_400_BAD_REQUEST,
            )

        items = OrderItem.objects.select_related("listing").filter(order=order)

        for item in items:
            listing = item.listing
            if listing is None:
                continue
            listing.stock_quantity += item.quantity
            listing.is_available = True
            listing.save(
                update_fields=[
                    "stock_quantity",
                    "is_available",
                    "updated_at",
                ]
            )

        order.status = Order.Status.CANCELLED
        order.save(update_fields=["status", "updated_at"])

        return Response(
            OrderReadSerializer(order).data,
            status=status.HTTP_200_OK,
        )
