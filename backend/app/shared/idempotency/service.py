import hmac
import json
import os
import re
from uuid import uuid4

from app.config import digest_id, digest_key
from app.core.exceptions import require


def claim(db, scope, key, body):
    require(key == key.strip() and bool(key), "invalid_key", 422)
    canonical = json.dumps(
        [str(db.actor), body.model_dump(mode="json")],
        sort_keys=True,
        separators=(",", ":"),
    )
    identifier = digest_id()
    secret = digest_key(identifier)
    require(secret is not None, "digest_key_unavailable", 503)
    digest = (
        f"v1:{identifier}:" + hmac.digest(secret, canonical.encode(), "sha256").hex()
    )
    id = uuid4()
    inserted = db.execute(
        """insert into idempotency_records
      (id,operation_scope,idempotency_key,request_hash,operation_status,created_at)
      values (:id,:scope,:key,:digest,'IN_PROGRESS',clock_timestamp())
      on conflict (operation_scope,idempotency_key) do nothing returning id""",
        id=id,
        scope=scope,
        key=key,
        digest=digest,
    ).scalar()
    if inserted:
        return id, None
    prior = db.one(
        "select * from idempotency_records where operation_scope=:scope and idempotency_key=:key",
        scope=scope,
        key=key,
    )
    return None, (prior, canonical.encode())


def replay(pair):
    prior, canonical = pair
    stored = prior["request_hash"]
    if re.fullmatch(r"[a-f0-9]{64}", stored):
        # Original unprefixed SHA-256 HMACs used the former token secret.
        secret = os.getenv("LEGACY_IDEMPOTENCY_KEY", "").encode()
        expected = stored
    else:
        match = re.fullmatch(r"v1:([A-Z0-9_]{1,32}):([a-f0-9]{64})", stored)
        require(match is not None and match[1] != "ID", "unknown_digest_format", 503)
        secret = digest_key(match[1])
        expected = match[2]
    require(secret, "digest_key_unavailable", 503)
    actual = hmac.digest(secret, canonical, "sha256").hex()
    require(hmac.compare_digest(expected, actual), "key_conflict")
    return json.loads(prior["response_reference"])


def finish(db, id, response):
    db.update(
        "idempotency_records",
        id,
        operation_status="FAILED" if "error" in response else "SUCCEEDED",
        response_reference=json.dumps(response, default=str),
        completed_at=db.now(),
    )
