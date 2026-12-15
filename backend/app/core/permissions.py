from app.core.exceptions import require

ADMIN = "ADMINISTRATOR"
TECH = "TECHNICIAN"
PHARM = "PHARMACIST"
CASH = "CASHIER"


def authorize(db, roles, target=None):
    ids = sorted({db.actor, target} if target else {db.actor})
    for id in ids:
        row = db.get("employees", id, True)
        if id == db.actor:
            require(row["is_active"] and row["role"] in roles, "forbidden", 403)
