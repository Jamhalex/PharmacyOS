from datetime import date

from app.api.schemas import Person, Target


class Patient(Person):
    date_of_birth: date


class EditPatient(Patient, Target):
    pass
