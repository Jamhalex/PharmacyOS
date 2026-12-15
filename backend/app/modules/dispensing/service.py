from app.core.exceptions import require
from app.modules.audit.service import record
from app.modules.billing.domain import coverage
from app.modules.billing.service import issue
from app.modules.insurance.service import latest
from app.modules.inventory.repository import candidates
from app.modules.inventory.service import availability, consume
from app.modules.medications.service import path
from app.modules.prescriptions.domain import eligible, outcome
from app.modules.prescriptions.repository import current, pending
from app.modules.prescriptions.service import finish

from .repository import work


def prepare(db, data):
    rx, cycle, left = current(db, data.prescription_id)
    require(not pending(db, cycle["id"]), "already_pending")
    med, _, _ = path(db, "medications", rx["medication_id"])
    available = availability(db, med["id"])
    now = db.now()
    eligible(rx, now.date())
    outcome(rx, cycle["cycle_number"], left, data.quantity_dispensed)
    gross = data.quantity_dispensed * med["demo_unit_price"]
    require(gross < 10**10, "gross_overflow")
    id = db.insert(
        "dispensings",
        fill_cycle_id=cycle["id"],
        prepared_by=db.actor,
        quantity_dispensed=data.quantity_dispensed,
        gross_amount=gross,
        status="PREPARED",
        prepared_at=now,
        created_at=now,
    )
    record(db, "dispensings", id, "PREPARED", "TECHNICIAN")
    return {"id": id, "advisory_units": available, "gross_amount": str(gross)}


def verify(db, data):
    rx, _, _, disp = work(db, data.id)
    now = db.now()
    eligible(rx, now.date())
    require(disp["status"] == "PREPARED", "not_prepared")
    db.update(
        "dispensings",
        data.id,
        verified_by=db.actor,
        verified_at=now,
        verified_role="PHARMACIST",
        status="VERIFIED",
    )
    record(db, "dispensings", data.id, "VERIFIED")
    return {"id": data.id}


def void(db, data):
    rx, _, _, disp = work(db, data.id)
    eligible(rx, db.now().date())
    require(disp["status"] in ("PREPARED", "VERIFIED"), "not_pending")
    db.update("dispensings", data.id, status="VOIDED")
    record(
        db,
        "dispensings",
        data.id,
        "REJECTED" if disp["status"] == "PREPARED" else "VOIDED",
    )
    return {"id": data.id}


def release(db, data):
    rx, cycle, left, disp = work(db, data.id)
    _, attempt = latest(db, data.id)
    path(db, "medications", rx["medication_id"])
    lots = candidates(db, rx["medication_id"], True)
    now = db.now()
    eligible(rx, now.date())
    require(
        disp["status"] == "VERIFIED" and disp["verified_role"] == "PHARMACIST",
        "not_verified",
    )
    result = outcome(rx, cycle["cycle_number"], left, disp["quantity_dispensed"])
    amount = coverage(data.billing_path, attempt)
    consume(db, disp, lots, now)
    db.update(
        "dispensings",
        data.id,
        status="COMPLETED",
        released_by=db.actor,
        released_at=now,
        released_role="PHARMACIST",
    )
    finish(db, rx, cycle, result)
    invoice = issue(db, disp, data.billing_path, amount, now)
    record(db, "dispensings", data.id, "COMPLETED", result)
    return {"id": data.id, "invoice_id": invoice, "cycle_outcome": result}
