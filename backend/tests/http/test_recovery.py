import json
import os
import socket
import subprocess
import sys
import time
from concurrent.futures import ThreadPoolExecutor
from contextlib import contextmanager
from secrets import token_hex
from uuid import uuid4

import httpx
import psycopg
import pytest


@contextmanager
def server(api, fault="none", **settings):
    with socket.socket() as sock:
        sock.bind(("127.0.0.1", 0))
        port = sock.getsockname()[1]
        process = subprocess.Popen(
            [
                sys.executable,
                "-c",
                "import runpy; runpy.run_path('tests/http/worker.py')",
                str(sock.fileno()),
                fault,
            ],
            pass_fds=(sock.fileno(),),
            env={**os.environ, **settings},
        )
    try:
        with httpx.Client(
            base_url=f"http://127.0.0.1:{port}", trust_env=False, timeout=15
        ) as client:
            deadline = time.monotonic() + 30
            while True:
                try:
                    client.get("/openapi.json").raise_for_status()
                    break
                except httpx.ConnectError:
                    if process.poll() is not None or time.monotonic() > deadline:
                        pytest.fail("Uvicorn did not start")
                    time.sleep(0.05)
            remote = type(api)(client)
            remote.tokens = api.tokens.copy()
            yield remote, process
    finally:
        if process.poll() is None:
            process.terminate()
            try:
                process.wait(timeout=10)
            except subprocess.TimeoutExpired:
                process.kill()
                process.wait()


def effects(db, lot, disp, key):
    return db.execute(
        """select
        (select quantity_on_hand from inventory_lots where id=%(lot)s),
        (select count(*) from dispensing_lot_allocations where dispensing_id=%(d)s),
        (select count(*) from inventory_transactions where lot_id=%(lot)s and transaction_type='DISPENSE'),
        (select count(*) from invoices where dispensing_id=%(d)s),
        (select count(*) from audit_events),
        (select count(*) from idempotency_records where idempotency_key=%(k)s),
        (select status from dispensings where id=%(d)s)""",
        dict(lot=lot, d=disp, k=key),
    ).fetchone()


@pytest.mark.parametrize("fault,exit_code", [("before", 91), ("after", 92)])
def test_release_crash(api, flow, fault, exit_code):
    lot = flow.receive()
    disp = flow.verified(flow.rx())
    key = str(uuid4())
    body = dict(id=disp, billing_path="SELF_PAY")
    path = "dispensings/release"
    with psycopg.connect("", autocommit=True) as db:
        initial = effects(db, lot, disp, key)
        assert initial[:4] == (10, 0, 0, 0)
        with server(api, fault) as (remote, process):
            with pytest.raises((httpx.RemoteProtocolError, httpx.ReadError)):
                remote.post("p", path, body, key)
            assert process.wait(timeout=10) == exit_code
        committed = (0, 1, 1, 1, initial[4] + 4, 1, "COMPLETED")
        assert effects(db, lot, disp, key) == (
            initial if fault == "before" else committed
        )

        def persisted():
            status, reference = db.execute(
                "select operation_status,response_reference from idempotency_records where idempotency_key=%s",
                (key,),
            ).fetchone()
            assert status == "SUCCEEDED"
            return json.loads(reference)

        original = persisted() if fault == "after" else None
        with server(api) as (remote, _):
            result = remote.post("p", path, body, key)
            if original:
                assert original == result
            assert remote.post("p", path, body, key) == result == persisted()
            assert effects(db, lot, disp, key) == committed
            assert db.execute(
                "select id::text from invoices where dispensing_id=%s", (disp,)
            ).fetchone() == (result["invoice_id"],)
        print(fault, "commit crash, restart and replay verified")


