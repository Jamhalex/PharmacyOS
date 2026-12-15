# PharmacyOS v0.3 — PostgreSQL integrity contract

[ADR-001](decisions/ADR-001-single-pharmacy.md) applies. One installation serves one pharmacy with synthetic data only. This specification and the [ERD](pharmacyos-database-erd.mmd) describe the migration target.

## Review findings and resolutions

| Earlier conflict or omission | v0.3 decision |
|---|---|
| The domain allowed one dispensing, the ERD many, and full supply ended the prescription even with refills left. | Group completed quantities by explicit cycle. Separate authorization from preparation and verification. |
| Early stock checks and reserved balances implied competing allocation times. Movements could disagree with a directly linked dispensing. | Consume only at completion. Trace consumption through its allocation. |
| The sequence filed claims before their parent existed and stopped on rejection. | Prepare first, then simulate optional coverage with immutable attempts or confirm self-pay. |
| Approval looked like cash, completion posted payment, and stored balances could drift. | Freeze pricing at preparation and invoice at completion. Derive balances from receipts and reversals. Resolve adjustment ownership through payment alone. |
| Mutable roles, mandatory employee links and unspecified retry behavior weakened historical evidence. | Snapshot authority, distinguish system actors and commit replay results with writes. |

## Column and constraint matrix

Use lowercase identifiers. Every row below includes an implicit **id UUID PRIMARY KEY** supplied on insert. All columns are **NOT NULL** except those marked **?**. Unmarked scalar types are TEXT. I = INTEGER, B = BOOLEAN, D = DATE, T = TIMESTAMPTZ, M = NUMERIC(12,2), U = UUID. Each arrow denotes a UUID FK to the target's id with ON DELETE and ON UPDATE RESTRICT. No application deletes or truncation anywhere. IDs and creation times never change.

Each UNIQUE tuple creates a B-tree. Add a B-tree on every FK unless already first in a full index, including composite indexes listed below. Additional indexes appear after **Index**. A dash means no extra rule. Apply row conditions as CHECK constraints, including explicit null tests for conditional fields. Text identifiers must be trimmed and nonempty when present. Append means insert only. Enforce append policies by privileges, and restrict mutable tables to listed updates via column grants and transition triggers. All cross-row operations below require the locked writer protocol.

