PharmacyOS

A Modern Pharmacy Management System

PharmacyOS is an independent pharmacy management system designed to modernize and simplify essential pharmacy operations. The project aims to bring core pharmacy workflows into a unified platform, including patient management, prescription processing, medication inventory, insurance claim simulation, billing, and medication dispensing.

Built as a software engineering portfolio project, PharmacyOS emphasizes clean architecture, reliable data management, secure workflows, maintainable code, and automated testing.

**Design milestone v0.3** — Single-pharmacy educational simulation using synthetic data only. See the [database contract](Documents/Architecture/database-constraints-specification.md), [ERD](Documents/Architecture/pharmacyos-database-erd.mmd) and [requirements](Documents/Requirements/software-requirements-specification.md).

Project Vision

PharmacyOS aims to demonstrate how a modern pharmacy management platform can manage the operational lifecycle of a prescription, from patient registration to final dispensing.

The system is being developed with a modular architecture that separates business logic, API services, database operations, and user interface components.

The long-term vision is to create an extensible platform that can support the operational needs of independent pharmacies.

Core Features

The planned system includes the following modules:

Module

Description

Status

Patient Management

Register and manage patient profiles.

Planned

Prescription Management

Create, validate, and track prescriptions.

Planned

Medication Catalog

Maintain medication information and identifiers.

Planned

Inventory Management

Track medication quantities, lots, and expiration dates.

Planned

Insurance Processing

Simulate insurance claim adjudication.

Planned

Billing

Calculate simulated copays and patient balances.

Planned

Dispensing Workflow

Manage prescription preparation and pharmacist verification.

Planned

Employee Management

Manage employee accounts and permissions.

Planned

Audit System

Track important system actions and events.

Planned

Reporting

Generate operational and inventory reports.

Planned

Prescription Workflow

1. Validate the prescription and open cycle 0.
2. Check stock provisionally and prepare a full or partial dispensing.
3. Optionally simulate insurance and retain every attempt.
4. Obtain pharmacist verification and confirm coverage or explicit self-pay.
5. Recheck eligibility and stock under lock. Commit stock movements, dispensing, cycle changes, invoice and audit together.
6. Continue partials until the cycle is full. Open the next authorized refill or mark the prescription exhausted.
7. Record simulated collections and refunds separately.

Technology Stack

The proposed technology stack is:

Backend

Python

FastAPI

SQLAlchemy

Pydantic

REST API

Frontend

React

TypeScript

HTML5

CSS3

Database

PostgreSQL

Testing

pytest

Playwright

Integration and API testing

Development and Deployment

Git and GitHub

Docker

GitHub Actions

Linux

Technology selections and versions may evolve during development.

Architecture

PharmacyOS will follow a layered architecture designed to separate responsibilities and reduce coupling.

                  FRONTEND
              React + TypeScript
                       |
                       v
                  REST API
                    FastAPI
                       |
                       v
              APPLICATION LAYER
                Use Cases / Services
                       |
                       v
                DOMAIN LAYER
           Entities / Rules / Policies
                       |
                       v
             REPOSITORY INTERFACES
                       |
                       v
             INFRASTRUCTURE LAYER
          SQLAlchemy / PostgreSQL

The architecture will prioritize:

Separation of concerns.

Modular business logic.

Repository pattern.

Dependency injection.

Explicit transaction management.

Database integrity constraints.

Role-based access control.

Auditability.

Automated testing.

Project Structure

The proposed repository structure:

PharmacyOS/
│
├── backend/
│   ├── src/
│   │   └── pharmacyos/
│   │       ├── api/
│   │       │   └── v1/
│   │       ├── application/
│   │       │   ├── patients/
│   │       │   ├── prescriptions/
│   │       │   ├── inventory/
│   │       │   ├── insurance/
│   │       │   └── dispensing/
│   │       ├── domain/
│   │       │   ├── patients/
│   │       │   ├── prescriptions/
│   │       │   ├── medications/
│   │       │   ├── inventory/
│   │       │   └── billing/
│   │       ├── infrastructure/
│   │       │   ├── database/
│   │       │   ├── repositories/
│   │       │   ├── authentication/
│   │       │   └── integrations/
│   │       └── shared/
│   │
│   ├── tests/
│   │   ├── unit/
│   │   ├── integration/
│   │   ├── api/
│   │   └── security/
│   │
│   └── pyproject.toml
│
├── frontend/
│   ├── src/
│   │   ├── components/
│   │   ├── pages/
│   │   ├── services/
│   │   ├── hooks/
│   │   └── types/
│   └── package.json
│
├── docs/
│   ├── architecture/
│   ├── database/
│   ├── api/
│   ├── requirements/
│   └── testing/
│
├── scripts/
├── docker-compose.yml
├── .gitignore
└── README.md

Development Roadmap

Development will be organized into incremental milestones.

Phase 1: Requirements, architecture, and database design.

Phase 2: Project initialization and authentication.

Phase 3: Patient management.

Phase 4: Medication catalog.

Phase 5: Prescription management.

Phase 6: Inventory management.

Phase 7: Insurance adjudication simulator.

Phase 8: Dispensing workflow and invoice creation.

Phase 9: Simulated collections and adjustments.

Phase 10: Frontend integration and dashboard.

Phase 11: Security, testing, and reliability.

Phase 12: Documentation and deployment.

Engineering Principles

PharmacyOS is being developed with the following engineering principles:

Data Integrity: Critical pharmacy operations must preserve consistent and reliable records.

Security First: Authentication, authorization, input validation, and secure configuration are foundational requirements.

Traceability: Important operations must generate auditable records.

Reliability: Critical workflows must handle failures without creating inconsistent transactions.

Maintainability: Modules should have clear responsibilities and limited coupling.

Testability: Business rules and workflows must be independently testable.

Extensibility: Future integrations should not require rewriting the core domain.

Safety and Compliance Disclaimer

PharmacyOS is an independent educational software project.

It is not affiliated with or endorsed by RX30 or any pharmacy software vendor.

It does not reproduce proprietary source code or interfaces.

All demonstration data will be synthetic.

Insurance processing will be simulated.

The project is not intended for actual patient care, medication dispensing, or production pharmacy operations.

The project does not claim HIPAA compliance or regulatory approval.

Any future real-world deployment would require appropriate legal, regulatory, security, privacy, and operational review.

Project Goals

The primary goals are to:

Demonstrate full-stack software engineering capabilities.

Apply modular and layered software architecture.

Build reliable REST APIs.

Design and implement a relational database.

Develop complex business workflows.

Implement authentication and authorization.

Practice automated testing and continuous integration.

Build a functional application suitable for technical demonstrations and portfolio review.

Author

Johnson Alexander Martinez

Software Engineering | Backend Development | Full-Stack Development
