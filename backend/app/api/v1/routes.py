from uuid import UUID

from fastapi import APIRouter, Depends, Header, Query

from app.api.schemas import Input, Target
from app.core.permissions import ADMIN, CASH, PHARM, TECH
from app.core.security import identity
from app.core.unit_of_work import read, run
from app.modules.billing import service as billing
from app.modules.dispensing import schemas as dsp
from app.modules.dispensing import service as dispensing
from app.modules.employees import schemas as emp
from app.modules.employees import service as employees
from app.modules.insurance import schemas as ins
from app.modules.insurance import service as insurance
from app.modules.inventory import schemas as inv
from app.modules.inventory import service as inventory
from app.modules.medications import schemas as med
from app.modules.medications import service as meds
from app.modules.patients import schemas as pat
from app.modules.patients import service as patients
from app.modules.payments import schemas as pay
from app.modules.payments import service as payments
from app.modules.prescribers import schemas as pres
from app.modules.prescribers import service as prescribers
from app.modules.prescriptions import schemas as rx
from app.modules.prescriptions import service as prescriptions
from app.modules.prescriptions.repository import history as patient_history
from app.modules.reporting import service as reports

router = APIRouter(prefix="/api/v1")


@router.post("/login")
def login(body: emp.Login):
    return employees.login(body)


def command(path, schema, role, service):
    def endpoint(
        body: schema,
        actor=Depends(identity),
        idempotency_key: str = Header(min_length=1, max_length=128),
    ):
        return run(actor, path, idempotency_key, (role,), body, service)

    router.add_api_route(
        "/" + path,
        endpoint,
        methods=["POST"],
        name=path.replace("/", "_"),
        tags=[path.split("/")[0]],
    )


command("employees", emp.Employee, ADMIN, employees.create)
command("employees/access", emp.Access, ADMIN, employees.access)
command("patients", pat.Patient, TECH, patients.save)
command("patients/update", pat.EditPatient, TECH, patients.save)
command("prescribers", pres.Prescriber, TECH, prescribers.save)
command("prescribers/update", pres.EditPrescriber, TECH, prescribers.save)
command("medications", med.Concept, TECH, meds.concept)
command("products", med.Product, TECH, meds.product)
command("packages", med.Package, TECH, meds.package)
command("catalog/activation", med.Activation, TECH, meds.activate)
command("catalog/price", med.Price, TECH, meds.price)
command("prescriptions", rx.Prescription, TECH, prescriptions.create)
command("prescriptions/cancel", Target, PHARM, prescriptions.cancel)
command("prescriptions/expire", Input, PHARM, prescriptions.expire)
command("inventory/receipts", inv.Receipt, TECH, inventory.receive)
command("inventory/adjustments", inv.Adjustment, TECH, inventory.adjust)
command("plans", ins.Plan, TECH, insurance.plan)
command("enrollments", ins.Enrollment, TECH, insurance.enroll)
command("enrollments/end", ins.End, TECH, insurance.terminate)
command("claims", ins.Claim, TECH, insurance.submit)
command("dispensings", dsp.Prepare, TECH, dispensing.prepare)
command("dispensings/verify", Target, PHARM, dispensing.verify)
command("dispensings/void", Target, PHARM, dispensing.void)
command("dispensings/release", dsp.Release, PHARM, dispensing.release)
command("payments", pay.Payment, CASH, payments.collect)
command("payments/adjustments", pay.Adjustment, CASH, payments.reverse)


def collection(name, table, *roles):
    def endpoint(
        actor=Depends(identity),
        q: str = Query("", max_length=80),
        offset: int = Query(0, ge=0),
        limit: int = Query(50, ge=1, le=200),
    ):
        return read(
            actor, roles, lambda db: reports.listing(db, table, q, offset, limit)
        )

    router.add_api_route(
        "/" + name, endpoint, methods=["GET"], name="list_" + table, tags=[name]
    )


collection("employees", "employees", ADMIN)
collection("audit", "audit_events", ADMIN)
for name, table in {
    "patients": "patients",
    "prescribers": "prescribers",
    "medications": "medications",
    "products": "medication_products",
    "packages": "medication_packages",
    "prescriptions": "prescriptions",
    "cycles": "fill_cycles",
    "dispensings": "dispensings",
    "inventory/lots": "inventory_lots",
    "inventory/movements": "inventory_transactions",
    "inventory/allocations": "dispensing_lot_allocations",
    "plans": "insurance_plans",
    "enrollments": "patient_insurance",
    "claims": "insurance_claims",
    "attempts": "insurance_claim_attempts",
}.items():
    collection(name, table, TECH, PHARM)
collection("payments", "payments", CASH)
collection("payments/adjustments", "payment_adjustments", CASH)


@router.get("/prescriptions/{id}")
def prescription(id: UUID, actor=Depends(identity)):
    return read(actor, (TECH, PHARM), lambda db: prescriptions.detail(db, id))


@router.get("/patients/{id}/prescriptions")
def history(id: UUID, actor=Depends(identity)):
    return read(actor, (TECH, PHARM), lambda db: patient_history(db, id))


@router.get("/invoices/{id}")
def invoice(id: UUID, actor=Depends(identity)):
    return read(actor, (CASH, PHARM), lambda db: billing.detail(db, id))


@router.get("/invoices")
def invoices(actor=Depends(identity)):
    return read(actor, (CASH, PHARM), billing.invoices)


@router.get("/reports/inventory")
def inventory_report(actor=Depends(identity)):
    return read(actor, (TECH, PHARM, ADMIN), reports.stock)


@router.get("/reports/activity")
def activity(actor=Depends(identity)):
    return read(actor, (ADMIN, PHARM), reports.activity)


@router.get("/reports/financial")
def financial(actor=Depends(identity)):
    return read(actor, (ADMIN, CASH), reports.financial)
