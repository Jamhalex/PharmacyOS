"""Explicit V1 output allowlists. Nullable fields are always present."""

from datetime import date
from typing import Annotated, Literal
from uuid import UUID

from pydantic import AwareDatetime, BaseModel, Field

Amount = Annotated[str, Field(pattern=r"^[0-9]+(?:\.[0-9]{1,2})?$")]
UnitCost = Annotated[str, Field(pattern=r"^[0-9]+\.[0-9]{6}$")]
RxState = Literal["ACTIVE", "CANCELLED", "EXPIRED", "EXHAUSTED"]
DispensingState = Literal["PREPARED", "VERIFIED", "COMPLETED", "VOIDED"]


class Error(BaseModel):
    detail: str


class InvalidInput(Error):
    fields: list[list[str | int]]


class Record(BaseModel):
    id: UUID


class EmployeeRead(Record):
    first_name: str
    last_name: str
    email: str
    role: Literal["ADMINISTRATOR", "TECHNICIAN", "PHARMACIST", "CASHIER"]
    is_active: bool


class AuditRead(Record):
    employee_id: UUID | None
    actor_type: Literal["EMPLOYEE", "SYSTEM"]
    entity_type: str
    entity_id: UUID
    action: str
    occurred_at: AwareDatetime


class PersonRead(Record):
    first_name: str
    last_name: str
    phone: str | None
    address: str | None


class PatientRead(PersonRead):
    date_of_birth: date
    created_at: AwareDatetime


class PrescriberRead(PersonRead):
    license_number: str


class MedicationRead(Record):
    name: str
    generic_name: str
    strength: str
    dosage_form: str
    dispensing_unit: Literal["TABLET", "CAPSULE", "EACH"]
    demo_unit_price: Amount
    is_active: bool


class ProductRead(Record):
    medication_id: UUID
    brand_name: str | None
    manufacturer: str
    product_code: str
    is_active: bool


class PackageRead(Record):
    product_id: UUID
    ndc: str | None
    package_description: str
    dispensing_units_per_package: int
    is_active: bool


class PrescriptionRead(Record):
    patient_id: UUID
    prescriber_id: UUID
    medication_id: UUID
    created_by: UUID
    prescription_number: str
    quantity_authorized: int
    refills_authorized: int
    directions: str
    written_date: date
    expiration_date: date
    status: RxState
    created_at: AwareDatetime


class PrescriptionSummary(PrescriptionRead):
    effective_status: RxState


class PrescriptionDetail(PrescriptionRead):
    cycle_number: int
    remaining: int
    future_refills: int


class CycleRead(Record):
    prescription_id: UUID
    cycle_number: int


class DispensingRead(Record):
    fill_cycle_id: UUID
    prepared_by: UUID
    verified_role: Literal["PHARMACIST"] | None
    gross_amount: Amount
    verified_by: UUID | None
    quantity_dispensed: int
    status: DispensingState
    prepared_at: AwareDatetime
    verified_at: AwareDatetime | None
    released_by: UUID | None
    released_role: Literal["PHARMACIST"] | None
    released_at: AwareDatetime | None
    created_at: AwareDatetime


class LotRead(Record):
    package_id: UUID
    lot_number: str
    expiration_date: date
    units_per_package_snapshot: int
    quantity_on_hand: int
    received_at: AwareDatetime


class StockRead(LotRead):
    ledger: int
    reconciled: bool
    expired: bool
    expiring: bool


class MovementRead(Record):
    lot_id: UUID
    employee_id: UUID
    allocation_id: UUID | None
    transaction_type: Literal["RECEIPT", "ADJUSTMENT", "DISPENSE"]
    quantity_change: int
    packages_received: int | None
    acquisition_unit_cost: UnitCost | None
    reason: str
    created_at: AwareDatetime


class AllocationRead(Record):
    dispensing_id: UUID
    inventory_lot_id: UUID
    quantity_allocated: int
    created_at: AwareDatetime


class PlanRead(Record):
    payer_name: str
    plan_name: str
    bin: str
    pcn: str
    group_number: str
    is_active: bool


class EnrollmentRead(Record):
    patient_id: UUID
    insurance_plan_id: UUID
    relationship: str
    effective_date: date
    termination_date: date | None
    is_primary: bool


class ClaimRead(Record):
    dispensing_id: UUID
    patient_insurance_id: UUID
    claim_reference: str
    created_at: AwareDatetime


class AttemptRead(Record):
    insurance_claim_id: UUID
    attempt_number: int
    submitted_amount: Amount
    approved_amount: Amount
    response_status: Literal["APPROVED", "REJECTED"]
    rejection_reason: str | None
    submitted_at: AwareDatetime
    adjudicated_at: AwareDatetime


class InvoiceRead(Record):
    dispensing_id: UUID
    gross_amount: Amount
    approved_amount: Amount
    billing_path: Literal["INSURED", "SELF_PAY"]
    created_at: AwareDatetime
    received: Amount
    adjusted: Amount
    responsibility: Amount
    net_received: Amount
    balance: Amount


class PaymentRead(Record):
    invoice_id: UUID
    employee_id: UUID
    amount: Amount
    payment_method: Literal["CASH", "CARD"]
    paid_at: AwareDatetime


class AdjustmentRead(Record):
    payment_id: UUID
    employee_id: UUID
    adjustment_type: Literal["REFUND", "CORRECTION"]
    amount: Amount
    reason: str
    created_at: AwareDatetime


class PrescriptionCount(BaseModel):
    state: RxState
    total: int


class DispensingCount(BaseModel):
    status: DispensingState
    total: int


class ActivityRead(BaseModel):
    prescriptions: list[PrescriptionCount] = Field(max_length=4)
    dispensings: list[DispensingCount] = Field(max_length=4)


class FinancialRead(BaseModel):
    invoices: int
    gross: Amount
    simulated_coverage: Amount
    net_received: Amount
    outstanding: Amount
