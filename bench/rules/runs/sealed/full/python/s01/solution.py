"""Invoice arithmetic. Amounts are integer cents. No I/O, no state, no clocks."""


def _require_int_in(name: str, value: int, lo: int, hi: int) -> None:
    # bool is a subclass of int; reject it so True/False are not silently billed as 1/0.
    if not isinstance(value, int) or isinstance(value, bool):
        raise TypeError(f"{name} must be an int, got {type(value).__name__}")
    if not lo <= value <= hi:
        raise ValueError(f"{name}={value} outside {lo}..{hi}")


def line_total(qty: int, unit_cents: int, discount_pct: int) -> int:
    _require_int_in("qty", qty, 1, 100000)
    _require_int_in("unit_cents", unit_cents, 0, 100000000)
    _require_int_in("discount_pct", discount_pct, 0, 100)
    gross = qty * unit_cents
    return gross - gross * discount_pct // 100


def invoice_total(lines: list[int], tax_bp: int) -> int:
    _require_int_in("tax_bp", tax_bp, 0, 10000)
    if len(lines) == 0:
        raise ValueError("invoice has no lines")
    if len(lines) % 3 != 0:
        raise ValueError(f"len(lines)={len(lines)} is not a multiple of 3")
    subtotal = 0
    for i in range(0, len(lines), 3):
        subtotal += line_total(lines[i], lines[i + 1], lines[i + 2])
    return subtotal + (subtotal * tax_bp + 5000) // 10000


def apply_payments(due: list[int], payments: list[int]) -> list[int]:
    result = list(due)
    n = len(result)
    for i in range(0, len(payments) - 1, 2):
        invoice, amount = payments[i], payments[i + 1]
        # Negative indices are not valid invoice numbers (no Python wrap-around).
        if 0 <= invoice < n and amount >= 1:
            result[invoice] = max(0, result[invoice] - amount)
    return result


def late_fee(amount_cents: int, days_late: int) -> int:
    _require_int_in("amount_cents", amount_cents, 0, 10**12)
    _require_int_in("days_late", days_late, 0, 3650)
    if days_late <= 7:
        return 0
    return min(amount_cents, 500 + amount_cents * (days_late - 7) // 1000)
