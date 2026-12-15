# Historical archive only

PharmacyOS Database ERD

Version: 0.1
Status: Initial Design
Database: PostgreSQL

Purpose

Define the initial relational database structure for PharmacyOS, including patient management, prescriptions, medication inventory, insurance simulation, dispensing, billing, and audit tracking.

All records will use synthetic demonstration data.

Database Relationships

[Original diagram](pharmacyos-database-erd-v0.1-backup.mmd)

Important Database Rules

Every primary key uses UUID identifiers.

Employee email addresses must be unique.

Prescription numbers must be unique within the pharmacy.

Inventory quantities cannot become negative.

Expired inventory cannot be dispensed.

Dispensing requires pharmacist verification.

A dispensing transaction must update inventory atomically.

Insurance claims must retain their adjudication results.

Financial records must preserve transaction history.

Audit events must be protected against unauthorized modification.

Important Design Decisions

A prescription can have multiple dispensing records because refills are possible.

Each dispensing can consume inventory from multiple lots.

Each inventory transaction records an individual stock movement.

Insurance enrollment is separated from the patient record.

Insurance claims are associated with individual dispensing transactions.

Billing is associated with dispensing rather than the prescription itself.

Scope Limitations

Insurance adjudication is simulated.

The system will not make clinical decisions, provide medication recommendations, or process real insurance claims.

This ERD is a preliminary logical model. Physical PostgreSQL constraints, indexes, and migration details will be established before implementation.
