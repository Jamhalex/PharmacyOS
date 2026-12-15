from app.core.exceptions import require


def fefo(lots, today, quantity):
    allocations = []
    for lot in sorted(lots, key=lambda item: (item["expiration_date"], item["id"])):
        if lot["expiration_date"] < today:
            continue
        take = min(quantity, lot["quantity_on_hand"])
        if take:
            allocations.append((lot, take))
            quantity -= take
        if not quantity:
            break
    require(quantity == 0, "insufficient_stock")
    return allocations
