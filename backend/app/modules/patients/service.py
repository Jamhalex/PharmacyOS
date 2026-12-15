from app.core.exceptions import require
from app.modules.audit.service import record


def save(db, data):
    require(data.date_of_birth <= db.now().date(), "future_birth")
    fields = data.model_dump(exclude={"id"})
    if hasattr(data, "id"):
        id = data.id
        db.update("patients", id, **fields)
    else:
        id = db.insert("patients", **fields, created_at=db.now())
    record(db, "patients", id, "SAVE")
    return {"id": id}
