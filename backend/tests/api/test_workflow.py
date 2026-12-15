from decimal import Decimal
from uuid import uuid4


def test_partials_refill_replay(api, flow):
    f = flow
    f.receive(4)
    rx = f.rx(10, 1)
    d = f.verified(rx, 4)
    key = str(uuid4())
    first = f.release(d, key=key)
    assert first["cycle_outcome"] == "PARTIAL"
    assert f.release(d, key=key) == first
    f.release(d, status=409)
    api.post(
        "p",
        "dispensings/release",
        dict(id=d, billing_path="INSURED"),
        key=key,
        status=409,
    )
    assert api.get("t", "prescriptions/" + rx)["remaining"] == 6
    api.post(
        "t", "dispensings", dict(prescription_id=rx, quantity_dispensed=7), status=409
    )
    assert f.release(f.verified(rx, 6))["cycle_outcome"] == "REFILL"
    state = api.get("p", "prescriptions/" + rx)
    assert (state["cycle_number"], state["remaining"]) == (1, 10)
    assert f.release(f.verified(rx))["cycle_outcome"] == "EXHAUSTED"
    assert api.get("p", "prescriptions/" + rx)["status"] == "EXHAUSTED"


def test_self_pay_refund(api, flow):
    f = flow
    f.receive()
    d = f.prepare(f.rx())
    claim = dict(
        dispensing_id=d, patient_insurance_id=f.enrollment(), scenario="REJECT"
    )
    assert api.post("t", "claims", claim)["response_status"] == "REJECTED"
    api.post("p", "dispensings/verify", {"id": d})
    api.post("p", "dispensings/release", dict(id=d, billing_path="INSURED"), status=409)
    inv = f.release(d)["invoice_id"]

    def balance():
        return Decimal(api.get("c", "invoices/" + inv)["balance"])

    assert balance() == 30
    pay = dict(invoice_id=inv, amount="30", payment_method="CASH")
    key = str(uuid4())
    receipt = api.post("c", "payments", pay, key)
    assert api.post("c", "payments", pay, key) == receipt and balance() == 0
    refund = dict(
        invoice_id=inv,
        payment_id=receipt["id"],
        amount="5",
        adjustment_type="REFUND",
        reason="Synthetic",
    )
    api.post("c", "payments/adjustments", refund)
    assert balance() == 5
    api.post("c", "payments/adjustments", {**refund, "amount": "26"}, status=409)
    api.post("c", "payments/adjustments", {**refund, "adjustment_type": "CORRECTION"})
    assert balance() == 10


def test_approval_price_and_ownership(api, flow):
    f = flow
    f.receive()
    d = f.prepare(f.rx())
    api.post("t", "catalog/price", dict(id=f.med, demo_unit_price="8.00"))
    owner = f.patient
    f.patient = f.t(
        "patients",
        first_name="Other",
        last_name="Synthetic",
        date_of_birth="2001-01-02",
    )
    claim = dict(
        dispensing_id=d, patient_insurance_id=f.enrollment(), scenario="REJECT"
    )
    api.post("t", "claims", claim, status=409)
    f.patient = owner
    claim["patient_insurance_id"] = f.enrollment()
    first = api.post("t", "claims", claim)
    second = api.post("t", "claims", {**claim, "scenario": "APPROVE"})
    assert first["id"] == second["id"] and second["attempt_number"] == 2
    api.post("t", "claims", claim, status=409)
    api.post("p", "dispensings/verify", {"id": d})
    f.release(d, status=409)
    inv = api.post("r", "dispensings/release", dict(id=d, billing_path="INSURED"))[
        "invoice_id"
    ]
    row = api.get("c", "invoices/" + inv)
    assert (
        Decimal(row["balance"]) == 20
        and Decimal(row["gross_amount"]) == 30
        and Decimal(row["net_received"]) == 0
    )


def test_stock_failure_and_cancel(api, flow):
    f = flow
    expired = f.receive(2, -1)
    usable = f.receive(1)
    rx = f.rx()
    d = f.verified(rx)
    key = str(uuid4())
    assert f.release(d, key=key, status=409)["detail"] == "insufficient_stock"
    fresh = f.receive(1, 2)
    f.release(d, key=key, status=409)
    api.post("p", "prescriptions/cancel", dict(id=rx))
    f.release(d, status=409)
    stock = {r["id"]: r["quantity_on_hand"] for r in api.get("t", "reports/inventory")}
    assert [stock[i] for i in (expired, usable, fresh)] == [10, 5, 5]
    assert api.get("p", "prescriptions/" + rx)["status"] == "CANCELLED"


