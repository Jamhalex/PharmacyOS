"""Read-only V1 routes. Arrays retain their original body shape."""

from typing import Annotated
from uuid import UUID

from fastapi import APIRouter, Depends, Query, Response
from pydantic import Field

from app.api.v1 import read_models as view
from app.core.permissions import ADMIN, CASH, PHARM, TECH
from app.core.security import identity
from app.core.unit_of_work import read
from app.modules.billing import service as billing
from app.modules.prescriptions import service as prescriptions
from app.modules.prescriptions.repository import history as patient_history
from app.modules.reporting import service as reports

ERRORS = {
    401: {"model": view.Error, "description": "Missing or invalid bearer token"},
    403: {"model": view.Error, "description": "Inactive employee or forbidden role"},
    404: {"model": view.Error, "description": "Record not found"},
    422: {
        "model": view.InvalidInput,
        "description": "Invalid path or query parameters",
    },
    503: {"model": view.Error, "description": "Database unavailable"},
}
router = APIRouter(responses=ERRORS)
MAX_LIMIT = 200
PAGE = {
    200: {
        "headers": {
            "X-Limit": {
                "schema": {"type": "integer", "minimum": 1, "maximum": MAX_LIMIT}
            },
            "X-Offset": {"schema": {"type": "integer", "minimum": 0}},
            "X-Count": {
                "schema": {"type": "integer", "minimum": 0, "maximum": MAX_LIMIT}
            },
            "X-Has-More": {"schema": {"type": "boolean"}},
        }
    }
}
Actor = Annotated[UUID, Depends(identity)]


class Page:
    def __init__(
        self,
        response: Response,
        offset: int = Query(0, ge=0, le=2147483647),
        limit: int = Query(50, ge=1, le=MAX_LIMIT),
    ):
        self.response = response
        self.offset = offset
        self.limit = limit

    def fetch(self, actor, roles, query):
        rows = read(actor, roles, lambda db: query(db, self.offset, self.limit + 1))
        items = rows[: self.limit]
        self.response.headers.update(
            {
                "X-Limit": str(self.limit),
                "X-Offset": str(self.offset),
                "X-Count": str(len(items)),
                "X-Has-More": str(len(rows) > self.limit).lower(),
            }
        )
        return items


Pagination = Annotated[Page, Depends()]


def page_of(model):
    return Annotated[list[model], Field(max_length=MAX_LIMIT)]


def search(q: str = Query("", max_length=80, pattern=r"^[^\x00]*$")):
    return q


def no_search():
    return None


def collection(name, table, model, *roles):
    # The response model doubles as the explicit SELECT allowlist. Identifiers
    # are fixed at registration, never derived from the client's query string.
    columns = tuple(model.model_fields)
    filter_dependency = search if table in reports.SEARCH else no_search

    def endpoint(actor: Actor, page: Pagination, q=Depends(filter_dependency)):
        return page.fetch(
            actor,
            roles,
            lambda db, offset, limit: reports.listing(
                db, table, columns, q, offset, limit
            ),
        )

    router.add_api_route(
        "/" + name,
        endpoint,
        methods=["GET"],
        name="list_" + table,
        tags=[name],
        response_model=page_of(model),
        responses=PAGE,
    )


collection("employees", "employees", view.EmployeeRead, ADMIN)
collection("audit", "audit_events", view.AuditRead, ADMIN)
collection("patients", "patients", view.PatientRead, TECH, PHARM)
collection("prescribers", "prescribers", view.PrescriberRead, TECH, PHARM)
collection("medications", "medications", view.MedicationRead, TECH, PHARM)
collection("products", "medication_products", view.ProductRead, TECH, PHARM)
collection("packages", "medication_packages", view.PackageRead, TECH, PHARM)
collection("prescriptions", "prescriptions", view.PrescriptionSummary, TECH, PHARM)
collection("cycles", "fill_cycles", view.CycleRead, TECH, PHARM)
collection("dispensings", "dispensings", view.DispensingRead, TECH, PHARM)
collection("inventory/lots", "inventory_lots", view.LotRead, TECH, PHARM)
collection(
    "inventory/movements", "inventory_transactions", view.MovementRead, TECH, PHARM
)
collection(
    "inventory/allocations",
    "dispensing_lot_allocations",
    view.AllocationRead,
    TECH,
    PHARM,
)
collection("plans", "insurance_plans", view.PlanRead, TECH, PHARM)
collection("enrollments", "patient_insurance", view.EnrollmentRead, TECH, PHARM)
collection("claims", "insurance_claims", view.ClaimRead, TECH, PHARM)
collection("attempts", "insurance_claim_attempts", view.AttemptRead, TECH, PHARM)
collection("payments", "payments", view.PaymentRead, CASH)
collection("payments/adjustments", "payment_adjustments", view.AdjustmentRead, CASH)


@router.get("/prescriptions/{id}", response_model=view.PrescriptionDetail)
def prescription(id: UUID, actor: Actor):
    return read(actor, (TECH, PHARM), lambda db: prescriptions.detail(db, id))


@router.get(
    "/patients/{id}/prescriptions",
    response_model=page_of(view.PrescriptionSummary),
    responses=PAGE,
)
def history(id: UUID, actor: Actor, page: Pagination):
    return page.fetch(
        actor,
        (TECH, PHARM),
        lambda db, offset, limit: patient_history(db, id, offset, limit),
    )


@router.get("/invoices/{id}", response_model=view.InvoiceRead)
def invoice(id: UUID, actor: Actor):
    return read(actor, (CASH, PHARM), lambda db: billing.detail(db, id))


@router.get("/invoices", response_model=page_of(view.InvoiceRead), responses=PAGE)
def invoices(actor: Actor, page: Pagination):
    return page.fetch(actor, (CASH, PHARM), billing.invoices)


@router.get(
    "/reports/inventory", response_model=page_of(view.StockRead), responses=PAGE
)
def inventory_report(actor: Actor, page: Pagination):
    return page.fetch(actor, (TECH, PHARM, ADMIN), reports.stock)


@router.get("/reports/activity", response_model=view.ActivityRead)
def activity(actor: Actor):
    return read(actor, (ADMIN, PHARM), reports.activity)


@router.get("/reports/financial", response_model=view.FinancialRead)
def financial(actor: Actor):
    return read(actor, (ADMIN, CASH), reports.financial)
