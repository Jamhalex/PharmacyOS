PharmacyOS — Database Constraints Specification

Version: 0.1
Status: Initial Design
Database: PostgreSQL

1. Purpose

Define the database integrity rules, constraints, indexes, and transaction requirements for PharmacyOS.

These rules ensure that critical pharmacy operations preserve consistent and reliable data.

2. Primary Key Strategy

All primary keys will use UUID identifiers.

Example:

id UUID PRIMARY KEY DEFAULT gen_random_uuid()

Advantages:

Globally unique identifiers.

Reduced dependence on sequential identifiers.

Easier integration with external systems.

Better support for distributed operations.

3. Unique Constraints

Table

Column

Constraint

employees

email

UNIQUE

prescriptions

prescription_number

UNIQUE within pharmacy

medications

ndc

UNIQUE when applicable

inventory_lots

medication_id, lot_number

UNIQUE within pharmacy

insurance_plans

bin, pcn, group_number

Composite uniqueness where appropriate

Email addresses must be normalized before storage.

Prescription numbers must not be assumed globally unique across different pharmacies.

4. Foreign Key Constraints

The database must enforce relationships between:

Prescriptions and patients.

Prescriptions and prescribers.

Prescriptions and medications.

Inventory lots and medications.

Inventory transactions and inventory lots.

Patient insurance records and insurance plans.

Dispensing records and prescriptions.

Dispensing records and employees.

Insurance claims and dispensing records.

Invoices and dispensing records.

Payments and invoices.

Audit events and employees.

Historical business records should not be silently deleted when referenced by other records.

Use restricted deletion or appropriate archival strategies.

5. Inventory Integrity

Inventory quantities must never become negative.

Required constraints:

CHECK (quantity_on_hand >= 0)

CHECK (quantity_reserved >= 0)

CHECK (quantity_reserved <= quantity_on_hand)

Available inventory:

available_quantity = quantity_on_hand - quantity_reserved

Additional rules:

Expired inventory cannot be allocated for dispensing.

Inventory allocation must respect lot expiration dates.

Every inventory adjustment must create an inventory transaction.

Inventory transactions must preserve the quantity change and reason.

Inventory consumption must be atomic.

Concurrent dispensing requests must not consume the same stock.

Inventory allocation must use database transactions and appropriate row-level locking.

6. Prescription Integrity

Required rules:

Every prescription must reference an existing patient.

Every prescription must reference an existing medication.

Authorized quantity must be greater than zero.

Authorized refill count cannot be negative.

Expiration date cannot precede the written date.

Dispensed quantity cannot exceed the remaining authorized quantity.

Cancelled prescriptions cannot be dispensed.

Expired prescriptions cannot be dispensed.

Every dispensing must reference an eligible prescription.

Example:

CHECK (quantity_authorized > 0)

CHECK (refills_authorized >= 0)

CHECK (expiration_date >= written_date)

Cross-record refill and dispensing restrictions must be enforced in application transactions, not ordinary CHECK constraints.

7. Dispensing Integrity

A dispensing record must preserve:

Prescription reference.

Quantity dispensed.

Preparing employee.

Verifying pharmacist.

Verification timestamp.

Dispensing timestamp.

Final status.

Rules:

Preparing and verifying employees must be authorized.

The pharmacist verification must precede final dispensing.

A dispensing cannot be completed twice.

Each completed dispensing must have corresponding inventory consumption.

Each dispensing must preserve its own historical records.

The database must prevent duplicate completion through transaction controls and idempotency records.

8. Financial Integrity

All financial values must use PostgreSQL NUMERIC types.

Example:

NUMERIC(12, 2)

Do not use FLOAT or REAL for financial calculations.

Required constraints:

CHECK (submitted_amount >= 0)

CHECK (approved_amount >= 0)

CHECK (patient_copay >= 0)

CHECK (amount_paid >= 0)

Financial calculations must preserve the original adjudication and payment records.

9. Insurance Claim Integrity

Every claim must reference:

A dispensing transaction.

A patient insurance enrollment record.

Rules:

Claims must preserve submitted amounts.

Adjudication results must not be silently overwritten.

Rejected claims must preserve rejection reasons.

Claim resubmissions must preserve their historical relationship.

Insurance processing must remain simulated in the MVP.

10. Audit Integrity

Audit events must record:

Employee or system actor.

Entity type.

Entity identifier.

Action performed.

Timestamp.

Relevant event details.

Rules:

Audit records must be append-only.

Ordinary application users cannot modify or delete audit events.

Sensitive information must not be unnecessarily copied into audit details.

Critical business operations must generate audit events.

Audit events should be committed atomically with the business operation they describe.

Application-level permissions and database privileges must work together to protect audit history.

11. Recommended Indexes

Table

Columns

Purpose

patients

last_name, first_name

Patient searches

patients

date_of_birth

Patient identification

prescriptions

patient_id

Patient prescription history

prescriptions

status

Workflow filtering

prescriptions

expiration_date

Expiration checks

medications

ndc

Medication lookup

medications

name

Medication searches

inventory_lots

medication_id, expiration_date

Inventory allocation

inventory_transactions

lot_id, created_at

Stock history

dispensing

prescription_id

Dispensing history

insurance_claims

dispensing_id

Claim lookup

audit_events

entity_type, entity_id

Audit history

audit_events

occurred_at

Time-based searches

Indexes must be evaluated against actual query patterns.

12. Transaction Boundaries

The following operations require database transactions:

Dispensing transaction

Must atomically:

Validate prescription eligibility.

Reserve or consume inventory.

Record dispensing completion.

Update remaining prescription quantity and status.

Record inventory transactions.

Record required audit events.

Insurance adjudication

Must preserve:

Claim submission.

Adjudication result.

Approved amount.

Patient copay.

Rejection reason when applicable.

Payment processing

Must atomically:

Record payment.

Update invoice balance.

Update invoice status.

Record the corresponding audit event.

13. Concurrency Protection

PharmacyOS must protect critical operations against concurrent requests.

Initial strategy:

PostgreSQL transactions.

Row-level locking using SELECT FOR UPDATE.

Database uniqueness constraints.

Optimistic versioning where appropriate.

Idempotency keys for critical API operations.

The application must handle transaction conflicts without duplicating business effects.

14. Data Retention

Historical records must not be removed through ordinary CRUD operations when doing so would destroy financial, dispensing, inventory, or audit history.

Archival and retention policies will be designed separately.

15. Implementation Status

This specification represents the initial logical database rules.

Physical constraints, indexes, migrations, and transaction behavior must be validated through automated tests before being considered implemented.

All demonstration records will use synthetic data.
