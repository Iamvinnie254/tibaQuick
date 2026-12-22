# Pharmacy operations (Phase 3)

The pharmacy API is rooted at `/api/v1/pharmacy/`. Every request requires a JWT except the existing user registration and login endpoints. The API authorizes operational data using an active `FacilityStaff` membership at the requested pharmacy; facility IDs never grant access by themselves.

## Roles

| Role | Dashboard | Inventory read | Inventory edit | Orders | Prescription review | Staff/invitations | Audit |
| --- | --- | --- | --- | --- | --- | --- | --- |
| Owner | Yes | Yes | Yes | Yes | No | Yes | Yes |
| Pharmacy manager | Yes | Yes | Yes | Yes | No | Yes | Yes |
| Pharmacist | Yes | Yes | No | Yes | Yes | No | Yes |
| Inventory clerk | No | Yes | Yes | No | No | No | No |

## Pharmacy application flow

`POST /applications/` creates a private draft; multipart document uploads accept signed PDF, JPEG, and PNG files up to 10 MB. Applicants can edit drafts or rejected applications with `PATCH /applications/{id}/`. `POST /applications/{id}/submit/` submits for review. Platform administrators can use `POST /applications/{id}/approve/` or `/reject/`; rejection requires `review_note`. Approval activates and verifies a pharmacy facility and creates its owner membership. The supporting document endpoint is platform-admin-only.

## Operations

- `GET /memberships/` lists the caller's active memberships.
- `GET /dashboard/?facility_id={id}&period=30d` returns order, sales, stock, and prescription totals. Periods are `today`, `7d`, `30d`, or explicit `start_date` and `end_date`.
- `GET/POST /inventory/` lists or creates medicine listings. A listing's stock is changed only by `POST /inventory/{id}/adjust-stock/`, which requires a reason and records previous/new values, actor, reference, and movement type atomically. `GET /inventory/{id}/movements/` provides its history.
- `GET /orders/` lists facility orders. `POST /orders/{id}/accept/`, `/reject/`, `/start-preparation/`, and `/ready-for-dispatch/` move orders through permitted states. Rejection requires a reason and restores reserved stock in the same transaction.
- `GET /prescriptions/` lists pharmacy-bound prescriptions. Pharmacists can approve or reject a pending prescription and fetch its file through `/prescriptions/{id}/file/`; files are private and require membership authorization.
- `GET /staff/?facility_id={id}` lists staff. Admin roles can create expiring invitations at `/staff/invitations/`, deactivate memberships, and revoke invitations. The server stores only a SHA-256 token digest. A development response includes the raw token to make local acceptance possible; production responses never do.
- `/notifications/` is recipient-scoped and supports unread filtering, count, and read actions. `/audit-logs/?facility_id={id}` is facility-scoped; platform administrators use `/api/v1/admin/audit-logs/`.

## Development seed

Run `python manage.py seed_phase3` with `DEBUG=True`. It is idempotent and never resets existing listing quantities. It creates two fictional approved pharmacies, owner/manager/pharmacist/inventory-clerk memberships, low/out-of-stock listings, orders across seven states, pending and approved private prescription samples, submitted and approved applications, notifications, movement history, and audit activity.

All Phase 3 demo accounts use `DemoOnly-Phase3-ChangeMe!` in local development:

- Owner: `phase3-owner@example.test`
- Second pharmacy owner: `phase3-owner-north@example.test`
- Manager: `phase3-manager@example.test`
- Pharmacist: `phase3-pharmacist@example.test`
- Inventory clerk: `phase3-inventory@example.test`
- Customer: `phase3-customer@example.test`
- Platform reviewer: `phase3-platform@example.test`

Never use these accounts or passwords in production. The local email backend writes invitations to the Django console; configure a real email backend and sender before deploying.
