from app.core.exceptions import require
from app.modules.audit.service import record


def path(db, kind, id, active=True):
    package = db.get(kind, id) if kind == "medication_packages" else None
    product_id = package["product_id"] if package else id
    product = (
        db.get("medication_products", product_id) if kind != "medications" else None
    )
    concept = db.get("medications", product["medication_id"] if product else id, True)
    if product:
        product = db.get("medication_products", product_id, True)
    if package:
        package = db.get(kind, id, True)
    if active:
        require(
            all(row["is_active"] for row in (concept, product, package) if row),
            "inactive_catalog",
        )
    return concept, product, package


def add(db, table, data):
    id = db.insert(table, **data.model_dump(), is_active=True)
    record(db, table, id, "CREATE")
    return {"id": id}


def concept(db, data):
    forms = {
        "TABLET": {"TABLET"},
        "CAPSULE": {"CAPSULE"},
        "EACH": {"DEVICE", "EACH", "INHALER"},
    }
    require(
        data.dosage_form.upper() in forms[data.dispensing_unit], "unsupported_form", 422
    )
    return add(db, "medications", data)


def product(db, data):
    path(db, "medications", data.medication_id)
    return add(db, "medication_products", data)


def package(db, data):
    path(db, "medication_products", data.product_id)
    return add(db, "medication_packages", data)


def price(db, data):
    path(db, "medications", data.id, False)
    db.update("medications", data.id, demo_unit_price=data.demo_unit_price)
    record(db, "medications", data.id, "PRICE_CHANGED")
    return {"id": data.id}


def activate(db, data):
    path(db, data.kind, data.id, False)
    db.update(data.kind, data.id, is_active=data.is_active)
    record(db, data.kind, data.id, "ACTIVATE" if data.is_active else "DEACTIVATE")
    return {"id": data.id}
