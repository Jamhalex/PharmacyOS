from concurrent.futures import ThreadPoolExecutor
from threading import Barrier
from uuid import uuid4

import psycopg


def race(api, monkeypatch, path, roles, bodies):
    from app.database.store import Store

    original = Store.get
    barrier = Barrier(2, timeout=10)
    sessions = set()
    target = "medications" if path.endswith("release") else "invoices"

    def synchronized(self, table, id, lock=False):
        if table == target and lock:
            sessions.add(self.execute("select pg_backend_pid()").scalar_one())
            barrier.wait()
        return original(self, table, id, lock)

    keys = [str(uuid4()), str(uuid4())]
    with monkeypatch.context() as patch, ThreadPoolExecutor(2) as pool:
        patch.setattr(Store, "get", synchronized)
        futures = [
            pool.submit(api.post, r, path, b, k, None)
            for r, b, k in zip(roles, bodies, keys)
        ]
        results = [f.result() for f in futures]
    assert len(sessions) == 2
    assert sorted(r.status_code for r in results) == [200, 409], [
        r.text for r in results
    ]
    for role, body, key, result in zip(roles, bodies, keys, results):
        assert api.post(role, path, body, key, result.status_code) == result.json()
    print(path, "sessions", sessions, "one success, one conflict, both replayed")


def test_last_stock(flow, api, monkeypatch):
    lot = flow.receive()
    requests = [
        dict(id=flow.verified(flow.rx()), billing_path="SELF_PAY") for _ in range(2)
    ]
    race(api, monkeypatch, "dispensings/release", "pr", requests)
    with psycopg.connect("") as db:
        assert db.execute(
            "select quantity_on_hand from inventory_lots where id=%s", (lot,)
        ).fetchone() == (0,)
        assert db.execute(
            "select count(*) from dispensing_lot_allocations where inventory_lot_id=%s",
            (lot,),
        ).fetchone() == (1,)
        assert db.execute(
            "select count(*) from invoices where dispensing_id in (%s,%s)",
            tuple(b["id"] for b in requests),
        ).fetchone() == (1,)


def test_balance(flow, api, monkeypatch):
    flow.receive()
    invoice = flow.release(flow.verified(flow.rx()))["invoice_id"]
    body = dict(invoice_id=invoice, amount="30", payment_method="CARD")
    race(api, monkeypatch, "payments", "cd", [body, body])
    with psycopg.connect("") as db:
        assert db.execute(
            "select count(*),sum(amount) from payments where invoice_id=%s", (invoice,)
        ).fetchone() == (1, 30)


def test_simultaneous_key(flow, api, monkeypatch):
    from app.shared.idempotency import service

    flow.receive()
    invoice = flow.release(flow.verified(flow.rx()))["invoice_id"]
    key = str(uuid4())
    barrier = Barrier(2, timeout=10)
    original = service.claim

    def wait(db, *args):
        db.execute("select 1")
        barrier.wait()
        return original(db, *args)

    with monkeypatch.context() as patch, ThreadPoolExecutor(2) as pool:
        patch.setattr(service, "claim", wait)
        body = dict(invoice_id=invoice, amount="5", payment_method="CASH")
        futures = [pool.submit(api.post, "c", "payments", body, key) for _ in range(2)]
        assert futures[0].result() == futures[1].result()
    with psycopg.connect("") as db:
        assert db.execute(
            "select count(*),sum(amount) from payments where invoice_id=%s", (invoice,)
        ).fetchone() == (1, 5)
