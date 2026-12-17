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
# Inject SIGNING_KEY and IDEMPOTENCY_KEY_K1 from your secret store first.
export IDEMPOTENCY_KEY_ID=K1
: "${SIGNING_KEY:?Missing token secret}" "${IDEMPOTENCY_KEY_K1:?Missing digest secret}"
python -m app.bootstrap
uvicorn app.main:app --host 127.0.0.1
```

Supply OWNER_DATABASE_URL and APP_DATABASE_URL as PostgreSQL URLs for the same database. Set APP_DB_ROLE to the exact application login before upgrading. Revision 0001 grants that login the required table and column privileges. Omitting it leaves provisioning of grants to the owner. The interactive bootstrap works only on an empty employees table and requires a password of 12–256 characters.

## Secrets and rotation

Use a secret manager to generate and persist two independent random secrets, each with at least 32 random bytes (for example, 48 random bytes encoded as hex). Inject the same values into every worker. For local use, load saved secrets without echoing them in Bash with `read -rs SIGNING_KEY` and `read -rs IDEMPOTENCY_KEY_K1`, then `export SIGNING_KEY IDEMPOTENCY_KEY_K1`. Never enable shell tracing or log the environment. Keep the exact text encoding stable, including across restarts.

- `SIGNING_KEY` signs and verifies HS256 access tokens only. To rotate, replace it across all workers in a coordinated restart. Leave the digest configuration intact. Previous tokens immediately fail on updated workers. Log in again as the same employee and retry with the same route, request key and payload. Current authorization still applies.
- `IDEMPOTENCY_KEY_ID` selects the active HMAC key. For example, K1 selects `IDEMPOTENCY_KEY_K1`. Use 1–32 uppercase ASCII letters, digits or underscores, excluding the reserved ID. Startup rejects a missing active key, a short secret or a versioned digest key shared with token signing.
- New `request_hash` values use `v1:<identifier>:<hex>`. V1 computes HMAC-SHA256 over UTF-8 compact, sorted JSON of the actor UUID and validated request body, preserving the original serialization. The unique lookup uses the route and client idempotency key. Keep the existing TEXT column and revision 0001.
- To rotate digest keys, provision an independent `IDEMPOTENCY_KEY_K2` everywhere while K1 remains active. Restart all workers with both available before switching `IDEMPOTENCY_KEY_ID` to K2. Restart again. New writes use K2, and replay selects the stored ID. Never change the value behind an existing ID. Keep historical keys as long as their rows exist. To roll back the active ID, retain both keys and use a reader that understands both formats.

### Upgrade from unversioned records

1. Before upgrading, preserve the exact former signing secret as `LEGACY_IDEMPOTENCY_KEY` in the secret store. This optional read-only setting verifies bare 64-character lowercase HMACs. There is no fallback to the live token secret.
2. Drain old workers. Supply a new independent token secret and versioned digest configuration as above, plus the legacy setting on every worker. Start the upgraded application together. Avoid mixed old and new readers. No data rewrite, deletion or database reset is required.
3. Reauthenticate and retry a known command with its original actor and input. Confirm the original result. Retain the legacy secret while unversioned rows remain. The original format did not identify its signing key. If several past secrets were used, a single legacy setting cannot verify every cohort. Preserve all old secrets and reconcile affected rows before attempting any new business action.

A missing historical key or unsupported digest version returns HTTP 503 and leaves the original outcome untouched. Restore the required configuration and retry the same key. A different payload, actor or incorrect configured secret yields HTTP 409. Never use a new request key to bypass an uncertain result.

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

## V1 GET contract

All paths below start at `/api/v1`. Authenticate with a bearer token. The role codes are A (administrator), T (technician), P (pharmacist) and C (cashier). The [output models](app/api/v1/read_models.py) and `/openapi.json` describe field types. UUIDs are strings, dates use YYYY-MM-DD and timestamps include a UTC offset or Z. Nullable properties appear as JSON null. Counts are integers. USD amounts are exact decimal strings with up to two fractional digits, except acquisition unit costs with six. Never parse currency through binary floating point.

### Paging and compatibility

All 22 paged reads retain a JSON array body. The response envelope uses HTTP headers so clients that iterate arrays can continue to do so. Supply `limit` (1–200, default 50) and `offset` (0–2147483647, default 0). Each successful page has these headers.

| Header | Meaning |
|---|---|
| X-Limit | Requested page size or default |
| X-Offset | Number of rows skipped after filtering |
| X-Count | Number of rows returned |
| X-Has-More | Lowercase true if another row existed at query time, otherwise false |

Advance by X-Count while X-Has-More is true. The server fetches one extra row to determine this flag. Empty and past-end pages return `[]`, count 0 and false. No total count or snapshot across requests is promised. Concurrent changes can shift offset pages. Restart at offset zero when refreshing. A future cross-origin browser client will need these headers exposed by its CORS configuration.

Invoice lists, patient prescription history and inventory reports previously returned every row. Callers now need to follow the paging headers. Audit details and insurance member IDs are intentionally omitted. Public reads never include password hashes, token material or internal retry records. Only the three name searches accept `q` (up to 80 characters, case-insensitive substring, literal percent and underscore). Previously those symbols acted as SQL wildcards. Omit q or send an empty string to return all matches. Unsupported query parameters are ignored.

### Endpoint inventory

All sorts are ascending unless marked DESC. Each row with a maximum of 200 supports paging. Other rows return one object. A dash means no additional filter. Prescription lists distinguish stored status from effective_status after UTC expiry. Prescription detail returns the effective state in status. Patient history with no matching prescriptions is an empty page.

| GET path | Roles | Filter | Order | Max | Response fields |
|---|---|---|---|---:|---|
| `/employees` | A | — | id | 200 | id, first_name, last_name, email, role, is_active |
| `/audit` | A | — | occurred_at DESC, id | 200 | id, employee_id, actor_type, entity_type, entity_id, action, occurred_at |
| `/patients` | T, P | q on first + last name | id | 200 | id, first_name, last_name, phone, address, date_of_birth, created_at |
| `/prescribers` | T, P | q on first + last name | id | 200 | id, first_name, last_name, phone, address, license_number |
| `/medications` | T, P | q on name + generic name | id | 200 | id, name, generic_name, strength, dosage_form, dispensing_unit, demo_unit_price, is_active |
| `/products` | T, P | — | id | 200 | id, medication_id, brand_name, manufacturer, product_code, is_active |
| `/packages` | T, P | — | id | 200 | id, product_id, ndc, package_description, dispensing_units_per_package, is_active |
| `/prescriptions` | T, P | — | id | 200 | id, patient_id, prescriber_id, medication_id, created_by, prescription_number, quantity_authorized, refills_authorized, directions, written_date, expiration_date, status, created_at, effective_status |
| `/prescriptions/{id}` | T, P | record UUID | — | 1 | id, patient_id, prescriber_id, medication_id, created_by, prescription_number, quantity_authorized, refills_authorized, directions, written_date, expiration_date, status, created_at, cycle_number, remaining, future_refills |
| `/patients/{id}/prescriptions` | T, P | patient UUID | created_at DESC, id | 200 | id, patient_id, prescriber_id, medication_id, created_by, prescription_number, quantity_authorized, refills_authorized, directions, written_date, expiration_date, status, created_at, effective_status |
| `/cycles` | T, P | — | id | 200 | id, prescription_id, cycle_number |
| `/dispensings` | T, P | — | id | 200 | id, fill_cycle_id, prepared_by, verified_role, gross_amount, verified_by, quantity_dispensed, status, prepared_at, verified_at, released_by, released_role, released_at, created_at |
| `/inventory/lots` | T, P | — | id | 200 | id, package_id, lot_number, expiration_date, units_per_package_snapshot, quantity_on_hand, received_at |
| `/inventory/movements` | T, P | — | id | 200 | id, lot_id, employee_id, allocation_id, transaction_type, quantity_change, packages_received, acquisition_unit_cost, reason, created_at |
| `/inventory/allocations` | T, P | — | id | 200 | id, dispensing_id, inventory_lot_id, quantity_allocated, created_at |
| `/plans` | T, P | — | id | 200 | id, payer_name, plan_name, bin, pcn, group_number, is_active |
| `/enrollments` | T, P | — | id | 200 | id, patient_id, insurance_plan_id, relationship, effective_date, termination_date, is_primary |
| `/claims` | T, P | — | id | 200 | id, dispensing_id, patient_insurance_id, claim_reference, created_at |
| `/attempts` | T, P | — | id | 200 | id, insurance_claim_id, attempt_number, submitted_amount, approved_amount, response_status, rejection_reason, submitted_at, adjudicated_at |
| `/invoices` | C, P | — | created_at DESC, id | 200 | id, dispensing_id, gross_amount, approved_amount, billing_path, created_at, received, adjusted, responsibility, net_received, balance |
| `/invoices/{id}` | C, P | record UUID | — | 1 | id, dispensing_id, gross_amount, approved_amount, billing_path, created_at, received, adjusted, responsibility, net_received, balance |
| `/payments` | C | — | id | 200 | id, invoice_id, employee_id, amount, payment_method, paid_at |
| `/payments/adjustments` | C | — | id | 200 | id, payment_id, employee_id, adjustment_type, amount, reason, created_at |
| `/reports/inventory` | A, T, P | — | expiration_date, id | 200 | id, package_id, lot_number, expiration_date, units_per_package_snapshot, quantity_on_hand, received_at, ledger, reconciled, expired, expiring |
| `/reports/activity` | A, P | — | state or status | 1 | prescriptions (state, total), dispensings (status, total), at most four groups each |
| `/reports/financial` | A, C | — | — | 1 | invoices, gross, simulated_coverage, net_received, outstanding |

Activity counts include only observed states and are sorted within each array. Inventory ledger is the signed movement sum. Reconciled compares that sum with on-hand, expired means before today, and expiring covers today through day 30 inclusive. Financial totals span all invoices. For each invoice, responsibility equals gross_amount less approved_amount. Net received equals received less adjusted. Balance equals responsibility less net_received.

### Examples and errors

Example requests use fictional data and omit authorization headers from the examples. Send a token for an authorized role with each request.

```http
GET /api/v1/patients?q=Synthetic&limit=10&offset=0
GET /api/v1/patients/00000000-0000-4000-8000-000000000001/prescriptions?limit=5
GET /api/v1/invoices?offset=50&limit=50
GET /api/v1/reports/inventory?limit=25
```

An empty invoice page looks like this.

```http
HTTP/1.1 200 OK
Content-Type: application/json
X-Limit: 50
X-Offset: 50
X-Count: 0
X-Has-More: false

