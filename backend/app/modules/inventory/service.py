from app.core.exceptions import require
from app.modules.audit.service import record
from app.modules.medications.service import path

from .domain import fefo
from .repository import candidates


def move(db, lot, delta, kind, reason, now, **extra):
    total = lot["quantity_on_hand"] + delta
    require(delta and 0 <= total <= 2147483647, "invalid_stock")
    db.update("inventory_lots", lot["id"], quantity_on_hand=total)
    id = db.insert(
        "inventory_transactions",
        lot_id=lot["id"],
        employee_id=db.actor,
        transaction_type=kind,
        quantity_change=delta,
        reason=reason,
        created_at=now,
        **extra,
    )
    record(db, "inventory_transactions", id, kind)
    return id


def receive(db, data):
    _, _, package = path(db, "medication_packages", data.package_id)
    rows = db.rows(
        "select * from inventory_lots where package_id=:id and lot_number=:n for update",
        id=data.package_id,
        n=data.lot_number,
    )
    now = db.now()
    units = package["dispensing_units_per_package"]
    if rows:
        lot = rows[0]
        require(
            lot["expiration_date"] == data.expiration_date
            and lot["units_per_package_snapshot"] == units,
            "lot_mismatch",
        )
    else:
        id = db.insert(
            "inventory_lots",
            package_id=data.package_id,
            lot_number=data.lot_number,
            expiration_date=data.expiration_date,
            units_per_package_snapshot=units,
            quantity_on_hand=0,
            received_at=now,
        )
        lot = db.get("inventory_lots", id)
    movement = move(
        db,
        lot,
        data.packages_received * units,
        "RECEIPT",
        "RECEIVED",
        now,
        packages_received=data.packages_received,
        acquisition_unit_cost=data.acquisition_unit_cost,
    )
    return {"id": lot["id"], "movement_id": movement}


def adjust(db, data):
    path(
        db,
        "medication_packages",
        db.get("inventory_lots", data.lot_id)["package_id"],
        False,
    )
    lot = db.get("inventory_lots", data.lot_id, True)
    return {
        "id": move(db, lot, data.quantity_change, "ADJUSTMENT", data.reason, db.now())
    }


def availability(db, id):
    lots = candidates(db, id, False)
    today = db.now().date()
    return sum(
        lot["quantity_on_hand"] for lot in lots if lot["expiration_date"] >= today
    )


def consume(db, disp, lots, now):
    for lot, qty in fefo(lots, now.date(), disp["quantity_dispensed"]):
        id = db.insert(
            "dispensing_lot_allocations",
            dispensing_id=disp["id"],
            inventory_lot_id=lot["id"],
            quantity_allocated=qty,
            created_at=now,
        )
        move(db, lot, -qty, "DISPENSE", "RELEASE", now, allocation_id=id)
