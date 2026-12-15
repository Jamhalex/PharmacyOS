from secrets import token_hex
from uuid import uuid4

from app.core.exceptions import require
from app.core.security import hasher, matches, token
from app.database.session import Session
from app.database.store import Store
from app.modules.audit.service import record

dummy = hasher.hash(token_hex(32))


def login(data):
    with Session.begin() as session:
        db = Store(session)
        rows = db.rows(
            "select * from employees where email=:email for update",
            email=data.email.lower(),
        )
        user = rows[0] if rows else None
        valid = (
            matches(user["password_hash"] if user else dummy, data.password)
            and user
            and user["is_active"]
        )
        db.actor = user["id"] if user else None
        record(
            db,
            "employees" if user else "login",
            db.actor or uuid4(),
            "LOGIN" if valid else "LOGIN_FAILED",
        )
    require(valid, "invalid_credentials", 401)
    return {"access_token": token(db.actor), "token_type": "bearer"}


def create(db, data):
    id = db.insert(
        "employees",
        first_name=data.first_name.strip(),
        last_name=data.last_name.strip(),
        email=data.email.lower(),
        password_hash=hasher.hash(data.password),
        role=data.role,
        is_active=True,
        created_at=db.now(),
    )
    record(db, "employees", id, "CREATE", data.role)
    return {"id": id}


def access(db, data):
    require(data.employee_id != db.actor, "self_access_change")
    db.update("employees", data.employee_id, role=data.role, is_active=data.is_active)
    record(
        db,
        "employees",
        data.employee_id,
        "ACCESS_CHANGED",
        data.role if data.is_active else "DISABLED",
    )
    return {"id": data.employee_id}
