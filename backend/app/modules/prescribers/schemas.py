from app.api.schemas import Person, Target


class Prescriber(Person):
    license_number: str


class EditPrescriber(Person, Target):
    pass
