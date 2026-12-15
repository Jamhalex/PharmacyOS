# PharmacyOS — Software Requirements Specification

**Project:** PharmacyOS  
**Document:** Software Requirements Specification (SRS)  
**Version:** 0.4
**Status:** Design reviewed
**Author:** Johnson Alexander Martinez  
**Target Platform:** Web Application  
**Backend:** Python / FastAPI  
**Frontend:** React / TypeScript  
**Database:** PostgreSQL

---

# 1. Introduction

## 1.1 Purpose

This document defines the functional and non-functional requirements for PharmacyOS, an independent pharmacy management system.

It establishes the expected behavior, operational requirements, business rules, and acceptance criteria that will guide development and testing.

## 1.2 Project Vision

PharmacyOS aims to provide a unified software platform for managing essential pharmacy operations.

The system will support the operational lifecycle of prescriptions, from patient registration and prescription intake through inventory management, simulated insurance processing, billing, and dispensing.

The project emphasizes data integrity, security, auditability, maintainability, and reliable transaction processing.

## 1.3 Project Objectives

- Develop a modular pharmacy management application.
- Implement patient and employee management.
- Manage medication catalogs and inventory.
- Process and track prescriptions.
- Simulate insurance adjudication.
- Manage dispensing and pharmacist verification.
- Track payments and financial records.
- Maintain auditable operational records.
- Demonstrate professional software engineering practices.

## 1.4 Intended Audience

This document is intended for:

- Software developers.
- Software testers.
- Project stakeholders.
- Technical reviewers.
- Portfolio evaluators.

---

# 2. Scope

## 2.1 Included in MVP

The initial release will include:

1. Employee authentication and authorization.
2. Patient management.
3. Medication catalog.
4. Prescription management.
5. Inventory and lot tracking.
6. Insurance claim simulation.
7. Dispensing workflow.
8. Billing and copay simulation.
9. Audit event tracking.
10. Basic operational reporting.

## 2.2 Excluded from MVP

The following features are outside the initial implementation scope:

- Live insurance claim submission.
- Real pharmacy network integrations.
- Electronic prescribing integrations.
- Real patient health information.
- Controlled substance reporting integrations.
- Automated clinical decision-making.
- Production pharmacy deployment.
- Real payment gateway integrations.

These features may be evaluated in future development phases.

---

# 3. User Roles

PharmacyOS will initially support four employee roles.

| Role | Responsibilities |
|---|---|
| Administrator | Manage employees, permissions, and system configuration. |
| Technician | Manage patients, enter prescriptions, prepare dispensing requests, and manage inventory. |
| Pharmacist | Review prescriptions and authorize dispensing verification. |
| Cashier | Process simulated payments and manage billing transactions. |

## 3.1 Administrator

The administrator must be able to:

- Create employee accounts.
- Deactivate employee accounts.
- Assign employee roles.
- Review audit events.
- Manage basic system configuration.

## 3.2 Technician

The technician must be able to:

- Register patients.
- Update patient information.
- Enter prescription information.
- Review medication availability.
- Prepare dispensing requests.
- Review prescription processing status.

## 3.3 Pharmacist

The pharmacist must be able to:

- Review prescription information.
- Review prepared dispensing requests.
- Approve or reject verification.
- Review relevant inventory and processing information.
- Authorize final dispensing.

## 3.4 Cashier

The cashier must be able to:

- Retrieve invoices.
- Review patient balances.
- Record simulated payments.
- View payment history.

Authorization must be enforced by the backend, not only by the frontend.

---

# 4. Functional Requirements

Functional requirements describe what PharmacyOS must do.

## 4.1 Authentication and Authorization

**FR-AUTH-001:** The system shall allow employees to authenticate using their email and password.

**FR-AUTH-002:** The system shall securely store password hashes rather than plaintext passwords.

**FR-AUTH-003:** The system shall enforce role-based access control.

**FR-AUTH-004:** The system shall prevent inactive employees from authenticating.

**FR-AUTH-005:** The system shall record relevant authentication events.

**FR-AUTH-006:** The system shall protect authenticated endpoints against unauthorized access.

## 4.2 Patient Management

**FR-PAT-001:** The system shall allow authorized employees to register patients.

**FR-PAT-002:** The system shall store patient demographic information.

**FR-PAT-003:** The system shall allow authorized employees to update patient information.

**FR-PAT-004:** The system shall allow employees to search for patients.

**FR-PAT-005:** The system shall display a patient's prescription history.

**FR-PAT-006:** The system shall prevent unauthorized access to patient records.

## 4.3 Medication Management

**FR-MED-001:** The system shall maintain a medication catalog.

**FR-MED-002:** Each medication shall have a unique internal identifier.

