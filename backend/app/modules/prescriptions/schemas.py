from datetime import date
from uuid import UUID

from pydantic import Field, StrictInt

from app.api.schemas import Count, Input


class Prescription(Input):
    patient_id: UUID
    medication_id: UUID
    prescriber_id: UUID
    prescription_number: str
    quantity_authorized: Count
    refills_authorized: StrictInt = Field(ge=0, le=2147483647)
    written_date: date
    expiration_date: date
    directions: str
