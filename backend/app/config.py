import os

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
