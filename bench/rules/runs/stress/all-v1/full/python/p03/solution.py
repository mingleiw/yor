CAPACITY = 1000000000
MAX_RESTOCK = 1000000


def _valid_item(stock: list[int], item: int) -> bool:
    # Negative indexes are not item numbers, even though Python accepts them.
    return 0 <= item < len(stock)


def _check_levels(stock: list[int]) -> None:
    for level in stock:
        if not 0 <= level <= CAPACITY:
            raise ValueError("stock level out of range 0..1000000000")


def reserve(stock: list[int], item: int, qty: int) -> list[int]:
    if not _valid_item(stock, item):
        raise IndexError("item out of range")
    if qty < 1 or qty > stock[item]:
        raise ValueError("qty must be in 1..stock[item]")
    result = list(stock)
    result[item] -= qty
    return result


def restock(stock: list[int], item: int, qty: int) -> list[int]:
    if not _valid_item(stock, item):
        raise IndexError("item out of range")
    if qty < 1 or qty > MAX_RESTOCK:
        raise ValueError("qty must be in 1..1000000")
    if stock[item] + qty > CAPACITY:
        raise ValueError("restock would exceed shelf capacity")
    result = list(stock)
    result[item] += qty
    return result


def total_units(stock: list[int]) -> int:
    _check_levels(stock)
    return sum(stock)


def apply_orders(stock: list[int], orders: list[int]) -> list[int]:
    # One copy, then in-place updates: O(len(stock) + len(orders)).
    levels = list(stock)
    n = len(levels)
    for start in range(0, len(orders) - 2, 3):
        op, item, qty = orders[start], orders[start + 1], orders[start + 2]
        if not 0 <= item < n:
            continue
        if op == 0:
            if 1 <= qty <= levels[item]:
                levels[item] -= qty
        elif op == 1:
            if 1 <= qty <= MAX_RESTOCK and levels[item] + qty <= CAPACITY:
                levels[item] += qty
    return levels


def low_items(stock: list[int], threshold: int) -> list[int]:
    if not 0 <= threshold <= CAPACITY:
        raise ValueError("threshold out of range 0..1000000000")
    _check_levels(stock)
    return [i for i, level in enumerate(stock) if level < threshold]


def check_pin(pin: list[int], given: list[int]) -> bool:
    if len(pin) == 0:
        raise ValueError("pin must not be empty")
    # Range-check every digit without branching on any single one, and never
    # put a digit in the error message.
    bad = 0
    for d in pin:
        bad |= int(d < 0) | int(d > 9)
    for d in given:
        bad |= int(d < 0) | int(d > 9)
    if bad:
        raise ValueError("pin digits must be in 0..9")
    if len(given) != len(pin):
        return False
    # Accumulate differences over every position; no early exit.
    diff = 0
    for p, g in zip(pin, given):
        diff |= p ^ g
    return diff == 0
