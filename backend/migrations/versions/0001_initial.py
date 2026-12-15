"""Single-pharmacy schema. Only grant to a dedicated, non-owner login."""

import os
import re
from pathlib import Path

from alembic import op

revision = "0001"
down_revision = None
ddl = Path(__file__).with_suffix(".sql").read_text()
tables = re.findall(r"^create table (\w+)", ddl, re.MULTILINE)
mutable = {
    "employees": "first_name last_name email password_hash role is_active",
    "patients": "first_name last_name date_of_birth phone address",
    "prescribers": "first_name last_name phone address",
    "medications": "demo_unit_price is_active",
    "medication_products": "is_active",
    "medication_packages": "is_active",
    "prescriptions": "status",
    "dispensings": "status verified_by verified_at verified_role released_by released_role released_at",
    "inventory_lots": "quantity_on_hand",
    "insurance_plans": "is_active",
    "patient_insurance": "termination_date is_primary",
    "idempotency_records": "operation_status response_reference completed_at",
}


def upgrade():
    db = op.get_bind()
    db.exec_driver_sql(ddl)
    role = os.environ.get("APP_DB_ROLE")
    if role:
        role = db.dialect.identifier_preparer.quote_identifier(role)
    for table in tables:
        fields = mutable.get(table, "").split()
        args = ",".join(repr(f) for f in fields)
        db.exec_driver_sql(
            f"create trigger restrict_history before insert or update or delete on {table} for each row execute function guard_history({args})"
        )
        db.exec_driver_sql(
            f"create trigger no_truncate before truncate on {table} for each statement execute function guard_history()"
        )
        db.exec_driver_sql(f"revoke all on {table} from public")
        if role:
            db.exec_driver_sql(f"grant select, insert on {table} to {role}")
            # PostgreSQL requires one UPDATE privilege for FOR UPDATE.
            # The history trigger still rejects every UPDATE on these tables.
            if table in {"fill_cycles", "insurance_claims", "invoices", "payments"}:
                db.exec_driver_sql(f"grant update (id) on {table} to {role}")
            if fields:
                db.exec_driver_sql(
                    f"grant update ({','.join(fields)}) on {table} to {role}"
                )


def downgrade():
    for table in reversed(tables):
        op.drop_table(table)
    op.execute("drop function require_outcome()")
    op.execute("drop function guard_history()")
