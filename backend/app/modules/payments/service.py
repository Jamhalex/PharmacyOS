from app.core.exceptions import require
from app.modules.audit.service import record
from app.modules.billing.service import detail


def collect(db, data):
    db.get("invoices", data.invoice_id, True)
    require(
        0 < data.amount <= detail(db, data.invoice_id)["balance"],
        "payment_exceeds_balance",
    )
    id = db.insert(
        "payments", **data.model_dump(), employee_id=db.actor, paid_at=db.now()
    )
    record(db, "payments", id, "COLLECTED")
    return {"id": id}


def reverse(db, data):
    db.get("invoices", data.invoice_id, True)
    payment = db.get("payments", data.payment_id, True)
    require(payment["invoice_id"] == data.invoice_id, "wrong_invoice")
    prior = db.execute(
        "select coalesce(sum(amount),0) from payment_adjustments where payment_id=:id",
        id=data.payment_id,
    ).scalar_one()
    require(0 < data.amount <= payment["amount"] - prior, "excess_adjustment")
    id = db.insert(
        "payment_adjustments",
        **data.model_dump(exclude={"invoice_id"}),
        employee_id=db.actor,
        created_at=db.now(),
    )
    record(db, "payment_adjustments", id, data.adjustment_type)
    return {"id": id}
