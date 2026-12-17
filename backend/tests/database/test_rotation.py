import hashlib
import hmac
import json
from secrets import token_hex
from uuid import uuid4

import psycopg
import pytest


def test_legacy_retry(api, flow, monkeypatch):
    from app.database.store import Store

    flow.receive()
    inv = flow.release(flow.verified(flow.rx()))["invoice_id"]
    key = str(uuid4())
    body = dict(invoice_id=inv, amount="9", payment_method="CASH")
    former = token_hex(48)
    original = Store.execute

    # Reproduce the old writer at insertion. Never rewrite finalized records.
    def legacy_insert(self, sql, **params):
        if "insert into idempotency_records" in sql:
            canonical = json.dumps(
                [api.ids["c"], body], sort_keys=True, separators=(",", ":")
            )
            params["digest"] = hmac.new(
                former.encode(), canonical.encode(), hashlib.sha256
            ).hexdigest()
        return original(self, sql, **params)

    with monkeypatch.context() as patch:
        patch.setattr(Store, "execute", legacy_insert)
        result = api.post("c", "payments", body, key)
    api.post("c", "payments", body, key, 503)
    monkeypatch.setenv("LEGACY_IDEMPOTENCY_KEY", former)
    assert api.post("c", "payments", body, key) == result
    api.post("c", "payments", {**body, "amount": "11"}, key, 409)
    with psycopg.connect("") as db:
        assert db.execute(
            "select count(*),sum(amount) from payments where invoice_id=%s", (inv,)
        ).fetchone() == (1, 9)
        assert db.execute(
            "select length(request_hash) from idempotency_records where idempotency_key=%s",
            (key,),
        ).fetchone() == (64,)


def test_digest_rotation(api, flow, monkeypatch):
    flow.receive()
    inv = flow.release(flow.verified(flow.rx()))["invoice_id"]
    body = dict(invoice_id=inv, amount="3", payment_method="CARD")
    first, second = str(uuid4()), str(uuid4())
    result = api.post("c", "payments", body, first)
    monkeypatch.setenv("IDEMPOTENCY_KEY_NEXT", token_hex(48))
    monkeypatch.setenv("IDEMPOTENCY_KEY_ID", "NEXT")
    assert api.post("c", "payments", body, first) == result
    api.post("c", "payments", body, second)
    monkeypatch.delenv("IDEMPOTENCY_KEY_TEST")
    api.post("c", "payments", body, first, 503)
    with psycopg.connect("") as db:
        assert db.execute(
            "select count(*),sum(amount) from payments where invoice_id=%s", (inv,)
        ).fetchone() == (2, 6)
        assert db.execute(
            "select split_part(request_hash,':',2) from idempotency_records where idempotency_key=%s",
            (second,),
        ).fetchone() == ("NEXT",)


def test_reject_shared_secret(monkeypatch):
    from app.config import validate_keys

    secret = token_hex(48)
    monkeypatch.setenv("SIGNING_KEY", secret)
    monkeypatch.setenv("IDEMPOTENCY_KEY_TEST", secret)
    with pytest.raises(ValueError, match="Separate"):
        validate_keys()
