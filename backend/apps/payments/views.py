from decimal import Decimal
from django.db import transaction
from django.shortcuts import get_object_or_404
from rest_framework import generics, permissions, serializers
from rest_framework.response import Response
from rest_framework.views import APIView
from apps.orders.models import Order
from .models import CashCollection, LedgerEntry, Payment, PaymentEvent, Refund
from .services.daraja import DarajaError, normalize_phone, stk_push


class InitiateSerializer(serializers.Serializer):
    order_id = serializers.IntegerField()
    phone_number = serializers.CharField(max_length=20)


class PaymentSerializer(serializers.ModelSerializer):
    class Meta:
        model = Payment
        fields = ("reference", "order", "amount", "phone_number", "status", "receipt_number", "result_description", "created_at")


class InitiatePaymentView(APIView):
    def post(self, request):
        data = InitiateSerializer(data=request.data)
        data.is_valid(raise_exception=True)
        order = get_object_or_404(Order, pk=data.validated_data["order_id"], user=request.user)
        if order.status in {Order.Status.CANCELLED, Order.Status.REJECTED} or order.payment_status == Order.PaymentStatus.PAID:
            return Response({"detail": "This order is not eligible for payment."}, status=400)
        if order.payment_method not in {Order.PaymentMethod.CASH, Order.PaymentMethod.CASH_ON_DELIVERY}:
            return Response({"detail": "Unsupported payment method."}, status=400)
        try:
            phone = normalize_phone(data.validated_data["phone_number"])
        except ValueError as exc:
            return Response({"phone_number": str(exc)}, status=400)
        with transaction.atomic():
            order = Order.objects.select_for_update().get(pk=order.pk)
            if order.payments.filter(status=Payment.Status.PENDING).exists():
                return Response({"detail": "A payment attempt is already pending."}, status=409)
            payment = Payment.objects.create(order=order, amount=order.total, phone_number=phone)
            try:
                body, result = stk_push(payment)
            except DarajaError as exc:
                payment.status = Payment.Status.FAILED
                payment.result_description = str(exc)
                payment.save(update_fields=["status", "result_description", "updated_at"])
                return Response({"detail": str(exc)}, status=503)
            payment.request_payload = body
            payment.response_payload = result
            payment.merchant_request_id = result.get("MerchantRequestID", "")
            payment.checkout_request_id = result.get("CheckoutRequestID") or None
            if result.get("ResponseCode") != "0" or not payment.checkout_request_id:
                payment.status = Payment.Status.FAILED
                payment.result_description = result.get("ResponseDescription", "STK push was not accepted")
            payment.save()
            PaymentEvent.objects.create(payment=payment, kind="STK_INITIATED", payload=result)
            return Response({"payment": PaymentSerializer(payment).data, "message": result.get("CustomerMessage", "Payment request sent")})


class MpesaCallbackView(APIView):
    authentication_classes = []
    permission_classes = [permissions.AllowAny]

    def post(self, request):
        try:
            callback = request.data["Body"]["stkCallback"]
            checkout_id = callback["CheckoutRequestID"]
            result_code = int(callback["ResultCode"])
        except (KeyError, TypeError, ValueError):
            return Response({"ResultCode": 0, "ResultDesc": "Accepted"})
        with transaction.atomic():
            payment = Payment.objects.select_for_update().filter(checkout_request_id=checkout_id).first()
            if payment:
                payment.callback_payload = request.data
                payment.result_code = result_code
                payment.result_description = callback.get("ResultDesc", "")
                if result_code == 0 and payment.status != Payment.Status.SUCCEEDED:
                    metadata = {x.get("Name"): x.get("Value") for x in callback.get("CallbackMetadata", {}).get("Item", [])}
                    amount = Decimal(str(metadata.get("Amount", "0")))
                    receipt = str(metadata.get("MpesaReceiptNumber", ""))
                    if amount == payment.amount and receipt:
                        payment.status = Payment.Status.SUCCEEDED
                        payment.receipt_number = receipt
                        payment.order.payment_status = Order.PaymentStatus.PAID
                        payment.order.payment_method = "MPESA"
                        payment.order.save(update_fields=["payment_status", "payment_method", "updated_at"])
                    else:
                        payment.result_description = "Callback amount or receipt validation failed."
                elif result_code != 0:
                    payment.status = Payment.Status.FAILED
                payment.save()
                PaymentEvent.objects.create(payment=payment, kind="CALLBACK", payload=request.data)
        return Response({"ResultCode": 0, "ResultDesc": "Accepted"})


class PaymentListView(generics.ListAPIView):
    serializer_class = PaymentSerializer
    def get_queryset(self):
        return Payment.objects.filter(order__user=self.request.user).select_related("order")


class RefundRequestView(APIView):
    def post(self, request, reference):
        payment = get_object_or_404(Payment, reference=reference, order__user=request.user, status=Payment.Status.SUCCEEDED)
        amount = Decimal(str(request.data.get("amount", payment.amount)))
        if amount <= 0 or amount + sum((x.amount for x in payment.refunds.filter(status__in=[Refund.Status.REQUESTED, Refund.Status.APPROVED, Refund.Status.COMPLETED])), Decimal("0")) > payment.amount:
            return Response({"detail": "Refund amount exceeds the refundable balance."}, status=400)
        refund = Refund.objects.create(payment=payment, requested_by=request.user, amount=amount, reason=str(request.data.get("reason", "Customer request"))[:500])
        return Response({"id": refund.pk, "status": refund.status}, status=201)


