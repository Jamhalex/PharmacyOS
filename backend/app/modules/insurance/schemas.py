from datetime import date
from typing import Literal
from uuid import UUID

from pydantic import StrictBool

from app.api.schemas import Input, Target


class Plan(Input):
    payer_name: str
    plan_name: str
    bin: str
    pcn: str
    group_number: str


class Enrollment(Input):
    patient_id: UUID
    insurance_plan_id: UUID
    member_id: str
    relationship: str
    effective_date: date
    is_primary: StrictBool = False


class End(Target):
    termination_date: date


class Claim(Input):
    dispensing_id: UUID
    patient_insurance_id: UUID
    scenario: Literal["APPROVE", "REJECT"]
