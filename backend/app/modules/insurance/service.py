from uuid import uuid4

from app.core.exceptions import require
from app.modules.audit.service import record
from app.modules.dispensing.repository import work
from app.modules.prescriptions.domain import eligible


def plan(db, data):
    id = db.insert("insurance_plans", **data.model_dump(), is_active=True)
    record(db, "insurance_plans", id, "CREATE")
    return {"id": id}


def enroll(db, data):
    require(
        db.get("insurance_plans", data.insurance_plan_id, True)["is_active"],
        "inactive_plan",
    )
    if data.is_primary:
        db.get("patients", data.patient_id, True)
        db.execute(
            "update patient_insurance set is_primary=false where patient_id=:id and is_primary",
            id=data.patient_id,
        )
    id = db.insert("patient_insurance", **data.model_dump())
    record(db, "patient_insurance", id, "ENROLL")
    return {"id": id}


def terminate(db, data):
    row = db.get("patient_insurance", data.id, True)
    require(row["termination_date"] is None, "already_ended")
    db.update(
        "patient_insurance",
        data.id,
        is_primary=False,
        termination_date=data.termination_date,
    )
    record(db, "patient_insurance", data.id, "END")
    return {"id": data.id}


def latest(db, id):
    claims = db.rows(
        "select * from insurance_claims where dispensing_id=:id for update", id=id
    )
    if not claims:
        return None, None
    claim = claims[0]
    return claim, db.one(
        """select * from insurance_claim_attempts where insurance_claim_id=:id
        order by attempt_number desc limit 1""",
        id=claim["id"],
    )


def submit(db, data):
    rx, _, _, disp = work(db, data.dispensing_id)
    require(disp["status"] == "PREPARED", "not_prepared")
    enrollment = db.get("patient_insurance", data.patient_insurance_id)
    plan = db.get("insurance_plans", enrollment["insurance_plan_id"], True)
    row = db.get("patient_insurance", enrollment["id"], True)
    claim, previous = latest(db, disp["id"])
    now = db.now()
    today = now.date()
    eligible(rx, today)
    require(
        plan["is_active"]
        and row["patient_id"] == rx["patient_id"]
        and row["effective_date"] <= today
        and (not row["termination_date"] or today <= row["termination_date"]),
        "invalid_enrollment",
    )
    if claim:
        require(
            claim["patient_insurance_id"] == row["id"]
            and previous["response_status"] == "REJECTED",
            "claim_closed",
        )
        id = claim["id"]
        number = previous["attempt_number"] + 1
    else:
        id = db.insert(
            "insurance_claims",
            dispensing_id=disp["id"],
            patient_insurance_id=row["id"],
            claim_reference=str(uuid4()),
            created_at=now,
        )
        number = 1
    approved = data.scenario == "APPROVE"
    result = "APPROVED" if approved else "REJECTED"
    # Synthetic benefit covers up to USD 10 per dispensing.
    amount = min(disp["gross_amount"], 10) if approved else 0
    attempt = db.insert(
        "insurance_claim_attempts",
        insurance_claim_id=id,
        attempt_number=number,
        submitted_amount=disp["gross_amount"],
        approved_amount=amount,
        response_status=result,
        rejection_reason=None if approved else "SIMULATED_REJECTION",
        submitted_at=now,
        adjudicated_at=now,
    )
    record(db, "insurance_claim_attempts", attempt, result)
    return {
        "id": id,
        "attempt_id": attempt,
        "attempt_number": number,
        "response_status": result,
        "approved_amount": str(amount),
        "simulated": True,
    }
