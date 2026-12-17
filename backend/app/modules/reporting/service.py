from app.modules.billing.repository import TOTALS
from app.modules.prescriptions.repository import RX_SUMMARY


def stock(db, offset, limit):
    return db.rows(
        """select l.id,l.package_id,l.lot_number,l.expiration_date,
    l.units_per_package_snapshot,l.quantity_on_hand,l.received_at,coalesce(sum(t.quantity_change),0) ledger,
    l.quantity_on_hand=coalesce(sum(t.quantity_change),0) reconciled,
    l.expiration_date < current_date expired,
    l.expiration_date between current_date and current_date+30 expiring
    from inventory_lots l left join inventory_transactions t on l.id=t.lot_id
    group by l.id order by l.expiration_date,l.id limit :limit offset :offset""",
        limit=limit,
        offset=offset,
    )


def activity(db):
    return {
        "prescriptions": db.rows("""select case when status='ACTIVE' and expiration_date<current_date
        then 'EXPIRED' else status end as state,count(*) as total from prescriptions group by 1 order by 1"""),
        "dispensings": db.rows(
            "select status,count(*) as total from dispensings group by status order by status"
        ),
    }


def financial(db):
    return db.one(f"""select count(*) invoices,coalesce(sum(gross_amount),0) gross,
        coalesce(sum(approved_amount),0) simulated_coverage,coalesce(sum(received-adjusted),0) net_received,
        coalesce(sum(gross_amount-approved_amount-received+adjusted),0) outstanding from ({TOTALS}) t""")


SEARCH = {
    "patients": "first_name || ' ' || last_name",
    "medications": "name || ' ' || generic_name",
    "prescribers": "first_name || ' ' || last_name",
}


def listing(db, table, fields, q, offset, limit):
    columns = RX_SUMMARY if table == "prescriptions" else ",".join(fields)
    order = "occurred_at desc,id" if table == "audit_events" else "id"
    filters = {}
    where = ""
    if q:
        where = f"where {SEARCH[table]} ilike :q escape '!'"
        literal = q.replace("!", "!!").replace("%", "!%").replace("_", "!_")
        filters["q"] = f"%{literal}%"
    return db.rows(
        f"""select {columns} from {table} {where} order by {order}
        limit :limit offset :offset""",
        offset=offset,
        limit=limit,
        **filters,
    )
