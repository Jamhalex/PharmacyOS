from app.core.exceptions import require
from app.modules.audit.service import record
from app.modules.medications.service import path

from .domain import eligible
from .repository import current, pending


def open_cycle(db, id, n):
    cycle = db.insert("fill_cycles", prescription_id=id, cycle_number=n)
    record(db, "fill_cycles", cycle, "OPEN")
    return cycle


def create(db, data):
    path(db, "medications", data.medication_id)
    now = db.now()
    require(data.written_date <= now.date() <= data.expiration_date, "invalid_dates")
    id = db.insert(
        "prescriptions",
        **data.model_dump(),
        status="ACTIVE",
        created_by=db.actor,
        created_at=now,
    )
    record(db, "prescriptions", id, "ACTIVE")
    return {"id": id, "cycle_id": open_cycle(db, id, 0)}


def finish(db, rx, cycle, result):
    if result == "REFILL":
        open_cycle(db, rx["id"], cycle["cycle_number"] + 1)
    elif result == "EXHAUSTED":
        db.update("prescriptions", rx["id"], status=result)
        record(db, "prescriptions", rx["id"], result)


def close(db, id, status):
    rx, cycle, _ = current(db, id)
    rows = pending(db, cycle["id"])
    today = db.now().date()
    if status == "CANCELLED":
        eligible(rx, today)
    else:
        require(
            rx["status"] == "ACTIVE" and rx["expiration_date"] < today, "not_expired"
        )
    for row in rows:
        db.update("dispensings", row["id"], status="VOIDED")
        record(db, "dispensings", row["id"], "VOIDED")
    db.update("prescriptions", id, status=status)
    record(db, "prescriptions", id, status)


def cancel(db, data):
    close(db, data.id, "CANCELLED")
    return {"id": data.id}


def expire(db, data):
    rows = db.rows(
        "select id from prescriptions where status='ACTIVE' and expiration_date<:today order by id for update",
        today=db.now().date(),
    )
    for row in rows:
        close(db, row["id"], "EXPIRED")
    return {"expired": len(rows)}


def detail(db, id):
    rx, cycle, left = current(db, id)
    if rx["status"] == "ACTIVE" and rx["expiration_date"] < db.now().date():
        rx["status"] = "EXPIRED"
    active = rx["status"] == "ACTIVE"
    return {
        **rx,
        "cycle_number": cycle["cycle_number"],
        "remaining": left if active else 0,
        "future_refills": rx["refills_authorized"] - cycle["cycle_number"]
        if active
        else 0,
    }
