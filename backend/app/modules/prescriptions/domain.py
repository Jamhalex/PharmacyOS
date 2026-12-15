from app.core.exceptions import require


def eligible(rx, today):
    require(
        rx["status"] == "ACTIVE"
        and rx["written_date"] <= today <= rx["expiration_date"],
        "ineligible_prescription",
    )


def outcome(rx, cycle, remaining, quantity):
    require(0 < quantity <= remaining, "quantity_exceeded")
    if quantity < remaining:
        return "PARTIAL"
    return "REFILL" if cycle < rx["refills_authorized"] else "EXHAUSTED"
