from typing import Literal
from uuid import UUID

from pydantic import StrictBool, field_validator

from app.api.schemas import Count, Input, Money, Target


class Concept(Input):
    name: str
    generic_name: str
    strength: str
    dosage_form: str
    dispensing_unit: Literal["TABLET", "CAPSULE", "EACH"]
    demo_unit_price: Money


class Product(Input):
    medication_id: UUID
    brand_name: str | None = None
    manufacturer: str
    product_code: str


class Package(Input):
    product_id: UUID
    ndc: str | None = None
    package_description: str
    dispensing_units_per_package: Count

    @field_validator("ndc", mode="before")
    @classmethod
    def normalize(cls, v):
        if v is None:
            return None
        if not isinstance(v, str):
            raise ValueError("Expected text")
        if not v.strip():
            return None
        v = v.strip().replace("-", "")
        if not v.isascii() or not v.isdigit():
            raise ValueError("Use synthetic digits")
        return v


class Price(Target):
    demo_unit_price: Money


class Activation(Target):
    kind: Literal["medications", "medication_products", "medication_packages"]
    is_active: StrictBool