**FR-MED-003:** Prescribe a medication concept by ID with name, generic name, strength, dosage form and dispensing unit. Link manufacturer products to concepts, packages with optional NDC to products and lots to packages.

**FR-MED-004:** The system shall allow authorized employees to search the medication catalog.

**FR-MED-005:** The system shall support medication activation and deactivation.

## 4.4 Prescription Management

**FR-RX-001:** The system shall allow authorized employees to create prescriptions.

**FR-RX-002:** Every prescription shall reference a patient.

**FR-RX-003:** Every prescription shall reference a medication.

**FR-RX-004:** The system shall store prescriber information.

**FR-RX-005:** The system shall track authorized quantity and refill count.

**FR-RX-006:** The system shall maintain prescription lifecycle status.

**FR-RX-007:** The system shall validate required prescription information.

**FR-RX-008:** The system shall prevent dispensing of cancelled or expired prescriptions.

**FR-RX-009:** The system shall preserve prescription history.

**FR-RX-010:** The system shall track remaining authorized quantity and refills.

## 4.5 Inventory Management

**FR-INV-001:** The system shall allow authorized employees to register incoming inventory.

**FR-INV-002:** The system shall track medication quantities by inventory lot.

**FR-INV-003:** Each inventory lot shall include a lot number and expiration date.

**FR-INV-004:** The system shall calculate available inventory.

**FR-INV-005:** The system shall prevent negative inventory quantities.

**FR-INV-006:** The system shall prevent expired lots from being allocated for dispensing.

**FR-INV-007:** The system shall record inventory adjustments.

**FR-INV-008:** The system shall maintain an inventory transaction history.

**FR-INV-009:** Inventory allocation shall support expiration-based lot selection.

## 4.6 Insurance Simulation

**FR-INS-001:** The system shall allow zero or more insurance enrollments per patient.

**FR-INS-002:** The system shall simulate insurance claim submissions.

**FR-INS-003:** The system shall generate simulated claim approval or rejection results.

**FR-INS-004:** The system shall calculate simulated patient copays.

**FR-INS-005:** The system shall preserve claim submission and adjudication history.

**FR-INS-006:** The system shall provide a simulated rejection reason when applicable.

**FR-INS-007:** The system shall clearly identify simulated insurance results.

## 4.7 Dispensing Management

**FR-DSP-001:** The system shall allow authorized employees to initiate prescription preparation.

**FR-DSP-002:** The system shall create a dispensing record for each preparation, including partials within a fill cycle.

**FR-DSP-003:** The system shall associate dispensing records with their originating prescription.

**FR-DSP-004:** The system shall require pharmacist verification before final dispensing.

**FR-DSP-005:** Record the preparing technician and separate verification and release evidence. Each action requires current backend authority. Only active pharmacists may verify or release. The same pharmacist may do both. Preserve each actor, time and observed role.

**FR-DSP-006:** The system shall record the quantity dispensed.

**FR-DSP-007:** The system shall derive remaining quantity from completed dispensings and debit inventory atomically at completion.

**FR-DSP-008:** The system shall preserve individual dispensing histories.

**FR-DSP-009:** The system shall prevent duplicate dispensing completion.

## 4.8 Billing and Payments

**FR-BILL-001:** The system shall generate an invoice associated with a dispensing transaction.

**FR-BILL-002:** Freeze USD gross_amount at preparation as whole quantity times the concept demo_unit_price. Copy it unchanged to the invoice on release.

**FR-BILL-003:** The system shall deduct simulated approved coverage from patient responsibility without recording a receipt.

**FR-BILL-004:** The system shall calculate patient balances.

**FR-BILL-005:** The system shall record simulated patient payments.

**FR-BILL-006:** The system shall maintain payment history.

**FR-BILL-007:** The system shall prevent duplicate payment processing through idempotent operations.

## 4.9 Audit System

**FR-AUD-001:** The system shall record important employee actions.

**FR-AUD-002:** Audit events shall include actor, action, entity, and timestamp.

**FR-AUD-003:** The system shall record prescription lifecycle transitions.

**FR-AUD-004:** The system shall record inventory adjustments and dispensing events.

**FR-AUD-005:** The system shall restrict unauthorized modification of audit records.

**FR-AUD-006:** Authorized administrators shall be able to review audit history.

## 4.10 Reporting

**FR-REP-001:** The system shall provide basic prescription reports.

**FR-REP-002:** The system shall provide inventory reports.

**FR-REP-003:** The system shall identify inventory approaching expiration.

**FR-REP-004:** The system shall provide basic dispensing activity reports.

**FR-REP-005:** The system shall provide simulated financial summaries.

---

# 5. Non-Functional Requirements

Non-functional requirements define how well the system must operate.

## 5.1 Security

**NFR-SEC-001:** Passwords must be stored using a suitable password hashing algorithm.

