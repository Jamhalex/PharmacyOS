from typing import Literal
from uuid import UUID

from app.api.schemas import Count, Input, Target


class Prepare(Input):
    prescription_id: UUID
    quantity_dispensed: Count


class Release(Target):
    billing_path: Literal["INSURED", "SELF_PAY"]
