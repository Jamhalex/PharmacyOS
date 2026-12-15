from app.modules.audit.service import record


def save(db, data):
    if hasattr(data, "id"):
        id = data.id
        db.update("prescribers", id, **data.model_dump(exclude={"id"}))
    else:
        id = db.insert("prescribers", **data.model_dump())
    record(db, "prescribers", id, "SAVE")
    return {"id": id}