**NFR-SEC-002:** Authenticated endpoints must enforce authorization.

**NFR-SEC-003:** Sensitive configuration must be supplied through environment variables or secure configuration management.

**NFR-SEC-004:** The system must validate and sanitize incoming data.

**NFR-SEC-005:** Database access must use parameterized queries or ORM protections.

**NFR-SEC-006:** The system must protect against common web application vulnerabilities.

## 5.2 Reliability

**NFR-REL-001:** Critical dispensing operations must use database transactions.

**NFR-REL-002:** Failed dispensing operations must not leave inventory or prescription records partially updated.

**NFR-REL-003:** Critical API operations must support idempotency.

**NFR-REL-004:** Concurrent inventory operations must preserve data integrity.

**NFR-REL-005:** The system must provide meaningful error responses.

## 5.3 Maintainability

**NFR-MNT-001:** Business logic must be separated from API controllers.

**NFR-MNT-002:** Domain logic must not depend directly on database implementations.

**NFR-MNT-003:** Application modules must have clearly defined responsibilities.

**NFR-MNT-004:** The system must include automated tests.

**NFR-MNT-005:** Database schema changes must be version-controlled through migrations.

## 5.4 Performance

**NFR-PER-001:** Common patient and medication searches should return results within two seconds under the defined development test workload.

**NFR-PER-002:** Database queries should use appropriate indexes.

**NFR-PER-003:** The application must avoid unnecessary database queries.

Performance targets will be validated through repeatable tests rather than assumed.

## 5.5 Usability

**NFR-USA-001:** The interface must provide clear navigation between pharmacy modules.

**NFR-USA-002:** Forms must provide meaningful validation feedback.

**NFR-USA-003:** Users must be able to identify prescription processing status.

**NFR-USA-004:** Critical operations must display confirmation or error messages.

---

# 6. Core Business Rules

**BR-001:** A prescription must reference an existing patient.

**BR-002:** A prescription must reference an existing medication.

**BR-003:** Cancelled prescriptions cannot be dispensed.

**BR-004:** Expired prescriptions cannot be dispensed.

**BR-005:** Dispensing requires pharmacist verification.

**BR-006:** Dispensed quantities cannot exceed authorized remaining quantities.

**BR-007:** Inventory quantities cannot become negative.

**BR-008:** Expired inventory cannot be dispensed.

**BR-009:** Inventory consumption must be recorded.

**BR-010:** Every completed dispensing must preserve its own historical record.

**BR-011:** Insurance adjudication must be simulated in the MVP.

**BR-012:** Financial calculations must use decimal-based numeric representations.

**BR-013:** Critical operations must generate audit events.

**BR-014:** Employee permissions must be enforced by the backend.

**BR-015:** Prescription and dispensing states, claim outcomes and derived settlement must remain independent.

---

## 6.1 Mandatory workflow rules for v0.4

The [database contract](../Architecture/database-constraints-specification.md) defines the exact constraints, lock order, retry behavior and formulas for these requirements. V1 follows ADR-001 and serves one pharmacy per installation.

- **BR-016** Validate before creating ACTIVE with cycle 0. Each cycle permits quantity_authorized in total across COMPLETED dispensings. At equality open the next cycle through refills_authorized inclusive. Only a full final cycle means EXHAUSTED. CANCELLED and EXPIRED void pending work and block all further fills. Dates are inclusive in UTC.
- **BR-017** Stock checks during preparation are advisory. Allow one pending dispensing per open cycle. Require PREPARED then VERIFIED with immutable active pharmacist evidence before COMPLETED. Rejection voids the preparation.
- **BR-018** After preparation, optionally simulate a claim for the same patient. Allow one logical claim per dispensing. Keep all numbered attempts. Defer claim reversals. Resubmit after rejection or explicitly choose SELF_PAY. No claim also requires explicit SELF_PAY. Approval selects INSURED.
- **BR-019** At completion lock and recheck authority, prescription eligibility, remaining quantity, verification, billing path, medication, lot expiry and stock. Commit exact allocations, stock debits, movements, completion, cycle transitions, one invoice, audit and retry result together. Failure leaves no partial business effects.
- **BR-020** Balance equals gross amount less simulated coverage less receipts plus refunds and downward receipt corrections. Record collections separately. Cap receipts at balance and cumulative reversals at the original same-invoice payment.
- **BR-021** Replay identical scoped requests, reject changed hashes and retry interrupted transactions safely with the same key. Audit is append-only with an employee ID exactly for employee events. Exclude sensitive details.
- **BR-022** Release means completion. Store released_by, released_role and released_at only on COMPLETED. Keep verification evidence through subsequent role changes.
- **BR-023** Use exact whole TABLET, CAPSULE or indivisible EACH counts. Reject fractions and overflow. Defer fractional dosing, volumes and weights. At receipt multiply whole package count by the immutable lot conversion snapshot. Changing conversion requires a new package ID. Record USD acquisition_unit_cost on every RECEIPT to at most six decimal places.
- **BR-024** Never reserve stock. At release require active lot catalog ancestry matching the prescribed concept and conversion. Select unexpired lots by earliest expiry then lot ID across packages. Allocate exactly the requested units.


