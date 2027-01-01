# Phase 4 payments API

All customer routes use the existing Bearer JWT authentication. Currency is KES.

* `POST /api/v1/payments/initiate/` with `{ "order_id": 12, "phone_number": "0712345678" }` creates a server-priced M-Pesa STK request. Returns the payment reference/status and Safaricom customer message.
* `GET /api/v1/payments/history/` lists the authenticated customer's payments.
* `GET /api/v1/payments/<uuid-reference>/` returns current status.
* `POST /api/v1/payments/<uuid-reference>/refund/` with optional `amount` and `reason` requests a refund.
* `POST /api/v1/payments/orders/<order-id>/collect-cod/` records authorized pharmacy staff collection.
* `GET /api/v1/payments/reports/?facility_id=1&start=YYYY-MM-DD&end=YYYY-MM-DD` provides scoped totals.
* `POST /api/v1/payments/mpesa/callback/` is the public Daraja callback; it acknowledges quickly and idempotently matches CheckoutRequestID, amount, and receipt.

Statuses are PENDING, SUCCEEDED, FAILED, and REFUNDED. Refunds move REQUESTED → APPROVED/REJECTED; external reversal execution and completion reconciliation require a configured Daraja B2C/reversal product and are not enabled by STK Push credentials alone. A STK acceptance is never treated as payment success.
