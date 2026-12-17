"""Contract tests against the restricted PostgreSQL application role."""

import re
from datetime import date, datetime
from uuid import UUID, uuid4

import psycopg
import pytest

ROLE_PATHS = {
    "a": "employees audit",
    "tp": "patients prescribers medications products packages prescriptions cycles dispensings inventory/lots inventory/movements inventory/allocations plans enrollments claims attempts prescriptions/{id} patients/{id}/prescriptions",
    "c": "payments payments/adjustments",
    "cp": "invoices invoices/{id}",
    "atp": "reports/inventory",
    "ap": "reports/activity",
    "ac": "reports/financial",
}
ROLES = {path: roles for roles, paths in ROLE_PATHS.items() for path in paths.split()}
HEADERS = {"X-Limit", "X-Offset", "X-Count", "X-Has-More"}
FORBIDDEN = {
    "password",
    "password_hash",
    "member_id",
    "details",
    "operation_scope",
    "idempotency_key",
    "request_hash",
    "response_reference",
    "operation_status",
    "access_token",
}


def get(api, role, path, **params):
    headers = {"Authorization": "Bearer " + api.tokens[role]} if role else {}
    return api.client.get("/api/v1/" + path, headers=headers, params=params)


def check_wire(value, schema, models):
    if "$ref" in schema:
        schema = models[schema["$ref"].split("/")[-1]]
    if "anyOf" in schema:
        schema = next(
            s for s in schema["anyOf"] if (s["type"] == "null") == (value is None)
        )
    kind = schema.get("type")
    if kind == "object":
        assert set(value) == set(schema["properties"]) == set(schema["required"])
        assert not FORBIDDEN.intersection(value)
        for key, item in value.items():
            check_wire(item, schema["properties"][key], models)
    elif kind == "array":
        assert isinstance(value, list)
        if "maxItems" in schema:
            assert len(value) <= schema["maxItems"]
        for item in value:
            check_wire(item, schema["items"], models)
    else:
        assert (
            type(value)
            is {"string": str, "integer": int, "boolean": bool, "null": type(None)}[
                kind
            ]
        )
        if "pattern" in schema:
            assert re.fullmatch(schema["pattern"], value)
        if "enum" in schema:
            assert value in schema["enum"]
        if "const" in schema:
            assert value == schema["const"]
        if schema.get("format") == "uuid":
            assert str(UUID(value)) == value
        if schema.get("format") == "date":
            date.fromisoformat(value)
        if schema.get("format") == "date-time":
            assert datetime.fromisoformat(value.replace("Z", "+00:00")).tzinfo


def test_role_matrix_and_openapi(api, flow):
    flow.receive()
    rx = flow.rx()
    dispensing = flow.prepare(rx)
    flow.t(
        "claims",
        dispensing_id=dispensing,
        patient_insurance_id=flow.enrollment(),
        scenario="REJECT",
    )
    api.post("p", "dispensings/verify", {"id": dispensing})
    invoice = flow.release(dispensing)["invoice_id"]
    payment = api.post(
        "c", "payments", dict(invoice_id=invoice, amount="4.50", payment_method="CARD")
    )
    api.post(
        "c",
        "payments/adjustments",
        dict(
            invoice_id=invoice,
            payment_id=payment["id"],
            amount="0.30",
            reason="Demo",
            adjustment_type="REFUND",
        ),
    )
    spec = api.client.get("/openapi.json").json()
    models = spec["components"]["schemas"]
    paths = {
        path.removeprefix("/api/v1/"): ops["get"]
        for path, ops in spec["paths"].items()
        if "get" in ops
    }
    assert set(paths) == set(ROLES)
    for path, roles in ROLES.items():
        target = path.format(
            id={"invoices/{id}": invoice, "prescriptions/{id}": rx}.get(
                path, flow.patient
            )
        )
        responses = paths[path]["responses"]
        assert {"200", "401", "403", "404", "422", "503"} <= responses.keys()
        assert paths[path]["security"] == [{"HTTPBearer": []}]
        for role in "atpc":
            res = get(api, role, target)
            assert res.status_code == (200 if role in roles else 403), path
            doc = responses[str(res.status_code)]
            payload = res.json()
            schema = doc["content"]["application/json"]["schema"]
            check_wire(payload, schema, models)
            if isinstance(payload, list):
                assert payload and schema["maxItems"] == 200
                assert set(doc["headers"]) == HEADERS
                assert res.headers["X-Limit"] == "50" and res.headers["X-Offset"] == "0"
                assert int(res.headers["X-Count"]) == len(payload)
                assert res.headers["X-Has-More"] in ("true", "false")
        if path == "invoices/{id}":
            assert get(api, "c", target).json()["balance"] == "25.80"
    assert models["InvoiceRead"]["properties"]["balance"]["type"] == "string"
    assert models["PatientRead"]["properties"]["date_of_birth"]["format"] == "date"
    assert models["InvoiceRead"]["properties"]["created_at"]["format"] == "date-time"
    assert models["InvoiceRead"]["properties"]["id"]["format"] == "uuid"


