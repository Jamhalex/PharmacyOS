import time
from decimal import Decimal

from fastapi.encoders import jsonable_encoder
from sqlalchemy.exc import DataError, DBAPIError, IntegrityError

from app.core.exceptions import Rejected
from app.core.permissions import authorize
from app.database.session import Session
from app.database.store import Store
from app.shared.idempotency import service as keys


def run(actor, scope, key, roles, body, service):
    for attempt in range(3):
        try:
            with Session.begin() as session:
                db = Store(session, actor)
                id, prior = keys.claim(db, scope, key, body)
                authorize(db, roles, getattr(body, "employee_id", None))
                if prior:
                    result = keys.replay(prior)
                else:
                    try:
                        with session.begin_nested():
                            result = service(db, body)
                    except Rejected as exc:
                        result = {"error": exc.code, "status": exc.status}
                    except (IntegrityError, DataError) as exc:
                        if exc.orig.sqlstate not in {
                            "23503",
                            "23505",
                            "23514",
                            "22003",
                        }:
                            raise
                        result = {"error": "constraint_conflict", "status": 409}
                    keys.finish(db, id, result)
            if "error" in result:
                raise Rejected(result["error"], result["status"])
            return result
        except DBAPIError as exc:
            if (
                getattr(exc.orig, "sqlstate", None) not in {"40001", "40P01", "55P03"}
                or attempt == 2
            ):
                raise
            time.sleep(0.04 * (2**attempt))


def read(actor, roles, query):
    with Session.begin() as session:
        db = Store(session, actor)
        authorize(db, roles)
        return jsonable_encoder(query(db), custom_encoder={Decimal: str})