class PaymentStatusView(APIView):
    def get(self, request, reference):
        payment = get_object_or_404(Payment, reference=reference, order__user=request.user)
        return Response(PaymentSerializer(payment).data)


class CollectCashView(APIView):
    def post(self, request, order_id):
        order = get_object_or_404(Order, pk=order_id)
        profile = getattr(request.user, "profile", None)
        if not (request.user.is_superuser or (profile and profile.role == "PLATFORM_ADMIN") or (profile and profile.assigned_facilities.filter(pk=order.facility_id).exists()) or order.facility.staff_memberships.filter(user=request.user, is_active=True, staff_role__in=["OWNER", "PHARMACY_MANAGER", "PHARMACIST"]).exists()):
            return Response({"detail": "Not authorized to collect this order."}, status=403)
        with transaction.atomic():
            order = Order.objects.select_for_update().get(pk=order_id)
            if order.payment_status == Order.PaymentStatus.PAID or hasattr(order, "cash_collection"):
                return Response({"detail": "This order has already been collected."}, status=409)
            if order.payment_method not in {Order.PaymentMethod.CASH, Order.PaymentMethod.CASH_ON_DELIVERY}:
                return Response({"detail": "Order is not a cash-on-delivery order."}, status=400)
            collection = CashCollection.objects.create(order=order, collected_by=request.user, amount=order.total, reference=str(request.data.get("reference", ""))[:64])
            order.payment_status = Order.PaymentStatus.PAID
            order.save(update_fields=["payment_status", "updated_at"])
            LedgerEntry.objects.create(order=order, facility=order.facility, kind=LedgerEntry.Kind.COD, amount=collection.amount)
            PaymentEvent.objects.create(kind="COD_COLLECTED", payload={"order_id": order.pk, "amount": str(collection.amount), "actor_id": request.user.pk})
        return Response({"status": "COLLECTED", "amount": str(collection.amount)}, status=201)


class RefundDecisionView(APIView):
    def post(self, request, refund_id):
        refund = get_object_or_404(Refund.objects.select_related("payment__order__facility"), pk=refund_id)
        profile = getattr(request.user, "profile", None)
        allowed = request.user.is_superuser or (profile and profile.role == "PLATFORM_ADMIN") or (profile and profile.assigned_facilities.filter(pk=refund.payment.order.facility_id).exists())
        if not allowed:
            return Response({"detail": "Not authorized to review this refund."}, status=403)
        action = request.data.get("action")
        if refund.status != Refund.Status.REQUESTED or action not in {"approve", "reject"}:
            return Response({"detail": "Refund is not awaiting a valid decision."}, status=400)
        refund.status = Refund.Status.APPROVED if action == "approve" else Refund.Status.REJECTED
        refund.save(update_fields=["status", "updated_at"])
        return Response({"id": refund.pk, "status": refund.status})


class FinancialReportView(APIView):
    def get(self, request):
        from django.db.models import Sum
        profile = getattr(request.user, "profile", None)
        facility_id = request.query_params.get("facility_id")
        if request.user.is_superuser or (profile and profile.role == "PLATFORM_ADMIN"):
            orders = Order.objects.all()
        elif profile and profile.assigned_facilities.exists():
            orders = Order.objects.filter(facility__in=profile.assigned_facilities.all())
        else:
            orders = Order.objects.filter(facility__staff_memberships__user=request.user, facility__staff_memberships__is_active=True)
        if facility_id:
            orders = orders.filter(facility_id=facility_id)
        start, end = request.query_params.get("start"), request.query_params.get("end")
        if start: orders = orders.filter(created_at__date__gte=start)
        if end: orders = orders.filter(created_at__date__lte=end)
        paid_orders = orders.filter(payment_status=Order.PaymentStatus.PAID)
        mpesa = Payment.objects.filter(order__in=paid_orders, status=Payment.Status.SUCCEEDED).aggregate(total=Sum("amount"))["total"] or Decimal("0")
        cod = CashCollection.objects.filter(order__in=paid_orders).aggregate(total=Sum("amount"))["total"] or Decimal("0")
        refunds = Refund.objects.filter(payment__order__in=orders, status=Refund.Status.COMPLETED).aggregate(total=Sum("amount"))["total"] or Decimal("0")
        return Response({"currency": "KES", "paid_order_value": str(paid_orders.aggregate(total=Sum("total"))["total"] or 0), "mpesa_collections": str(mpesa), "cod_collections": str(cod), "completed_refunds": str(refunds), "net_collections": str(mpesa + cod - refunds), "outstanding_cod": str(orders.filter(payment_method__in=["CASH", "CASH_ON_DELIVERY"], payment_status__in=["UNPAID", "PENDING"]).aggregate(total=Sum("total"))["total"] or 0)})
