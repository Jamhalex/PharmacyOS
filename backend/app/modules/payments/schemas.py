from typing import Literal
from uuid import UUID

from app.api.schemas import Input, Money


class Payment(Input):
    invoice_id: UUID
    amount: Money
    payment_method: Literal["CASH", "CARD"]


class Adjustment(Input):
    invoice_id: UUID
    payment_id: UUID
    amount: Money
    adjustment_type: Literal["CORRECTION", "REFUND"]
    reason: str
