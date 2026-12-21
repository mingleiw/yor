"""Invoice arithmetic in integer cents (SPEC.md plus tickets 1-3)."""


def _require_int_in(name: str, value: int, lo: int, hi: int) -> None:
    if not isinstance(value, int) or isinstance(value, bool) or not lo <= value <= hi:
        raise ValueError(f"{name} must be an int in {lo}..{hi}, got {value!r}")


def line_total(qty: int, unit_cents: int, discount_pct: int) -> int:
    _require_int_in("qty", qty, 1, 100_000)
    _require_int_in("unit_cents", unit_cents, 0, 100_000_000)
    _require_int_in("discount_pct", discount_pct, 0, 100)
    gross = qty * unit_cents
    # Ticket 1: discount rounded to the nearest cent, halves up.
    discount = (gross * discount_pct + 50) // 100
    return gross - discount


def invoice_total(lines: list[int], tax_bp: int) -> int:
    _require_int_in("tax_bp", tax_bp, 0, 10_000)
    if len(lines) == 0 or len(lines) % 3 != 0:
        raise ValueError("lines must be a non-empty list whose length is a multiple of 3")
    total = 0
    for i in range(0, len(lines), 3):
        amount = line_total(lines[i], lines[i + 1], lines[i + 2])
        # Ticket 3: tax per line, rounded half up.
        total += amount + (amount * tax_bp + 5000) // 10000
    return total


def apply_payments(due: list[int], payments: list[int]) -> list[int]:
    result = list(due)
    for i in range(0, len(payments) - 1, 2):
        invoice, amount = payments[i], payments[i + 1]
        if not 0 <= invoice < len(result) or amount < 1:
            continue
        # Ticket 2: an overpayment is skipped (refunded by hand), not applied.
        if amount > result[invoice]:
            continue
        result[invoice] -= amount
    return result


def late_fee(amount_cents: int, days_late: int) -> int:
    _require_int_in("amount_cents", amount_cents, 0, 10**12)
    _require_int_in("days_late", days_late, 0, 3650)
    if days_late <= 7:
        return 0
    return min(500 + amount_cents * (days_late - 7) // 1000, amount_cents)