| Table | Columns besides id | UNIQUE and indexes | Row checks | Updates allowed |
|---|---|---|---|---|
| employees | first_name, last_name, email, password_hash, role, is_active B, created_at T | UNIQUE(email) | email = lower(trim(email)), role in ADMINISTRATOR, TECHNICIAN, PHARMACIST, CASHIER | Profile, credentials, role and activation |
| patients | first_name, last_name, date_of_birth D, phone?, address?, created_at T | Index(last_name, first_name), (date_of_birth) | — | Demographics and contact |
| prescribers | first_name, last_name, license_number, phone?, address? | Index(license_number) | — | Name and contact |
| medications | name, generic_name, ndc?, strength, dosage_form, manufacturer, is_active B | UNIQUE(ndc) WHERE ndc IS NOT NULL. Index(name) | — | Activation only |
| prescriptions | patient_id → patients, prescriber_id → prescribers, medication_id → medications, created_by → employees, prescription_number, quantity_authorized I, refills_authorized I, directions, written_date D, expiration_date D, status, created_at T | UNIQUE(prescription_number). Index(patient_id, created_at), (status, expiration_date) | quantity_authorized > 0, refills_authorized >= 0, expiration_date >= written_date, status in ACTIVE, CANCELLED, EXPIRED, EXHAUSTED | ACTIVE to terminal only |
| fill_cycles | prescription_id → prescriptions, cycle_number I | UNIQUE(prescription_id, cycle_number) | cycle_number >= 0 | Append |
| dispensings | fill_cycle_id → fill_cycles, prepared_by → employees, verified_role?, medication_cost M, verified_by? → employees, quantity_dispensed I, status, prepared_at T, verified_at T?, dispensed_at T?, created_at T | Index(fill_cycle_id, status). Partial UNIQUE(fill_cycle_id) WHERE status IN ('PREPARED','VERIFIED') | quantity_dispensed > 0, medication_cost >= 0, created_at <= prepared_at, state checks below | State transitions and one-time stamps only |
| inventory_lots | medication_id → medications, lot_number, expiration_date D, quantity_on_hand I, acquisition_cost M, received_at T | UNIQUE(medication_id, lot_number). Index(medication_id, expiration_date, id) | quantity_on_hand >= 0, acquisition_cost >= 0 | On-hand with ledger only |
| dispensing_lot_allocations | dispensing_id → dispensings, inventory_lot_id → inventory_lots, quantity_allocated I, created_at T | UNIQUE(dispensing_id, inventory_lot_id) | quantity_allocated > 0 | Append |
| inventory_transactions | lot_id → inventory_lots, employee_id → employees, allocation_id? → dispensing_lot_allocations, transaction_type, quantity_change I, reason, created_at T | UNIQUE(allocation_id) | Nonblank reason. RECEIPT positive, ADJUSTMENT nonzero, both require null allocation. DISPENSE negative with allocation. No other types | Append |
| insurance_plans | payer_name, plan_name, bin, pcn, group_number, is_active B | UNIQUE(bin, pcn, group_number) | — | Activation only |
| patient_insurance | patient_id → patients, insurance_plan_id → insurance_plans, member_id, relationship, effective_date D, termination_date D?, is_primary B | UNIQUE(patient_id) WHERE is_primary. Index(patient_id, effective_date) | termination_date null or >= effective_date | End enrollment once, change primary flag |
| insurance_claims | dispensing_id → dispensings, patient_insurance_id → patient_insurance, claim_reference, created_at T | UNIQUE(dispensing_id), UNIQUE(claim_reference) | — | Append |
| insurance_claim_attempts | insurance_claim_id → insurance_claims, attempt_number I, submitted_amount M, approved_amount M, response_status, rejection_reason?, submitted_at T, adjudicated_at T | UNIQUE(insurance_claim_id, attempt_number) | attempt_number >= 1, 0 <= approved_amount <= submitted_amount, submitted_at <= adjudicated_at. APPROVED requires null reason, REJECTED requires non-null nonblank reason and zero approval. Only these outcomes | Append |
| invoices | dispensing_id → dispensings, medication_cost M, approved_amount M, billing_path, created_at T | UNIQUE(dispensing_id) | 0 <= approved_amount <= medication_cost, billing_path in INSURED, SELF_PAY. SELF_PAY requires zero approval | Append |
| payments | invoice_id → invoices, employee_id → employees, amount M, payment_method, paid_at T | Index(invoice_id, paid_at) | amount > 0, payment_method in CASH, CARD | Append |
| payment_adjustments | payment_id → payments, employee_id → employees, adjustment_type, amount M, reason, created_at T | Index(payment_id, created_at) | amount > 0, nonblank reason, adjustment_type in REFUND, CORRECTION | Append |
| idempotency_records | operation_scope, idempotency_key, request_hash, operation_status, response_reference?, created_at T, completed_at T? | UNIQUE(operation_scope, idempotency_key) | IN_PROGRESS requires both optional fields null. SUCCEEDED or FAILED requires both present and completed_at >= created_at. Only these states | In-flight to final once |
| audit_events | employee_id? → employees, actor_type, entity_type, entity_id U, action, details?, occurred_at T | Index(entity_type, entity_id, occurred_at), (occurred_at) | EMPLOYEE requires employee_id, SYSTEM requires null employee_id. Only these actors | Append |

Normalize missing NDC to NULL and canonicalize supplied values before insertion. PostgreSQL permits repeated NULLs in ordinary unique indexes, including unallocated movements. The partial primary index allows any number of nonprimary enrollments, including no enrollment at all. Clear the old flag before promoting another or ending the primary. No date-dependent index predicate.

## Authorization and state

Use UTC calendar dates for this simulation. Written, effective and expiration dates are inclusive, as is a non-null termination date. Sample wall time after acquiring locks, including after waits. Use that instant for eligibility and the operation timestamp. Never trust a stale ACTIVE flag. After expiration an ACTIVE prescription is effectively EXPIRED immediately. A separate locked sweep persists EXPIRED and audits it, even if a completion rolled back. An authorized pharmacist may cancel a still-valid ACTIVE prescription. Both transitions void pending work and close the current cycle without granting another. All terminal states are permanent.

Validate before insertion and create ACTIVE with cycle 0 in one transaction. Invalid input creates neither. Each cycle's used quantity is the sum of COMPLETED quantity_dispensed for that cycle, zero for no rows. Remaining = quantity_authorized − used. Accept only positive requests within remaining at preparation and again at completion. A partial leaves the cycle open. At equality close it, creating cycle n + 1 immediately if n < refills_authorized, otherwise set EXHAUSTED. Only the highest cycle of an eligible ACTIVE prescription is open. Future unopened refills = refills_authorized − n while active, otherwise zero. No skips, early closure for refill, carryover or editable counters. The prescription lock serializes all child writers, including cycle creation and cancellation.

