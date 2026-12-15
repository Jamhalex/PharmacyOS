import os
from datetime import datetime, timedelta, timezone
from secrets import token_hex
from uuid import uuid4

import pytest


def uid():
    return str(uuid4())


def day(days=0):
    return (datetime.now(timezone.utc).date() + timedelta(days=days)).isoformat()


class Api:
    def __init__(self, client):
        self.client = client
        self.tokens = {}
        self.ids = {}

    def post(self, role, path, body, key=None, status=200):
        headers = {"Idempotency-Key": key or uid()}
        if role:
            headers["Authorization"] = "Bearer " + self.tokens[role]
        res = self.client.post("/api/v1/" + path, json=body, headers=headers)
        if status is None:
            return res
        assert res.status_code == status, (path, res.status_code, res.text)
        return res.json()

    def get(self, role, path, status=200):
        res = self.client.get(
            "/api/v1/" + path, headers={"Authorization": "Bearer " + self.tokens[role]}
        )
        assert res.status_code == status, (path, res.text)
        return res.json()


@pytest.fixture(scope="session")
def api():
    from pathlib import Path

    from sqlalchemy.engine import make_url

    url = make_url(os.environ["DATABASE_URL"])
    assert (
        url.username == "pharmacy_test"
        and Path(url.query["host"]).parent == Path.cwd()
        and Path(url.query["host"]).name.startswith(".pgsuite.")
    )
    from fastapi.testclient import TestClient

    from app.bootstrap import provision
    from app.main import app
    from app.modules.employees.schemas import Employee

    with TestClient(app) as client:
        a = Api(client)
        for tag, role in zip(
            "atprcd",
            [
                "ADMINISTRATOR",
                "TECHNICIAN",
                "PHARMACIST",
                "PHARMACIST",
                "CASHIER",
                "CASHIER",
            ],
        ):
            login = dict(email=tag + "@synthetic.invalid", password=token_hex(16))
            data = dict(**login, first_name="Synthetic", last_name=tag, role=role)
            result = (
                provision(Employee(**data))
                if tag == "a"
                else a.post("a", "employees", data)
            )
            a.ids[tag] = str(result["id"])
            a.tokens[tag] = a.post(None, "login", login)["access_token"]
        yield a


class Workflow:
    def __init__(self, a):
        self.a = a
        self.t = lambda path, **kw: a.post("t", path, kw)["id"]
        self.patient = self.t(
            "patients",
            first_name="Demo",
            last_name="Synthetic",
            date_of_birth="2000-01-01",
        )
        self.prescriber = self.t(
            "prescribers", first_name="Demo", last_name="Example", license_number=uid()
        )
        self.med = self.t(
            "medications",
            name="Synthetic",
            generic_name="Example",
            strength="Demo",
            dosage_form="Tablet",
            dispensing_unit="TABLET",
            demo_unit_price="3.00",
        )
        self.product = self.t(
            "products", medication_id=self.med, manufacturer="Demo", product_code=uid()
        )
        self.package = self.t(
            "packages",
            product_id=self.product,
            package_description="Box",
            dispensing_units_per_package=5,
        )

    def rx(self, n=10, refills=0):
        return self.t(
            "prescriptions",
            patient_id=self.patient,
            medication_id=self.med,
            prescriber_id=self.prescriber,
            prescription_number=uid(),
            quantity_authorized=n,
            refills_authorized=refills,
            directions="Synthetic only",
            written_date=day(),
            expiration_date=day(20),
        )

    def receive(self, n=2, days=10, lot=None, cost="0.125000"):
        return self.t(
            "inventory/receipts",
            package_id=self.package,
            lot_number=lot or uid(),
            expiration_date=day(days),
            packages_received=n,
            acquisition_unit_cost=cost,
        )

    def prepare(self, rx, n=10):
        return self.t("dispensings", prescription_id=rx, quantity_dispensed=n)

    def verified(self, rx, n=10):
        id = self.prepare(rx, n)
        self.a.post("p", "dispensings/verify", {"id": id})
        return id

    def release(self, id, **kw):
        return self.a.post(
            "p", "dispensings/release", dict(id=id, billing_path="SELF_PAY"), **kw
        )

    def enrollment(self):
        plan = self.t(
            "plans",
            payer_name="Synthetic",
            plan_name="Demo",
            bin="1",
            pcn="2",
            group_number=uid(),
        )
        return self.t(
            "enrollments",
            patient_id=self.patient,
            insurance_plan_id=plan,
            member_id=uid(),
            relationship="SELF",
            effective_date=day(),
            is_primary=True,
        )


@pytest.fixture
def flow(api):
    return Workflow(api)