def compete(remote, db, table, target, path, roles, bodies):
    # Hold the contested parent until both server sessions are waiting on locks.
    keys = [str(uuid4()), str(uuid4())]
    with ThreadPoolExecutor(2) as pool:
        with db.transaction():
            db.execute(f"select id from {table} where id=%s for update", (target,))
            jobs = [
                pool.submit(remote.post, role, path, body, key, None)
                for role, body, key in zip(roles, bodies, keys)
            ]
            deadline = time.monotonic() + 4
            while True:
                db.execute("select pg_stat_clear_snapshot()")
                waiting = db.execute(
                    """select pid from pg_stat_activity
                    where usename='pharmacy_test' and wait_event_type='Lock'
                    and query like %s""",
                    ("%from " + table + " where id=%for update%",),
                ).fetchall()
                if len(waiting) == 2:
                    break
                if time.monotonic() > deadline:
                    pytest.fail("Did not observe two waiting PostgreSQL sessions")
                time.sleep(0.02)
        results = [job.result() for job in jobs]
    assert sorted(r.status_code for r in results) == [200, 409]
    for role, body, key, res in zip(roles, bodies, keys, results):
        assert remote.post(role, path, body, key, res.status_code) == res.json()
    print("HTTP", path, "waiting PIDs", waiting, "200/409 and replay")
    return next(r.json() for r in results if r.status_code == 200)


def test_http_races_and_stale_role(api, flow):
    lot = flow.receive()
    bodies = [
        dict(id=flow.verified(flow.rx()), billing_path="SELF_PAY") for _ in range(2)
    ]
    with server(api) as (remote, _), psycopg.connect("", autocommit=True) as db:
        result = compete(
            remote, db, "medications", flow.med, "dispensings/release", "pr", bodies
        )
        assert db.execute(
            "select quantity_on_hand from inventory_lots where id=%s", (lot,)
        ).fetchone() == (0,)
        assert db.execute(
            "select count(*),sum(quantity_allocated) from dispensing_lot_allocations where inventory_lot_id=%s",
            (lot,),
        ).fetchone() == (1, 10)
        assert db.execute(
            "select count(*) from invoices where dispensing_id in (%s,%s)",
            tuple(b["id"] for b in bodies),
        ).fetchone() == (1,)
        inv = result["invoice_id"]
        pay = dict(invoice_id=inv, amount="30", payment_method="CASH")
        compete(remote, db, "invoices", inv, "payments", "cd", [pay, pay])
        assert db.execute(
            "select count(*),sum(amount) from payments where invoice_id=%s", (inv,)
        ).fetchone() == (1, 30)

        def change(role):
            remote.post(
                "a",
                "employees/access",
                dict(employee_id=api.ids["p"], role=role, is_active=True),
            )

        try:
            remote.get("p", "reports/activity")
            change("TECHNICIAN")
            remote.get("p", "reports/activity", 403)
            remote.post("p", "dispensings/release", bodies[0], status=403)
            remote.get("p", "patients")
        finally:
            change("PHARMACIST")


def test_token_rotation(api, flow):
    flow.receive()
    inv = flow.release(flow.verified(flow.rx()))["invoice_id"]
    key = str(uuid4())
    body = dict(invoice_id=inv, amount="7", payment_method="CARD")
    login = dict(email=f"{uuid4()}@synthetic.invalid", password=token_hex(24))
    with server(api) as (remote, _):
        remote.post(
            "a",
            "employees",
            dict(**login, role="CASHIER", first_name="Demo", last_name="Rotation"),
        )
        old = remote.post(None, "login", login)["access_token"]
        remote.tokens["new"] = old
        result = remote.post("new", "payments", body, key)
    with server(api, SIGNING_KEY=token_hex(48)) as (remote, _):
        remote.tokens["new"] = old
        remote.get("new", "payments", 401)
        remote.tokens["new"] = remote.post(None, "login", login)["access_token"]
        assert remote.post("new", "payments", body, key) == result
        remote.post("new", "payments", {**body, "amount": "8"}, key, 409)
    with psycopg.connect("") as db:
        assert db.execute(
            "select count(*),sum(amount) from payments where invoice_id=%s", (inv,)
        ).fetchone() == (1, 7)
