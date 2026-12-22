# Phase 3 API quick reference

All endpoints use the `/api/v1/` prefix and Bearer JWT authentication. Most list endpoints use the project's standard paginated response (`count`, `next`, `previous`, `results`).

| Area | Endpoint | Access |
| --- | --- | --- |
| Onboarding | `GET/POST /pharmacy/applications/` | Applicant; platform admin can list all |
| Onboarding | `PATCH /pharmacy/applications/{id}/`, `POST .../{id}/submit/` | Applicant, draft/rejected only |
| Onboarding | `POST /pharmacy/applications/{id}/approve/` or `/reject/` | Platform admin |
| Staff | `GET /pharmacy/memberships/`, `GET /pharmacy/staff/?facility_id={id}` | Own memberships / facility admins |
| Invitations | `POST /pharmacy/staff/invitations/`, `POST /pharmacy/staff/invitations/{id}/accept/` | Facility admin / invited user |
| Dashboard | `GET /pharmacy/dashboard/?facility_id={id}` | Owner, manager, pharmacist |
| Inventory | `GET/POST /pharmacy/inventory/`, `PATCH /pharmacy/inventory/{id}/` | Facility role; writes restricted |
| Stock | `POST /pharmacy/inventory/{id}/adjust-stock/`, `GET .../{id}/movements/` | Inventory editing/view roles |
| Orders | `GET /pharmacy/orders/`, `POST /pharmacy/orders/{id}/{action}/` | Owner, manager, pharmacist |
| Prescriptions | `GET /pharmacy/prescriptions/`, `POST /pharmacy/prescriptions/{id}/approve/` or `/reject/` | Pharmacist |
| Alerts | `GET /notifications/`, `GET /notifications/unread-count/`, `POST /notifications/{id}/mark-read/` | Recipient only |
| Audit | `GET /pharmacy/audit-logs/?facility_id={id}` | Owner, manager, pharmacist |

See [PHARMACY_OPERATIONS.md](PHARMACY_OPERATIONS.md) for role details, workflow notes, and development seed credentials.
