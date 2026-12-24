"""Ranting split planner: one payment, branching atomically to many people.

Pure logic, no network. Amounts are counted in stroops (1 XLM = 10^7
stroops) with the largest remainder method, so the shares always add up
exactly to the total payment. No stroop is lost to rounding.
"""
from decimal import Decimal, InvalidOperation

STROOPS_PER_XLM = 10_000_000
MIN_CREATE_ACCOUNT_XLM = Decimal("1")


def to_stroops(amount_xlm) -> int:
    try:
        amount = Decimal(str(amount_xlm))
    except InvalidOperation:
        raise ValueError(f"invalid amount: {amount_xlm!r}")
    if amount <= 0:
        raise ValueError("amount must be above zero")
    stroops = amount * STROOPS_PER_XLM
    if stroops != stroops.to_integral_value():
        raise ValueError("amount exceeds stroop precision (7 decimals)")
    return int(stroops)


def format_xlm(stroops: int) -> str:
    whole, frac = divmod(stroops, STROOPS_PER_XLM)
    return f"{whole}.{frac:07d}".rstrip("0").rstrip(".") or "0"


def plan_split(total_xlm, recipients):
    """recipients: list of dict {label, percent, account_exists}.

    Returns the Stellar operation plan: payment for recipients who already
    have an account, create_account for new recipients, all inside one
    atomic transaction.
    """
    if not recipients:
        raise ValueError("at least one recipient is required")
    percents = [Decimal(str(r["percent"])) for r in recipients]
    if any(p <= 0 for p in percents):
        raise ValueError("each recipient percent must be above zero")
    if sum(percents) != Decimal("100"):
        raise ValueError(f"percents must total 100, now {sum(percents)}")

    total_stroops = to_stroops(total_xlm)
    raw = [total_stroops * p / Decimal("100") for p in percents]
    floors = [int(r.to_integral_value(rounding="ROUND_FLOOR")) for r in raw]
    leftover = total_stroops - sum(floors)
    order = sorted(range(len(recipients)), key=lambda i: raw[i] - floors[i], reverse=True)
    for i in order[:leftover]:
        floors[i] += 1

    ops = []
    for recipient, stroops in zip(recipients, floors):
        exists = bool(recipient.get("account_exists", True))
        if not exists and Decimal(stroops) / STROOPS_PER_XLM < MIN_CREATE_ACCOUNT_XLM:
            raise ValueError(
                f"new recipient {recipient['label']} gets {format_xlm(stroops)} XLM, "
                "below the 1 XLM create_account minimum"
            )
        ops.append({
            "label": recipient["label"],
            "percent": str(recipient["percent"]),
            "amount_xlm": format_xlm(stroops),
            "stroops": stroops,
            "op": "payment" if exists else "create_account",
        })

    assert sum(o["stroops"] for o in ops) == total_stroops
    return {
        "total_xlm": format_xlm(total_stroops),
        "atomic": True,
        "operations": ops,
    }
