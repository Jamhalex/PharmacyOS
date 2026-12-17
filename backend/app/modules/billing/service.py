from app.modules.audit.service import record

from .domain import settlement
from .repository import TOTALS


def issue(db, disp, path, amount, now):
    id = db.insert(
        "invoices",
        dispensing_id=disp["id"],
        gross_amount=disp["gross_amount"],
        approved_amount=amount,
        billing_path=path,
        created_at=now,
    )
    record(db, "invoices", id, "ISSUED", path)
    return id


def detail(db, id):
    return settlement(db.one(TOTALS + " where i.id=:id", id=id))


def invoices(db, offset, limit):
    rows = db.rows(
        TOTALS + " order by i.created_at desc,i.id limit :limit offset :offset",
        limit=limit,
        offset=offset,
    )
    return [settlement(row) for row in rows]
