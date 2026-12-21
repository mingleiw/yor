"""Invoice arithmetic. All amounts are integer cents. This module never prints or logs."""

MAX_QTY = 100_000
MAX_UNIT_CENTS = 100_000_000
MAX_TAX_BP = 10_000
GRACE_DAYS = 7
MAX_LATE_AMOUNT = 10**12
MAX_DAYS_LATE = 3650


def _require_int_in(name: str, value: int, lo: int, hi: int) -> None:
    # bool is a subclass of int; a True/False amount is a caller bug, not a number.
    if type(value) is not int:
        raise TypeError(f"{name} must be an int, got {type(value).__name__}")
    if not lo <= value <= hi:
        raise ValueError(f"{name}={value} outside {lo}..{hi}")


def line_total(qty: int, unit_cents: int, discount_pct: int) -> int:
    _require_int_in("qty", qty, 1, MAX_QTY)
    _require_int_in("unit_cents", unit_cents, 0, MAX_UNIT_CENTS)
    _require_int_in("discount_pct", discount_pct, 0, 100)
    gross = qty * unit_cents
    discount = gross * discount_pct // 100
    return gross - discount


def invoice_total(lines: list[int], tax_bp: int) -> int:
    if len(lines) == 0:
        raise ValueError("invoice has no lines")
    if len(lines) % 3 != 0:
        raise ValueError(f"lines length {len(lines)} is not a multiple of 3")
    _require_int_in("tax_bp", tax_bp, 0, MAX_TAX_BP)
    # Every line is validated by line_total before any total is returned.
    subtotal = sum(
        line_total(lines[i], lines[i + 1], lines[i + 2]) for i in range(0, len(lines), 3)
    )
    tax = (subtotal * tax_bp + 5000) // 10000
    return subtotal + tax


def apply_payments(due: list[int], payments: list[int]) -> list[int]:
    remaining = list(due)
    for i in range(0, len(payments) - 1, 2):
        invoice, amount = payments[i], payments[i + 1]
        # Negative indices would silently hit the end of the list in Python; they name no invoice.
        if type(invoice) is not int or not 0 <= invoice < len(remaining):
            continue
        if type(amount) is not int or amount < 1:
            continue
        remaining[invoice] = max(0, remaining[invoice] - amount)
    return remaining


def late_fee(amount_cents: int, days_late: int) -> int:
    _require_int_in("amount_cents", amount_cents, 0, MAX_LATE_AMOUNT)
    _require_int_in("days_late", days_late, 0, MAX_DAYS_LATE)
    if days_late <= GRACE_DAYS:
        return 0
    fee = 500 + amount_cents * (days_late - GRACE_DAYS) // 1000
    return min(fee, amount_cents)
