from django.urls import path
from .views import CollectCashView, FinancialReportView, InitiatePaymentView, MpesaCallbackView, PaymentListView, PaymentStatusView, RefundDecisionView, RefundRequestView

urlpatterns = [
    path("initiate/", InitiatePaymentView.as_view()),
    path("history/", PaymentListView.as_view()),
    path("<uuid:reference>/", PaymentStatusView.as_view()),
    path("<uuid:reference>/refund/", RefundRequestView.as_view()),
    path("refunds/<int:refund_id>/decision/", RefundDecisionView.as_view()),
    path("orders/<int:order_id>/collect-cod/", CollectCashView.as_view()),
    path("reports/", FinancialReportView.as_view()),
    path("mpesa/callback/", MpesaCallbackView.as_view()),
]