def test_max_page_and_literal_search(api):
    marker = "Synthetic_" + uuid4().hex
    with psycopg.connect("") as db:
        db.execute(
            """insert into patients(id,first_name,last_name,date_of_birth,created_at)
            select gen_random_uuid(),%s,'Example',date '2000-01-01',now() from generate_series(1,201)""",
            (marker,),
        )
    first = get(api, "t", "patients", q=marker.upper(), limit=200)
    last = get(api, "t", "patients", q=marker, limit=200, offset=200)
    assert (first.headers["X-Count"], first.headers["X-Has-More"]) == ("200", "true")
    assert (last.headers["X-Count"], last.headers["X-Has-More"]) == ("1", "false")
    ids = [row["id"] for row in first.json() + last.json()]
    assert len(set(ids)) == 201 and ids == sorted(ids)
    assert get(api, "t", "patients", q=marker, limit=200).json() == first.json()
    assert get(api, "t", "patients", q=marker + "%").json() == []
    assert get(api, "t", "patients", q=marker.replace("_", "%")).json() == []
    assert get(api, "t", "patients", q="x" * 81).status_code == 422


@pytest.mark.parametrize(
    "path,role",
    [
        ("invoices", "c"),
        ("reports/inventory", "t"),
        ("patients/{id}/prescriptions", "p"),
        ("audit", "a"),
    ],
)
def test_page_boundaries(api, flow, path, role):
    target = path.format(id=flow.patient)
    for _ in range(2):
        flow.receive()
        flow.release(flow.verified(flow.rx()))
    for params in (
        {"limit": 0},
        {"limit": 201},
        {"offset": -1},
        {"offset": 2147483648},
    ):
        error = get(api, role, target, **params)
        assert error.status_code == 422 and error.json()["detail"] == "invalid_input"
    first = get(api, role, target, limit=1)
    second = get(api, role, target, limit=1, offset=1)
    assert first.headers["X-Has-More"] == "true" and second.headers["X-Offset"] == "1"
    assert first.json()[0]["id"] != second.json()[0]["id"]
    assert first.json() + second.json() == get(api, role, target, limit=2).json()
    empty = get(api, role, target, offset=2147483647)
    assert empty.json() == [] and empty.headers["X-Has-More"] == "false"
    assert empty.headers["X-Count"] == "0"
    rows = get(api, role, target, limit=200).json()
    if path == "reports/inventory":
        assert rows == sorted(rows, key=lambda r: (r["expiration_date"], r["id"]))
    else:
        field = "occurred_at" if path == "audit" else "created_at"
        assert rows == sorted(
            rows,
            key=lambda r: (
                -datetime.fromisoformat(r[field].replace("Z", "+00:00")).timestamp(),
                r["id"],
            ),
        )


def test_error_contract_and_empty_history(api, flow, monkeypatch):
    from sqlalchemy.exc import OperationalError

    from app.modules.billing import service as billing

    assert get(api, "p", f"patients/{flow.patient}/prescriptions").json() == []
    spec = api.client.get("/openapi.json").json()
    docs = spec["paths"]["/api/v1/invoices/{id}"]["get"]["responses"]
    missing = f"invoices/{uuid4()}"
    errors = [
        (401, get(api, None, missing)),
        (403, get(api, "a", missing)),
        (404, get(api, "c", missing)),
        (422, get(api, "c", "invoices/not-a-uuid")),
    ]

    def fail(*args):
        raise OperationalError("private query", {}, Exception())

    monkeypatch.setattr(billing, "detail", fail)
    errors.append((503, get(api, "c", missing)))
    for status, response in errors:
        assert response.status_code == status
        assert "private query" not in response.text
        check_wire(
            response.json(),
            docs[str(status)]["content"]["application/json"]["schema"],
            spec["components"]["schemas"],
        )