[]
```

Errors return an object with a string `detail` code. A missing or invalid token gives 401, inactive or unauthorized employees get 403, absent detail records give 404, and database failures give 503. Invalid paths or paging parameters give 422 with field locations, for example `{"detail":"invalid_input","fields":[["query","limit"]]}`. No submitted values or raw database errors are included.

## Transaction ownership

The API verifies the bearer signature and expiry first. The synchronous SQLAlchemy session uses PostgreSQL READ COMMITTED. The unit of work claims a scoped key, locks employees and checks current active status and role before replay or service execution. Authorization failure rolls back a provisional claim. New business writes run under a savepoint. The outer transaction commits the outcome and business effects before FastAPI sends the response. Release locks the prescription, current cycle, dispensing, claim if any, concept, products, packages and lots before calculating eligibility and FEFO allocations. Payment commands lock the invoice before the original receipt. Services never commit release steps independently.

A definitive business rejection rolls back the savepoint and persists a FAILED outcome. Retry with a new key after correcting the cause. Changed input on an existing key returns 409. Authentication and input-validation failures do not claim a key. Database failures abort the outer transaction. Retry the original key on 503 or lost response. Do not bypass the service for writes. Cross-record checks and aggregate limits rely on this protocol.

## Verification

Run as a non-root user with PostgreSQL server binaries on PATH. The isolated runner creates a fresh private socket-only cluster beneath backend, upgrades, downgrades, upgrades again, runs the application as a non-owner role and stops the server on exit. Each run leaves the ignored cluster and logs for inspection. Allow about 45 MB per run.

```bash
python -m pytest -q tests/unit
bash tests/run-postgres.sh -s
```

The runner supplies isolated database URLs and independent temporary keys. It tests migration upgrade, downgrade and re-upgrade. Database tests inspect rows with the cluster owner. In-process ASGI tests run alongside real HTTP tests on ephemeral 127.0.0.1 ports. The HTTP tests require permission to bind local sockets. If using the existing Python 3.10 environment with pgserver binaries, add `$PWD/.venv/lib/python3.10/site-packages/pgserver/pginstall/bin` to PATH before running the script.

The test-only Uvicorn worker exits immediately before or after the driver commit, after checking that the transaction contains a finalized release. No fault switch exists in the application. Before commit PostgreSQL rolls back the disconnected session, allowing a retry to execute once. After commit the client loses the response but a restarted worker can replay the committed reference. The runner keeps PostgreSQL alive during both failures. Separate HTTP race checks hold the contested parent until two blocked server sessions are visible, then release it and check committed effects and replays.
