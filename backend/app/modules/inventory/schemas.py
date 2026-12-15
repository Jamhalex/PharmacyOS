from datetime import date
from uuid import UUID

from pydantic import Field, StrictInt

from app.api.schemas import Count, Input, UnitCost


class Receipt(Input):
    package_id: UUID
    lot_number: str
    expiration_date: date
    packages_received: Count
    acquisition_unit_cost: UnitCost


class Adjustment(Input):
    lot_id: UUID
    quantity_change: StrictInt = Field(ge=-2147483648, le=2147483647)
    reason: str