def test_role_change(api, flow):
    f = flow
    f.receive()
    d = f.verified(f.rx())

    def change(role, active=True):
        api.post(
            "a",
            "employees/access",
            dict(employee_id=api.ids["p"], role=role, is_active=active),
        )

    try:
        change("TECHNICIAN")
        f.release(d, status=403)
        change("PHARMACIST", False)
        api.get("p", "prescriptions", 403)
        api.post("r", "dispensings/release", dict(id=d, billing_path="SELF_PAY"))
        row = next(r for r in api.get("r", "dispensings?limit=200") if r["id"] == d)
        assert (
            row["verified_role"] == "PHARMACIST"
            and row["verified_by"] == api.ids["p"]
            and row["released_by"] == api.ids["r"]
        )
    finally:
        change("PHARMACIST")


def test_access(api):
    assert api.client.get("/api/v1/patients").status_code == 401
    api.post(
        None,
        "login",
        dict(email="missing@synthetic.invalid", password="synthetic-incorrect"),
        status=401,
    )
    api.get("t", "audit", 403)
    api.get("c", "patients", 403)
    assert "password_hash" not in api.get("a", "employees")[0]
    assert api.get("a", "audit")[0]["actor_type"] == "SYSTEM"
    assert api.get("a", "reports/activity")
    assert api.get("c", "reports/financial")


def test_fefo_and_foreign_stock(api, flow):
    f = flow
    old = f.receive(1, 1)
    late = f.receive(2, 10)
    f.release(f.verified(f.rx(6), 6))
    stock = {r["id"]: r for r in api.get("t", "reports/inventory")}
    assert stock[old]["quantity_on_hand"] == 0 and stock[late]["quantity_on_hand"] == 9
    assert stock[old]["reconciled"] and stock[late]["reconciled"]
    f.med = f.t(
        "medications",
        name="Other",
        generic_name="Synthetic",
        strength="Demo",
        dosage_form="Tablet",
        dispensing_unit="TABLET",
        demo_unit_price="1",
    )
    f.release(f.verified(f.rx(1), 1), status=409)


def test_same_lot_receipts_and_adjustment(api, flow):
    f = flow
    lot = f.receive(1, lot="A")
    assert f.receive(1, lot="A", cost="0.140000") == lot
    api.post(
        "t",
        "inventory/adjustments",
        dict(lot_id=lot, quantity_change=-11, reason="Demo"),
        status=409,
    )
    api.post(
        "t",
        "inventory/adjustments",
        dict(lot_id=lot, quantity_change=-1, reason="Demo"),
    )
    rows = api.get("t", "inventory/movements?limit=200")
    assert {r["acquisition_unit_cost"] for r in rows if r["lot_id"] == lot} == {
        "0.125000",
        "0.140000",
        None,
    }
    assert (
        next(r for r in api.get("t", "reports/inventory") if r["id"] == lot)[
            "quantity_on_hand"
        ]
        == 9
    )


def test_catalog_conversion_and_roles(api, flow):
    f = flow
    old = f.receive(1)
    api.post(
        "t",
        "catalog/activation",
        dict(kind="medication_packages", id=f.package, is_active=False),
    )
    d = f.prepare(f.rx(5), 5)
    api.post("t", "dispensings/verify", dict(id=d), status=403)
    f.release(d, status=409)
    api.post("p", "dispensings/verify", dict(id=d))
    f.release(d, status=409)
    f.package = f.t(
        "packages",
        product_id=f.product,
        package_description="Replacement",
        dispensing_units_per_package=10,
    )
    f.receive(1)
    invoice = f.release(d)["invoice_id"]
    assert any(
        row["id"] == invoice and Decimal(row["balance"]) == 15
        for row in api.get("c", "invoices")
    )
    lot = next(r for r in api.get("t", "reports/inventory") if r["id"] == old)
    assert lot["units_per_package_snapshot"] == lot["quantity_on_hand"] == 5
    assert (
        api.get("t", "patients/" + f.patient + "/prescriptions")[0]["effective_status"]
        == "EXHAUSTED"
    )


def test_wrong_invoice_and_void(api, flow):
    f = flow
    f.receive(4)
    rx = f.rx()
    pending = f.prepare(rx)
    api.post(
        "t", "dispensings", dict(prescription_id=rx, quantity_dispensed=1), status=409
    )
    api.post("p", "dispensings/void", dict(id=pending))
    left = f.release(f.verified(rx))["invoice_id"]
    right = f.release(f.verified(f.rx()))["invoice_id"]
    receipt = api.post(
        "c", "payments", dict(invoice_id=left, amount="10", payment_method="CARD")
    )
    result = api.post(
        "c",
        "payments/adjustments",
        dict(
            invoice_id=right,
            payment_id=receipt["id"],
            amount="1",
            reason="Demo",
            adjustment_type="REFUND",
        ),
        status=409,
    )
    assert result["detail"] == "wrong_invoice"
    assert Decimal(api.get("c", "invoices/" + left)["balance"]) == 20
