
def _check_range(name: str, value: int, lo: int, hi: int) -> None:
    if not isinstance(value, int) or isinstance(value, bool) or not lo <= value <= hi:
        raise ValueError(f"{name} must be an integer in {lo}..{hi}, got {value!r}")


def line_total(qty: int, unit_cents: int, discount_pct: int) -> int:
    _check_range("qty", qty, 1, 100000)
    _check_range("unit_cents", unit_cents, 0, 100000000)
    _check_range("discount_pct", discount_pct, 0, 100)
    gross = qty * unit_cents
    return gross - gross * discount_pct // 100


def invoice_total(lines: list[int], tax_bp: int) -> int:
    _check_range("tax_bp", tax_bp, 0, 10000)
    if len(lines) == 0 or len(lines) % 3 != 0:
        raise ValueError("lines must hold at least one line and a multiple of 3 numbers")
    subtotal = 0
    for i in range(0, len(lines), 3):
        subtotal += line_total(lines[i], lines[i + 1], lines[i + 2])
    return subtotal + (subtotal * tax_bp + 5000) // 10000


def apply_payments(due: list[int], payments: list[int]) -> list[int]:
    result = list(due)
    n = len(result)
    for i in range(0, len(payments) - 1, 2):
        invoice, amount = payments[i], payments[i + 1]
        # Negative indices are not valid invoice numbers (no Python wraparound).
        if 0 <= invoice < n and amount >= 1:
            result[invoice] = max(0, result[invoice] - amount)
    return result


def late_fee(amount_cents: int, days_late: int) -> int:
    _check_range("amount_cents", amount_cents, 0, 10**12)
    _check_range("days_late", days_late, 0, 3650)
    if days_late <= 7:
        return 0
    return min(amount_cents, 500 + amount_cents * (days_late - 7) // 1000)
