import os
import re

from sqlalchemy.engine import make_url


def database_url():
    url = make_url(os.environ["DATABASE_URL"])
    if url.get_backend_name() != "postgresql":
        raise ValueError("PostgreSQL required")
    return url.set(drivername="postgresql+psycopg")


def signing_key():
    key = os.environ["SIGNING_KEY"]
    if len(key.encode()) < 32:
        raise ValueError("Use at least 32 random bytes for SIGNING_KEY")
    return key


def digest_id():
    return os.environ["IDEMPOTENCY_KEY_ID"]


def digest_key(identifier):
    if identifier == "ID" or not re.fullmatch(r"[A-Z0-9_]{1,32}", identifier):
        raise ValueError("Invalid idempotency key identifier")
    key = os.environ.get("IDEMPOTENCY_KEY_" + identifier)
    if key is None:
        return None
    if len(key.encode()) < 32:
        raise ValueError("Use at least 32 random bytes per idempotency key")
    return key.encode()


def validate_keys():
    token_secret = signing_key().encode()
    if digest_key(digest_id()) is None:
        raise ValueError("Missing active idempotency key")
    for name in os.environ:
        if name.startswith("IDEMPOTENCY_KEY_") and name != "IDEMPOTENCY_KEY_ID":
            if digest_key(name.removeprefix("IDEMPOTENCY_KEY_")) == token_secret:
                raise ValueError("Separate token and idempotency keys required")
    legacy = os.getenv("LEGACY_IDEMPOTENCY_KEY")
    if legacy is not None and len(legacy.encode()) < 32:
        raise ValueError("Invalid legacy idempotency key")
