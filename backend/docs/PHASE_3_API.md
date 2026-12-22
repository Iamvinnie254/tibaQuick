# Phase 3 API quick reference

All endpoints use the `/api/v1/` prefix and Bearer JWT authentication. List endpoints use the project's standard paginated response (`count`, `next`, `previous`, `results`). DRF validation errors return field keyed `400` responses, unauthenticated calls return `401`, and facility permission failures return `403`.

| Area | Endpoint | Access |
| --- | --- | --- |
| Onboarding | `GET/POST /pharmacy/applications/` | Applicant; platform admin can list all |
| Onboarding | `PATCH /pharmacy/applications/{id}/`, `POST .../{id}/submit/` | Applicant, draft/rejected only |
| Onboarding | `POST /pharmacy/applications/{id}/start-review/`, `/approve/`, `/reject/` | Platform admin; rejection requires `{"review_note":"..."}` |
| Onboarding | Equivalent application routes under `/facilities/applications/` | Same permissions |
| Staff | `GET /pharmacy/memberships/`, `GET /pharmacy/staff/?facility_id={id}` | Own memberships / facility admins |
| Staff | `POST /pharmacy/staff/invitations/` with `facility_id`, `email`, `staff_role` | Owner or manager |
| Staff | `POST /pharmacy/staff/invitations/{id}/accept/` with `token`, or `/facilities/staff-invitations/accept/` | Invited user, matching email, unexpired single-use token |
| Staff | `PATCH/DELETE /pharmacy/staff/{membership_id}/` with `is_active` and optional `staff_role` | Owner or manager; owner role cannot be edited here |
| Facility settings | `GET/PATCH /pharmacy/facilities/{facility_id}/` | Owner or manager |
| Dashboard | `GET /pharmacy/dashboard/?facility_id={id}&period={today|7d|30d}` | Owner, manager, pharmacist; custom dates use `start_date` and `end_date` |
| Dashboard | `GET /pharmacy/dashboard/{sales|orders|inventory}/?facility_id={id}` | Same facility roles |
| Inventory | `GET/POST /pharmacy/inventory/`, `PATCH /pharmacy/inventory/{id}/` | Role scoped; listing updates exclude stock |
| Stock | `POST /pharmacy/inventory/{id}/receive-stock/` with `quantity`, `reason`; `/adjust-stock/` with `movement_type`, `quantity` or `target_quantity`, and `reason` | Owner, manager, inventory clerk |
| Stock | `GET /pharmacy/inventory/{id}/movements/`; `GET /pharmacy/inventory/?search=&category=&stock_status=` | Inventory roles |
| Orders | `GET /pharmacy/orders/?facility_id={id}&status=&search=`; `GET /pharmacy/orders/{id}/` | Owner, manager, pharmacist |
| Orders | `POST /pharmacy/orders/{id}/{accept|reject|start-preparation|ready-for-dispatch}/` | Owner, manager, pharmacist; rejection requires `reason` |
| Prescriptions | `GET /pharmacy/prescriptions/?facility_id={id}&status=`; `GET /pharmacy/prescriptions/{id}/` | Pharmacist |
| Prescriptions | `POST /pharmacy/prescriptions/{id}/{start-review|approve|reject}/`; `GET .../{id}/file/` | Pharmacist; rejection requires `review_note`; file response is authenticated |
| Alerts | `GET /notifications/`, `GET /notifications/unread-count/`, `POST /notifications/{id}/read/`, `POST /notifications/read-all/` | Recipient only |
| Audit | `GET /pharmacy/audit-logs/?facility_id={id}` or `/pharmacy/{id}/audit-logs/` | Owner, manager, pharmacist |

See [PHARMACY_OPERATIONS.md](PHARMACY_OPERATIONS.md) for role details, workflow notes, and development seed credentials.

The facility-nested routes listed in the Phase 3 specification are also provided: staff and application endpoints live under `/api/v1/facilities/`, while pharmacy-scoped inventory, order, prescription, and audit routes accept `/api/v1/pharmacy/{facility_id}/...`. The earlier query-parameter routes remain supported for compatibility.

## Example requests

```json
POST /api/v1/pharmacy/inventory/12/receive-stock/
{"quantity": 24, "reason": "Supplier delivery", "reference": "PO-104"}
```

```json
POST /api/v1/pharmacy/orders/55/reject/
{"reason": "The requested item is unavailable"}
```

For stock counts, send `{"movement_type":"STOCK_CORRECTION","target_quantity":6,"reason":"Cycle count"}` to the adjustment endpoint. A quantity cannot become negative, and stock and movement rows commit in one transaction.
