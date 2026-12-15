# PharmacyOS backend

Synthetic, single-pharmacy simulation for the [v0.4 contract](../Documents/Architecture/database-constraints-specification.md). Use fictional identifiers and records only. The API has no external adjudication, payments or clinical decision support.

## Local setup

From this directory, use Python 3.10+ and PostgreSQL 16. Prepare an empty dedicated database and two login roles. The migration owner needs schema creation rights. The application login must have CONNECT and schema USAGE only before migration, with no schema ownership, superuser rights, inherited writer grants or CREATE privilege. Keep connection strings and secrets out of source control.

```bash
python3 -m venv .venv
source .venv/bin/activate
python -m pip install -r requirements.txt
export APP_DB_ROLE=pharmacy_app
DATABASE_URL="$OWNER_DATABASE_URL" alembic upgrade head
export DATABASE_URL="$APP_DATABASE_URL"
export SIGNING_KEY="$(python -c 'import secrets;print(secrets.token_hex(48))')"
python -m app.bootstrap
uvicorn app.main:app --host 127.0.0.1
```

Supply OWNER_DATABASE_URL and APP_DATABASE_URL as PostgreSQL URLs for the same database. Set APP_DB_ROLE to the exact application login before upgrading. Revision 0001 grants that login the required table and column privileges. Omitting it leaves provisioning of grants to the owner. The interactive bootstrap works only on an empty employees table and requires a password of 12–256 characters. Keep the signing key stable across restarts and workers. It also authenticates request digests, so changing it invalidates existing tokens and makes prior idempotency hashes conflict.

## API

Open [local Swagger UI](http://127.0.0.1:8000/docs) for request bodies. All paths below are relative to `/api/v1`. POST `/login` with email and password. Use the returned bearer token for 30 minutes. Every protected action checks the current active employee and role. Every POST except login requires an `Idempotency-Key` header. Generate a random key per logical command. Send the same key, actor and body after an uncertain response.

| Role | Commands and reads |
|---|---|
| Administrator | POST employees and employees/access. GET employees, audit and all reports. Self access changes are blocked. |
| Technician | POST patients, prescribers, their update paths, medications, products, packages, catalog/price, catalog/activation, inventory/receipts, inventory/adjustments, prescriptions, dispensings, plans, enrollments, enrollments/end and claims. |
| Pharmacist | POST dispensings/verify, dispensings/void, dispensings/release, prescriptions/cancel and prescriptions/expire. GET invoices and activity reports. |
| Technician and pharmacist | GET catalog and patient lists, patients/{id}/prescriptions, prescriptions/{id}, cycles, dispensings, plans, enrollments, claims, attempts, inventory/lots, inventory/movements, inventory/allocations and reports/inventory. |
| Cashier | POST and GET payments and payments/adjustments. GET invoices, invoices/{id} and reports/financial. |

Send exact decimal strings for USD, for example `"3.00"` or `"0.125000"` per received unit. Whole counts must be JSON integers. TABLET and CAPSULE require matching dosage forms. EACH accepts DEVICE, EACH or INHALER. A replacement package requires deactivation followed by creation under a new ID. Inventory reconciliation reports mismatches without modifying the ledger.

1. Create a patient, prescriber, medication concept, product and package. Receive whole packages into a lot. Create the prescription to open cycle zero.
2. Prepare a dispensing with prescription_id and quantity_dispensed. Preparation freezes gross price and returns advisory stock. It holds no units.
3. Optionally submit a simulated claim with dispensing_id, patient_insurance_id and scenario. REJECT allows a fresh attempt. APPROVE covers up to USD 10 per dispensing. No enrollment is needed for self-pay.
4. Verify by dispensing ID. Release with that ID and explicit billing_path INSURED for approval or SELF_PAY otherwise. Void handles rejection or abandonment. Expired authorizations are blocked immediately. Invoke the pharmacist expiry sweep with an empty JSON object to persist expiry and void pending work.
5. Use the returned invoice_id for separate CASH or CARD receipts. REFUND and CORRECTION both require invoice_id, payment_id, reason and a positive amount. They reduce net receipts and reopen balance.

## Transaction ownership

The synchronous SQLAlchemy session uses PostgreSQL READ COMMITTED. The unit of work claims a scoped key, locks employees and calls the service under a savepoint. Release locks the prescription, current cycle, dispensing, claim if any, concept, products, packages and lots before calculating eligibility and FEFO allocations. Payment commands lock the invoice before the original receipt. Services never commit release steps independently.

A definitive business rejection rolls back the savepoint and persists a FAILED outcome. Retry with a new key after correcting the cause. Changed input on an existing key returns 409. Authentication and input-validation failures do not claim a key. Database failures abort the outer transaction. Retry the original key on 503 or lost response. Do not bypass the service for writes. Cross-record checks and aggregate limits rely on this protocol.

## Verification

Run as a non-root user with PostgreSQL server binaries on PATH. The isolated runner creates a fresh private socket-only cluster beneath backend, upgrades, downgrades, upgrades again, runs the application as a non-owner role and stops the server on exit. Each run leaves the ignored cluster and logs for inspection. Allow about 45 MB per run.

```bash
python -m pytest -q tests/unit
bash tests/run-postgres.sh -s
```

The test runner supplies isolated database URLs and a temporary key. Database tests use the cluster owner to inspect committed rows and test trigger behavior. Concurrency tests synchronize distinct PostgreSQL sessions before contention. Tests use the ASGI application in-process.
