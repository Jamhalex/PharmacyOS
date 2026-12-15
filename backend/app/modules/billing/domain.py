from app.core.exceptions import require


def coverage(path, attempt):
    approved = attempt and attempt["response_status"] == "APPROVED"
    require(path == ("INSURED" if approved else "SELF_PAY"), "billing_path_mismatch")
    return attempt["approved_amount"] if approved else 0


def settlement(row):
    due = row["gross_amount"] - row["approved_amount"]
    net = row["received"] - row["adjusted"]
    return {**row, "responsibility": due, "net_received": net, "balance": due - net}
