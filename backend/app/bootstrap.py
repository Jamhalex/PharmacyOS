from getpass import getpass

from app.database.session import Session
from app.database.store import Store
from app.modules.employees.schemas import Employee
from app.modules.employees.service import create


def provision(data):
    with Session.begin() as session:
        db = Store(session)
        db.execute("select pg_advisory_xact_lock(340121)")
        if data.role != "ADMINISTRATOR" or db.rows("select id from employees limit 1"):
            raise RuntimeError("Bootstrap only permits the first administrator")
        return create(db, data)


if __name__ == "__main__":
    provision(
        Employee(
            email=input("Email: "),
            first_name=input("First name: "),
            last_name=input("Last name: "),
            password=getpass("Password (12+ characters): "),
            role="ADMINISTRATOR",
        )
    )
