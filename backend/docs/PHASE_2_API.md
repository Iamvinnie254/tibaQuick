# TibaQuick Phase 2 API

All paths below are relative to `/api/v1/`. JSON endpoints use `application/json`, except prescription uploads, which use `multipart/form-data`. Customer routes use the existing JWT bearer authentication.

Collection endpoints are page-number paginated and return `{ "count": n, "next": url|null, "previous": url|null, "results": [...] }`. Use `?page=2` for later pages and `?page_size=40` to change the default page size of 20 (maximum 100).

## Facility discovery

### `GET facilities/`

Public. Returns active, verified facilities. Optional query parameters: `type` (`PHARMACY`, `HOSPITAL`, `CLINIC`), `search`, `town`, `county`, and `verified=true`.

### `GET facilities/{id}/`

Public. Returns one active, verified facility, including contact details, address, opening-hours text, manually maintained `is_open`, and verification status. Demo seed facilities are fictional and unverified, so public endpoints intentionally hide them until a developer explicitly verifies them in Django Admin.

## Catalogue

### `GET catalog/categories/`

Public. Returns active categories with IDs, names, slugs, and descriptions.

### `GET catalog/medicines/` and `GET catalog/medicines/{id}/`

Public. Search and filters: `search` (name, generic name, brand, strength), `category` (category ID), and `prescription=true|false`. Medicine responses include an `in_stock` flag based on active, stocked listings at active facilities.

### `GET catalog/facilities/{facility_id}/medicines/`

Public. Returns active listings with positive stock at that facility. Supports `search`.

### `GET catalog/listings/{id}/`

Public. Returns one active, stocked facility listing.

## Prescriptions

### `GET orders/prescriptions/`

Authenticated customer. Lists only the caller's prescriptions. The response does not include a file URL.

### `POST orders/prescriptions/`

Authenticated customer; multipart fields: `file` (PDF, JPEG, or PNG, at most 10 MB), optional `notes`, and optional `facility_id` to assign the prescription to a pharmacy. The backend checks the extension, declared MIME type when present, and file signature. New submissions start as `PENDING`.

### `GET orders/prescriptions/{id}/`

Authenticated owner. Returns prescription status and review notes without a public file URL.

### `GET orders/prescriptions/{id}/file/`

Authenticated owner or platform administrator. Streams the private file after an ownership check.

Prescription review is performed in Django Admin by platform administrators or pharmacy staff assigned to the prescription's pharmacy. Production deployments still need malware scanning and deeper document inspection.

## Orders

### `GET orders/`

Authenticated customer. Lists only the caller's orders.

### `POST orders/`

Authenticated customer. Example:

```json
{
  "facility_id": 1,
  "items": [{"listing_id": 2, "quantity": 2}],
  "prescription_id": 3,
  "delivery_address": "Example Road, Juja",
  "delivery_town": "Juja",
  "delivery_county": "Kiambu",
  "delivery_phone": "+254700000000",
  "delivery_instructions": "Call on arrival",
  "customer_note": "Please confirm before dispatch"
}
```

The pharmacy must be active. All listings must be active, stocked, and belong to that pharmacy. Quantities must be 1–100. Prices and totals are recalculated by the backend and stock is locked and deducted in a database transaction. Prescription-required products need an approved prescription owned by the caller.

### `GET orders/{id}/`

Authenticated owner. Returns order items, historical prices, delivery details, status, and totals.

### `POST orders/{id}/cancel/`

Authenticated owner. Only `PENDING` orders can be cancelled. Stock restoration happens transactionally and a second cancellation is rejected.

## Common errors

- `400`: invalid fields, unavailable listing, insufficient stock, missing/invalid prescription, or order not cancellable.
- `401`: missing or invalid JWT on a protected endpoint.
- `404`: inactive/unverified facility, missing listing, or object outside the caller's ownership.
- `409`: duplicate account details during registration.

## Development data

Run `python manage.py seed_phase2` only with `DEBUG=True`. It creates explicitly fictional, unverified facilities and demo-labelled medicines. Development customer settings may be provided with `DEMO_CUSTOMER_USERNAME`, `DEMO_CUSTOMER_EMAIL`, and `DEMO_CUSTOMER_PASSWORD`; local fallback credentials are `demo.customer` / `TibaQuickDemo123!`.

## Production work still required

Configure private object storage, malware scanning, HTTPS, rate limiting, audit logging, facility and pharmacist verification, lawful retention/deletion, Kenya data-protection controls, payment gateway integration, and delivery integrations before production use.
