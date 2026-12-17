RX_COLUMNS = """id,patient_id,prescriber_id,medication_id,created_by,prescription_number,
    quantity_authorized,refills_authorized,directions,written_date,expiration_date,status,created_at"""
RX_SUMMARY = (
    RX_COLUMNS
    + """,case when status='ACTIVE' and expiration_date < current_date
    then 'EXPIRED' else status end effective_status"""
)


def current(db, id, lock=True):
    rx = db.one(
        f"select {RX_COLUMNS} from prescriptions where id=:id"
        + (" for update" if lock else ""),
        id=id,
    )
    cycle = db.one(
        "select id,prescription_id,cycle_number from fill_cycles where prescription_id=:id order by cycle_number desc limit 1"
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


def history(db, patient, offset, limit):
    return db.rows(
        f"""select {RX_SUMMARY} from prescriptions where patient_id=:id
        order by created_at desc,id limit :limit offset :offset""",
        id=patient,
        limit=limit,
        offset=offset,
    )