---

# 7. System Boundaries

## 7.1 Internal Components

PharmacyOS will contain:

- Web frontend.
- REST API.
- Authentication and authorization.
- Application services.
- Domain logic.
- Database repositories.
- PostgreSQL database.
- Audit services.
- Insurance simulation engine.

## 7.2 External Components

The MVP will not connect to live external pharmacy services.

Future integrations may include:

- Insurance providers.
- Electronic prescribing networks.
- Pharmacy payment services.
- External medication information databases.

These integrations require separate specifications and authorization.

---

# 8. Acceptance Criteria

The MVP will be considered functionally complete when the following workflows pass their acceptance tests.

### AC-001: Employee Authentication

- An active employee can log in.
- An invalid password is rejected.
- An inactive employee cannot log in.
- Unauthorized roles cannot access restricted endpoints.

### AC-002: Patient Registration

- An authorized employee can create a patient.
- Required fields are validated.
- The patient can be retrieved through search.
- Unauthorized employees cannot modify restricted records.

### AC-003: Prescription Creation

- A prescription can be created for an existing patient.
- Medication references must be valid.
- Required fields must be present.
- Invalid prescription data is rejected.

### AC-004: Inventory Management

- Inventory lots can be registered.
- Quantities are tracked correctly.
- Expired lots cannot be allocated.
- Negative inventory is rejected.
- Inventory movements are recorded.

### AC-005: Insurance Simulation

- A claim can be submitted.
- The simulator generates an adjudication result.
- Copay information is calculated.
- Claim history is preserved.

### AC-006: Dispensing

- Eligible prescriptions can enter preparation.
- Inventory availability is verified.
- Pharmacist verification is required.
- Dispensing completion updates inventory.
- Cycle remaining quantity and refill eligibility are derived correctly.
- Duplicate completion requests do not duplicate dispensing.

### AC-007: Billing

- An invoice is generated.
- Payments are recorded.
- Outstanding balances are calculated correctly.
- Duplicate payment requests are handled safely.

### AC-008: Audit

- Critical operations generate audit events.
- Audit history can be retrieved by authorized administrators.
- Ordinary users cannot modify audit records.

---

# 9. Testing Requirements

The project must include:

| Test Category | Purpose |
|---|---|
| Unit Tests | Validate individual business rules. |
| Integration Tests | Validate communication between modules. |
| API Tests | Validate endpoints, authorization, and responses. |
| Database Tests | Validate constraints and transaction behavior. |
| Security Tests | Validate authentication and access control. |
| Workflow Tests | Validate complete pharmacy operations. |
| Frontend Tests | Validate interface behavior and user interactions. |

Critical workflows must include negative and failure-path testing.

---

# 10. Development Priorities

| Priority | Module | Target Phase |
|---|---|---|
| P0 | Project foundation and authentication | 1 |
| P0 | Patient management | 2 |
| P0 | Medication catalog | 2 |
| P0 | Prescription management | 3 |
| P0 | Inventory management | 3 |
| P0 | Dispensing workflow | 4 |
| P1 | Insurance simulation | 4 |
| P0 | Invoice creation at completion | 4 |
| P1 | Payment collection and adjustments | 5 |
| P1 | Audit reporting | 5 |
| P2 | Advanced operational reporting | 6 |

P0 requirements are essential to the initial working application. P1 and P2 features will follow once the core workflow is stable.

---

# 11. Safety and Compliance Disclaimer

PharmacyOS is an independent educational software project.

It will use synthetic patient, prescription, employee, inventory, and insurance data.

The system is not intended for actual patient care, clinical decision-making, medication dispensing, or production pharmacy operations.

It does not claim HIPAA compliance, regulatory approval, or authorization to process real healthcare transactions.

Any future real-world deployment would require appropriate legal, regulatory, security, privacy, clinical, and operational review.

---

# 12. Document Control

| Version | Description |
|---|---|
| 0.1 | Initial software requirements specification. |
| 0.4 | Package conversion, receipt costs, price snapshots and pharmacist release evidence. |
| 0.3 | Cycle limits, transactional completion, optional claims, settlement, authority and replay. See [scenario checks](../Architecture/database-constraints-specification.md#scenario-walkthroughs). |

Future revisions must document requirement changes and their impact on architecture, implementation, and testing.