A technician prepares one pending dispensing at a time for the open cycle, freezing quantity and simulated gross price in cents expressed as decimal currency units. Preparation changes no stock. A pharmacist may reject PREPARED to VOIDED (audit the decision), or approve PREPARED to VERIFIED. Only VERIFIED can become COMPLETED. A pharmacist may void either pending state to abandon work. Corrections require new preparation. Terminal rows and prior evidence remain immutable.

Row CHECKs admit only these four dispensing states. The verification triple (verified_by, verified_role, verified_at) must be entirely absent or entirely present with role PHARMACIST and verified_at >= prepared_at. PREPARED requires absence, VERIFIED and COMPLETED require presence, VOIDED allows either. dispensed_at is present exactly for COMPLETED and must be >= verified_at. A transition trigger enforces initial state, permitted edges and write-once evidence. On approval lock the authenticated employee, require active PHARMACIST, and copy the server-observed ID, role and time. Role edits serialize on that row. Later edits cannot invalidate evidence. Final completion independently requires a currently active pharmacist, possibly another employee.

## Transaction and retry protocol

For each critical command (including preparation, verification, cancellation, claim submission, completion, stock posting, payment and adjustment), authenticate and authorize before returning any result. Use PostgreSQL READ COMMITTED. Acquire only needed rows with SELECT FOR UPDATE in this order, ascending UUID within each table, across all writers.

1. Claim the operation_scope (command name) and idempotency_key by unique insert with conflict handling. Hash a canonical encoding of actor, target IDs and all business inputs with SHA-256. Concurrent duplicates wait, then read the committed row in a fresh statement. Different hash conflicts. Same hash returns the original outcome via an immutable response_reference (result ID plus fixed outcome code or error code), without rerunning state checks or writing again.
2. For new work insert IN_PROGRESS within this same transaction. Lock employees, prescriptions, fill_cycles, dispensings, insurance_plans, patient_insurance, insurance_claims, inventory_lots, invoices, then payments. Revalidate identities and active permissions under lock. Discover parent IDs by immutable links. Read child sums and latest attempts in fresh statements after locking their parent. New rows need no prior lock.
3. Use a savepoint before business writes. Commit success, audit and SUCCEEDED together. For definitive business rejection roll back business writes to the savepoint and commit FAILED with the error reference only. A changed request or new attempt after definitive failure needs a new key. A simulated claim rejection is a successful submission. A deferred trigger must check the final stored row at commit and reject lingering IN_PROGRESS.
4. On interruption before commit, deadlock, timeout or infrastructure error roll back the whole transaction. Retry transient errors with bounded backoff and the same key. After uncertain commit retry that key to recover the result or execute if absent. Never publish a separate pending row or evict completed keys.

## Coverage and settlement

While PREPARED, a technician may submit one logical simulated claim per dispensing. Under the locks above require active plan, current enrollment and equality of enrollment patient_id with the prescription patient reached through dispensing and cycle. Create the claim with attempt 1 atomically. Only a latest REJECTED attempt permits resubmission on that claim, appending max(attempt_number) + 1. Use a new key for each intentional submission. Each synchronous attempt freezes the gross submitted_amount equal to dispensing medication_cost and the simulator result. Approval ends submissions. Never replace attempts or submit after verification.

At completion require INSURED for a latest APPROVED attempt and copy its approved_amount. Otherwise require explicit SELF_PAY confirmation in the completion request with no claim or latest REJECTED, using zero coverage. The simulation honors approval as of adjudication. No silent fallback. Insert exactly one invoice for the completed dispensing with its frozen cost and selected path. No invoice before completion. Approval is simulated coverage only.

Use one simulated currency, two decimal places, reject excess precision before storage. Compute from separate aggregates to avoid multiplying receipts when joining adjustments. Empty sums are zero.

- Patient responsibility (copay) = invoice medication_cost − approved_amount.
- Net received = sum of payments.amount − sum of payment_adjustments.amount through those payments.
- Balance = responsibility − net received. Zero means settled, positive means outstanding. Derive on read.
- In a separate cashier transaction lock the invoice and recompute balance. Record a simulated receipt only upon collection and only up to balance. Never post a payment at completion.
- For a refund (return funds) or correction (reverse an erroneous receipt), also lock the original payment and require its invoice_id equals the requested invoice. The payment FK is the adjustment's sole invoice path. Both types subtract positive amounts, cumulatively at most the original payment across both types. Recompute under lock. Either reopens that much balance. Record any replacement receipt separately.

