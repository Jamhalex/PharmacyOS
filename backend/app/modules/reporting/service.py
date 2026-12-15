from app.modules.billing.repository import TOTALS


def stock(db):
    return db.rows("""select l.*,coalesce(sum(t.quantity_change),0) ledger,
    l.quantity_on_hand=coalesce(sum(t.quantity_change),0) reconciled,
    l.expiration_date < current_date expired,
    l.expiration_date between current_date and current_date+30 expiring
    from inventory_lots l left join inventory_transactions t on l.id=t.lot_id
    group by l.id order by l.expiration_date,l.id""")


def activity(db):
    return {
        "prescriptions": db.rows("""select case when status='ACTIVE' and expiration_date<current_date
        then 'EXPIRED' else status end as state,count(*) as total from prescriptions group by 1"""),
        "dispensings": db.rows(
            "select status,count(*) as total from dispensings group by status"
        ),
    }


def financial(db):
    return db.one(f"""select count(*) invoices,coalesce(sum(gross_amount),0) gross,
        coalesce(sum(approved_amount),0) simulated_coverage,coalesce(sum(received-adjusted),0) net_received,
        coalesce(sum(gross_amount-approved_amount-received+adjusted),0) outstanding from ({TOTALS}) t""")


def listing(db, table, q, offset, limit):
    columns = (
        "id,first_name,last_name,email,role,is_active" if table == "employees" else "*"
    )
    if table == "prescriptions":
        columns = "*,case when status='ACTIVE' and expiration_date<current_date then 'EXPIRED' else status end effective_status"
    search = {
        "patients": "first_name || ' ' || last_name",
        "medications": "name || ' ' || generic_name",
        "prescribers": "first_name || ' ' || last_name",
    }.get(table, "''")
    order = "occurred_at desc,id" if table == "audit_events" else "id"
    return db.rows(
        f"""select {columns} from {table} where {search} ilike :q order by {order}
        limit :limit offset :offset""",
        q=f"%{q}%",
        offset=offset,
        limit=limit,
    )
