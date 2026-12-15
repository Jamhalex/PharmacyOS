import hashlib
import hmac
import json
from uuid import uuid4

from app.config import signing_key
from app.core.exceptions import require


def claim(db, scope, key, body):
    require(key == key.strip() and bool(key), "invalid_key", 422)
    canonical = json.dumps(
        [str(db.actor), body.model_dump(mode="json")],
        sort_keys=True,
        separators=(",", ":"),
    )
    digest = hmac.new(
        signing_key().encode(), canonical.encode(), hashlib.sha256
    ).hexdigest()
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
    return None, (prior, digest)


def replay(pair):
    prior, digest = pair
    require(hmac.compare_digest(prior["request_hash"], digest), "key_conflict")
    return json.loads(prior["response_reference"])


def finish(db, id, response):
    db.update(
        "idempotency_records",
        id,
        operation_status="FAILED" if "error" in response else "SUCCEEDED",
        response_reference=json.dumps(response, default=str),
        completed_at=db.now(),
    )
