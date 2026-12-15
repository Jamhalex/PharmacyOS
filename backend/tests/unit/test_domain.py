from datetime import date
from uuid import uuid4

import pytest

from app.core.exceptions import Rejected
from app.modules.inventory.domain import fefo
from app.modules.inventory.schemas import Receipt
from app.modules.prescriptions.domain import outcome


def test_fefo():
    lots = [
        dict(id=i, expiration_date=date(2030, 1, day), quantity_on_hand=3)
        for i, day in [(3, 3), (2, 2), (1, 2), (4, 1)]
    ]
    assert [(lot["id"], n) for lot, n in fefo(lots, date(2030, 1, 2), 5)] == [
        (1, 3),
        (2, 2),
    ]
    with pytest.raises(Rejected):
        fefo(lots, date(2030, 1, 2), 10)


def test_cycle():
    assert outcome({"refills_authorized": 2}, 0, 10, 3) == "PARTIAL"
    assert outcome({"refills_authorized": 2}, 2, 7, 7) == "EXHAUSTED"


@pytest.mark.parametrize(
    "count,cost",
    [
        (1.5, "0"),
        (True, "0"),
        (2147483648, "0"),
        (1, "NaN"),
        (1, "0.0000001"),
        (1, 0.1),
    ],
)
def test_precision(count, cost):
    with pytest.raises(ValueError):
        Receipt(
            package_id=uuid4(),
            lot_number="A",
            expiration_date=date.today(),
            packages_received=count,
            acquisition_unit_cost=cost,
        )
