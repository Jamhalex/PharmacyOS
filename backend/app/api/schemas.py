from decimal import Decimal
from typing import Annotated
from uuid import UUID

from pydantic import BaseModel, BeforeValidator, ConfigDict, Field, StrictInt


class Input(BaseModel):
    model_config = ConfigDict(
        extra="forbid", str_strip_whitespace=True, str_min_length=1, str_max_length=300
    )


class Target(Input):
    id: UUID


Count = Annotated[StrictInt, Field(gt=0, le=2147483647)]


def exact(scale):
    def validate(value):
        if not isinstance(value, (str, int, Decimal)) or isinstance(value, bool):
            raise ValueError("Use decimal strings for USD")
        try:
            number = Decimal(value)
        except ArithmeticError:
            raise ValueError("Invalid decimal")
        if (
            not number.is_finite()
            or number.as_tuple().exponent < -scale
            or not 0 <= number < 10**10
        ):
            raise ValueError("Invalid amount or precision")
        return number

    return BeforeValidator(validate)


Money = Annotated[Decimal, exact(2)]
UnitCost = Annotated[Decimal, exact(6)]


class Person(Input):
    first_name: str
    last_name: str
    phone: str | None = None
    address: str | None = None
