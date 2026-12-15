from uuid import uuid4

import psycopg
import pytest


def test_guards(api, flow):
    f = flow
    f.receive()
    rx = f.rx()
    d = f.verified(rx)
    inv = f.release(d)["invoice_id"]
    with psycopg.connect("", autocommit=True) as db:
        for query, args in [
            ("update dispensings set status='VERIFIED' where id=%s", (d,)),
            ("update prescriptions set status='ACTIVE' where id=%s", (rx,)),
            ("update invoices set gross_amount=0 where id=%s", (inv,)),
            (
                "update medication_packages set dispensing_units_per_package=3 where id=%s",
                (f.package,),
            ),
            (
                "update inventory_lots set quantity_on_hand=-1 where package_id=%s",
                (f.package,),
            ),
            ("delete from audit_events", ()),
            ("truncate audit_events", ()),
            ("update inventory_transactions set quantity_change=0", ()),
            (
                "insert into audit_events(id,actor_type,entity_type,entity_id,action,occurred_at) values(gen_random_uuid(),'EMPLOYEE','login',gen_random_uuid(),'TEST',now())",
                (),
            ),
            ("insert into fill_cycles values(gen_random_uuid(),%s,0)", (rx,)),
            (
                "insert into idempotency_records(id,operation_scope,idempotency_key,request_hash,operation_status,created_at) values(gen_random_uuid(),'test','sample','x','IN_PROGRESS',now())",
                (),
            ),
        ]:
            with pytest.raises(psycopg.IntegrityError):
                db.execute(query, args)
    with psycopg.connect(user="pharmacy_test", autocommit=True) as app:
        with pytest.raises(psycopg.errors.InsufficientPrivilege):
            app.execute("delete from audit_events")
        with pytest.raises(psycopg.errors.InsufficientPrivilege):
            app.execute("update invoices set gross_amount=0")


def test_expired(flow, api):
    with psycopg.connect("") as db:
        rx = uuid4()
        db.execute(
            """insert into prescriptions values(%s,%s,%s,%s,%s,%s,10,0,'Demo',current_date-5,current_date-1,'ACTIVE',now())""",
            (rx, flow.patient, flow.prescriber, flow.med, api.ids["t"], str(uuid4())),
        )
        db.execute("insert into fill_cycles values(gen_random_uuid(),%s,0)", (rx,))
    api.post(
        "t",
        "dispensings",
        dict(prescription_id=str(rx), quantity_dispensed=5),
        status=409,
    )
    assert api.post("p", "prescriptions/expire", {})["expired"] >= 1
    assert api.get("p", "prescriptions/" + str(rx))["status"] == "EXPIRED"


def test_interruption(flow, api, monkeypatch):
    from sqlalchemy.exc import OperationalError

    from app.modules.dispensing import service

    d = flow.verified(flow.rx())
    lot = flow.receive()
    key = str(uuid4())

    def fail(*args):
        raise OperationalError("simulated disconnect", {}, Exception())

    with monkeypatch.context() as patch:
        patch.setattr(service, "issue", fail)
        flow.release(d, key=key, status=503)
    with psycopg.connect("") as db:
        assert db.execute(
            "select quantity_on_hand from inventory_lots where id=%s", (lot,)
        ).fetchone() == (10,)
        assert db.execute(
            "select status from dispensings where id=%s", (d,)
        ).fetchone() == ("VERIFIED",)
        assert not db.execute(
            "select id from idempotency_records where idempotency_key=%s", (key,)
        ).fetchone()
        assert not db.execute(
            "select id from dispensing_lot_allocations where dispensing_id=%s", (d,)
        ).fetchone()
    flow.release(d, key=key)


def test_schema_matches_erd(api):
    import re
    from pathlib import Path

    erd = (
        Path("../Documents/Architecture/pharmacyos-database-erd.mmd")
        .read_text()
        .lower()
    )
    expected = {}
    for table, fields in re.findall(r"(\w+) \{([^}]+)\}", erd):
        for line in fields.strip().splitlines():
            typ, name, *_ = line.split()
            expected[table, name] = (typ, "nullable" in line)
    with psycopg.connect("") as db:
        rows = db.execute("""select table_name,column_name,udt_name,is_nullable from information_schema.columns
          where table_schema='public' and table_name<>'alembic_version'""").fetchall()
        names = {"int4": "integer", "bool": "boolean"}
        assert {
            (t, c): (names.get(kind, kind), nullable == "YES")
            for t, c, kind, nullable in rows
        } == expected
        assert len(expected) == 157