## Stock and completion

Early availability is advisory, the sum of quantity_on_hand for matching unexpired lots. No preparation holds. For completion lock all lots for the prescribed medication in ID order before choosing stock. Recheck ACTIVE, dates, current cycle, remaining quantity, VERIFIED evidence, billing path, lot medication, expiry and on-hand under lock. Select usable lots by earliest expiration then ID. Reject a shortage without reducing the requested quantity.

In one transaction insert positive allocations totaling exactly quantity_dispensed, decrement each matching lot by its allocation, append exactly one DISPENSE movement per allocation with matching lot_id and opposite quantity, mark COMPLETED, apply the cycle rule, insert the invoice, append audit events and finalize the key. No allocations for unfinished work. A second key cannot complete a terminal dispensing. A waiting competitor reads the new balances and fails if insufficient. Any failed step undoes the entire business change.

Create a lot with its opening RECEIPT. Later receipts and signed adjustments lock that lot, update on-hand and append a reasoned movement together. On-hand must equal the sum of all signed movements and never go negative. Reconcile by lot. The locked application transactions enforce these sums, medication and patient matches, claim ordering, invoice snapshots and financial limits. Ordinary CHECKs see only their own row. Restrict business writes to these service paths.

## Audit

Append events in the same transaction for lifecycle changes, preparation, verification decisions, voids, claims, stock movements, completion, invoicing, receipts, adjustments and role changes. Record authentication events separately from business retries. Use EMPLOYEE for identified actors and SYSTEM for automated actions or unidentified login failures. Use an opaque event correlation UUID for an unknown login target. The writer validates entity_type and entity_id as a polymorphic reference, without a universal FK. Allow only controlled action and detail codes, never names, clinical text, credentials, member IDs, request bodies or payment details. Grant insert and authorized administrative read only. Deny UPDATE, DELETE and TRUNCATE, with rejecting triggers as defense in depth.

## Scenario walkthroughs

These synthetic examples are design checks. Each fresh successful command also appends audit events and finalizes its own key. Each successful completion below changes the dispensing to COMPLETED, inserts allocations and matching movements, reduces lot balances and creates one invoice without a payment. Definitive failures change only the retry record unless a separate lifecycle operation is noted.

| Case | Expected records and outcome |
|---|---|
| Initial and refill | Insert ACTIVE prescription with limit 10, one refill and cycle 0. Prepare, verify and complete 10. Insert cycle 1, still ACTIVE. A separate dispensing of 10 there sets EXHAUSTED. Two invoices, no cycle 2. |
| Two partials | With no refills, complete 4 then 6 in separate dispensings on cycle 0. Remaining falls from 10 to 6 to 0. Only the second sets EXHAUSTED. A request for 7 after 4 fails. |
| Cancelled or expired | Cancellation or expiry sweep changes ACTIVE to CANCELLED or EXPIRED and pending dispensing to VOIDED. Keep previous completions and attempts. Even before the sweep a late completion fails with no stock or invoice writes. |
| Short or expired stock | For 5 requested, 3 usable and 2 expired cannot qualify. Keep VERIFIED and all lot counts unchanged. A new key can retry after a receipt. |
| Last stock | Two eligible prescriptions each need the last 5. One transaction debits 5 to zero and completes. The waiter sees zero, stays VERIFIED and gets no allocation, movement or invoice. |
| Completion replay | Lost response after commit returns original IDs with no writes. Changed payload conflicts. A fresh key fails the state guard. Interruption before commit leaves neither key nor business effects from that command. |
| Rejection to self-pay | Insert claim and REJECTED attempt 1 with reason. Retain it even if a second rejection is appended. Verify and explicitly complete SELF_PAY at 30.00. Invoice coverage 0.00, balance 30.00, no receipt. Without enrollment skip both claim tables. |
| Payment replay and refund | Gross 30.00 and approved 10.00 leave 20.00 due. Insert one 20.00 payment, replay adds nothing. Append a 5.00 REFUND on that payment. Net received 15.00, balance 5.00. A further 16.00 reversal or another invoice target fails. |
| Role change | Verification stamps employee ID, PHARMACIST and time. Administrator changes employees.role and appends audit. Evidence stays unchanged. The former pharmacist cannot complete, another active pharmacist can. |
