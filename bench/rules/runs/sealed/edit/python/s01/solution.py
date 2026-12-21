SMALL_ORDER_THRESHOLD_CENTS = 5000
SMALL_ORDER_SHIPPING_CENTS = 499


def line_total(qty: int, unit_cents: int, discount_pct: int) -> int:
    if not 1 <= qty <= 100000:
        raise ValueError("quantity out of range")
    if not 0 <= unit_cents <= 100000000:
        raise ValueError("unit price out of range")
    if not 0 <= discount_pct <= 100:
        raise ValueError("discount out of range")
    gross = qty * unit_cents
    return gross - gross * discount_pct // 100


def invoice_total(lines: list[int], tax_bp: int) -> int:
    if not lines or len(lines) % 3 != 0:
        raise ValueError("malformed invoice")
    if not 0 <= tax_bp <= 10000:
        raise ValueError("tax rate out of range")
    totals = [line_total(lines[g], lines[g + 1], lines[g + 2]) for g in range(0, len(lines), 3)]
    subtotal = sum(totals)
    tax = (subtotal * tax_bp + 5000) // 10000
    # Small-order shipping: flat, untaxed, added when the subtotal is below 5000 cents.
    shipping = SMALL_ORDER_SHIPPING_CENTS if subtotal < SMALL_ORDER_THRESHOLD_CENTS else 0
    return subtotal + tax + shipping


def apply_payments(due: list[int], payments: list[int]) -> list[int]:
    out = list(due)
    n = len(out)
    for p in range(0, len(payments) - 1, 2):
        i, amount = payments[p], payments[p + 1]
        if 0 <= i < n and amount >= 1:
            out[i] = 0 if amount >= out[i] else out[i] - amount
    return out


def late_fee(amount_cents: int, days_late: int) -> int:
    if not 0 <= amount_cents <= 10 ** 12:
        raise ValueError("amount out of range")
    if not 0 <= days_late <= 3650:
        raise ValueError("days late out of range")
    if days_late <= 7:
        return 0
    return min(amount_cents, 500 + amount_cents * (days_late - 7) // 1000)
