from typing import Literal
from uuid import UUID

from pydantic import BaseModel, ConfigDict, Field, StrictBool

Role = Literal["ADMINISTRATOR", "TECHNICIAN", "PHARMACIST", "CASHIER"]


class Login(BaseModel):
    model_config = ConfigDict(extra="forbid")
    email: str = Field(pattern=r"^[^@\s]+@[^@\s]+$", max_length=254)
    password: str = Field(min_length=12, max_length=256, repr=False)


class Employee(Login):
    first_name: str = Field(min_length=1, max_length=100)
    last_name: str = Field(min_length=1, max_length=100)
    role: Role


class Access(BaseModel):
    model_config = ConfigDict(extra="forbid")
    employee_id: UUID
    role: Role
    is_active: StrictBool
