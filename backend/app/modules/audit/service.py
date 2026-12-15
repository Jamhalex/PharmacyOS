def record(db, table, id, action, detail=None):
    db.insert(
        "audit_events",
        employee_id=db.actor,
        actor_type="EMPLOYEE" if db.actor else "SYSTEM",
        entity_type=table,
        entity_id=id,
        action=action,
        details=detail,
        occurred_at=db.now(),
    )
