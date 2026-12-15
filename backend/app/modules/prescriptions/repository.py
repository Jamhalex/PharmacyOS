def current(db, id, lock=True):
    rx = db.get("prescriptions", id, lock)
    cycle = db.one(
        "select * from fill_cycles where prescription_id=:id order by cycle_number desc limit 1"
        + (" for update" if lock else ""),
        id=id,
    )
    used = db.execute(
        "select coalesce(sum(quantity_dispensed),0) from dispensings where fill_cycle_id=:id and status='COMPLETED'",
        id=cycle["id"],
    ).scalar_one()
    return rx, cycle, rx["quantity_authorized"] - used


def pending(db, id):
    return db.rows(
        """select * from dispensings where fill_cycle_id=:id
        and status in ('PREPARED','VERIFIED') order by id for update""",
        id=id,
    )


def history(db, patient):
    return db.rows(
        """select *,case when status='ACTIVE' and expiration_date < current_date
        then 'EXPIRED' else status end effective_status
        from prescriptions where patient_id=:id order by created_at desc""",
        id=patient,
    )
