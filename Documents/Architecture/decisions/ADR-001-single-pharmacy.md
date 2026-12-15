# ADR-001: Single-Pharmacy Architecture

- **Project:** PharmacyOS
- **Decision ID:** ADR-001
- **Status:** Accepted
- **Date:** 2026-12-14

## Context

PharmacyOS is an independent pharmacy management system developed as a portfolio project.

The initial release must demonstrate the core operational workflows of a pharmacy without introducing unnecessary enterprise complexity.

## Decision

PharmacyOS V1 will support one pharmacy per installation.

## Consequences

1. No PHARMACIES table is required in V1.
2. Employees belong to the installation.
3. Patient, prescription, inventory, insurance, billing, and audit records belong to that installation.
4. Employee authorization will use backend role-based access control.
5. Prescription numbers must be unique within the installation.
6. Historical transactions must be preserved.
7. Database relationships must enforce referential integrity.

## Future Considerations

Multi-pharmacy support may be introduced in a future architectural version.

The initial schema should avoid assumptions that would make future expansion unnecessarily difficult, but V1 must not implement multi-tenant infrastructure.

## Rationale

A single-pharmacy architecture keeps the initial system focused, reduces implementation complexity, and allows deeper development and testing of pharmacy workflows.
