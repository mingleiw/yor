
def _check_int(name: str, v, lo: int, hi: int) -> None:
    if isinstance(v, bool) or not isinstance(v, int):
        raise TypeError(f"{name} must be an int")
    if not (lo <= v <= hi):
        raise ValueError(f"{name}={v} out of range [{lo}, {hi}]")


def line_total(qty: int, unit_cents: int, discount_pct: int) -> int:
    _check_int("qty", qty, 1, 100000)
    _check_int("unit_cents", unit_cents, 0, 100000000)
    _check_int("discount_pct", discount_pct, 0, 100)
    gross = qty * unit_cents
    discount = gross * discount_pct // 100
    return gross - discount


def invoice_total(lines: list[int], tax_bp: int) -> int:
    _check_int("tax_bp", tax_bp, 0, 10000)
    if len(lines) == 0 or len(lines) % 3 != 0:
        raise ValueError("lines must be a non-empty list whose length is a multiple of 3")
    subtotal = 0
    for i in range(0, len(lines), 3):
        subtotal += line_total(lines[i], lines[i + 1], lines[i + 2])
    tax = (subtotal * tax_bp + 5000) // 10000
    return subtotal + tax


def apply_payments(due: list[int], payments: list[int]) -> list[int]:
    for i, d in enumerate(due):
        if d < 0:
            raise ValueError(f"due[{i}]={d} must be >= 0")
    result = list(due)
    n = len(result)
    for i in range(0, len(payments) - 1, 2):
        invoice, amount = payments[i], payments[i + 1]
        if 0 <= invoice < n and amount >= 1:
            result[invoice] = max(0, result[invoice] - amount)
    return result


def late_fee(amount_cents: int, days_late: int) -> int:
    _check_int("amount_cents", amount_cents, 0, 10**12)
    _check_int("days_late", days_late, 0, 3650)
    if days_late <= 7:
        return 0
    fee = 500 + amount_cents * (days_late - 7) // 1000
    return min(fee, amount_cents)
