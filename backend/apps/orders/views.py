from django.db import transaction
from django.http import FileResponse
from django.shortcuts import get_object_or_404

from rest_framework import generics, permissions, status
from rest_framework.parsers import MultiPartParser, FormParser
from rest_framework.response import Response
from rest_framework.views import APIView
from api.pagination import StandardPageNumberPagination
from apps.pharmacy.models import InventoryMovement
from apps.pharmacy.services import audit, change_stock, notify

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
            if not item.listing_id:
                continue
            change_stock(
                listing_id=item.listing_id,
                actor=request.user,
                movement_type=InventoryMovement.Type.STOCK_RETURNED,
                quantity=item.quantity,
                reason=f"Customer cancelled order {order.order_number}",
                reference=order.order_number,
            )

        order.status = Order.Status.CANCELLED
        order.status_updated_by = request.user
        order.save(update_fields=["status", "status_updated_by", "updated_at"])
        audit(request.user, "order.cancelled", "Order", order.pk, order.facility)
        notify(order.user, "ORDER_CANCELLED", "Order cancelled", f"Order {order.order_number} was cancelled.", order.facility, order)

        return Response(
            OrderReadSerializer(order).data,
            status=status.HTTP_200_OK,
        )
